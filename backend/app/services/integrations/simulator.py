from datetime import datetime
from typing import Any
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.database.models import (
    Alert,
    AlertSeverity,
    AlertStatus,
)
from app.services.alert_correlator import correlate_alert
from app.services.simulator_client import fetch_active_scenarios


SEVERITY_MAP = {
    "critical": AlertSeverity.CRITICAL,
    "warning": AlertSeverity.MEDIUM,
    "info": AlertSeverity.LOW,
}


def parse_datetime(value: str | datetime) -> datetime:
    if isinstance(value, datetime):
        return value

    return datetime.fromisoformat(value.replace("Z", "+00:00"))


async def sync_simulator_alerts(db: Session) -> dict[str, Any]:
    """Synchronize simulator scenarios into the generic alert system."""

    active_scenarios = await fetch_active_scenarios()
    active_activation_ids = {
        item["activation_id"] for item in active_scenarios
    }

    created = 0
    resolved = 0

    for scenario in active_scenarios:
        activation_id = scenario["activation_id"]
        scenario_id = scenario["scenario_id"]

        for service in scenario["target_services"]:
            external_id = f"{activation_id}:{service}"

            existing = db.scalar(
                select(Alert).where(
                    Alert.source == "simulator",
                    Alert.external_id == external_id,
                )
            )

            if existing:
                continue

            effects = scenario.get("effects", {})
            description = (
                f"{scenario['name']}. "
                f"Active effects: {effects}"
            )

            alert = Alert(
                external_id=external_id,
                source="simulator",
                service=service,
                name=scenario["name"],
                description=description,
                severity=SEVERITY_MAP.get(
                    scenario["severity"],
                    AlertSeverity.MEDIUM,
                ),
                status=AlertStatus.FIRING,
                labels={
                    "scenario_id": scenario_id,
                    "activation_id": activation_id,
                },
                metadata_=effects,
                occurred_at=parse_datetime(scenario["activated_at"]),
            )

            db.add(alert)
            db.flush()

            correlate_alert(db, alert)
            created += 1

    # Resolve alerts whose simulator activation is no longer active.
    firing_alerts = db.scalars(
        select(Alert).where(
            Alert.source == "simulator",
            Alert.status == AlertStatus.FIRING,
        )
    ).all()

    for alert in firing_alerts:
        activation_id = alert.labels.get("activation_id")

        if activation_id not in active_activation_ids:
            alert.status = AlertStatus.RESOLVED
            resolved += 1

    db.commit()

    return {
        "active_scenarios": len(active_scenarios),
        "alerts_created": created,
        "alerts_resolved": resolved,
    }
