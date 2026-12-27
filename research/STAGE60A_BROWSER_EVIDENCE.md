# Stage60A — Browser Evidence

## Result

Fresh real Chromium verification passed **82/82 checks** (exit code 0) using synthetic data, a disposable SQLite database, isolated uploads, and a fresh Playwright browser context.

- Run log: [chromium-e2e.txt](./stage60a_evidence/run-60a-resume-3/chromium-e2e.txt)
- Screenshot directory: [run-60a-resume-3 screenshots](./stage60a_evidence/run-60a-resume-3/screenshots/)
- Disposable database: `stage60a_evidence/run-60a-resume-3/runtime/e2e_demo.db`
- Disposable upload directory: `stage60a_evidence/run-60a-resume-3/runtime/uploads/`

## Stage60A assertions

| Behavior | Result |
|---|---|
| API success response privacy headers | Pass |
| API 404 response privacy headers | Pass |
| Missing-observation filter and explicit empty state | Pass |
| Overdue filter and explicit empty state | Pass |
| Search combined with reset/all filter | Pass |
| No-result search empty state | Pass |
| Deterministic ranking across identical reload data | Pass |
| Dashboard labels in English, Hindi, and Gujarati; no tested untranslated keys | Pass |
| Mobile dashboard/filter layout with no horizontal page overflow | Pass |

The API's generic 500 response and header contract was covered by the previously completed focused backend security suite (27 tests), rather than by intentionally crashing the browser-run API.

## Journey and runtime signals

The same browser run exercised the broader isolated workflow: synthetic patient navigation, observation entry and correction, alert acknowledgement, follow-up task ownership, handover creation and receipt, historical handover/snapshot checks, offline capture and synchronization, conflict visibility, and CTG research-only labeling. The test output reports no browser console errors and no unexpected failed requests. Expected negative API interactions are part of the workflow.

`INCIDENT_FINGERPRINT_BEFORE=0`; `INCIDENT_FINGERPRINT_AFTER=0`. Only the run's disposable database and upload location were used.

## Screenshot index

- Dashboard desktop: [01_overview_online.png](./stage60a_evidence/run-60a-resume-3/screenshots/01_overview_online.png)
- Missing filter: [stage60_missing_filter.png](./stage60a_evidence/run-60a-resume-3/screenshots/stage60_missing_filter.png)
- Overdue filter: [stage60_overdue_filter.png](./stage60a_evidence/run-60a-resume-3/screenshots/stage60_overdue_filter.png)
- Mobile dashboard: [stage60_mobile_dashboard.png](./stage60a_evidence/run-60a-resume-3/screenshots/stage60_mobile_dashboard.png)
- Reconciled dashboard: [11b_dashboard_reconciled.png](./stage60a_evidence/run-60a-resume-3/screenshots/11b_dashboard_reconciled.png)
- Mobile reconciled dashboard: [11c_dashboard_mobile.png](./stage60a_evidence/run-60a-resume-3/screenshots/11c_dashboard_mobile.png)
- CTG research-only desktop: [01_ctg_research_desktop.png](./stage60a_evidence/run-60a-resume-3/screenshots/01_ctg_research_desktop.png)
- CTG research-only mobile: [01_ctg_research_mobile.png](./stage60a_evidence/run-60a-resume-3/screenshots/01_ctg_research_mobile.png)

The successful run contains 27 screenshots total. Earlier failed-run logs and screenshots are retained under their original unique run directories; see [the test report](./STAGE60A_TEST_REPORT.md) for what each failure established and how it was resolved.

## Limitations

This is browser evidence for the controlled synthetic prototype, not proof of clinical safety, user acceptance, clinical validity, PWA behavior on every device/browser, or production security. Dashboard translations were checked for the exercised labels only and have not received clinical terminology review.
