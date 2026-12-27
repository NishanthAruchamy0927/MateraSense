# Stage54A Test Execution Summary

| Command | Outcome | Exit code |
|---|---|---:|
| `python -m pytest -q tests/test_alert_and_handover_lifecycle.py tests/test_timestamp_contract.py tests/test_audit_integrity.py tests/test_api.py` | 72 passed; 1 Starlette/httpx deprecation warning | 0 |
| Enumerate top-level `backend/tests/test_*.py`; `python -m pytest -q <files>` | 278 passed; 1 Starlette/httpx deprecation warning | 0 |
| `npm test` | 100 passed in 9 files | 0 |
| `npx tsc -b` | TypeScript project check passed | 0 |
| `npm run build` | Vite production build passed; Zod annotation and large chunk warnings | 0 |
| `python e2e/e2e_workflow.py` (isolated final run) | 60/60 Chromium checks passed | 0 |

The E2E command returned `E2E_EXIT_CODE=0`. Browser console errors were empty. The only recorded HTTP error responses were expected negative tests: duplicate synthetic patient (`409`) and invalid file upload (`400`).

An unfiltered `python -m pytest -q` attempt returned exit code `2` during collection because the nested Stage48C conftest shadows the root test helper import. The complete top-level regression files were then enumerated and passed. The archived Stage48C tests were not rerun because their fixture writes under previous-stage evidence.
