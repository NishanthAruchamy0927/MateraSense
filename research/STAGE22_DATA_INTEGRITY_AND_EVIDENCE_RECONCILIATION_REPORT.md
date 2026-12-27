# Stage 22 — Data Integrity and Evidence Reconciliation Report

## 1. Scope and preservation

Audit date: 2026-12-14

This stage used read-only database queries, source inspection, a byte-for-byte database backup, and existing screenshot evidence. It did not reset, reseed, migrate, or modify the Stage 20 database. It did not modify application source, tests, experiment scripts, existing reports, screenshots, manifests, the release ZIP, or Git state. It did not rerun the mutating E2E workflow.

## 2. Database identity and backup

- Project root: `C:\Users\samik\Downloads\MaternaSense_AI_Research_Release\MaternaSense_AI_Research_Release`
- Stage 20 source database: `C:\Users\samik\AppData\Local\MaternaSense\stage20-demo\maternasense_stage20.db`
- Backup directory: `C:\Users\samik\AppData\Local\MaternaSense\stage22-audit`
- Backup file: `C:\Users\samik\AppData\Local\MaternaSense\stage22-audit\maternasense_stage20_before_stage22.db`
- Source size: 4096 bytes
- Backup size: 4096 bytes
- Source SHA-256: `E3BA06536F7DBBA337DEE3C1C5F01B43660CE276ABB54C5CEE2D5DEFC5B970AA`
- Backup SHA-256: `E3BA06536F7DBBA337DEE3C1C5F01B43660CE276ABB54C5CEE2D5DEFC5B970AA`
- Hash match: true

Current counts, after Stage 21 and no Stage 22 mutation:

- Patients: 10
- Observations: 21
- Alerts: 16
- Handovers: 1
- Incident fingerprint patient: 0

## 3. Before/after database counts

| Table | Stage 20 baseline | After Stage 21 / before Stage 22 | Stage 22 mutation |
|---|---:|---:|---:|
| Patients | 10 | 10 | 0 |
| Observations | 20 | 21 | 0 during Stage 22 |
| Alerts | 10 | 16 | 0 during Stage 22 |
| Handovers | 1 | 1 | 0 during Stage 22 |
| Incident fingerprint | 0 | 0 | 0 |

## 4. Observation discrepancy investigation

### 4.1 Browser and frontend binding

The Labour Care Guide constructs `diastolic_bp` directly from the `dbp` state:

- `frontend/src/pages/LabourCareGuide.tsx:111-116`: `diastolic_bp: dbp !== '' ? Number(dbp) : null`.
- The submitted form value is bound to the diastolic BP input.
- The frontend submits the same payload object to `api.submitObservationOrQueue`.
- No frontend transformation between the form state and the `diastolic_bp` payload field was found.

### 4.2 API and backend schema

- `backend/app/schemas/schemas.py:96` declares `diastolic_bp: Optional[int]`.
- `backend/app/api/routers.py:493-495` passes `payload.diastolic_bp` to `record_observation`.
- `backend/app/services/observation_service.py:44-47` assigns `payload.diastolic_bp` directly to `Observation.diastolic_bp`.
- The model declares `diastolic_bp` as an SQLAlchemy integer column.

No backend normalization or substitution of diastolic BP was found.

### 4.3 Persisted latest row

The latest matching browser-submission row is:

- Observation ID: `47acd986-b1f8-4337-8dff-24fbb2e86209`
- Patient: `5f094d5c-84aa-4a9c-9063-554ec60aafd0`
- Recorded at: `2026-12-14 07:00:00.000000`
- Created at: `2026-12-14 07:00:03.932954`
- FHR: 139
- Maternal pulse: 88
- Systolic BP: 118
- Diastolic BP: 76
- Synthetic: true

### 4.4 Stage 21 discrepancy classification

**ROOT CAUSE IDENTIFIED**

The Stage 21 report's statement that the persisted diastolic value was 74 was incorrect. The retained database row stores 76. The original browser Network request payload is not present in the retained Stage 21 evidence, so it cannot independently prove which input value was in the browser request. Nevertheless, the persisted value is not evidence of a frontend/backend transformation bug; the direct source binding and direct schema/model assignment support a correctly preserved 76 value.

The remaining unresolved item is only the provenance of the Stage 21 screenshot/report statement, not a demonstrated database transformation from 76 to 74.

## 5. Alert-count reconciliation

### 5.1 Aggregate counts

- Stage 20 seeded alert count: 10
- Total Stage 21 database alerts: 16
- Active: 15
- Resolved: 1
- Later-than-baseline rows: 6
- Later rows include 3 generated as the overdue sweep progressed and 1 resolved overdue row tied to the submitted observation after 07:00.

### 5.2 Seeded baseline alert rows

The 10 seeded rows at approximately 06:41:16 include:

- Patient `MS-SYN-001`: FHR critical and meconium urgent alert.
- Patient `MS-SYN-002`: BP critical alert.
- Patient `MS-SYN-004`: FHR, pulse, temperature, and contraction alerts.
- Patient `MS-SYN-005`: labour progression concern.
- Observation overdue alerts for patients 003 and 008.

### 5.3 Later alert rows

- At 07:00:18, a new observation-overdue alert was added for patient `d7aad55a-ccaf-434c-a636-9d202c380095`.
- At 07:02:17, a new observation-overdue alert was added for patient `dbd14c46-c125-4d90-be69-bd14c46`.
- A prior overdue alert for `MS-SYN-001` was resolved automatically at 07:00:03 after the new observation was committed.
- One existing overdue sweep category remained and created two additional overdue rows beyond the Stage 20 baseline.

### 5.4 Mechanism

The evidence supports background overdue processing and the submitted observation response, with no deliberate alert action in Stage 21:

- 10 baseline seeded alerts.
- 4 later overdue/overdue-resolution effects can be explained by time-dependent sweep behavior and the new observation.
- 2 additional later overdue rows were created after the observation submission window.
- The resolved `MS-SYN-001` overdue alert is consistent with the new observation satisfying the overdue state.

Therefore, at least six of the additional database rows are reconciled: four are explicit overdue rows/resolution in the row timestamps, and two are later overdue rows.

### 5.5 Dashboard versus alert route counts

The Stage 21 overview reported 13 active alerts while the database has 16 total alerts and 15 active. The count difference is likely filter/aggregation/display scope, but this phase did not preserve the exact dashboard API payload or route timestamp. It is not sufficient to claim complete aggregation reconciliation.

### 5.6 Duplicate/stale alert assessment

No duplicate identical alert ID exists; each row has a distinct UUID and type/timestamp combination. Stale overdue alerts can remain active until the overdue sweep resolves them after a new observation. The resolved patient-001 overdue row demonstrates that the system can resolve an earlier overdue alert.

Classification:

**PARTIALLY RECONCILED**

The 10-to-16 increase is consistent with seeded baseline 10, time-based overdue sweep creation, and a resolved overdue alert, but the exact dashboard/filter aggregation and the browser-generated alert after the observation should be independently captured in request/result evidence.

## 6. E2E locator investigation

The existing script line 151 uses:

- `page.get_by_role("button", name="Event Timeline").click()`

The current patient-detail markup provides:

- Tab label: `Event Timeline (${events.length})`
- Rendered by a `<button role="tab">`
- `aria-selected` is set to the selected tab.

If `events.length=6`, the accessible name is `Event Timeline (6)`, not exact `Event Timeline`. Playwright exact name matching does not match the dynamic label exactly.

Classification:

- UI: correct dynamic tab label and accessibility role.
- E2E: stale exact-locator implementation.
- Recommendation: use a prefix/regex locator or assert the `Event Timeline` text inside a tab and then `aria-selected` state.

No source or E2E test change was made in this stage.

## 7. Screenshot evidence audit

### 7.1 Original verified ZIP versions

The verified ZIP manifest recorded:

- `01_overview_online.png`: size 190246, SHA-256 `e19e42bef08e003e0dbc7861327dba82434cb23451e6375d19bc017e621e1ede`
- `02_labour_care_guide.png`: size 126102, SHA-256 `21743bc8452e160b8642dbae056663a02e577ee56d269ca093b1473773d8d8cc`

The corresponding ZIP entries match those manifest values.

### 7.2 Working-copy and Stage 21 E2E versions

At Stage 22 inspection:

- `01_overview_online.png` working copy: size 201822, SHA-256 `0B5AB933316FC1EEE9D77BEF55EFBF8B04F4D425D3666F4FBA639CFCD92A6926`
- `02_labour_care_guide.png` working copy: size 123933, SHA-256 `43532167EFB916C734A7E947E95B53EEF1535438BA1B9685FC9680396BE6BE59`

Both working-copy files differ from their verified ZIP/manifest versions after the existing E2E run.

Stage 21 also added 44 populated-demo screenshots under `research/stage21_populated_demo_evidence/`. These are distinct evidence captures and must not replace original screenshot files.

Classification:

- Original: known only from the ZIP/manifest versions.
- Current working copy: overwritten by the existing E2E script in this environment.
- Stage 21 captures: provenance-identifiable new evidence under the Stage 21 evidence directory.
- Provenance-uncertain original working-copy history: unknown before the Stage 21 E2E run.

No restore or normalization was performed.

## 8. Root cause confidence

| Issue | Classification | Confidence |
|---|---|---|
| Diastolic discrepancy | ROOT CAUSE IDENTIFIED for the database: latest persisted value is 76 | High; original browser Network payload unavailable |
| Alert count increase | PARTIALLY RECONCILED | High for row sources; medium for dashboard aggregation |
| E2E locator mismatch | UI correct / E2E stale dynamic-name locator | High |
| Screenshot overwrite | Working-copy screenshot provenance overwritten by E2E | Verified; original overwrite trigger visible in E2E script |

## 9. Recommended next actions

1. Preserve the Stage 22 backup as an immutable audit artifact.
2. Update the Stage 21 report's diastolic BP wording from 74 to 76 or add a clearly dated correction note.
3. Capture browser request payload and API response on one future synthetic observation submission, then correlate payload/response/database row.
4. Add an exact alert-generation trace for the new observation and the overdue sweep in a future non-mutating review run.
5. Update the E2E locator to match the dynamic `Event Timeline (n)` accessible name or use a role/name prefix; this is a test-only change for later approval.
6. Preserve the current overwritten screenshots and use verified ZIP copies plus Stage 21 new evidence for review.

## 10. Preservation confirmation

No application source, test, manifest, report, screenshot, experiment, release, database, or Git state was modified during Stage 22. The only file created was this report. The Stage 22 backup was created outside the project and verified byte-identical to the source database before investigation.

## 11. Status

**DISCREPANCIES PARTIALLY RECONCILED**