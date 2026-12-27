# Phase 1 Audit Report

**Audit date:** 2026-12-07  
**Project:** `C:\Users\samik\Downloads\labour_monitoring`  
**Overall status:** **NOT COMPLETE — review and isolated verification remain outstanding**

> This review did not modify application source code. An API verification attempt was mistakenly sent to a pre-existing server and changed the project SQLite database. That incident is documented below. No cleanup or restoration was attempted.

## Scope

- Inspect the project structure, Git boundary, and existing audit material.
- Run the existing backend pytest suite without using the project database.
- Run the existing frontend production build without overwriting the project's `dist` or TypeScript build-info file.
- Inspect the API routes, frontend routes, API service calls, and the eight page components.
- Attempt API and browser verification, recording any environment or safety gaps.

No CTG research, model training, feature development, UI redesign, threshold changes, source fixes, Git initialization, or commits were performed.

## Workspace and environment

- Exact project directory: `C:\Users\samik\Downloads\labour_monitoring`
- OS/shell: Windows, PowerShell
- Backend interpreter: project `backend\.venv`, Python 3.11.9
- Installed backend versions relevant to this run: FastAPI 0.115.6, Uvicorn 0.34.0, SQLAlchemy 2.0.36, Pydantic 2.10.4, pytest 8.3.4, httpx 0.28.1
- Frontend tools: Node.js 24.8.0, npm 11.6.0; production build used the installed Vite 6.4.6 dependency.
- Docker: unavailable; Docker-based checks were not needed for the isolated pytest fixture.

### Git and audit-file findings

- `git rev-parse --show-toplevel` resolves to `C:\Users\samik`, not the project directory.
- The `.git` directory is at `C:\Users\samik\.git`; there is no `.git` directory in the project.
- The parent repository has no `HEAD` commit. Project paths appear as untracked (`??`), so Git cannot provide a baseline diff or distinguish files changed by a prior audit from files that were already present.
- No Git configuration was changed and no repository was initialized.
- Before writing this report, neither requested report existed. A search under the project and nearby `Downloads` and `.antigravity` locations found no copies of `PHASE1_AUDIT_REPORT.md` or `KNOWN_LIMITATIONS.md`.
- The project `docs` directory initially contained only `ARCHITECTURE.md`.

### Pre-existing local services

The requested server ports were already occupied before this review attempted to start either service:

| Port | Process | Command | Start time shown by Windows |
|---|---|---|---|
| 8000 | Python PID 33528 | `python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000` | 2026-12-07 19:29:38 |
| 5173 | Node PID 36240 | Vite from the project `frontend` directory, `--host 127.0.0.1 --port 5173` | 2026-12-07 19:37:34 |

These processes predated the verification attempts. Their database configuration was not established before the API probe.

## Commands executed and results

### Backend tests

From `C:\Users\samik\Downloads\labour_monitoring\backend`, with `DATABASE_URL` set to a new SQLite file under `%TEMP%` and `UPLOAD_DIR` set to a new `%TEMP%` directory:

```powershell
& 'C:\Users\samik\Downloads\labour_monitoring\backend\.venv\Scripts\python.exe' -m pytest -q -p no:cacheprovider
```

**Exit code:** 0  
**Result:** 8 passed, 0 failed, 1 warning, in 5.30 seconds. The warning is a Starlette/AnyIO deprecation warning for `anyio.abc.BlockingPortal`.

The eight tests cover health, patient creation/persistence, observation creation/timeline, validation rejection, maternal/fetal heart-rate confusion warnings, alert lifecycle, handover generation/completion, and signal upload without fabricated extraction. The test fixture uses its own `tmp_path` SQLite database.

### Frontend production build

The frontend source and build configuration were copied to a new temporary directory. Its `node_modules` points to the already-installed project dependencies; the output was directed to a new temporary `dist` directory.

```powershell
npm run build -- --outDir C:\Users\samik\AppData\Local\Temp\maternasense-phase1-build-20261207-1952\dist
```

**Exit code:** 0  
**Result:** `tsc -b` and Vite production build succeeded; 2,032 modules transformed. Vite emitted a bundle-size warning: the minified JavaScript chunk is 818.16 kB (225.52 kB gzip), above its 500 kB advisory threshold.

The existing project `frontend\dist` and `frontend\tsconfig.tsbuildinfo` were not used as build outputs.

### Service startup attempts

The port checks found existing listeners on 8000 and 5173. Both attempts to start new isolated services aborted with exit code 4 rather than taking over those ports. The frontend server served HTTP 200 at `http://127.0.0.1:5173/`; the API health endpoint served HTTP 200 at `http://127.0.0.1:8000/api/v1/health`.

### API workflow — observed responses, **not accepted as isolated verification**

An inline Python 3.11 `httpx` workflow was run against `http://127.0.0.1:8000/api/v1` after the isolated server start had failed. Because this was a pre-existing server and its database target was not checked first, these results are **not a valid isolated API pass**:

| Request | Observed result |
|---|---|
| `GET /health` | HTTP 200; `status=ok`, database reported connected |
| `POST /settings/reseed-demo` | HTTP 200; `{"seeded":true,"patients":10}` |
| `GET /dashboard` | HTTP 200; 9 patient rows returned |
| `POST /patients` | HTTP 201 |
| `POST /patients/{id}/observations` with an in-range FHR of 96 | HTTP 201; validation `valid`; 1 alert returned |
| `POST /patients/{id}/observations` with FHR 320 and DBP 110 >= SBP 90 | HTTP 422; the rejected observation was not present in the subsequent observation list |
| `POST /alerts/{id}/acknowledge` | HTTP 200; status `acknowledged` |
| `POST /alerts/{id}/resolve` | HTTP 200; status `resolved` |
| `POST /handovers/generate` | HTTP 200; status `draft` |
| `POST /signals/upload` with a synthetic SVG | HTTP 201; extraction status `pending_algorithm` |
| `GET /signals?patient_id=...` | HTTP 200; the script's persistence assertion was self-referential, so signal read-back persistence is **not verified** |

#### Data-safety incident

The project database was read-only inspected before the API calls and contained 10 patients, 20 observations, 40 clinical events, 10 alerts, 1 handover, and 1 uploaded signal. After the API calls, a read-only inspection found 11 patients, 21 observations, 46 clinical events, 11 alerts, 2 handovers, and 2 uploaded signals. It also found the audit-created synthetic patient `MS-PH1-AUDIT-001`, its observation/alert/handover/signal records, and uploaded file `backend/uploads/signals/bfce7b64-c9ce-4eeb-b3d2-d400eb9527a0.svg`.

The request to `/settings/reseed-demo` is destructive by implementation: `backend/app/api/routers.py` lines 802–806 calls `seed_database(..., reset_existing=True)`. In `backend/seed.py` lines 43–51, that mode deletes clinical events, alerts, handovers, uploaded-signal records, observations, and patients, then commits before reseeding. The earlier row counts were captured, but the original individual records were not backed up; therefore, it cannot be proven from this audit that all original record contents were preserved. No further API writes, cleanup, restoration, or service shutdown was attempted.

This is a confirmed audit-process safety incident and a data-loss risk for the reseed endpoint, not evidence of a clinical-threshold or alert-engine defect. **Do not treat the project database as an untouched baseline.** The project owner should review the database and uploaded file before any cleanup or restoration.

### Browser/UI verification

The integrated browser was opened at `http://127.0.0.1:5173/`. It rendered a page titled **“MaternaSense AI — Labour Monitoring Prototype”** with the application navigation and overview content. No form submission or other mutating UI action was performed.

The browser target was the pre-existing Vite process, not an isolated server. Only the root/Overview page was loaded; no page navigation or interaction walkthrough was completed. The remaining seven page views and all page workflows are **NOT VERIFIED in a browser**.

## Frontend routes and static component/API inspection

`frontend/src/App.tsx` defines the eight requested page routes. Static inspection of the page components and `frontend/src/services/api.ts` found these primary API call groups:

| Page | Route | Main operations found in component code |
|---|---|---|
| Overview Dashboard | `/` | Dashboard data, alert list, alert acknowledgement |
| Patient Registry | `/patients` | Patient list, create, update, and detail navigation |
| Patient Details | `/patients/:id` | Patient detail, alert acknowledgement/resolution |
| Labour Care Guide | `/labour-care-guide` | Patient selection, validation, observation submission/correction |
| Clinical Alerts | `/alerts` | Alert list, acknowledgement, escalation, resolution |
| Shift Handover | `/handover` | Patient list, handover list/generation/completion |
| Signal Analysis | `/signals` | Patient and signal lists, upload, manual annotation |
| System Settings | `/settings` | Read/update/reset settings and demo reseed |

This is code inspection, not browser verification.

## Confirmed defects and risks

| Finding | File and location | Severity | Evidence/reproduction | Minimal recommended action | Regression test required |
|---|---|---|---|---|---|
| Destructive demo reseed can erase existing clinical rows when invoked against a non-disposable database. | `backend/app/api/routers.py:802-806`; deletion/commit in `backend/seed.py:43-51` | High data-integrity risk outside an explicitly disposable demo DB | The audit's `POST /api/v1/settings/reseed-demo` returned HTTP 200 and `seeded=true`; the project database subsequently contained the audit patient and signal. The endpoint calls a reset mode that deletes the listed tables before reseeding. | Restrict destructive reseeding to an explicitly identified disposable/demo database and require an explicit operator safeguard before deleting records. Do not call this route on the project database again without owner approval. | Add a test proving a non-demo database with pre-existing records is refused and left unchanged; separately test reseeding an explicitly disposable database. |
| Audit API actions were not isolated from the pre-existing service/database. | Audit execution; no source file changed for this finding | High process/safety incident | The start attempts aborted because ports 8000/5173 were already occupied, but the subsequent HTTP workflow still sent a reset request to the existing API. | Before any mutating probe, verify the listener and effective database target; abort if isolation is uncertain. This audit did not attempt cleanup or restore. | Add a verification harness check that refuses to run mutating API calls unless it confirms a unique temporary database and upload directory. |

No other application-code defect was confirmed by the checks that completed. The incomplete browser walkthrough means this is not a full defect-free finding.

## Unverified features and manual UI checklist

The following checklist remains for a future, explicitly isolated browser walkthrough. Use a disposable database and upload directory; do not use **Reseed demo data** on the project database.

| Page | Manual browser checks still required |
|---|---|
| Overview Dashboard | Confirm metrics, patient rows, filters, charts, alert queue, and navigation render with seeded synthetic data. |
| Patient Registry | Search/filter; create and edit a synthetic patient; open its details. |
| Patient Details | Open a seeded patient; inspect Overview, Labour Chart, Observations, Alerts, and Event Timeline tabs. |
| Labour Care Guide | Select a synthetic patient; validate and submit a valid observation; verify invalid input is rejected; inspect correction flow. |
| Clinical Alerts | Filter alerts; acknowledge, resolve, and inspect escalation UI using disposable records. |
| Shift Handover | Generate a draft, inspect its contents, and test completion. |
| Signal Analysis | Upload a harmless test image; confirm pending-extraction status; inspect manual annotation. No automated extraction should be expected. |
| System Settings | Read settings and inspect edit/reset behavior; reseed only in a disposable database. |

Offline behavior, service-worker caching, queued writes/synchronization, and responsive layouts were not exercised.

## Overall Phase 1 status

**NOT COMPLETE.** The backend suite and frontend build passed, but the live API workflow was not isolated and changed the project database. Only the Overview page rendered in the browser; the required eight-page walkthrough was not performed. Re-run the live API workflow and browser checklist against verified disposable services, after the project owner reviews the database incident. No Phase 2 work should start based on this report.
