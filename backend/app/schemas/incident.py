from datetime import datetime
from uuid import UUID
from pydantic import BaseModel, ConfigDict, Field
from app.database.models import IncidentSeverity, IncidentStatus
from app.schemas.alert import AlertResponse


class IncidentCreate(BaseModel):
    """Request schema for creating an incident."""

    title: str = Field(min_length=5, max_length=255)
    description: str = Field(min_length=10)
    severity: IncidentSeverity = IncidentSeverity.MEDIUM
    source: str = Field(default="manual", max_length=100)


class IncidentUpdate(BaseModel):
    """Request schema for updating an incident."""

    title: str | None = Field(default=None, min_length=5, max_length=255)
    description: str | None = Field(default=None, min_length=10)
    severity: IncidentSeverity | None = None
    status: IncidentStatus | None = None


class IncidentResponse(BaseModel):
    """Response schema for an incident."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    title: str
    description: str
    severity: IncidentSeverity
    status: IncidentStatus
    source: str
    created_at: datetime
    updated_at: datetime


class IncidentDetailResponse(IncidentResponse):
    alerts: list[AlertResponse] = Field(default_factory=list)
    