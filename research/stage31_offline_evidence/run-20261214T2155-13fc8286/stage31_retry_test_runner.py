"""Seed and run the focused lost-response browser check on isolated Stage 31 paths."""
import importlib.util
import json
import os
import socket
import subprocess
import sys
import time
import urllib.request
from pathlib import Path


ROOT = Path(os.environ["STAGE31_PROJECT_ROOT"])
EVIDENCE = Path(os.environ["STAGE31_RETRY_EVIDENCE"])
DB_PATH = Path(os.environ["STAGE31_DB_PATH"])
UPLOADS = DB_PATH.parent / "uploads"
BACKEND = ROOT / "backend"
PYTHON = sys.executable


def main():
    if DB_PATH.exists():
        raise RuntimeError(f"Refusing to reuse an existing Stage 31 database: {DB_PATH}")
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ)
    env.update({
        "DATABASE_URL": "sqlite:///" + DB_PATH.as_posix(),
        "UPLOAD_DIR": str(UPLOADS),
        "FRONTEND_DIST": str(ROOT / "frontend" / "dist"),
        "APP_ENV": "test",
        "OVERDUE_SWEEP_SECONDS": "0",
    })
    with (EVIDENCE / "seed.log").open("w", encoding="utf-8") as seed_log:
        subprocess.run([PYTHON, "seed.py"], cwd=BACKEND, env=env, stdout=seed_log,
                       stderr=subprocess.STDOUT, check=True)
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    base = f"http://127.0.0.1:{port}"
    stdout = (EVIDENCE / "uvicorn.stdout.log").open("w", encoding="utf-8")
    stderr = (EVIDENCE / "uvicorn.stderr.log").open("w", encoding="utf-8")
    server = subprocess.Popen(
        [PYTHON, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1",
         "--port", str(port), "--log-level", "warning"],
        cwd=BACKEND, env=env, stdout=stdout, stderr=stderr,
    )
    try:
        health = None
        deadline = time.time() + 20
        while time.time() < deadline and server.poll() is None:
            try:
                with urllib.request.urlopen(base + "/api/v1/health", timeout=1) as response:
                    health = json.loads(response.read())
                break
            except Exception:
                time.sleep(0.25)
        if health is None:
            raise RuntimeError("Stage 31 retry backend did not become ready; inspect uvicorn logs.")
        (EVIDENCE / "backend_health.json").write_text(
            json.dumps(health, sort_keys=True, indent=2), encoding="utf-8"
        )
        print(json.dumps({"server_pid": server.pid, "base_url": base, "health": health},
                         sort_keys=True), flush=True)

        os.environ.update({
            "STAGE31_BASE_URL": base,
            "STAGE31_DB_PATH": str(DB_PATH),
        })
        spec = importlib.util.spec_from_file_location(
            "stage31_lost_response_retry",
            EVIDENCE.parent / "stage31_lost_response_retry.py",
        )
        module = importlib.util.module_from_spec(spec)
        assert spec and spec.loader
        spec.loader.exec_module(module)
        module.main()
    finally:
        if server.poll() is None:
            subprocess.run(
                ["powershell.exe", "-NoProfile", "-Command",
                 f"Stop-Process -Id {server.pid} -ErrorAction SilentlyContinue"],
                check=False, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            )
            try:
                server.wait(timeout=5)
            except subprocess.TimeoutExpired:
                raise RuntimeError(f"Could not stop Stage 31 backend PID {server.pid}.")
        stdout.close()
        stderr.close()


if __name__ == "__main__":
    main()
