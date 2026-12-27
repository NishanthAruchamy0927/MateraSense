# Stage 24 — Final E2E Completion Report

Audit date: 2026-12-14

## Final status

**FULL E2E VERIFIED — READY FOR REVIEW**

The final clean, isolated run completed all 54 E2E checks with exit code 0. The browser workflow covered seeded-data startup through the final export, initialization-safety, and browser-error checks. Results establish a synthetic research demonstration only; they do not establish clinical validity, medical-device readiness, or suitability for real patient data.

The exact cause of the earlier Stage 23 upload-feedback failure remains inconclusive. The same unsupported-file flow succeeded in the Stage 23 recovery reproduction and again in the complete Stage 24 workflow; neither proves what happened in the original Stage 23 browser session.

## 1. Isolation, database guard, and fingerprints

### Guard and seed review

Before execution, `backend/app/core/db_guard.py` and `backend/seed.py` were inspected:

- The guard rejects the legacy protected database filename, incident-evidence directories, and any SQLite database containing patient identifier `MS-PH1-AUDIT-001`.
- Fingerprint inspection uses SQLite read-only mode.
- The seed command is idempotent by default, refuses protected databases, and does not reset existing data without an explicit destructive confirmation.
- The E2E harness was changed to accept an explicit `E2E_DATA_DIR`, reject reuse of an existing E2E database, and create the database and upload directory beneath a unique run directory.

### Final successful run

- Database: `%LOCALAPPDATA%\MaternaSense\stage24-final-demo\run-20261214T133325Z-7fceb67e0c654bc4bb6a60bdb5d4a489\e2e_demo.db`
- Upload directory: `%LOCALAPPDATA%\MaternaSense\stage24-final-demo\run-20261214T133325Z-7fceb67e0c654bc4bb6a60bdb5d4a489\uploads`
- Database SHA-256 after the run: `1D05C32563898F3A80761E768EE96C23830B8ECC8383E80E21918F9519E3D182`
- Incident fingerprint before test: `0`
- Incident fingerprint after test: `0`
- Synthetic patient `MS-E2E-001` present after test: `1`
- Final row counts: 11 patients, 24 observations, 13 alerts, 3 handovers, and 2 uploaded signals.
- The run database and its valid synthetic upload remain preserved outside the project.

Two earlier Stage 24 diagnostic runs used separate unique database directories and were also preserved. Their E2E evidence is retained separately from the final successful run.

### Protected assets

Hashes were checked before/after testing and remain as recorded:

| Asset | Observed SHA-256 | Expected SHA-256 | Result |
|---|---|---|---|
| Stage 20 database | `E3BA06536F7DBBA337DEE3C1C5F01B43660CE276ABB54C5CEE2D5DEFC5B970AA` | Same | MATCH |
| Stage 22 backup | `E3BA06536F7DBBA337DEE3C1C5F01B43660CE276ABB54C5CEE2D5DEFC5B970AA` | Same | MATCH |
| Verified release ZIP | `F4A541351B423B9A77F1AEA19346A268C48BD67E6664A0C6C022DD3BD7FDE01A` | Same | MATCH |

The verified release ZIP and manifest were not changed. The Stage 20 database, Stage 22 backup, and protected incident database were not used by Stage 24.

## 2. Test-only E2E changes

Only `e2e/e2e_workflow.py` was changed. No production application source, dependency/package manifest, lockfile, manuscript, experiment output, release asset, or protected data was changed.

The narrowly scoped E2E additions:

- Accept explicit data and screenshot directories, reject a pre-existing database, and refuse a non-empty screenshot output directory.
- Print the run paths and check the incident fingerprint read-only before and after the workflow.
- Check the backend health payload for `status=ok`, `database_connected=true`, and 10 seeded patients.
- Wait for and capture the online observation response; compare the JSON request fields, returned observation, database row, patient identity from the route, and timestamp instant.
- Assert the exact FHR/pulse/BP values in the visible timeline.
- Wait for actual valid and invalid upload HTTP responses. The invalid upload checks selected filename/MIME/size, HTTP 400 and response detail, visible feedback, unchanged signal rows, and unchanged upload files.
- Capture browser HTTP responses, failed requests, console errors, and screenshots when a recorded assertion fails.
- Treat only the observed duplicate-patient HTTP 409, unsupported-upload HTTP 400, navigation aborts, and intentional offline network failures as expected. No meaningful workflow assertion was removed or weakened.

The first Stage 24 instrumentation run recorded 51/53 checks. Its two failed checks were test-harness classification errors: the audit incorrectly expected `patient_id` in the request body although it is supplied by the URL path, and initially counted the expected duplicate 409 and intentional offline/navigation failures as unexpected. These were corrected test-only; the fresh run below passed. A subsequent complete 53/53 run also passed before the explicit health assertion was added. All run folders and logs remain available.

## 3. Final E2E execution

- Working directory: project root.
- Command: `.\.venv\Scripts\python.exe e2e\e2e_workflow.py`
- Run database and upload paths were explicitly scoped to the unique Stage 24 run directory above.
- Screenshot output: `research/stage24_final_demo_evidence/run-20261214T133325Z-7fceb67e0c654bc4bb6a60bdb5d4a489/`
- Complete run log: `research/stage24_final_demo_evidence/run-20261214T133325Z-7fceb67e0c654bc4bb6a60bdb5d4a489/stage24_e2e_run.log`
- Exit code: `0`
- Assertions: `54/54 passed`, `0 failed`.
- Backend health: `status=ok`, database connected, 10 seeded synthetic patients.

### Assertion-by-assertion results

| # | Assertion | Result |
|---:|---|---|
| 1 | Backend startup health is OK with the seeded database connected | PASS |
| 2 | App loads and shows seeded synthetic patients | PASS |
| 3 | Connection indicator shows Online | PASS |
| 4 | Service worker installed and controlling the page | PASS |
| 5 | App shell and hashed assets precached | PASS |
| 6 | API responses are not in the HTTP cache | PASS |
| 7 | Offline data copy stored in IndexedDB (`warm-meta` present) | PASS |
| 8 | Register synthetic patient through the UI | PASS |
| 9 | Duplicate patient registration rejected with visible message and no duplicate record | PASS |
| 10 | Browser request, API response, and database observation fields match | PASS |
| 11 | Online observation saved and demonstration alert generated | PASS |
| 12 | Patient timeline displays the submitted observation | PASS |
| 13 | Research assessment is labelled experimental/not validated | PASS |
| 14 | Research rule trace marks the crossed FHR rule | PASS |
| 15 | Alert detail explains why and says it is not a validated alarm | PASS |
| 16 | Alert acknowledgement succeeds | PASS |
| 17 | Handover generated and completed online | PASS |
| 18 | Data persists after refresh on the server | PASS |
| 19 | Valid PNG shows image-file quality checks and no-interpretation notice | PASS |
| 20 | Valid PNG request is accepted and persisted | PASS |
| 21 | Text named `notes.png` is selected with browser MIME `image/png` | PASS |
| 22 | Unsupported file request returns HTTP 400 and the expected detail | PASS |
| 23 | Unsupported-file feedback is visible | PASS |
| 24 | Rejected file is not persisted in the database or upload directory | PASS |
| 25 | Offline app shell loads after reload with network disabled | PASS |
| 26 | Offline indicator and banner are visible | PASS |
| 27 | Offline dashboard shows locally stored patients | PASS |
| 28 | Offline navigation to Patient Registry | PASS |
| 29 | Offline navigation to Alerts | PASS |
| 30 | Offline navigation to Labour Care Guide | PASS |
| 31 | Offline navigation to Shift Handover | PASS |
| 32 | Offline navigation to Settings & Sync | PASS |
| 33 | Hard navigation to `/patients` is served from cache | PASS |
| 34 | Offline patient search works from local copy | PASS |
| 35 | Patient detail is available from local copy | PASS |
| 36 | Offline observation is entered and queued | PASS |
| 37 | Queued observation is visible in local history | PASS |
| 38 | Offline alert action is applied locally and marked pending sync | PASS |
| 39 | Offline handover is created from local data and queued | PASS |
| 40 | Pending queue of four items persists across refresh | PASS |
| 41 | Server has not received offline work before reconnect | PASS |
| 42 | Queue drains automatically after connectivity returns | PASS |
| 43 | Complete offline observation applies; incomplete one is held for review | PASS |
| 44 | Sync review queue shows server warning text | PASS |
| 45 | Explicit confirmation applies the held observation | PASS |
| 46 | Offline alert resolution is applied after sync | PASS |
| 47 | Offline-generated handover is stored with its offline flag | PASS |
| 48 | Re-sync does not duplicate observations | PASS |
| 49 | Stale offline alert action is flagged for conflict review | PASS |
| 50 | Server alert state is preserved after the conflict | PASS |
| 51 | Export downloads JSON containing stored records | PASS |
| 52 | Demo initialization refuses to change a populated database | PASS |
| 53 | No uncaught browser page or console errors | PASS |
| 54 | No unexpected HTTP or network failures | PASS |

## 4. Observation request/response/database/timeline consistency

The observation submission was synthetic and returned HTTP `201`.

- Patient identifier: synthetic `MS-E2E-001`.
- Observation ID: `a6e75eaf-ce22-483a-b750-68940a476952`.
- Route-supplied patient ID matched the response and database row.
- Request `recorded_at`: `2026-12-14T13:33:00.000Z`.
- API `recorded_at`: `2026-12-14T13:33:00+00:00`.
- Database `recorded_at`: `2026-12-14 13:33:00.000000`.
- The request, response, and database timestamps represent the same instant.
- Exact values matched across request, response, and database: FHR `96`, maternal pulse `88`, systolic BP `118`, diastolic BP `76`, amniotic fluid `clear`, and recorded-by `demo_clinician`. All other submitted clinical fields also matched, including nulls and the empty symptom list.
- The visible timeline displayed `Observation recorded (FHR: 96 bpm, Pulse: 88 bpm, BP: 118/76 mmHg)`.
- The report does not imply clinical meaning or validation for these values.

The final database contains four observations for the test-created synthetic patient, including online and offline/sync/conflict-path test entries. No rows were manually inserted to satisfy assertions.

## 5. Unsupported and supported upload diagnostics

### Unsupported file

- Test fixture: 12-byte text content named `notes.png`; browser reported `image/png`.
- File selection was verified before submission.
- The browser waited for the actual multipart `POST /api/v1/signals/upload` response.
- Backend response: HTTP `400`, detail: `Unsupported or unrecognised file. Supported image formats: PNG, JPEG, WebP, SVG.`
- The same feedback was visible in the UI.
- Signal count remained `2 → 2`; upload-directory file set was unchanged.
- Read-only DB check found only the two pre-existing rows (seeded SVG and accepted PNG); the rejected file created no database row or stored image.
- This preserves the Stage 23 recovery finding. It does not identify the precise cause of the original Stage 23 browser failure.

### Supported file

- A generated synthetic PNG test fixture was uploaded through the UI.
- The request returned `201`; the response row, `uploaded_signals` database row, and stored image file were present.
- The UI displayed image-file quality checks and the no-automated-interpretation notice.
- No CTG interpretation or clinical signal was claimed.

## 6. Browser console and network results

- Browser page/console errors: `0`.
- HTTP error responses: two expected validation responses:
  - `409 POST /api/v1/patients` for the deliberate duplicate-patient test; the duplicate warning was visible and no duplicate record was created.
  - `400 POST /api/v1/signals/upload` for the deliberate unsupported-file test; rejection was visible and no file/record was persisted.
- Failed browser requests: 101, all in expected categories during the scripted workflow: 34 `net::ERR_ABORTED` navigation cancellations and 67 `net::ERR_INTERNET_DISCONNECTED` requests during intentional offline steps.
- Unexpected HTTP errors or failed requests: `0`.
- The complete event lists are preserved in `stage24_e2e_run.log`.

## 7. Screenshot and evidence inventory

All screenshots in the final successful run directory were independently checked as readable 1440×900 PNGs. SHA-256 values:

| Screenshot | Bytes | SHA-256 |
|---|---:|---|
| `01_overview_online.png` | 201691 | `04204C893B626F0BF38A581B0D9453769495A95DC405EEB47D7188B637A78E88` |
| `02_labour_care_guide.png` | 154908 | `27FF81605B01D162BD90B91F1AC921180E34B6C67B38FF9CFD977F8C8171AB4E` |
| `03_research_panel.png` | 139203 | `D6E533CAFFAC116C11CCD35B64110556D15F517C2D704925478FDD2AD7A07511` |
| `04_alert_detail.png` | 176322 | `32CE620E9FA66272E4052B952A3B3F98216E80FC22FBA0473405136B257A67AE` |
| `05_handover.png` | 147600 | `D540802406D8B05DAD86F348E33C7A020C60C259F165981B479094EF609CA19D` |
| `06_signal.png` | 135936 | `EEA7A0AED5149DE1D348EBC6A0A2832BD2770F9BA7D83059D7692249813767C2` |
| `07_offline_overview.png` | 206965 | `550864C097B0A435F1EA303CFBC40117871C9D9C1CD6C22E78368D4C6CDBED42` |
| `07_upload_rejected.png` | 119441 | `1BFC3EC6BA37EF008E82E7E8F3F6410B75D844F197155AE5246739BB9931ACBB` |
| `08_offline_queued.png` | 151875 | `7A9B275073A708CAC06C0C43247927452B744CC28A442E6BBDB9963888A7B6BA` |
| `09_offline_handover.png` | 153821 | `8A39B283335EE454BDD6418391FB6E1982A26E3E93AB6240291D2F8E0D017168` |
| `10_offline_queue.png` | 168684 | `EE725851C1C1604B6EDDD3D08B113AC2C0ABB41F550E4C2BE7730C82DC0BBBF2` |
| `11_synced.png` | 173410 | `D895150AD3076FAD749278B12EBD2A7BD9FA921D63C82B97601C65A746B7B688` |
| `11a_review_warning.png` | 175387 | `D58F9FAE007B3221C0ACE81FA56279FF617D97DF0D9719187E7965C0A0343318` |
| `12_conflict.png` | 177975 | `BD197E2B751E880F17CDE298F606BC522E676F3F419439D5ED4A7215900BBA82` |
| `13_settings.png` | 171016 | `6838D6154FF5BBDDFE5FA921BD09B9BA60C92EA5D6805D74930D156D7B9FB2E9` |

`failure_assertion_09.png` and `failure_assertion_53.png` from the first diagnostic attempt are retained at the evidence directory root with that run’s log. They document the two instrumentation-only failures; they were not overwritten. The second full run and final 54/54 run each have separate child folders. No original ZIP, Stage 18/21/23, or existing `e2e/screenshots/` evidence was overwritten.

## 8. Regression verification

| Check | Command | Result |
|---|---|---|
| Frontend tests | `npm test -- --reporter=dot` (from `frontend`) | Exit `0`; 4 files and 56 tests passed |
| TypeScript | `npx tsc -b --pretty false` (from `frontend`) | Exit `0`; passed |
| Production build | `npm run build` (from `frontend`) | Exit `0`; 2,125 modules built |
| Backend tests | `.\.venv\Scripts\python.exe -m pytest -q` (from `backend`) | Exit `0`; 183 passed, 1 Starlette deprecation warning |
| E2E | `.\.venv\Scripts\python.exe e2e\e2e_workflow.py` (from project root with isolated Stage 24 paths) | Exit `0`; 54/54 checks passed |

The production build emitted the existing Zod annotation and large-chunk warnings (main JS chunk 915.47 kB). They did not fail the build and were not changed in this stage.

## 9. Remaining limitations and preservation

- The earlier Stage 23 failure’s precise original-run cause remains inconclusive; Stage 24 demonstrates the current flow succeeds, not why that earlier session failed.
- E2E covers the synthetic demo and the behavior exercised in the existing workflow; it is not a clinical validation or a production readiness assessment.
- The run uses a single local Chromium browser and a disposable SQLite database. Production concurrency, real storage quotas, multiple devices, and external deployment environments are outside this run.
- The audit performed no Git add, commit, reset, checkout, clean, or stash operation.
- Stage 20, Stage 22, and incident databases remain untouched. The release ZIP and manifest remain unchanged.

## 10. Review decision

All 54 assertions passed in the final fresh run, database isolation and fingerprint checks passed before and after, protected asset hashes matched, and all successful and diagnostic evidence remains preserved. The synthetic demonstration is **ready for review** under the non-clinical research-prototype limitations above.
