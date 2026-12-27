# Stage 19 — Populated Demo Visual and Workflow Verification

Audit date: 2026-12-14

## Final status

**POPULATED DEMO VERIFICATION BLOCKED**

A populated live demonstration could not be started or verified because the available Python environment lacks `pydantic_settings`, no existing SQLite database file was found in the extracted release, and Playwright is missing from the available Python environment. No database was seeded, migrated, deleted, or overwritten.

## 1. Environment details

- Operating system: Windows.
- Available Python check: `pydantic_settings=False`, `playwright=False`, `pytest=True`, `fastapi=True`, `uvicorn=True`.
- Frontend: Node/npm environment is available; Vite is installed in `frontend/node_modules`.
- Existing project virtual environment: none found under the extracted project.
- Existing SQLite database files: none found in the extracted release.
- Default demo database configured by the application: `backend/data/demo/maternasense_demo.db`, explicitly separate from the legacy incident database name `maternasense.db`.
- Protected database guard: refuses legacy `maternasense.db`, incident-evidence paths, and the incident fingerprint patient identifier.

## 2. Database identity and safety verification

The project config identifies the default database as `backend/data/demo/maternasense_demo.db`. The source guard refuses:

- the legacy file name `maternasense.db`;
- paths inside incident-evidence directories;
- SQLite files containing the incident fingerprint patient `MS-PH1-AUDIT-001`.

No SQLite `.db`, `.sqlite`, or `.sqlite3` file was found in the extracted release. No seed command was run and no database mutation was attempted. The protected database could not be accidentally selected because no target database existed and no application server was started successfully.

## 3. Backend health and frontend/API connectivity

### Backend health

**BLOCKED**

An attempted local backend start against a temporary disposable database stopped before application startup with:

`ModuleNotFoundError: No module named 'pydantic_settings'`

Because the application did not start, no `/api/v1/health` request was completed and no backend service identity or database identity could be validated.

### Frontend startup

**NOT TESTED WITH POPULATED DATA**

The Vite development server can start, but browser/API requests in the existing session were shown as offline/unreachable with request failures. This was not treated as populated application data or successful workflow verification.

### API connectivity

**BLOCKED**

No backend process remained running, so frontend API requests could not be validated against a database.

## 4. Synthetic data state

**BLOCKED**

No synthetic patient rows were observed through a running application. The project seed script is an existing idempotent synthetic-data mechanism, but it was not run because backend dependencies and a populated disposable database environment were unavailable. No patient data was created or altered.

## 5. Route-by-route verification

| Route | Data state | Result | Evidence |
|---|---|---|---|
| `/` | No populated backend | BLOCKED | Frontend shell was reachable; the application reported the backend unreachable and no stored copy. |
| `/patients` | No patient records | BLOCKED | Not verified against populated application data. |
| `/patients/:id` | No patient detail | BLOCKED | No synthetic patient ID could be loaded from an application database. |
| `/labour-care-guide` | No backend population | BLOCKED | Source page structure was inspected; live validation and submission were not verified. |
| `/alerts` | No backend population | BLOCKED | Source page structure was inspected; live severity/action behavior was not exercised. |
| `/handover` | No backend population | BLOCKED | Source generation/completion flow was inspected but not executed. |
| `/signals` | No backend population | BLOCKED | Manual-annotation-only scope remains explicit in source, but live upload/annotation was not tested. |
| `/settings` | Backend unavailable | BLOCKED | Source state and UI structure were inspected; live connection/storage/sync values were unavailable. |

Routes inspected in source: 8.
Routes with populated live data verified: 0.

## 6. Workflow verification

| Workflow | Result | Notes |
|---|---|---|
| Overview to patient registry | NOT TESTED | Requires live API and synthetic records. |
| Search a synthetic patient | NOT TESTED | Requires live patient table. |
| Open patient details | NOT TESTED | Requires a valid synthetic patient ID and running backend. |
| Inspect observations and alerts | NOT TESTED | No live database population. |
| Enter a valid synthetic observation | NOT TESTED | No safe runtime target was available. |
| Verify success feedback and persisted state | NOT TESTED | Success UI exists in source, but live persistence was not exercised. |
| Generate a handover | NOT TESTED | No live demo records were available. |
| Inspect alert actions | NOT TESTED | Not attempted to avoid contaminating data. |
| Check online/offline and sync indicators | BLOCKED | Frontend state showed offline/unreachable, but no healthy backend or disposable demo sync cycle existed. |

## 7. Responsive visual validation

No populated responsive screenshots were captured. The existing Stage 18 evidence contains post-UI screenshots captured without backend data, and it is not reused as Stage 19 evidence.

Status:

- Desktop 1366x768: NOT TESTED with populated data.
- Wide desktop 1920x1080: NOT TESTED with populated data.
- Tablet 1024x768: NOT TESTED with populated data.
- Mobile 390x844: NOT TESTED with populated data.

No screenshots are present in `research/stage19_populated_demo_evidence/`.

## 8. Accessibility and visual quality

Source and earlier desktop evidence support the following but they could not be reverified with live populated data:

- Synthetic/research status is prominently disclosed.
- Offline, pending sync, storage, and alert states have text in addition to color.
- The shared layout has skip-to-content navigation and focus styling.
- Added Stage 17 ARIA labels, pressed states, tab semantics, and live-region roles remain in the source.

Formal WCAG conformance was not assessed, and keyboard/mobile behavior was not verified in a populated browser session.

## 9. Test results

### Frontend unit tests

Command: `npm test`

Result: 4 test files passed; 56 tests passed; 0 failed.

### TypeScript compilation

Command: `npx tsc -b --pretty false`

Result: passed.

### Production build

Command: `npm run build`

Result: passed. The existing main JavaScript chunk warning remains at 915.47 kB.

### Backend tests

**BLOCKED**

The available Python environment does not contain `pydantic_settings`, so the backend test suite could not be meaningfully started against application imports. No backend test command was claimed as passing.

### Existing E2E tests

**BLOCKED**

Python `playwright` is not installed in the available environment. The existing `e2e/e2e_workflow.py` could not start. No global package installation was performed and no dependency manifest was changed.

## 10. Dependency and environment changes

No package installation was performed.

No project dependency manifest or lockfile changed.

No source code, test, backend, frontend, experiment, database, screenshot, report, release, or manifest file was changed except for this Stage 19 report and creation of the evidence directory.

## 11. Missing evidence and required human-confirmed environment change

To proceed, a controlled environment action is required:

1. Select an isolated existing Python environment or create a project-local virtual environment outside the protected project database.
2. Install the pinned backend requirements, including `pydantic-settings`, in that environment.
3. Install Playwright in that environment only if browser automation is required.
4. Create a new disposable SQLite database outside the protected/incident paths and seed it with the existing deterministic synthetic seed script.
5. Start FastAPI and Vite with the explicit disposable `DATABASE_URL` and upload directory.
6. Capture screenshots only after health/API/data verification.

No package or database change was made without approval.

## 12. Remaining major issues

- Populated UI remains unverified.
- Live route screenshots, interactions, mobile layouts, and workflows are not verified for this stage.
- Backend and Playwright environments are not ready.
- No demo database is currently available in the extracted project.
- Human confirmation is required before creating a disposable demo environment and installing packages.

## Final decision

**POPULATED DEMO VERIFICATION BLOCKED**

The frontend builds and unit-tests pass, but the actual populated demo did not run. This report makes no claim that the application is operational or visually ready with data.