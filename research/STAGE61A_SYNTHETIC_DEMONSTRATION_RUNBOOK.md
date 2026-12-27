# Stage61A — Controlled Synthetic Demonstration Runbook

## Purpose

This runbook starts and presents the MaternaSense AI research prototype using a disposable synthetic SQLite database and isolated browser context. It is for a **controlled research demonstration**, not clinical use or clinical validation.

Opening statement: “This is a research prototype using synthetic data only. It is not a medical device, it makes no diagnostic or predictive claim, and it is not clinically validated.”

## Project introduction

MaternaSense AI is an offline-first labour-observation software prototype with synthetic patient records, manual observation entry, technical validation, deterministic demonstration alerts, tasks, handovers, offline synchronization, and research-only CTG upload/engineering tools.

## Problem and intended workflow

The software organizes synthetic ward observations and demonstrates how related patient, alert, task, handover, offline-queue, correction, and historical-record workflows could be presented. The intended users are researchers/demonstrators. It does not establish hospital staffing authority or clinical accountability.

## Architecture and technologies

- Frontend: React 18, TypeScript, Vite, Tailwind, PWA/service worker
- Browser storage: IndexedDB for the app cache/outbox/metadata
- Backend: FastAPI, Pydantic v2, SQLAlchemy 2, SQLite
- Browser verification: real Chromium through Playwright
- Main routes: `/api/v1/*`; frontend served from `frontend/dist`
- Research separation: CTG engineering/research route is separate from labour demonstration alerts

Docker is not required for this SQLite-backed rehearsal. Docker was unavailable on the verification host and was not used.

## Environment requirements

- Windows host
- Project `.venv` with Python 3.11.9
- Node.js v24.8.0 and npm 11.6.0
- Existing frontend `dist` build
- Cached Playwright Chromium executable
  - `C:\Users\samik\AppData\Local\ms-playwright\chromium-1259\chrome-win64\chrome.exe`
- No Docker dependency
- No real patient data or real CTG dataset

## Fresh isolated browser/automation rehearsal

Run from the repository root:

```powershell
$root = "C:\Users\samik\Downloads\MaternaSense_AI_Research_Release\MaternaSense_AI_Research_Release"
$runId = "manual-$([guid]::NewGuid().ToString('N'))"
$run = Join-Path $root "research\stage61a_evidence\manual-$runId"
New-Item -ItemType Directory -Path (Join-Path $run "runtime"),(Join-Path $run "screenshots") | Out-Null

$env:E2E_DATA_DIR = Join-Path $run "runtime"
$env:E2E_SCREENSHOTS_DIR = Join-Path $run "screenshots"
$env:PYTHON = Join-Path $root ".venv\Scripts\python.exe"
$env:CHROMIUM_PATH = "C:\Users\samik\AppData\Local\ms-playwright\chromium-1259\chrome-win64\chrome.exe"
Set-Location $root
& $env:PYTHON "e2e\e2e_workflow.py"
```

This is the reusable 82-check rehearsal. The script refuses existing databases and non-empty screenshot directories, starts an isolated backend against a fresh DB/uploads location, and stops it after the run.

## Manual presenter startup

Use only a newly created database path. Example for the already-created Stage61A manual preview:

```powershell
Set-Location C:\Users\samik\Downloads\MaternaSense_AI_Research_Release\MaternaSense_AI_Research_Release
$env:DATABASE_URL = "sqlite:///C:/Users/samik/Downloads/MaternaSense_AI_Research_Release/MaternaSense_AI_Research_Release/research/stage61a_evidence/manual-preview/runtime/demo.db"
$env:UPLOAD_DIR = "C:\Users\samik\Downloads\MaternaSense_AI_Research_Release\MaternaSense_AI_Research_Release\research\stage61a_evidence\manual-preview\runtime\uploads"
$env:FRONTEND_DIST = "C:\Users\samik\Downloads\MaternaSense_AI_Research_Release\MaternaSense_AI_Research_Release\frontend\dist"
$env:APP_ENV = "test"
& ".venv\Scripts\python.exe" -m uvicorn app.main:app --host 127.0.0.1 --port 18000 --log-level warning
```

If you need to create that database first:

```powershell
Set-Location C:\Users\samik\Downloads\MaternaSense_AI_Research_Release\MaternaSense_AI_Research_Release\backend
$env:DATABASE_URL = "sqlite:///C:/Users/samik/Downloads/MaternaSense_AI_Research_Release/MaternaSense_AI_Research_Release/research/stage61a_evidence/manual-preview/runtime/demo.db"
$env:UPLOAD_DIR = "C:\Users\samik\Downloads\MaternaSense_AI_Research_Release\MaternaSense_AI_Research_Release\research\stage61a_evidence\manual-preview\runtime\uploads"
& "..\.venv\Scripts\python.exe" seed.py --db-path "C:\Users\samik\Downloads\MaternaSense_AI_Research_Release\MaternaSense_AI_Research_Release\research\stage61a_evidence\manual-preview\runtime\demo.db"
```

The seed result should be `seeded: True, patients: 10` on a new database and `seeded: False` if records already exist.

## Health and frontend checks

```powershell
curl.exe -s http://127.0.0.1:18000/api/v1/health
curl.exe -I -s http://127.0.0.1:18000/
```

Expected: health status `ok`, `database_connected: true`, `patient_count: 10` on the initial manual preview, and HTTP 200 for `/`.

## 5-minute sequence

1. **0:00–0:30 — Open dashboard.** Explain synthetic data, research label, patient prioritization and no clinical interpretation.
2. **0:30–1:15 — Filters/search.** Show overdue, missing observation, search, reset, and deterministic ranking.
3. **1:15–1:45 — Language.** Switch English, Hindi, and Gujarati dashboard labels.
4. **1:45–2:35 — Patient and observation.** Open MS-SYN-001 or another synthetic patient, enter a representative observation, show technical review and units, then save or cancel as time permits.
5. **2:35–3:20 — Alert/task.** Open the alert explanation, acknowledge it, inspect assigned task state.
6. **3:20–4:10 — Handover/offline.** Demonstrate handover or historical handover; show the offline/sync indication and queued-state behavior if time permits.
7. **4:10–4:35 — CTG.** Open CTG Research and state that extraction is not implemented and no clinical interpretation is shown.
8. **4:35–5:00 — Close.** Summarize synthetic evidence, qualifications and remaining blockers.

## 10-minute sequence

Use the complete sequence in [Browser Evidence](./STAGE61A_BROWSER_REHEARSAL_EVIDENCE.md):

1. Open dashboard and explain prioritization.
2. Demonstrate missing-observation filter and empty state behavior.
3. Demonstrate overdue filter, search, reset and stable ranking.
4. Switch English/Hindi/Gujarati.
5. Open a synthetic patient record.
6. Enter and review an observation with appropriate units.
7. Demonstrate technical validation and review before save.
8. Open an alert explanation and acknowledge it.
9. Create or inspect an assigned task and owner/due state.
10. Demonstrate handover and incoming confirmation or historical snapshot.
11. Use the browser offline mode and show queued actions.
12. Reconnect and demonstrate synchronization.
13. Show conflict visibility or preserved historical records.
14. Open the CTG research-only interface and emphasize no automated clinical interpretation.
15. State the research/clinical/security/deployment limitations.

## Screenshot and evidence references

- Successful run: [chromium-e2e.txt](./stage61a_evidence/run-61a-rehearsal-1/chromium-e2e.txt)
- Screenshot directory: [run-61a-rehearsal-1/screenshots](./stage61a_evidence/run-61a-rehearsal-1/screenshots/)
- Manual preview startup command: [startup-command.txt](./stage61a_evidence/manual-preview/startup-command.txt)
- Manual preview health/database evidence: [manual-preview](./stage61a_evidence/manual-preview/)

Key screenshots include `01_overview_online.png`, `stage60_missing_filter.png`, `stage60_overdue_filter.png`, `stage60_mobile_dashboard.png`, `11b_dashboard_reconciled.png`, `11c_dashboard_mobile.png`, and the CTG research screenshots.

## Safe reset and repeat setup

Prefer a brand-new unique database and upload directory. The application seed is non-destructive while patients exist.

For a disposable database you are explicitly authorized to reset:

```powershell
& ".venv\Scripts\python.exe" backend\seed.py --reset --confirm-reset "C:\absolute\path\to\fresh-demo.db"
```

Do not use `maternasense.db`, any incident-evidence path, an existing release database, an existing synthetic archive, or a prior Stage60/Stage61 evidence database. Never pass `--reset` for an existing preserved database. The Stage61A successful reset decision is: create a new directory and reseed that new database; this avoids destructive reuse.

## Common failure recovery

- **Backend unavailable:** confirm port 18000 is free, verify health, check `DATABASE_URL`, `UPLOAD_DIR`, `FRONTEND_DIST`, and inspect uvicorn output.
- **No seed data:** stop the server and seed only a new disposable DB with `seed.py --db-path`.
- **Frontend unavailable:** rerun `npm run build` in `frontend/` or confirm `FRONTEND_DIST` points to `frontend/dist`.
- **Chromium not found:** verify the cached executable path above; do not use an existing browser profile.
- **Unexpected existing records:** stop and choose a new run directory; do not clear or reseed preserved evidence.
- **Offline state looks stale:** use a fresh Playwright context and reload only the disposable app instance.

## Shutdown

Press `Ctrl+C` in the uvicorn terminal. A verified shutdown stops `http://127.0.0.1:18000`. Do not close by deleting or overwriting the database directory. Retain evidence and disclose that the demo is stopped.

## Demonstration boundaries

Do not claim clinical effectiveness, fetal-distress prediction, 30–45-minute accuracy, real monitor connectivity, hospital/ABDM integration, production authentication, or regulatory approval. Call all alerts and thresholds synthetic demonstration rules only.
