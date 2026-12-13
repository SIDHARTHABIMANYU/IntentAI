from sqlalchemy.orm import Session

from app.core.constants import ISSUE_TYPES, PRIORITIES, STATUSES, TEAMS
from app.schemas.incident import IncidentCreate, IncidentOut, IncidentUpdate
from app.services.incident_service import IncidentService

TOOL_SCHEMAS = [
    {
        "type": "function",
        "function": {
            "name": "create_incident",
            "description": "Create a new facility incident. Only call when the issue and its location are known.",
            "parameters": {
                "type": "object",
                "properties": {
                    "issue_type": {"type": "string", "enum": ISSUE_TYPES},
                    "location": {"type": "string", "description": "Building / floor / room, e.g. 'Block B, 2nd floor'"},
                    "description": {"type": "string", "description": "Short clear description of the problem"},
                    "priority": {"type": "string", "enum": PRIORITIES, "description": "Your suggested priority"},
                },
                "required": ["issue_type", "location", "description"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_incident",
            "description": "Get one incident by its numeric id (INC-0007 means id 7).",
            "parameters": {
                "type": "object",
                "properties": {"incident_id": {"type": "integer"}},
                "required": ["incident_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "search_incidents",
            "description": "Search / filter incidents. All fields optional.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "Free text over description, location, type"},
                    "status": {"type": "string", "enum": STATUSES},
                    "priority": {"type": "string", "enum": PRIORITIES},
                    "issue_type": {"type": "string", "enum": ISSUE_TYPES},
                    "location": {"type": "string"},
                },
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "update_incident",
            "description": "Update an existing incident (status, priority, team, description, location).",
            "parameters": {
                "type": "object",
                "properties": {
                    "incident_id": {"type": "integer"},
                    "status": {"type": "string", "enum": STATUSES},
                    "priority": {"type": "string", "enum": PRIORITIES},
                    "assigned_team": {"type": "string", "enum": TEAMS},
                    "description": {"type": "string"},
                    "location": {"type": "string"},
                },
                "required": ["incident_id"],
            },
        },
    },
]


def _out(incident) -> dict:
    return IncidentOut.model_validate(incident).model_dump(mode="json")


def execute_tool(db: Session, name: str, args: dict) -> dict:
    service = IncidentService(db)
    try:
        if name == "create_incident":
            return {"incident": _out(service.create(IncidentCreate(**args)))}
        if name == "get_incident":
            return {"incident": _out(service.get(int(args["incident_id"])))}
        if name == "search_incidents":
            items = service.search(
                q=args.get("query"),
                status=args.get("status"),
                priority=args.get("priority"),
                issue_type=args.get("issue_type"),
                location=args.get("location"),
                limit=20,
            )
            return {"count": len(items), "incidents": [_out(i) for i in items]}
        if name == "update_incident":
            incident_id = int(args.pop("incident_id"))
            return {"incident": _out(service.update(incident_id, IncidentUpdate(**args)))}
        return {"error": f"Unknown tool: {name}"}
    except (ValueError, LookupError, TypeError, KeyError) as exc:
        db.rollback()
        return {"error": str(exc)}
