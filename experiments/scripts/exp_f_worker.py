"""Experiment F: correction history, failed operations and rollback (in-process; any code root; disposable DB)."""
import hashlib, json, os, random, sqlite3, sys, tempfile
from datetime import datetime, timedelta, timezone
work = tempfile.mkdtemp(prefix="ms-f-"); db = os.path.join(work, "exp.db")
os.environ["DATABASE_URL"] = f"sqlite:///{db}"; os.environ["UPLOAD_DIR"] = os.path.join(work, "u"); sys.path.insert(0, os.getcwd())
from fastapi.testclient import TestClient
import app.main as main
seed = int(sys.argv[1]) if len(sys.argv) > 1 else 1
rng = random.Random(seed); now = datetime.now(timezone.utc); iso = lambda d: d.isoformat()
COLS = "id,patient_id,recorded_at,fetal_heart_rate,maternal_pulse,systolic_bp,diastolic_bp,temperature_c,contractions_per_10min,is_correction,corrects_observation_id,correction_reason,data_quality_status"
def rowhash(con, oid):
    r = con.execute(f"SELECT {COLS} FROM observations WHERE id=?", (oid,)).fetchone(); return hashlib.sha256(repr(r).encode()).hexdigest()
out = {"seed": seed}
with TestClient(main.app, raise_server_exceptions=False) as c:
    pats = [c.post("/api/v1/patients", json={"patient_identifier": f"MS-F-{seed}-{i}", "display_label": f"Synthetic {i}", "bed_number": f"B{i}", "labour_stage": "latent",
            "admission_time": iso(now - timedelta(hours=20))}).json()["id"] for i in range(5)]
    slot = {p: 0 for p in pats}
    def t(p): slot[p] += 1; return iso(now - timedelta(minutes=5 * slot[p] + 2))
    orig = []
    for i in range(150):
        p = pats[i % 5]; r = c.post(f"/api/v1/patients/{p}/observations", json={"recorded_at": t(p), "fetal_heart_rate": 120 + i % 40, "maternal_pulse": 70 + i % 25, "allow_warnings": True})
        assert r.status_code == 201; orig.append((p, r.json()["observation"]["id"]))
    con = sqlite3.connect(db); before = {oid: rowhash(con, oid) for _, oid in orig}; n_before = con.execute("SELECT count(*) FROM observations").fetchone()[0]
    # failed operations: invalid values must create nothing
    bad_codes = []
    for i in range(60):
        p = pats[i % 5]; bad_codes.append(c.post(f"/api/v1/patients/{p}/observations", json={"recorded_at": t(p), "fetal_heart_rate": rng.choice([5, 900, -3]), "allow_warnings": True}).status_code)
    n_after_bad = con.execute("SELECT count(*) FROM observations").fetchone()[0]
    # corrections (some originals corrected twice -> chains of corrections of the same original)
    corr = []
    for i in range(100):
        p, oid = orig[rng.randrange(len(orig))]
        r = c.post(f"/api/v1/observations/{oid}/correct", json={"recorded_at": t(p), "fetal_heart_rate": 125 + (i * 7) % 40, "correction_reason": "experiment", "recorded_by": "exp", "allow_warnings": True})
        if r.status_code == 201: corr.append((oid, r.json()["observation"]["id"]))
    con2 = sqlite3.connect(db)
    after = {oid: rowhash(con2, oid) for _, oid in orig}
    q = lambda s: con2.execute(s).fetchall()
    out.update({
        "originals": len(orig), "originals_modified": sum(1 for k in before if before[k] != after[k]),
        "invalid_requests": len(bad_codes), "invalid_requests_rejected_422": sum(1 for x in bad_codes if x == 422), "rows_created_by_invalid_requests": n_after_bad - n_before,
        "corrections_attempted": 100, "corrections_created": len(corr),
        "correction_rows_in_db": q("SELECT count(*) FROM observations WHERE is_correction=1")[0][0],
        "corrections_with_missing_target": q("SELECT count(*) FROM observations c WHERE c.is_correction=1 AND NOT EXISTS (SELECT 1 FROM observations o WHERE o.id=c.corrects_observation_id)")[0][0],
        "corrections_with_different_patient_than_target": q("SELECT count(*) FROM observations c JOIN observations o ON o.id=c.corrects_observation_id WHERE c.patient_id<>o.patient_id")[0][0],
        "total_observation_rows": q("SELECT count(*) FROM observations")[0][0], "expected_rows": 150 + len(corr),
        "fk_violations": len(q("PRAGMA foreign_key_check")), "integrity_check": q("PRAGMA integrity_check")[0][0],
    })
print(json.dumps(out))
