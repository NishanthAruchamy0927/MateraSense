# Stage52A — Windows Synthetic Demo Startup Guide

## Verified runtimes
- Python: 3.11.9
- Node.js: v24.8.0
- npm: 11.6.0

The existing clean-environment record documents Linux/Python 3.12 and Node 22. This Windows run verifies only Python 3.11.9 and Node 24.8.0; it is not evidence of clinical deployment compatibility.

## Backend setup
From the repository root:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
```

Do not use or seed `backend\maternasense.db`. Never reuse a protected incident database or preservation backup.

## Frontend setup

```powershell
cd frontend
npm ci
npm test
npx tsc -b
npm run build
cd ..
```

## Disposable one-process production-style demo
The browser workflow is the safest documented startup because it creates a unique temporary SQLite database, upload directory and isolated browser context.

```powershell
cd C:\Users\samik\Downloads\MaternaSense_AI_Research_Release\MaternaSense_AI_Research_Release
.\.venv\Scripts\python.exe e2e\e2e_workflow.py
```

Before the browser run, ensure `frontend\dist` is built. The harness refuses to reuse an existing E2E database and refuses to write screenshots into a non-empty directory.

## Manual isolated backend/frontend startup
For manual demonstration, use a fresh temporary directory and non-project database paths:

```powershell
$run = [guid]::NewGuid().ToString()
$demoRoot = Join-Path $env:TEMP "maternasense-$run"
New-Item -ItemType Directory -Force -Path $demoRoot | Out-Null
New-Item -ItemType Directory -Force -Path (Join-Path $demoRoot "uploads") | Out-Null
$env:DATABASE_URL = "sqlite:///" + (Join-Path $demoRoot "demo.db")
$env:UPLOAD_DIR = Join-Path $demoRoot "uploads"
$env:OVERDUE_SWEEP_SECONDS = "0"
$env:FRONTEND_DIST = (Resolve-Path "frontend\dist").Path
$env:APP_ENV = "demo"

cd backend
..\.venv\Scripts\python.exe seed.py
..\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Open `http://127.0.0.1:8000`.

Stop the server with Ctrl+C. Remove only the unique temporary `$demoRoot` after the demonstration, if desired. Do not remove project data or release evidence.

## Browser URL
- Browser E2E: dynamically allocated local port printed as `RUN_DATABASE` evidence.
- Manual production build: `http://127.0.0.1:8000`
- Vite development server: `http://127.0.0.1:5173`, if started separately with `npm run dev`

## Environment variables
- `DATABASE_URL`: absolute file-backed disposable SQLite URL.
- `UPLOAD_DIR`: disposable upload directory outside project protected paths.
- `FRONTEND_DIST`: `frontend/dist` for single-origin production-style serving.
- `OVERDUE_SWEEP_SECONDS=0`: disables background overdue sweep in demonstrations/tests.
- `APP_ENV=test|demo`: selects the environment label.
- `API_ACCESS_TOKEN`: optional; leave unset for controlled demo mode.

## Troubleshooting
- Port already in use: stop the conflicting server or use a new port for the backend/Vite process.
- Frontend assets missing: run `npm run build` before single-origin startup.
- Database guard abort: verify `DATABASE_URL` is an absolute SQLite path outside the project and preservation backup.
- Upload guard abort: verify `UPLOAD_DIR` is inside the unique temporary demo root and outside project uploads.
- Existing E2E database: the harness intentionally refuses reuse; create a new temporary run directory.
- Non-empty screenshot directory: use a new evidence directory, never overwrite prior Stage51B evidence.
