from datetime import datetime

from pydantic import BaseModel, ConfigDict


class IncidentCreate(BaseModel):
    issue_type: str
    location: str
    description: str
    priority: str | None = None


class IncidentUpdate(BaseModel):
    issue_type: str | None = None
    location: str | None = None
    description: str | None = None
    priority: str | None = None
    assigned_team: str | None = None
    status: str | None = None


class IncidentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    ticket_id: str
    issue_type: str
    location: str
    description: str
    priority: str
    assigned_team: str
    status: str
    created_at: datetime
    updated_at: datetime
