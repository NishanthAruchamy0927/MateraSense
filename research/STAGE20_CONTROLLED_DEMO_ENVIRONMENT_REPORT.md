# Stage 20 — Controlled Demo Environment Report

Status: **ENVIRONMENT READY — SYNTHETIC DEMO SEEDED**

## 1. Project and environment

- Project root: `C:\Users\samik\Downloads\MaternaSense_AI_Research_Release\MaternaSense_AI_Research_Release`
- Python used: 3.11.9
- Python executable: `C:\Users\samik\AppData\Local\Programs\Python\Python311\python.exe`
- Project-local virtual environment: `C:\Users\samik\Downloads\MaternaSense_AI_Research_Release\MaternaSense_AI_Research_Release\.venv`
- Playwright: not installed; no Playwright package or browser binary was installed.

## 2. Dependency inspection and installation

The pinned requirements are in `backend/requirements.txt`:

- fastapi 0.168.0
- uvicorn 0.56.0
- SQLAlchemy 2.0.36
- pydantic 2.14.4
- pydantic-settings 2.16.4
- python-multipart 0.0.34
- Pillow 13.0.0
- pytest 9.2.0
- httpx 0.29.0
- Starlette 1.10.0 resolved by FastAPI

Environment command:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
```

Dependency installation succeeded with no manifest, lockfile, or source edit.

Verified import/package versions:

- Python 3.11.9
- fastapi 0.168.0
- uvicorn 0.56.0
- SQLAlchemy 2.0.36
- pydantic 2.14.4
- pydantic-settings 2.16.4
- pytest 9.2.0
- httpx 0.29.0
- pillow 13.0.0
- python-multipart 0.0.34
- starlette 1.10.0

## 3. Database and upload isolation

Disposable base: `C:\Users\samik\AppData\Local\MaternaSense\stage20-demo`

- SQLite database: `C:\Users\samik\AppData\Local\MaternaSense\stage20-demo\maternasense_stage20.db`
- Upload directory: `C:\Users\samik\AppData\Local\MaternaSense\stage20-demo\uploads`
- Database existed before startup: false
- Database created for this stage: true
- Database protection result: `None` / not protected
- Database file name: `maternasense_stage20.db`
- File-name guard: passed; legacy `maternasense.db` name was not used
- Incident-evidence path guard: passed; target is outside incident-evidence directories
- Fingerprint guard: passed before and after seeding; patient `MS-PH1-AUDIT-001` count is zero

Sensitive absolute paths are shown here because they are the stage-operator paths, not protected incident evidence.

## 4. Backend startup and health verification

Explicit environment used:

```powershell
$env:DATABASE_URL='sqlite:///C:/Users/samik/AppData/Local/MaternaSense/stage20-demo/maternasense_stage20.db'
$env:UPLOAD_DIR='C:\Users\samik\AppData\Local\MaternaSense\stage20-demo\uploads'
$env:OVERDUE_SWEEP_SECONDS='0'
$env:API_ACCESS_TOKEN=''
$env:APP_ENV='demo'
Set-Location backend
..\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Startup result:

- Process started successfully.
- Uvicorn listened on `127.0.0.1:8000`.
- Application startup completed.
- Frontend dist was not required for the API health check.

Health endpoint:

`GET http://127.0.0.1:8000/api/v1/health`

Observed response:

```json
{
  "status": "ok",
  "app": "MaternaSense AI",
  "version": "1.0.0-research-prototype",
  "prototype_notice": "Research prototype — not for clinical decision-making.",
  "database_connected": true,
  "patient_count": 10,
  "timestamp": "2026-12-14T06:41:44.348049+00:00"
}
```

The response timestamp in the report is the observed response after seeding. Before seeding, health reported `patient_count: 0` and `database_connected: true`.

## 5. Synthetic seed operation

Command:

```powershell
Set-Location backend
$env:DATABASE_URL='sqlite:///C:/Users/samik/AppData/Local/MaternaSense/stage20-demo/maternasense_stage20.db'
$env:UPLOAD_DIR='C:\Users\samik\AppData\Local\MaternaSense\stage20-demo\uploads'
..\.venv\Scripts\python.exe seed.py --db-path 'C:\Users\samik\AppData\Local\MaternaSense\stage20-demo\maternasense_stage20.db'
```

Initial seed result:

```text
Seed result: {'seeded': True, 'patients': 10}
```

Idempotent rerun result:

```text
Seed result: {'seeded': False, 'message': 'Database already contains records; nothing was changed.'}
```

The rerun verified the default non-destructive behavior of the existing seed mechanism. No `--reset` option was used.

## 6. Verified read-only record counts

Read-only SQLite verification after seeding:

- Synthetic patients: 10
- Observations: 20
- Alerts: 10
- Handovers: 1
- Upload records: 1
- Sync receipts: 0
- Audit log rows: 0
- Clinical events: 40
- Incident fingerprint patient count: 0

Database file size at final verification: 4096 bytes.

Database SHA-256 at final verification: `E3BA06536F7DBBA337DEE3C1C5F01B43660CE276ABB54C5CEE2D5DEFC5B970AA`

Upload directory contained 1 file before and after the seed verification.

## 7. Backend process status

The Uvicorn process was stopped after health and seed verification. No backend process was left running by this stage.

## 8. Modified and created items

Created in the project:

- `.venv/` project-local virtual environment
- `research/STAGE20_CONTROLLED_DEMO_ENVIRONMENT_REPORT.md`

Created outside the project:

- `C:\Users\samik\AppData\Local\MaternaSense\stage20-demo\maternasense_stage20.db`
- `C:\Users\samik\AppData\Local\MaternaSense\stage20-demo\uploads\`
- One seeded synthetic upload file inside the upload directory

Not modified:

- Application source code
- Backend or frontend dependency manifests
- Tests
- Existing research reports
- Manuscript or references
- Experiment scripts or raw results
- Existing screenshots or evidence
- Verified release ZIP
- Release manifest
- Protected databases or incident evidence
- Git staging or commit state

No Playwright package, browser binary, frontend data-run, or UI workflow was attempted.
