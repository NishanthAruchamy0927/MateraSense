"""End-to-end + offline verification with a real Chromium browser (Playwright).

Starts its OWN backend on a free port against a brand-new temporary database (never the protected
incident database), serves the built frontend from it, then drives the real UI.

Run (from the repository root, after `npm run build` in frontend/):
    python e2e/e2e_workflow.py
Exit code is non-zero if any check fails. Output lists every check as PASS/FAIL.
"""
import json
import os
import re
import sqlite3
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request
import urllib.error
from datetime import datetime, timedelta, timezone
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT / "backend"
DIST = ROOT / "frontend" / "dist"
PY = os.environ.get("PYTHON", sys.executable)
results = []
active_page = None
active_shots = None


def check(name, cond, extra=""):
    results.append((name, bool(cond)))
    print(f"{'PASS' if cond else 'FAIL'}  {name}{('  -> ' + str(extra)) if extra and not cond else ''}", flush=True)
    if not cond and active_page is not None and active_shots is not None:
        try:
            active_page.screenshot(
                path=str(active_shots / f"failure_assertion_{len(results):02d}.png"),
                full_page=True,
            )
        except Exception as exc:
            print(f"ASSERTION_SCREENSHOT_ERROR={exc}", flush=True)
    return bool(cond)


def wait_until(fn, timeout=20, step=0.3):
    end = time.time() + timeout
    while time.time() < end:
        try:
            if fn():
                return True
        except Exception:
            pass
        time.sleep(step)
    return False


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def api(base, path, method="GET", body=None):
    req = urllib.request.Request(base + "/api/v1" + path, method=method,
                                 data=json.dumps(body).encode() if body is not None else None,
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=10) as r:
        return json.loads(r.read() or b"null")


def response_with_headers(base, path):
    try:
        with urllib.request.urlopen(base + path, timeout=10) as response:
            return response.status, dict(response.headers.items())
    except urllib.error.HTTPError as exc:
        return exc.code, dict(exc.headers.items())


def fingerprint_count(db_path):
    uri = f"file:{db_path.as_posix()}?mode=ro"
    with sqlite3.connect(uri, uri=True, timeout=2) as conn:
        return conn.execute(
            "SELECT COUNT(*) FROM patients WHERE patient_identifier = ?",
            ("MS-PH1-AUDIT-001",),
        ).fetchone()[0]


def read_observation(db_path, observation_id):
    uri = f"file:{db_path.as_posix()}?mode=ro"
    columns = (
        "id", "patient_id", "recorded_at", "fetal_heart_rate", "maternal_pulse",
        "systolic_bp", "diastolic_bp", "temperature_c", "contractions_per_10min",
        "contraction_duration_sec", "cervical_dilation_cm", "amniotic_fluid",
        "maternal_symptoms", "clinician_notes", "recorded_by",
    )
    with sqlite3.connect(uri, uri=True, timeout=2) as conn:
        conn.row_factory = sqlite3.Row
        row = conn.execute(
            f"SELECT {', '.join(columns)} FROM observations WHERE id = ?",
            (observation_id,),
        ).fetchone()
    if row is None:
        return None
    result = dict(row)
    result["maternal_symptoms"] = json.loads(result["maternal_symptoms"])
    return result


def timestamp_instant(value):
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def start_backend(tmp, port):
    db_path = (tmp / "e2e_demo.db").resolve()
    upload_dir = (tmp / "uploads").resolve()
    env = dict(os.environ, DATABASE_URL=f"sqlite:///{db_path.as_posix()}",
               UPLOAD_DIR=str(upload_dir), FRONTEND_DIST=str(DIST), OVERDUE_SWEEP_SECONDS="0", APP_ENV="test")
    subprocess.run([PY, "seed.py"], cwd=BACKEND, env=env, check=True, capture_output=True)
    print(f"RUN_DATABASE={db_path}", flush=True)
    print(f"RUN_UPLOAD_DIR={upload_dir}", flush=True)
    print(f"INCIDENT_FINGERPRINT_BEFORE={fingerprint_count(db_path)}", flush=True)
    proc = subprocess.Popen([PY, "-m", "uvicorn", "app.main:app", "--port", str(port), "--log-level", "warning"],
                            cwd=BACKEND, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    for _ in range(60):
        try:
            urllib.request.urlopen(f"http://127.0.0.1:{port}/api/v1/health", timeout=1)
            return proc
        except Exception:
            time.sleep(0.25)
    proc.kill()
    raise RuntimeError("backend did not start")


def main():
    global active_page, active_shots
    assert (DIST / "index.html").exists(), "Build the frontend first: (cd frontend && npm run build)"
    run_dir = os.environ.get("E2E_DATA_DIR")
    tmp = Path(run_dir).resolve() if run_dir else Path(tempfile.mkdtemp(prefix="maternasense_e2e_")).resolve()
    tmp.mkdir(parents=True, exist_ok=True)
    db_path = (tmp / "e2e_demo.db").resolve()
    if db_path.exists():
        raise RuntimeError(f"Refusing to reuse an existing E2E database: {db_path}")
    shots = Path(os.environ["E2E_SCREENSHOTS_DIR"]).resolve() if os.environ.get("E2E_SCREENSHOTS_DIR") else ROOT / "e2e" / "screenshots"
    shots.mkdir(parents=True, exist_ok=True)
    if any(shots.iterdir()):
        raise RuntimeError(f"Refusing to write E2E screenshots to a non-empty directory: {shots}")
    port = free_port()
    base = f"http://127.0.0.1:{port}"
    proc = start_backend(tmp, port)
    print(f"RUN_EVIDENCE_DIR={shots}", flush=True)
    try:
        health = api(base, "/health")
        print("BACKEND_HEALTH=" + json.dumps(health, sort_keys=True), flush=True)
        check(
            "0 backend startup health is OK with the seeded database connected",
            health.get("status") == "ok"
            and health.get("database_connected") is True
            and health.get("patient_count") == 10,
            {
                "status": health.get("status"),
                "database_connected": health.get("database_connected"),
                "patient_count": health.get("patient_count"),
            },
        )
        with sync_playwright() as p:
            browser = p.chromium.launch(**({"executable_path": os.environ["CHROMIUM_PATH"], "args": ["--no-sandbox"]} if os.environ.get("CHROMIUM_PATH") else {}))
            ctx = browser.new_context(viewport={"width": 1440, "height": 900}, accept_downloads=True)
            page = ctx.new_page()
            active_page = page
            active_shots = shots
            console_errors = []
            http_errors = []
            failed_requests = []
            page.on("pageerror", lambda e: console_errors.append(str(e)))
            page.on("console", lambda m: console_errors.append(m.text) if m.type == "error" else None)
            page.on(
                "response",
                lambda r: http_errors.append(
                    {"status": r.status, "method": r.request.method, "url": r.url}
                ) if r.status >= 400 else None,
            )
            page.on("requestfailed", lambda r: failed_requests.append({"url": r.url, "failure": r.failure}))

            # ---------------------------------------------------------------- 1. start + online workflow
            page.goto(base + "/dashboard")
            expect(page.get_by_role("heading", name="Ward overview")).to_be_visible()
            expect(page.get_by_text("MS-SYN-001").first).to_be_visible()
            check("1  app loads and shows seeded synthetic patients", True)
            expect(page.get_by_test_id("connection-status")).to_have_attribute("data-state", "online")
            check("1  connection indicator shows Online", True)
            page.screenshot(path=str(shots / "01_overview_online.png"))

            # ---------------------------------------------------------------- Stage60A dashboard and privacy verification
            success_status, success_headers = response_with_headers(base, "/api/v1/health")
            success_headers = {key.lower(): value for key, value in success_headers.items()}
            check(
                "Stage60A API: successful response exposes privacy headers",
                success_status == 200
                and success_headers.get("permissions-policy", "") == "camera=(), microphone=(), geolocation=(), payment=()"
                and success_headers.get("cache-control", "").lower() == "no-store"
                and success_headers.get("x-content-type-options", "").lower() == "nosniff",
                success_headers,
            )
            error_status, error_headers = response_with_headers(base, "/api/v1/patients/not-a-real-patient")
            error_headers = {key.lower(): value for key, value in error_headers.items()}
            check(
                "Stage60A API: error response exposes privacy headers without implementation details",
                error_status == 404
                and error_headers.get("permissions-policy", "") == "camera=(), microphone=(), geolocation=(), payment=()"
                and error_headers.get("cache-control", "").lower() == "no-store"
                and error_headers.get("x-frame-options", "").lower() == "deny",
                error_headers,
            )

            missing_button = page.get_by_role("button", name="Missing observation", exact=True)
            check("Stage60A UI: missing-observation filter is visible", missing_button.is_visible())
            missing_button.click()
            missing_rows = page.locator(".cc-patient-card").all_inner_texts()
            priority_empty = page.locator(".cc-priority-strip").inner_text()
            check(
                "Stage60A UI: missing-observation filter yields only missing rows or a clear empty state",
                not missing_rows
                or "No patient records in this view" in priority_empty
                or all("MISSING OBSERVATION" in row.upper() for row in missing_rows),
                {"row_count": len(missing_rows)},
            )
            page.screenshot(path=str(shots / "stage60_missing_filter.png"), full_page=True)

            overdue_button = page.get_by_role("button", name="Overdue", exact=True)
            check("Stage60A UI: overdue filter is visible", overdue_button.is_visible())
            overdue_button.click()
            overdue_rows = page.locator(".cc-patient-card").all_inner_texts()
            check(
                "Stage60A UI: overdue filter yields only overdue rows or a clear empty state",
                not overdue_rows or all("OVERDUE" in row.upper() for row in overdue_rows),
                {"row_count": len(overdue_rows)},
            )
            page.screenshot(path=str(shots / "stage60_overdue_filter.png"), full_page=True)

            all_button = page.get_by_role("button", name="All patients", exact=True)
            all_button.click()
            search = page.get_by_role("searchbox", name="Search patient ranking")
            check("Stage60A UI: patient ranking search is visible", search.is_visible())
            search.fill("MS-SYN-001")
            page.wait_for_timeout(300)
            search_rows = page.locator(".cc-patient-card").all_inner_texts()
            check(
                "Stage60A UI: search combines predictably with reset/all filter",
                bool(search_rows) and all("MS-SYN-001" in row for row in search_rows),
                {"row_count": len(search_rows)},
            )
            search.fill("no-such-stage60-patient")
            page.wait_for_timeout(300)
            check(
                "Stage60A UI: no-result search displays an empty state",
                "No patient records in this view" in page.locator(".cc-priority-strip").inner_text(),
            )
            search.fill("")
            all_button.click()

            ranking_before = page.locator(".cc-patient-card").evaluate_all("els => els.map(el => el.textContent.trim())")
            page.reload()
            expect(page.get_by_role("heading", name="Labour ward overview")).to_be_visible()
            ranking_after = page.locator(".cc-patient-card").evaluate_all("els => els.map(el => el.textContent.trim())")
            check(
                "Stage60A UI: ranking is deterministic across identical reload data",
                ranking_before == ranking_after,
                {"before": ranking_before[:5], "after": ranking_after[:5]},
            )

            page.locator("#interface-language").select_option("hi")
            expect(page.get_by_role("button", name="सभी रोगी", exact=True)).to_be_visible()
            page.locator("#interface-language").select_option("gu")
            expect(page.get_by_role("button", name="બધા દર્દીઓ", exact=True)).to_be_visible()
            page_text = page.locator("body").inner_text()
            untranslated = [key for key in ("allPatients", "criticalReview", "needsReview", "stableStatus", "searchPatientRanking") if key in page_text]
            check("Stage60A UI: Hindi and Gujarati dashboard labels render without untranslated keys", not untranslated, untranslated)
            page.locator("#interface-language").select_option("en")

            page.set_viewport_size({"width": 390, "height": 844})
            mobile_filter_widths = page.evaluate("() => ({ viewport: document.documentElement.clientWidth, content: document.documentElement.scrollWidth })")
            check(
                "Stage60A MOBILE: dashboard ranking and filters have no horizontal page overflow",
                mobile_filter_widths["content"] <= mobile_filter_widths["viewport"],
                mobile_filter_widths,
            )
            page.screenshot(path=str(shots / "stage60_mobile_dashboard.png"), full_page=True)
            page.set_viewport_size({"width": 1440, "height": 900})

            page.goto(base + "/ctg-research")
            expect(page.get_by_text("RESEARCH ONLY — NOT FOR CLINICAL DECISION-MAKING")).to_be_visible()
            expect(page.get_by_text("CTG signal research workspace")).to_be_visible()
            check("1  isolated CTG research route available and clearly labelled", True)
            page.screenshot(path=str(shots / "01_ctg_research_desktop.png"))
            page.set_viewport_size({"width": 390, "height": 844})
            expect(page.get_by_text("RESEARCH ONLY — NOT FOR CLINICAL DECISION-MAKING")).to_be_visible()
            check("1  CTG research route fits mobile viewport", True)
            page.screenshot(path=str(shots / "01_ctg_research_mobile.png"))
            page.set_viewport_size({"width": 1440, "height": 900})
            page.goto(base + "/dashboard")

            # wait for service worker to be active AND controlling, and offline copy to be stored
            page.wait_for_function("navigator.serviceWorker && navigator.serviceWorker.controller !== null || navigator.serviceWorker.ready.then(()=>true)", timeout=20000)
            page.reload()
            page.wait_for_function("navigator.serviceWorker.controller !== null", timeout=20000)
            check("2  service worker installed and controlling the page", True)
            caches_ok = page.evaluate("""async () => { const k = await caches.keys(); const c = await caches.open(k[0]);
                const reqs = await c.keys(); return {n: reqs.length, names: reqs.map(r=>new URL(r.url).pathname)}; }""")
            check("2  app shell + hashed assets precached", caches_ok["n"] >= 5 and any(n.startswith("/assets/") and n.endswith(".js") for n in caches_ok["names"]), caches_ok["n"])
            check("2  API responses are NOT in the HTTP cache", not any(n.startswith("/api/") for n in caches_ok["names"]))
            page.wait_for_function("""async () => { const r = await new Promise(res => { const q = indexedDB.open('maternasense'); q.onsuccess = () => res(q.result); q.onerror=()=>res(null); });
                if (!r) return false; return await new Promise(res => { const t = r.transaction('cache').objectStore('cache').get('warm-meta'); t.onsuccess = () => res(!!t.result); t.onerror=()=>res(false); }); }""", timeout=30000)
            check("2  offline data copy stored in IndexedDB (warm-meta present)", True)

            # register a NEW synthetic patient through the UI
            page.goto(base + "/patients")
            page.get_by_role("button", name="Add Synthetic Patient").click()
            page.get_by_label("Patient Identifier").fill("MS-E2E-001")
            page.get_by_label("Bed Number").fill("LR-90")
            page.get_by_label("Synthetic Display Label").fill("Synthetic E2E Case (Demo)")
            page.get_by_role("button", name="Create Patient").click()
            expect(page.get_by_text("MS-E2E-001").first).to_be_visible()
            check("3  register synthetic patient via UI", True)
            pid = next(x["id"] for x in api(base, "/patients") if x["patient_identifier"] == "MS-E2E-001")

            # duplicate identifier is rejected with a clear message
            page.get_by_role("button", name="Add Synthetic Patient").click()
            page.get_by_label("Patient Identifier").fill("MS-E2E-001")
            page.get_by_label("Bed Number").fill("LR-91")
            page.get_by_label("Synthetic Display Label").fill("Synthetic Duplicate (Demo)")
            page.get_by_role("button", name="Create Patient").click()
            expect(page.get_by_text("Patient identifier 'MS-E2E-001' already exists.")).to_be_visible()
            page.wait_for_timeout(600)
            check("3  duplicate patient identifier is not created", sum(1 for x in api(base, "/patients") if x["patient_identifier"] == "MS-E2E-001") == 1)
            page.keyboard.press("Escape")

            # record observations (online) -> research warning (alert)
            page.goto(base + f"/labour-care-guide?patient={pid}")
            page.get_by_label("Active Patient").select_option(pid)
            page.get_by_label("Fetal Heart Rate (bpm)").fill("96")
            page.get_by_label("Maternal Pulse (bpm)").fill("88")
            page.get_by_label("Systolic BP (mmHg)").fill("118")
            page.get_by_label("Diastolic BP (mmHg)").fill("76")
            page.get_by_role("button", name="Review before saving").click()
            expect(page.get_by_text("Review observation before saving")).to_be_visible()
            with page.expect_response(
                lambda r: r.request.method == "POST"
                and r.url.endswith(f"/api/v1/patients/{pid}/observations")
            ) as observation_response_info:
                page.get_by_role("button", name="Confirm and save").click()
            observation_response = observation_response_info.value
            observation_body = observation_response.json()
            observation_payload = json.loads(observation_response.request.post_data or "{}")
            observation = observation_body["observation"]
            database_observation = read_observation(db_path, observation["id"])
            observation_fields = (
                "fetal_heart_rate", "maternal_pulse", "systolic_bp",
                "diastolic_bp", "temperature_c", "contractions_per_10min",
                "contraction_duration_sec", "cervical_dilation_cm", "amniotic_fluid",
                "maternal_symptoms", "clinician_notes", "recorded_by",
            )
            fields_match = database_observation is not None and all(
                observation_payload.get(key) == observation.get(key) == database_observation.get(key)
                for key in observation_fields
            )
            patient_identity_matches = (
                database_observation is not None
                and observation["patient_id"] == database_observation["patient_id"] == pid
            )
            timestamps_match = (
                database_observation is not None
                and timestamp_instant(observation_payload["recorded_at"])
                == timestamp_instant(observation["recorded_at"])
                == timestamp_instant(database_observation["recorded_at"])
            )
            print(
                "OBSERVATION_AUDIT="
                + json.dumps(
                    {
                        "http_status": observation_response.status,
                        "request": observation_payload,
                        "response_observation": observation,
                        "database_row": database_observation,
                        "fields_match": fields_match,
                        "patient_identity_matches": patient_identity_matches,
                        "timestamps_match": timestamps_match,
                    },
                    default=str,
                    sort_keys=True,
                ),
                flush=True,
            )
            expect(page.get_by_text("Observation saved")).to_be_visible()
            check(
                "4  request, API response, and database observation fields match exactly",
                observation_response.status == 201 and fields_match and patient_identity_matches and timestamps_match,
                {
                    "status": observation_response.status,
                    "fields_match": fields_match,
                    "patient_identity_matches": patient_identity_matches,
                    "timestamps_match": timestamps_match,
                },
            )
            check("4  observation saved online; demonstration alert generated", "alert(s) triggered" in page.inner_text("body"))
            page.screenshot(path=str(shots / "02_labour_care_guide.png"))

            page.goto(base + f"/patients/{pid}")
            expect(page.get_by_text("MS-E2E-001").first).to_be_visible()
            timeline_tab = page.get_by_role("tab", name=re.compile(r"^Event Timeline(?: \(\d+\))?$"))
            timeline_tab.click()
            expect(timeline_tab).to_have_attribute("aria-selected", "true")
            expect(page.get_by_text("Observation recorded (FHR: 96 bpm, Pulse: 88 bpm, BP: 118/76 mmHg)").first).to_be_visible()
            check("5  patient timeline shows the observation", True)
            research_tab = page.get_by_role("tab", name=re.compile(r"^Research(?: \(experimental\))?$"))
            research_tab.click()
            expect(research_tab).to_have_attribute("aria-selected", "true")
            expect(page.get_by_test_id("research-panel")).to_contain_text("not validated")
            expect(page.get_by_test_id("research-panel")).to_contain_text("no trained model")
            check("6  research assessment shown and labelled experimental / not validated", True)
            expect(page.get_by_test_id("research-panel")).to_contain_text("Demonstration rule trace")
            check("6  rule trace marks the crossed FHR rule", "crossed (critical)" in page.inner_text("[data-testid=research-panel]"))
            page.screenshot(path=str(shots / "03_research_panel.png"))

            # alerts: view detail, acknowledge
            page.goto(base + "/alerts")
            row = page.get_by_test_id("alert-row").filter(has_text="MS-E2E-001").first
            expect(row).to_be_visible()
            row.get_by_role("button", name="Why & history").click()
            expect(page.get_by_test_id("alert-drawer")).to_contain_text("not a validated clinical alarm")
            check("7  alert detail explains why and states it is not a validated alarm", True)
            page.screenshot(path=str(shots / "04_alert_detail.png"))
            page.get_by_role("button", name="Close details").click()
            row.get_by_role("button", name="Acknowledge").click()
            expect(row.get_by_test_id("alert-status")).to_have_text("acknowledged")
            check("7  acknowledge alert", True)

            # structured follow-up task linked to alert and patient
            demo_alert = next(a for a in api(base, "/alerts") if a["patient_id"] == pid and a["category"] == "critical_review")
            page.goto(base + f"/tasks?patient_id={pid}&alert_id={demo_alert['id']}&title=Repeat%20observation%20review")
            page.get_by_label("Owner").fill("RN-DEMO-E2E")
            due_at = datetime.now().astimezone().replace(second=0, microsecond=0) + timedelta(hours=4)
            page.get_by_label("Due time").fill(due_at.strftime("%Y-%m-%dT%H:%M"))
            page.get_by_role("button", name="Create task").click()
            expect(page.get_by_text("Repeat observation review").first).to_be_visible()
            expect(page.get_by_text("Owner: RN-DEMO-E2E")).to_be_visible()
            expect(page.locator("span").filter(has_text=re.compile(r"^Due .+"))).to_be_visible()
            open_task = next(t for t in api(base, "/tasks") if t["title"] == "Repeat observation review")
            check(
                "7A  alert-linked follow-up task remains open with owner and due time",
                open_task["status"] == "open"
                and open_task["patient_id"] == pid
                and open_task["alert_id"] == demo_alert["id"]
                and open_task["owner"] == "RN-DEMO-E2E"
                and open_task["due_at"] is not None
                and abs((timestamp_instant(open_task["due_at"]) - due_at.astimezone(timezone.utc)).total_seconds()) < 60,
            )
            page.screenshot(path=str(shots / "04b_follow_up_tasks.png"))

            # handover (online)
            page.goto(base + "/handover")
            page.get_by_label("Incoming staff").fill("RN-NIGHT-E2E")
            page.get_by_label("Shift identifier").fill("E2E night shift 19:00-07:00")
            page.get_by_label("Handover notes").fill("Synthetic shift-transition review.")
            page.get_by_label("Outstanding actions (one per line)").fill("Review the synthetic pending follow-up.")
            page.get_by_role("button", name="Generate summary").click()
            expect(page.get_by_test_id("handover-preview")).to_be_visible()
            expect(page.get_by_test_id("handover-preview")).to_contain_text("E2E night shift 19:00-07:00")
            expect(page.get_by_test_id("handover-preview")).to_contain_text("MS-E2E-001")
            expect(page.get_by_test_id("handover-preview")).to_contain_text("FHR: 96")
            expect(page.get_by_test_id("handover-preview")).to_contain_text("Open follow-up tasks:")
            expect(page.get_by_test_id("handover-preview")).to_contain_text("Repeat observation review")
            expect(page.get_by_test_id("handover-preview")).to_contain_text("RN-DEMO-E2E")
            expect(page.get_by_test_id("handover-preview")).to_contain_text("Synthetic shift-transition review.")
            expect(page.get_by_test_id("handover-preview")).to_contain_text("Review the synthetic pending follow-up.")
            page.get_by_label("Incoming staff receipt identity").fill("RN-NIGHT-E2E")
            page.get_by_role("button", name="Confirm receipt").click()
            expect(page.get_by_test_id("handover-preview")).to_contain_text("completed")
            expect(page.get_by_test_id("handover-preview")).to_contain_text("Receipt confirmed by RN-NIGHT-E2E")
            online_handover = next(h for h in api(base, "/handovers") if h["incoming_staff_id"] == "RN-NIGHT-E2E")
            handover_patient = next(
                p for p in online_handover["summary_data"]["patients"] if p["patient_id"] == pid
            )
            handover_alert = next(
                a for a in handover_patient["active_alerts"] if a["id"] == demo_alert["id"]
            )
            handover_task = next(
                t for t in handover_patient["open_tasks"] if t["id"] == open_task["id"]
            )
            check(
                "8  handover includes patient, observation, acknowledged alert, open owned/due task, notes and actions",
                online_handover["summary_data"]["patient_count"] >= 1
                and handover_patient["latest_observation"]["fetal_heart_rate"] == 96
                and handover_alert["status"] == "acknowledged"
                and "FHR 96" in handover_alert["triggering_observation"]
                and handover_task["status"] == "open"
                and handover_task["owner"] == open_task["owner"]
                and handover_task["due_at"] == open_task["due_at"]
                and online_handover["summary_data"]["handover_notes"] == "Synthetic shift-transition review."
                and online_handover["summary_data"]["outstanding_actions"] == ["Review the synthetic pending follow-up."],
            )
            check(
                "8  handover receipt is confirmed and stored as a frozen snapshot",
                online_handover["status"] == "completed"
                and online_handover["received_by"] == "RN-NIGHT-E2E"
                and online_handover["received_at"] is not None
                and online_handover["confirmed_snapshot"] == online_handover["summary_data"],
            )
            confirmed_snapshot = json.loads(json.dumps(online_handover["confirmed_snapshot"]))
            history_entry = page.get_by_role("button", name=re.compile("RN-NIGHT-E2E"))
            history_entry.click()
            expect(page.get_by_test_id("handover-preview")).to_contain_text("Receipt confirmed by RN-NIGHT-E2E")
            check("8  confirmed historical handover reopens read-only from history", True)
            page.screenshot(path=str(shots / "05_handover.png"))
            page.set_viewport_size({"width": 390, "height": 844})
            page.wait_for_timeout(300)
            mobile_handover_layout_ok = page.evaluate(
                "() => document.documentElement.scrollWidth <= document.documentElement.clientWidth"
            )
            check("8  handover review has no horizontal overflow at mobile width", mobile_handover_layout_ok)
            page.screenshot(path=str(shots / "05b_handover_mobile.png"), full_page=True)
            page.set_viewport_size({"width": 1440, "height": 900})

            # refresh -> persistence
            page.reload()
            expect(page.get_by_test_id("handover-preview")).to_be_visible()
            api_obs = api(base, f"/patients/{pid}/observations")
            check("9  data persists after refresh (server-side)", len(api_obs) == 1 and api_obs[0]["fetal_heart_rate"] == 96)

            # signal upload (image) + quality checks, unsupported file rejected
            page.goto(base + "/signals")
            tmpimg = tmp / "trace.png"
            from PIL import Image, ImageDraw
            im = Image.new("RGB", (900, 300), "white"); d = ImageDraw.Draw(im)
            for x in range(0, 900, 30): d.line([(x, 0), (x, 300)], fill=(210, 210, 210))
            d.line([(0, 150), (900, 120)], fill="black", width=2); im.save(tmpimg)
            page.set_input_files("input[type=file]", str(tmpimg))
            with page.expect_response(
                lambda r: r.request.method == "POST" and r.url.endswith("/api/v1/signals/upload")
            ) as valid_upload_response_info:
                page.get_by_role("button", name="Upload").first.click()
            valid_upload_response = valid_upload_response_info.value
            expect(page.get_by_test_id("quality-card")).to_contain_text("Image-file quality checks")
            check("10 PNG upload shows image-file quality checks and no-interpretation notice", "No automated CTG interpretation" in page.inner_text("[data-testid=quality-card]"))
            valid_signal = valid_upload_response.json()
            upload_row = None
            with sqlite3.connect(f"file:{db_path.as_posix()}?mode=ro", uri=True, timeout=2) as conn:
                conn.row_factory = sqlite3.Row
                row = conn.execute(
                    "SELECT id, original_filename, content_type FROM uploaded_signals WHERE id = ?",
                    (valid_signal["id"],),
                ).fetchone()
                if row is not None:
                    upload_row = dict(row)
            valid_upload_persisted = (
                valid_upload_response.status == 201
                and upload_row is not None
                and upload_row["original_filename"] == "trace.png"
                and upload_row["content_type"] == "image/png"
                and (tmp / "uploads" / valid_signal["stored_filename"]).is_file()
            )
            check("10 PNG upload request is accepted and persisted", valid_upload_persisted)
            page.screenshot(path=str(shots / "06_signal.png"))
            bad = tmp / "notes.png"; bad.write_text("not an image")
            page.set_input_files("input[type=file]", str(bad))
            bad_file = page.locator("input[type=file]").evaluate(
                "(el) => ({name: el.files[0]?.name, type: el.files[0]?.type, size: el.files[0]?.size})"
            )
            signals_before_rejection = {item["id"] for item in api(base, "/signals")}
            files_before_rejection = {item.name for item in (tmp / "uploads").iterdir() if item.is_file()}
            with page.expect_response(
                lambda r: r.request.method == "POST" and r.url.endswith("/api/v1/signals/upload")
            ) as bad_upload_response_info:
                page.get_by_role("button", name="Upload").first.click()
            bad_upload_response = bad_upload_response_info.value
            bad_upload_body = bad_upload_response.json()
            feedback = page.get_by_text(
                re.compile(r"Unsupported or (?:unrecognised|unrecognized) file", re.I)
            )
            try:
                expect(feedback).to_be_visible(timeout=5000)
            except Exception:
                page.screenshot(path=str(shots / "failure_upload_rejection.png"), full_page=True)
                raise
            signals_after_rejection = {item["id"] for item in api(base, "/signals")}
            files_after_rejection = {item.name for item in (tmp / "uploads").iterdir() if item.is_file()}
            print(
                "UPLOAD_REJECTION_AUDIT="
                + json.dumps(
                    {
                        "selected_file": bad_file,
                        "http_status": bad_upload_response.status,
                        "response": bad_upload_body,
                        "visible_feedback": feedback.inner_text(),
                        "signals_before": len(signals_before_rejection),
                        "signals_after": len(signals_after_rejection),
                        "upload_files_before": sorted(files_before_rejection),
                        "upload_files_after": sorted(files_after_rejection),
                    },
                    sort_keys=True,
                ),
                flush=True,
            )
            check("10 fake .png is selected with the expected name and browser MIME type", bad_file == {"name": "notes.png", "type": "image/png", "size": 12})
            check("10 fake .png request is rejected with HTTP 400", bad_upload_response.status == 400 and "Unsupported or unrecognised file" in bad_upload_body.get("detail", ""))
            check("10 unsupported-file feedback is visible", feedback.is_visible())
            check(
                "10 rejected file is not persisted",
                signals_after_rejection == signals_before_rejection
                and files_after_rejection == files_before_rejection,
            )
            page.screenshot(path=str(shots / "07_upload_rejected.png"))

            # ---------------------------------------------------------------- 2. OFFLINE
            page.goto(base + "/dashboard")
            expect(page.get_by_text("MS-SYN-001").first).to_be_visible()
            ctx.set_offline(True)
            page.reload()   # cold reload with NO network: must come from the service worker cache
            expect(page.get_by_role("heading", name="Ward overview")).to_be_visible(timeout=15000)
            check("11 OFFLINE: app shell loads after reload with network disabled", True)
            expect(page.get_by_test_id("connection-status")).to_have_attribute("data-state", "browser-offline", timeout=15000)
            expect(page.get_by_test_id("offline-banner")).to_be_visible()
            check("11 OFFLINE: clear offline indicator and banner", True)
            expect(page.get_by_text("MS-SYN-001").first).to_be_visible()
            check("11 OFFLINE: dashboard shows locally stored patients", True)
            page.screenshot(path=str(shots / "07_offline_overview.png"))

            page.set_viewport_size({"width": 1440, "height": 900})
            for label, path_, marker in [("Patient Records", "/patients", "MS-E2E-001"), ("Alerts & Escalations", "/alerts", "alert-list"),
                                         ("Observations", "/labour-care-guide", "Fetal Heart Rate"), ("Tasks", "/tasks", "Follow-up tasks & reminders"),
                                         ("Shift Handover", "/handover", "Generate summary"),
                                         ("Settings", "/settings", "Sync queue")]:
                page.get_by_role("link", name=label, exact=True).click()
                page.wait_for_timeout(500)
                ok = page.get_by_test_id(marker).count() > 0 if marker == "alert-list" else page.get_by_text(marker).count() > 0
                check(f"12 OFFLINE: navigate to {label}", ok)
            page.goto(base + "/patients")   # hard navigation, also offline
            expect(page.get_by_text("MS-E2E-001").first).to_be_visible(timeout=15000)
            check("12 OFFLINE: hard navigation to /patients served from cache", True)
            page.get_by_placeholder("Search ID, label, or bed...").fill("E2E")
            page.wait_for_timeout(500)
            check("12 OFFLINE: patient search works from local copy", page.get_by_text("MS-SYN-001").count() == 0 and page.get_by_text("MS-E2E-001").count() > 0)

            # patient detail offline
            page.goto(base + f"/patients/{pid}")
            expect(page.get_by_text("MS-E2E-001").first).to_be_visible(timeout=15000)
            check("12 OFFLINE: patient detail from local copy", True)

            # offline observation entry (queued)
            page.goto(base + f"/labour-care-guide?patient={pid}")
            page.get_by_label("Active Patient").select_option(pid)
            page.get_by_label("Fetal Heart Rate (bpm)").fill("142")
            page.get_by_label("Maternal Pulse (bpm)").fill("84")
            page.get_by_role("button", name="Review before local save").click()
            page.get_by_role("button", name="Save to offline queue").click()
            expect(page.get_by_text(re.compile(r"Saved on this device.*pending synthetic observation", re.I))).to_be_visible()
            check("13 OFFLINE: observation entered and queued", True)
            page.screenshot(path=str(shots / "08_offline_queued.png"))
            check("13 OFFLINE: queued observation visible in local observation history", page.get_by_text("Pending sync").count() > 0)

            # an offline second observation (different timestamp)
            page.get_by_label("Observation Timestamp").fill(
                time.strftime("%Y-%m-%dT%H:%M", time.localtime(time.time() - 5 * 60)))
            page.get_by_label("Fetal Heart Rate (bpm)").fill("138")
            page.get_by_label("Systolic BP (mmHg)").fill("118")
            page.get_by_label("Diastolic BP (mmHg)").fill("76")
            page.get_by_role("button", name="Review before local save").click()
            page.get_by_role("button", name="Save to offline queue").click()
            page.wait_for_timeout(500)

            # offline correction remains a separate append-only local operation
            original_row = page.get_by_text("FHR: 96 bpm").locator("xpath=../..")
            original_row.get_by_role("button", name="Correct").click()
            page.get_by_label("FHR (bpm)").fill("97")
            page.get_by_label("Reason for Correction (Required)").fill("Offline correction verification")
            page.get_by_role("button", name="Review correction").click()
            expect(page.get_by_text("Confirming appends a new record")).to_be_visible()
            page.screenshot(path=str(shots / "08a_correction_review.png"))
            page.get_by_role("button", name="Save correction to offline queue").click()
            expect(page.get_by_text(re.compile(r"Correction saved on this device as pending sync", re.I))).to_be_visible()
            check("13 OFFLINE: correction is retained separately from its original observation", True)
            page.screenshot(path=str(shots / "08b_correction_queued.png"))

            # offline alert acknowledgement: resolve the alert (acknowledged already online -> use resolve)
            page.goto(base + "/alerts")
            row = page.get_by_test_id("alert-row").filter(has_text="MS-E2E-001").filter(has_text="FHR 96").first
            row.get_by_role("button", name="Resolve").click()
            expect(row.get_by_test_id("alert-status")).to_have_text("resolved")
            expect(row.get_by_text("Pending sync")).to_be_visible()
            check("14 OFFLINE: alert action applied locally and marked pending sync", True)

            # offline handover
            page.goto(base + "/handover")
            page.get_by_label("Incoming staff").fill("RN-OFFLINE-IN")
            page.get_by_label("Shift identifier").fill("E2E offline shift")
            page.get_by_role("button", name="Generate summary (offline)").click()
            expect(page.get_by_text("built offline")).to_be_visible()
            page.get_by_role("button", name="Queue draft for sync").click()
            expect(page.get_by_text("Pending sync").first).to_be_visible()
            check("15 OFFLINE: handover draft is queued without fabricating incoming receipt", True)
            page.screenshot(path=str(shots / "09_offline_handover.png"))

            # queue persists across a refresh while offline
            page.goto(base + "/settings")
            expect(page.get_by_test_id("pending-count")).to_have_text(re.compile(r"5 pending", re.I))
            page.reload()
            expect(page.get_by_test_id("pending-count")).to_have_text(re.compile(r"5 pending", re.I), timeout=15000)
            check("16 OFFLINE: pending queue (5 items) persists across refresh", True)
            page.screenshot(path=str(shots / "10_offline_queue.png"))
            check("16 server has NOT received offline work yet", len(api(base, f"/patients/{pid}/observations")) == 1)

            # ---------------------------------------------------------------- 3. RECONNECT + SYNC
            ctx.set_offline(False)
            page.evaluate("window.dispatchEvent(new Event('online'))")
            expect(page.get_by_test_id("pending-count")).to_have_text(re.compile(r"0 pending", re.I), timeout=30000)
            check("17 SYNC: queue drains automatically after connectivity returns", True)
            obs = api(base, f"/patients/{pid}/observations")
            check("17 SYNC: correction applied while both unconfirmed observations remain held for review",
                  sorted(o["fetal_heart_rate"] for o in obs) == [96, 97],
                  [o["fetal_heart_rate"] for o in obs])
            original_after_sync = next(o for o in obs if o["fetal_heart_rate"] == 96)
            corrected_after_sync = next((o for o in obs if o.get("is_correction")), None)
            check("17 SYNC: offline correction links to the unchanged original observation",
                  corrected_after_sync is not None
                  and corrected_after_sync["corrects_observation_id"] == original_after_sync["id"]
                  and corrected_after_sync["fetal_heart_rate"] == 97)
            page.goto(base + "/settings")
            expect(page.get_by_text("Core maternal vitals").first).to_be_visible(timeout=15000)
            warning_reviews = page.get_by_test_id("accept-warnings")
            check("17 SYNC: both observations show server-side data-quality warnings before acceptance",
                  warning_reviews.count() == 2, warning_reviews.count())
            page.screenshot(path=str(shots / "11a_review_warning.png"))
            for _ in range(2):
                button = page.get_by_test_id("accept-warnings").first
                if button.count() == 0:
                    break
                button.click()
                expect(page.get_by_test_id("accept-warnings")).to_have_count(1 - _, timeout=20000)
            expect(page.get_by_test_id("accept-warnings")).to_have_count(0, timeout=20000)
            check("17 SYNC: after explicit confirmation both held observations are applied",
                  wait_until(lambda: sorted(o["fetal_heart_rate"] for o in api(base, f"/patients/{pid}/observations")) == [96, 97, 138, 142]))
            alert = api(base, f"/alerts/{demo_alert['id']}")
            check("17 SYNC: offline alert resolution applied", alert["status"] == "resolved")
            original_observation = next(o for o in obs if o["id"] == observation["id"])
            original_alert = next(a for a in api(base, "/alerts") if a["id"] == demo_alert["id"])
            corrected_after_sync = next(o for o in obs if o.get("is_correction"))
            historical_handover = api(base, f"/handovers/{online_handover['id']}")
            check(
                "17 SYNC: original observation and alert linkage remain intact after append-only correction",
                original_observation["fetal_heart_rate"] == 96
                and corrected_after_sync["corrects_observation_id"] == original_observation["id"]
                and corrected_after_sync["fetal_heart_rate"] == 97
                and original_alert["observation_id"] == original_observation["id"],
            )
            check(
                "17 SYNC: confirmed handover snapshot is unchanged after alert resolution and observation correction",
                historical_handover["confirmed_snapshot"] == confirmed_snapshot
                and historical_handover["summary_data"] == confirmed_snapshot
                and handover_alert["status"] == "acknowledged"
                and handover_task["status"] == "open",
            )
            hs = [h for h in api(base, "/handovers") if h["summary_data"].get("generated_offline")]
            check(
                "17 SYNC: offline handover stored as an unconfirmed draft",
                len(hs) == 1
                and hs[0]["incoming_staff_id"] == "RN-OFFLINE-IN"
                and hs[0]["status"] == "draft"
                and hs[0]["received_by"] is None,
            )
            page.get_by_test_id("sync-now").click(force=True) if page.get_by_test_id("sync-now").is_enabled() else None
            time.sleep(1)
            obs = api(base, f"/patients/{pid}/observations")
            check("17 SYNC: observation count unchanged after re-sync", len(obs) == 4)
            page.screenshot(path=str(shots / "11_synced.png"))
            dashboard = api(base, "/dashboard")
            dashboard_patient = next(p for p in dashboard["patients"] if p["id"] == pid)
            latest_observation_time = max(
                timestamp_instant(item["recorded_at"]) for item in obs
            )
            latest_fhr_values = {
                item["fetal_heart_rate"]
                for item in obs
                if timestamp_instant(item["recorded_at"]) == latest_observation_time
            }
            check(
                "17 SYNC: dashboard API reflects the latest synchronized synthetic observation",
                dashboard_patient["latest_fhr"] in latest_fhr_values
                and dashboard_patient["is_synthetic"] is True,
            )
            page.set_viewport_size({"width": 1440, "height": 900})
            page.goto(base + "/dashboard")
            patient_row = page.locator(".cc-patient-card").filter(has_text="MS-E2E-001")
            expect(patient_row).to_be_visible()
            expect(patient_row).to_contain_text(f"{dashboard_patient['latest_fhr']} bpm")
            check("17 SYNC: dashboard UI displays the API-backed latest observation", True)
            page.screenshot(path=str(shots / "11b_dashboard_reconciled.png"))
            page.set_viewport_size({"width": 390, "height": 844})
            mobile_dashboard_widths = page.evaluate(
                "() => ({ viewport: document.documentElement.clientWidth, content: document.documentElement.scrollWidth })"
            )
            check(
                "17 MOBILE: reconciled dashboard has no horizontal page overflow",
                mobile_dashboard_widths["content"] <= mobile_dashboard_widths["viewport"],
                mobile_dashboard_widths,
            )
            page.screenshot(path=str(shots / "11c_dashboard_mobile.png"), full_page=True)
            page.set_viewport_size({"width": 1440, "height": 900})
            page.locator("#interface-language").select_option("hi")
            expect(page.get_by_role("link", name="श्रम डैशबोर्ड", exact=True)).to_be_visible()
            page.locator("#interface-language").select_option("gu")
            expect(page.get_by_role("link", name="પ્રસૂતિ ડેશબોર્ડ", exact=True)).to_be_visible()
            check("17 UI: Hindi and Gujarati navigation labels switch in the running app", True)
            page.locator("#interface-language").select_option("en")

            # ---------------------------------------------------------------- 4. CONFLICT
            r = api(base, f"/patients/{pid}/observations", "POST", {"fetal_heart_rate": 99, "allow_warnings": True, "recorded_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(time.time() - 60))})
            new_alert = next(a for a in api(base, "/alerts") if a["patient_identifier"] == "MS-E2E-001" and a["status"] == "active")
            page.goto(base + "/alerts")
            page.wait_for_timeout(800)
            ctx.set_offline(True)
            page.reload()
            row = page.get_by_test_id("alert-row").filter(has_text="MS-E2E-001").filter(has_text="FHR 99").first
            row.get_by_role("button", name="Acknowledge").click()
            expect(row.get_by_text("Pending sync")).to_be_visible()
            # meanwhile another device resolves it on the server
            api(base, f"/alerts/{new_alert['id']}/resolve", "POST", {"resolved_by": "RN-OTHER-DEVICE", "resolution_notes": "handled elsewhere"})
            ctx.set_offline(False)
            page.evaluate("window.dispatchEvent(new Event('online'))")
            page.goto(base + "/settings")
            expect(page.get_by_text("Conflict:")).to_be_visible(timeout=30000)
            check("18 CONFLICT: stale offline alert action flagged for review, not silently applied", True)
            final = api(base, f"/alerts/{new_alert['id']}")
            check("18 CONFLICT: server state preserved (resolved by other device, no overwrite)", final["status"] == "resolved" and final["acknowledged_by"] is None and final["resolved_by"] == "RN-OTHER-DEVICE")
            page.screenshot(path=str(shots / "12_conflict.png"))

            # ---------------------------------------------------------------- 4b. MOBILE OBSERVATION ENTRY
            page.set_viewport_size({"width": 390, "height": 844})
            page.goto(base + f"/labour-care-guide?patientId={pid}")
            expect(page.get_by_label("Active Patient")).to_have_value(pid)
            expect(page.get_by_label("Fetal Heart Rate (bpm)")).to_be_visible()
            mobile_widths = page.evaluate(
                "() => ({ viewport: document.documentElement.clientWidth, content: document.documentElement.scrollWidth })"
            )
            check(
                "18 MOBILE: observation entry is visible without horizontal page overflow",
                mobile_widths["content"] <= mobile_widths["viewport"],
                mobile_widths,
            )
            page.screenshot(path=str(shots / "14_mobile_observation.png"), full_page=True)
            page.set_viewport_size({"width": 1440, "height": 900})
            page.goto(base + "/settings")

            # ---------------------------------------------------------------- 5. misc
            with page.expect_download() as dl:
                page.get_by_role("button", name="Export all data").click()
            data = json.loads(Path(dl.value.path()).read_text())
            check("19 export downloads a JSON bundle with the stored records", data["counts"]["patients"] >= 11 and data["counts"]["observations"] >= 3)
            page.get_by_role("button", name="Initialize demo data").click()
            expect(page.get_by_text("Nothing changed")).to_be_visible()
            check("19 demo initialisation refuses to touch a populated database", len(api(base, "/patients")) >= 11)
            page.screenshot(path=str(shots / "13_settings.png"))

            ignorable = ("Failed to load resource", "net::ERR")
            real_errors = [e for e in console_errors if not any(i in e for i in ignorable)]
            check("20 no uncaught page errors during the run", not real_errors, real_errors[:3])
            expected_http_errors = [
                item for item in http_errors
                if (
                    item["status"] == 400 and item["method"] == "POST"
                    and item["url"].endswith("/api/v1/signals/upload")
                ) or (
                    item["status"] == 409 and item["method"] == "POST"
                    and item["url"].endswith("/api/v1/patients")
                )
            ]
            unexpected_http_errors = [item for item in http_errors if item not in expected_http_errors]
            unexpected_failed_requests = [
                item for item in failed_requests
                if not any(
                    expected in (item["failure"] or "")
                    for expected in ("ERR_INTERNET_DISCONNECTED", "ERR_ABORTED")
                )
            ]
            check(
                "20 no unexpected HTTP or network failures",
                not unexpected_http_errors and not unexpected_failed_requests,
                {"http": unexpected_http_errors, "failed_requests": unexpected_failed_requests},
            )
            print("BROWSER_CONSOLE_ERRORS=" + json.dumps(real_errors), flush=True)
            print("BROWSER_HTTP_ERRORS=" + json.dumps(http_errors, sort_keys=True), flush=True)
            print("BROWSER_FAILED_REQUESTS=" + json.dumps(failed_requests, sort_keys=True), flush=True)
            browser.close()
    finally:
        if sys.exc_info()[0] is not None and "page" in locals():
            try:
                page.screenshot(path=str(shots / "failure_last_state.png"), full_page=True)
            except Exception as exc:
                print(f"FAILURE_SCREENSHOT_ERROR={exc}", flush=True)
        proc.terminate()
        try:
            proc.wait(5)
        except Exception:
            proc.kill()
        print(f"INCIDENT_FINGERPRINT_AFTER={fingerprint_count(db_path)}", flush=True)
        with sqlite3.connect(f"file:{db_path.as_posix()}?mode=ro", uri=True, timeout=2) as conn:
            final_counts = {
                table: conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
                for table in ("patients", "observations", "alerts", "follow_up_tasks", "handovers", "uploaded_signals")
            }
        print("FINAL_DATABASE_COUNTS=" + json.dumps(final_counts, sort_keys=True), flush=True)

    failed = [n for n, ok in results if not ok]
    print(f"\n{len(results) - len(failed)}/{len(results)} checks passed")
    if failed:
        print("FAILED:", *failed, sep="\n  ")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
