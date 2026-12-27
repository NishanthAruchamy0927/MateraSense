# Stage58A Continuation Checkpoint

## Final status

**STAGE58A VERIFIED WITH REMAINING TEST LIMITATIONS**

The default test collection collision is isolated and the documented synthetic demonstration was reproduced successfully. Archived evidence-writing suites remain intentionally excluded and unexecuted; this checkpoint does not claim that every repository/archive test passed.

## Verification snapshot

- Default pytest collection: **323 collected, 0 collection errors**.
- Focused backend: **37 passed**.
- Top-level backend regression: **282 passed across 13 top-level test files**.
- Frontend tests: **108 passed across 10 files**.
- TypeScript check: exit 0.
- Production build: exit 0, with non-fatal existing build notices.
- Chromium demonstration: **70/70 passed**, 0 failed assertions.
- SQLite opened read-only: integrity `ok`, 0 foreign-key violations, 0 non-synthetic patients.
- Browser console errors: none; no unexpected network failures.
- Incident-fingerprint check: zero before and after the synthetic run.

## Isolation decision

`backend/pytest.ini` now excludes `tests/stage46a`, `tests/stage46b`, `tests/stage47a`, `tests/stage48b`, and `tests/stage48c` by default. These archived suites contain evidence-writing session hooks and nested `conftest.py` files with colliding generic imports. A collection-only importlib-mode trial still produced 20 import errors and was not adopted. No archived test or fixture was edited or run.

## Exact evidence and commands

- Collection, test output, frontend output, TypeScript output, build output, E2E log, isolated runtime, and screenshots: [Stage58A evidence run](./stage58a_evidence/run-20261216-115410-59bf07983b8646f0a3b473e3182efa30/).
- Failed importlib experiment: [preserved collection log](./stage58a_evidence/run-20261216-115305-82c6f5bf8d734c8f903c67acacd482ca/pytest-collect-importlib.txt).
- Detailed test command/result table: [test isolation report](./STAGE58A_TEST_ISOLATION_REPORT.md).
- Synthetic data counts and Windows reproduction: [demo reproduction report](./STAGE58A_DEMO_REPRODUCTION_REPORT.md).
- Screenshot index: [browser evidence report](./STAGE58A_BROWSER_EVIDENCE.md).

The test isolation report contains the exact pytest selectors and test/build commands. The documented reproduction shape uses a unique Stage58A run ID, a fresh SQLite path, an isolated upload directory, and the existing E2E workflow.

## Changed and generated file inventory

1. **Configuration edit:** `backend/pytest.ini` — one default `addopts` line excluding the five archived evidence-writing suites, plus an explanatory comment.
2. **Requested reports:** `research/STAGE58A_TEST_ISOLATION_REPORT.md`, `research/STAGE58A_DEMO_REPRODUCTION_REPORT.md`, `research/STAGE58A_BROWSER_EVIDENCE.md`, and this checkpoint.
3. **Run artifacts:** under `research/stage58a_evidence/`:
   - Collection experiment log under `run-20261216-115305-82c6f5bf8d734c8f903c67acacd482ca/`.
   - `run-20261216-115410-59bf07983b8646f0a3b473e3182efa30/pytest-collect.txt`
   - `backend-focused.txt`, `backend-top-level.txt`, `frontend-tests.txt`, `typescript.txt`, `production-build.txt`, and `chromium-e2e.txt`
   - `runtime/e2e_demo.db` and its disposable `runtime/uploads/` contents
   - 24 PNG captures in `screenshots/`, indexed by the browser evidence report.
4. **Build-generated outputs:** the successful frontend build regenerated `frontend/dist/` assets and TypeScript build metadata (`frontend/tsconfig.tsbuildinfo`). No application source or dependency manifest was changed.

No Git command was run, no dependency was installed, no commit/stage/deploy action occurred, and no existing database, browser profile, incident evidence, or prior-stage evidence was intentionally modified.

## Remaining limitations and next action

The five excluded archived suites still need a separately designed sandbox/evidence destination before safe execution. Stage45A and Stage50A were collected under the corrected default config but not run as part of the 282-test top-level regression suite. The demo remains synthetic research software and is not clinically validated or production-ready.

**Recommended next action:** if archived regression evidence is required, design and review an isolated test harness that redirects every archive fixture to a new disposable evidence directory before running any excluded suite. Do not start Stage59A automatically.
