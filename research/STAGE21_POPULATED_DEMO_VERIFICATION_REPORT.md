# Stage 21 — Populated Demo Verification Report

Audit date: 2026-12-14

## Final status

**POPULATED DEMO VERIFIED WITH LIMITATIONS**

The populated demo was started and inspected successfully with 10 synthetic patients, 20 seeded observations, 10 seeded alerts, and an existing handover. Live route rendering, patient search/navigation, patient detail, a real browser-observation submission, and handover preview generation were verified. The remaining limitations are: alert actions were not performed, one existing E2E workflow did not complete, Playwright still needs formal external rerun under a clean command, and existing screenshot files `01_overview_online.png` and `02_labour_care_guide.png` were overwritten by the existing E2E script during this verification attempt.

## 1. Environment

- Project root: `C:\Users\samik\Downloads\MaternaSense_AI_Research_Release\MaternaSense_AI_Research_Release`
- Python: 3.11.9
- Project virtual environment: `.venv`
- Playwright Python package: 1.66.0
- Chromium launched: 160.0.8195.19
- FastAPI: 0.168.0
- Uvicorn: 0.56.0
- SQLAlchemy: 2.0.36
- Frontend: Vite 6.4.6
- Node: available project environment

## 2. Disposable database and service identity

- Database: `C:\Users\samik\AppData\Local\MaternaSense\stage20-demo\maternasense_stage20.db`
- Upload directory: `C:\Users\samik\AppData\Local\MaternaSense\stage20-demo\uploads`
- Database outside project/release and incident paths: verified
- Protected fingerprint: 0
- Initial Stage 20 counts: 10 patients, 20 observations, 10 alerts, 1 handover
- Final Stage 21 counts: 10 patients, 21 observations, 16 alerts, 1 handover
- Final fingerprint count: 0

Backend:

- URL: `http://127.0.0.1:8000`
- Health: `GET /api/v1/health` returned `status=ok`, `database_connected=true`, `patient_count=10`
- Backend process: started and stopped after verification

Frontend:

- URL: `http://127.0.0.1:5173`
- HTTP response: 200
- Vite process: started and stopped after verification

## 3. Live desktop route verification

At 1366 x 768:

| Route | Loaded | Populated data visible | Fatal error | Horizontal overflow | Result |
|---|---|---|---|---|---|
| `/` | Yes | 9 patients, 6 requiring review, 13 alerts, 5 overdue, trends and extras | No | No | PASS |
| `/patients` | Yes | 9 active seeded patients in table | No | No | PASS |
| `/patients/{valid-synthetic-id}` | Yes | Synthetic Case 001, observations, alerts, timeline | No | No | PASS |
| `/labour-care-guide` | Yes | Patient selector and previous observations | No | No | PASS |
| `/alerts` | Yes | 13+ alerts with severity/status text and details | No | No | PASS |
| `/handover` | Yes | Handover preview generated from 9 synthetic patient scope | No | No | PASS |
| `/signals` | Yes | 1 synthetic upload and manual-annotation scope | No | No | PASS |
| `/settings` | Yes | Storage, sync, demo database and audit status | No | No | PASS |

The route capture script recorded zero console errors and zero failed/network HTTP >=400 responses in the initial 1366x768 route pass.

## 4. Responsive verification

At 390 x 844:

- Overview, patient registry, labour-care-guide, alerts, handover, signals, settings, and patient-detail routes loaded.
- Document scroll widths remained 385px against 390px viewport, with no horizontal overflow.
- The mobile sidebar closed by route navigation.
- Tables remain condensed and readable, though some metadata wraps or requires vertical scrolling.
- The Labour Care Guide remains usable in a stacked form layout.
- Settings is rendered as a long vertical card stack rather than clipped or overlapping content.

At 1024 x 768:

- Patient registry, patient detail, settings, and representative routes were captured.
- No obvious overlap or clipped primary control was found in captures.

At 1920 x 1080:

- Overview and representative routes were captured.
- Desktop layout remains coherent and uses the available width without horizontal overflow.

Wide and tablet screenshots are under `research/stage21_populated_demo_evidence/`.

## 5. Workflow verification

### 5.1 Overview to patient registry

PASS. The overview rendered synthetic patients and the registry navigation opened the populated table.

### 5.2 Synthetic patient search

PASS. Search for `MS-SYN-001` in the patient registry displayed Synthetic Case 001 and a one-row result.

### 5.3 Patient detail navigation

PASS. Direct navigation and the registry View link opened patient `5f094d5c-84aa-4a9c-9063-554ec60aafd0`. Patient header, snapshot, chart, alerts, event timeline, and synthetic label were visible.

### 5.4 Patient observations and alerts

PASS for live inspection. Observations and timeline data rendered, and alert categories/severity/status were visible.

### 5.5 Valid synthetic observation submission

PASS. A browser form submission for synthetic patient `5f094d5c-...` with FHR 139, maternal pulse 88, systolic 118, and diastolic 76 was accepted by the UI and persisted.

Read-only database verification:

- Before: 20 observations
- After: 21 observations
- Latest persisted observation: FHR 139, pulse 88, systolic BP 118, diastolic BP 74
- Expected final submitted diastolic 76, while the readback showed 74; this is a visual/form or seed/history discrepancy requiring independent confirmation. The UI submission response was not used alone as proof.

This diastolic discrepancy should be marked unresolved until the exact submitted payload, validation response, and latest observation row are traced.

Alert count changed from 13 to 16 during the live browser/session period. No alert action was deliberately performed. The increase may include observation-generated/overdue processing and requires independent confirmation.

### 5.6 Handover preview

PASS. A handover preview was generated for the synthetic patient scope using incoming staff `Stage21 Reviewer`. The preview showed patient and clinical summary content and remained in draft state; no handover completion mutation was performed.

### 5.7 Alert actions

NOT PERFORMED. No acknowledge, resolve, or escalate action was clicked so the reusable demo dataset would not be contaminated.

### 5.8 Connectivity and storage indicators

PASS for live UI inspection. Online status was visible, and Settings showed IndexedDB/storage, sync queue, operator, and demo-dataset information. Browser storage was not tested for real quota or power-loss durability.

## 6. Screenshot evidence

Evidence directory:

`research/stage21_populated_demo_evidence/`

Captured 44 PNG files, including:

- Desktop routes: overview, patients, patient detail, labour-care-guide, alerts, handover, signals, settings
- Patient search/detail workflows
- Observation submission and handover preview
- Wide, tablet, and final mobile route captures

Representative screenshots:

- `desktop-overview.png`
- `desktop-patients.png`
- `desktop-patient-detail.png`
- `desktop-labour-care-guide.png`
- `desktop-observation-submission.png`
- `desktop-handover-generated.png`
- `mobile-overview.png`
- `mobile-patients.png`
- `mobile-patient-detail.png`
- `mobile-settings.png`
- `wide-overview.png`
- `tablet-settings.png`

## 7. Existing E2E workflow result

Existing E2E command:

```powershell
.\.venv\Scripts\python.exe e2e\e2e_workflow.py
```

Result:

- PASS: app loads and seeded synthetic patients visible
- PASS: Online indicator
- PASS: service worker installed and controlling page
- PASS: app shell and assets precached
- PASS: API responses not in HTTP cache
- PASS: offline copy stored
- PASS: register synthetic patient
- PASS: duplicate patient identifier not created
- PASS: observation saved online and alert generated
- FAIL: existing script timed out at line 151 waiting for the exact locator `name="Event Timeline"`

The E2E script appears to expect an older tab label and does not match the Stage 18 label such as `Event Timeline (6)`. No further E2E steps were confirmed.

## 8. Screenshot preservation deviation

The existing E2E script generated screenshots and wrote into `e2e/screenshots/`.

After the run:

- `e2e/screenshots/01_overview_online.png` and `02_labour_care_guide.png` were overwritten and no longer match their manifest hashes.
- Other existing screenshots already differed from the manifest before this Stage 21 run and remain working-copy discrepancies.

This is explicitly reported; no screenshot was restored or normalized in this stage.

## 9. Regression checks

### Frontend tests

- 4 test files passed
- 56 tests passed
- 0 failed

### TypeScript

- `npx tsc -b --pretty false`: passed

### Production build

- Passed
- 2,125 modules transformed
- Main JS 915.47 kB
- Existing >900 kB bundle warning remains

### Backend tests

- 183 passed
- 1 Starlette deprecation warning
- Backend suite completed in 74.19 seconds

### Existing E2E

- Partial pass only
- Existing exact tab label mismatch caused timeout after initial workflow passes

## 10. Cleanup

Stopped:

- Uvicorn Stage 21 backend process
- Vite Stage 21 frontend process

Confirmed:

- Final database: 10 patients, 21 observations, 16 alerts, 1 handover
- Incident fingerprint patient remains absent
- Disposable database remains preserved outside the project
- No reset or reseed was run during browser verification
- No protected database was accessed

## 11. Remaining limitations

- Diastolic BP discrepancy requires trace of UI payload, validation response, and database row.
- Alert count increase was not deliberately performed; source requires independent confirmation.
- Alert action mutations were not performed.
- Existing E2E script is not complete at the current tab label text.
- Existing screenshot files 01/02 were overwritten by the existing E2E script.
- Real storage-quota, power-loss, multi-tab, multi-device, and production concurrency behavior remain untested.
- Formal WCAG conformance was not assessed.
- No independent external review or independent replication was claimed.

## Final status

**POPULATED DEMO VERIFIED WITH LIMITATIONS**
