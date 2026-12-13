from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.incident import IncidentCreate, IncidentOut, IncidentUpdate
from app.services.incident_service import IncidentService

router = APIRouter(prefix="/incidents", tags=["incidents"])


@router.post("", response_model=IncidentOut, status_code=201)
def create_incident(payload: IncidentCreate, db: Session = Depends(get_db)):
    try:
        return IncidentService(db).create(payload)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))


@router.get("", response_model=list[IncidentOut])
def list_incidents(
    q: str | None = None,
    status: str | None = None,
    priority: str | None = None,
    issue_type: str | None = None,
    team: str | None = None,
    location: str | None = None,
    limit: int = Query(200, le=500),
    db: Session = Depends(get_db),
):
    return IncidentService(db).search(
        q=q, status=status, priority=priority, issue_type=issue_type,
        team=team, location=location, limit=limit,
    )


@router.get("/stats/summary")
def incident_stats(db: Session = Depends(get_db)):
    return IncidentService(db).stats()


@router.get("/{incident_id}", response_model=IncidentOut)
def get_incident(incident_id: int, db: Session = Depends(get_db)):
    try:
        return IncidentService(db).get(incident_id)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@router.patch("/{incident_id}", response_model=IncidentOut)
def update_incident(incident_id: int, payload: IncidentUpdate, db: Session = Depends(get_db)):
    try:
        return IncidentService(db).update(incident_id, payload)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
