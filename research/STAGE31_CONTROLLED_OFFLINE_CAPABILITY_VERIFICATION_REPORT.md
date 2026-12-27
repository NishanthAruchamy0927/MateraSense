# Stage 31 — Controlled Offline-Capability Verification and Evidence Audit

**Audit date:** 2026-12-14  
**Project root:** `C:\Users\samik\Downloads\MaternaSense_AI_Research_Release\MaternaSense_AI_Research_Release`  
**Final status:** **OFFLINE CAPABILITIES VERIFIED WITH DOCUMENTED LIMITATIONS**

## 1. Executive summary

The current implementation demonstrated a bounded set of offline behaviors in a controlled Chromium browser using Playwright's browser-level network emulation. The existing end-to-end workflow completed **54/54 checks with exit code 0**. It covered service-worker control and precaching, cached application views and navigation, local IndexedDB data, offline observation/alert/handover queueing, queue retention across refresh, reconnect synchronization, a conflict-review path, and preservation of server state in the tested conflict.

A separate Stage 31 test reproduced a lost sync response using a new synthetic observation and a disposable SQLite database. The server applied the operation while the browser received no response; the client retained the same operation ID; retry returned `status=duplicate` and `original_status=applied`; and a read-only database check found one receipt and one matching observation. SQLite `integrity_check` returned `ok`, and `foreign_key_check` returned no rows.

These are controlled browser and application tests, not physical network-disconnection or production reliability evidence. They do **not** establish OS-level flush or power-loss durability, real storage-quota behavior, multi-tab or multi-device consistency, additional-browser compatibility, or clinical/workflow validity. The application remains a synthetic-data research prototype; no clinical or medical-device claim is made.

## 2. Stage 30 unresolved claims reviewed

Stage 30 identified the grouped offline claim as only partially supported and called out storage-quota exhaustion, power-loss durability, multi-tab/multi-device behavior, additional browsers, and production network conditions as untested. This stage tested several specific browser workflows and a controlled lost-response retry; it does not close those untested categories.

The current manuscript wording reviewed in the Stage 30 report is limited to supported operations being queueable in tested browser workflows and synchronized after reconnection. Stage 31 supports keeping that statement **explicitly qualified to the tested workflows**. Do not expand it into a claim that the system is generally or fully offline-capable.

## 3. Implementation traceability

| Capability | Implementation path and behavior inspected | Stage 31 evidence status |
|---|---|---|
| Service-worker registration/lifecycle | `frontend/src/main.tsx` registers `/sw.js` in production and observes `navigator.serviceWorker.ready`; `frontend/vite.config.ts` emits `dist/sw.js` and its precache list. Registration errors are handled by existing application code; this test does not characterize all registration-failure states. | Registration, activation/control, and precache were observed in the E2E workflow. |
| Application-shell/static asset cache | `frontend/sw-template.js` handles navigation/app assets and deliberately excludes `/api/`, `/docs`, and `/openapi.json` from HTTP caching. | Cached shell/assets and tested navigation worked after browser network emulation was enabled. API responses were not found in the HTTP cache. |
| Local API-data cache | `frontend/src/services/offlineCache.ts` stores last-known API data in IndexedDB; `frontend/src/services/api.ts` records the warm-cache metadata used by the app. | The seeded synthetic local copy and tested screens were available offline. This does not establish freshness or completeness of all data. |
| IndexedDB stores and write errors | `frontend/src/services/db.ts` creates `cache`, `outbox`, and `meta` stores and rejects when storage is unavailable. A completed IndexedDB transaction is not proof of an OS-level disk flush. | IndexedDB queue/cache use was exercised. Real quota exhaustion and abrupt device/power loss were not tested. |
| Offline operation queue | `frontend/src/services/outbox.ts` assigns a client operation ID and stores supported operations in the `outbox`; supported types include observation creation, alert acknowledgement/resolution, and handover creation. | The workflow demonstrated selected synthetic operations being queued and visible as pending. |
| Synchronization and retry | `frontend/src/services/sync.ts` shares concurrent calls through a `running` promise, sends queued batches, retains work after network or unreadable-response errors, removes applied/duplicate operations, and keeps conflicts/rejections for review. | Reconnect drain and a controlled lost-response retry passed. Concurrent tabs were not used to test the shared-promise behavior. |
| Connectivity/pending UI | `frontend/src/hooks/useConnection.tsx` reacts to browser connectivity/API health and initiates sync when connectivity returns; `frontend/src/layouts/AppLayout.tsx` shows connection, pending, and sync controls. | Online/offline state and pending work were visible in the tested routes. |
| Server-side receipt/idempotency | `backend/app/models/models.py` defines `SyncReceipt`/`sync_receipts`, keyed by `client_op_id`; `backend/app/services/sync_service.py` returns a duplicate result for a previously receipted operation. | The focused test verified one operation's applied receipt and duplicate response on retry. It does not prove correctness under all concurrency or failure modes. |

## 4. Test environment and isolation

| Item | Observed value |
|---|---|
| Node.js | `v24.8.0` |
| Python | `3.11.9`, project `.venv` |
| Playwright Python | `1.66.0` |
| Browser | Chromium `160.0.8195.19` observed in the successful focused retry test |
| Application | `1.0.0-research-prototype` |
| Docker | Unavailable; `docker` command was not present. The tested backend used SQLite and required no container. |
| Offline mechanism | Playwright browser-context `set_offline`; the server remained available for controlled API-side verification. |
| Real device/network disconnection | Not performed. |

The full E2E database was created at `%LOCALAPPDATA%\MaternaSense\stage31-offline\run-20261214T2155-13fc8286\e2e_demo.db`. The successful focused retry used `%LOCALAPPDATA%\MaternaSense\stage31-offline\retry-20261214T2217-e90222e5\stage31_retry.db`. The other focused-test attempts used distinct run-specific directories beneath `%LOCALAPPDATA%\MaternaSense\stage31-offline\`; no Stage 20, Stage 22, or protected incident database path was configured or used.

Run logs, outputs, screenshots, and the supplemental test/runner scripts are under `research/stage31_offline_evidence/`. All 20 PNG screenshots in the Stage 31 evidence tree were opened by the image decoder and were readable at 1440×900. The prior stages' evidence directories were not used as output destinations.

## 5. Test-by-test results

| ID | Preconditions and action | Expected behavior | Actual behavior and result | Evidence / limitation |
|---|---|---|---|---|
| A — Service-worker registration | Start the production-built app online in Chromium; inspect registration, active worker, and controller. | A service worker is active and controls the app page. | **PASS.** E2E assertions verified registration/control and the precached app shell/assets. | `research/stage31_offline_evidence/run-20261214T2155-13fc8286/stage31_e2e_run-2.log`. One local Chromium configuration only. |
| B — Previously cached views | Load/warm the app online, then enable browser-context offline mode and use its cached app shell and data. | Previously cached app views render from available shell/local data. | **PASS for tested views.** Dashboard, registry/search/detail, alerts, Labour Care Guide, handover, and settings-related views were covered by the existing workflow. | Same E2E log and the 15 workflow screenshots listed in Section 6. Not every route/data state was tested. |
| C — Offline navigation | With browser-context offline mode enabled, navigate among supported cached routes and hard-navigate to `/patients`. | Tested routes remain navigable; locally available content is shown. | **PASS for the scripted route set.** Registry, alerts, Labour Care Guide, shift handover, settings/sync, and `/patients` were exercised; local patient search/detail worked. | Same E2E log. This is browser emulation, not real network loss. |
| D — Local persistence | Submit a clearly synthetic observation offline; inspect the IndexedDB outbox and verify the server has not yet received it. The existing workflow also refreshed with queued work. | The operation is stored locally as pending and does not appear server-side before reconnect. | **PASS for tested browser storage.** The operation was present in the outbox; server counts remained unchanged before synchronization. The 54-check suite verified four queued items persisted across refresh. | E2E log; focused test log and `stage31_retry_test_summary.json`. Not proof of OS flush, power-loss recovery, or storage-quota behavior. |
| E — Pending-operation handling | Inspect the outbox/UI after offline actions. | Pending work is represented locally and visibly. | **PASS.** The focused test observed the synthetic observation in IndexedDB with `state=pending`; the full workflow exercised pending/review queue displays. | Focused retry log/JSON and E2E log. UI behavior is limited to tested states. |
| F — Reconnection and synchronization | Restore browser connectivity; allow the queue to synchronize; then simulate a lost browser response after server application and manually retry the same operation ID. | Pending work is applied once; lost response leaves a retryable operation; duplicate receipt prevents a second application. | **PASS.** The full workflow drained queued work and found no duplicate observations on re-sync. Focused test recorded first server response `applied` while aborting its browser response; the client retained the same ID; retry returned `duplicate` with `original_status=applied`. | Focused retry log, summary JSON, backend health JSON, and screenshots `01`–`03` under `retry-20261214T2217-e90222e5`. Controlled one-operation scenario only. |
| F — Server-side persistence / duplicate guard | Read the focused test's isolated database after retry; query its receipt and matching synthetic observation; run SQLite integrity checks read-only. | One applied receipt and one matching observation; no database integrity/FK errors. | **PASS.** Observation count changed `3 → 4` once; exactly one matching observation and one receipt row existed for the operation; integrity check was `ok`; foreign-key check was empty. | `stage31_retry_test_summary.json`; database was under `%LOCALAPPDATA%\MaternaSense\stage31-offline\retry-20261214T2217-e90222e5\stage31_retry.db`. This demonstrates one tested operation, not a general concurrency guarantee. |
| G — Conflict/failure behavior | Exercise the workflow's supported stale alert conflict/review flow; separately lose the first sync response in the focused retry. | Conflicts are held for review without overwriting server state; retry recognizes already-applied work. | **PASS for tested scenarios.** E2E conflict review preserved server alert state; the lost-response retry returned a duplicate receipt. | E2E log and focused retry evidence. Other server faults, storage failures, and physical outages were not induced. |
| G — Additional resilience cases | Would require multi-tab/device, real browser quota exhaustion, power interruption, storage-device failure, or additional browser/network setups. | No claim unless safely tested with suitable isolated setup. | **NOT TESTED.** | No adverse physical or cross-device conditions were simulated. |

### Focused retry test details

The focused test used one generated synthetic observation (`fetal_heart_rate=140`) and a unique client operation ID. With the browser in offline mode, the action was added to IndexedDB while the isolated server count stayed at three. On reconnect, the test forwarded the first sync request to the server, recorded the HTTP 200 `applied` response, and aborted the response delivered to the browser. The client retained the same ID with one attempt. A subsequent sync request carried the identical ID; the server responded with HTTP 200, `status=duplicate`, and `original_status=applied`. The database contained one receipt (`status=applied`) and one matching observation. No duplicate row was found.

The successful run's exact operation and observation IDs are preserved in `research/stage31_offline_evidence/run-20261214T2155-13fc8286/retry-20261214T2217-e90222e5/stage31_retry_test_summary.json`; they are not needed to generalize beyond this one controlled scenario.

## 6. Screenshots and logs inventory

The successful main E2E run has 15 readable screenshots in `research/stage31_offline_evidence/run-20261214T2155-13fc8286/screenshots/`:

`01_overview_online.png`, `02_labour_care_guide.png`, `03_research_panel.png`, `04_alert_detail.png`, `05_handover.png`, `06_signal.png`, `07_offline_overview.png`, `07_upload_rejected.png`, `08_offline_queued.png`, `09_offline_handover.png`, `10_offline_queue.png`, `11a_review_warning.png`, `11_synced.png`, `12_conflict.png`, and `13_settings.png`.

The successful focused retry has three readable screenshots in `research/stage31_offline_evidence/run-20261214T2155-13fc8286/retry-20261214T2217-e90222e5/screenshots/`: `01_offline_operation_pending.png`, `02_lost_response_operation_retained.png`, and `03_retry_receipt_acknowledged.png`. Two earlier diagnostic attempts also produced one screenshot each: `retry-20261214T2158-cb35f518/screenshots/01_offline_operation_pending.png` and `retry-20261214T2210-a06112cd/screenshots/01_offline_operation_pending.png`. These are retained, not overwritten.

The Stage 31 evidence tree also contains:

- Main run: `frontend-build.log`, `stage31_e2e_run.log` (initial harness refusal because the designated screenshot directory was non-empty), `stage31_e2e_run-2.log` (successful 54/54 run), `stage31_lost_response_retry.py`, and `stage31_retry_test_runner.py`.
- Diagnostic retry `retry-20261214T2158-cb35f518`: `seed.log`, `stage31_retry_test.log`, `uvicorn.stderr.log`, and `uvicorn.stdout.log`.
- Diagnostic retry `retry-20261214T2202-106b7f99`: `seed.log`, `stage31_retry_test.log`, `uvicorn.stderr.log`, and `uvicorn.stdout.log`.
- Diagnostic retry `retry-20261214T2210-a06112cd`: `backend_health.json`, `seed.log`, `stage31_retry_test.log`, `uvicorn.stderr.log`, and `uvicorn.stdout.log`.
- Successful retry `retry-20261214T2217-e90222e5`: `backend_health.json`, `seed.log`, `stage31_retry_test.log`, `stage31_retry_test_summary.json`, `uvicorn.stderr.log`, and `uvicorn.stdout.log`.
- One generated Python bytecode file: `__pycache__/stage31_lost_response_retry.cpython-311.pyc`.

The two first focused-test attempts did not complete the lost-response scenario: one stopped at a browser status-element assertion after an offline route/reload, and another could not connect to its manually launched backend. The next runner reached queueing but stopped at an offline Settings locator. These were harness/setup-path failures, not evidence that the underlying offline capability failed. The supplemental test was adjusted to exercise the retry on the current page via the visible sync control; the successful fresh run then passed all focused assertions. The initial full-E2E attempt likewise stopped before application testing because its screenshot output directory was non-empty. Its log is retained, and the successful full run used a separate empty directory.

## 7. Verified capabilities

Within the tested local Chromium/browser-emulation scope, Stage 31 directly verified:

1. Production service-worker registration/control and precaching of the shell/assets.
2. The tested cached views/navigation, including local synthetic patient search/detail; the tested application API responses were not HTTP-cached.
3. Selected supported offline operations stored in IndexedDB and represented as pending; queued work remained pending before reconnect and the existing E2E suite verified queue retention across refresh.
4. Automatic synchronization after browser connectivity returned for the workflow's queued actions.
5. A lost sync response followed by retry of the identical client operation ID, duplicate receipt recognition, and one corresponding server-side operation in the isolated database.
6. The tested stale-alert conflict/review path did not overwrite the server state.

## 8. Failed, partial, and untested capabilities

There were no failed assertions in the final 54-check E2E run or the final focused retry run. Early supplemental attempts failed at test setup/navigation/locator boundaries and are retained above; they do not establish a product defect or pass for the retry behavior. The final focused retry and full E2E resolved the specific Stage 31 evidence gap for one lost-response/idempotent-retry case.

The results remain **partial in scope**:

- Offline behavior is verified only for the listed app routes/actions and synthetic seeded data.
- Browser `set_offline` tests do not represent physical network disconnection, unstable real-world links, device sleep, or device failure.
- A service-worker shell and a local outbox do not establish that every page or workflow is available offline.
- Queue/retry behavior was tested for defined observation/alert/handover actions and one lost response; arbitrary server failure modes were not tested.
- Server receipt behavior was independently checked for one operation, not under concurrent multi-tab or multi-device load.

The following are explicitly **NOT TESTED**: real IndexedDB quota exhaustion; OS flush guarantees; power-loss/crash durability; database/storage-device loss; multi-tab races; multi-device/conflicting concurrent writes; other browsers; production deployment/topology; long-duration or unstable physical networks. They remain open evidence gaps.

## 9. Database integrity and duplicate-submission findings

The isolated retry database was created under `%LOCALAPPDATA%\MaternaSense\stage31-offline\retry-20261214T2217-e90222e5\stage31_retry.db`. Before synchronization, its observation count was three and the synthetic action existed only in the browser outbox. After the server applied the first request and the browser retried the same client ID, the database contained four observations total, one matching observation for that ID, and exactly one `sync_receipts` row with `status=applied`. The duplicate response referred to that original applied result. SQLite `PRAGMA integrity_check` returned `ok`; `PRAGMA foreign_key_check` returned no violations.

The full E2E run used its own isolated database and reported the seeded demonstration counts in its log. No database command or test used the protected Stage 20/Stage 22 files or the protected incident database.

## 10. Manuscript wording implications

No manuscript content was edited. Apply these recommendations in any future, separately authorized manuscript stage:

| Claim/capability | Recommendation |
|---|---|
| Service worker, cached shell, and tested cached views | **Keep explicitly qualified** to the tested Chromium browser and previously cached routes/data. |
| Supported offline observation, alert, and handover operations | **Retain with qualification** that these defined synthetic test actions were queued locally and synchronized after reconnect. Do not imply every application operation is supported offline. |
| Pending state and queue retention | **Retain with qualification** to the tested IndexedDB/browser workflow and refresh scenario. Do not equate transaction completion with physical durability. |
| Reconnection and retry/idempotency | **Retain with qualification** to the E2E flow and one controlled lost-response retry using the same operation ID and a disposable database. |
| Conflict handling | **Keep explicitly qualified** to the single scripted stale-alert review case. Do not infer general multi-client conflict resolution. |
| “Fully offline-capable,” reliable under arbitrary outages, or durable through power loss | **Do not claim.** Evidence is insufficient; several prerequisites remain untested. |
| Clinical outcomes, diagnosis, predictive accuracy, device readiness, deployment readiness, or WHO Labour Care Guide conformance | **Do not claim.** This software test stage provides no such evidence. |

Stage 31 does not resolve Stage 29/30 bibliographic uncertainties for references [3], [8], or [10], and it does not alter the claim/review status of those references.

## 11. Remaining research and submission blockers

1. Real storage-quota exhaustion, OS-level flush, power-loss recovery, and device/storage failure require separate safe, disposable-platform experiments if those claims are needed.
2. Multi-tab and multi-device behavior, including concurrent operations and conflicts, remains untested.
3. Compatibility across browsers and physical network conditions remains untested.
4. Offline evidence remains specific to tested routes, supported operations, Chromium, and synthetic records; stale-data limits and broader user workflows need separate verification before any broader claim.
5. Independent reproduction/review, publication metadata and venue requirements, and Stage 29 reference issues remain open as documented by earlier stages.
6. No new experiment or clinical evaluation was conducted here; the prototype's synthetic-data/research-only scope is unchanged.

## 12. Preservation hash verification

Hashes were recalculated after Stage 31 testing and match the supplied expected values:

| Protected asset | Observed SHA-256 | Expected SHA-256 | Result |
|---|---|---|---|
| Verified release ZIP, `C:\Users\samik\Downloads\MaternaSense_AI_Research_Release_final.zip` | `F4A541351B423B9A77F1AEA19346A268C48BD67E6664A0C6C022DD3BD7FDE01A` | Same | MATCH |
| Project `RELEASE_MANIFEST.md` | `BE317E23A0BD00973A482B8D383B0E90CBCD12EE34C12D710DD4916EDD2BDB6E` | Same | MATCH |
| Stage 20 DB, `%LOCALAPPDATA%\MaternaSense\stage20-demo\maternasense_stage20.db` | `E3BA06536F7DBBA337DEE3C1C5F01B43660CE276ABB54C5CEE2D5DEFC5B970AA` | Same | MATCH |
| Stage 22 backup, `%LOCALAPPDATA%\MaternaSense\stage22-audit\maternasense_stage20_before_stage22.db` | `E3BA06536F7DBBA337DEE3C1C5F01B43660CE276ABB54C5CEE2D5DEFC5B970AA` | Same | MATCH |

Because the verified ZIP's full-file hash matches, its internal screenshot evidence and all other archive entries are byte-for-byte unchanged. No ZIP or manifest write was performed. Existing screenshot/evidence directories from earlier stages were not used as output locations.

## 13. Exact files created or modified

### Stage 31 evidence files

All paths below are relative to the project root and are under `research/stage31_offline_evidence/`. The evidence tree contains 45 files, including 20 PNG screenshots and the generated bytecode file listed here.

```text
run-20261214T2155-13fc8286/frontend-build.log
run-20261214T2155-13fc8286/stage31_e2e_run.log
run-20261214T2155-13fc8286/stage31_e2e_run-2.log
run-20261214T2155-13fc8286/stage31_lost_response_retry.py
run-20261214T2155-13fc8286/stage31_retry_test_runner.py
run-20261214T2155-13fc8286/__pycache__/stage31_lost_response_retry.cpython-311.pyc
run-20261214T2155-13fc8286/screenshots/01_overview_online.png
run-20261214T2155-13fc8286/screenshots/02_labour_care_guide.png
run-20261214T2155-13fc8286/screenshots/03_research_panel.png
run-20261214T2155-13fc8286/screenshots/04_alert_detail.png
run-20261214T2155-13fc8286/screenshots/05_handover.png
run-20261214T2155-13fc8286/screenshots/06_signal.png
run-20261214T2155-13fc8286/screenshots/07_offline_overview.png
run-20261214T2155-13fc8286/screenshots/07_upload_rejected.png
run-20261214T2155-13fc8286/screenshots/08_offline_queued.png
run-20261214T2155-13fc8286/screenshots/09_offline_handover.png
run-20261214T2155-13fc8286/screenshots/10_offline_queue.png
run-20261214T2155-13fc8286/screenshots/11a_review_warning.png
run-20261214T2155-13fc8286/screenshots/11_synced.png
run-20261214T2155-13fc8286/screenshots/12_conflict.png
run-20261214T2155-13fc8286/screenshots/13_settings.png
run-20261214T2155-13fc8286/retry-20261214T2158-cb35f518/seed.log
run-20261214T2155-13fc8286/retry-20261214T2158-cb35f518/stage31_retry_test.log
run-20261214T2155-13fc8286/retry-20261214T2158-cb35f518/uvicorn.stderr.log
run-20261214T2155-13fc8286/retry-20261214T2158-cb35f518/uvicorn.stdout.log
run-20261214T2155-13fc8286/retry-20261214T2158-cb35f518/screenshots/01_offline_operation_pending.png
run-20261214T2155-13fc8286/retry-20261214T2202-106b7f99/seed.log
run-20261214T2155-13fc8286/retry-20261214T2202-106b7f99/stage31_retry_test.log
run-20261214T2155-13fc8286/retry-20261214T2202-106b7f99/uvicorn.stderr.log
run-20261214T2155-13fc8286/retry-20261214T2202-106b7f99/uvicorn.stdout.log
run-20261214T2155-13fc8286/retry-20261214T2210-a06112cd/backend_health.json
run-20261214T2155-13fc8286/retry-20261214T2210-a06112cd/seed.log
run-20261214T2155-13fc8286/retry-20261214T2210-a06112cd/stage31_retry_test.log
run-20261214T2155-13fc8286/retry-20261214T2210-a06112cd/uvicorn.stderr.log
run-20261214T2155-13fc8286/retry-20261214T2210-a06112cd/uvicorn.stdout.log
run-20261214T2155-13fc8286/retry-20261214T2210-a06112cd/screenshots/01_offline_operation_pending.png
run-20261214T2155-13fc8286/retry-20261214T2217-e90222e5/backend_health.json
run-20261214T2155-13fc8286/retry-20261214T2217-e90222e5/seed.log
run-20261214T2155-13fc8286/retry-20261214T2217-e90222e5/stage31_retry_test.log
run-20261214T2155-13fc8286/retry-20261214T2217-e90222e5/stage31_retry_test_summary.json
run-20261214T2155-13fc8286/retry-20261214T2217-e90222e5/uvicorn.stderr.log
run-20261214T2155-13fc8286/retry-20261214T2217-e90222e5/uvicorn.stdout.log
run-20261214T2155-13fc8286/retry-20261214T2217-e90222e5/screenshots/01_offline_operation_pending.png
run-20261214T2155-13fc8286/retry-20261214T2217-e90222e5/screenshots/02_lost_response_operation_retained.png
run-20261214T2155-13fc8286/retry-20261214T2217-e90222e5/screenshots/03_retry_receipt_acknowledged.png
```

### Generated frontend build artifacts

`npm run build` generated/refreshed these 17 files under `frontend/dist/`:

```text
frontend/dist/apple-touch-icon.png
frontend/dist/icon-192.png
frontend/dist/icon-512.png
frontend/dist/icon-maskable-512.png
frontend/dist/icon.svg
frontend/dist/index.html
frontend/dist/manifest.webmanifest
frontend/dist/sw.js
frontend/dist/assets/index-DgHUjQvZ.css
frontend/dist/assets/index-fidyNdaw.js
frontend/dist/assets/source-sans-3-cyrillic-ext-wght-normal-c-5QAGAI.woff2
frontend/dist/assets/source-sans-3-cyrillic-wght-normal-BMDVbyM7.woff2
frontend/dist/assets/source-sans-3-greek-ext-wght-normal-BXZfsJY4.woff2
frontend/dist/assets/source-sans-3-greek-wght-normal-Cc-u-6OI.woff2
frontend/dist/assets/source-sans-3-latin-ext-wght-normal-C8iNium2.woff2
frontend/dist/assets/source-sans-3-latin-wght-normal-Bo_j9asI.woff2
frontend/dist/assets/source-sans-3-vietnamese-wght-normal-BDs68eHQ.woff2
```

The only existing code-adjacent change made during Stage 31 was the supplemental test script `stage31_lost_response_retry.py` inside the new Stage 31 evidence directory; it is not an existing project test script or application source file. `e2e/e2e_workflow.py`, production source, dependencies, manuscript, experiments, and prior-stage evidence were not modified.

## 14. Validation and preservation confirmation

- Frontend production build: `npm run build`, exit code `0`; Vite completed successfully and emitted a large-chunk advisory (915.47 kB minified JS chunk, over the configured 900 kB warning threshold).
- Existing browser E2E: `.venv\Scripts\python.exe e2e\e2e_workflow.py` in the isolated Stage 31 setup, exit code `0`; **54/54 checks passed**.
- Focused lost-response retry: isolated runner, exit code `0`; all nine assertions in `stage31_retry_test_summary.json` passed.
- No dependency installation, experiment run, manuscript edit, application-source edit, existing-test-script edit, or Git operation was performed during Stage 31.
- No Stage 20 or Stage 22 database, protected incident database, raw experiment output, verified ZIP, release manifest, or pre-existing screenshot/evidence directory was modified.
- All database tests used new disposable databases outside the project directory.
- This report is the only Stage 31 report created. The supplemental scripts/logs/screenshots and build output are the supporting test evidence described above.
