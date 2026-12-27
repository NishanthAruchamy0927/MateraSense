# Stage37 — Durable Offline Observation Capture

**Implementation and verification date:** 2026-12-15  
**Project root:** `C:\Users\samik\Downloads\MaternaSense_AI_Research_Release\MaternaSense_AI_Research_Release`  
**Final status:** `DURABLE OFFLINE CAPTURE VERIFIED WITH LIMITATIONS`

## 1. Executive summary

Stage37 strengthened the existing local-first observation path without replacing the existing outbox or synchronization implementation.

A synthetic observation now creates an `op-<UUID>` operation with:

- payload version `1`;
- local creation timestamp;
- observation timestamp distinct from local creation time;
- synthetic patient reference;
- synthetic payload marker;
- pending/error/rejected/conflict/corrupt/acknowledged state;
- retry and last-error metadata.

The browser stores the operation in both:

- the existing `outbox` store, for the existing synchronization client; and
- a dedicated `observationQueue` store, for isolated synthetic-observation queue visibility and state.

Both writes occur in one IndexedDB transaction. Successful local persistence is confirmed before the UI displays success. The UI clearly says the observation is pending and not server-acknowledged.

Browser evidence verified:

- initial local save;
- duplicate submission prevention for a repeated in-flight interaction;
- queue persistence after tab closure and reopening;
- queue retention after service-worker shell-cache cleanup;
- separate pending and server-confirmation states.

This is browser and IndexedDB evidence, not proof of physical power-loss durability or clinical validation.

## 2. Mandatory reports read

Read completely:

- `research/STAGE34_OFFLINE_ARCHITECTURE_AUDIT.md`
- `research/STAGE35_EDGE_ARCHITECTURE_DESIGN.md`
- `research/STAGE35A_ARCHITECTURE_DECISION_CLOSURE.md`
- `research/STAGE36_OFFLINE_SHELL_IMPLEMENTATION_REPORT.md`

Existing implementation inspected:

- `frontend/src/services/db.ts`
- `frontend/src/services/outbox.ts`
- `frontend/src/services/api.ts`
- `frontend/src/services/sync.ts`
- `frontend/src/pages/LabourCareGuide.tsx`
- `frontend/src/hooks/useConnection.tsx`
- `frontend/sw-template.js`
- `backend/app/schemas/schemas.py`
- `backend/app/services/observation_service.py`
- `backend/app/api/routers.py`
- `backend/app/services/sync_service.py`
- `frontend/tests/offline.test.ts`
- `research/STAGE31_CONTROLLED_OFFLINE_CAPABILITY_VERIFICATION_REPORT.md`
- `research/STAGE24_FINAL_E2E_COMPLETION_REPORT.md`

## 3. Implementation summary

### 3.1 IndexedDB schema

Modified: `frontend/src/services/db.ts`

- IndexedDB database version changed from `1` to `2`.
- Existing `cache`, `outbox`, and `meta` stores remain unchanged.
- Added isolated `observationQueue` object store keyed by `key`.
- Added multi-store atomic write support for outbox plus observation queue.
- Added multi-store delete support for acknowledgement removal.
- Existing cache cleanup functions do not touch IndexedDB outbox or observation queue stores.

### 3.2 Synthetic observation outbox

Modified: `frontend/src/services/outbox.ts`

Added:

- `payload_version: 1`;
- `locally_created_at`;
- `synthetic: true`;
- `acknowledged_at`;
- `SyntheticObservationQueueRecord`;
- `enqueueSyntheticObservation()`;
- payload and synthetic marker validation;
- unsupported payload-version error;
- invalid-payload error;
- same-payload duplicate window;
- dedicated observation queue list/update/remove helpers;
- unreadable/corrupt queue-record normalization;
- stable operation IDs that are never regenerated during retries.

The same-payload duplicate window is 30 seconds. It is a short accidental double-submit guard, not a claim that identical observations across distinct recording actions are duplicates.

### 3.3 Observation submission workflow

Modified: `frontend/src/services/api.ts`

When network failure occurs:

- observation payload is stamped with `is_synthetic: true`;
- payload is queued through `enqueueSyntheticObservation`;
- a local operation ID is retained;
- queued result is returned only after the IndexedDB transaction commits;
- UI does not claim server receipt.

When network/backend is available, existing online submission behavior remains unchanged.

### 3.4 UI behavior

Modified: `frontend/src/pages/LabourCareGuide.tsx`

Added:

- submission-in-flight guard against repeated interaction;
- success text containing the operation ID;
- explicit pending synthetic observation wording;
- visible count of locally retained synthetic observations;
- operation-level pending/rejected/conflict/error/corrupt state;
- no green server-acknowledgment wording for offline queue entries.

The UI also prevents the submit button from starting a second interaction while the first submission is pending.

### 3.5 Synchronization state updates

Modified: `frontend/src/services/sync.ts`

The existing sync client now updates or removes both representations of a synthetic observation:

- network failure: pending state and retry count remain;
- HTTP failure: error state and last error are retained;
- unreadable response: error state retained for retry;
- rejected/conflict: retained in dedicated queue for manual review;
- applied or matching duplicate: removed from outbox and dedicated observation queue;
- unreadable queue storage: no operation is silently discarded.

No server synchronization protocol or multi-device behavior was added.

## 4. Queue integrity behavior

| Scenario | Implemented behavior |
|---|---|
| Unique operation ID | Stable `op-<UUID>` generated once for a new queued observation. |
| Local creation timestamp | Stored separately in `locally_created_at`. |
| Observation timestamp | Preserved as `recorded_at` and `observed_at`. |
| Payload version | Only version `1` is accepted. |
| Synthetic marker | Queue entry refuses payloads without `is_synthetic: true`. |
| Duplicate submission | 30-second identical-payload window reuses the existing operation ID. |
| Multiple submissions | Distinct payload/timestamp creates distinct operation IDs. |
| Interrupted IndexedDB write | Transaction abort rejects save and leaves no queue entry. |
| Network failure | Both queue representations remain pending and increment attempts. |
| HTTP or unreadable response | Error/review state remains visible and is never deleted. |
| Permanent rejection/conflict | Retained for manual review. |
| Corrupt/unreadable record | Normalized to `corrupt` and preserved for review. |
| Cache cleanup | Deletes shell cache only; IndexedDB queue remains. |
| Browser/page refresh | IndexedDB rows remain. |
| Tab close/reopen | Browser evidence verified in a Chromium context. |
| Applied or matching duplicate | Removed from both queue stores only after server result. |

## 5. Testing

### 5.1 Frontend unit tests

Final command: `npm test`

- Test files: `7` passed.
- Tests: `80` passed.
- Exit code: `0`.

Existing offline tests plus 8 Stage37 local-capture tests were present in the suite. Stage37 unit coverage includes:

- local observation metadata;
- browser-restart persistence;
- duplicate identical submission;
- unsupported payload version;
- invalid non-synthetic payload;
- multiple queue records;
- corrupt queue record retention;
- network failure;
- acknowledgement and duplicate ack;
- interrupted local write.

### 5.2 TypeScript

Final command: `npx tsc -b`

- Result: passed.
- Exit code: `0`.

### 5.3 Production build

Final command: `npm run build`

- TypeScript and Vite build passed.
- Generated service worker and IndexedDB build were produced.
- Existing large chunk and Vite/Rollup annotation warnings remained, but build exit code was `0`.

### 5.4 Backend regression suite

Final command: `python -m pytest -q`

- Tests: `183` passed.
- Warnings: `1` Starlette deprecation warning.
- Exit code: `0`.

No backend source or schema was changed. The backend suite confirms existing online observation submission and synchronization behavior remains compatible.

## 6. Browser evidence

Evidence directory:

- `research/stage37_offline_capture_evidence/`

Evidence files:

- `stage37_browser_persistence_test.py`
- `stage37_browser_results.json`
- `01_before_local_save.png`
- `02_pending_local_observation.png`
- `03_reopened_with_pending_queue.png`

### Browser setup

- Production Vite preview, served on `http://127.0.0.1:4173`.
- Chromium Playwright browser context.
- Browser offline mode enabled during local capture.
- Synthetic patient and synthetic observation fields only.
- No existing seed script or protected database was used.

### Browser results

Successful local save:

- operation ID: `op-16843d1d-e295-4088-a5a6-55d3ae2340f7`;
- local creation time: `2026-12-14T19:03:32.835Z`;
- observation time: `2026-12-14T19:03:00.000Z`;
- state: `pending`;
- payload version: `1`;
- synthetic marker: `true`.

The immediate duplicate-submit interaction test resulted in only one queue operation in both stores because the in-flight submission guard and existing queue identity prevented a second write.

Page/tab closure and reopening:

- reopened browser page showed `Browser offline`;
- `outbox` retained the operation;
- `observationQueue` retained the operation;
- state remained `pending`;
- operation ID remained unchanged.

Service-worker shell-cache cleanup:

- all `maternasense-shell-*` caches were deleted;
- after reload, the outbox and observation queue still contained the operation;
- no observation queue row was removed by cache cleanup.

## 7. Failure scenarios tested

| Failure scenario | Test result |
|---|---|
| Network unavailable | PASS — local queue accepted pending synthetic observation. |
| Duplicate repeated interaction | PASS — no duplicate operation was created. |
| Page refresh | PASS — unit/browser queue evidence. |
| Tab closure/reopening | PASS — Chromium context reopened and read the queue. |
| Application/page restart | PASS — module reload/unit test and browser reopen. |
| Service-worker cache cleanup | PASS — queue survived. |
| Interrupted IndexedDB transaction | PASS — both stores remained empty in unit simulation. |
| Unsupported payload version | PASS — queue rejected version `2`. |
| Non-synthetic payload | PASS — queue rejected. |
| Corrupt queue record | PASS — normalized and retained for manual review. |
| Network retry | PASS — operation ID and queue state preserved. |
| Lost server response | PASS — existing fake-server and unit test remains retryable. |
| Multiple observations | PASS — separate operation IDs for distinct payloads. |
| Existing online behavior | PASS — backend suite and existing frontend sync tests. |

## 8. Limitations

The following are explicitly not verified:

- real OS/browser power interruption;
- IndexedDB flush durability across an actual device power cut;
- physical tablet restart;
- real storage-quota exhaustion;
- browser-profile eviction or device wipe;
- multi-tab simultaneous writes;
- multi-device synchronization;
- server checkpoints or delta sync;
- production authentication or RBAC;
- clinical observation validation or clinical effectiveness;
- backup/restore of browser storage;
- real LAN failure and edge-server restart.

Browser evidence simulates network and page/tab interruption. It does not establish physical power-loss durability.

## 9. Safety boundaries

- No silent overwrite of observations.
- Append-only server observation behavior remains unchanged.
- Local creation time is separate from observation time.
- Payload and operation ID are preserved across retries.
- Pending observations are not presented as server-confirmed.
- Rejected/conflict/error/corrupt records remain visible or retained.
- No real patient identity or device identity assumptions were introduced.
- Synthetic marker is added to local observation payloads.
- No authentication, RBAC, schema, AI, upload, backup or multi-device implementation was added.

## 10. Modified files

### Frontend source

- `frontend/src/services/db.ts`
- `frontend/src/services/outbox.ts`
- `frontend/src/services/api.ts`
- `frontend/src/services/sync.ts`
- `frontend/src/pages/LabourCareGuide.tsx`

### Frontend tests

- `frontend/tests/offline.test.ts`

### Generated build output

- `frontend/dist/sw.js`
- `frontend/dist/index.html`
- `frontend/dist/assets/*`

### Report/evidence

- `research/STAGE37_OFFLINE_CAPTURE_IMPLEMENTATION_REPORT.md`
- `research/stage37_offline_capture_evidence/stage37_browser_persistence_test.py`
- `research/stage37_offline_capture_evidence/stage37_browser_results.json`
- `research/stage37_offline_capture_evidence/01_before_local_save.png`
- `research/stage37_offline_capture_evidence/02_pending_local_observation.png`
- `research/stage37_offline_capture_evidence/03_reopened_with_pending_queue.png`

No backend source, database, migration, seed, Docker, deployment, manuscript or previous-stage report was modified.

## 11. Preservation verification

Hashes recalculated after Stage37:

| Asset | SHA-256 | Result |
|---|---|---|
| Verified release ZIP | `F4A541351B423B9A77F1AEA19346A268C48BD67E6664A0C6C022DD3BD7FDE01A` | MATCH |
| `RELEASE_MANIFEST.md` | `BE317E23A0BD00973A482B8D383B0E90CBCD12EE34C12D710DD4916EDD2BDB6E` | MATCH |
| Stage20 database | `E3BA06536F7DBBA337DEE3C1C5F01B43660CE276ABB54C5CEE2D5DEFC5B970AA` | MATCH |
| Stage22 database backup | `E3BA06536F7DBBA337DEE3C1C5F01B43660CE276ABB54C5CEE2D5DEFC5B970AA` | MATCH |

No protected incident database was used or modified. No seed or migration was run. No existing evidence or Stage34–36 report was overwritten. No Git add, commit, reset, clean, rebase or push was performed.

## 12. Runtime validation verdict

```text
environment:
  docker: UNAVAILABLE — Docker command/daemon unavailable
  node: AVAILABLE — v24.8.0
  playwright: AVAILABLE — Chromium browser automation passed
  infra-tier: SKIPPED — no container infrastructure required
  browser-tier: PRIMARY(Chromium Playwright) — offline page/tab/restart/cache cleanup
startup: PASS — production preview returned HTTP 200
unit: PASS — 80 frontend tests, exit code 0
backend: PASS — 183 backend tests, exit code 0
build: PASS — TypeScript and Vite production build
browser-e2e: PASS — synthetic local observation persisted and reopened
physical-device: UNVERIFIED — no power-loss or tablet hardware testing
overall: PASS WITH DOCUMENTED LIMITATIONS
```
