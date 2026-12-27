# Stage58A Test Isolation Report

## Result

The default pytest collection scope is isolated from the five archived suites whose nested `conftest.py` files can persist evidence and whose generic `conftest` imports collide with one another. The corrected default collection completed with **323 tests collected and no collection errors**. Those tests were collected, not executed.

The relevant change is the default `addopts` entry in `backend/pytest.ini`. It ignores `tests/stage46a`, `tests/stage46b`, `tests/stage47a`, `tests/stage48b`, and `tests/stage48c`. The archived conftests and evidence-writing fixtures were not changed or run.

## Cause and experiment

The affected archived directories contain nested conftests with the same Python module basename. Older tests import helper APIs using `from conftest import ...`; archived conftests also alter `sys.path`, including paths that make a different nested `conftest` eligible to satisfy those imports. This creates ambiguous module resolution during broad collection. The archive directories additionally have session fixtures/hooks that write evidence, so running them against historical evidence would not be safe.

Changing pytest to `--import-mode=importlib` was tested as a collection-only experiment and did not resolve the collision: **131 items collected, 20 import errors, exit code 2**. The preserved experiment log is [pytest-collect-importlib.txt](./stage58a_evidence/run-20261216-115305-82c6f5bf8d734c8f903c67acacd482ca/pytest-collect-importlib.txt). The selected correction is the smaller safe default exclusion, not an import-mode change or modification to archive fixtures.

## Verification

Evidence logs are in [the Stage58A run directory](./stage58a_evidence/run-20261216-115410-59bf07983b8646f0a3b473e3182efa30/).

| Check | Command / scope | Result |
|---|---|---|
| Default pytest collection | From `backend/`: `python -m pytest -q --collect-only -p no:cacheprovider` | 323 collected; 0 collection errors; exit 0 |
| Focused backend | From `backend/`: `python -m pytest -q tests\test_api.py tests\test_offline_sync.py` | 37 passed; 1 third-party Starlette/httpx deprecation warning; exit 0 |
| Top-level backend regression | Explicit enumeration of top-level `tests\test_*.py` files only | 282 passed across 13 files; 1 third-party Starlette/httpx deprecation warning; exit 0 |
| Frontend tests | From `frontend/`: `npm test -- --run` | 10 files / 108 tests passed; exit 0 |
| TypeScript build check | From `frontend/`: `npx tsc -b` | Exit 0 |
| Production build | From `frontend/`: `npm run build` (`tsc -b && vite build`) | Exit 0; existing non-fatal bundle-size and dependency annotation notices |
| Chromium E2E | Existing `e2e\e2e_workflow.py`, fresh data paths and browser context | 70/70 checks passed; exit 0 |

The backend test outputs are [backend-focused.txt](./stage58a_evidence/run-20261216-115410-59bf07983b8646f0a3b473e3182efa30/backend-focused.txt) and [backend-top-level.txt](./stage58a_evidence/run-20261216-115410-59bf07983b8646f0a3b473e3182efa30/backend-top-level.txt). Frontend, TypeScript, and build outputs are [frontend-tests.txt](./stage58a_evidence/run-20261216-115410-59bf07983b8646f0a3b473e3182efa30/frontend-tests.txt), [typescript.txt](./stage58a_evidence/run-20261216-115410-59bf07983b8646f0a3b473e3182efa30/typescript.txt), and [production-build.txt](./stage58a_evidence/run-20261216-115410-59bf07983b8646f0a3b473e3182efa30/production-build.txt).

## Scope limitation

The five archived suites listed above were intentionally excluded from default collection and not executed. Stage45A and Stage50A tests were included by collection but were not part of the top-level regression execution. Therefore this result does **not** claim that every archived or nested repository test was executed or passes. The previously observed pytest collection collision has been isolated for the supported default scope; archive suites require separate, explicitly isolated evidence destinations before they can safely be run.

## Environment and preservation

- Python: project `.venv`, Python 3.11.9.
- Node.js: v24.8.0; npm: 11.6.0.
- Chromium: cached Playwright installation; no browser download was performed.
- Docker: not used or required for this SQLite-backed workflow.
- No Git commands were run.
- No dependencies were installed and no application source or dependency manifests were changed.

The production build regenerated frontend build outputs and TypeScript build metadata. Those are generated artifacts, not application-source edits. See the continuation checkpoint for the changed/generated-file inventory.
