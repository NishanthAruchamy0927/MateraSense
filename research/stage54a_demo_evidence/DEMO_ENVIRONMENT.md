# Stage54A Demo Environment

## Executed Windows environment

- Project root: `C:\Users\samik\Downloads\MaternaSense_AI_Research_Release\MaternaSense_AI_Research_Release`
- Python: 3.11.9, existing project `.venv`
- Node.js: v24.8.0
- npm: 11.6.0
- Docker daemon: unavailable/not required; backend persistence used SQLite.
- Frontend: Vite production build served by the E2E-owned FastAPI process.
- Browser: Playwright Chromium, new isolated browser context per run.
- Desktop viewport: 1440×900; mobile viewport: 390×844.

## Final accepted run

- Disposable database: `C:\Users\samik\AppData\Local\Temp\maternasense_stage54a_final_02f92721721b426e86024215db8b1f22\e2e_demo.db`
- Isolated uploads: `C:\Users\samik\AppData\Local\Temp\maternasense_stage54a_final_02f92721721b426e86024215db8b1f22\uploads`
- Screenshot output: `research\stage54a_demo_evidence\screenshots_final`
- E2E reported incident-fingerprint count: 0 before, 0 after (against the synthetic run DB).
- Final synthetic DB counts: 11 patients, 24 observations, 13 alerts, 1 follow-up task, 3 handovers, 2 uploaded signals.

The E2E script refuses to reuse an existing database or non-empty screenshot output. It invokes only `backend/seed.py` with the temporary SQLite and uploads configuration. The browser context is created by Playwright and does not use a user profile.

## Reproducible command shape

Use a new temporary run root and a new empty screenshot directory for every run:

```powershell
Set-Location 'C:\Users\samik\Downloads\MaternaSense_AI_Research_Release\MaternaSense_AI_Research_Release'
$runId = [guid]::NewGuid().ToString('N')
$env:E2E_DATA_DIR = Join-Path $env:TEMP ('maternasense_stage54a_' + $runId)
$env:E2E_SCREENSHOTS_DIR = Join-Path (Get-Location) ('research\stage54a_demo_evidence\screenshots-' + $runId)
$env:PYTHON = 'C:\Users\samik\Downloads\MaternaSense_AI_Research_Release\MaternaSense_AI_Research_Release\.venv\Scripts\python.exe'
Set-Location 'C:\Users\samik\Downloads\MaternaSense_AI_Research_Release\MaternaSense_AI_Research_Release\frontend'
npm run build
Set-Location 'C:\Users\samik\Downloads\MaternaSense_AI_Research_Release\MaternaSense_AI_Research_Release'
& $env:PYTHON 'e2e\e2e_workflow.py'
```

The exact final run used the same Python executable and E2E script with `E2E_DATA_DIR` set to the final run path above and `E2E_SCREENSHOTS_DIR` set to `research\stage54a_demo_evidence\screenshots_final`. The production build was already completed successfully before that run.

For interactive use, do not start the app against the project database. Configure `DATABASE_URL` to a new file under `%TEMP%`, `UPLOAD_DIR` to a new sibling temp folder, disable the overdue background sweep for the demo, seed only that disposable database, and serve the frontend build. Never point either setting at `backend\maternasense.db` or an existing uploads directory.
