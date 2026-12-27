# Final Verification Report - completion pass

Environment: Linux sandbox, Python 3.12.x (project targets 3.11+), Node 22, Chromium via Playwright 1.63. **No Docker. No Windows.**
All verification below was run from a **fresh extraction of the final ZIP** (new venv, `npm ci`), on temporary databases. Documentation-only edits (this file) were made after the last run.

## Results
| # | Check | Command | Outcome |
|---|---|---|---|
| 1 | Baseline (original code) backend tests | `pytest -q` | 13 passed (resolves the documented "8 vs 13" discrepancy) |
| 2 | Backend suite (final) | `cd backend && pytest -q` | **90 passed** |
| 3 | Frontend type-check | `cd frontend && npx tsc --noEmit` | 0 errors |
| 4 | Production build | `npm run build` | success; `dist/sw.js` emitted with 17 precache entries |
| 5 | Real-browser end-to-end + offline | `PYTHON=.venv/bin/python python e2e/e2e_workflow.py` | **47/47 checks passed** |
| 6 | One-command start | `./scripts/start.sh` on a clean extract | DB created at `backend/data/demo/maternasense_demo.db`, seeded 10 patients, served SPA, deep links, 404/410 behaviours correct |
| 7 | Protected-DB guard on the **real** evidence | manual | refused: legacy path, relative legacy URL, renamed copy of the real file, and `seed.py --reset` on that copy |
| 8 | Path traversal on static route | `curl --path-as-is` x5 variants | no file content returned (SPA fallback or 404) |
| 9 | Incident DB integrity | `sha256sum` | `510498a7…733e04` identical in original upload, read-only working copy, and evidence bundle |

## What the browser suite covers (real Chromium, `context.set_offline`)
Online: load, service worker control, precache contents, no API responses in HTTP cache, IndexedDB offline copy, register patient (and duplicate rejection), record observation, alert generation, timeline, research panel labelling and rule trace, alert detail, acknowledge, handover, persistence after refresh, PNG upload with quality checks, fake-PNG rejection.
Offline: cold reload with network disabled, indicator/banner, all pages navigable, hard navigation, local search, patient detail, observation queued, queued item visible locally, alert action queued, handover built offline and queued, queue persists across refresh, server has not received the work.
Reconnect: automatic drain, observation applied exactly once, held-for-review observation shown with the server's warning and applied only after explicit confirmation, alert action applied, offline handover stored and flagged, no duplicates on re-sync, **conflict** (another device resolved the alert) flagged and server state preserved, export, non-destructive demo initialisation, no uncaught page errors.
Also checked manually: no horizontal overflow at 390 px width for Overview/Alerts/Labour Care Guide; dark mode renders.

## Defects found and fixed during verification
* **Silent data loss on resend (found by the e2e run):** rejected sync operations were receipted, so a user-confirmed resend returned `duplicate` and the client deleted it. Fixed (rejections are not receipted; replayed conflicts stay in review); regression tests added.
* **Fail-open warning gate:** API default `allow_warnings=True` (and the original form hard-coded it) let any client bypass confirmation. Default is now `False`; the form requires an explicit "Confirm warnings and save"; test added. One original test (`test_alert_generation_acknowledgement_and_resolution`) now passes `allow_warnings: True` explicitly; its assertions are unchanged. One original assertion on the exact signal status text was updated because the wording was deliberately changed to say the feature is not implemented.
* Unauthenticated destructive reseed endpoint and per-start reseed in Docker (root cause of the incident) removed; default DB no longer the incident file; CWD-relative DB path ambiguity removed.
* GET requests created alerts (side effects); alert transitions were unguarded (resolved alerts could be re-acknowledged); handover could be completed twice; upload trusted client MIME/extension and served SVG inline; wildcard characters in search; CORS wide open.
* A decorative "waveform" chart (a sine wave drawn from a typed baseline) next to real CTG images was removed.
* Form labels were not associated with inputs (40 fixed).
* My own e2e script contained one always-true check; it was removed (hence 47, not 48).

## NOT verified (be aware)
* **Docker / docker compose** - written, never run.
* **Windows** (`start.ps1`, `WINDOWS_SETUP.md`) - never run. Python 3.11 specifically not run (3.12 used).
* Browsers other than Chromium; a real PWA install prompt; real mobile devices; screen-reader testing.
* Offline test used browser-level network disabling; a test that kills the backend process while the browser is online was not run.
* Frontend has no unit/component test runner.
* Crash-between-apply-and-receipt fault injection; load/performance; concurrent multi-device use.
* No clinical review of thresholds or of the Labour Care Guide content. Nothing here is clinically validated.

## Incident-evidence disposition
Preserved byte-for-byte in `MaternaSense_INCIDENT_EVIDENCE_PRESERVED.zip` (extracted from the original upload, with `MANIFEST.sha256`); **not** included in the project ZIP. Not recovered, not modified, not re-seeded; the original database remains the incident-affected state and no pre-incident backup exists. The project ZIP also omits `.github/modernize/.runtime` (tool telemetry hooks, unrelated to the product).
