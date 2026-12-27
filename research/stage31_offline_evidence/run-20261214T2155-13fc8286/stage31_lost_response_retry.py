"""Controlled retry check using a fresh synthetic SQLite database and Chromium."""
import json
import os
import sqlite3
import sys
import time
import urllib.request
from pathlib import Path

from playwright.sync_api import expect, sync_playwright


BASE = os.environ["STAGE31_BASE_URL"]
DB_PATH = Path(os.environ["STAGE31_DB_PATH"])
SHOTS = Path(os.environ["STAGE31_RETRY_SHOTS"])
RESULTS = []
SUBMISSIONS = []
FIRST_SERVER_RESULT = {}


def record(name, passed, details=None):
    RESULTS.append({"test": name, "result": "PASS" if passed else "FAIL", "details": details})
    print(json.dumps(RESULTS[-1], sort_keys=True), flush=True)
    if not passed:
        raise AssertionError(f"{name}: {details}")


def get_json(path):
    with urllib.request.urlopen(BASE + "/api/v1" + path, timeout=10) as response:
        return json.loads(response.read())


def read_db(query, params=()):
    uri = f"file:{DB_PATH.as_posix()}?mode=ro"
    with sqlite3.connect(uri, uri=True, timeout=3) as connection:
        connection.row_factory = sqlite3.Row
        rows = connection.execute(query, params).fetchall()
        return [dict(row) for row in rows]


def indexed_outbox(page):
    return page.evaluate("""async () => {
      const db = await new Promise((resolve, reject) => {
        const request = indexedDB.open('maternasense');
        request.onsuccess = () => resolve(request.result);
        request.onerror = () => reject(request.error);
      });
      return await new Promise((resolve, reject) => {
        const request = db.transaction('outbox', 'readonly').objectStore('outbox').getAll();
        request.onsuccess = () => resolve(request.result.map(({key, op_type, state, attempts}) =>
          ({key, op_type, state, attempts})));
        request.onerror = () => reject(request.error);
      });
    }""")


def main():
    SHOTS.mkdir(parents=True, exist_ok=True)
    patients = get_json("/patients")
    patient = next(p for p in patients if p["patient_identifier"] == "MS-SYN-001")
    patient_id = patient["id"]
    before_count = len(get_json(f"/patients/{patient_id}/observations"))

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        context = browser.new_context(viewport={"width": 1440, "height": 900})
        page = context.new_page()
        page.goto(BASE + f"/labour-care-guide?patient={patient_id}")
        expect(page.get_by_role("heading", name="Labour Care Guide")).to_be_visible()
        page.wait_for_function("navigator.serviceWorker?.controller !== null")
        page.wait_for_function("""async () => {
          const db = await new Promise(resolve => {
            const r = indexedDB.open('maternasense');
            r.onsuccess = () => resolve(r.result);
            r.onerror = () => resolve(null);
          });
          if (!db) return false;
          return await new Promise(resolve => {
            const r = db.transaction('cache').objectStore('cache').get('warm-meta');
            r.onsuccess = () => resolve(!!r.result);
            r.onerror = () => resolve(false);
          });
        }""")
        browser_version = browser.version
        page.get_by_label("Active Patient").select_option(patient_id)
        context.set_offline(True)
        expect(page.get_by_test_id("connection-status")).to_have_attribute("data-state", "offline")
        page.get_by_label("Fetal Heart Rate (bpm)").fill("140")
        page.get_by_label("Maternal Pulse (bpm)").fill("80")
        page.get_by_label("Systolic BP (mmHg)").fill("120")
        page.get_by_label("Diastolic BP (mmHg)").fill("80")
        page.get_by_role("button", name="Save on this device").click()
        expect(page.get_by_text("Saved on this device (pending sync)")).to_be_visible()
        first_queue = indexed_outbox(page)
        record("offline submission stored in IndexedDB outbox",
               len(first_queue) == 1 and first_queue[0]["state"] == "pending",
               first_queue)
        op_id = first_queue[0]["key"]
        page.screenshot(path=str(SHOTS / "01_offline_operation_pending.png"), full_page=True)
        record("server unchanged before reconnect",
               len(get_json(f"/patients/{patient_id}/observations")) == before_count,
               {"observation_count_before": before_count})

        still_pending = indexed_outbox(page)
        record("same operation remains pending before reconnect",
               len(still_pending) == 1 and still_pending[0]["key"] == op_id,
               still_pending)

        def lose_first_answer(route):
            payload = json.loads(route.request.post_data or "{}")
            operations = payload.get("operations", [])
            ids = [op.get("client_op_id") for op in operations]
            SUBMISSIONS.append({"ids": ids, "forwarded_to_server": not FIRST_SERVER_RESULT})
            if not FIRST_SERVER_RESULT:
                body = route.request.post_data.encode()
                request = urllib.request.Request(
                    BASE + "/api/v1/sync/batch",
                    data=body,
                    headers={"Content-Type": "application/json"},
                    method="POST",
                )
                with urllib.request.urlopen(request, timeout=10) as response:
                    FIRST_SERVER_RESULT.update({"http_status": response.status,
                                                "body": json.loads(response.read())})
                route.abort("failed")
            else:
                route.abort("failed")

        page.route("**/api/v1/sync/batch", lose_first_answer)
        context.set_offline(False)
        deadline = time.time() + 15
        current_queue = []
        while time.time() < deadline:
            current_queue = indexed_outbox(page)
            if current_queue and current_queue[0]["attempts"] >= 1:
                break
            page.wait_for_timeout(100)
        record("server applied operation while browser received no sync response",
               FIRST_SERVER_RESULT.get("http_status") == 200
               and FIRST_SERVER_RESULT.get("body", {}).get("results", [{}])[0].get("status") == "applied",
               FIRST_SERVER_RESULT)
        record("client retained the same operation after lost response",
               len(current_queue) == 1 and current_queue[0]["key"] == op_id,
               current_queue)
        page.screenshot(path=str(SHOTS / "02_lost_response_operation_retained.png"), full_page=True)

        page.unroute("**/api/v1/sync/batch", lose_first_answer)
        expect(page.get_by_test_id("connection-status")).to_have_attribute("data-state", "online")
        expect(page.get_by_role("button", name="Sync now")).to_be_enabled()
        with page.expect_response(
            lambda response: response.request.method == "POST"
            and response.url.endswith("/api/v1/sync/batch")
        ) as retry_response_info:
            page.get_by_role("button", name="Sync now").click()
        retry_response = retry_response_info.value
        retry_body = retry_response.json()
        retry_result = retry_body.get("results", [{}])[0]
        retry_payload = json.loads(retry_response.request.post_data or "{}")
        retry_ids = [op.get("client_op_id") for op in retry_payload.get("operations", [])]
        expect(page.get_by_role("button", name="Sync now")).to_have_count(0, timeout=15000)
        record("retry submitted the identical client operation ID",
               any(op_id in attempt["ids"] for attempt in SUBMISSIONS)
               and retry_ids == [op_id] and retry_result.get("client_op_id") == op_id,
               {"client_op_id": op_id, "intercepted_attempts": SUBMISSIONS,
                "retry_request_ids": retry_ids,
                "retry_result": retry_result})
        record("server returned duplicate receipt rather than applying a second time",
               retry_response.status == 200 and retry_result.get("status") == "duplicate"
               and retry_result.get("original_status") == "applied",
               {"http_status": retry_response.status, "result": retry_result})

        observation_count_after = len(get_json(f"/patients/{patient_id}/observations"))
        receipts = read_db(
            "SELECT client_op_id, status FROM sync_receipts WHERE client_op_id = ?",
            (op_id,),
        )
        observation_rows = read_db(
            """SELECT id, fetal_heart_rate FROM observations
               WHERE patient_id = ? AND fetal_heart_rate = 140""",
            (patient_id,),
        )
        record("one server observation and one receipt exist for the operation",
               observation_count_after == before_count + 1 and len(receipts) == 1
               and len(observation_rows) == 1 and receipts[0]["status"] == "applied",
               {"observations_before": before_count, "observations_after": observation_count_after,
                "receipt_rows_for_operation": receipts, "matching_observations": observation_rows})
        page.screenshot(path=str(SHOTS / "03_retry_receipt_acknowledged.png"), full_page=True)

        checks = read_db("PRAGMA integrity_check")
        foreign_keys = read_db("PRAGMA foreign_key_check")
        record("isolated database integrity checks pass",
               checks == [{"integrity_check": "ok"}] and foreign_keys == [],
               {"integrity_check": checks, "foreign_key_check": foreign_keys})
        print(json.dumps({
            "environment": {
                "browser": "Chromium",
                "browser_version": browser_version,
                "application_version": get_json("/health").get("version"),
                "offline_simulation": "Playwright browser context.set_offline",
                "real_device_disconnection": False,
            },
            "operation_id": op_id,
            "checks": RESULTS,
            "browser_sync_attempts": SUBMISSIONS,
        }, sort_keys=True, indent=2), flush=True)
        context.close()
        browser.close()

    summary = {"checks": RESULTS, "submissions": SUBMISSIONS,
               "first_server_result": FIRST_SERVER_RESULT, "operation_id": op_id}
    (SHOTS.parent / "stage31_retry_test_summary.json").write_text(
        json.dumps(summary, sort_keys=True, indent=2), encoding="utf-8"
    )
    if any(item["result"] != "PASS" for item in RESULTS):
        sys.exit(1)


if __name__ == "__main__":
    main()
