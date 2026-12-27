"""Experiment G: latency / throughput / resource use of a real uvicorn server under closed-loop load.
Client and server share ONE vCPU in this sandbox, so absolute numbers are pessimistic and only RELATIVE comparisons between
configurations measured back-to-back are meaningful."""
import argparse, itertools, sys, threading, time
from datetime import datetime, timedelta, timezone
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import psutil, requests
from common import ROOT, Server, env_info, save, summarize, PY_NEW, PY_OLD, BASELINE_ROOT

CFG = {"baseline": (PY_OLD, str(BASELINE_ROOT)),
       "patched_olddeps": (PY_OLD, str(ROOT)),
       "patched_newdeps": (PY_NEW, str(ROOT))}
ap = argparse.ArgumentParser(); ap.add_argument("--config", required=True, choices=CFG)
ap.add_argument("--repeats", type=int, default=3); ap.add_argument("--duration", type=float, default=6.0)
ap.add_argument("--levels", default="1,4"); a = ap.parse_args()
py, root = CFG[a.config]; levels = [int(x) for x in a.levels.split(",")]
iso = lambda d: d.isoformat(); results = []
for rep in range(a.repeats):
    srv = Server(Path(root), py, f"g-{a.config}-{rep}"); srv.start(); base = srv.base + "/api/v1"
    now = datetime.now(timezone.utc); pats = []
    for i in range(10):
        pid = requests.post(base + "/patients", json={"patient_identifier": f"MS-G-{i:03d}", "display_label": f"Synthetic {i}", "bed_number": f"B{i}", "labour_stage": "latent",
                            "admission_time": iso(now - timedelta(days=3))}).json()["id"]; pats.append(pid)
        for k in range(50):
            requests.post(f"{base}/patients/{pid}/observations", json={"recorded_at": iso(now - timedelta(minutes=10 * (k + 1))), "fetal_heart_rate": 120 + k % 40, "allow_warnings": True})
    counter = itertools.count(1); lock = threading.Lock(); tick = {p: 50 for p in pats}
    def next_slot():
        with lock:
            n = next(counter); p = pats[n % 10]; tick[p] += 1; return n, p, tick[p]
    def op_read(s, n, p, t): return s.get(base + "/patients")
    def op_detail(s, n, p, t): return s.get(f"{base}/patients/{p}")
    def op_write(s, n, p, t): return s.post(f"{base}/patients/{p}/observations", json={"recorded_at": iso(now - timedelta(minutes=10 * t)), "fetal_heart_rate": 120 + n % 40, "maternal_pulse": 60 + n % 40, "allow_warnings": True})
    def op_sync(s, n, p, t): return s.post(base + "/sync/batch", json={"device_id": "dev-perf-01", "operations": [{"client_op_id": f"op-{rep}-{n:08d}", "op_type": "observation.create", "queued_at": iso(now - timedelta(minutes=1)),
                                           "payload": {"patient_id": p, "recorded_at": iso(now - timedelta(minutes=10 * t)), "fetal_heart_rate": 120 + n % 40, "maternal_pulse": 60 + n % 40, "allow_warnings": True}}]})
    ps = psutil.Process(srv.proc.pid)
    for opname, fn in (("read_list", op_read), ("read_detail", op_detail), ("write_observation", op_write), ("sync_op", op_sync)):
        for lvl in levels:
            lat, errs, stop = [], [0], threading.Event(); cpu0 = ps.cpu_times(); t0 = time.perf_counter(); rss = [0]
            def worker():
                s = requests.Session()
                while not stop.is_set():
                    n, p, t = next_slot(); a0 = time.perf_counter()
                    try:
                        r = fn(s, n, p, t); ok = r.status_code < 300
                    except Exception: ok = False
                    d = time.perf_counter() - a0
                    if ok: lat.append(d * 1000)
                    else: errs[0] += 1
            ths = [threading.Thread(target=worker) for _ in range(lvl)]
            [t.start() for t in ths]
            while time.perf_counter() - t0 < a.duration: rss[0] = max(rss[0], ps.memory_info().rss); time.sleep(0.2)
            stop.set(); [t.join() for t in ths]; wall = time.perf_counter() - t0; cpu1 = ps.cpu_times()
            results.append({"repeat": rep, "op": opname, "concurrency": lvl, "requests_ok": len(lat), "errors": errs[0], "throughput_rps": len(lat) / wall,
                            "latency_ms": summarize(lat), "server_cpu_seconds": (cpu1.user + cpu1.system) - (cpu0.user + cpu0.system), "server_cpu_fraction_of_wall": ((cpu1.user + cpu1.system) - (cpu0.user + cpu0.system)) / wall,
                            "server_rss_mb_max": rss[0] / 1048576})
    srv.stop()
print(save(f"expG_{a.config}", {"config": a.config, "repeats": a.repeats, "duration_s": a.duration, "levels": levels, "env": env_info(), "runs": results}))
