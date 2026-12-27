"""Experiment H: real-Chromium IndexedDB behaviour for an outbox-shaped workload at increasing volume.
Mirrors the app's db.ts access pattern (one readwrite transaction per queued operation, resolve on tx.oncomplete) in a separate database
('exp-h'), because the app does not expose its module to the page. Also measures server-side drain throughput for the same op counts.
Quota exhaustion is NOT exercised here (it cannot be produced safely/genuinely in this sandbox); it is covered by simulated faults in unit tests only."""
import os, sys, time, json
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import requests
from datetime import datetime, timedelta, timezone
from playwright.sync_api import sync_playwright
from common import ROOT, Server, env_info, save, summarize, PY_NEW

VOLUMES = [100, 1000, 5000, 10000]; REPEATS = 3
CHROME = os.environ.get("CHROMIUM_PATH", "/opt/pw-browsers/chromium-1243/chrome-linux64/chrome")
JS = """async ([n, seed]) => {
  const name = 'exp-h-' + seed; await new Promise(r => { const d = indexedDB.deleteDatabase(name); d.onsuccess = d.onerror = d.onblocked = () => r(); });
  const db = await new Promise((res, rej) => { const q = indexedDB.open(name, 1); q.onupgradeneeded = () => q.result.createObjectStore('outbox', {keyPath: 'key'}); q.onsuccess = () => res(q.result); q.onerror = () => rej(q.error); });
  const put = (v) => new Promise((res, rej) => { const tx = db.transaction('outbox', 'readwrite'); tx.objectStore('outbox').put(v); tx.oncomplete = () => res(); tx.onerror = tx.onabort = () => rej(tx.error); });
  const mk = (i) => ({key: 'op-' + seed + '-' + i, op_type: 'observation.create', queued_at: new Date().toISOString(), label: 'Observation ' + i, patient_id: 'p' + (i % 10), patient_identifier: 'MS-' + (i % 10),
      state: 'pending', attempts: 0, payload: {patient_id: 'p' + (i % 10), recorded_at: new Date().toISOString(), fetal_heart_rate: 120 + i % 40, maternal_pulse: 70 + i % 25, systolic_bp: 110, diastolic_bp: 70, clinician_notes: 'x'.repeat(200), allow_warnings: true}});
  const lat = []; const t0 = performance.now();
  for (let i = 0; i < n; i++) { const a = performance.now(); await put(mk(i)); lat.push(performance.now() - a); }
  const total = performance.now() - t0;
  const a2 = performance.now(); const all = await new Promise(res => { const t = db.transaction('outbox').objectStore('outbox').getAll(); t.onsuccess = () => res(t.result); }); const listMs = performance.now() - a2;
  const est = navigator.storage && navigator.storage.estimate ? await navigator.storage.estimate() : {};
  const bytes = JSON.stringify(all).length;
  db.close(); await new Promise(r => { const d = indexedDB.deleteDatabase(name); d.onsuccess = d.onerror = d.onblocked = () => r(); });
  return {n, total_ms: total, lat, list_ms: listMs, count_read_back: all.length, json_bytes: bytes, usage_bytes: est.usage, quota_bytes: est.quota};
}"""
res = []
srv = Server(ROOT, PY_NEW, "h", frontend_dist=str(ROOT / "frontend" / "dist")); srv.start()
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=CHROME, args=["--no-sandbox"]); pg = b.new_page(); pg.goto(srv.base + "/")
    for n in VOLUMES:
        for rep in range(REPEATS):
            r = pg.evaluate(JS, [n, f"{n}-{rep}"], ) if False else pg.evaluate(f"({JS})", [n, f"{n}-{rep}"])
            lat = r.pop("lat"); r["put_latency_ms"] = summarize(lat); r["repeat"] = rep; r["lost_on_read_back"] = n - r["count_read_back"]; res.append(r)
            print(n, rep, round(r["put_latency_ms"]["median"], 2), "ms median put;", r["count_read_back"], "read back", flush=True)
    b.close()
# server-side drain throughput for the same counts (sequential batches of 50, as the client chunks)
drain = []
now = datetime.now(timezone.utc); base = srv.base + "/api/v1"
pats = [requests.post(base + "/patients", json={"patient_identifier": f"MS-H-{i:03d}", "display_label": f"S{i}", "bed_number": f"B{i}", "labour_stage": "latent", "admission_time": (now - timedelta(days=60)).isoformat()}).json()["id"] for i in range(10)]
slot = {p: 0 for p in pats}
for n in (100, 1000):
    ops = []
    for i in range(n):
        pid = pats[i % 10]; slot[pid] += 1
        ops.append({"client_op_id": f"op-h-{n}-{i:06d}", "op_type": "observation.create", "queued_at": now.isoformat(), "payload": {"patient_id": pid, "recorded_at": (now - timedelta(minutes=5 * slot[pid])).isoformat(), "fetal_heart_rate": 120 + i % 40, "maternal_pulse": 70 + i % 25, "allow_warnings": True}})
    t0 = time.perf_counter(); applied = 0
    for k in range(0, n, 50):
        r = requests.post(base + "/sync/batch", json={"device_id": "dev-h-0001", "operations": ops[k:k + 50]}, timeout=120)
        applied += sum(1 for x in r.json()["results"] if x["status"] == "applied")
    drain.append({"ops": n, "applied": applied, "seconds": time.perf_counter() - t0, "ops_per_second": n / (time.perf_counter() - t0)})
srv.stop()
print(save("expH_storage", {"env": env_info(), "chromium": CHROME, "volumes": VOLUMES, "repeats": REPEATS, "browser_runs": res, "server_drain": drain}))
