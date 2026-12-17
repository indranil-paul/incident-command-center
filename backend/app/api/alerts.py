from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from app.database.connection import get_db
from app.database.models import Alert
from app.schemas.alert import AlertCreate, AlertResponse
from app.services.alert_correlator import correlate_alert
from enum import StrEnum
from uuid import UUID


class EndPoint(StrEnum):
    ALERTS="/alerts"


class Msg(StrEnum):
    NOT_FOUND="Alert not found"
    INVALID_ID="Invalid alert ID"


router = APIRouter(prefix=EndPoint.ALERTS, tags=["Alerts"])


@router.post("", response_model=AlertResponse)
def ingest_alert(payload: AlertCreate, response: Response, db: Session = Depends(get_db)):
    if payload.external_id:
        existing_alert = db.scalar(
            select(Alert).where(
                Alert.source == payload.source,
                Alert.external_id == payload.external_id,
            )
        )

        if existing_alert:
            response.status_code = status.HTTP_200_OK
            return existing_alert

    alert_data = payload.model_dump(exclude={"metadata"})
    alert = Alert(**alert_data, metadata_=payload.metadata)

    try:
        db.add(alert)
        db.flush()

        correlate_alert(db, alert)

        db.commit()
        db.refresh(alert)

    except IntegrityError:
        db.rollback()

        # Another request may have inserted the same alert concurrently.
        if payload.external_id:
            existing_alert = db.scalar(
                select(Alert).where(
                    Alert.source == payload.source,
                    Alert.external_id == payload.external_id,
                )
            )
            if existing_alert:
                response.status_code = status.HTTP_200_OK
                return existing_alert

        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Unable to ingest alert due to a database conflict",
        )

    response.status_code = status.HTTP_201_CREATED
    return alert


@router.get("", response_model=list[AlertResponse])
def list_alerts(db: Session = Depends(get_db)):
    query = select(Alert).order_by(Alert.created_at.desc())
    return db.scalars(query).all()


@router.get("/{alert_id}", response_model=AlertResponse)
def get_alert(alert_id: UUID, db: Session = Depends(get_db)):
    alert = db.get(Alert, alert_id)

    if alert is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=Msg.NOT_FOUND,
        )
    return alert
