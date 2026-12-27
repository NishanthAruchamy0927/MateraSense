# Stage55A — Browser Evidence

## Run

The final successful run used real Playwright Chromium against the built application, with a new browser context, disposable synthetic SQLite database, and isolated upload directory. It passed **63/63 checks** with exit code **0**. Database fingerprint was zero before and after. The full command and runtime/database integrity results are in [Stage55A test report](./STAGE55A_TEST_REPORT.md).

Screenshots are actual captures from the running app and synthetic release/demo data. They do not use an existing browser profile or its IndexedDB.

## Selected screenshots

### Observation capture and review

![Desktop observation-entry form](./stage55a_evidence/screenshots-evidence/02_labour_care_guide.png)

![Mobile observation-entry form at 390 by 844](./stage55a_evidence/screenshots-evidence/14_mobile_observation.png)

### Append-only correction and offline queue

![Correction review showing preserved original and appended values](./stage55a_evidence/screenshots-evidence/08a_correction_review.png)

![Correction queued locally with original observation unchanged](./stage55a_evidence/screenshots-evidence/08b_correction_queued.png)

![Offline queue persisted across reload](./stage55a_evidence/screenshots-evidence/10_offline_queue.png)

### Reconciliation and review

![Server-side warning review before explicit resend](./stage55a_evidence/screenshots-evidence/11a_review_warning.png)

![Synchronized synthetic records](./stage55a_evidence/screenshots-evidence/11_synced.png)

![Conflict remains visible for review](./stage55a_evidence/screenshots-evidence/12_conflict.png)

## Verified user flows

- Desktop observation entry at 1440×900 and mobile entry at 390×844, without horizontal page overflow.
- Review before online save; API response, request timestamp/fields, and disposable SQLite row match.
- Offline capture and correction, local history overlay, page reload, pending queue persistence, reconnect, idempotent synchronization, and correction-to-original linkage.
- The original observation remained FHR 96 while the linked synthetic correction stored FHR 97 with its correction reason.
- Two observations carrying data-quality warnings were retained for review; E2E accepted and resent them explicitly rather than silently persisting them.
- Alert acknowledgment/resolution, conflict visibility, follow-up task, handover receipt/history, synthetic export, and existing research-only UI remained functional in the broader workflow.
- No browser console errors were reported by the successful run. Expected HTTP responses were limited to duplicate-patient rejection and unsupported upload rejection; expected disconnects occurred only in intentional offline phases.

## Complete screenshot index

All 22 captures from the final passing run are in `stage55a_evidence/screenshots-evidence/`:

`01_ctg_research_desktop.png`, `01_ctg_research_mobile.png`, `01_overview_online.png`, `02_labour_care_guide.png`, `03_research_panel.png`, `04_alert_detail.png`, `04b_follow_up_tasks.png`, `05_handover.png`, `05b_handover_mobile.png`, `06_signal.png`, `07_offline_overview.png`, `07_upload_rejected.png`, `08_offline_queued.png`, `08a_correction_review.png`, `08b_correction_queued.png`, `09_offline_handover.png`, `10_offline_queue.png`, `11_synced.png`, `11a_review_warning.png`, `12_conflict.png`, `13_settings.png`, and `14_mobile_observation.png`.

## Limits

This evidence establishes behavior only for the synthetic demonstration configuration. It is not clinical validation, a usability study, production identity assurance, or evidence that the rule-based alerts are clinically safe.
