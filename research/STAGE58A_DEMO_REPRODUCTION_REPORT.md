# Stage58A Synthetic Demo Reproduction Report

## Outcome

The existing Stage56A demonstration journey was reproduced with the documented Playwright workflow, a newly created SQLite database, an isolated upload directory, and a fresh Playwright browser context. The run exited successfully with **70/70 checks passed** and no browser console errors. The test exercised desktop and mobile layouts and used only synthetic data.

## Run isolation and database checks

Run artifacts are under [the Stage58A evidence run](./stage58a_evidence/run-20261216-115410-59bf07983b8646f0a3b473e3182efa30/):

- Database: `runtime\e2e_demo.db`
- Upload directory: `runtime\uploads\`
- Browser evidence: `screenshots\`
- E2E log: [chromium-e2e.txt](./stage58a_evidence/run-20261216-115410-59bf07983b8646f0a3b473e3182efa30/chromium-e2e.txt)

The E2E log records zero incident-fingerprint matches before and after the run. The database was opened read-only for independent checks:

| Check / table | Result |
|---|---:|
| SQLite integrity check | `ok` |
| Foreign-key violations | 0 |
| Patients | 11 |
| Non-synthetic patients (`is_synthetic = 0`) | 0 |
| Observations | 25 |
| Alerts | 14 |
| Follow-up tasks | 1 |
| Handovers | 3 |
| Uploaded signals | 2 |
| Sync receipts | 6 |

The database counts differ from the prior Stage54A demo by design: this run is newly seeded and the UI workflow created new synthetic records. No existing database, browser profile, or IndexedDB store was used.

## Journey verified

The browser assertions verified the integrated workflow, including:

1. Startup health and synthetic dashboard, online indicator, service worker, and cached app shell.
2. UI registration of a synthetic patient and rejection of a duplicate identifier.
3. Observation submission with request, API response, and stored database fields matching; observation appears in the patient timeline.
4. Experimental assessment labelling, rule trace, alert explanation, and alert acknowledgment.
5. Alert-linked follow-up task with visible owner and due time.
6. Handover containing the patient, observation, acknowledged alert, open owned/due task, notes, and actions; incoming receipt confirmed and stored as a frozen snapshot.
7. Historical handover reopened read-only and snapshot unchanged after later correction/synchronization.
8. Append-only observation correction and offline correction persistence without overwriting the original; alert linkage retained.
9. Offline navigation and local patient/search/detail data; offline observation, alert action, and handover draft persisted across refresh.
10. Reconnection, queue drain, server-side data-quality review before acceptance, explicit confirmation of held observations, visible stale-action conflict handling, and dashboard reconciliation.
11. Desktop/mobile rendering, including mobile handover and observation views without horizontal overflow.

All 70 pass lines and the final `70/70 checks passed` summary are in the E2E log. There were zero browser console errors. Expected negative-path HTTP responses were exercised for duplicate patient registration (409) and invalid upload content (400); the workflow reports no unexpected HTTP or network failures.

## Reproducible Windows command shape

Follow [DEMO_ENVIRONMENT.md](./stage54a_demo_evidence/DEMO_ENVIRONMENT.md) and use new, unique paths on every run. From the project root, configure the E2E run-data and screenshot directories and invoke the existing workflow with the project interpreter:

```powershell
$root = 'C:\Users\samik\Downloads\MaternaSense_AI_Research_Release\MaternaSense_AI_Research_Release'
Set-Location $root
$runId = [guid]::NewGuid().ToString('N')
$env:E2E_DATA_DIR = Join-Path $root ("research\stage58a_evidence\run-" + $runId + "\runtime")
$env:E2E_SCREENSHOTS_DIR = Join-Path $root ("research\stage58a_evidence\run-" + $runId + "\screenshots")
$env:PYTHON = Join-Path $root '.venv\Scripts\python.exe'
npm --prefix frontend run build
& $env:PYTHON 'e2e\e2e_workflow.py'
```

The existing script seeds only the newly configured disposable SQLite store, creates an isolated upload location and a fresh browser context, and rejects reused non-empty evidence paths. Never point its configuration at the application database, an existing upload directory, or a personal browser profile.

## Limits

This verifies the synthetic demo’s software behavior, not clinical validity, production security, prediction quality, or real device/hospital integrations. The follow-up owner remains a self-declared demo identity. E2E outcomes are detailed in [Stage58A browser evidence](./STAGE58A_BROWSER_EVIDENCE.md).
