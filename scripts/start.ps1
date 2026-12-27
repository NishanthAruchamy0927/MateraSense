# One-command local start (Windows PowerShell): venv + deps, build frontend, seed demo DB if empty, serve on :8000
# If scripts are blocked:  Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
$ErrorActionPreference = "Stop"
Set-Location (Join-Path $PSScriptRoot "..")
if (-not (Test-Path ".venv")) { py -3 -m venv .venv }
.\.venv\Scripts\python.exe -m pip install -q -r backend\requirements.txt
if (-not (Test-Path "frontend\dist\index.html")) {
  Push-Location frontend; npm ci; npm run build; Pop-Location
}
Set-Location backend
..\.venv\Scripts\python.exe seed.py     # idempotent; never resets an existing database
..\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
