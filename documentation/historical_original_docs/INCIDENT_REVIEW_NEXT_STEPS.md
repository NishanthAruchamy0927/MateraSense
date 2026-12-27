# Phase 1 Database Incident — Review and Next Steps

**Review date:** 2026-12-09  
**Project:** `C:\Users\samik\Downloads\labour_monitoring`  
**Method:** Read-only evidence review. No services were started or stopped, no API requests were made, and no database, upload, source-code, or report file was modified.

## Executive conclusion

The incident is established as a destructive verification mistake: an audit request was sent to a pre-existing backend before the database target was isolated or confirmed, and `/settings/reseed-demo` was called. The endpoint is implemented to delete clinical-table data and reseed synthetic records. The project database is therefore incident-affected and is not a verified pre-incident baseline.

A preservation backup exists outside the project and has been shown to match the incident-affected source logically. This establishes preservation of the **current inspected incident state**; it does not establish recovery of the original state that existed before reseeding.

## Evidence examined

- `docs/PHASE1_AUDIT_REPORT.md`
- `docs/KNOWN_LIMITATIONS.md`
- `docs/DATABASE_INCIDENT_REVIEW.md`
- `MASTER_PROMPT_FINAL_VERIFICATION_REPORT.md`
- Project database: `backend/maternasense.db`
- Preservation database: `C:\Users\samik\Downloads\MaternaSense_Incident_Backups\20261207_230057\maternasense.db`
- Project signal directory: `backend/uploads/signals/`
- Preservation signal directory: `C:\Users\samik\Downloads\MaternaSense_Incident_Backups\20261207_230057\signals/`
- Backend reset implementation in `backend/app/api/routers.py:802-806` and `backend/seed.py:43-51`

No full historical shell transcript or pre-incident database copy was identified during this review.

## Incident timeline reconciliation

| Stage | Evidence | Reconciled result |
|---|---|---|
| Before the verification workflow | The Phase 1 report records a read-only inspection before the API calls. | 10 patients, 20 observations, 40 clinical events, 10 alerts, 1 handover, 1 uploaded signal. |
| Reseed request | `/settings/reseed-demo` returned HTTP 200 and `seeded=true`; source implementation calls `seed_database(db, reset_existing=True)`. | The reset path deletes clinical events, alerts, handovers, uploaded-signal records, observations, and patients before committing and reseeding. |
| Reseed/recreated demo state | The 10 seed cases are timestamped immediately before the audit patient; the reset endpoint generates 10 demo patients and associated seeded data. | This explains the reseeded 10-patient baseline. It does not prove which original patient or observation rows survived: the reset deletes them first. |
| Audit patient workflow | A patient, observation, alert, acknowledgement, resolution, handover, and signal were created in the incident-affected database. | The database reached 11 patients, 21 observations, 46 clinical events, 11 alerts, 2 handovers, and 2 uploaded signals. |
| Later preservation review | Source and backup databases were compared read-only. | Current incident-state counts were 11/21/46/11/2/0/2 across patients/observations/clinical events/alerts/handovers/system settings/uploaded signals, totaling 93 rows. Both passed integrity and foreign-key checks, and all rows matched logically. |

The arithmetic reconciliation is:

- Reseed baseline: 10 patients / 20 observations / 40 clinical events / 10 alerts / 1 handover / 1 uploaded signal.
- Additional audit patient workflow: +1 patient / +1 observation / +6 clinical events / +1 alert / +1 handover / +1 uploaded signal.
- Final incident state: 11 / 21 / 46 / 11 / 2 / 2, plus zero system settings.

This fully reconciles the reported before/after counts. The figure 91 mentioned in the incident review was not supported by the verified per-table arithmetic; 93 is the verified total in the later database review.

## Known audit-created records

### Explicitly audit-created patient and clinical records

Read-only source-db inspection identified:

- Patient: `MS-PH1-AUDIT-001`
- Patient ID: `ecb9be8a-5e95-4c7f-bf69-83d5b6cbf246`
- Bed: `AUDIT-01`
- Observation ID: `2f19f222-d0fc-424c-b72d-88681a2778d1`
- Recorded values: FHR 96 bpm, maternal pulse 82 bpm, BP 118/76 mmHg, temperature 36.8 C, contractions 4/10 min, dilation 5.0 cm
- Alert ID: `944eb7ef-97ec-438f-a4e3-9f5f4282804b`, status `resolved`, category `critical_review`, severity `critical`
- Handover ID: `e0865acb-8564-48c0-9f9e-d17c353a1e99`, status `draft`, staff `audit-outgoing` to `audit-incoming`
- Six clinical events associated with the audit patient:
  1. admission;
  2. observation;
  3. alert triggered;
  4. alert acknowledged;
  5. alert resolved;
  6. signal uploaded.


### Explicitly audit-created uploaded file

- Database original filename: `phase1-audit.svg`
- Stored filename: `bfce7b64-c9ce-4eeb-b3d2-d400eb9527a0.svg`
- Location: `backend/uploads/signals/bfce7b64-c9ce-4eeb-b3d2-d400eb9527a0.svg`
- Size: 67 bytes
- Extraction status: `pending_algorithm`
- SHA-256 and logical backup copy should be independently verified from the existing backup report before any action.

The preservation backup contains this file in `C:\Users\samik\Downloads\MaternaSense_Incident_Backups\20261207_230057\signals\bfce7b64-c9ce-4eeb-b3d2-d400eb9527a0.svg`.

### Reseed-affected records

Because the reset call deletes and recreates the seed tables, all following rows are reseed-affected/recreated, but they cannot be distinguished as exact copies of original pre-incident rows without a pre-incident snapshot:

- Ten `MS-SYN-001` through `MS-SYN-010` patient rows;
- The 20 observation rows from the reseed operation;
- The clinical events recreated by reseeding;
- The 10 reseeded alerts;
- The reseeded handover;
- The synthetic CTG signal `seed-synthetic-ctg-001.svg` associated with `MS-SYN-001`.

The original five or more signal files in the directory after reseeding should not be relabeled as audit-created solely by this incident; the backup report established that one extra 67-byte file and its DB row correspond to the audit upload, while the seed and prior signal files correspond to earlier or reseeded state.

## Valid and invalid verification results

### Valid evidence

- **Backend pytest command/result:** the report's isolated run recorded 8 passed, 0 failed, 1 warning, exit code 0. The test fixture used disposable SQLite and upload paths. This remains valid as a historical isolated test run.
- **Source-level test inventory:** the current test file contains named isolation and API tests, but the Master Prompt Final Verification Report correctly says the current 13-function count is not evidence that 13 passed in the Phase 1 8-pass run.
- **Frontend production build:** the isolated-copy build passed and TypeScript/Vite completed. The large bundle-size warning is valid. A successful build is not browser verification.
- **Static frontend inspection:** the eight routes and component/API-call inventory are valid source evidence.
- **Browser root render:** the integrated browser actually loaded the MaternaSense root page and showed application navigation and overview content. It is valid only for that observation and only the root view.
- **Database integrity and preservation verification:** the later incident review verified source/backup read-only integrity, no foreign-key violations, logical schema/row equality, and matching incident-state counts. It did not prove pre-incident equivalence.

### Invalid or unacceptably weakened evidence

- **Live API isolation:** invalid as an isolated verification pass because both ports were occupied and a pre-existing backend was used before its database target was confirmed.
- **Dashboard and patient-count claims:** HTTP responses are observable facts, but they cannot establish behavior for a specifically disposable database or a known seed baseline.
- **Patient creation, observation submission, validation rejection, alert lifecycle, handover generation, and signal upload:** individual responses were observed, but not against a confirmed disposable database; these flows are not a valid isolated Phase 1 pass.
- **CTG read-back/persistence assertion:** invalid as a valid persistence proof because the report itself identifies the signal-list assertion as self-referential.
- **Browser walkthrough of all eight pages:** not performed. The incident report's page route checklist remains unverified. It must not be treated as browser evidence.
- **Pre-incident recovery or logical preservation:** invalid to claim. Counts alone do not prove original records survived or can be reconstructed.
- **Single overall Phase 1 pass:** should remain NOT COMPLETE until isolated API, browser, and browser/offline evidence are repeated.

## Report reconciliation and contradictions

### No material contradiction found

- `PHASE1_AUDIT_REPORT.md`, `KNOWN_LIMITATIONS.md`, and `DATABASE_INCIDENT_REVIEW.md` agree that the database is incident-affected and the original baseline is unresolved.
- They agree that the preservation backup is not a recovery baseline.
- They agree that no cleanup or restoration was authorized or performed.
- They agree that 8 isolated pytest passes and the production build were valid, while browser/API closure remains incomplete.
- The later incident review's 93-row arithmetic supersedes the earlier unsupported 91-row reference.

### Ambiguities or evidence gaps, not true source contradictions

- The final master-verification report notes a current test inventory of 13 named test functions versus the historical 8-pass audit count. The report preserves 8 as the defensible recorded run and labels 13-versus-8 as requiring reconciliation. It does not claim 13 passed.
- The incident report initially says the audit probe "added an audit patient and signal". This is accurate for the explicit `MS-PH1-AUDIT-001` and upload row, but it does not mean only those rows changed: `/settings/reseed-demo` deleted and recreated the seed tables.
- The database review says the historical backend database identity remains unconfirmed even though the currently inspected database resolved to the project default path. This is consistent with the audit report's pre-service database-identity gap.
- The source and backup database SHA-256 values differ, as expected for SQLite backup API output. The incident report states logical equality and should be read as logical equivalence, not byte identity.

## Evidence still needed

1. A verified pre-incident database copy or an independently preserved backup with a timestamp before 2026-12-07 14:24 UTC.
2. Pre-incident list of patient identifiers and individual row fingerprints or exported synthetic-only values for all 10 original seed patients.
3. Pre-incident signal file inventory and hashes, and the original SQLite database hash.
4. The historical backend process's effective `DATABASE_URL`, working directory, environment overrides, and bound port identity at the time of the incident.
5. The exact API request/response log or shell transcript for `/settings/reseed-demo`, patient creation, observation submission, rejection, alert, handover, and signal upload.
6. Independent verification of the preservation backup after the incident report, including database hash, table counts, row equality, and each signal file hash.
7. A timestamped copy of the project database and signal directory from immediately before the API call, if retained in filesystem snapshots or another backup system.
8. SQLite WAL or journal files and filesystem volume-shadow/snapshot data, if available and legally appropriate to inspect. These may show whether pre-incident pages or upload state remain recoverable.
9. A reconciliation of the current 13 test functions against the historical 8-pass pytest collection, based on an archived pytest report or CI log rather than source inventory alone.
10. A documented owner decision on preservation-only, archival cleanup, or attempted pre-incident recovery. Recovery is not established as possible until evidence 1 or 7 is available.

## Safe recovery and isolated-verification plan

### A. Preserve without changing incident state

1. Keep the project database and signal directory untouched.
2. Keep the existing preservation backup outside the project untouched and treat it as an incident-snapshot copy.
3. Record independent read-only hashes of the source database and every source signal file, and compare them to the existing backup and incident report.
4. Do not execute `seed.py`, `/settings/reseed-demo`, record deletion, restore, or database replacement without explicit owner approval.

### B. Establish whether a pre-incident baseline exists

1. Search only for existing backups, snapshots, volume histories, database copies, and archived signal directories. Do not overwrite candidates.
2. Verify any candidate from its own independent timestamp and hash before comparing it to the incident state.
3. Compare candidate databases read-only using schema, per-table counts, stable synthetic identifiers, row content, and foreign-key relationships.
4. If no pre-incident candidate is found and no SQLite/WAL recovery evidence exists, state that original baseline recovery is unresolved rather than claiming success.

### C. Prepare isolated verification infrastructure

1. Allocate a unique disposable directory outside the project and backup locations.
2. Configure an absolute file-backed SQLite `DATABASE_URL` inside that disposable directory.
3. Configure an absolute `UPLOAD_DIR` inside the same disposable root and outside the project database/upload paths and preservation backup.
4. Preflight fail-closed checks for database and upload overlap; reject project, backup, or preservation paths.
5. Start both services only after the ports and environment are confirmed, with the backend process recording its effective database path and upload directory.
6. Re-run pytest, the production build, API workflow, and browser checks only after isolation is verified and the project database is not writable by the test process.

### D. API and browser acceptance sequence

1. Seed and verify only the disposable database.
2. Verify health and dashboard after seeding.
3. Create a synthetic patient and verify read-back.
4. Submit a valid observation and reject an impossible observation.
5. Verify no rejected observation persists.
6. Create, acknowledge, resolve, and read back an alert.
7. Generate and complete a handover.
8. Upload a harmless test image and verify the pending-algorithm status and independent read-back.
9. Walk all eight pages against that isolated environment, using only disposable synthetic data.
10. Record exact commands, exit codes, process environment, database path, upload path, screenshots, logs, and pass/fail counts.

### E. Disposition decision

The owner must decide whether to:

- preserve the incident-affected database and signals as an archival forensic copy;
- attempt pre-incident recovery only if independent evidence exists;
- retain a known-current incident state for future isolated work;
- or approve targeted cleanup after an approved backup and rollback plan.

No one of these options should be initiated until the owner decision and recovery evidence are available.

## Final status

- **Incident established:** confirmed.
- **Preservation backup:** documented and logically verified against the incident-affected source.
- **Original pre-incident database recovery:** unresolved and not established.
- **Backend isolated test run:** valid historical evidence.
- **Frontend build:** valid historical evidence.
- **Pre-existing-service API workflow:** invalid as isolated verification.
- **Browser full-page walkthrough:** not performed.
- **Phase 1 overall status:** NOT COMPLETE until isolated API and browser checks are genuinely repeated.
