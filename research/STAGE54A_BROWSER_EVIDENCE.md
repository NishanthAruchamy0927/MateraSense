# Stage54A — Browser Workflow Evidence

**Result:** Real Chromium end-to-end workflow passed **60/60 checks**, exit code `0`.

## Isolation

- E2E created a new temporary SQLite database and upload folder under Windows `%TEMP%`.
- The existing E2E harness seeded only that database and launched its own local FastAPI server on a free loopback port.
- Playwright used a fresh browser context; no existing browser profile or prior IndexedDB was reused.
- The first and final screenshot runs used new, empty Stage54A-specific folders. Prior-stage evidence was not overwritten.
- The harness reported `INCIDENT_FINGERPRINT_BEFORE=0` and `INCIDENT_FINGERPRINT_AFTER=0` for the synthetic run database. It did not open the protected incident database.

See [DEMO_ENVIRONMENT.md](./stage54a_demo_evidence/DEMO_ENVIRONMENT.md) for exact paths and configuration.

## Verified workflows

- Dashboard load, synthetic patient selection/registration, labour observation entry and persistence.
- Rule-based demonstration alert review and acknowledgment; linked follow-up task.
- Handover draft review with shift label, notes, outstanding action, patient snapshot, observation timestamp, alert acknowledgment, and task details.
- Incoming identity re-entry and receipt confirmation; stored receipt actor and timestamp; confirmed snapshot equals the reviewed snapshot.
- Reopen the confirmed historical handover from the history list; it remains read-only.
- Desktop at 1440×900 and mobile at 390×844, with no horizontal overflow in the handover review.
- Offline app-shell navigation and offline handover draft capture; queue sync preserves the handover as draft with no receipt identity/timestamp.
- Existing offline observation, alert conflict, export, and research-only CTG workflows remained operational.
- No uncaught browser console errors or unexpected HTTP failures. Expected `409` duplicate-patient and `400` invalid-upload responses were exercised as negative cases.

## Screenshots

The final accepted run is in [screenshots_final/](./stage54a_demo_evidence/screenshots_final/). The earlier successful 59-check run is retained separately in [screenshots/](./stage54a_demo_evidence/screenshots/) and was not overwritten.

| Evidence | Screenshot |
|---|---|
| Dashboard online | [01_overview_online.png](./stage54a_demo_evidence/screenshots_final/01_overview_online.png) |
| Labour observation entry | [02_labour_care_guide.png](./stage54a_demo_evidence/screenshots_final/02_labour_care_guide.png) |
| Rule-based research panel | [03_research_panel.png](./stage54a_demo_evidence/screenshots_final/03_research_panel.png) |
| Alert detail | [04_alert_detail.png](./stage54a_demo_evidence/screenshots_final/04_alert_detail.png) |
| Follow-up task | [04b_follow_up_tasks.png](./stage54a_demo_evidence/screenshots_final/04b_follow_up_tasks.png) |
| Handover review and confirmed receipt | [05_handover.png](./stage54a_demo_evidence/screenshots_final/05_handover.png) |
| Mobile handover review | [05b_handover_mobile.png](./stage54a_demo_evidence/screenshots_final/05b_handover_mobile.png) |
| Research-only CTG desktop | [01_ctg_research_desktop.png](./stage54a_demo_evidence/screenshots_final/01_ctg_research_desktop.png) |
| Research-only CTG mobile | [01_ctg_research_mobile.png](./stage54a_demo_evidence/screenshots_final/01_ctg_research_mobile.png) |
| Synthetic signal upload | [06_signal.png](./stage54a_demo_evidence/screenshots_final/06_signal.png) |
| Offline dashboard | [07_offline_overview.png](./stage54a_demo_evidence/screenshots_final/07_offline_overview.png) |
| Rejected upload | [07_upload_rejected.png](./stage54a_demo_evidence/screenshots_final/07_upload_rejected.png) |
| Offline queued observation | [08_offline_queued.png](./stage54a_demo_evidence/screenshots_final/08_offline_queued.png) |
| Offline handover draft | [09_offline_handover.png](./stage54a_demo_evidence/screenshots_final/09_offline_handover.png) |
| Offline queue | [10_offline_queue.png](./stage54a_demo_evidence/screenshots_final/10_offline_queue.png) |
| Sync review warning | [11a_review_warning.png](./stage54a_demo_evidence/screenshots_final/11a_review_warning.png) |
| Reconnected and synchronized | [11_synced.png](./stage54a_demo_evidence/screenshots_final/11_synced.png) |
| Conflict handling | [12_conflict.png](./stage54a_demo_evidence/screenshots_final/12_conflict.png) |
| Settings | [13_settings.png](./stage54a_demo_evidence/screenshots_final/13_settings.png) |

Full test counts and known limitations: [Stage54A test report](./STAGE54A_TEST_REPORT.md).
