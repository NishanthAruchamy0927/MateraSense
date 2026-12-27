import uuid
from datetime import timedelta

import pytest
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from app.core.time_utils import utc_now
from app.models.models import Observation, SyncReceipt
from conftest import make_obs, make_patient

DEVICE = "device-test-01"


def _op(op_type, payload, base_status=None, minutes_ago=10, op_id=None):
    if op_type == "observation.create":
        payload.setdefault("allow_warnings", True)  # tests of the warning gate pass False explicitly
    return {
        "client_op_id": op_id or f"op-{uuid.uuid4()}",
        "op_type": op_type,
        "queued_at": (utc_now() - timedelta(minutes=minutes_ago)).isoformat(),
        "base_status": base_status,
        "payload": payload,
    }


def _sync(client, ops):
    res = client.post("/api/v1/sync/batch", json={"device_id": DEVICE, "operations": ops})
    assert res.status_code == 200, res.text
    return res.json()


def test_offline_observation_is_applied_with_original_timestamp(api_client):
    p = make_patient(api_client)
    op = _op("observation.create", {"patient_id": p["id"], "fetal_heart_rate": 138, "maternal_pulse": 84,
                                    "recorded_at": (utc_now() - timedelta(minutes=45)).isoformat()})
    out = _sync(api_client, [op])
    assert out["summary"] == {"applied": 1}
    obs = api_client.get(f"/api/v1/patients/{p['id']}/observations").json()
    assert len(obs) == 1
    # recorded_at reflects when it was taken offline, not when it was synced
    recorded = utc_now() - timedelta(minutes=45)
    assert abs((__import__("datetime").datetime.fromisoformat(obs[0]["recorded_at"]).replace(tzinfo=recorded.tzinfo) - recorded).total_seconds()) < 120


def test_replaying_the_same_operation_is_idempotent(api_client):
    p = make_patient(api_client)
    op = _op("observation.create", {"patient_id": p["id"], "fetal_heart_rate": 138})
    first = _sync(api_client, [op])
    second = _sync(api_client, [op])
    third = _sync(api_client, [op])
    assert first["results"][0]["status"] == "applied"
    assert second["results"][0]["status"] == "duplicate" and second["results"][0]["original_status"] == "applied"
    assert third["results"][0]["status"] == "duplicate"
    assert first["results"][0]["received_at"] == second["results"][0]["received_at"]
    with api_client.session_factory() as db:
        receipt = db.query(SyncReceipt).filter_by(client_op_id=op["client_op_id"]).one()
        assert receipt.observation_id == first["results"][0]["observation_id"]
        assert receipt.received_at is not None
    assert len(api_client.get(f"/api/v1/patients/{p['id']}/observations").json()) == 1


def test_offline_correction_is_append_only_audited_and_idempotent(api_client):
    p = make_patient(api_client)
    original_response = make_obs(api_client, p["id"], fetal_heart_rate=138)
    original_id = original_response["observation"]["id"]
    original_recorded_at = original_response["observation"]["recorded_at"]
    op = _op("observation.correct", {
        "patient_id": p["id"],
        "observation_id": original_id,
        "recorded_at": original_recorded_at,
        "fetal_heart_rate": 139,
        "recorded_by": "RN-DEMO-55",
        "correction_reason": "Transcription correction",
        "allow_warnings": True,
        "is_synthetic": True,
    })

    first = _sync(api_client, [op])["results"][0]
    replay = _sync(api_client, [op])["results"][0]

    assert first["status"] == "applied", first
    assert replay["status"] == "duplicate"
    assert first["corrects_observation_id"] == original_id
    records = api_client.get(f"/api/v1/patients/{p['id']}/observations").json()
    assert len(records) == 2
    original = next(row for row in records if row["id"] == original_id)
    corrected = next(row for row in records if row["id"] == first["observation_id"])
    assert original["fetal_heart_rate"] == 138
    assert corrected["fetal_heart_rate"] == 139
    assert corrected["is_correction"] is True
    assert corrected["corrects_observation_id"] == original_id
    assert corrected["correction_reason"] == "Transcription correction"
    with api_client.session_factory() as db:
        receipt = db.query(SyncReceipt).filter_by(client_op_id=op["client_op_id"]).one()
        assert receipt.observation_id == corrected["id"]


def test_offline_correction_cannot_be_associated_with_another_patient(api_client):
    p1 = make_patient(api_client)
    p2 = make_patient(api_client, identifier="MS-T-002", bed="LR-02")
    original = make_obs(api_client, p1["id"], fetal_heart_rate=138)["observation"]
    op = _op("observation.correct", {
        "patient_id": p2["id"],
        "observation_id": original["id"],
        "recorded_at": original["recorded_at"],
        "fetal_heart_rate": 139,
        "recorded_by": "RN-DEMO-55",
        "correction_reason": "Transcription correction",
        "is_synthetic": True,
    })

    result = _sync(api_client, [op])["results"][0]

    assert result["status"] == "rejected"
    assert "does not match" in result["detail"]
    assert len(api_client.get(f"/api/v1/patients/{p1['id']}/observations").json()) == 1
    assert api_client.get(f"/api/v1/patients/{p2['id']}/observations").json() == []
    with api_client.session_factory() as db:
        assert db.query(SyncReceipt).filter_by(client_op_id=op["client_op_id"]).count() == 0


def test_invalid_offline_observation_is_rejected_not_dropped_silently(api_client):
    p = make_patient(api_client)
    out = _sync(api_client, [_op("observation.create", {"patient_id": p["id"], "fetal_heart_rate": 900})])
    r = out["results"][0]
    assert r["status"] == "rejected" and r["validation"]["errors"]
    assert api_client.get(f"/api/v1/patients/{p['id']}/observations").json() == []
    with api_client.session_factory() as db:
        assert db.query(SyncReceipt).count() == 0


def test_unknown_patient_is_rejected(api_client):
    out = _sync(api_client, [_op("observation.create", {"patient_id": "nope", "fetal_heart_rate": 140})])
    assert out["results"][0]["status"] == "rejected"


def test_alert_ack_applies_with_offline_timestamp(api_client):
    p = make_patient(api_client)
    alert = make_obs(api_client, p["id"], fetal_heart_rate=96)["generated_alerts"][0]
    out = _sync(api_client, [_op("alert.acknowledge", {"alert_id": alert["id"], "actor": "RN-OFF"}, base_status="active", minutes_ago=20)])
    assert out["results"][0]["status"] == "applied"
    a = api_client.get(f"/api/v1/alerts/{alert['id']}").json()
    assert a["status"] == "acknowledged" and a["acknowledged_by"] == "RN-OFF"
    ack_events = [h for h in a["history"] if h["event_type"] == "alert_acknowledged"]
    assert ack_events[0]["details"]["via"] == "offline_sync"


def test_stale_offline_transition_is_a_conflict_and_server_state_wins(api_client):
    p = make_patient(api_client)
    alert = make_obs(api_client, p["id"], fetal_heart_rate=96)["generated_alerts"][0]
    # Another device resolves it first
    api_client.post(f"/api/v1/alerts/{alert['id']}/resolve", json={"resolved_by": "RN-ONLINE", "resolution_notes": "done"})
    out = _sync(api_client, [_op("alert.acknowledge", {"alert_id": alert["id"], "actor": "RN-OFF"}, base_status="active")])
    r = out["results"][0]
    assert r["status"] == "conflict"
    assert r["server_status"] == "resolved" and r["server_resolved_by"] == "RN-ONLINE"
    final = api_client.get(f"/api/v1/alerts/{alert['id']}").json()
    assert final["status"] == "resolved" and final["acknowledged_by"] is None  # nothing overwritten


def test_offline_handover_is_stored_flagged_and_idempotent(api_client):
    p = make_patient(api_client)
    payload = {"outgoing_staff_id": "RN-A", "incoming_staff_id": "RN-B", "summary_text": "OFFLINE SUMMARY",
               "summary_data": {"patients": [{"patient_id": p["id"]}]}}
    op = _op("handover.create", payload)
    assert _sync(api_client, [op])["results"][0]["status"] == "applied"
    assert _sync(api_client, [op])["results"][0]["status"] == "duplicate"
    hs = api_client.get("/api/v1/handovers").json()
    assert len(hs) == 1 and hs[0]["status"] == "draft"
    assert hs[0]["summary_data"]["generated_offline"] is True
    assert hs[0]["received_by"] is None and hs[0]["confirmed_snapshot"] is None
    events = api_client.get(f"/api/v1/patients/{p['id']}/timeline").json()
    assert sum(1 for e in events if e["event_type"] == "handover") == 0


def test_batch_is_processed_in_order_and_failures_do_not_block_others(api_client):
    p = make_patient(api_client)
    ops = [
        _op("observation.create", {"patient_id": p["id"], "fetal_heart_rate": 140}, minutes_ago=30),
        _op("observation.create", {"patient_id": p["id"], "fetal_heart_rate": 999}, minutes_ago=20),
        _op("observation.create", {"patient_id": p["id"], "fetal_heart_rate": 142}, minutes_ago=10),
    ]
    out = _sync(api_client, ops)
    assert [r["status"] for r in out["results"]] == ["applied", "rejected", "applied"]
    assert out["summary"] == {"applied": 2, "rejected": 1}


def test_malformed_sync_requests_are_rejected_by_schema(api_client):
    bad = {"device_id": DEVICE, "operations": [{"client_op_id": "x", "op_type": "delete.everything", "queued_at": "now", "payload": {}}]}
    assert api_client.post("/api/v1/sync/batch", json=bad).status_code == 422
    assert api_client.post("/api/v1/sync/batch", json={"device_id": DEVICE, "operations": []}).status_code == 422


def test_sync_is_audited(api_client):
    p = make_patient(api_client)
    _sync(api_client, [_op("observation.create", {"patient_id": p["id"], "fetal_heart_rate": 140})])
    actions = [a["action"] for a in api_client.get("/api/v1/audit").json()]
    assert "sync.observation.create" in actions


def test_rejected_warning_can_be_confirmed_and_resent_under_the_same_op_id(api_client):
    """Regression: a rejected op used to be receipted, so the confirmed resend came back as
    'duplicate' and the client deleted it - silently losing the observation."""
    p = make_patient(api_client)
    stale = (utc_now() - timedelta(minutes=150)).isoformat()  # retrospective entry -> STALE_OBSERVATION warning
    op = _op("observation.create", {"patient_id": p["id"], "fetal_heart_rate": 140, "recorded_at": stale, "allow_warnings": False})
    first = _sync(api_client, [op])["results"][0]
    assert first["status"] == "rejected" and first["validation"]["is_valid"] is True
    assert api_client.get(f"/api/v1/patients/{p['id']}/observations").json() == []

    op["payload"]["allow_warnings"] = True  # user explicitly confirmed the warning
    second = _sync(api_client, [op])["results"][0]
    assert second["status"] == "applied"
    assert len(api_client.get(f"/api/v1/patients/{p['id']}/observations").json()) == 1
    # and now it is receipted: a further replay cannot apply twice
    assert _sync(api_client, [op])["results"][0]["status"] == "duplicate"
    assert len(api_client.get(f"/api/v1/patients/{p['id']}/observations").json()) == 1


def test_same_operation_id_with_different_payload_is_a_conflict(api_client):
    p = make_patient(api_client)
    op = _op("observation.create", {"patient_id": p["id"], "fetal_heart_rate": 138})
    op["payload_version"] = 1
    first = _sync(api_client, [op])
    assert first["results"][0]["status"] == "applied"

    op["payload"] = {"patient_id": p["id"], "fetal_heart_rate": 150}
    changed = _sync(api_client, [op])
    assert changed["results"][0]["status"] == "conflict"
    assert changed["results"][0]["payload_mismatch"] is True

    obs = api_client.get(f"/api/v1/patients/{p['id']}/observations").json()
    assert len(obs) == 1
    assert obs[0]["fetal_heart_rate"] == 138


def test_same_operation_id_with_different_operation_type_is_a_conflict(api_client):
    patient = make_patient(api_client)
    op = _op("observation.create", {"patient_id": patient["id"], "fetal_heart_rate": 140})
    assert _sync(api_client, [op])["results"][0]["status"] == "applied"
    op["op_type"] = "alert.acknowledge"
    result = _sync(api_client, [op])["results"][0]
    assert result["status"] == "conflict"
    assert result["payload_mismatch"] is True
    assert len(api_client.get(f"/api/v1/patients/{patient['id']}/observations").json()) == 1


def test_unsupported_payload_version_is_rejected_without_receipt(api_client):
    p = make_patient(api_client)
    op = _op("observation.create", {"patient_id": p["id"], "fetal_heart_rate": 138})
    op["payload_version"] = 2
    out = _sync(api_client, [op])
    assert out["results"][0]["status"] == "rejected"
    assert "Unsupported payload version" in out["results"][0]["detail"]
    assert api_client.get(f"/api/v1/patients/{p['id']}/observations").json() == []


def test_receipt_and_observation_survive_session_restart(api_client):
    p = make_patient(api_client)
    op = _op("observation.create", {"patient_id": p["id"], "fetal_heart_rate": 139})
    first = _sync(api_client, [op])
    assert first["results"][0]["status"] == "applied"

    api_client.close()

    with api_client.session_factory() as db:
        assert db.query(SyncReceipt).filter(SyncReceipt.client_op_id == op["client_op_id"]).count() == 1
        assert db.query(Observation).filter(Observation.patient_id == p["id"]).count() >= 1
        receipt = db.query(SyncReceipt).filter_by(client_op_id=op["client_op_id"]).one()
        assert db.query(Observation).filter_by(id=receipt.observation_id).count() == 1


def test_receipt_constraint_rejects_applied_observation_without_observation(api_client):
    with api_client.session_factory() as db:
        db.add(SyncReceipt(
            client_op_id="op-no-observation",
            device_id=DEVICE,
            op_type="observation.create",
            status="applied",
            result={"status": "applied"},
            payload_version=1,
            payload_hash="a" * 64,
            received_at=utc_now(),
        ))
        with pytest.raises(IntegrityError):
            db.commit()
        db.rollback()


def test_constraint_failure_rolls_back_observation_and_receipt(api_client):
    patient = make_patient(api_client)
    op = _op("observation.create", {"patient_id": patient["id"], "fetal_heart_rate": 140})
    with api_client.session_factory() as db:
        db.execute(text("""
            CREATE TRIGGER reject_stage38_receipt
            BEFORE INSERT ON sync_receipts
            BEGIN SELECT RAISE(ABORT, 'injected constraint failure'); END
        """))
        db.commit()
    result = _sync(api_client, [op])["results"][0]
    assert result["status"] == "retryable_error"
    assert api_client.get(f"/api/v1/patients/{patient['id']}/observations").json() == []
    with api_client.session_factory() as db:
        assert db.query(SyncReceipt).filter_by(client_op_id=op["client_op_id"]).count() == 0
        db.execute(text("DROP TRIGGER reject_stage38_receipt"))
        db.commit()
    retry = _sync(api_client, [op])["results"][0]
    assert retry["status"] == "applied"


def test_database_unavailable_is_retryable_and_does_not_create_receipt(tmp_path):
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker

    unavailable_db = tmp_path / "missing-parent" / "unavailable.db"
    isolated_engine = create_engine(f"sqlite:///{unavailable_db.as_posix()}", future=True)
    isolated_session = sessionmaker(bind=isolated_engine, future=True)()
    try:
        from app.services.sync_service import process_batch

        op = _op("observation.create", {"patient_id": "synthetic-only", "fetal_heart_rate": 140})
        result = process_batch(isolated_session, DEVICE, [op], actor="test")[0]
        assert result["status"] == "retryable_error"
        assert "Temporary storage failure" in result["detail"]
    finally:
        isolated_session.close()
        isolated_engine.dispose()


def test_unfingerprinted_legacy_receipt_is_not_claimed_as_duplicate(api_client):
    patient = make_patient(api_client)
    op = _op("observation.create", {"patient_id": patient["id"], "fetal_heart_rate": 140})
    _sync(api_client, [op])
    with api_client.session_factory() as db:
        receipt = db.query(SyncReceipt).filter_by(client_op_id=op["client_op_id"]).one()
        receipt.payload_hash = None
        db.commit()
    replay = _sync(api_client, [op])["results"][0]
    assert replay["status"] == "conflict"
    assert "cannot be verified" in replay["detail"]
    assert len(api_client.get(f"/api/v1/patients/{patient['id']}/observations").json()) == 1


def test_replayed_conflict_stays_a_conflict(api_client):
    p = make_patient(api_client)
    alert = make_obs(api_client, p["id"], fetal_heart_rate=96)["generated_alerts"][0]
    api_client.post(f"/api/v1/alerts/{alert['id']}/resolve", json={"resolved_by": "RN-X"})
    op = _op("alert.acknowledge", {"alert_id": alert["id"], "actor": "RN-OFF"}, base_status="active")
    assert _sync(api_client, [op])["results"][0]["status"] == "conflict"
    again = _sync(api_client, [op])["results"][0]
    assert again["status"] == "duplicate" and again["original_status"] == "conflict"
