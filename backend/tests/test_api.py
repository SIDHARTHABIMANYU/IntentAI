import os
from types import SimpleNamespace

os.environ["DATABASE_URL"] = "sqlite:///./test_incidents.db"
os.environ["LLM_API_KEY"] = "test-key"

import json  # noqa: E402

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.core.database import Base, engine  # noqa: E402
from app.main import app  # noqa: E402
from app.services import llm_service  # noqa: E402
from app.services.classifier_service import classify  # noqa: E402


@pytest.fixture()
def client():
    Base.metadata.drop_all(bind=engine)
    with TestClient(app) as c:
        yield c


def test_classifier():
    assert classify("electrical", "sparks from socket")[1] == "critical"
    assert classify("plumbing", "water leak in washroom")[1] == "high"
    assert classify("other", "AC not cooling", None)[0] == "hvac"
    assert classify("hvac", "AC not cooling")[2] == "HVAC Team"
    assert classify("cleaning", "minor stain on carpet", "low")[1] == "low"


def test_crud_and_filters(client):
    r = client.post("/incidents", json={"issue_type": "plumbing", "location": "Block B, 2nd floor",
                                        "description": "Water leaking from ceiling"})
    assert r.status_code == 201
    body = r.json()
    assert body["ticket_id"] == "INC-0001"
    assert body["priority"] == "high" and body["assigned_team"] == "Plumbing Team"

    client.post("/incidents", json={"issue_type": "hvac", "location": "Library", "description": "AC not cooling"})

    assert len(client.get("/incidents").json()) == 2
    assert len(client.get("/incidents", params={"q": "library"}).json()) == 1
    assert len(client.get("/incidents", params={"priority": "high"}).json()) == 1
    assert len(client.get("/incidents", params={"q": "INC-0001"}).json()) == 1

    r = client.patch("/incidents/1", json={"status": "resolved"})
    assert r.json()["status"] == "resolved"
    assert client.patch("/incidents/1", json={"status": "nonsense"}).status_code == 422
    assert client.get("/incidents/99").status_code == 404
    assert client.get("/incidents/stats/summary").json()["total"] == 2


def _tool_call(name, args, call_id="c1"):
    return SimpleNamespace(id=call_id, function=SimpleNamespace(name=name, arguments=json.dumps(args)))


def _resp(content=None, tool_calls=None):
    msg = SimpleNamespace(
        content=content,
        tool_calls=tool_calls,
        model_dump=lambda **kw: {"role": "assistant", "content": content or ""},
    )
    return SimpleNamespace(choices=[SimpleNamespace(message=msg)])


def test_chat_tool_calling(client, monkeypatch):
    script = [
        _resp(tool_calls=[_tool_call("create_incident", {
            "issue_type": "electrical", "location": "Lab 3", "description": "Lights flickering"})]),
        _resp(content="Created INC-0001."),
    ]

    class FakeOpenAI:
        def __init__(self, **kwargs):
            self.chat = SimpleNamespace(completions=SimpleNamespace(create=lambda **kw: script.pop(0)))

    monkeypatch.setattr(llm_service, "OpenAI", FakeOpenAI)
    r = client.post("/chat", json={"messages": [{"role": "user", "content": "Lights flicker in Lab 3"}]})
    assert r.status_code == 200
    data = r.json()
    assert data["reply"] == "Created INC-0001."
    assert data["actions"][0]["tool"] == "create_incident"
    assert client.get("/incidents").json()[0]["location"] == "Lab 3"
