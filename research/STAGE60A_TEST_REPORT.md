# Stage60A — Test Report

## Final result

**STAGE60A VERIFIED WITH LIMITATIONS**

All three scoped changes and the complete synthetic Chromium workflow passed. This does not mean every repository test suite ran: archived evidence-writing suites remain excluded, and the verification is synthetic-only.

## Verification table

| Layer | Exact command / scope | Result |
|---|---|---|
| Focused frontend tests, run during resume | From `frontend\`: `npm test -- --run tests/dashboardPriority.test.ts tests/i18n.test.ts` | **14 passed**, 2 files, exit 0. |
| TypeScript and production build, run during resume | From `frontend\`: `npm run build` (`tsc -b && vite build`) | TypeScript passed; production build passed, exit 0. Existing Zod/Rollup annotation notices and >900 kB chunk warning remain. |
| Full frontend tests, completed before resume | Checkpoint records **122 passed across 11 files**, exit 0. | Passed; exact shell command string was not preserved in the available checkpoint. |
| Top-level backend regression, completed before resume | Checkpoint records **288 passed**, 1 existing Starlette/httpx deprecation warning, exit 0. | Passed; exact shell command string was not preserved in the available checkpoint. |
| Backend security tests, completed before resume | Checkpoint records **27 passed**, 1 existing warning, exit 0. Includes success/error/header assertions, including generic 500 response coverage. | Passed; exact shell command string was not preserved in the available checkpoint. |
| Backend audit-integrity tests, completed before resume | Checkpoint records **25 passed**, 1 existing warning, exit 0. | Passed; exact shell command string was not preserved in the available checkpoint. |
| Real Chromium, fresh run | From repository root, equivalent command: `$env:E2E_DATA_DIR=<fresh Stage60A run>\runtime; $env:E2E_SCREENSHOTS_DIR=<fresh Stage60A run>\screenshots; $env:PYTHON=<project>\.venv\Scripts\python.exe; $env:CHROMIUM_PATH=<cached Chromium>; & $env:PYTHON e2e\e2e_workflow.py` | **82/82 checks passed**, exit 0. Run log: `stage60a_evidence/run-60a-resume-3/chromium-e2e.txt`. |

The browser run exercised the API success and 404 header cases, filters, combined search/reset behavior, empty states, deterministic ranking across reloads, English/Hindi/Gujarati dashboard labels, mobile layout, and the existing synthetic workflow through observation entry/correction, alerts, tasks, handover/receipt/history, offline capture/sync, conflict visibility, and CTG research-only labeling. The backend security test run covers the API 500 path. Browser console errors were `[]`; the E2E harness recorded no unexpected failed requests. It recorded `INCIDENT_FINGERPRINT_BEFORE=0` and `INCIDENT_FINGERPRINT_AFTER=0`. A dedicated cross-origin CORS browser test was not run.

The successful run created 27 screenshots in `stage60a_evidence/run-60a-resume-3/screenshots/`. Filter screenshots include `stage60_missing_filter.png`, `stage60_overdue_filter.png`, and `stage60_mobile_dashboard.png`.

## Failed attempts retained

No evidence was deleted or overwritten.

1. `run-82affa63c0a64caba6393345bea1cfe9`: incomplete. Header assertions were case-sensitive despite the HTTP library returning lowercase keys; the missing-filter assertion rejected the UI's legitimate empty-state row; dashboard translations did not refresh while the dashboard remained mounted. No protected-data fingerprint change was detected.
2. `run-60a-resume-2`: the Stage60A checks passed, but one existing sync assertion compared the dashboard against an observation list captured before a later synthetic sync update. The test now refreshes that list; no application behavior was changed for this unrelated assertion.
3. `run-60a-resume-3`: successful full rerun after the focused fixes; **82/82 checks passed**.

## Not run / limitations

- Archived evidence-writing suites were not run against prior-stage evidence.
- No real-data, clinical, external-device, hospital-integration, accessibility certification, or production deployment tests were performed.
- The full backend/frontend suites were not repeated during resume because their successful results were already recorded and no related backend or dependency changes were made. Their prior run command strings are unavailable; the counts above are checkpoint-reported rather than newly replayed.
- TypeScript was checked as part of the production build (`tsc -b`); no separate `npx tsc` command was run during resume.
