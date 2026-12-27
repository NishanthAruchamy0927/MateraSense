# Stage51B Browser Workflow Evidence

## Run identity
- Run database: temporary `maternasense-stage51b-6f43a0ed-f5cd-4145-8ba5-3f3d2dad3b38/synthetic/e2e_demo.db`
- Temporary uploads: `maternasense-stage51b-6f43a0ed-f5cd-4145-8ba5-3f3d2dad3b38/synthetic/uploads`
- Browser evidence: `research/stage51b_demo_evidence/`
- Incident fingerprint before run: `0`

## Browser result
The complete Chromium run passed. Key PASS groups covered startup, desktop/mobile CTG isolation, patient and observation entry, alert provenance and actions, handover, uploads, offline navigation and persistence, reconnect reconciliation, conflict handling and export.

## Synthetic final counts
- Patients: 11
- Observations: 24
- Alerts: 13
- Handovers: 3
- Uploaded signals: 2

## Console/network result
- Console errors: none
- Uncaught page errors: none
- Unexpected application/network failures: none
- Expected negative HTTP responses: POST duplicate patient 409; unsupported upload 400
- Offline and navigation-aborted requests were expected browser conditions and were logged separately.

## Evidence inventory
The evidence directory contains 16 workflow screenshots plus `browser-run-output.txt`. Notable screenshots:
- `01_overview_online.png`
- `01_ctg_research_desktop.png` and `01_ctg_research_mobile.png`
- `02_labour_care_guide.png`
- `04_alert_detail.png`
- `05_handover.png`
- `07_offline_overview.png`
- `10_offline_queue.png`
- `11_synced.png`
- `12_conflict.png`
- `13_settings.png`
