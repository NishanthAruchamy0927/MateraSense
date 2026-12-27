# Stage54A — Test Report

## Results

| Validation | Command | Result | Exit |
|---|---|---:|---:|
| Focused backend handover/API/migration | `python -m pytest -q tests/test_alert_and_handover_lifecycle.py tests/test_timestamp_contract.py tests/test_audit_integrity.py tests/test_api.py` | 72 passed, 1 third-party deprecation warning | 0 |
| Top-level backend regression suite | PowerShell enumerated `tests/test_*.py` directly, then `python -m pytest -q <enumerated files>` | 278 passed, 1 third-party deprecation warning | 0 |
| Frontend | `npm test` | 100 passed across 9 files | 0 |
| TypeScript | `npx tsc -b` | Passed | 0 |
| Production build | `npm run build` | Passed; existing Zod annotation and large-chunk warnings | 0 |
| Real-browser synthetic E2E | `python e2e/e2e_workflow.py` with isolated DB/uploads/context and fresh screenshot directory | 60/60 checks passed | 0 |

The backend command was run from `backend/` with the project Python 3.11.9 virtual environment:

```powershell
$files = Get-ChildItem -Path tests -File -Filter 'test_*.py' | ForEach-Object { $_.FullName }
& 'C:\Users\samik\Downloads\MaternaSense_AI_Research_Release\MaternaSense_AI_Research_Release\.venv\Scripts\python.exe' -m pytest -q $files
```

It completed with `278 passed` and exit code `0`. The focused command above completed with `72 passed` and exit code `0`.

## Collection caveat

An unfiltered `python -m pytest -q` attempt exited `2` during collection: `backend/tests/stage48c/conftest.py` shadows the root `conftest` import for top-level tests. The Stage48C fixtures also write new runs under an earlier-stage evidence directory. To preserve previous milestone evidence, that separate archived suite was not rerun; all top-level `tests/test_*.py` regression files were explicitly executed and passed.

## New coverage

- Multi-patient snapshot content, recent observation timestamps, unresolved/acknowledged alert state, open task owner/due time, notes, and outstanding actions.
- Receipt identity validation, wrong identity rejection, required identity, one-time receipt, receipt actor/time, and compatibility-route rejection of missing identity.
- Immutable historical snapshot after follow-up task completion and alert resolution.
- Historical GET/list access.
- Additive migration of existing handover rows without rewriting prior content.
- Offline synchronization stores an unconfirmed draft and creates no handover-receipt event.
- Chromium review, incoming receipt, history reopen, mobile overflow, offline queueing, and draft-only synchronization.

## Preserved baseline and warnings

- Backend regression suite increased from the previously reported 275 to 278 passing tests (three new tests).
- Frontend remained at 100 passing tests across 9 files.
- No dependency manifest changed.
- The one Starlette/httpx deprecation warning is from the existing test dependency combination.
- Production build warnings are the existing Zod pure-annotation and bundle-size notices; build exit code remained `0`.

## Isolation and startup evidence

Detailed Windows runtime, SQLite, upload, browser-context, and executed command details are in [demo environment](./stage54a_demo_evidence/DEMO_ENVIRONMENT.md) and [test execution summary](./stage54a_demo_evidence/TEST_EXECUTION_SUMMARY.md). Browser output and screenshots are indexed in [browser evidence](./STAGE54A_BROWSER_EVIDENCE.md) and [evidence manifest](./stage54a_demo_evidence/EVIDENCE_MANIFEST.md).
