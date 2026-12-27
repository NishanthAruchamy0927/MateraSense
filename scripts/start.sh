#!/usr/bin/env bash
# One-command local start (Linux/macOS/WSL): venv + deps, build frontend, seed demo DB if empty, serve on :8000
set -euo pipefail
cd "$(dirname "$0")/.."
PYTHON="${PYTHON:-python3}"
[ -d .venv ] || "$PYTHON" -m venv .venv
.venv/bin/pip install -q -r backend/requirements.txt
if [ ! -f frontend/dist/index.html ]; then
  (cd frontend && npm ci && npm run build)
fi
cd backend
../.venv/bin/python seed.py            # idempotent; never resets an existing database
exec ../.venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
