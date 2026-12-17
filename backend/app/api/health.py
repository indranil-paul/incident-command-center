from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import text
from sqlalchemy.orm import Session
from app.database.connection import get_db
from enum import StrEnum


router = APIRouter()


class EndPoint(StrEnum):
    HEALTH="/health"
    HEALTH_DB="/health/database"


@router.get(EndPoint.HEALTH, tags=["Health"])
def health_check():
    return {
        "status": "OK",
    }


@router.get(EndPoint.HEALTH_DB, tags=["Health"])
def database_health_check(db: Session = Depends(get_db)):
    try:
        db.execute(text("SELECT 1"))
        return {
            "status": "OK",
            "database": "connected",
        }
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database connection failed",
        ) from e