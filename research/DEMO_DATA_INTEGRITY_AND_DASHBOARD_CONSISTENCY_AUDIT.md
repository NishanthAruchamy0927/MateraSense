# MaternaSense — Demo Data Integrity and Dashboard Consistency Audit

## Scope and preservation

This audit inspected the currently running backend and the disposable demo database read-only. It did not modify, reseed, reset or migrate records. It did not change clinical thresholds or predictive claims.

## 1. Running database

- Listening backend: `http://127.0.0.1:8000`
- Health: `status=ok`, `database_connected=true`, `patient_count=10`
- System-info database: SQLite, `maternasense_demo.db`
- Default read-only observed path: `C:\Users\samik\Downloads\MaternaSense_AI_Research_Release\MaternaSense_AI_Research_Release\backend\data\demo\maternasense_demo.db`
- Database protection flag: `protected_incident_database=false`
- SQLite `quick_check`: `ok`
- Foreign-key violations: `0`

The database is the isolated synthetic demo database. No protected incident database was opened or modified.

## 2. Recorded data findings

### Record counts

- Patients: 10
- Active patients: 9
- Discharged patients: 1
- Observations: 20
- Alerts: 17
- Active unresolved alerts: 17
- Acknowledged alerts: 0
- Handovers: 1
- Follow-up tasks: 0
- Sync receipts: 0
- Uploaded synthetic signals: 1

### Observation timestamps

The active patients' latest observations are dated approximately 49–50 hours before the audit. Representative ages:

| Patient | Latest observation | Approximate age |
|---|---|---|
| MS-SYN-001 | 2026-12-14 17:06 UTC | 49.02 hours |
| MS-SYN-004 | 2026-12-14 17:02 UTC | 49.09 hours |
| MS-SYN-008 | 2026-12-14 15:58 UTC | 50.15 hours |

This is genuine stale synthetic seed data, not fabricated live clinical data. No observations or timestamps were modified during the audit or correction.

### Timezone handling

- Seed records are created with the application's UTC clock.
- SQLite stores the values without timezone text.
- The application normalizes SQLite-naive datetimes as UTC through `ensure_utc`.
- Offset-aware API values are converted to UTC.
- The observed 49-hour ages are consistent across the SQL database and dashboard API.
- No incorrect timezone conversion was found.

## 3. Overdue calculation

The overdue calculation is:

- Active-first and second-stage: 30 minutes.
- Latent and postpartum: 60 minutes.

The implementation uses latest observation time or admission time if no observation exists. It compares the elapsed minutes with `utc_now()` and includes only active patients for the dashboard.

For the current 49-hour-old observations, all 9 active patients correctly exceed the configured overdue interval. The dashboard therefore has:

- 9 overdue observations
- 9 patients in `critical` or `review`
- 0 stable active patients

The 9-patient “requires review” result is internally consistent with the stale data. It is not a category overlap bug.

## 4. Patient status categories

Patient status is mutually exclusive:

- `critical`: a critical-severity alert or `critical_review` category exists
- `review`: another active/overdue/warning condition exists
- `stable`: no active alert, overdue condition or warning

Counts found live:

- Critical: 2 patients
- Review: 7 patients
- Stable: 0 patients
- Requires review (critical + review): 9 patients

No patient belongs to more than one category.

## 5. Alert scopes

Three different scopes were previously easy to confuse:

| Scope | Current live count | Meaning |
|---|---:|---|
| Current unresolved alerts | 17 | Status is active or acknowledged and not resolved |
| Unacknowledged alerts | 17 | All unresolved alerts are currently active |
| Critical severity alerts | 2 | `severity=critical` among unresolved alerts |
| Critical patient categories | 2 | Patients whose computed category is critical |

The previous dashboard card used a critical-patient count but labeled it as “Critical alerts.” This was a frontend scope/label defect and was corrected.

The latest handover's `summary_data.total_active_alerts` is 10. This is a snapshot count captured when the handover was created, not a current live dashboard count. The handover UI now labels it explicitly as a snapshot and shows the snapshot generation time.

## 6. Handover calculation

The handover service reads the alerts and observations present at generation time. It preserves the snapshot in `summary_data`.

The one observed handover was created at approximately 2026-12-14 17:20 UTC and preserved:

- 9 synthetic patients
- 2 overdue patients
- 10 active alerts at snapshot time

Those values are not replaced when the live dashboard later creates more overdue alerts or observations. The UI now distinguishes historical snapshot totals from live dashboard totals.

## 7. Synchronization status

“Last sync: No result” was not a server failure. It meant the browser had no `last_sync` record in IndexedDB.

The sync client returned an empty summary when the outbox was already clear, but it did not persist or dispatch that summary. As a result, the UI could not distinguish a clear queue with no recorded attempt from an absent synchronization record.

This was corrected by persisting and dispatching the clear-queue summary as a synchronization attempt. The UI now shows:

- A recorded timestamp after a clear-queue attempt
- “Queue clear” before metadata is recorded
- “No completed sync” when an outbox actually contains pending/review work with no recorded result

No synchronization operation was fabricated and no clinical record was synced or modified.

## Implemented verified corrections

### Backend

- `backend/app/services/dashboard_service.py`
  - Added `stable_patients` metric.
  - Added `critical_alerts` metric calculated from unresolved alerts with `severity=critical`.
  - Preserved existing patient, overdue and unresolved-alert counts.

### Frontend

- `frontend/src/pages/CommandDashboard.tsx`
  - Critical summary card now uses severity-based `critical_alerts`.
  - “Requires review” remains the union of critical and review patients.
  - Stable count now comes directly from the reconciled backend metric.
  - Alarm workload separates unresolved, unacknowledged, acknowledged and critical severity scopes.
  - Handover summary explicitly identifies snapshot counts and generation time.
  - Last-sync display no longer uses “No result” when the queue is clear.

- `frontend/src/components/SyncStatusPanel.tsx`
  - Added explicit clear-queue and missing-attempt messaging.

- `frontend/src/services/sync.ts`
  - Persists and dispatches an empty summary when the queue is clear.

- `frontend/src/types/index.ts`
  - Added `stable_patients` and `critical_alerts` dashboard metrics.

### Tests

- `backend/tests/test_api.py`
  - Added a dashboard reconciliation test with an outdated synthetic observation.
  - Verifies patient review union, critical patient count, stable count, overdue count and alert-scope relationship.

- `frontend/tests/offline.test.ts`
  - Added queue-clear synchronization metadata test.

## Verification results

- Backend API test file: **16 passed**, 1 existing deprecation warning.
- Alert and handover lifecycle tests: **17 passed**, 1 existing deprecation warning.
- Full frontend suite: **123 passed across 11 files**.
- Production build: **passed** with existing Zod/Rollup annotation and bundle-size warnings.
- Live API after restart: 9 active patients, 9 requiring review, 2 critical patients, 2 critical alerts, 17 unresolved alerts, 0 stable, 9 overdue.
- The live browser now shows:
  - 9 patients requiring review
  - 2 critical alerts
  - 17 unresolved alerts
  - 0 stable patients
  - Snapshot handover labeled as 10 alerts at snapshot time
  - Sync status using recorded attempt or queue-clear text instead of “No result”

## Remaining limitation

The synthetic demo database is genuinely stale relative to the current audit date. Refreshing it would be a reseed decision, not a correction. No refresh was performed.

A separate disposable demo database should be approved and prepared if the presentation is to show recent observations. It should be seeded only after the user approves the reset/reseed scope. No protected database or existing evidence will be used.
