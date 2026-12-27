# Stage56A — Test and Verification Report

## Summary

| Validation | Command / scope | Result | Exit code |
|---|---|---:|---:|
| Focused backend | `python -m pytest -q tests\test_api.py tests\test_offline_sync.py` from `backend/` using project `.venv` | 37 passed; 1 Starlette/httpx deprecation warning | 0 |
| Top-level backend regression | Explicit top-level `tests\test_*.py` enumeration; archived nested suites excluded | 282 passed; 1 Starlette/httpx deprecation warning | 0 |
| Frontend | `npm test -- --run` from `frontend/` | 108 passed across 10 files | 0 |
| TypeScript | `npx tsc -b` from `frontend/` | Passed | 0 |
| Production build | `npm run build` from `frontend/` | Passed; existing warnings below | 0 |
| Real Chromium workflow | `e2e\e2e_workflow.py`, fresh database/uploads/screenshots/context | 70/70 checks passed | 0 |
| SQLite integrity | Read-only `PRAGMA integrity_check` on the Stage56A synthetic database | `ok`; non-synthetic patient count 0 | 0 |
| Unfiltered pytest collection investigation | `python -m pytest -q --collect-only -p no:cacheprovider` from `backend/`; no test execution | 269 items collected, 10 import errors | 2 |

No backend/frontend production source or dependency manifest changed. Stage56A changed the browser workflow assertions only.

## Environment and test isolation

- Windows PowerShell.
- Python 3.11.9 in the project `.venv`.
- Node.js v24.8.0; npm 11.6.0.
- Python/Node Playwright 1.66.0; cached Chromium 160.0.8195.19 was present.
- Docker CLI unavailable. The application uses SQLite for this isolated demo and has no Docker-managed dependency.
- No dependency installation was performed.
- Playwright dry-run command: `python -m playwright install --dry-run chromium`; it identified the cached Chromium install location. No browser download was run.
- Backend tests use the established fail-closed temporary SQLite/upload fixture. The E2E run had its own fresh database, upload directory, screenshot directory and Chromium context under `research/stage56a_evidence/run-20261216-8b346a02df95455da876ee849c8a3f7a/`.
- E2E fingerprint before/after: 0/0. Database integrity check: `ok`; 0 non-synthetic patients.
- Archived nested test fixtures were not executed.

## Exact commands and results

### Focused backend

```powershell
$root = 'C:\Users\samik\Downloads\MaternaSense_AI_Research_Release\MaternaSense_AI_Research_Release'
Set-Location (Join-Path $root 'backend')
& (Join-Path $root '.venv\Scripts\python.exe') -m pytest -q tests\test_api.py tests\test_offline_sync.py
```

Result: **37 passed**, one third-party deprecation warning, exit code **0**.

### Complete top-level backend regression

```powershell
$root = 'C:\Users\samik\Downloads\MaternaSense_AI_Research_Release\MaternaSense_AI_Research_Release'
Set-Location (Join-Path $root 'backend')
$testFiles = Get-ChildItem tests -File -Filter 'test_*.py' | ForEach-Object { $_.FullName }
& (Join-Path $root '.venv\Scripts\python.exe') -m pytest -q $testFiles
```

Result: **282 passed**, one third-party deprecation warning, exit code **0**. This command deliberately includes only top-level files and does not recurse into historical suites.

### Frontend tests, TypeScript and build

```powershell
$root = 'C:\Users\samik\Downloads\MaternaSense_AI_Research_Release\MaternaSense_AI_Research_Release'
Set-Location (Join-Path $root 'frontend')
npm test -- --run
npx tsc -b
npm run build
```

Results: **108/108 frontend tests across 10 files**, TypeScript passed, production build passed. Vite emitted existing Zod annotation-comment notices and a chunk-size warning for the 992.72 kB JS asset (the configured warning threshold is 900 kB). The build completed successfully.

### Real browser workflow

```powershell
$root = 'C:\Users\samik\Downloads\MaternaSense_AI_Research_Release\MaternaSense_AI_Research_Release'
$run = 'run-20261216-8b346a02df95455da876ee849c8a3f7a'
$base = Join-Path $root "research\stage56a_evidence\$run"
$env:E2E_DATA_DIR = Join-Path $base 'runtime'
$env:E2E_SCREENSHOTS_DIR = Join-Path $base 'screenshots'
$env:PYTHON = Join-Path $root '.venv\Scripts\python.exe'
Set-Location $root
& $env:PYTHON 'e2e\e2e_workflow.py'
```

Result: startup health check passed; **70/70 checks passed**, exit code **0**. The workflow exercised browser UI and application APIs with isolated synthetic records. Screenshots, output log, database and uploads are retained in the run folder.

### Read-only SQLite integrity

The isolated database was opened with SQLite `mode=ro`; `PRAGMA integrity_check` returned `ok`. The verified original observation remained FHR 96, the appended correction was FHR 97 and linked by `corrects_observation_id`, the alert retained its original `observation_id`, the follow-up remained open, and stored handover snapshots were equal.

## Unfiltered collection collision investigation

The documented broad collection issue was investigated separately with:

```powershell
Set-Location 'C:\Users\samik\Downloads\MaternaSense_AI_Research_Release\MaternaSense_AI_Research_Release\backend'
& 'C:\Users\samik\Downloads\MaternaSense_AI_Research_Release\MaternaSense_AI_Research_Release\.venv\Scripts\python.exe' -m pytest -q --collect-only -p no:cacheprovider
```

It exited **2**, collecting 269 items and reporting **10 collection errors**. Representative error:

```text
ImportError: cannot import name 'make_obs' from 'conftest'
(...\backend\tests\stage48c\conftest.py)
```

The top-level test modules import shared helpers using the unqualified module name `conftest`. The nested Stage48C conftest inserts test directories into `sys.path`, so it can resolve that name to the Stage48C plugin rather than `backend/tests/conftest.py`; the requested top-level helpers are absent there. Collection-only did not run tests or fixtures, and `-p no:cacheprovider` avoided writing pytest cache. The Stage48C suite itself was not run because its fixture manages earlier-stage evidence and was outside the requested regression scope. The isolated top-level suite passed 282/282.

## Warnings and limitations

- Backend test output contains the existing Starlette/httpx `TestClient` deprecation warning.
- Frontend build warns about Zod comments and bundle size; exit code remained 0.
- The first Stage56A browser attempt exposed a strict locator ambiguity in the test assertion for “Due time”; the assertion was narrowed and a fresh isolated run passed. The failed run is preserved separately.
- The collection-only unfiltered pytest command remains blocked by the conftest module-name collision; it is not counted as a test failure in the explicitly scoped top-level suite.
- All results are software verification with synthetic data, not clinical validation, safety evidence or production-readiness evidence.
