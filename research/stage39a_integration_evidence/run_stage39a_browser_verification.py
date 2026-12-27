from __future__ import annotations

import asyncio
import json
import os
import shutil
import socket
import subprocess
import tempfile
import time
import urllib.error
import urllib.request
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from playwright.async_api import Error as PlaywrightError
from playwright.async_api import async_playwright


ROOT = Path(__file__).resolve().parents[2]
BACKEND = ROOT / "backend"
FRONTEND_DIST = ROOT / "frontend" / "dist"
EVIDENCE = Path(__file__).resolve().parent
RUN_EVIDENCE = EVIDENCE / f"run-{uuid.uuid4().hex[:8]}"
RUN_EVIDENCE.mkdir(parents=True, exist_ok=False)
RESULT_PATH = RUN_EVIDENCE / "browser-integration-results.json"


def free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def request_json(url: str, method: str = "GET", body: dict[str, Any] | None = None) -> Any:
    data = json.dumps(body).encode("utf-8") if body is not None else None
    request = urllib.request.Request(
        url,
        data=data,
        method=method,
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(request, timeout=10) as response:
        raw = response.read()
        return json.loads(raw) if raw else None


def read_db_counts(db_path: Path) -> dict[str, int]:
    import sqlite3

    connection = sqlite3.connect(f"file:{db_path.as_posix()}?mode=ro", uri=True, timeout=5)
    try:
        tables = {
            row[0]
            for row in connection.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table'"
            )
        }
        counts = {}
        for table in ("patients", "observations", "sync_receipts"):
            if table in tables:
                counts[table] = int(
                    connection.execute(f'SELECT COUNT(*) FROM "{table}"').fetchone()[0]
                )
        return counts
    finally:
        connection.close()


async def main() -> None:
    result: dict[str, Any] = {
        "scope": "new disposable synthetic SQLite DB and new persistent Chromium profile",
        "project_root": str(ROOT),
        "preservation": {
            "existing_browser_profile_opened": False,
            "stage39_uncertain_operations_touched": False,
            "previous_evidence_overwritten": False,
            "application_source_modified": False,
            "protected_database_used": False,
        },
        "checks": [],
        "screenshots": [],
        "errors": [],
    }
    temp_root = Path(tempfile.mkdtemp(prefix="maternasense-stage39a-"))
    profile = temp_root / "chromium-profile"
    db_path = temp_root / "synthetic.sqlite"
    port = free_port()
    base_url = f"http://127.0.0.1:{port}"
    backend_log_path = RUN_EVIDENCE / "backend-runtime.log"
    backend_log = backend_log_path.open("w", encoding="utf-8")
    server: subprocess.Popen[str] | None = None
    browser_context = None
    browser_errors: list[dict[str, str]] = []
    request_failures: list[dict[str, str]] = []
    response_errors: list[dict[str, Any]] = []
    sync_requests: list[dict[str, Any]] = []
    sync_attempts = 0
    sync_request_started = asyncio.Event()
    allow_sync_commit = asyncio.Event()
    lost_response_committed = asyncio.Event()
    release_lost_response = asyncio.Event()
    observation_ids: list[str] = []
    patient: dict[str, Any] | None = None
    failure: str | None = None

    def record(name: str, passed: bool, detail: Any = None) -> None:
        result["checks"].append(
            {"name": name, "result": "PASS" if passed else "FAIL", "detail": detail}
        )

    def require(name: str, passed: bool, detail: Any = None) -> None:
        record(name, passed, detail)
        if not passed:
            raise AssertionError(f"{name}: {detail}")

    try:
        if FRONTEND_DIST.resolve().is_relative_to(ROOT.resolve()) is False:
            raise RuntimeError("Built frontend distribution is outside the project root.")
        if temp_root.resolve().is_relative_to(ROOT.resolve()):
            raise RuntimeError("Disposable database/profile unexpectedly resolved inside project.")

        env = os.environ.copy()
        env.update(
            {
                "APP_ENV": "test",
                "DATABASE_URL": f"sqlite:///{db_path.as_posix()}",
                "UPLOAD_DIR": str(temp_root / "uploads"),
                "OVERDUE_SWEEP_SECONDS": "0",
                "FRONTEND_DIST": str(FRONTEND_DIST),
                "API_ACCESS_TOKEN": "",
            }
        )
        server = subprocess.Popen(
            [
                str(BACKEND.parent / ".venv" / "Scripts" / "python.exe"),
                "-m",
                "uvicorn",
                "app.main:app",
                "--host",
                "127.0.0.1",
                "--port",
                str(port),
            ],
            cwd=BACKEND,
            env=env,
            stdout=backend_log,
            stderr=subprocess.STDOUT,
            text=True,
        )
        result["runtime"] = {
            "python_database": str(db_path),
            "database_outside_project": not db_path.resolve().is_relative_to(ROOT.resolve()),
            "browser_profile": str(profile),
            "server_pid": server.pid,
            "url": base_url,
        }

        deadline = time.monotonic() + 40
        while time.monotonic() < deadline:
            if server.poll() is not None:
                raise RuntimeError(f"Backend exited during startup with {server.returncode}.")
            try:
                health = request_json(f"{base_url}/api/v1/health")
                if health:
                    break
            except Exception:
                time.sleep(0.25)
        else:
            raise RuntimeError("Disposable backend did not become healthy.")

        now = datetime.now(timezone.utc)
        patient = request_json(
            f"{base_url}/api/v1/patients",
            "POST",
            {
                "patient_identifier": f"MS-STAGE39A-{uuid.uuid4().hex[:8].upper()}",
                "display_label": "Synthetic Stage39A Browser Case",
                "bed_number": "TEST-39A",
                "admission_time": (now - timedelta(hours=2)).isoformat(),
                "status": "active",
                "labour_stage": "active_first",
                "gravida": 1,
                "para": 0,
                "gestational_age_weeks": 39.0,
                "risk_notes": "Synthetic integration verification only",
                "is_synthetic": True,
            },
        )
        patient_id = patient["id"]
        request_json(
            f"{base_url}/api/v1/patients/{patient_id}/observations",
            "POST",
            {
                "recorded_at": (now - timedelta(minutes=10)).isoformat(),
                "fetal_heart_rate": 140,
                "maternal_pulse": 84,
                "systolic_bp": 118,
                "diastolic_bp": 76,
                "temperature_c": 36.8,
                "contractions_per_10min": 3,
                "contraction_duration_sec": 42,
                "cervical_dilation_cm": 4.0,
                "amniotic_fluid": "clear",
                "maternal_symptoms": [],
                "clinician_notes": "Synthetic Stage39A baseline",
                "recorded_by": "stage39a-test",
                "allow_warnings": True,
                "is_synthetic": True,
            },
        )
        result["synthetic_patient"] = {
            "id": patient_id,
            "identifier": patient["patient_identifier"],
            "initial_observations": 1,
        }
        record("Disposable backend and synthetic baseline created", True)

        async with async_playwright() as playwright:
            browser_context = await playwright.chromium.launch_persistent_context(
                str(profile),
                headless=True,
                viewport={"width": 1440, "height": 1000},
                service_workers="allow",
            )
            page = browser_context.pages[0] if browser_context.pages else await browser_context.new_page()
            page.on("pageerror", lambda exc: browser_errors.append({"kind": "pageerror", "text": str(exc)}))
            page.on(
                "console",
                lambda message: browser_errors.append({"kind": "console", "text": message.text})
                if message.type == "error"
                else None,
            )
            page.on(
                "requestfailed",
                lambda request: request_failures.append(
                    {"url": request.url, "failure": request.failure or "unknown"}
                ),
            )
            page.on(
                "response",
                lambda response: response_errors.append(
                    {"url": response.url, "status": response.status}
                )
                if response.status >= 400
                else None,
            )

            response = await page.goto(base_url, wait_until="networkidle", timeout=30000)
            require("Dashboard loads", response is not None and response.status == 200, response.status if response else None)
            await page.evaluate("() => navigator.serviceWorker?.ready")
            await page.wait_for_timeout(500)
            if not await page.evaluate("() => !!navigator.serviceWorker?.controller"):
                await page.reload(wait_until="networkidle")
            result["service_worker_controlled_before_offline"] = await page.evaluate(
                "() => !!navigator.serviceWorker?.controller"
            )
            result["screenshots"].append("01-dashboard-desktop.png")
            await page.screenshot(path=str(RUN_EVIDENCE / "01-dashboard-desktop.png"), full_page=True)

            route_results: list[dict[str, Any]] = []
            route_paths = [
                ("/", "dashboard"),
                ("/patients", "patient registry"),
                (f"/patients/{patient_id}", "patient detail"),
                ("/alerts", "alerts"),
                ("/handover", "handover"),
            ]
            for route_path, label in route_paths:
                route_response = await page.goto(
                    base_url + route_path, wait_until="networkidle", timeout=30000
                )
                body_text = await page.locator("body").inner_text()
                loaded = bool(route_response and route_response.status == 200 and len(body_text.strip()) > 60)
                route_results.append(
                    {
                        "route": route_path,
                        "label": label,
                        "status": route_response.status if route_response else None,
                        "body_characters": len(body_text),
                        "loaded": loaded,
                    }
                )
                if route_path == f"/patients/{patient_id}":
                    require(
                        "Patient detail contains synthetic case",
                        patient["patient_identifier"] in body_text,
                        body_text[:500],
                    )
                if route_path == "/alerts":
                    result["screenshots"].append("02-alerts-desktop.png")
                    await page.screenshot(path=str(RUN_EVIDENCE / "02-alerts-desktop.png"), full_page=True)
                if route_path == "/handover":
                    result["screenshots"].append("03-handover-desktop.png")
                    await page.screenshot(path=str(RUN_EVIDENCE / "03-handover-desktop.png"), full_page=True)
            require("Dashboard, patient list/detail, alerts and handover routes", all(row["loaded"] for row in route_results), route_results)
            result["route_results"] = route_results
            await page.goto(base_url, wait_until="networkidle")
            await page.get_by_role("link", name="Patient Records", exact=True).click()
            await page.wait_for_url(f"{base_url}/patients")
            await page.get_by_role("link", name="Shift Reports", exact=True).click()
            await page.wait_for_url(f"{base_url}/handover")
            record("Primary navigation links open patient and handover routes", True, page.url)
            online_errors = {
                "console_or_page_errors": list(browser_errors),
                "failed_requests": list(request_failures),
                "http_errors": list(response_errors),
            }
            require("No application console or request errors during online route regression", not any(online_errors.values()), online_errors)

            mobile_results = []
            for route_path in ("/", "/patients", f"/patients/{patient_id}", "/alerts", "/handover"):
                await page.set_viewport_size({"width": 390, "height": 844})
                await page.goto(base_url + route_path, wait_until="networkidle", timeout=30000)
                dimensions = await page.evaluate(
                    "() => ({width: innerWidth, documentWidth: document.documentElement.scrollWidth, bodyWidth: document.body.scrollWidth})"
                )
                mobile_results.append({"route": route_path, **dimensions, "no_horizontal_overflow": dimensions["documentWidth"] <= dimensions["width"]})
            require("Mobile 390px routes have no horizontal overflow", all(row["no_horizontal_overflow"] for row in mobile_results), mobile_results)
            result["mobile_layouts"] = mobile_results

            tablet_results = []
            for route_path in ("/", "/patients", f"/patients/{patient_id}", "/alerts", "/handover"):
                await page.set_viewport_size({"width": 1024, "height": 900})
                route_response = await page.goto(base_url + route_path, wait_until="networkidle", timeout=30000)
                dimensions = await page.evaluate(
                    "() => ({width: innerWidth, documentWidth: document.documentElement.scrollWidth, bodyWidth: document.body.scrollWidth})"
                )
                tablet_results.append(
                    {
                        "route": route_path,
                        "status": route_response.status if route_response else None,
                        **dimensions,
                        "no_horizontal_overflow": dimensions["documentWidth"] <= dimensions["width"],
                    }
                )
                if route_path == "/":
                    result["screenshots"].append("09-dashboard-tablet-1024.png")
                    await page.screenshot(path=str(RUN_EVIDENCE / "09-dashboard-tablet-1024.png"), full_page=True)
            require("Tablet 1024px routes have no horizontal overflow", all(row["no_horizontal_overflow"] and row["status"] == 200 for row in tablet_results), tablet_results)
            result["tablet_layouts"] = tablet_results

            await page.set_viewport_size({"width": 1440, "height": 1000})
            await page.goto(f"{base_url}/labour-care-guide?patientId={patient_id}", wait_until="networkidle")
            await page.wait_for_selector('[data-testid="observation-form"]', timeout=15000)
            await browser_context.set_offline(True)
            await page.get_by_test_id("connection-status").get_by_text("Browser offline").wait_for(timeout=10000)

            async def save_synthetic_observation(fhr: str, pulse: str, note: str) -> None:
                await page.locator("#labourcareguide-fetal-heart-rate-bpm").fill(fhr)
                await page.locator("#labourcareguide-maternal-pulse-bpm").fill(pulse)
                await page.locator("#labourcareguide-systolic-bp-mmhg").fill("118")
                await page.locator("#labourcareguide-diastolic-bp-mmhg").fill("76")
                await page.locator("#labourcareguide-clinician-notes").fill(note)
                await page.get_by_role("button", name="Save on this device").click()
                await page.get_by_text("Saved on this device as a pending synthetic observation", exact=False).wait_for(timeout=10000)

            await save_synthetic_observation("138", "82", "Synthetic Stage39A offline observation A")
            await save_synthetic_observation("142", "86", "Synthetic Stage39A offline observation B")

            async def queue_snapshot() -> list[dict[str, Any]]:
                return await page.evaluate(
                    """async () => {
                      const db = await new Promise((resolve, reject) => {
                        const request = indexedDB.open('maternasense');
                        request.onsuccess = () => resolve(request.result);
                        request.onerror = () => reject(request.error);
                      });
                      const names = ['outbox', 'observationQueue'];
                      const output = {};
                      for (const name of names) {
                        if (!db.objectStoreNames.contains(name)) { output[name] = null; continue; }
                        output[name] = await new Promise((resolve, reject) => {
                          const request = db.transaction(name, 'readonly').objectStore(name).getAll();
                          request.onsuccess = () => resolve(request.result);
                          request.onerror = () => reject(request.error);
                        });
                      }
                      db.close();
                      return output;
                    }"""
                )

            queue = await queue_snapshot()
            pending_rows = [row for row in (queue.get("outbox") or []) if row.get("state") == "pending"]
            observation_ids = [str(row["key"]) for row in pending_rows]
            require("Two synthetic observations persisted locally while browser offline", len(pending_rows) == 2 and len(set(observation_ids)) == 2, {"operation_ids": observation_ids, "outbox_count": len(queue.get("outbox") or []), "observation_queue_count": len(queue.get("observationQueue") or [])})
            result["offline_queue"] = {
                "operation_ids": observation_ids,
                "payloads": [
                    {
                        "key": row["key"],
                        "fetal_heart_rate": row["payload"].get("fetal_heart_rate"),
                        "synthetic": row.get("synthetic"),
                    }
                    for row in pending_rows
                ],
                "outbox_count": len(queue.get("outbox") or []),
                "observation_queue_count": len(queue.get("observationQueue") or []),
            }
            result["screenshots"].append("04-offline-pending-locally.png")
            await page.screenshot(path=str(RUN_EVIDENCE / "04-offline-pending-locally.png"), full_page=True)

            await browser_context.close()
            browser_context = await playwright.chromium.launch_persistent_context(
                str(profile),
                headless=True,
                viewport={"width": 1440, "height": 1000},
                service_workers="allow",
            )
            page = browser_context.pages[0] if browser_context.pages else await browser_context.new_page()
            page.on("pageerror", lambda exc: browser_errors.append({"kind": "pageerror", "text": str(exc)}))
            page.on(
                "console",
                lambda message: browser_errors.append({"kind": "console", "text": message.text})
                if message.type == "error"
                else None,
            )
            page.on(
                "requestfailed",
                lambda request: request_failures.append(
                    {"url": request.url, "failure": request.failure or "unknown"}
                ),
            )
            page.on(
                "response",
                lambda response: response_errors.append(
                    {"url": response.url, "status": response.status}
                )
                if response.status >= 400
                else None,
            )
            await browser_context.set_offline(True)
            await page.goto(
                f"{base_url}/labour-care-guide?patientId={patient_id}",
                wait_until="domcontentloaded",
                timeout=30000,
            )
            await page.get_by_test_id("observation-form").wait_for(timeout=15000)
            reopened_queue = await queue_snapshot()
            reopened_pending = [row for row in (reopened_queue.get("outbox") or []) if row.get("state") == "pending"]
            reopened_ids = [str(row["key"]) for row in reopened_pending]
            require("Pending operations survive browser close/reopen and offline reload", set(reopened_ids) == set(observation_ids), {"before": observation_ids, "after": reopened_ids, "service_worker_controlled": await page.evaluate("() => !!navigator.serviceWorker?.controller")})
            result["browser_reopen"] = {"operation_ids_before": observation_ids, "operation_ids_after": reopened_ids}

            api_blocked: list[str] = []

            async def block_backend(route: Any) -> None:
                api_blocked.append(route.request.url)
                await route.abort()

            await browser_context.route("**/api/v1/**", block_backend)
            await browser_context.set_offline(False)
            await page.goto(base_url, wait_until="domcontentloaded")
            await page.get_by_test_id("connection-status").get_by_text("Backend unavailable").wait_for(timeout=20000)
            status_text = await page.get_by_test_id("connection-status").inner_text()
            require("Online browser with unavailable backend is not shown as healthy", "Backend unavailable" in status_text, status_text)
            result["backend_unavailable_status"] = status_text
            result["screenshots"].append("05-backend-unavailable.png")
            await page.screenshot(path=str(RUN_EVIDENCE / "05-backend-unavailable.png"), full_page=True)

            blocked_sync_attempts: list[str] = []

            async def block_automatic_sync(route: Any) -> None:
                blocked_sync_attempts.append(route.request.url)
                await route.abort()

            await browser_context.route("**/api/v1/sync/batch", block_automatic_sync)
            await browser_context.unroute("**/api/v1/**", block_backend)
            await page.goto(f"{base_url}/settings#sync", wait_until="networkidle")
            await page.get_by_role("button", name="Check now").click()
            await page.get_by_text("2 pending locally", exact=False).wait_for(timeout=10000)
            await page.wait_for_timeout(500)
            await browser_context.unroute("**/api/v1/sync/batch", block_automatic_sync)

            async def intercept_first_sync(route: Any) -> None:
                nonlocal sync_attempts
                body = route.request.post_data_json
                first_attempt = sync_attempts == 0
                sync_attempts += 1
                if first_attempt:
                    sync_request_started.set()
                    await allow_sync_commit.wait()
                response = await route.fetch(timeout=20000)
                response_body = await response.json()
                sync_requests.append(
                    {
                        "request": body,
                        "response": response_body,
                        "status": response.status,
                        "response_dropped": first_attempt,
                    }
                )
                if first_attempt:
                    lost_response_committed.set()
                    await release_lost_response.wait()
                    await route.abort()
                else:
                    await route.fulfill(response=response)

            await browser_context.route("**/api/v1/sync/batch", intercept_first_sync)
            await page.get_by_test_id("sync-now").click()
            await asyncio.wait_for(sync_request_started.wait(), timeout=15)
            await page.wait_for_timeout(250)
            status_locator = page.get_by_test_id("connection-status")
            sync_status = {
                "data_state": await status_locator.get_attribute("data-state"),
                "text": await status_locator.inner_text(),
            }
            result["synchronizing_status"] = sync_status
            record(
                "Synchronizing status is shown while the backend request is in flight",
                sync_status["data_state"] == "syncing",
                sync_status,
            )
            result["screenshots"].append("06-synchronizing.png")
            await page.screenshot(path=str(RUN_EVIDENCE / "06-synchronizing.png"), full_page=True)
            allow_sync_commit.set()
            await asyncio.wait_for(lost_response_committed.wait(), timeout=20)
            first_request = sync_requests[0]["request"]
            first_response = sync_requests[0]["response"]
            first_ids = [
                op.get("client_op_id")
                for op in first_request.get("operations", [])
                if op.get("client_op_id")
            ]
            require(
                "First sync response was dropped after backend committed the batch",
                sync_requests[0]["response_dropped"]
                and len(first_ids) >= 1
                and len(first_response.get("results", [])) == len(first_ids)
                and all(row.get("status") == "applied" for row in first_response.get("results", [])),
                {"request_ids": first_ids, "response_summary": first_response.get("summary"), "statuses": [row.get("status") for row in first_response.get("results", [])]},
            )
            release_lost_response.set()
            await page.wait_for_timeout(1500)
            if page.url != f"{base_url}/settings#sync":
                await page.goto(f"{base_url}/settings#sync", wait_until="networkidle")
            if await page.get_by_test_id("pending-count").inner_text() != "0 pending locally":
                if await page.get_by_test_id("sync-now").is_enabled():
                    await page.get_by_test_id("sync-now").click()
            await page.get_by_test_id("pending-count").get_by_text("0 pending locally").wait_for(timeout=20000)
            await page.get_by_test_id("sync-counts").get_by_text("2 acknowledged by server", exact=False).wait_for(timeout=10000)
            retry_results = sync_requests[-1]["response"].get("results", [])
            retried_ids = {
                row.get("client_op_id")
                for row in retry_results
                if row.get("client_op_id") in first_ids and row.get("status") == "duplicate"
            }
            require("Retry reused an original operation ID and returned its duplicate receipt", len(sync_requests) >= 2 and bool(retried_ids), {"first_request_ids": first_ids, "retry_request_ids": [op.get("client_op_id") for op in sync_requests[-1]["request"].get("operations", [])], "retry_summary": sync_requests[-1]["response"].get("summary"), "retry_statuses": [row.get("status") for row in retry_results]})
            result["lost_response_recovery"] = [
                {
                    "request_ids": [op.get("client_op_id") for op in item["request"].get("operations", [])],
                    "summary": item["response"].get("summary"),
                    "statuses": [row.get("status") for row in item["response"].get("results", [])],
                    "response_dropped": item["response_dropped"],
                }
                for item in sync_requests
            ]
            result["screenshots"].append("07-acknowledged-after-retry.png")
            await page.screenshot(path=str(RUN_EVIDENCE / "07-acknowledged-after-retry.png"), full_page=True)
            result["post_retry_server_counts"] = request_json(f"{base_url}/api/v1/system/info")["database"]

            await browser_context.unroute("**/api/v1/sync/batch", intercept_first_sync)
            await browser_context.route("**/api/v1/**", block_backend)
            await browser_context.set_offline(True)
            await page.goto(f"{base_url}/labour-care-guide?patientId={patient_id}", wait_until="domcontentloaded")
            await page.get_by_test_id("observation-form").wait_for(timeout=10000)
            await save_synthetic_observation("300", "85", "Synthetic Stage39A permanent rejection")
            reject_queue = await queue_snapshot()
            reject_row = next(row for row in reject_queue["outbox"] if row["payload"].get("clinician_notes") == "Synthetic Stage39A permanent rejection")
            result["rejected_operation_id"] = reject_row["key"]

            await save_synthetic_observation("137", "83", "Synthetic Stage39A conflict fixture")
            conflict_queue = await queue_snapshot()
            conflict_row = next(row for row in conflict_queue["outbox"] if row["payload"].get("clinician_notes") == "Synthetic Stage39A conflict fixture")
            device_id = await page.evaluate("() => localStorage.getItem('maternasense_device_id')")
            conflict_payload = dict(conflict_row["payload"])
            conflict_payload["fetal_heart_rate"] = 139
            conflict_seed = {
                "device_id": device_id,
                "operations": [
                    {
                        "client_op_id": conflict_row["key"],
                        "op_type": "observation.create",
                        "queued_at": conflict_row["queued_at"],
                        "base_status": None,
                        "payload_version": 1,
                        "payload": conflict_payload,
                    }
                ],
            }
            conflict_seed_response = request_json(
                f"{base_url}/api/v1/sync/batch", "POST", conflict_seed
            )
            result["conflict_seed"] = {
                "local_operation_id": conflict_row["key"],
                "local_fetal_heart_rate": conflict_row["payload"].get("fetal_heart_rate"),
                "server_seed_fetal_heart_rate": conflict_payload["fetal_heart_rate"],
                "response": conflict_seed_response,
            }
            await browser_context.set_offline(False)
            await browser_context.unroute("**/api/v1/**", block_backend)
            await page.goto(f"{base_url}/settings#sync", wait_until="networkidle")
            if await page.get_by_test_id("pending-count").inner_text() != "0 pending locally":
                await page.get_by_test_id("sync-now").click()
            await page.get_by_text("Rejected by server:", exact=False).wait_for(timeout=20000)
            await page.get_by_text("Conflict:", exact=False).wait_for(timeout=20000)
            final_queue = await queue_snapshot()
            final_outbox = final_queue.get("outbox") or []
            rejection_result = next((row for row in final_outbox if row["key"] == reject_row["key"]), None)
            conflict_result = next((row for row in final_outbox if row["key"] == conflict_row["key"]), None)
            require("Permanent rejection remains visible for review", rejection_result is not None and rejection_result.get("state") == "rejected", rejection_result)
            require("Changed-payload conflict remains visible for review", conflict_result is not None and conflict_result.get("state") == "conflict", conflict_result)
            result["review_states"] = {
                "rejected": {"operation_id": reject_row["key"], "retained": rejection_result is not None, "state": rejection_result.get("state") if rejection_result else None, "reason": rejection_result.get("last_error") if rejection_result else None},
                "conflict": {"operation_id": conflict_row["key"], "retained": conflict_result is not None, "state": conflict_result.get("state") if conflict_result else None, "reason": conflict_result.get("last_error") if conflict_result else None},
            }
            result["screenshots"].append("08-unresolved-review-states.png")
            await page.screenshot(path=str(RUN_EVIDENCE / "08-unresolved-review-states.png"), full_page=True)

            final_info = request_json(f"{base_url}/api/v1/system/info")
            result["server_counts_before_shutdown"] = final_info["database"]
            result["browser_error_summary"] = browser_errors
            result["expected_request_failures"] = request_failures
            result["http_error_responses"] = response_errors
            result["availability_block_requests"] = api_blocked
            result["overall_browser_result"] = "passed"

    except Exception as exc:
        failure = f"{type(exc).__name__}: {exc}"
        result["errors"].append(failure)
        result["overall_browser_result"] = "failed"
    finally:
        allow_sync_commit.set()
        release_lost_response.set()
        if browser_context is not None:
            try:
                await browser_context.close()
            except PlaywrightError as exc:
                if "Target page, context or browser has been closed" not in str(exc):
                    result["errors"].append(f"Browser cleanup: {exc}")
        if server is not None:
            server.terminate()
            try:
                server.wait(timeout=15)
            except subprocess.TimeoutExpired:
                server.kill()
                server.wait(timeout=5)
        backend_log.close()
        if db_path.exists():
            try:
                result["sqlite_integrity"] = {
                    "counts": read_db_counts(db_path),
                    "integrity_check": None,
                    "foreign_key_check": None,
                }
                import sqlite3

                connection = sqlite3.connect(f"file:{db_path.as_posix()}?mode=ro", uri=True, timeout=5)
                try:
                    result["sqlite_integrity"]["integrity_check"] = connection.execute(
                        "PRAGMA integrity_check"
                    ).fetchone()[0]
                    result["sqlite_integrity"]["foreign_key_check"] = [
                        list(row) for row in connection.execute("PRAGMA foreign_key_check")
                    ]
                finally:
                    connection.close()
            except Exception as exc:
                result["errors"].append(f"SQLite integrity query: {exc}")
        result["failure"] = failure
        result["run_evidence_directory"] = str(RUN_EVIDENCE)
        result["sync_requests"] = [
            {
                "ids": [op.get("client_op_id") for op in item["request"].get("operations", [])],
                "summary": item["response"].get("summary"),
                "statuses": [row.get("status") for row in item["response"].get("results", [])],
                "response_dropped": item["response_dropped"],
            }
            for item in sync_requests
        ]
        result["temporary_runtime_cleaned"] = False
        if temp_root.exists():
            try:
                shutil.rmtree(temp_root)
                result["temporary_runtime_cleaned"] = not temp_root.exists()
            except OSError as exc:
                result["errors"].append(f"Disposable runtime cleanup: {exc}")
        RESULT_PATH.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    asyncio.run(main())
