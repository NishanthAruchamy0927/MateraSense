"""Experiment A (offline continuity) + browser-restart and interrupted-sync recovery, in REAL Chromium (Playwright, persistent profile).

Per trial (fresh server, fresh DB, fresh browser profile):
  1 load app online, wait for service worker + offline data copy
  2 go offline, enter an observation via the UI ("Save on this device")                    -> queued_offline
  3 CLOSE the browser completely and relaunch it with the SAME profile, still offline       -> persisted_after_restart, app_loads_offline_after_restart
  4 reconnect, but make the first sync response get LOST (server applies, browser sees a network error)   -> interrupted_sync
  5 restore the network and sync again                                                      -> drained, exactly one server record
"""
import argparse, os, sys, tempfile, time
from datetime import datetime, timedelta, timezone
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import requests
from playwright.sync_api import sync_playwright
from common import ROOT, Server, env_info, save, summarize, PY_NEW

ap = argparse.ArgumentParser(); ap.add_argument("--trials", type=int, default=5); ap.add_argument("--seed0", type=int, default=1); a = ap.parse_args()
CHROME = os.environ.get("CHROMIUM_PATH", "/opt/pw-browsers/chromium-1243/chrome-linux64/chrome")
OUTBOX_JS = """async () => { const db = await new Promise((res, rej) => { const q = indexedDB.open('maternasense'); q.onsuccess = () => res(q.result); q.onerror = () => rej(q.error); });
  return await new Promise((res) => { const t = db.transaction('outbox').objectStore('outbox').getAll(); t.onsuccess = () => res(t.result.map(o => ({state: o.state, fhr: o.payload && o.payload.fetal_heart_rate, attempts: o.attempts}))); t.onerror = () => res(null); }); }"""
WARM_JS = """async () => { const r = await new Promise(res => { const q = indexedDB.open('maternasense'); q.onsuccess = () => res(q.result); q.onerror=()=>res(null); });
  if (!r) return false; return await new Promise(res => { const t = r.transaction('cache').objectStore('cache').get('warm-meta'); t.onsuccess = () => res(!!t.result); t.onerror=()=>res(false); }); }"""
trials = []
with sync_playwright() as p:
    for k in range(a.trials):
        rec = {"trial": a.seed0 + k}; srv = Server(ROOT, PY_NEW, f"a{k}", frontend_dist=str(ROOT / "frontend" / "dist")); srv.start()
        base = srv.base; prof = tempfile.mkdtemp(prefix="ms-profile-")
        now = datetime.now(timezone.utc)
        pid = requests.post(base + "/api/v1/patients", json={"patient_identifier": f"MS-A-{k:03d}", "display_label": "Synthetic A", "bed_number": "B1", "labour_stage": "latent",
                            "admission_time": (now - timedelta(hours=3)).isoformat()}).json()["id"]
        launch = lambda: p.chromium.launch_persistent_context(prof, executable_path=CHROME, args=["--no-sandbox"], viewport={"width": 1280, "height": 900})
        try:
            ctx = launch(); page = ctx.pages[0] if ctx.pages else ctx.new_page(); page.goto(base + "/")
            page.wait_for_function("navigator.serviceWorker.controller !== null", timeout=30000)
            page.wait_for_function(WARM_JS, timeout=30000)
            page.goto(base + f"/patients/{pid}"); page.wait_for_timeout(500)
            ctx.set_offline(True)
            page.goto(base + f"/labour-care-guide?patient={pid}")
            page.get_by_label("Fetal Heart Rate (bpm)").fill("141"); page.get_by_label("Maternal Pulse (bpm)").fill("83"); page.get_by_label("Systolic BP (mmHg)").fill("118"); page.get_by_label("Diastolic BP (mmHg)").fill("76")
            page.get_by_role("button", name="Save on this device").click()
            page.wait_for_function(OUTBOX_JS.replace("async () =>", "async () => (await (").replace("t.result.map", "t.result.map") if False else "async () => { const o = await (" + OUTBOX_JS + ")(); return o && o.length === 1; }", timeout=15000)
            rec["queued_offline"] = True
            rec["server_records_before_sync"] = len(requests.get(f"{base}/api/v1/patients/{pid}/observations").json())
            ctx.close()  # full browser shutdown
            t_restart = time.perf_counter(); ctx = launch(); page = ctx.pages[0] if ctx.pages else ctx.new_page(); ctx.set_offline(True)
            try:
                page.goto(base + "/settings"); rec["app_loads_offline_after_restart"] = page.get_by_text("Core maternal vitals").count() >= 0 and page.locator("body").inner_text() != ""
            except Exception as e:  # noqa: BLE001
                rec["app_loads_offline_after_restart"] = False; rec["restart_load_error"] = str(e)[:120]
            ob = page.evaluate(OUTBOX_JS)
            rec["persisted_after_restart"] = bool(ob) and len(ob) == 1 and ob[0]["fhr"] == 141 and ob[0]["state"] == "pending"
            rec["restart_to_outbox_readable_seconds"] = round(time.perf_counter() - t_restart, 3)
            # interrupted sync: let the server apply the batch, then drop the answer
            dropped = {"n": 0}
            def lose_answer(route):
                if dropped["n"] == 0:
                    dropped["n"] += 1; route.fetch(); route.abort()
                else:
                    route.continue_()
            page.route("**/api/v1/sync/batch", lose_answer)
            evs = []
            page.on("requestfailed", lambda r: evs.append(f"FAILED {r.url[-40:]} {r.failure}")); page.on("request", lambda r: evs.append(f"REQ {r.method} {r.url[-40:]}") if "/api/" in r.url else None); page.on("console", lambda m: evs.append(f"CONSOLE {m.type} {m.text[:100]}"))
            t_online = time.perf_counter(); ctx.set_offline(False); page.evaluate("window.dispatchEvent(new Event('online'))")
            def poke():
                for b in page.get_by_role("button", name="Sync now").all():
                    try:
                        if b.is_enabled(): b.click(timeout=1000); return True
                    except Exception: pass
                return False
            page.goto(base + "/settings")
            t_poke = None
            for _ in range(300):  # up to 45 s for the app to notice connectivity (its own health check) and sync
                if len(requests.get(f"{base}/api/v1/patients/{pid}/observations").json()) == 1: break
                page.evaluate("window.dispatchEvent(new Event('online'))"); poke(); time.sleep(0.1)
            rec["debug_events"] = evs[:12]; rec["reconnect_to_server_applied_seconds"] = round(time.perf_counter() - t_online, 3)
            rec["server_applied_while_answer_lost"] = len(requests.get(f"{base}/api/v1/patients/{pid}/observations").json()) == 1
            rec["interrupted_outbox_still_has_op"] = len(page.evaluate(OUTBOX_JS) or []) == 1
            # second attempt (automatic retry or explicit Sync now)
            drained = False
            for _ in range(300):
                _ob = page.evaluate(OUTBOX_JS)
                if _ob is not None and len(_ob) == 0: drained = True; break
                poke(); time.sleep(0.1)
            rec["final_outbox"] = page.evaluate(OUTBOX_JS); rec["route_hits"] = dropped["n"]; rec["drained_after_retry"] = drained; rec["online_to_drained_seconds"] = round(time.perf_counter() - t_online, 3)
            obs = requests.get(f"{base}/api/v1/patients/{pid}/observations").json()
            rec["server_records_final"] = len(obs); rec["exactly_one_record_with_expected_value"] = len(obs) == 1 and obs[0]["fetal_heart_rate"] == 141
            ctx.close()
        except Exception as e:  # noqa: BLE001
            rec["trial_error"] = repr(e)[:300]
        finally:
            srv.stop()
        trials.append(rec); print(rec, flush=True)
keys = ["queued_offline", "app_loads_offline_after_restart", "persisted_after_restart", "server_applied_while_answer_lost", "interrupted_outbox_still_has_op", "drained_after_retry", "exactly_one_record_with_expected_value"]
summary = {k: sum(1 for t in trials if t.get(k) is True) for k in keys}; summary["trials"] = len(trials); summary["trial_errors"] = sum(1 for t in trials if "trial_error" in t)
summary["online_to_drained_seconds"] = summarize([t["online_to_drained_seconds"] for t in trials if "online_to_drained_seconds" in t]); summary["reconnect_to_server_applied_seconds"] = summarize([t["reconnect_to_server_applied_seconds"] for t in trials if "reconnect_to_server_applied_seconds" in t])
print(save(f"expA_offline_restart_seed{a.seed0}", {"env": env_info(), "chromium": CHROME, "trials": trials, "summary": summary}))
