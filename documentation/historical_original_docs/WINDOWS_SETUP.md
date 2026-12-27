# Windows setup

Prerequisites: **Python 3.11 or newer** (python.org, tick *Add to PATH*), **Node.js 20+** (nodejs.org), Git optional.

## Fastest path (PowerShell, from the project folder)
```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\scripts\start.ps1
```
Open <http://127.0.0.1:8000>. The script creates `.venv`, installs dependencies, builds the frontend, creates the demo database if empty, and starts the server.

## Manual steps
```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
cd frontend; npm ci; npm run build; cd ..
cd backend
..\.venv\Scripts\python.exe seed.py
..\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

## Development with hot reload (two terminals)
```powershell
# terminal 1 (backend)           cd backend; ..\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
# terminal 2 (frontend)          cd frontend; npm run dev        # http://localhost:5173 (proxies /api to :8000)
```
The service worker only runs in the production build (port 8000), not on the dev server.

## Tests
```powershell
cd backend; ..\.venv\Scripts\python.exe -m pytest -q
cd ..\frontend; npx tsc --noEmit; npm run build
cd ..; .\.venv\Scripts\python.exe -m pip install playwright; .\.venv\Scripts\python.exe -m playwright install chromium
$env:PYTHON = (Resolve-Path .\.venv\Scripts\python.exe); .\.venv\Scripts\python.exe e2e\e2e_workflow.py
```
> The Windows commands were written but not executed in the build environment (Linux). Please report any difference.
