"""Experiments B (sync recovery after interruption) and I (recovery after controlled failures) with REAL process kills.

A real uvicorn process is SIGKILLed at random moments while a client (modelling the browser outbox contract: an op is removed
only after the server answers applied/duplicate) pushes N operations in small batches. After each kill the server is restarted on the
same database file. Measured: recovery latency (kill -> first healthy answer, and kill -> first successful batch), loss, duplication,
SQLite integrity, and clinical/audit/receipt consistency. Kills are real but sparse in the commit window; see limitations.
"""
import argparse, json, random, sqlite3, sys, threading, time
from datetime import datetime, timedelta, timezone
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import requests
from common import ROOT, Server, env_info, save, summarize, PY_NEW, PY_OLD, BASELINE_ROOT

CFG = {"baseline": (PY_OLD, str(BASELINE_ROOT)),
       "patched_olddeps": (PY_OLD, str(ROOT)),
       "patched_newdeps": (PY_NEW, str(ROOT))}
ap = argparse.ArgumentParser()
ap.add_argument("--config", required=True, choices=CFG); ap.add_argument("--trials", type=int, default=5)
ap.add_argument("--ops", type=int, default=200); ap.add_argument("--batch", type=int, default=5); ap.add_argument("--seed0", type=int, default=1); ap.add_argument("--cap", type=float, default=30.0)
a = ap.parse_args()
py, root = CFG[a.config]
iso = lambda d: d.isoformat()
trials = []
for t in range(a.trials):
    seed = a.seed0 + t
    rng = random.Random(seed)
    srv = Server(Path(root), py, f"bi-{a.config}-{t}")
    srv.start()
    now = datetime.now(timezone.utc)
    pats = []
    for i in range(10):
        r = requests.post(srv.base + "/api/v1/patients", json={"patient_identifier": f"MS-K-{seed}-{i:03d}", "display_label": f"Synthetic {i}", "bed_number": f"B{i}",
                          "labour_stage": "latent", "admission_time": iso(now - timedelta(hours=20))}, timeout=10)
        assert r.status_code == 201, r.text
        pats.append(r.json()["id"])
    slot = {p: 0 for p in pats}
    def mk(i):
        pid = pats[i % 10]; slot[pid] += 1
        return {"client_op_id": f"op-{seed}-{i:06d}", "op_type": "observation.create", "queued_at": iso(now - timedelta(minutes=1)),
                "payload": {"patient_id": pid, "recorded_at": iso(now - timedelta(minutes=5 * slot[pid] + 3)), "fetal_heart_rate": 120 + i % 40,
                            "maternal_pulse": 70 + i % 25, "allow_warnings": True}}
    outbox = [mk(i) for i in range(a.ops)]
    stop, kills = threading.Event(), []
    state = {"restart_lock": threading.Lock(), "down_at": None}
    def killer():
        while not stop.is_set():
            time.sleep(rng.uniform(0.15, 0.6))
            if stop.is_set(): break
            with state["restart_lock"]:
                srv.kill(); state["down_at"] = time.perf_counter(); kills.append({"killed_at": state["down_at"]})
                time.sleep(rng.uniform(0.0, 0.3))
                t0 = time.perf_counter(); srv.start(); kills[-1]["restart_seconds"] = time.perf_counter() - t0
                kills[-1]["kill_to_healthy_seconds"] = time.perf_counter() - state["down_at"]
    kt = threading.Thread(target=killer, daemon=True); kt.start()
    acked, conn_errors, first_ok_after = set(), 0, []
    pending_down = None
    t_start = time.perf_counter()
    while len(acked) < a.ops and time.perf_counter() - t_start < a.cap:
        batch = [o for o in outbox if o["client_op_id"] not in acked][: a.batch]
        try:
            r = requests.post(srv.base + "/api/v1/sync/batch", json={"device_id": f"dev-{seed:04d}", "operations": batch}, timeout=10)
            if r.status_code == 200:
                for res in r.json()["results"]:
                    if res["status"] in ("applied", "duplicate"): acked.add(res["client_op_id"])
                if pending_down is not None:
                    first_ok_after.append(time.perf_counter() - pending_down); pending_down = None
            else:
                conn_errors += 1
        except requests.RequestException:
            conn_errors += 1
            if pending_down is None: pending_down = state["down_at"] or time.perf_counter()
            time.sleep(0.05)
    stop.set(); kt.join(timeout=15)
    with state["restart_lock"]: pass
    srv.stop()
    con = sqlite3.connect(srv.db); q = lambda s: con.execute(s).fetchall()
    rows = q("SELECT count(*) FROM observations")[0][0]
    rec = {"seed": seed, "unique_ops": a.ops, "acknowledged": len(acked), "kills": len(kills), "client_connection_or_5xx_errors": conn_errors,
           "clinical_rows": rows, "lost_ops": a.ops - len(acked) if rows < a.ops else 0, "missing_rows": max(0, a.ops - rows), "extra_rows": max(0, rows - a.ops),
           "receipts": q("SELECT count(*) FROM sync_receipts")[0][0], "audit_rows_sync_success": q("SELECT count(*) FROM audit_log WHERE action='sync.observation.create' AND outcome='success'")[0][0],
           "observations_without_receipt": q("SELECT count(*) FROM observations")[0][0] - q("SELECT count(*) FROM sync_receipts")[0][0],
           "sqlite_integrity_check": q("PRAGMA integrity_check")[0][0], "fk_violations": len(q("PRAGMA foreign_key_check")),
           "restart_seconds": [k.get("restart_seconds") for k in kills if "restart_seconds" in k],
           "kill_to_healthy_seconds": [k.get("kill_to_healthy_seconds") for k in kills if "kill_to_healthy_seconds" in k],
           "kill_to_first_successful_batch_seconds": first_ok_after, "wall_seconds": round(time.perf_counter() - t_start, 2), "hit_time_cap": len(acked) < a.ops, "unacknowledged_at_end": a.ops - len(acked)}
    con.close(); trials.append(rec)
allv = lambda key: [x for t in trials for x in t[key]]
print(save(f"expBI_{a.config}", {"config": a.config, "ops": a.ops, "batch": a.batch, "cap_seconds": a.cap, "env": env_info(), "trials": trials,
      "summary": {"total_kills": sum(t["kills"] for t in trials), "restart_seconds": summarize(allv("restart_seconds")),
                  "kill_to_healthy_seconds": summarize(allv("kill_to_healthy_seconds")),
                  "kill_to_first_batch_seconds": summarize(allv("kill_to_first_successful_batch_seconds"))}}))
