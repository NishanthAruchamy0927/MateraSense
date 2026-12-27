from datetime import timedelta

from app.core.time_utils import utc_now
from conftest import make_obs, make_patient


def _alert_for_critical_fhr(client):
    p = make_patient(client)
    r = make_obs(client, p["id"], fetal_heart_rate=96)
    crit = [a for a in r["generated_alerts"] if a["category"] == "critical_review"]
    assert crit, "a configured critical FHR threshold crossing must create a critical alert"
    return p, crit[0]


def test_alert_full_lifecycle_and_history(api_client):
    p, alert = _alert_for_critical_fhr(api_client)
    assert alert["status"] == "active"
    ack = api_client.post(f"/api/v1/alerts/{alert['id']}/acknowledge", json={"acknowledged_by": "RN-A"})
    assert ack.status_code == 200 and ack.json()["status"] == "acknowledged"
    res = api_client.post(f"/api/v1/alerts/{alert['id']}/resolve", json={"resolved_by": "RN-A", "resolution_notes": "Reviewed"})
    assert res.status_code == 200 and res.json()["status"] == "resolved"

    detail = api_client.get(f"/api/v1/alerts/{alert['id']}").json()
    kinds = [h["event_type"] for h in detail["history"]]
    assert kinds == ["alert_triggered", "alert_acknowledged", "alert_resolved"]
    assert detail["supporting_observation"]["fetal_heart_rate"] == 96
    assert detail["is_validated_clinical_alarm"] is False
    assert "not a validated alarm" in detail["generated_by"].lower()


def test_cannot_acknowledge_twice_or_reopen_resolved_alert(api_client):
    _, alert = _alert_for_critical_fhr(api_client)
    url = f"/api/v1/alerts/{alert['id']}"
    assert api_client.post(url + "/acknowledge", json={"acknowledged_by": "RN-A"}).status_code == 200
    assert api_client.post(url + "/acknowledge", json={"acknowledged_by": "RN-B"}).status_code == 409
    assert api_client.post(url + "/resolve", json={"resolved_by": "RN-A"}).status_code == 200
    # A resolved alert must not be re-acknowledged, re-resolved or escalated
    assert api_client.post(url + "/acknowledge", json={"acknowledged_by": "RN-B"}).status_code == 409
    assert api_client.post(url + "/resolve", json={"resolved_by": "RN-B"}).status_code == 409
    assert api_client.post(url + "/escalate", json={"actor": "RN-B"}).status_code == 409
    final = api_client.get(url).json()
    assert final["status"] == "resolved" and final["acknowledged_by"] == "RN-A"


def test_alert_wording_is_not_a_clinical_recommendation(api_client):
    _, alert = _alert_for_critical_fhr(api_client)
    assert "recommended" not in alert["explanation"].lower()
    assert "not a validated alarm" in alert["explanation"].lower()


def test_get_endpoints_do_not_create_alerts(api_client):
    make_patient(api_client, hours_ago=5)  # no observations, long overdue
    assert api_client.get("/api/v1/alerts").json() == []
    assert api_client.get("/api/v1/patients").status_code == 200
    assert api_client.get("/api/v1/alerts").json() == []  # still nothing: reads are pure


def test_explicit_sweep_creates_overdue_alert_once(api_client):
    make_patient(api_client, hours_ago=5)
    assert api_client.post("/api/v1/monitoring/sweep").json() == {"alerts_created": 1}
    assert api_client.post("/api/v1/monitoring/sweep").json() == {"alerts_created": 0}
    alerts = api_client.get("/api/v1/alerts").json()
    assert [a["category"] for a in alerts] == ["observation_overdue"]


def test_new_observation_auto_resolves_overdue_alert(api_client):
    p = make_patient(api_client, hours_ago=5)
    api_client.post("/api/v1/monitoring/sweep")
    make_obs(api_client, p["id"])
    overdue = [a for a in api_client.get("/api/v1/alerts").json() if a["category"] == "observation_overdue"]
    assert overdue and overdue[0]["status"] == "resolved"


def test_handover_cannot_be_completed_twice(api_client):
    make_patient(api_client)
    h = api_client.post("/api/v1/handovers/generate", json={"outgoing_staff_id": "RN-A", "incoming_staff_id": "RN-B"}).json()
    receipt = {"received_by": "RN-B"}
    assert api_client.post(f"/api/v1/handovers/{h['id']}/receipt", json=receipt).status_code == 200
    assert api_client.post(f"/api/v1/handovers/{h['id']}/receipt", json=receipt).status_code == 409
    events = api_client.get(f"/api/v1/patients/{api_client.get('/api/v1/patients').json()[0]['id']}/timeline").json()
    assert sum(1 for e in events if e["event_type"] == "handover") == 1  # no duplicate audit events


def test_alert_rule_metadata_is_exposed_and_approval_is_unverified(api_client):
    _, alert = _alert_for_critical_fhr(api_client)
    metadata = alert["rule_metadata"]
    assert metadata["rule_id"] == "FHR-CRITICAL-LOW-HIGH"
    assert metadata["unit"] == "bpm"
    assert metadata["approval_status"] == "UNVERIFIED — DEMONSTRATION RULE ONLY"
    assert metadata["source_status"] == "NO AUTHORITATIVE SOURCE IDENTIFIED"
    assert metadata["parameters"]["observed"] == 96


def test_duplicate_detection_includes_temperature_and_contractions(api_client):
    p = make_patient(api_client)
    first = make_obs(api_client, p["id"], temperature_c=37.1, contractions_per_10min=4)
    second = make_obs(api_client, p["id"], temperature_c=37.2, contractions_per_10min=4)
    assert first["observation"]["id"] != second["observation"]["id"]


def test_alert_fatigue_report_counts_synthetic_workload(api_client):
    p = make_patient(api_client)
    r = make_obs(api_client, p["id"], fetal_heart_rate=96)
    alert = r["generated_alerts"][0]
    api_client.post(f"/api/v1/alerts/{alert['id']}/acknowledge", json={"acknowledged_by": "RN-A"})
    api_client.post(f"/api/v1/alerts/{alert['id']}/escalate", json={"actor": "RN-A", "reason": "Synthetic review"})
    res = api_client.get("/api/v1/alerts/fatigue")
    assert res.status_code == 200
    body = res.json()
    assert body["designation"] == "synthetic-research-metrics"
    assert body["clinical_measure"] is False
    assert body["alert_counts"]["total"] >= 1
    assert body["alert_counts"]["acknowledged"] >= 1
    assert body["alert_counts"]["escalated"] >= 1
    assert body["acknowledgment"]["counted"] >= 1


def test_stage51a_synthetic_end_to_end_demo_chain(api_client):
    p = make_patient(api_client)
    observation = make_obs(api_client, p["id"], fetal_heart_rate=96)
    alert = next(a for a in observation["generated_alerts"] if a["category"] == "critical_review")
    ack = api_client.post(f"/api/v1/alerts/{alert['id']}/acknowledge", json={"acknowledged_by": "RN-DEMO"})
    assert ack.status_code == 200
    handover = api_client.post("/api/v1/handovers/generate", json={
        "patient_id": p["id"],
        "outgoing_staff_id": "RN-DEMO-A",
        "incoming_staff_id": "RN-DEMO-B",
        "save_draft": True,
    })
    assert handover.status_code == 200
    complete = api_client.post(f"/api/v1/handovers/{handover.json()['id']}/complete", json={
        "outgoing_staff_id": "RN-DEMO-A",
        "incoming_staff_id": "RN-DEMO-B",
    })
    assert complete.status_code == 200
    assert complete.json()["status"] == "completed"
    detail = api_client.get(f"/api/v1/alerts/{alert['id']}").json()
    assert detail["supporting_observation"]["fetal_heart_rate"] == 96
    assert detail["acknowledged_by"] == "RN-DEMO"
    assert detail["rule_metadata"]["rule_id"] == "FHR-CRITICAL-LOW-HIGH"


def test_manual_alert_has_explicit_manual_rule_metadata(api_client):
    p = make_patient(api_client)
    res = api_client.post("/api/v1/alerts", json={
        "patient_id": p["id"],
        "category": "urgent_review",
        "severity": "high",
        "triggering_observation": "Manual synthetic review",
        "explanation": "Synthetic manual alert",
    })
    assert res.status_code == 201
    metadata = res.json()["rule_metadata"]
    assert metadata["rule_id"] == "MANUAL-API"
    assert metadata["approval_status"] == "UNVERIFIED — MANUAL ALERT"


def test_follow_up_task_lifecycle_and_handover_integration(api_client):
    p = make_patient(api_client)
    obs = make_obs(api_client, p["id"], fetal_heart_rate=96)
    alert = next(a for a in obs["generated_alerts"] if a["category"] == "critical_review")
    due = (utc_now() + timedelta(hours=1)).isoformat()
    created = api_client.post("/api/v1/tasks", json={
        "patient_id": p["id"],
        "alert_id": alert["id"],
        "title": "Repeat observation review",
        "description": "Synthetic follow-up only",
        "owner": "RN-A",
        "due_at": due,
        "source_type": "alert",
        "source_id": alert["id"],
    })
    assert created.status_code == 201
    task = created.json()
    assert task["status"] == "open"
    assert task["patient_identifier"] == p["patient_identifier"]

    listing = api_client.get("/api/v1/tasks", params={"status": "open", "patient_id": p["id"]})
    assert listing.status_code == 200 and len(listing.json()) == 1

    handover = api_client.post("/api/v1/handovers/generate", json={
        "patient_id": p["id"], "outgoing_staff_id": "RN-A", "incoming_staff_id": "RN-B"
    }).json()
    assert any("Repeat observation review" in action for action in handover["summary_data"]["patients"][0]["pending_actions"])

    complete = api_client.post(f"/api/v1/tasks/{task['id']}/complete", json={"completed_by": "RN-B"})
    assert complete.status_code == 200
    assert complete.json()["status"] == "completed"


def test_follow_up_task_validation(api_client):
    assert api_client.post("/api/v1/tasks", json={"title": "x", "owner": "RN-A"}).status_code == 422
    missing = api_client.post("/api/v1/tasks", json={"patient_id": "missing", "title": "Repeat review", "owner": "RN-A"})
    assert missing.status_code == 404


def test_handover_summary_is_generated_only_from_stored_records(api_client):
    p = make_patient(api_client)
    make_obs(api_client, p["id"], fetal_heart_rate=141, maternal_pulse=88)
    h = api_client.post("/api/v1/handovers/generate", json={"outgoing_staff_id": "RN-A", "incoming_staff_id": "RN-B"}).json()
    assert "FHR 141" in h["summary_text"] and "Pulse 88" in h["summary_text"]
    assert p["patient_identifier"] in h["summary_text"]


def test_handover_receipt_freezes_multi_patient_clinical_snapshot(api_client):
    p1 = make_patient(api_client, identifier="MS-HO-SNAP-001", bed="LR-21")
    p2 = make_patient(api_client, identifier="MS-HO-SNAP-002", bed="LR-22")
    obs1 = make_obs(api_client, p1["id"], fetal_heart_rate=96, maternal_pulse=91)
    obs2 = make_obs(api_client, p2["id"], fetal_heart_rate=142, maternal_pulse=84)
    alert1 = next(a for a in obs1["generated_alerts"] if a["category"] == "critical_review")
    ack = api_client.post(
        f"/api/v1/alerts/{alert1['id']}/acknowledge",
        json={"acknowledged_by": "RN-OUT"},
    )
    assert ack.status_code == 200
    alert2 = api_client.post("/api/v1/alerts", json={
        "patient_id": p2["id"],
        "category": "urgent_review",
        "severity": "high",
        "triggering_observation": "Synthetic unresolved review marker",
        "explanation": "Synthetic handover test only",
    })
    assert alert2.status_code == 201
    task = api_client.post("/api/v1/tasks", json={
        "patient_id": p1["id"],
        "alert_id": alert1["id"],
        "title": "Synthetic follow-up review",
        "owner": "RN-IN",
        "due_at": (utc_now() + timedelta(hours=1)).isoformat(),
    })
    assert task.status_code == 201

    generated = api_client.post("/api/v1/handovers/generate", json={
        "outgoing_staff_id": "RN-OUT",
        "incoming_staff_id": "RN-IN",
        "shift_label": "Night shift 19:00-07:00",
        "handover_notes": "Synthetic note for receipt review.",
        "outstanding_actions": ["Check that the demo record synchronized."],
    })
    assert generated.status_code == 200, generated.text
    handover = generated.json()
    assert handover["status"] == "draft"
    patients = handover["summary_data"]["patients"]
    assert {p["patient_id"] for p in patients} == {p1["id"], p2["id"]}
    first = next(p for p in patients if p["patient_id"] == p1["id"])
    second = next(p for p in patients if p["patient_id"] == p2["id"])
    assert first["latest_observation"]["recorded_at"]
    assert first["recent_observations"][0]["recorded_at"] == first["latest_observation"]["recorded_at"]
    acknowledged_alert = next(a for a in first["active_alerts"] if a["id"] == alert1["id"])
    assert acknowledged_alert["status"] == "acknowledged"
    assert acknowledged_alert["acknowledged_by"] == "RN-OUT"
    assert first["open_tasks"][0]["title"] == "Synthetic follow-up review"
    assert first["open_tasks"][0]["owner"] == "RN-IN"
    assert first["open_tasks"][0]["due_at"]
    assert any(a["id"] == alert2.json()["id"] and a["status"] == "active" for a in second["active_alerts"])
    assert handover["summary_data"]["shift_label"] == "Night shift 19:00-07:00"
    assert handover["summary_data"]["handover_notes"] == "Synthetic note for receipt review."
    assert handover["summary_data"]["outstanding_actions"] == ["Check that the demo record synchronized."]

    wrong_identity = api_client.post(
        f"/api/v1/handovers/{handover['id']}/receipt",
        json={"received_by": "RN-OTHER"},
    )
    assert wrong_identity.status_code == 409
    assert api_client.get(f"/api/v1/handovers/{handover['id']}").json()["status"] == "draft"

    received = api_client.post(
        f"/api/v1/handovers/{handover['id']}/receipt",
        json={"received_by": "RN-IN"},
    )
    assert received.status_code == 200, received.text
    confirmed = received.json()
    assert confirmed["status"] == "completed"
    assert confirmed["received_by"] == "RN-IN"
    assert confirmed["received_at"]
    assert confirmed["completed_at"] == confirmed["received_at"]
    assert confirmed["confirmed_snapshot"] == confirmed["summary_data"]

    assert api_client.post(
        f"/api/v1/handovers/{handover['id']}/receipt",
        json={"received_by": "RN-IN"},
    ).status_code == 409
    assert api_client.post(
        f"/api/v1/handovers/{handover['id']}/complete",
        json={"incoming_staff_id": "RN-IN"},
    ).status_code == 409
    assert api_client.post(f"/api/v1/tasks/{task.json()['id']}/complete", json={"completed_by": "RN-IN"}).status_code == 200
    assert api_client.post(
        f"/api/v1/alerts/{alert1['id']}/resolve",
        json={"resolved_by": "RN-IN", "resolution_notes": "Synthetic post-receipt change"},
    ).status_code == 200

    historical = api_client.get(f"/api/v1/handovers/{handover['id']}")
    assert historical.status_code == 200
    assert historical.json()["received_by"] == "RN-IN"
    assert historical.json()["received_at"] == confirmed["received_at"]
    assert historical.json()["confirmed_snapshot"] == confirmed["confirmed_snapshot"]
    assert historical.json()["summary_data"] == confirmed["summary_data"]
    history = api_client.get("/api/v1/handovers").json()
    assert any(row["id"] == handover["id"] for row in history)


def test_handover_receipt_requires_incoming_identity_and_valid_handover(api_client):
    h = api_client.post("/api/v1/handovers/generate", json={
        "outgoing_staff_id": "RN-OUT",
        "incoming_staff_id": "RN-IN",
        "shift_label": " ",
    })
    assert h.status_code == 422
    h = api_client.post("/api/v1/handovers/generate", json={
        "outgoing_staff_id": "RN-OUT",
        "incoming_staff_id": "RN-IN",
    })
    assert h.status_code == 200
    assert api_client.post(f"/api/v1/handovers/{h.json()['id']}/receipt", json={}).status_code == 422
    assert api_client.post(f"/api/v1/handovers/{h.json()['id']}/complete", json={}).status_code == 422
