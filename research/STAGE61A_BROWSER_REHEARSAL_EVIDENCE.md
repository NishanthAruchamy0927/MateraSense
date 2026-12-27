# Stage61A — Browser Rehearsal Evidence

## Result

Fresh real-Chromium rehearsal completed successfully:

- **82/82 checks passed**
- Exit code: **0**
- Browser console errors: `[]`
- Incident fingerprint before: `0`
- Incident fingerprint after: `0`
- No existing browser profile or IndexedDB was used
- Database and uploads were new and isolated under `research/stage61a_evidence/run-61a-rehearsal-1/`

Primary log: [chromium-e2e.txt](./stage61a_evidence/run-61a-rehearsal-1/chromium-e2e.txt)

## Database and integrity evidence

The rehearsal database is [e2e_demo.db](./stage61a_evidence/run-61a-rehearsal-1/runtime/e2e_demo.db).

Final synthetic database counts:

- Patients: 11, all synthetic
- Observations: 25
- Alerts: 14
- Follow-up tasks: 1
- Handovers: 3
- Uploaded signals: 2
- Clinical events: 64
- Sync receipts: 6
- Incident fingerprint patients: 0
- SQLite `quick_check`: `ok`
- Foreign-key violations: 0

The manual presenter preview database is [demo.db](./stage61a_evidence/manual-preview/runtime/demo.db). Its initial seed created 10 synthetic patients. Its `quick_check` was `ok`, foreign-key check was empty, and it contained 10 synthetic patients with no incident fingerprint patient.

## Demonstration step status

| Step | Browser evidence | Status |
|---|---|---|
| 1. Dashboard and prioritization | Dashboard screenshot and existing full workflow assertions | Passed |
| 2. Overdue/missing filters | `stage60_missing_filter.png`, `stage60_overdue_filter.png` | Passed |
| 3. Search/ranking/reset | Browser log Stage60A search, empty-state and deterministic-ranking checks | Passed |
| 4. English/Hindi/Gujarati | Dashboard label assertions and no untranslated tested keys | Passed |
| 5. Synthetic patient record | Patient navigation and observation workflow checks | Passed |
| 6. Enter observation with units | Mobile/desktop observation entry and data-quality checks | Passed |
| 7. Technical validation/review | Observation review/correction assertions | Passed |
| 8. Alert and explanation | Alert detail and acknowledgement checks | Passed |
| 9. Alert action/task tracking | Follow-up task screenshot and task lifecycle assertions | Passed |
| 10. Handover and receipt | Handover/confirmation/snapshot assertions | Passed |
| 11. Offline operation | Offline browser capture and queue assertions | Passed |
| 12. Synchronization after reconnect | Queue-drain and reconciled-dashboard assertions | Passed |
| 13. Conflict/history | Conflict and historical snapshot assertions | Passed |
| 14. CTG research-only labeling | CTG route desktop/mobile screenshots and explicit research-only text | Passed |
| 15. Prototype/synthetic limitations | Visible prototype notice and CTG separation | Passed |

The browser run also verified export, demo-initialisation safety, no uncaught page errors, and no unexpected HTTP/network failures. The HTTP error list contains expected negative test interactions: one patient duplicate (409) and one rejected signal upload (400).

## Screenshot inventory

All 27 screenshots are in [run-61a-rehearsal-1/screenshots](./stage61a_evidence/run-61a-rehearsal-1/screenshots/).

Key artifacts:

- [01_overview_online.png](./stage61a_evidence/run-61a-rehearsal-1/screenshots/01_overview_online.png)
- [stage60_missing_filter.png](./stage61a_evidence/run-61a-rehearsal-1/screenshots/stage60_missing_filter.png)
- [stage60_overdue_filter.png](./stage61a_evidence/run-61a-rehearsal-1/screenshots/stage60_overdue_filter.png)
- [stage60_mobile_dashboard.png](./stage61a_evidence/run-61a-rehearsal-1/screenshots/stage60_mobile_dashboard.png)
- [04_alert_detail.png](./stage61a_evidence/run-61a-rehearsal-1/screenshots/04_alert_detail.png)
- [04b_follow_up_tasks.png](./stage61a_evidence/run-61a-rehearsal-1/screenshots/04b_follow_up_tasks.png)
- [05_handover.png](./stage61a_evidence/run-61a-rehearsal-1/screenshots/05_handover.png)
- [08_offline_queued.png](./stage61a_evidence/run-61a-rehearsal-1/screenshots/08_offline_queued.png)
- [11b_dashboard_reconciled.png](./stage61a_evidence/run-61a-rehearsal-1/screenshots/11b_dashboard_reconciled.png)
- [11c_dashboard_mobile.png](./stage61a_evidence/run-61a-rehearsal-1/screenshots/11c_dashboard_mobile.png)
- [12_conflict.png](./stage61a_evidence/run-61a-rehearsal-1/screenshots/12_conflict.png)
- [01_ctg_research_desktop.png](./stage61a_evidence/run-61a-rehearsal-1/screenshots/01_ctg_research_desktop.png)
- [01_ctg_research_mobile.png](./stage61a_evidence/run-61a-rehearsal-1/screenshots/01_ctg_research_mobile.png)

## Manual startup evidence

The manual preview used a fresh isolated database and upload location. Backend `/api/v1/health` returned `status=ok`, `database_connected=true`, and `patient_count=10`. The frontend `/` returned HTTP 200 and loaded as “MaternaSense AI — Labour Monitoring Prototype.” The server was stopped with the Playwright/browser verification session complete, and port 18000 no longer responded.

Startup command: [startup-command.txt](./stage61a_evidence/manual-preview/startup-command.txt)

## Limitations

- Docker was unavailable; this SQLite/Playwright workflow does not require Docker.
- Browser evidence is synthetic and environment-specific.
- Hindi/Gujarati coverage is scoped to the dashboard and was not professionally/clinically reviewed.
- Offline evidence is browser-level synthetic behavior, not a real-device study.
- No clinical validation, real CTG data, hardware, hospital integration or production security certification was performed.
