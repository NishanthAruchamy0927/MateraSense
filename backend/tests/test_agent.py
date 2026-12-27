"""Ward assistant: every test uses a fake transport, so nothing here contacts Google."""
import json

import httpx
import pytest
from pydantic import SecretStr

from app.core.config import settings
from app.models.models import AuditLog, FollowUpTask, Patient
from app.services import agent_service
from conftest import make_obs, make_patient

KEY = "test-key-not-real"
real_client = httpx.Client


def text(value):
    return {"candidates": [{"content": {"role": "model", "parts": [{"text": value}]}, "finishReason": "STOP"}]}


def call(name, args=None, call_id="c1"):
    part = {"functionCall": {"id": call_id, "name": name, "args": args or {}}, "thoughtSignature": f"sig-{call_id}"}
    return {"candidates": [{"content": {"role": "model", "parts": [part]}, "finishReason": "STOP"}]}


@pytest.fixture()
def gemini(monkeypatch):
    """Queue scripted Gemini answers; returns (queue, received requests)."""
    queue, seen = [], []

    def handler(request):
        seen.append(request)
        item = queue.pop(0)
        if isinstance(item, Exception):
            raise item
        return item if isinstance(item, httpx.Response) else httpx.Response(200, json=item)

    monkeypatch.setattr(settings, "GEMINI_API_KEY", SecretStr(KEY))
    monkeypatch.setattr(agent_service.httpx, "Client", lambda: real_client(transport=httpx.MockTransport(handler)))
    return queue, seen


def ask(client, question="hi", **extra):
    return client.post("/api/v1/agent/chat", json={"messages": [{"role": "user", "text": question}], **extra})


def tool_result(request):
    return json.loads(request.content)["contents"][-1]["parts"][0]["functionResponse"]


def test_without_a_key_the_assistant_is_off(api_client, monkeypatch):
    monkeypatch.setattr(settings, "GEMINI_API_KEY", None)
    assert api_client.get("/api/v1/agent/status").json()["configured"] is False
    res = ask(api_client)
    assert res.status_code == 503 and "GEMINI_API_KEY" in res.json()["detail"]


def test_lookup_round_trip_preserves_signature_and_call_id(api_client, gemini):
    queue, seen = gemini
    p = make_patient(api_client, "MS-T-001", "LR-01")
    make_obs(api_client, p["id"], fetal_heart_rate=147, clinician_notes="PRIVATE NOTE", recorded_by="Nurse Secret")
    queue += [call("get_patient", {"patient": "lr-01"}), text("FHR 147 bpm.")]
    res = ask(api_client, "How is bed 1?")
    assert res.status_code == 200, res.text
    assert res.json() == {"reply": "FHR 147 bpm.", "actions": [], "tools_used": ["get_patient"]}

    assert seen[0].headers["x-goog-api-key"] == KEY and KEY not in str(seen[0].url)
    follow_up = json.loads(seen[1].content)["contents"]
    assert follow_up[1]["parts"][0]["thoughtSignature"] == "sig-c1"
    assert follow_up[2]["role"] == "user"
    result = tool_result(seen[1])
    assert result["id"] == "c1"
    assert result["response"]["recent_observations_newest_first"][0]["fetal_heart_rate_bpm"] == 147
    sent = seen[1].content.decode()
    for private in ("PRIVATE NOTE", "Nurse Secret", "Synthetic MS-T-001", p["id"]):
        assert private not in sent


def test_rows_not_marked_synthetic_are_never_sent(api_client, gemini):
    queue, seen = gemini
    p = make_patient(api_client, "REAL-001", "LR-09")
    with api_client.session_factory() as db:
        db.get(Patient, p["id"]).is_synthetic = False
        db.commit()
    queue += [call("get_patient", {"patient": "REAL-001"}), call("get_ward_overview", call_id="c2"), text("None.")]
    assert ask(api_client).status_code == 200
    assert "error" in tool_result(seen[1])["response"]
    assert tool_result(seen[2])["response"]["patients_in_demo_priority_order"] == []


def test_task_is_only_proposed_never_saved(api_client, gemini):
    queue, _ = gemini
    p = make_patient(api_client)
    queue += [call("propose_follow_up_task", {"title": "Repeat BP", "patient": "MS-T-001", "due_in_minutes": 30}), text("Draft ready.")]
    action = ask(api_client).json()["actions"][0]
    assert action["type"] == "propose_task" and action["patient_id"] == p["id"] and action["due_in_minutes"] == 30
    with api_client.session_factory() as db:
        assert db.query(FollowUpTask).count() == 0


def test_open_page_only_returns_known_app_paths(api_client, gemini):
    queue, seen = gemini
    p = make_patient(api_client)
    queue += [
        call("open_page", {"page": "https://evil.example"}),
        call("open_page", {"page": "patients", "patient": "MS-T-001"}, "c2"),
        text("Here."),
    ]
    actions = ask(api_client).json()["actions"]
    assert "error" in tool_result(seen[1])["response"]
    assert [a["path"] for a in actions] == [f"/patients/{p['id']}"]


@pytest.mark.parametrize("name,args", [("list_alerts", {"status": "open"}), ("list_follow_up_tasks", {}), ("get_ward_overview", {})])
def test_list_tools_run(api_client, gemini, name, args):
    queue, seen = gemini
    p = make_patient(api_client)
    make_obs(api_client, p["id"], fetal_heart_rate=90)
    api_client.post("/api/v1/tasks", json={"title": "Check", "patient_id": p["id"]})
    queue += [call(name, args), text("ok")]
    assert ask(api_client).status_code == 200
    response = tool_result(seen[1])["response"]
    assert "error" not in response and "MS-T-001" in json.dumps(response)


@pytest.mark.parametrize("failure,status,fragment", [
    (httpx.Response(400, json={"error": {"status": "INVALID_ARGUMENT", "message": "API key not valid."}}), 502, "API key"),
    (httpx.Response(404, json={"error": {}}), 502, "GEMINI_MODEL"),
    (httpx.Response(429, json={"error": {}}), 429, "limit"),
    (httpx.Response(503, text="busy"), 502, "unavailable"),
    (httpx.ConnectTimeout("slow"), 504, "too long"),
    (httpx.ConnectError("down"), 502, "internet"),
    ({"promptFeedback": {"blockReason": "SAFETY"}}, 502, "rephrasing"),
])
def test_failures_are_explained_without_leaking(api_client, gemini, failure, status, fragment):
    gemini[0].append(failure)
    res = ask(api_client)
    assert res.status_code == status and fragment in res.json()["detail"] and KEY not in res.text


def test_endless_tool_calls_are_stopped(api_client, gemini):
    queue, seen = gemini
    queue += [call("get_ward_overview")] * (agent_service.MAX_ROUNDS + 3)
    assert ask(api_client).status_code == 502
    assert len(seen) == agent_service.MAX_ROUNDS


def test_audit_records_use_but_not_the_conversation(api_client, gemini):
    gemini[0].append(text("SECRET ANSWER"))
    ask(api_client, "SECRET QUESTION")
    with api_client.session_factory() as db:
        row = db.query(AuditLog).filter(AuditLog.action == "agent.chat").one()
        assert row.outcome == "success" and "SECRET" not in json.dumps(row.details)


def test_request_validation_and_access_token(api_client, gemini, monkeypatch):
    bad = {"messages": [{"role": "assistant", "text": "hello"}]}
    assert api_client.post("/api/v1/agent/chat", json=bad).status_code == 422
    monkeypatch.setattr(settings, "API_ACCESS_TOKEN", "tok")
    assert ask(api_client).status_code == 401
    assert api_client.get("/api/v1/agent/status").status_code == 401
