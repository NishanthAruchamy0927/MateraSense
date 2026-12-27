from datetime import timedelta

import pytest

from app.core.config import settings
from app.core.time_utils import utc_now
from conftest import make_obs, make_patient


def test_research_assessment_is_transparent_and_makes_no_prediction(api_client):
    p = make_patient(api_client)
    for i, fhr in enumerate([140, 138, 136, 134]):
        make_obs(api_client, p["id"], minutes_ago=100 - i * 25, fetal_heart_rate=fhr, maternal_pulse=80 + i)
    r = api_client.get(f"/api/v1/patients/{p['id']}/research-assessment").json()
    assert r["model"]["trained"] is False and r["model"]["validated"] is False
    assert "experimental" in r["label"].lower()
    for forbidden in ("risk_score", "probability", "prediction", "diagnosis", "recommendation"):
        assert forbidden not in r
    fhr = next(t for t in r["trends"] if t["parameter"] == "fetal_heart_rate")
    assert fhr["n"] == 4 and fhr["first"] == 140 and fhr["last"] == 134 and fhr["change"] == -6
    assert fhr["slope_per_hour"] < 0
    assert any("not" in x.lower() and "validated" in x.lower() for x in r["limitations"])


def test_trend_requires_three_points(api_client):
    p = make_patient(api_client)
    make_obs(api_client, p["id"], minutes_ago=30, fetal_heart_rate=140)
    make_obs(api_client, p["id"], minutes_ago=10, fetal_heart_rate=141)
    r = api_client.get(f"/api/v1/patients/{p['id']}/research-assessment").json()
    assert next(t for t in r["trends"] if t["parameter"] == "fetal_heart_rate")["insufficient_data"] is True


def test_rule_trace_matches_the_alerts_actually_generated(api_client):
    p = make_patient(api_client)
    result = make_obs(api_client, p["id"], minutes_ago=2, fetal_heart_rate=96, systolic_bp=124, diastolic_bp=80)
    r = api_client.get(f"/api/v1/patients/{p['id']}/research-assessment").json()
    crossed = {(t["parameter"], t["rule_key"]) for t in r["demo_rule_trace"] if t["crossed"]}
    assert ("FHR", "fhr_critical_low_bpm") in crossed
    assert not any(k[0] == "Systolic BP" for k in crossed)  # normal BP crosses nothing
    assert any(a["category"] == "critical_review" for a in result["generated_alerts"])
    for t in r["demo_rule_trace"]:
        assert "rule_key" in t and "threshold" in t  # every comparison is inspectable


def test_trace_follows_edited_demo_configuration(api_client):
    p = make_patient(api_client)
    make_obs(api_client, p["id"], minutes_ago=2, fetal_heart_rate=108)
    r1 = api_client.get(f"/api/v1/patients/{p['id']}/research-assessment").json()
    assert any(t["crossed"] and t["rule_key"] == "fhr_urgent_low_bpm" for t in r1["demo_rule_trace"])
    api_client.put("/api/v1/settings", json={"demo_alerts": {"fhr_urgent_low_bpm": 105}})
    r2 = api_client.get(f"/api/v1/patients/{p['id']}/research-assessment").json()
    assert not any(t["crossed"] and t["rule_key"] == "fhr_urgent_low_bpm" for t in r2["demo_rule_trace"])


def test_gaps_are_reported_and_missing_data_not_treated_as_normal(api_client):
    p = make_patient(api_client, stage="active_first", hours_ago=6)
    make_obs(api_client, p["id"], minutes_ago=200, fetal_heart_rate=140)
    make_obs(api_client, p["id"], minutes_ago=20, fetal_heart_rate=141)
    r = api_client.get(f"/api/v1/patients/{p['id']}/research-assessment?window_hours=4").json()
    dc = r["data_completeness"]
    assert dc["expected_interval_minutes"] == 30 and "demonstration" in dc["interval_source"]
    assert any(g["minutes"] > 150 for g in dc["gaps"])
    assert dc["parameter_coverage"]["maternal_pulse"]["missing"] == 2


def test_research_assessment_404_and_window_validation(api_client):
    assert api_client.get("/api/v1/patients/none/research-assessment").status_code == 404
    p = make_patient(api_client)
    assert api_client.get(f"/api/v1/patients/{p['id']}/research-assessment?window_hours=99").status_code == 422


# ------------------------------------------------------------------ platform: security, pagination, export
def test_access_token_enforced_when_configured(api_client, monkeypatch):
    monkeypatch.setattr(settings, "API_ACCESS_TOKEN", "s3cret-token-for-test")
    assert api_client.get("/api/v1/health").status_code == 200  # probe stays open
    assert api_client.get("/api/v1/patients").status_code == 401
    assert api_client.get("/api/v1/patients", headers={"Authorization": "Bearer wrong"}).status_code == 401
    assert api_client.get("/api/v1/system/info", headers={"Authorization": "Bearer s3cret-token-for-test"}).status_code == 200
    ok = api_client.get("/api/v1/patients", headers={"Authorization": "Bearer s3cret-token-for-test"})
    assert ok.status_code == 200


def test_no_token_configured_means_open_demo_mode_and_it_is_reported(api_client):
    info = api_client.get("/api/v1/system/info").json()
    assert info["access_control"]["enabled"] is False
    assert "controlled demo" in info["access_control"]["mode"]


def test_system_info_is_honest_about_maturity(api_client):
    info = api_client.get("/api/v1/system/info").json()
    assert "not approved for clinical deployment" in info["disclaimer"].lower()
    by_name = {f["feature"]: f for f in info["feature_maturity"]}
    assert all(f["clinically_validated"] is False for f in info["feature_maturity"])
    assert by_name["Automated CTG digitisation / interpretation"]["status"] == "not_implemented"
    assert by_name["Trained predictive / early-warning ML model"]["status"] == "not_implemented"
    assert info["database"]["protected_incident_database"] is False
    assert info["database"]["file_name"] != "maternasense.db"


def test_pagination_headers_and_limits(api_client):
    for i in range(5):
        make_patient(api_client, f"MS-P-{i:03d}", f"B-{i}")
    r = api_client.get("/api/v1/patients?limit=2&offset=1")
    assert r.status_code == 200 and len(r.json()) == 2
    assert r.headers["x-total-count"] == "5"
    assert api_client.get("/api/v1/patients?limit=0").status_code == 422
    assert api_client.get("/api/v1/patients?limit=9999").status_code == 422


def test_search_treats_wildcards_literally(api_client):
    make_patient(api_client, "MS-ABC-001", "LR-1")
    make_patient(api_client, "MS-XYZ-002", "LR-2")
    assert len(api_client.get("/api/v1/patients?search=%25").json()) == 0  # '%' is not a wildcard
    assert len(api_client.get("/api/v1/patients?search=ABC").json()) == 1


def test_duplicate_patient_identifier_conflicts(api_client):
    make_patient(api_client, "MS-DUP-001")
    res = api_client.post("/api/v1/patients", json={"patient_identifier": "MS-DUP-001", "display_label": "Dup", "bed_number": "X"})
    assert res.status_code == 409


def test_patient_input_validation(api_client):
    bad = {"patient_identifier": "x", "display_label": "", "bed_number": "", "gravida": 99, "gestational_age_weeks": 5}
    assert api_client.post("/api/v1/patients", json=bad).status_code == 422


def test_no_hard_delete_route_exists_archive_via_status(api_client):
    p = make_patient(api_client)
    assert api_client.delete(f"/api/v1/patients/{p['id']}").status_code == 405
    res = api_client.patch(f"/api/v1/patients/{p['id']}", json={"status": "discharged"})
    assert res.status_code == 200 and res.json()["status"] == "discharged"
    assert api_client.get(f"/api/v1/patients/{p['id']}").status_code == 200  # archived, never deleted


def test_export_contains_all_tables_and_is_audited(api_client):
    p = make_patient(api_client)
    make_obs(api_client, p["id"], fetal_heart_rate=96)
    res = api_client.get("/api/v1/export")
    assert res.status_code == 200 and "attachment" in res.headers["content-disposition"]
    body = res.json()
    assert body["counts"]["patients"] == 1 and body["counts"]["observations"] == 1 and body["counts"]["alerts"] >= 1
    assert "not approved for clinical deployment" in body["disclaimer"].lower()
    assert "data.export" in [a["action"] for a in api_client.get("/api/v1/audit").json()]


def test_audit_trail_records_mutations_with_actor(api_client):
    r = api_client.post("/api/v1/patients", headers={"X-Actor": "RN-AUDIT"},
                        json={"patient_identifier": "MS-AUD-001", "display_label": "Aud", "bed_number": "A1"})
    assert r.status_code == 201
    row = next(a for a in api_client.get("/api/v1/audit").json() if a["action"] == "patient.create")
    assert row["actor"] == "RN-AUDIT" and row["entity_id"] == r.json()["id"]
    assert "display_label" not in str(row["details"])  # no clinical payloads in audit details


def test_cors_rejects_unlisted_origin(api_client):
    res = api_client.get("/api/v1/health", headers={"Origin": "http://evil.example"})
    assert "access-control-allow-origin" not in {k.lower() for k in res.headers}


def test_security_headers_present(api_client):
    h = api_client.get("/api/v1/health").headers
    assert h["x-content-type-options"] == "nosniff" and h["x-frame-options"] == "DENY"


def test_warnings_require_explicit_confirmation_by_default(api_client):
    """Fail-closed: omitting allow_warnings must NOT bypass the data-quality confirmation gate."""
    from datetime import timedelta

    p = make_patient(api_client)
    stale = (utc_now() - timedelta(minutes=150)).isoformat()  # retrospective entry -> warning
    body = {"fetal_heart_rate": 140, "recorded_at": stale}
    r = api_client.post(f"/api/v1/patients/{p['id']}/observations", json=body)
    assert r.status_code == 422 and "confirmation" in r.json()["detail"]["message"].lower()
    assert api_client.get(f"/api/v1/patients/{p['id']}/observations").json() == []
    ok = api_client.post(f"/api/v1/patients/{p['id']}/observations", json={**body, "allow_warnings": True})
    assert ok.status_code == 201 and ok.json()["validation"]["status"] == "warning"
