# Known Limitations (completion pass)

*The Phase 1 version of this file is preserved in `docs/history/KNOWN_LIMITATIONS_PHASE1.md`.*

## Clinical / research
* **Not a medical device and not clinically validated.** Nothing in this project has clinical validation evidence. It must not be used for diagnosis, triage, monitoring of real patients, or any care decision.
* **Alerts are demonstration rules.** Thresholds in Settings are editable demonstration values, not clinical guidance. Alerts are workflow demonstrations, not alarms.
* **No automated CTG interpretation.** CTG images can be uploaded, previewed, quality-checked as *image files*, and annotated manually. There is no digitisation, no FHR/contraction extraction and no classification.
* **No trained model.** No approved dataset or labels exist in the project and none were fabricated. The "research assessment" is descriptive statistics plus a rule trace. See `docs/RESEARCH_FUNCTIONALITY.md`.
* **Labour Care Guide is WHO-inspired, not a certified implementation** of the WHO Labour Care Guide. Parameters and thresholds have not been reviewed against the WHO document by a clinician.
* **All seeded data is synthetic.**

## Security / privacy
* **No user accounts, roles or per-user authorisation.** Only an optional shared bearer token. Actor names are self-declared and can be spoofed. Suitable only for a controlled research/demo environment.
* The local SQLite database and the browser's IndexedDB copy are **not encrypted**. Anyone with access to the machine/browser profile can read them. Do not store real patient data.
* No TLS termination is provided; use a reverse proxy if exposed beyond localhost.
* Rate limiting is not implemented.

## Offline / synchronisation
* **Single-device prototype.** Queued work is synchronised idempotently with conflict reporting, but there is no live multi-device replication; other devices' changes appear only after the next online refresh.
* Patient **registration, threshold editing, alert escalation, CTG upload, signal annotation, and export require a connection** (they are disabled or fail clearly when offline). Observations, alert acknowledge/resolve and handover creation work offline.
* Offline observation entry cannot run the server's validation. The server validates on sync; observations with warnings or errors are **held for explicit review**, not silently stored or dropped.
* Offline handovers are built from the **locally stored copy**, which can be stale relative to other devices. They are labelled as offline-generated.
* IndexedDB data can be evicted by the browser under storage pressure unless persistent storage is granted (Settings shows the status). Clearing browser data deletes unsynced work.
* The service worker is registered in **production builds only** (not the Vite dev server).
* After a crash between applying an operation and writing its receipt (a very narrow window), a retry is still protected by the server's duplicate-observation validation, but this has not been fault-injected.

## Verification gaps (see `docs/FINAL_VERIFICATION_REPORT.md`)
* **Docker was not run** (no Docker in the build environment). `Dockerfile` and `docker-compose.yml` are unverified.
* **Windows scripts were not run** (build environment is Linux). The backend and tests target Python 3.11; verification ran on Python 3.12.
* Frontend has TypeScript checks, a production build and a Chromium end-to-end suite, but **no unit/component test runner**. Only Chromium was tested (no Firefox/Safari, no real mobile device or real PWA install).
* Pagination is implemented on the API; the UI does not yet page (lists are capped by generous defaults).

## Data
* The incident-affected database was preserved but **no pre-incident backup exists**; the original database cannot be recovered. See `docs/DATABASE_INCIDENT_REVIEW.md`.
