"""Stage 2: transactional consistency between clinical mutations and audit records.

Every test uses the disposable per-test database from the ``api_client`` fixture (never a project database).
"""
import concurrent.futures
import uuid
from datetime import timedelta

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.exc import IntegrityError

from app.core.time_utils import utc_now
from app.core.schema_migrations import AUDIT_V2_COLUMNS, upgrade_audit_schema, upgrade_schema
from app.models.models import Alert, AuditLog, ClinicalEvent, Handover, Observation, Patient, SyncReceipt, SystemSetting
from conftest import make_obs, make_patient

DEVICE = "device-audit-01"


def _count(client, model):
    with client.session_factory() as s:
        return s.query(model).count()


def _audits(client, action=None):
    with client.session_factory() as s:
        q = s.query(AuditLog)
        if action:
            q = q.filter(AuditLog.action == action)
        return [
            {c.name: getattr(r, c.name) for c in AuditLog.__table__.columns}
            for r in q.order_by(AuditLog.occurred_at).all()
        ]


def _boom(*_a, **_k):
    raise RuntimeError("injected audit failure")


def _obs_body(**kw):
    return {"recorded_at": (utc_now() - timedelta(minutes=3)).isoformat(), "fetal_heart_rate": 140,
            "allow_warnings": True, **kw}


# ------------------------------------------------------------------ success path semantics
def test_every_mutation_has_exactly_one_correlated_audit_row(api_client):
    c = api_client
    r = c.post("/api/v1/patients", json={"patient_identifier": "MS-A-001", "display_label": "Synthetic A",
                                         "bed_number": "B1", "labour_stage": "latent"})
    assert r.status_code == 201
    op = r.headers["X-Operation-Id"]
    pid = r.json()["id"]
    rows = _audits(c, "patient.create")
    assert len(rows) == 1
    row = rows[0]
    assert row["operation_id"] == op and row["source"] == "api"
    assert row["actor_identity"] == "self_declared" and row["schema_version"] == 2
    assert row["after_values"]["labour_stage"] == "latent"
    assert "display_label" not in (row["after_values"] or {})  # free-text / label never copied into audit

    r2 = c.post(f"/api/v1/patients/{pid}/observations", json=_obs_body(), headers={"X-Actor": "nurse.x"})
    assert r2.status_code == 201
    orow = _audits(c, "observation.create")[0]
    assert orow["operation_id"] == r2.headers["X-Operation-Id"] != op
    assert orow["actor"] == "nurse.x" and orow["entity_id"] == r2.json()["observation"]["id"]

    r3 = c.patch(f"/api/v1/patients/{pid}", json={"labour_stage": "active_first", "risk_notes": "secret note text"})
    urow = _audits(c, "patient.update")[0]
    assert urow["before_values"] == {"labour_stage": "latent"}
    assert urow["after_values"] == {"labour_stage": "active_first"}
    assert "risk_notes" in urow["details"]["changed_fields"]          # flagged as changed...
    assert "secret note text" not in str(urow)                         # ...but its value is never stored


def test_alert_lifecycle_audit_has_before_after_status(api_client):
    c = api_client
    p = make_patient(c)
    a = c.post("/api/v1/alerts", json={"patient_id": p["id"], "category": "urgent_review", "severity": "high",
                                       "triggering_observation": "manual", "explanation": "x"})
    assert a.status_code == 201
    aid = a.json()["id"]
    assert len(_audits(c, "alert.create")) == 1  # previously this route wrote NO audit row
    assert c.post(f"/api/v1/alerts/{aid}/acknowledge", json={"acknowledged_by": "n1"}).status_code == 200
    assert c.post(f"/api/v1/alerts/{aid}/resolve", json={"resolved_by": "n1", "resolution_notes": "ok"}).status_code == 200
    ack = _audits(c, "alert.acknowledge")[0]
    res = _audits(c, "alert.resolve")[0]
    assert ack["before_values"]["status"] == "active" and ack["after_values"]["status"] == "acknowledged"
    assert res["before_values"]["status"] == "acknowledged" and res["after_values"]["status"] == "resolved"
    # an invalid transition is a 409 and leaves no extra audit row and no state change
    assert c.post(f"/api/v1/alerts/{aid}/acknowledge", json={"acknowledged_by": "n2"}).status_code == 409
    assert len(_audits(c, "alert.acknowledge")) == 1


def test_settings_update_audit_records_only_changed_keys(api_client):
    c = api_client
    before = c.get("/api/v1/settings").json()
    key = next(iter(before["validation"]))
    new_val = before["validation"][key] + 1
    assert c.put("/api/v1/settings", json={"validation": {key: new_val}}).status_code == 200
    row = _audits(c, "settings.update")[0]
    assert row["before_values"]["validation"] == {key: before["validation"][key]}
    assert row["after_values"]["validation"] == {key: new_val}


# ------------------------------------------------------------------ audit failure => no committed mutation
@pytest.mark.parametrize("target", ["patient.create", "patient.update", "observation.create", "observation.correct",
                                    "alert.acknowledge", "handover.complete", "settings.update"])
def test_audit_write_failure_leaves_no_committed_mutation(api_client, monkeypatch, target):
    c = api_client
    p = make_patient(c)
    o = make_obs(c, p["id"])
    a = c.post("/api/v1/alerts", json={"patient_id": p["id"], "category": "urgent_review", "severity": "high",
                                       "triggering_observation": "m", "explanation": "e"}).json()
    h = c.post("/api/v1/handovers/generate", json={"outgoing_staff_id": "n1", "incoming_staff_id": "n2",
                                                   "patient_id": p["id"], "save_draft": True}).json()
    snap = {m.__name__: _count(c, m) for m in (Patient, Observation, Alert, ClinicalEvent, Handover, AuditLog)}
    with c.session_factory() as s:
        snap_patient = s.get(Patient, p["id"]).labour_stage
        snap_alert = s.get(Alert, a["id"]).status
        snap_handover = s.get(Handover, h["id"]).status
        snap_cfg = s.query(SystemSetting).count()

    import app.api.routers as routers
    monkeypatch.setattr(routers, "write_audit", _boom)

    calls = {
        "patient.create": lambda: c.post("/api/v1/patients", json={"patient_identifier": "MS-F-009", "display_label": "Synthetic F",
                                                                   "bed_number": "B9", "labour_stage": "latent"}),
        "patient.update": lambda: c.patch(f"/api/v1/patients/{p['id']}", json={"labour_stage": "postpartum"}),
        "observation.create": lambda: c.post(f"/api/v1/patients/{p['id']}/observations", json=_obs_body(fetal_heart_rate=150)),
        "observation.correct": lambda: c.post(f"/api/v1/observations/{o['observation']['id']}/correct",
                                              json={**_obs_body(fetal_heart_rate=131), "correction_reason": "typo", "recorded_by": "n1"}),
        "alert.acknowledge": lambda: c.post(f"/api/v1/alerts/{a['id']}/acknowledge", json={"acknowledged_by": "n1"}),
        "handover.complete": lambda: c.post(f"/api/v1/handovers/{h['id']}/complete",
                                            json={"outgoing_staff_id": "n1", "incoming_staff_id": "n2"}),
        "settings.update": lambda: c.put("/api/v1/settings", json={"validation": {next(iter(c.get('/api/v1/settings').json()['validation'])): 1}}),
    }
    with pytest.raises(RuntimeError, match="injected audit failure"):
        calls[target]()

    after = {m.__name__: _count(c, m) for m in (Patient, Observation, Alert, ClinicalEvent, Handover, AuditLog)}
    assert after == snap, f"{target}: row counts changed despite audit failure: {snap} -> {after}"
    with c.session_factory() as s:
        assert s.get(Patient, p["id"]).labour_stage == snap_patient
        assert s.get(Alert, a["id"]).status == snap_alert
        assert s.get(Handover, h["id"]).status == snap_handover
        assert s.query(SystemSetting).count() == snap_cfg


# ------------------------------------------------------------------ clinical failure => no misleading audit row
def test_clinical_failure_after_partial_write_leaves_no_audit_and_no_rows(api_client, monkeypatch):
    c = api_client
    p = make_patient(c)
    snap = {m.__name__: _count(c, m) for m in (Observation, Alert, ClinicalEvent, AuditLog)}
    import app.services.observation_service as svc
    monkeypatch.setattr(svc, "evaluate_observation_alerts", _boom)  # fails AFTER observation+event were flushed
    with pytest.raises(RuntimeError):
        c.post(f"/api/v1/patients/{p['id']}/observations", json=_obs_body())
    assert {m.__name__: _count(c, m) for m in (Observation, Alert, ClinicalEvent, AuditLog)} == snap


def test_rejected_observation_creates_no_rows(api_client):
    c = api_client
    p = make_patient(c)
    snap = {m.__name__: _count(c, m) for m in (Observation, ClinicalEvent, AuditLog)}
    res = c.post(f"/api/v1/patients/{p['id']}/observations", json=_obs_body(fetal_heart_rate=900))
    assert res.status_code == 422
    assert {m.__name__: _count(c, m) for m in (Observation, ClinicalEvent, AuditLog)} == snap


def test_duplicate_patient_request_is_409_and_not_audited(api_client):
    c = api_client
    body = {"patient_identifier": "MS-D-001", "display_label": "Synthetic D", "bed_number": "B2", "labour_stage": "latent"}
    assert c.post("/api/v1/patients", json=body).status_code == 201
    assert c.post("/api/v1/patients", json=body).status_code == 409
    assert _count(c, Patient) == 1 and len(_audits(c, "patient.create")) == 1


# ------------------------------------------------------------------ correction history
def test_correction_preserves_original_and_audits_changed_field_names(api_client):
    c = api_client
    p = make_patient(c)
    o = make_obs(c, p["id"], fetal_heart_rate=145, maternal_pulse=90)["observation"]
    with c.session_factory() as s:
        orig_before = {k: getattr(s.get(Observation, o["id"]), k) for k in ("fetal_heart_rate", "maternal_pulse", "recorded_at", "is_correction")}
    res = c.post(f"/api/v1/observations/{o['id']}/correct",
                 json={**_obs_body(fetal_heart_rate=135, maternal_pulse=90), "correction_reason": "transcription", "recorded_by": "n1"})
    assert res.status_code == 201
    new_id = res.json()["observation"]["id"]
    with c.session_factory() as s:
        orig_after = {k: getattr(s.get(Observation, o["id"]), k) for k in orig_before}
        corr = s.get(Observation, new_id)
        assert orig_after == orig_before                       # original never overwritten
        assert corr.is_correction and corr.corrects_observation_id == o["id"] and corr.fetal_heart_rate == 135
        assert s.query(Observation).filter(Observation.patient_id == p["id"]).count() == 2
    row = _audits(c, "observation.correct")[0]
    assert row["details"]["corrects"] == o["id"] and "fetal_heart_rate" in row["details"]["changed_fields"]
    assert "maternal_pulse" not in row["details"]["changed_fields"]
    # no clinical values duplicated: only ids, field names and a boolean are present (structural check)
    assert set(row["details"]) == {"patient_id", "corrects", "changed_fields", "reason_recorded"}
    assert row["before_values"] is None and row["after_values"] is None


# ------------------------------------------------------------------ audit trace completeness
def test_audit_trace_is_complete_for_a_mixed_workflow(api_client):
    c = api_client
    pats = [make_patient(c, identifier=f"MS-W-{i:03d}", bed=f"B{i}") for i in range(4)]
    obs_ids = []
    for p in pats:
        for m in (30, 20, 10):
            obs_ids.append(make_obs(c, p["id"], minutes_ago=m)["observation"]["id"])
    c.post(f"/api/v1/observations/{obs_ids[0]}/correct",
           json={**_obs_body(fetal_heart_rate=133), "correction_reason": "r", "recorded_by": "n"})
    audited_obs = {r["entity_id"] for r in _audits(c, "observation.create")} | {r["entity_id"] for r in _audits(c, "observation.correct")}
    audited_pat = {r["entity_id"] for r in _audits(c, "patient.create")}
    with c.session_factory() as s:
        assert {o.id for o in s.query(Observation).all()} == audited_obs
        assert {p.id for p in s.query(Patient).all()} == audited_pat
    ops = [r["operation_id"] for r in _audits(c) if r["action"] in ("patient.create", "observation.create", "observation.correct")]
    assert len(ops) == len(set(ops)) and all(ops)  # one unique operation id per request


# ------------------------------------------------------------------ concurrency
def test_concurrent_duplicate_patient_creates_yield_exactly_one_row(api_client):
    c = api_client
    body = {"patient_identifier": "MS-C-001", "display_label": "Synthetic C", "bed_number": "B3", "labour_stage": "latent"}
    with concurrent.futures.ThreadPoolExecutor(8) as ex:
        codes = list(ex.map(lambda _: c.post("/api/v1/patients", json=body).status_code, range(8)))
    assert codes.count(201) == 1, codes
    assert all(code in (201, 409) for code in codes), codes   # no 500s
    assert _count(c, Patient) == 1 and len(_audits(c, "patient.create")) == 1


# ------------------------------------------------------------------ sync: single-transaction receipts
def _sync_op(patient_id, op_id=None, **payload):
    return {"client_op_id": op_id or f"op-{uuid.uuid4()}", "op_type": "observation.create",
            "queued_at": (utc_now() - timedelta(minutes=10)).isoformat(),
            "payload": {"patient_id": patient_id, "fetal_heart_rate": 138, "allow_warnings": True,
                        "recorded_at": (utc_now() - timedelta(minutes=12)).isoformat(), **payload}}


def _sync(c, ops):
    r = c.post("/api/v1/sync/batch", json={"device_id": DEVICE, "operations": ops})
    assert r.status_code == 200, r.text
    return r.json()


def test_sync_applied_operation_has_mutation_receipt_and_audit_together(api_client):
    c = api_client
    p = make_patient(c)
    op = _sync_op(p["id"])
    out = _sync(c, [op])
    assert out["summary"] == {"applied": 1}
    assert _count(c, Observation) == 1 and _count(c, SyncReceipt) == 1
    row = _audits(c, "sync.observation.create")[0]
    assert row["operation_id"] == op["client_op_id"] and row["source"] == "offline_sync" and row["outcome"] == "success"


@pytest.mark.parametrize("fail_point", ["audit", "receipt"])
def test_sync_crash_before_commit_leaves_nothing_and_retry_applies_once(api_client, monkeypatch, fail_point):
    """Closes the Stage 0 finding F3: the clinical row can no longer be committed without its receipt."""
    c = api_client
    p = make_patient(c)
    base = {m.__name__: _count(c, m) for m in (Observation, ClinicalEvent, Alert, SyncReceipt)}
    op = _sync_op(p["id"], fetal_heart_rate=100)  # also generates an alert in the same transaction
    import app.services.sync_service as ss
    if fail_point == "audit":
        original = ss.write_audit
        def flaky(db, **kw):
            if kw.get("outcome") == "success":
                raise RuntimeError("injected crash before commit")
            return original(db, **kw)
        monkeypatch.setattr(ss, "write_audit", flaky)
    else:  # receipt construction fails after the observation/alerts were flushed in the same transaction
        monkeypatch.setattr(ss, "ensure_utc", _boom)
    out = _sync(c, [op])
    assert out["results"][0]["status"] == "retryable_error"
    assert {m.__name__: _count(c, m) for m in (Observation, ClinicalEvent, Alert, SyncReceipt)} == base  # nothing committed
    monkeypatch.undo()
    retry = _sync(c, [op])
    assert retry["results"][0]["status"] == "applied"
    again = _sync(c, [op])
    assert again["results"][0]["status"] == "duplicate"
    assert _count(c, Observation) == base["Observation"] + 1 and _count(c, SyncReceipt) == 1


def test_sync_batch_continues_after_one_operation_fails(api_client, monkeypatch):
    c = api_client
    p = make_patient(c)
    ops = [_sync_op(p["id"], recorded_at=(utc_now() - timedelta(minutes=12 + 10 * i)).isoformat()) for i in range(3)]
    import app.services.sync_service as ss
    real = ss._apply_observation
    seen = {"n": 0}
    def flaky(db, op):
        seen["n"] += 1
        if seen["n"] == 2:
            raise RuntimeError("boom")
        return real(db, op)
    monkeypatch.setattr(ss, "_apply_observation", flaky)
    out = _sync(c, ops)
    assert [r["status"] for r in out["results"]] == ["applied", "retryable_error", "applied"]
    assert _count(c, Observation) == 2
    assert len(_audits(c, "sync.observation.create")) == 3  # the error is audited in its own transaction


def test_concurrent_identical_sync_operations_apply_once(api_client):
    c = api_client
    p = make_patient(c)
    op = _sync_op(p["id"])
    def send(_):
        r = c.post("/api/v1/sync/batch", json={"device_id": DEVICE, "operations": [op]})
        return r.status_code, (r.json()["results"][0]["status"] if r.status_code == 200 else None)
    with concurrent.futures.ThreadPoolExecutor(6) as ex:
        results = list(ex.map(send, range(6)))
    assert all(code == 200 for code, _ in results), results
    statuses = [s for _, s in results]
    assert statuses.count("applied") == 1, statuses
    assert statuses.count("duplicate") == 5, statuses
    assert set(statuses) <= {"applied", "duplicate"}
    assert _count(c, Observation) == 1 and _count(c, SyncReceipt) == 1


# ------------------------------------------------------------------ additive migration
def test_audit_migration_is_additive_idempotent_and_preserves_rows(tmp_path):
    eng = create_engine(f"sqlite:///{tmp_path/'legacy.db'}", future=True)
    with eng.begin() as cx:
        cx.execute(text("""CREATE TABLE audit_log (id VARCHAR(36) PRIMARY KEY, occurred_at DATETIME NOT NULL,
            actor VARCHAR(64) NOT NULL, action VARCHAR(96) NOT NULL, entity_type VARCHAR(48), entity_id VARCHAR(64),
            outcome VARCHAR(24) NOT NULL, details JSON NOT NULL)"""))
        cx.execute(text("INSERT INTO audit_log VALUES ('a1','2026-01-01 00:00:00','nurse','patient.create','patient','p1','success','{\"k\": 1}')"))
        before = cx.execute(text("SELECT id,occurred_at,actor,action,entity_type,entity_id,outcome,details FROM audit_log")).fetchall()
    added = upgrade_audit_schema(eng)
    assert sorted(added) == sorted(AUDIT_V2_COLUMNS)
    assert upgrade_audit_schema(eng) == []  # idempotent
    with eng.begin() as cx:
        after = cx.execute(text("SELECT id,occurred_at,actor,action,entity_type,entity_id,outcome,details FROM audit_log")).fetchall()
        new_cols = cx.execute(text("SELECT operation_id,source,actor_identity,before_values,after_values,schema_version FROM audit_log")).fetchall()
    assert after == before                                   # historical row byte-identical
    assert new_cols == [(None,) * 6]                         # new columns NULL, nothing back-filled or invented
    eng.dispose()


def test_handover_receipt_migration_is_additive_and_preserves_history(tmp_path):
    eng = create_engine(f"sqlite:///{tmp_path/'legacy-handovers.db'}", future=True)
    with eng.begin() as cx:
        cx.execute(text("""
            CREATE TABLE handovers (
                id VARCHAR(36) PRIMARY KEY,
                patient_id VARCHAR(36),
                scope VARCHAR(24) NOT NULL,
                outgoing_staff_id VARCHAR(64) NOT NULL,
                incoming_staff_id VARCHAR(64) NOT NULL,
                status VARCHAR(24) NOT NULL,
                summary_text TEXT NOT NULL,
                summary_data JSON NOT NULL,
                completed_at DATETIME,
                created_at DATETIME NOT NULL,
                is_synthetic BOOLEAN NOT NULL
            )
        """))
        cx.execute(text("""
            INSERT INTO handovers VALUES (
                'ho-legacy', NULL, 'ward', 'RN-OUT', 'RN-IN', 'completed',
                'legacy summary', '{"patient_count": 0}', '2026-01-01 01:00:00',
                '2026-01-01 00:00:00', 1
            )
        """))
    added = upgrade_schema(eng)
    assert added["handovers"] == ["confirmed_snapshot", "received_by", "received_at"]
    with eng.connect() as cx:
        row = cx.execute(text("""
            SELECT status, summary_text, summary_data, completed_at, confirmed_snapshot, received_by, received_at
            FROM handovers WHERE id = 'ho-legacy'
        """)).one()
    assert row[:4] == ("completed", "legacy summary", '{"patient_count": 0}', "2026-01-01 01:00:00")
    assert row[4:] == (None, None, None)
    assert upgrade_schema(eng) == {}
    eng.dispose()


def test_sync_receipt_migration_backfills_valid_observation_link_and_guards_new_rows(tmp_path):
    eng = create_engine(f"sqlite:///{tmp_path/'legacy-sync.db'}", future=True)
    with eng.begin() as cx:
        cx.execute(text("CREATE TABLE observations (id VARCHAR(36) PRIMARY KEY)"))
        cx.execute(text("""
            CREATE TABLE sync_receipts (
                client_op_id VARCHAR(64) PRIMARY KEY,
                device_id VARCHAR(64) NOT NULL,
                op_type VARCHAR(48) NOT NULL,
                status VARCHAR(24) NOT NULL,
                result JSON NOT NULL,
                queued_at DATETIME,
                processed_at DATETIME NOT NULL
            )
        """))
        cx.execute(text("INSERT INTO observations (id) VALUES ('obs-existing')"))
        cx.execute(text("""
            INSERT INTO sync_receipts
                (client_op_id, device_id, op_type, status, result, processed_at)
            VALUES
                ('op-existing', 'device-test', 'observation.create', 'applied',
                 '{"status":"applied","observation_id":"obs-existing"}', '2026-01-01 00:00:00')
        """))

    upgrade_schema(eng)
    with eng.connect() as cx:
        assert cx.execute(text(
            "SELECT observation_id FROM sync_receipts WHERE client_op_id='op-existing'"
        )).scalar_one() == "obs-existing"
    with pytest.raises(IntegrityError):
        with eng.begin() as cx:
            cx.execute(text("""
                INSERT INTO sync_receipts
                    (client_op_id, device_id, op_type, status, result, processed_at)
                VALUES
                    ('op-unlinked', 'device-test', 'observation.create', 'applied',
                     '{"status":"applied"}', '2026-01-01 00:00:00')
            """))
    assert upgrade_schema(eng) == {}
    eng.dispose()


def test_migration_is_noop_when_table_missing(tmp_path):
    eng = create_engine(f"sqlite:///{tmp_path/'empty.db'}", future=True)
    assert upgrade_audit_schema(eng) == []
    eng.dispose()
