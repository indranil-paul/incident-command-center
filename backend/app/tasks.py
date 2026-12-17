import asyncio
import json
from datetime import datetime, timezone
from uuid import UUID
from sqlalchemy import select
from app.database.connection import session_local as SessionLocal
from app.database.models import Alert, AlertStatus, Incident
from app.worker import celery_app
from app.services.mcp_client import collect_incident_evidence


# --------------------------------------------------
# Investigation Status Management
# --------------------------------------------------

def update_investigation_status(
    incident_id: str,
    status: str,
    *,
    task_id: str | None = None,
    started_at: datetime | None = None,
    completed_at: datetime | None = None,
) -> None:

    with SessionLocal.begin() as db:
        incident = db.get(Incident, UUID(incident_id))

        if incident is None:
            return

        incident.investigation_status = status

        if task_id is not None:
            incident.investigation_task_id = task_id

        if started_at is not None:
            incident.investigation_started_at = started_at

        if completed_at is not None:
            incident.investigation_completed_at = completed_at


# --------------------------------------------------
# Queue Investigation
# --------------------------------------------------

def queue_investigation(incident_id: str) -> dict:
    """
    Queue an investigation only if it has not already
    been queued or completed.

    SELECT FOR UPDATE prevents concurrent dispatches.
    """

    with SessionLocal.begin() as db:

        incident = db.scalar(
            select(Incident)
            .where(Incident.id == UUID(incident_id))
            .with_for_update()
        )

        if incident is None:
            return {
                "incident_id": incident_id,
                "status": "not_found",
            }

        if incident.investigation_status != "not_started":
            return {
                "incident_id": incident_id,
                "status": incident.investigation_status,
                "task_id": incident.investigation_task_id,
            }

        incident.investigation_status = "queued"

    try:
        task = investigate_incident.delay(incident_id)

        update_investigation_status(
            incident_id,
            "queued",
            task_id=task.id,
        )

        return {
            "incident_id": incident_id,
            "task_id": task.id,
            "status": "queued",
        }

    except Exception:
        update_investigation_status(
            incident_id,
            "failed",
        )
        raise


# --------------------------------------------------
# Celery Task 1: MCP-based Investigation
# --------------------------------------------------

@celery_app.task(
    name="app.tasks.investigate_incident",
    bind=True,
    max_retries=3,
)
def investigate_incident(self, incident_id: str):

    try:
        update_investigation_status(
            incident_id,
            "running",
            started_at=datetime.now(timezone.utc),
        )

        print(f"Starting MCP investigation: {incident_id}")

        # Step 1: Retrieve incident and affected services.
        with SessionLocal() as db:

            incident = db.get(
                Incident,
                UUID(incident_id),
            )

            if incident is None:
                raise ValueError(
                    f"Incident not found: {incident_id}"
                )

            service_names = sorted({
                alert.service
                for alert in incident.alerts
                if alert.service
            })

        print(f"Affected services: {service_names}")

        # Step 2: Collect operational evidence through MCP.
        evidence = asyncio.run(
            collect_incident_evidence(service_names)
        )

        # Step 3: Persist MCP evidence in PostgreSQL.
        with SessionLocal.begin() as db:
            incident = db.get(Incident, UUID(incident_id))

            if incident is None:
                raise ValueError(
                    f"Incident not found while saving evidence: {incident_id}"
                )

            incident.investigation_evidence = json.loads(
                json.dumps(evidence, default=str)
            )

        print("MCP evidence persisted successfully.")

        # Step 4: Mark investigation completed.
        update_investigation_status(
            incident_id,
            "completed",
            completed_at=datetime.now(timezone.utc),
        )

        print(f"Investigation completed: {incident_id}")

        return {
            "incident_id": incident_id,
            "status": "completed",
            "services_investigated": service_names,
            "evidence": evidence,
        }

    except Exception as exc:

        print(
            f"Investigation failed for {incident_id}: {exc}"
        )

        if self.request.retries < self.max_retries:

            update_investigation_status(
                incident_id,
                "queued",
            )

            raise self.retry(
                exc=exc,
                countdown=10,
            )

        update_investigation_status(
            incident_id,
            "failed",
        )

        raise


# --------------------------------------------------
# Celery Task 2: Automatic Simulator Synchronization
# --------------------------------------------------

@celery_app.task(
    name="app.tasks.sync_simulator",
    bind=True,
    max_retries=3,
)
def sync_simulator(self):

    try:
        from app.services.integrations.simulator import (
            sync_simulator_alerts,
        )

        # Step 1: Synchronize simulator alerts.
        with SessionLocal() as db:

            result = asyncio.run(
                sync_simulator_alerts(db)
            )

        print(f"Simulator sync completed: {result}")

        # Step 2: Find incidents having active alerts.
        with SessionLocal() as db:

            incident_ids = db.scalars(
                select(Alert.incident_id)
                .where(
                    Alert.status == AlertStatus.FIRING,
                    Alert.incident_id.is_not(None),
                )
                .distinct()
            ).all()

        # Step 3: Queue investigations.
        for incident_id in incident_ids:

            queue_result = queue_investigation(
                str(incident_id)
            )

            print(
                f"Investigation dispatch result: {queue_result}"
            )

        return result

    except Exception as exc:

        print(f"Simulator sync failed: {exc}")

        raise self.retry(
            exc=exc,
            countdown=15,
        )
