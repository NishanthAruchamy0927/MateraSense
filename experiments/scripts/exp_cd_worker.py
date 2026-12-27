"""In-process fault-injection worker for Experiments C (idempotency) and D (audit integrity).

Runs against ANY backend code root (the original Stage-0 code or the patched code) on a disposable SQLite DB.
Faults are SYNTHETIC and injected by wrapping internal functions with a seeded random failure; they model
"the process fails at this point", not real hardware faults. Output: one JSON object on stdout.

usage: python exp_cd_worker.py --mode audit|sync|sync-replay|sync-concurrent --n 300 --p 0.2 --seed 1
(run with cwd = <code_root>/backend and the matching interpreter)
"""
import argparse
import concurrent.futures
import json
import os
import random
import sqlite3
import sys
import tempfile
import uuid
from datetime import datetime, timedelta, timezone

ap = argparse.ArgumentParser()
ap.add_argument("--mode", required=True)
ap.add_argument("--n", type=int, default=300)
ap.add_argument("--p", type=float, default=0.0)
ap.add_argument("--seed", type=int, default=1)
ap.add_argument("--replays", type=int, default=3)
a = ap.parse_args()

work = tempfile.mkdtemp(prefix="ms-cd-")
db_path = os.path.join(work, "exp.db")
os.environ["DATABASE_URL"] = f"sqlite:///{db_path}"
os.environ["UPLOAD_DIR"] = os.path.join(work, "uploads")
sys.path.insert(0, os.getcwd())

from fastapi.testclient import TestClient  # noqa: E402
import app.main as main  # noqa: E402
import app.api.routers as routers  # noqa: E402
import app.api.system_routes as sysroutes  # noqa: E402
import app.services.sync_service as ss  # noqa: E402

rng = random.Random(a.seed)
stats = {"injected": 0}
armed = {"on": False}  # faults are enabled only after the fixture patients exist


def maybe_fail(tag):
    if armed["on"] and a.p > 0 and rng.random() < a.p:
        stats["injected"] += 1
        raise RuntimeError(f"injected failure ({tag})")


# ---- injection points
real_audit = routers.write_audit
def flaky_audit(*args, **kw):
    if kw.get("outcome", "success") == "success":
        maybe_fail("audit")
    return real_audit(*args, **kw)

if a.mode == "audit":
    for m in (routers, sysroutes, ss):
        if hasattr(m, "write_audit"):
            m.write_audit = flaky_audit
elif a.mode.startswith("sync") and a.p > 0:
    real_ensure = ss.ensure_utc
    def flaky_ensure(*args, **kw):  # only reached on the receipt-construction path for observation ops
        maybe_fail("receipt")
        return real_ensure(*args, **kw)
    ss.ensure_utc = flaky_ensure

now = datetime.now(timezone.utc)
iso = lambda dt: dt.isoformat()
out = {"mode": a.mode, "n": a.n, "p": a.p, "seed": a.seed}

with TestClient(main.app, raise_server_exceptions=False) as c:
    pats = []
    for i in range(10):
        r = c.post("/api/v1/patients", json={"patient_identifier": f"MS-X-{a.seed}-{i:03d}", "display_label": f"Synthetic {i}",
                                             "bed_number": f"B{i}", "labour_stage": "latent", "admission_time": iso(now - timedelta(hours=14))})
        assert r.status_code == 201, r.text
        pats.append(r.json()["id"])
    slot = {pid: 0 for pid in pats}
    armed["on"] = True

    def next_time(pid):
        slot[pid] += 1
        return now - timedelta(minutes=5 * slot[pid] + 3)

    if a.mode == "audit":
        originals, codes = [], {"2xx": 0, "5xx": 0, "other": 0}
        committed_expected_success = 0
        for i in range(a.n):
            roll = rng.random()
            if roll < 0.10:
                r = c.post("/api/v1/patients", json={"patient_identifier": f"MS-N-{a.seed}-{i:05d}", "display_label": f"Synthetic N{i}",
                                                     "bed_number": "B1", "labour_stage": "latent"})
            elif roll < 0.90 or not originals:
                pid = rng.choice(pats)
                r = c.post(f"/api/v1/patients/{pid}/observations", json={"recorded_at": iso(next_time(pid)), "fetal_heart_rate": rng.randint(120, 160),
                                                                         "maternal_pulse": rng.randint(70, 100), "allow_warnings": True})
                if r.status_code == 201:
                    originals.append((pid, r.json()["observation"]["id"]))
            else:
                pid, oid = rng.choice(originals)
                r = c.post(f"/api/v1/observations/{oid}/correct", json={"recorded_at": iso(next_time(pid)), "fetal_heart_rate": rng.randint(120, 160),
                                                                        "correction_reason": "experiment", "recorded_by": "exp", "allow_warnings": True})
            k = "2xx" if r.status_code < 300 else "5xx" if r.status_code >= 500 else "other"
            codes[k] += 1
        out["http"] = codes

    else:  # sync modes
        def op(oid, pid, n):
            return {"client_op_id": oid, "op_type": "observation.create", "queued_at": iso(now - timedelta(minutes=1)),
                    "payload": {"patient_id": pid, "recorded_at": iso(next_time(pid)), "fetal_heart_rate": 120 + (n % 40),
                                "maternal_pulse": 70 + (n % 25), "allow_warnings": True}}
        ops = [op(f"op-{a.seed}-{i:06d}", pats[i % len(pats)], i) for i in range(a.n)]
        ack, attempts = set(), 0
        def send(o):
            r = c.post("/api/v1/sync/batch", json={"device_id": f"dev-{a.seed:04d}", "operations": [o]})
            return r.status_code, (r.json()["results"][0]["status"] if r.status_code == 200 else None)

        if a.mode == "sync":  # retry-until-acknowledged client under receipt-phase crash injection
            for o in ops:
                for _ in range(8):
                    attempts += 1
                    code, st = send(o)
                    if code == 200 and st in ("applied", "duplicate"):
                        ack.add(o["client_op_id"]); break
        elif a.mode == "sync-replay":  # every op delivered `replays` times back-to-back (client retried although it had succeeded)
            for o in ops:
                for _ in range(a.replays):
                    attempts += 1
                    code, st = send(o)
                    if code == 200 and st in ("applied", "duplicate"):
                        ack.add(o["client_op_id"])
        elif a.mode == "sync-concurrent":  # the same op sent by 6 concurrent connections
            def burst(o):
                with concurrent.futures.ThreadPoolExecutor(6) as ex:
                    return list(ex.map(lambda _: send(o), range(6)))
            states = []
            for o in ops:
                attempts += 6
                res = burst(o)
                states.append([s for _, s in res])
                if any(s in ("applied", "duplicate") for _, s in res):
                    ack.add(o["client_op_id"])
            out["concurrent_status_histogram"] = {k: sum(x.count(k) for x in states) for k in ("applied", "duplicate", "rejected", "error", None)}
        out.update({"unique_ops": len(ops), "acknowledged_ops": len(ack), "send_attempts": attempts})

# ---- measurement straight from the database file (independent of the API)
con = sqlite3.connect(db_path)
q = lambda s: con.execute(s).fetchall()
obs_rows = q("SELECT count(*) FROM observations")[0][0]
out["db"] = {
    "patients": q("SELECT count(*) FROM patients")[0][0],
    "observations": obs_rows,
    "receipts": q("SELECT count(*) FROM sync_receipts")[0][0],
    "audit_rows": q("SELECT count(*) FROM audit_log")[0][0],
}
if a.mode == "audit":
    out["db"]["patients_without_audit"] = q("SELECT count(*) FROM patients p WHERE NOT EXISTS (SELECT 1 FROM audit_log a WHERE a.entity_id=p.id AND a.action='patient.create' AND a.outcome='success')")[0][0]
    out["db"]["observations_without_audit"] = q("SELECT count(*) FROM observations o WHERE NOT EXISTS (SELECT 1 FROM audit_log a WHERE a.entity_id=o.id AND a.action IN ('observation.create','observation.correct') AND a.outcome='success')")[0][0]
    out["db"]["audit_rows_without_entity"] = q("SELECT count(*) FROM audit_log a WHERE a.outcome='success' AND a.action IN ('observation.create','observation.correct') AND NOT EXISTS (SELECT 1 FROM observations o WHERE o.id=a.entity_id)")[0][0] + \
        q("SELECT count(*) FROM audit_log a WHERE a.outcome='success' AND a.action='patient.create' AND NOT EXISTS (SELECT 1 FROM patients p WHERE p.id=a.entity_id)")[0][0]
    out["db"]["originals_mutated_by_correction"] = None
else:
    out["db"]["clinical_rows_for_workload_ops"] = obs_rows
    out["db"]["duplicate_clinical_rows"] = obs_rows - out["unique_ops"] if a.mode != "sync" else None
    out["db"]["observations_without_receipt"] = q("SELECT count(*) FROM observations")[0][0] - q("SELECT count(*) FROM sync_receipts")[0][0]
out["injected_failures"] = stats["injected"]
print(json.dumps(out))
