"""Shared helpers for the MaternaSense experiments (server control, environment capture, statistics)."""
from __future__ import annotations

import json
import os
import platform
import random
import signal
import socket
import statistics
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path
from typing import Dict, List, Optional

import requests

ROOT = Path(__file__).resolve().parents[2]
# Interpreters / baseline source can be overridden by environment variables so the experiments run outside the original sandbox:
#   MS_PY_NEW  python with backend/requirements.txt installed (default: this interpreter)
#   MS_PY_OLD  python with experiments/requirements.baseline.txt installed (default: MS_PY_NEW)
#   MS_BASELINE_ROOT  directory containing the ORIGINAL backend/ (default: experiments/baseline_root)
PY_NEW = os.environ.get("MS_PY_NEW", sys.executable)
PY_OLD = os.environ.get("MS_PY_OLD", PY_NEW)
BASELINE_ROOT = Path(os.environ.get("MS_BASELINE_ROOT", str(ROOT / "experiments" / "baseline_root")))


def env_info() -> Dict:
    def run(*c):
        try:
            return subprocess.run(c, capture_output=True, text=True, timeout=20).stdout.strip()
        except Exception as e:  # noqa: BLE001
            return f"unavailable: {e}"
    cpu = next((l.split(":", 1)[1].strip() for l in open("/proc/cpuinfo") if l.startswith("model name")), "unknown")
    mem_kb = next((int(l.split()[1]) for l in open("/proc/meminfo") if l.startswith("MemTotal")), 0)
    return {
        "platform": platform.platform(), "cpu_model": cpu, "logical_cpus": os.cpu_count(),
        "mem_total_mb": round(mem_kb / 1024), "client_python": sys.version.split()[0],
        "node": run("node", "--version"), "npm": run("npm", "--version"),
        "sandbox_note": "Shared sandbox/container, not dedicated hardware; absolute timings are indicative only.",
    }


def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


class Server:
    """Runs one backend (any code root / interpreter) on a DISPOSABLE database in a fresh temp directory."""

    def __init__(self, code_root: Path, python: str, label: str, workdir: Optional[Path] = None, frontend_dist: Optional[str] = None):
        self.code_root, self.python, self.label = Path(code_root), python, label
        self.workdir = Path(workdir or tempfile.mkdtemp(prefix=f"ms-exp-{label}-"))
        self.db = self.workdir / "exp.db"
        assert "maternasense.db" not in str(self.db)
        self.port = free_port()
        self.proc: Optional[subprocess.Popen] = None
        self.frontend_dist = frontend_dist

    @property
    def base(self) -> str:
        return f"http://127.0.0.1:{self.port}"

    def start(self, timeout: float = 30) -> float:
        env = dict(os.environ, DATABASE_URL=f"sqlite:///{self.db}", UPLOAD_DIR=str(self.workdir / "uploads"),
                   CORS_ORIGINS=f"http://127.0.0.1:{self.port}", PYTHONDONTWRITEBYTECODE="1")
        if self.frontend_dist:
            env["FRONTEND_DIST"] = self.frontend_dist
        t0 = time.perf_counter()
        self.proc = subprocess.Popen([self.python, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", str(self.port),
                                      "--log-level", "warning"], cwd=self.code_root / "backend", env=env,
                                     stdout=open(self.workdir / "server.log", "ab"), stderr=subprocess.STDOUT)
        while time.perf_counter() - t0 < timeout:
            try:
                if requests.get(self.base + "/api/v1/health", timeout=1).status_code == 200:
                    return time.perf_counter() - t0
            except Exception:  # noqa: BLE001
                time.sleep(0.05)
        raise RuntimeError("server did not become healthy")

    def kill(self) -> None:  # SIGKILL: no graceful shutdown, models a crash / power loss of the server process
        if self.proc and self.proc.poll() is None:
            self.proc.send_signal(signal.SIGKILL)
            self.proc.wait()

    def stop(self) -> None:
        if self.proc and self.proc.poll() is None:
            self.proc.terminate()
            try:
                self.proc.wait(10)
            except subprocess.TimeoutExpired:
                self.proc.kill()


def pct(values: List[float], p: float) -> float:
    s = sorted(values)
    if not s:
        return float("nan")
    k = (len(s) - 1) * p / 100
    lo, hi = int(k), min(int(k) + 1, len(s) - 1)
    return s[lo] + (s[hi] - s[lo]) * (k - lo)


def summarize(values: List[float]) -> Dict:
    return {"n": len(values), "median": statistics.median(values) if values else None, "p95": pct(values, 95), "p99": pct(values, 99),
            "mean": statistics.fmean(values) if values else None, "stdev": statistics.stdev(values) if len(values) > 1 else 0.0,
            "min": min(values) if values else None, "max": max(values) if values else None}


def bootstrap_ci(values: List[float], stat=statistics.median, iters: int = 2000, alpha: float = 0.05, seed: int = 12345):
    """Percentile bootstrap CI of ``stat``; only meaningful for n >= ~8 independent trials."""
    if len(values) < 3:
        return None
    rng = random.Random(seed)
    boots = sorted(stat([rng.choice(values) for _ in values]) for _ in range(iters))
    return [boots[int(iters * alpha / 2)], boots[int(iters * (1 - alpha / 2)) - 1]]


def wilson(k: int, n: int, z: float = 1.96):
    """Wilson score interval for a proportion (used for success/failure rates; valid also at 0/n and n/n)."""
    if n == 0:
        return None
    p = k / n
    d = 1 + z * z / n
    c = p + z * z / (2 * n)
    h = z * ((p * (1 - p) / n + z * z / (4 * n * n)) ** 0.5)
    return [max(0.0, (c - h) / d), min(1.0, (c + h) / d)]


def save(name: str, obj: Dict) -> Path:
    out = ROOT / "experiments" / "raw_results"
    out.mkdir(parents=True, exist_ok=True)
    p = out / f"{name}.json"
    p.write_text(json.dumps(obj, indent=2, default=str))
    return p


def api(base: str, method: str, path: str, body=None, headers=None, timeout=30):
    r = requests.request(method, f"{base}/api/v1{path}", json=body, headers=headers or {}, timeout=timeout)
    return r
