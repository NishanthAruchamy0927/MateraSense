# Stage56A — Browser Evidence

## Final run

- Run ID: `run-20261216-8b346a02df95455da876ee849c8a3f7a`
- Browser: real Playwright Chromium 160.0.8195.19, Playwright 1.66.0
- Viewports: desktop 1440×900; mobile 390×844
- Result: **70/70 checks passed**, process exit code 0
- Evidence root: `research/stage56a_evidence/run-20261216-8b346a02df95455da876ee849c8a3f7a/`
- Runtime: `runtime/e2e_demo.db` and `runtime/uploads/`, isolated from the project database
- Incident fingerprint: 0 before, 0 after
- Browser console errors: none
- Expected negative HTTP responses: duplicate synthetic patient 409 and unsupported image upload 400; intentional offline disconnects only

The browser used a fresh context and a new synthetic database. The test harness launched the backend and served the production build; all user-facing flows were performed through the real application UI and its APIs.

## Integrated journey evidence

1. Dashboard opened and showed the synthetic cohort; a synthetic patient was created and selected.
2. Observation review-before-save captured FHR, pulse and BP. Request payload, response and SQLite row matched, including patient association and timestamp.
3. A rule-based alert was generated, explained in the alert drawer with its research-only caveat, and acknowledged.
4. An alert-linked task was created and left open with owner `RN-DEMO-E2E` and due time.
5. Handover preview included the patient, recent observation, acknowledged alert, open task, owner/due time, notes and action. `RN-NIGHT-E2E` confirmed receipt; the history record reopened read-only.
6. Offline observations and an append-only correction persisted across reload and synchronized. The original FHR 96 record and alert observation link remained intact while the correction held FHR 97.
7. The underlying alert later resolved and the observation history changed; the confirmed handover snapshot remained byte-equivalent at the JSON structure level to its confirmed review snapshot.
8. A concurrent-server-change test preserved the server resolution and presented the offline operation as a conflict.
9. After sync, dashboard API data matched the latest synchronized observation and the dashboard UI showed that value.
10. Hindi/Gujarati navigation labels switched in the actual browser; this proves shell labels only, not translated clinical forms.
11. Observation, handover and reconciled dashboard mobile views were checked for horizontal page overflow.
12. Research-only CTG page stayed explicitly labelled and visible at desktop and mobile widths.

## Selected screenshots

### Dashboard after synchronization

![Desktop dashboard after synchronized observation](./stage56a_evidence/run-20261216-8b346a02df95455da876ee849c8a3f7a/screenshots/11b_dashboard_reconciled.png)

![Mobile dashboard after synchronization](./stage56a_evidence/run-20261216-8b346a02df95455da876ee849c8a3f7a/screenshots/11c_dashboard_mobile.png)

### Task ownership and due time

![Alert-linked follow-up task remains open with owner and due time](./stage56a_evidence/run-20261216-8b346a02df95455da876ee849c8a3f7a/screenshots/04b_follow_up_tasks.png)

### Historical handover and mobile review

![Confirmed handover with patient summary, alert and open task snapshot](./stage56a_evidence/run-20261216-8b346a02df95455da876ee849c8a3f7a/screenshots/05_handover.png)

![Mobile handover review](./stage56a_evidence/run-20261216-8b346a02df95455da876ee849c8a3f7a/screenshots/05b_handover_mobile.png)

### Offline correction, warning review and conflict

![Offline append-only correction review](./stage56a_evidence/run-20261216-8b346a02df95455da876ee849c8a3f7a/screenshots/08a_correction_review.png)

![Synchronized observations and correction](./stage56a_evidence/run-20261216-8b346a02df95455da876ee849c8a3f7a/screenshots/11_synced.png)

![Server-side warning review before explicit resend](./stage56a_evidence/run-20261216-8b346a02df95455da876ee849c8a3f7a/screenshots/11a_review_warning.png)

![Offline synchronization conflict remains visible](./stage56a_evidence/run-20261216-8b346a02df95455da876ee849c8a3f7a/screenshots/12_conflict.png)

## Complete screenshot index

All 24 screenshots from the final passing run:

1. `01_ctg_research_desktop.png`
2. `01_ctg_research_mobile.png`
3. `01_overview_online.png`
4. `02_labour_care_guide.png`
5. `03_research_panel.png`
6. `04_alert_detail.png`
7. `04b_follow_up_tasks.png`
8. `05_handover.png`
9. `05b_handover_mobile.png`
10. `06_signal.png`
11. `07_offline_overview.png`
12. `07_upload_rejected.png`
13. `08_offline_queued.png`
14. `08a_correction_review.png`
15. `08b_correction_queued.png`
16. `09_offline_handover.png`
17. `10_offline_queue.png`
18. `11_synced.png`
19. `11a_review_warning.png`
20. `11b_dashboard_reconciled.png`
21. `11c_dashboard_mobile.png`
22. `12_conflict.png`
23. `13_settings.png`
24. `14_mobile_observation.png`

The exact browser output is `stage56a-e2e-output.txt` in the same run folder. Its recorded database counts are 11 patients, 25 observations, 14 alerts, 1 follow-up task, 3 handovers and 2 uploaded synthetic signals.

## Preserved initial attempt

`research/stage56a_evidence/run-20261216-2033d2e3561d40d6ac549674177926ab/` contains the first isolated attempt. It stopped at a strict Playwright locator ambiguity for the due-time label/value. No protected files were used; its data and screenshots were preserved. The selector was narrowed and the second fresh run passed all 70 checks.

## Limitations

These are synthetic software demonstrations. Screenshots do not establish clinical validity, actual clinician usability, approved staff identity, real device support, predictive AI, automated CTG interpretation, or hospital interoperability. The Hindi/Gujarati browser check is limited to interface shell/navigation labels.
