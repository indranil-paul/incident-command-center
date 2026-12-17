from sqlalchemy import select
from sqlalchemy.orm import Session
from app.database.models import (Alert, Incident, IncidentSeverity, IncidentStatus)


ACTIVE_INCIDENT_STATUSES = [
    IncidentStatus.OPEN,
    IncidentStatus.INVESTIGATING,
    IncidentStatus.MITIGATING,
]


def correlate_alert(db: Session, alert: Alert) -> Incident:
    # Find an active incident that already has an alert
    # from the same service.
    query = (
        select(Incident)
        .join(Alert, Alert.incident_id == Incident.id)
        .where(
            Alert.service == alert.service,
            Incident.status.in_(ACTIVE_INCIDENT_STATUSES),
        )
        .order_by(Incident.created_at.desc())
        .limit(1)
    )

    incident = db.scalar(query)

    if incident is None:
        # No matching incident: create a new one.
        incident = Incident(
            title=alert.name,
            description=alert.description,
            severity=IncidentSeverity(alert.severity.value),
            source=alert.source,
        )
        db.add(incident)
        db.flush()

    # Associate the incoming alert with the incident.
    alert.incident = incident
    return incident
