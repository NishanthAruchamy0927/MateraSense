# Full System Verification Report (Stage 6)

Environment: Linux container (1 vCPU, ~4 GB), Python 3.12.3, Node 22.x, npm 10.9.9, Chromium 158. **Not verified on Windows or Python 3.11.**
All commands were run on a *fresh copy of the release directory* with *new virtual environments* built only from the documented requirements. Raw logs: `reports/stage6_evidence/`.

| Check | Command | Result |
|---|---|---|
| Backend install | `python3 -m venv .venv && .venv/bin/pip install -r backend/requirements.txt` | fastapi 0.168.0, starlette 1.10.0, pillow 13.0.0, pydantic 2.14.4, python-multipart 0.0.34, pytest 9.2.0, SQLAlchemy 2.0.36, uvicorn 0.56.0, httpx 0.29.0 |
| Backend suite | `cd backend && ../.venv/bin/python -m pytest -q` | **183 passed, 0 failed, 0 skipped, 1 warning** (starlette testclient/httpx deprecation) |
| Backend suite on ORIGINAL pinned deps | same, in an environment built from `experiments/requirements.baseline.txt` (log: `stage6_evidence/backend_original_deps.log`) | 183 passed, 1 warning |
| Frontend install | `cd frontend && npm ci` | `npm audit`: 0 vulnerabilities |
| Type check | `npx tsc -b` | exit 0 |
| Frontend tests | `npm test` | **56 passed** (4 files: formatters 26, offline 19, patientSchema 9, apiErrors 2) |
| Production build | `npm run build` | success; main chunk > 900 kB warning (unchanged from baseline) |
| Browser E2E | `CHROMIUM_PATH=... .venv/bin/python e2e/e2e_workflow.py` | **47/47 checks passed** (patient admission, observation entry/validation/correction, alert lifecycle, timeline, handover, offline entry, refresh, sync, conflict, export, demo-init refusal on populated DB, no uncaught page errors) |
| Reproduction smoke | `run_cd.py` audit, 3 seeds, both configs from the release | original 175/900 unaudited; patched 0/725 |
| Analysis reproducibility | re-run `analyze_cd/rest/g.py` on shipped raw results | tables byte-identical to shipped; figures regenerate |
| Kill-experiment smoke | `exp_bi_crash_recovery.py --config baseline --trials 1` | runs; original again showed duplicate rows (2 extra in 4 kills) |

## Coverage by area
* **Backend**: unit/integration tests (107 original), transaction/audit consistency (23), configuration and numerics (27), security (26); API validation, rollback, sync, timestamp contract (17 inside the original 107), error handling.
* **Frontend**: timestamp conversion/sorting (26), offline storage/outbox/sync client on a real IndexedDB implementation (19), schema behaviour (9), error presentation (2). *No component tests* (React rendering) exist; several original tests are source-text checks (weak).
* **End-to-end**: real Chromium for all critical workflows; browser refresh and offline/online transitions covered by E2E; full **browser restart** and lost-answer sync covered by Experiment A (10/10).

## Not verified
Windows; Python 3.11; browsers other than Chromium; multi-tab/device; real storage quota exhaustion; long-running soak; `scripts/start.ps1`.
