from sqlalchemy.orm import Session

from app.core.constants import ISSUE_TYPES, PRIORITIES, STATUSES, TEAM_BY_ISSUE, TEAMS
from app.models.incident import Incident
from app.repositories import incident_repo
from app.schemas.incident import IncidentCreate, IncidentUpdate
from app.services.classifier_service import classify


class IncidentService:
    def __init__(self, db: Session):
        self.db = db

    def create(self, data: IncidentCreate) -> Incident:
        location = data.location.strip()
        description = data.description.strip()
        if not location or not description:
            raise ValueError("Both location and description are required.")
        issue_type, priority, team = classify(data.issue_type, description, data.priority)
        return incident_repo.create(
            self.db,
            issue_type=issue_type,
            location=location,
            description=description,
            priority=priority,
            assigned_team=team,
            status="open",
        )

    def get(self, incident_id: int) -> Incident:
        incident = incident_repo.get(self.db, incident_id)
        if incident is None:
            raise LookupError(f"Incident {incident_id} not found.")
        return incident

    def search(self, **filters) -> list[Incident]:
        return incident_repo.list_incidents(self.db, **filters)

    def update(self, incident_id: int, data: IncidentUpdate) -> Incident:
        incident = self.get(incident_id)
        fields = data.model_dump(exclude_none=True)

        if "status" in fields:
            fields["status"] = fields["status"].strip().lower().replace(" ", "_")
            if fields["status"] not in STATUSES:
                raise ValueError(f"status must be one of {STATUSES}")
        if "priority" in fields:
            fields["priority"] = fields["priority"].strip().lower()
            if fields["priority"] not in PRIORITIES:
                raise ValueError(f"priority must be one of {PRIORITIES}")
        if "issue_type" in fields:
            fields["issue_type"] = fields["issue_type"].strip().lower().replace(" ", "_")
            if fields["issue_type"] not in ISSUE_TYPES:
                raise ValueError(f"issue_type must be one of {ISSUE_TYPES}")
            if "assigned_team" not in fields:
                fields["assigned_team"] = TEAM_BY_ISSUE[fields["issue_type"]]
        if "assigned_team" in fields and fields["assigned_team"] not in TEAMS:
            raise ValueError(f"assigned_team must be one of {TEAMS}")

        if not fields:
            raise ValueError("Nothing to update.")
        return incident_repo.update(self.db, incident, fields)

    def stats(self) -> dict:
        return incident_repo.stats(self.db)
