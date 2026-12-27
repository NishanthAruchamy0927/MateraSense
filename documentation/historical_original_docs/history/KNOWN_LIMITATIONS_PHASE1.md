# Known Limitations

**Reviewed:** 2026-12-07  
**Project:** MaternaSense AI research prototype  
**Phase 1 disposition:** Incomplete; see [PHASE1_AUDIT_REPORT.md](./PHASE1_AUDIT_REPORT.md).

## Implemented and verified

- The existing backend pytest suite passes: **8 passed, 0 failed**, on Python 3.11.9. Its test fixture uses isolated temporary SQLite databases and covers health, patient persistence, observation handling, validation, alert lifecycle, handovers, and the CTG upload's pending-extraction behavior.
- The frontend TypeScript/Vite production build passes in an isolated copy of the frontend source. The build emits a non-failing large JavaScript chunk warning (818.16 kB minified; 225.52 kB gzip).
- The existing project database was initially inspected read-only and contained synthetic demonstration records (10 patients, 20 observations, 40 events, 10 alerts, 1 handover, 1 uploaded signal).

**Important current-state qualification:** An unisolated API probe later invoked the demo reseed endpoint against a pre-existing service and added an audit patient and signal. The database is no longer an untouched baseline. Counts and evidence are recorded in the audit report. Do not clean up or restore it without owner review.

## Implemented but not fully verified

- All eight page routes and their page components/API calls are present in source. The integrated browser loaded the root Overview page once, but no full page-by-page walkthrough or interaction testing was completed.
- API responses for the requested workflow were observed, but the calls went to a pre-existing service and the database target had not been confirmed. These responses are not counted as an isolated live API pass. The signal-list persistence assertion was also insufficient.
- Dashboard, registry, patient-detail tabs, labour-care entry/correction, alert actions, handover interactions, settings interactions, and signal manual annotation require browser verification on disposable data.
- Offline mode, local cache behavior, queued observations and synchronization, service-worker behavior, and responsive layouts were not exercised.
- No direct bedside-monitor/device integration or external hospital-system interoperability was established by this audit.

## Not implemented

- **Automated CTG image digitization/extraction is not implemented.** The upload endpoint stores the image and returns `pending_algorithm`; the interface/API state that manual annotation is required. Do not expect automatically extracted FHR, variability, accelerations, decelerations, or contraction values.
- **A trained or clinically predictive ML model was not identified in the Phase 1 implementation.** Alert generation is documented and implemented as deterministic demonstration rules, not a validated AI prediction system.

## Research and clinical limitations

- This is a NASSCOM healthcare-AI research prototype, not a clinically validated medical device.
- All seeded and audit-created records are synthetic. They are not real patient data and do not establish clinical performance.
- The configurable validation and alert thresholds are demonstration values. They have not been established here as safe clinical thresholds and must not be changed or interpreted as clinical guidance based on this audit.
- The application must not be used to diagnose, triage, predict fetal distress, or make decisions about patient care.
- The handover is a deterministic template from stored records; it is not an independent clinical assessment.

## Required manual UI checklist

Perform only after an isolated frontend/backend environment with a disposable database and upload directory has been verified. Avoid the reseed action on the project database.

1. **Overview Dashboard (`/`)** — inspect metrics, filters, charts, patient list, alert queue, and links.
2. **Patient Registry (`/patients`)** — search/filter and create/edit a synthetic patient.
3. **Patient Details (`/patients/:id`)** — inspect Overview, Labour Chart, Observations, Alerts, and Event Timeline.
4. **Labour Care Guide (`/labour-care-guide`)** — verify valid entry, invalid-data rejection, and correction flow.
5. **Clinical Alerts (`/alerts`)** — inspect filters and acknowledge, resolve, and escalation interactions.
6. **Shift Handover (`/handover`)** — generate a draft and exercise completion.
7. **Signal Analysis (`/signals`)** — upload a test image, confirm pending extraction, and inspect manual annotation.
8. **System Settings (`/settings`)** — inspect settings read/edit/reset; only test demo reseeding against disposable data.
