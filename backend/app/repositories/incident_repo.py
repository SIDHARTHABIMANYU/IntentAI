import re

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.models.incident import Incident


def create(db: Session, **data) -> Incident:
    incident = Incident(**data)
    db.add(incident)
    db.commit()
    db.refresh(incident)
    return incident


def get(db: Session, incident_id: int) -> Incident | None:
    return db.get(Incident, incident_id)


def list_incidents(
    db: Session,
    *,
    q: str | None = None,
    status: str | None = None,
    priority: str | None = None,
    issue_type: str | None = None,
    team: str | None = None,
    location: str | None = None,
    limit: int = 200,
) -> list[Incident]:
    stmt = select(Incident)
    if status:
        stmt = stmt.where(Incident.status == status)
    if priority:
        stmt = stmt.where(Incident.priority == priority)
    if issue_type:
        stmt = stmt.where(Incident.issue_type == issue_type)
    if team:
        stmt = stmt.where(Incident.assigned_team == team)
    if location:
        stmt = stmt.where(Incident.location.ilike(f"%{location}%"))
    if q:
        like = f"%{q}%"
        conditions = [
            Incident.description.ilike(like),
            Incident.location.ilike(like),
            Incident.issue_type.ilike(like),
        ]
        m = re.fullmatch(r"(?:inc-?)?0*(\d+)", q.strip(), flags=re.IGNORECASE)
        if m:
            conditions.append(Incident.id == int(m.group(1)))
        stmt = stmt.where(or_(*conditions))
    stmt = stmt.order_by(Incident.created_at.desc(), Incident.id.desc()).limit(limit)
    return list(db.scalars(stmt))


def update(db: Session, incident: Incident, fields: dict) -> Incident:
    for key, value in fields.items():
        setattr(incident, key, value)
    db.commit()
    db.refresh(incident)
    return incident


def stats(db: Session) -> dict:
    def group(column):
        rows = db.execute(select(column, func.count()).group_by(column)).all()
        return {k: v for k, v in rows}

    total = db.scalar(select(func.count()).select_from(Incident)) or 0
    return {
        "total": total,
        "by_status": group(Incident.status),
        "by_priority": group(Incident.priority),
        "by_issue_type": group(Incident.issue_type),
        "by_team": group(Incident.assigned_team),
    }
