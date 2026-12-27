"""Stage 5: executable evidence for the security assessment (reports/SECURITY_AND_PRIVACY_ASSESSMENT.md).

These tests describe CURRENT behaviour, including documented limitations; a passing test is not a claim of
security. Everything runs against the disposable ``api_client`` database."""
import re

import pytest
from fastapi.routing import APIRoute

from app.core.config import settings
from app.main import app
from conftest import make_patient

TOKEN = "unit-test-token-0123456789"
PUBLIC = {"/api/v1/health"}


def _concrete(path):
    return re.sub(r"\{[^}]+\}", "00000000-0000-0000-0000-000000000000", path)


def _api_routes():
    for r in app.routes:
        if isinstance(r, APIRoute) and r.path.startswith("/api/v1"):
            for m in r.methods - {"HEAD", "OPTIONS"}:
                yield m, r.path


def test_every_api_route_requires_the_token_when_enabled(api_client, monkeypatch):
    monkeypatch.setattr(settings, "API_ACCESS_TOKEN", TOKEN)
    open_routes = []
    for method, path in _api_routes():
        r = api_client.request(method, _concrete(path), json={})
        if r.status_code != 401 and path not in PUBLIC:
            open_routes.append((method, path, r.status_code))
    assert open_routes == [], f"routes reachable without a token: {open_routes}"
    assert api_client.get("/api/v1/health").status_code == 200  # intentionally public (connectivity probe)


@pytest.mark.parametrize("header", ["", "Bearer", "Bearer ", "bearer wrong", f"Basic {TOKEN}", f"Bearer {TOKEN}x", f"Bearer x{TOKEN}",
                                    f"Bearer {TOKEN[:-1]}", TOKEN])
def test_wrong_or_malformed_credentials_are_rejected(api_client, monkeypatch, header):
    monkeypatch.setattr(settings, "API_ACCESS_TOKEN", TOKEN)
    r = api_client.get("/api/v1/patients", headers={"Authorization": header} if header else {})
    assert r.status_code == 401 and r.headers.get("www-authenticate") == "Bearer"


def test_correct_token_is_accepted_and_scheme_is_case_insensitive(api_client, monkeypatch):
    monkeypatch.setattr(settings, "API_ACCESS_TOKEN", TOKEN)
    assert api_client.get("/api/v1/patients", headers={"Authorization": f"Bearer {TOKEN}"}).status_code == 200
    assert api_client.get("/api/v1/patients", headers={"Authorization": f"bearer {TOKEN}"}).status_code == 200


def test_token_is_never_echoed_in_error_bodies(api_client, monkeypatch):
    monkeypatch.setattr(settings, "API_ACCESS_TOKEN", TOKEN)
    r = api_client.get("/api/v1/patients", headers={"Authorization": "Bearer nope"})
    assert TOKEN not in r.text and "nope" not in r.text


def test_actor_is_self_declared_and_spoofable_known_limitation(api_client):
    """X-Actor is an unauthenticated header. Anyone able to call the API can attribute actions to any name."""
    c = api_client
    r = c.post("/api/v1/patients", json={"patient_identifier": "MS-S-001", "display_label": "Synthetic S", "bed_number": "B1",
                                         "labour_stage": "latent"}, headers={"X-Actor": "Dr. Somebody Else"})
    assert r.status_code == 201
    audit = c.get("/api/v1/audit").json()
    row = next(a for a in audit if a["action"] == "patient.create")
    assert row["actor"] == "Dr. Somebody Else" and row["actor_identity"] == "self_declared"


def test_cors_does_not_reflect_unlisted_origins(api_client):
    evil = api_client.options("/api/v1/patients", headers={"Origin": "https://evil.example", "Access-Control-Request-Method": "GET"})
    assert "access-control-allow-origin" not in {k.lower() for k in evil.headers}
    assert "DELETE" not in evil.headers.get("access-control-allow-methods", "")


def test_security_headers_present(api_client):
    h = api_client.get("/api/v1/health").headers
    assert h.get("x-frame-options") == "DENY"
    assert h.get("referrer-policy") == "no-referrer"
    assert h.get("permissions-policy") == "camera=(), microphone=(), geolocation=(), payment=()"
    assert h.get("cache-control") == "no-store"
    assert h.get("x-content-type-options") == "nosniff"
    assert h.get("x-operation-id")


def test_unhandled_error_does_not_leak_internals(api_client, monkeypatch):
    import app.api.routers as routers
    def boom(*a, **k):
        raise RuntimeError("secret internal path /srv/app/db.sqlite password=hunter2")
    monkeypatch.setattr(routers, "write_audit", boom)
    p = None
    try:
        r = api_client.post("/api/v1/patients", json={"patient_identifier": "MS-E-001", "display_label": "Synthetic E", "bed_number": "B1", "labour_stage": "latent"})
    except RuntimeError:
        r = None  # TestClient re-raises server errors; the real response body is checked below via a non-raising client
    from fastapi.testclient import TestClient
    quiet = TestClient(app, raise_server_exceptions=False)
    r = quiet.post("/api/v1/patients", json={"patient_identifier": "MS-E-002", "display_label": "Synthetic E", "bed_number": "B1", "labour_stage": "latent"})
    assert r.status_code == 500 and r.json() == {"detail": "Internal server error."}
    assert "hunter2" not in r.text and "/srv/app" not in r.text and "Traceback" not in r.text
    assert r.headers.get("permissions-policy") == "camera=(), microphone=(), geolocation=(), payment=()"
    assert r.headers.get("cache-control") == "no-store"


def test_error_responses_keep_privacy_headers(api_client):
    r = api_client.get("/api/v1/patients/not-a-real-patient")
    assert r.status_code == 404
    assert r.json() == {"detail": "Patient not found."}
    assert r.headers.get("x-content-type-options") == "nosniff"
    assert r.headers.get("permissions-policy") == "camera=(), microphone=(), geolocation=(), payment=()"
    assert r.headers.get("cache-control") == "no-store"


@pytest.mark.parametrize("needle", ["'; DROP TABLE patients; --", "%", "_", "\\", "\x00", "a" * 5000, "' OR '1'='1"])
def test_search_parameter_is_safe_against_injection_strings(api_client, needle):
    make_patient(api_client)
    r = api_client.get("/api/v1/patients", params={"search": needle})
    assert r.status_code in (200, 422), r.text
    assert api_client.get("/api/v1/patients").status_code == 200  # table still exists / data intact


def test_oversized_json_body_is_rejected_with_413(api_client):
    big = "x" * (3 * 1024 * 1024)
    r = api_client.post("/api/v1/patients", json={"patient_identifier": "MS-L-001", "display_label": "Synthetic L",
                                                  "bed_number": "B1", "labour_stage": "latent", "risk_notes": big})
    assert r.status_code == 413


def test_sync_batch_size_is_bounded(api_client):
    ops = [{"client_op_id": f"op-{i:06d}", "op_type": "observation.create", "queued_at": "2026-01-01T00:00:00Z", "payload": {}} for i in range(101)]
    assert api_client.post("/api/v1/sync/batch", json={"device_id": "device-x1", "operations": ops}).status_code == 422


def test_export_and_audit_are_protected_by_the_token(api_client, monkeypatch):
    monkeypatch.setattr(settings, "API_ACCESS_TOKEN", TOKEN)
    for path in ("/api/v1/export", "/api/v1/audit", "/api/v1/sync/receipts"):
        assert api_client.get(path).status_code == 401
