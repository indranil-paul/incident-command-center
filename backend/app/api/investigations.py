from uuid import UUID
from fastapi import APIRouter, HTTPException, status
from app.database.connection import session_local as SessionLocal
from app.database.models import Incident
from app.tasks import queue_investigation


router = APIRouter(prefix="/investigations", tags=["Investigations"])


@router.post("/{incident_id}", status_code=status.HTTP_202_ACCEPTED)
def start_investigation(incident_id: UUID):
    with SessionLocal() as db:
        incident = db.get(Incident, incident_id)

        if incident is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Incident not found",
            )

    result = queue_investigation(str(incident_id))
    if result["status"] == "not_found":
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Incident not found")
    return result
