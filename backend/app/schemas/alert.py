from datetime import datetime
from uuid import UUID
from pydantic import BaseModel, ConfigDict, Field
from app.database.models import AlertSeverity, AlertStatus


class AlertCreate(BaseModel):
    external_id: str | None = Field(default=None, max_length=255)
    source: str = Field(min_length=1, max_length=100)
    service: str = Field(min_length=1, max_length=100)
    name: str = Field(min_length=3, max_length=255)
    description: str = Field(min_length=5)
    severity: AlertSeverity
    status: AlertStatus = AlertStatus.FIRING
    labels: dict = Field(default_factory=dict)
    metadata: dict = Field(default_factory=dict)
    occurred_at: datetime


class AlertResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    external_id: str | None
    source: str
    service: str
    name: str
    description: str
    severity: AlertSeverity
    status: AlertStatus
    labels: dict
    metadata: dict = Field(validation_alias="metadata_")
    incident_id: UUID | None
    occurred_at: datetime
    created_at: datetime
