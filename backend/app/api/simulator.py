import httpx
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.database.connection import get_db
from app.services.integrations.simulator import sync_simulator_alerts


router = APIRouter(
    prefix="/simulator",
    tags=["Simulator Integration"],
)


@router.post("/sync")
async def synchronize_simulator(db: Session = Depends(get_db)):
    try:
        return await sync_simulator_alerts(db)

    except httpx.HTTPError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Unable to communicate with the external simulator",
        ) from exc
