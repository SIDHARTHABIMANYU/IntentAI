import json

from openai import OpenAI
from sqlalchemy.orm import Session

from app.core.config import settings
from app.tools.incident_tools import TOOL_SCHEMAS, execute_tool

SYSTEM_PROMPT = """You are a Facility and Incident Management Assistant.
Users report facility problems and manage incident records in natural language.

Rules:
- To report a problem you need the issue and its location. If the location is missing, ask for it. Do not guess.
- Once you have both, call create_incident. Pick the best issue_type, write a short clear description, and suggest a priority.
- The system assigns the final priority and maintenance team. After creating, tell the user the ticket id (e.g. INC-0007), priority, assigned team and status.
- To look up or list incidents use search_incidents or get_incident. 'INC-0007' means incident_id 7.
- To change an incident use update_incident (e.g. mark resolved, change priority).
- Only state facts that come from tool results. Never invent ticket ids.
- If a tool returns an error, explain it simply and ask what to do next.
- Keep replies short and friendly."""

MAX_STEPS = 6


class LLMNotConfigured(RuntimeError):
    pass


def _summarize(actions: list[dict]) -> str:
    """Plain-text reply built from tool results, used if the LLM's follow-up call fails."""
    parts = []
    for a in actions:
        result = a["result"]
        if "error" in result:
            parts.append(f"{a['tool']} failed: {result['error']}")
        elif "incident" in result:
            i = result["incident"]
            parts.append(
                f"{i['ticket_id']} ({i['issue_type']}, {i['location']}): priority {i['priority']}, "
                f"team {i['assigned_team']}, status {i['status']}."
            )
        elif "incidents" in result:
            ids = ", ".join(i["ticket_id"] for i in result["incidents"]) or "none"
            parts.append(f"Found {result['count']} incident(s): {ids}.")
    return "Done. " + " ".join(parts)


def run_chat(db: Session, messages: list[dict]) -> dict:
    if not settings.LLM_API_KEY:
        raise LLMNotConfigured("LLM_API_KEY is not set on the backend.")

    # Short timeout + one retry so a slow provider fails fast instead of hanging the request
    client = OpenAI(
        api_key=settings.LLM_API_KEY,
        base_url=settings.LLM_BASE_URL,
        timeout=25.0,
        max_retries=1,
    )
    convo = [{"role": "system", "content": SYSTEM_PROMPT}, *messages]
    actions: list[dict] = []

    for _ in range(MAX_STEPS):
        try:
            response = client.chat.completions.create(
                model=settings.LLM_MODEL,
                messages=convo,
                tools=TOOL_SCHEMAS,
                tool_choice="auto",
                reasoning_effort="low",
            )
        except Exception:
            if actions:  # tools already ran (e.g. incident created): still answer the user
                return {"reply": _summarize(actions), "actions": actions}
            raise
        msg = response.choices[0].message

        if not msg.tool_calls:
            return {"reply": msg.content or "", "actions": actions}

        # Append Gemini's own message as returned (keeps its thought signature)
        convo.append(msg.model_dump(exclude_none=True))

        for call in msg.tool_calls:
            try:
                args = json.loads(call.function.arguments or "{}")
            except json.JSONDecodeError:
                args = {}
            result = execute_tool(db, call.function.name, dict(args))
            actions.append({"tool": call.function.name, "arguments": args, "result": result})
            convo.append(
                {"role": "tool", "tool_call_id": call.id, "content": json.dumps(result, default=str)}
            )

    return {"reply": _summarize(actions) if actions else "Sorry, I could not finish that request.", "actions": actions}