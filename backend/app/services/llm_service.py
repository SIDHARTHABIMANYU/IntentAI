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


def run_chat(db: Session, messages: list[dict]) -> dict:
    if not settings.LLM_API_KEY:
        raise LLMNotConfigured("LLM_API_KEY is not set on the backend.")

    # Gemini through its OpenAI-compatible endpoint (LLM_BASE_URL in .env)
    client = OpenAI(api_key=settings.LLM_API_KEY, base_url=settings.LLM_BASE_URL)
    convo = [{"role": "system", "content": SYSTEM_PROMPT}, *messages]
    actions: list[dict] = []

    for _ in range(MAX_STEPS):
        response = client.chat.completions.create(
            model=settings.LLM_MODEL,
            messages=convo,
            tools=TOOL_SCHEMAS,
            tool_choice="auto",
            reasoning_effort="low",
        )
        msg = response.choices[0].message

        if not msg.tool_calls:
            return {"reply": msg.content or "", "actions": actions}

        # Append Gemini's own message as-is. Newer Gemini models attach a hidden
        # "thought signature" to tool calls and need it sent back; rebuilding
        # the message by hand would drop it and cause a 400 error.
        convo.append(msg.model_dump(exclude_none=True))

        for call in msg.tool_calls:
            try:
                args = json.loads(call.function.arguments or "{}")
            except json.JSONDecodeError:
                args = {}
            result = execute_tool(db, call.function.name, dict(args))
            actions.append({"tool": call.function.name, "arguments": args, "result": result})
            convo.append(
                {
                    "role": "tool",
                    "tool_call_id": call.id,
                    "content": json.dumps(result, default=str),
                }
            )

    return {"reply": "Sorry, I could not finish that request. Please try again.", "actions": actions}