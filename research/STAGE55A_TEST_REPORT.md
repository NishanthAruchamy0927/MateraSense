# Stage55A — Test and Verification Report

## Summary

| Validation | Result | Exit |
|---|---:|---:|
| Focused backend API + offline-sync tests | 37 passed; 1 third-party deprecation warning | 0 |
| Complete top-level backend regression modules | 282 passed; 1 third-party deprecation warning | 0 |
| Frontend tests | 108 passed across 10 files | 0 |
| TypeScript | `npx tsc -b` passed | 0 |
| Production build | `npm run build` passed | 0 |
| Real Chromium workflow | 63/63 checks passed | 0 |
| Desktop/mobile observation layout | Passed at 1440×900 and 390×844 | 0 |
| Disposable E2E database checks | Passed; non-synthetic patient count 0; correction linked to original | 0 |

No challenge-matrix status was changed. No dependency manifest was modified.

## Environment and isolation

- Windows; Python 3.11.9 from the project `.venv`; Node.js 24.8.0; npm 11.6.0.
- Backend test fixtures fail closed unless SQLite and uploads resolve under their fresh temporary test root.
- Chromium E2E created a fresh Playwright browser context, an isolated SQLite database and uploads directory at `research/stage55a_evidence/runtime-evidence-54458d4039b7478e8356d5d23af03652/`, and screenshots under `research/stage55a_evidence/screenshots-evidence/`.
- E2E database fingerprint check: `INCIDENT_FINGERPRINT_BEFORE=0`; `INCIDENT_FINGERPRINT_AFTER=0`.
- Read-only SQLite verification of the final E2E database: 11 patients, 25 observations, 14 alerts, 1 follow-up task, 3 handovers, 2 uploaded synthetic signals, 6 sync receipts, and 0 non-synthetic patients. The correction row had `is_synthetic=1`, FHR 97, reason `Offline correction verification`, linked to the original row whose FHR remained 96.
- No archived nested pytest suites were run. The complete backend run explicitly enumerated only top-level `tests/test_*.py` modules, following the Stage54A isolation caveat.

## Exact commands and results

Commands were run from the indicated package directory.

### Focused backend

```powershell
Set-Location 'C:\Users\samik\Downloads\MaternaSense_AI_Research_Release\MaternaSense_AI_Research_Release\backend'
& 'C:\Users\samik\Downloads\MaternaSense_AI_Research_Release\MaternaSense_AI_Research_Release\.venv\Scripts\python.exe' -m pytest -q tests\test_api.py tests\test_offline_sync.py
```

Result: **37 passed**, 1 Starlette/httpx deprecation warning, exit code **0**.

### Complete top-level backend regression suite

```powershell
Set-Location 'C:\Users\samik\Downloads\MaternaSense_AI_Research_Release\MaternaSense_AI_Research_Release\backend'
$testFiles = Get-ChildItem tests -File -Filter 'test_*.py' | ForEach-Object { $_.FullName }
& 'C:\Users\samik\Downloads\MaternaSense_AI_Research_Release\MaternaSense_AI_Research_Release\.venv\Scripts\python.exe' -m pytest -q $testFiles
```

Result: **282 passed**, 1 Starlette/httpx deprecation warning, exit code **0**.

### Frontend, TypeScript, and production build

```powershell
Set-Location 'C:\Users\samik\Downloads\MaternaSense_AI_Research_Release\MaternaSense_AI_Research_Release\frontend'
npm test -- --run
npx tsc -b
npm run build
```

Results: **108 frontend tests passed across 10 files**; TypeScript passed; production build passed. Existing build output still warns about Zod pure-annotation comments and a minified JavaScript chunk above 900 kB; neither warning caused a nonzero exit.

### Real Chromium E2E

```powershell
$root = 'C:\Users\samik\Downloads\MaternaSense_AI_Research_Release\MaternaSense_AI_Research_Release'
$evidence = Join-Path $root 'research\stage55a_evidence'
$shots = Join-Path $evidence 'screenshots-evidence'
$env:E2E_DATA_DIR = Join-Path $evidence 'runtime-evidence-54458d4039b7478e8356d5d23af03652'
$env:E2E_SCREENSHOTS_DIR = $shots
$env:PYTHON = Join-Path $root '.venv\Scripts\python.exe'
Set-Location $root
& $env:PYTHON 'e2e\e2e_workflow.py'
```

Result: **63/63 checks passed**, exit code **0**. The checks include startup/health, online observation review and persistence, alert/task/handover workflows, offline app-shell and navigation, local observation/correction persistence across reload, server-side warning review, explicit resend, correction linkage and original-value preservation, alert conflict behavior, responsive mobile observation entry, and synthetic database counts.

## Regression investigation

The raw-JSON API regression initially exposed that a schema-level non-finite-number error could itself trigger a server error while serializing the invalid input. The request-validation handler now returns a constrained 422 detail without echoing the raw value; the focused API test then passed.

The expanded Chromium run exposed a handover UI race: the receipt POST completed and the server persisted the receipt, but a stale asynchronous list refresh could replace the active completed handover with its earlier draft snapshot. The page now uses a functional state update that preserves the current selection and updates the handover list directly. The final complete browser run passed.

Offline observations with server-side data-quality warnings remain locally retained and are not silently accepted. E2E verified that both warning-bearing observations appear in the review queue and are sent only after explicit user acceptance.

## Warnings and limitations

- The backend warning is a third-party Starlette/httpx deprecation warning.
- Vite reports existing Zod annotation-comment notices and a large bundle warning; build exit code remained 0.
- No clinical threshold was changed. Technical validation does not establish clinical safety.
- No clinical validation, prediction, diagnosis, automated CTG interpretation, clinician usability study, or production authentication is claimed.
