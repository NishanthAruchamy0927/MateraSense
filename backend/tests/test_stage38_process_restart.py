import json
import hashlib
import os
import socket
import sqlite3
import subprocess
import sys
import threading
import time
from contextlib import closing
from datetime import datetime, timezone
from http.client import RemoteDisconnected
from pathlib import Path
from urllib.error import URLError
from urllib.request import Request, urlopen

from conftest import BACKEND_DIR, PROJECT_DIR


def _request(url, method="GET", body=None, timeout=1):
    data = json.dumps(body).encode("utf-8") if body is not None else None
    request = Request(url, data=data, method=method, headers={"Content-Type": "application/json"})
    with urlopen(request, timeout=timeout) as response:
        return response.status, json.loads(response.read().decode("utf-8"))


def _launch(port, env):
    return subprocess.Popen(
        [
            sys.executable, "-m", "uvicorn", "app.main:app",
            "--host", "127.0.0.1", "--port", str(port), "--log-level", "warning",
        ],
        cwd=BACKEND_DIR,
        env=env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )


def _wait_ready(process, url):
    deadline = time.monotonic() + 15
    while time.monotonic() < deadline:
        if process.poll() is not None:
            raise AssertionError(f"Disposable backend exited during startup: {process.returncode}")
        try:
            status, _ = _request(url, timeout=0.5)
            if status == 200:
                return
        except (OSError, URLError):
            time.sleep(0.1)
    raise AssertionError("Disposable backend did not become healthy within 15 seconds")


def _stop(process):
    if process.poll() is None:
        process.terminate()
        try:
            process.wait(timeout=10)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait(timeout=10)


def _drop_response_proxy(target_port):
    import socketserver

    class Handler(socketserver.BaseRequestHandler):
        def handle(self):
            self.request.settimeout(10)
            received = bytearray()
            while b"\r\n\r\n" not in received:
                chunk = self.request.recv(4096)
                if not chunk:
                    return
                received.extend(chunk)
            header_end = received.index(b"\r\n\r\n") + 4
            headers = received[:header_end]
            content_length = 0
            for line in headers.split(b"\r\n"):
                if line.lower().startswith(b"content-length:"):
                    content_length = int(line.split(b":", 1)[1].strip())
            while len(received) - header_end < content_length:
                chunk = self.request.recv(4096)
                if not chunk:
                    return
                received.extend(chunk)
            with socket.create_connection(("127.0.0.1", target_port), timeout=5) as upstream:
                upstream.sendall(received)
                while upstream.recv(4096):
                    pass
            # The backend completed its response; intentionally discard it at this proxy.

    server = socketserver.ThreadingTCPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server, thread


def test_committed_operation_replays_after_backend_process_restart(tmp_path):
    database = (tmp_path / "stage38-restart.db").resolve()
    uploads = (tmp_path / "stage38-uploads").resolve()
    assert not database.exists()
    assert PROJECT_DIR.resolve() not in database.parents
    assert not str(database).lower().endswith("maternasense.db")
    uploads.mkdir()

    with socket.socket() as reservation:
        reservation.bind(("127.0.0.1", 0))
        port = reservation.getsockname()[1]
    base_url = f"http://127.0.0.1:{port}"
    env = os.environ.copy()
    env.update({
        "APP_ENV": "test",
        "DATABASE_URL": f"sqlite:///{database.as_posix()}",
        "UPLOAD_DIR": str(uploads),
        "OVERDUE_SWEEP_SECONDS": "0",
        "API_ACCESS_TOKEN": "",
        "PYTHONPATH": str(BACKEND_DIR) + os.pathsep + env.get("PYTHONPATH", ""),
    })

    process = _launch(port, env)
    try:
        _wait_ready(process, f"{base_url}/api/v1/health")
        with closing(sqlite3.connect(database)) as connection:
            initial_counts = {
                table: connection.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
                for table in ("patients", "observations", "alerts", "handovers", "sync_receipts")
            }
        status, patient = _request(
            f"{base_url}/api/v1/patients",
            "POST",
            {
                "patient_identifier": "STAGE38-RESTART-SYNTH",
                "display_label": "Synthetic restart test",
                "bed_number": "TEST-38",
                "admission_time": datetime.now(timezone.utc).isoformat(),
                "labour_stage": "active_first",
            },
        )
        assert status == 201
        operation = {
            "client_op_id": "stage38-restart-op-001",
            "op_type": "observation.create",
            "queued_at": datetime.now(timezone.utc).isoformat(),
            "payload_version": 1,
            "payload": {
                "patient_id": patient["id"],
                "fetal_heart_rate": 140,
                "allow_warnings": True,
            },
        }
        proxy, proxy_thread = _drop_response_proxy(port)
        try:
            try:
                _request(
                    f"http://127.0.0.1:{proxy.server_address[1]}/api/v1/sync/batch",
                    "POST",
                    {"device_id": "stage38-test-device", "operations": [operation]},
                )
            except (RemoteDisconnected, URLError, OSError):
                pass  # The proxy intentionally drops the completed backend response.
            else:
                raise AssertionError("The response-dropping proxy unexpectedly returned a response")
        finally:
            proxy.shutdown()
            proxy.server_close()
            proxy_thread.join(timeout=5)

        deadline = time.monotonic() + 10
        saved_receipt = None
        while time.monotonic() < deadline:
            if database.exists():
                with closing(sqlite3.connect(database, timeout=1)) as connection:
                    row = connection.execute(
                        "SELECT observation_id, received_at, result FROM sync_receipts WHERE client_op_id = ?",
                        (operation["client_op_id"],),
                    ).fetchone()
                if row:
                    saved_receipt = row
                    break
            time.sleep(0.1)
        assert saved_receipt is not None, "The request did not commit before its response was discarded"
    finally:
        _stop(process)

    process = _launch(port, env)
    try:
        _wait_ready(process, f"{base_url}/api/v1/health")
        status, replay = _request(
            f"{base_url}/api/v1/sync/batch",
            "POST",
            {"device_id": "stage38-test-device", "operations": [operation]},
        )
        result = replay["results"][0]
        assert status == 200
        assert result["status"] == "duplicate"
        assert result["observation_id"] == saved_receipt[0]
        assert result["received_at"] == json.loads(saved_receipt[2])["received_at"]
        with closing(sqlite3.connect(database)) as connection:
            assert connection.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
            assert connection.execute(
                "SELECT COUNT(*) FROM observations WHERE id = ?", (saved_receipt[0],)
            ).fetchone()[0] == 1
            assert connection.execute(
                "SELECT COUNT(*) FROM sync_receipts WHERE client_op_id = ?",
                (operation["client_op_id"],),
            ).fetchone()[0] == 1
    finally:
        _stop(process)

    evidence_path = os.environ.get("STAGE38_EVIDENCE_PATH")
    if evidence_path:
        with closing(sqlite3.connect(database)) as connection:
            checkpoint = connection.execute("PRAGMA wal_checkpoint(FULL)").fetchone()
            integrity = connection.execute("PRAGMA integrity_check").fetchone()[0]
            foreign_key_violations = connection.execute("PRAGMA foreign_key_check").fetchall()
            counts = {
                table: connection.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
                for table in ("patients", "observations", "alerts", "handovers", "sync_receipts")
            }
            persisted_observation = connection.execute(
                "SELECT id, patient_id, fetal_heart_rate FROM observations WHERE id = ?",
                (saved_receipt[0],),
            ).fetchone()
        result_payload = json.loads(saved_receipt[2])
        Path(evidence_path).write_text(json.dumps({
            "scenario": "synthetic request committed, response dropped, process restarted, same ID replayed",
            "database_path": str(database),
            "database_sha256": hashlib.sha256(database.read_bytes()).hexdigest().upper(),
            "database_disposable_and_outside_project": PROJECT_DIR.resolve() not in database.parents,
            "backend_launches": 2,
            "response_dropped_after_backend_completion": True,
            "receipt_present_before_restart": True,
            "initial_record_counts": initial_counts,
            "first_receipt": {
                "status": result_payload["status"],
                "observation_id": saved_receipt[0],
                "received_at": result_payload["received_at"],
            },
            "replay": {
                "http_status": status,
                "status": result["status"],
                "observation_id": result["observation_id"],
                "received_at": result["received_at"],
            },
            "persisted_observation": {
                "id": persisted_observation[0],
                "patient_id": persisted_observation[1],
                "fetal_heart_rate": persisted_observation[2],
            },
            "record_counts_after_replay": counts,
            "sqlite_wal_checkpoint": checkpoint,
            "sqlite_integrity_check": integrity,
            "sqlite_foreign_key_violations": foreign_key_violations,
        }, indent=2), encoding="utf-8")
        assert integrity == "ok"
        assert not foreign_key_violations
