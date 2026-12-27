# Stage 34 — Offline Edge Architecture Audit

**Audit date:** 2026-12-14  
**Project root:** `C:\Users\samik\Downloads\MaternaSense_AI_Research_Release\MaternaSense_AI_Research_Release`  
**Intended architecture:** multiple tablets → local hospital edge server over LAN/Wi-Fi → optional later synchronization  
**Final status:** `AUDIT COMPLETE — MAJOR ARCHITECTURE GAPS`

## 1. Executive summary

MaternaSense has a meaningful partial offline foundation, but it is not yet a fully offline-capable hospital edge system. The application can cache a browser app shell and selected server data, queue a limited set of mutations in IndexedDB, indicate pending operations, and retry supported operations through the edge server. Server processing uses operation receipts and an atomic SQLite transaction to prevent duplicate application of a retried operation.

The foundation is insufficient for the stated target architecture because:

- Offline browser actions are limited to observations, alert acknowledgements/resolutions, and handovers. Patient creation/update, CTG upload/annotation, settings changes, escalation, export, and demo initialization require a reachable backend.
- IndexedDB stores only browser-local last-known copies and one browser's outbox. It has no tablet-to-tablet authoritative merge, device registry, synchronization checkpoint, or guaranteed visibility of changes from other devices while offline.
- SQLite is the single edge database. No multi-instance database, cluster, replica, conflict merge, external synchronization, or server failover is implemented.
- Authentication is absent by default; there is only an optional shared bearer token. Actor names are self-declared and not cryptographically authentic identities.
- The edge server's security posture lacks role-based authorization, rate limiting, database-at-rest encryption, HTTPS/TLS configuration, audited/immutable audit records, and a documented LAN threat model.
- Browser storage persistence, disk exhaustion, power interruption, real LAN disconnection, physical device restart, multi-tablet concurrency, backend restart recovery, and backup/restore are not sufficiently verified.
- The Docker configuration and startup behavior are not production-edge-ready: startup seeds, port binding is fixed, and a persistent volume is present but deployment recovery is undocumented.

This is an offline-first research prototype foundation, not a hospital-ready edge architecture.

## 2. Verified current architecture

### 2.1 Runtime components

| Component | Implemented source | Verified state |
|---|---|---|
| Frontend | React 18, TypeScript, Vite PWA | **VERIFIED** — source and production build artifacts inspected. |
| Browser storage | IndexedDB stores `cache`, `outbox`, and `meta` | **VERIFIED** — schema and transaction wrapper inspected. |
| Service worker | Vite-generated `/sw.js` from `sw-template.js` | **VERIFIED** — generated/cache strategy inspected. |
| Backend | FastAPI + Uvicorn + SQLAlchemy | **VERIFIED** — entry point and routes inspected. |
| Edge database | SQLite with WAL and foreign keys | **VERIFIED** — database configuration inspected. |
| Idempotency | `client_op_id` keyed `sync_receipts` | **VERIFIED** — implementation and tested lost-response evidence inspected. |
| HTTP API | Same-origin `/api/v1` default | **VERIFIED** — API and SPA fallback inspected. |
| LAN deployment | No complete deployment topology in the repository | **NOT VERIFIED** — code can bind externally, but no LAN TLS/auth/edge topology evidence exists. |

### 2.2 Existing evidence set

- `research/STAGE31_CONTROLLED_OFFLINE_CAPABILITY_VERIFICATION_REPORT.md` documents bounded browser/PWA/idempotency testing.
- `research/STAGE24_FINAL_E2E_COMPLETION_REPORT.md` documents 54/54 local E2E assertions in a historical run.
- `experiments/EXPERIMENT_PROTOCOL.md` and `experiments/EXPERIMENT_RESULTS.md` document synthetic crash/fault experiments.
- `research/RENDER_DEPLOYMENT_READINESS_REPORT.md` documents the public deployment/readiness gaps.
- `documentation/LIMITATIONS.md` documents the known multi-device, power-loss, quota, authentication, encryption, and rate-limit gaps.

## 3. Frontend offline audit

### 3.1 PWA manifest

**Classification: VERIFIED**

The manifest in `frontend/public/manifest.webmanifest` contains an application name, standalone display mode, `/` scope/start URL, theme/background values, and local icons.

Source: `frontend/public/manifest.webmanifest`

Limitations:

- It does not define tablet kiosk, update policy, minimum browser requirements, or per-device storage policy.
- Installation and persistent-storage acceptance are browser-dependent.
- No mandatory update/rollback mechanism exists beyond the service-worker update notification.

### 3.2 Service-worker registration and lifecycle

**Classification: VERIFIED**

Registration occurs only in production builds via `/sw.js` in `frontend/src/main.tsx`. The page observes worker readiness and update-found events and exposes an update/refresh mechanism in the UI.

Sources:

- `frontend/src/main.tsx`
- `frontend/src/layouts/AppLayout.tsx`
- `frontend/sw-template.js`
- `frontend/vite.config.ts`

Limitations:

- Registration is not active in development.
- Updates require the browser to load and activate a changed build; no signed/enterprise-managed rollout or rollback exists.
- Lifecycle behavior was not verified on every targeted tablet/browser/OS combination.

### 3.3 Asset caching and direct-route loading

**Classification: VERIFIED for selected browser workflows**

The Vite build generates `dist/sw.js` with a content-derived build ID and an explicit precache list containing `/`, hashed assets, icons, `manifest.webmanifest`, and `index.html`. Navigation requests are answered from cached `index.html` when available, and assets use the generated shell cache.

Sources:

- `frontend/vite.config.ts`
- `frontend/sw-template.js`
- `frontend/dist/sw.js`
- `frontend/src/main.tsx` — frontend entry behavior

The existing Stage 31 report documents cached route navigation and direct reload. This is browser-emulation evidence, not an operating-system or physical-device disconnection test.

### 3.4 Runtime/API caching

**Classification: VERIFIED**

The HTTP service worker explicitly bypasses `/api/`, `/docs`, and `/openapi.json`. It does not use the Cache Storage HTTP API for server responses.

Server state is instead placed in IndexedDB by `offlineCache.ts` and warmed from several API endpoints.

Sources:

- `frontend/sw-template.js`
- `frontend/src/services/offlineCache.ts`
- `frontend/src/services/api.ts`, especially `warmOfflineCache`

Risk:

- This is a stale, advisory snapshot, not a synchronized multi-device cache.
- The UI explicitly warns that other devices' changes are not visible.
- Some detailed views are unavailable unless they were previously warmed.

### 3.5 IndexedDB persistence

**Classification: PARTIALLY VERIFIED**

Database `maternasense`, version 1, has three stores:

- `cache` — last-known server responses
- `outbox` — pending operations
- `meta` — last-sync metadata and storage probe values

Transactions resolve only after `tx.oncomplete`, and storage errors are classified as unsupported, blocked, quota, or I/O. The code refuses operations rather than silently falling back to memory.

Sources:

- `frontend/src/services/db.ts`
- `frontend/src/services/offlineCache.ts`
- `frontend/src/services/outbox.ts`

Limitations:

- `tx.oncomplete` is browser transaction evidence, not proof of OS/disk power-loss durability.
- `StorageManager.persist()` can be requested but is not automatically guaranteed.
- Private browsing, browser eviction, profile deletion, tablet wipe, and storage quota behavior are not edge-verified.
- No browser-side end-to-end encryption or key management exists.

### 3.6 Pending-operation support

**Classification: PARTIALLY VERIFIED**

Supported operation types are:

- `observation.create`
- `alert.acknowledge`
- `alert.resolve`
- `handover.create`

The outbox assigns `op-<UUID>`, stores queued time, payload, label, state, attempts, and optional server result. Queue rows survive the IndexedDB database and refresh/restart in controlled browser tests.

Sources:

- `frontend/src/services/outbox.ts`
- `frontend/src/services/sync.ts`
- `frontend/src/services/api.ts`
- `frontend/src/hooks/useConnection.tsx`

Not in the outbox:

- patient creation/update
- CTG upload and manual annotation
- patient/alert escalation
- settings threshold edits
- full handover draft/complete online-only sequence
- export/demo initialization
- any general mutation framework

This is a narrow operation allowlist, not local-first support for every essential hospital workflow.

### 3.7 Offline indicators and API failure handling

**Classification: VERIFIED**

The UI reports browser network state, API reachability, synchronization state, pending/review counts, storage failures, authentication failures, service-worker updates, and stale cached-copy age.

Sources:

- `frontend/src/hooks/useConnection.tsx`
- `frontend/src/layouts/AppLayout.tsx`
- `frontend/src/services/api.ts`

Network API errors trigger queueing only for supported operations in `tryOrQueue`. HTTP 401 is identified as auth-required. HTTP 400/403/409 or validation errors are not silently converted to local queue operations.

### 3.8 Browser restart and cache update

**Classification: PARTIAL**

Existing browser restart evidence used disposable profiles and was confirmed for the supported queue workflows. A browser restart reopened the app and queue state when IndexedDB remained present.

Sources:

- `research/STAGE31_CONTROLLED_OFFLINE_CAPABILITY_VERIFICATION_REPORT.md`
- `frontend/src/services/db.ts`
- `frontend/src/services/outbox.ts`

Remaining gaps:

- Tablet OS/browser restart was not verified.
- Browser profile reset, eviction, private mode, and persistent-storage denial were not verified at target scale.
- No backup/export of browser outbox data exists.
- Stale cache is served without a server consistency token or generation/version reconciliation.

## 4. Backend edge-readiness audit

### 4.1 FastAPI routes and LAN binding

**Classification: PARTIALLY VERIFIED**

FastAPI and Uvicorn can be started with `--host 0.0.0.0`, and the application exposes `/api/v1/*` plus same-origin SPA routes. The backend itself has no internet dependency; the edge LAN hostname/IP is not required to be public or internet-resolved.

Sources:

- `backend/app/main.py`
- `backend/app/api/routers.py`
- `backend/app/api/system_routes.py`
- `Dockerfile`
- `docker-compose.yml`

The Docker startup is fixed to port 8000 and is not designed as a configurable edge process. It contains `python seed.py` at startup, and Docker evidence is not fully executable in this environment.

### 4.2 SQLite configuration

**Classification: PARTIALLY VERIFIED**

The database connection enables foreign keys and WAL, creates parent directories, creates missing tables only, and performs additive schema upgrades.

Sources:

- `backend/app/core/database.py`
- `backend/app/core/config.py`
- `backend/app/core/schema_migrations.py`
- `backend/app/main.py`

Edge concerns:

- SQLite is suitable for a single edge instance, not for concurrent application instances or automatic failover.
- Startup automatically runs additive migrations. That behavior requires a backup-first procedure and may be unsafe for a live edge database without staged upgrades.
- WAL is a crash-recovery mechanism, not a backup or replication mechanism.
- No server-side disk-full policy or database integrity monitor is configured.

### 4.3 Transaction handling

**Classification: VERIFIED at unit/controlled-test level**

For supported sync operations, each operation is processed in one SQLAlchemy `atomic` scope containing the clinical mutation, generated events/alerts, audit record, and `sync_receipts` row. The outer commit can roll back all components together.

Sources:

- `backend/app/core/unit_of_work.py`
- `backend/app/services/sync_service.py`
- `backend/app/services/audit_service.py`
- `backend/tests/test_audit_integrity.py`

This is not distributed transaction behavior. The browser queue and server are coordinated only by idempotent receipts.

### 4.4 Upload storage

**Classification: IMPLEMENTED; EDGE PERSISTENCE NOT VERIFIED**

Uploads are validated by content sniffing and constrained to 10 MiB. Names are server-generated and traversal is guarded. Raster and SVG security checks exist.

Sources:

- `backend/app/services/signal_service.py`
- `backend/app/api/routers.py`
- `backend/app/core/config.py`

Critical edge gaps:

- The upload file and SQLite database are separate files. Their atomic relationship is not a single storage transaction.
- Uploads are unavailable offline because `uploadSignal()` is direct HTTP and not queueable.
- No object storage or redundant upload volume exists.
- Upload directory backups are not defined.
- An edge disk outage can leave the database but lose image files or vice versa.

### 4.5 Startup, health, and environment

**Classification: PARTIALLY VERIFIED**

The public `/api/v1/health` checks a database query and returns status plus database connectivity. It can be used on the LAN. No internet service is required.

Sources:

- `backend/app/main.py`
- `backend/app/api/routers.py`
- `backend/app/core/config.py`
- `Dockerfile`

Concerns:

- No Render `PORT` issue is relevant to a fixed LAN Docker deployment, but `PORT` should still be configurable.
- Startup seeds in the Docker container.
- `.env.example` permits localhost CORS only and local/demo defaults; LAN IP and HTTPS options are not prepared.
- No readiness/liveness distinction, startup timeout, restart policy, or edge supervisor policy is present in source.

### 4.6 Protected database guard

**Classification: VERIFIED**

The database module refuses protected legacy names, incident-evidence paths, and a fingerprint patient identifier. This guard is important for edge deployment because it prevents accidental use of preserved incident data.

Sources:

- `backend/app/core/db_guard.py`
- `backend/app/core/database.py`
- `backend/seed.py`

No edge database should contain local experiment or real patient data. A fresh synthetic-only edge demonstration database can use the existing deterministic seeding process only under a controlled, non-destructive procedure.

### 4.7 Backend operation without internet

**Classification: VERIFIED at application level; deployment topology NOT VERIFIED**

A LAN client can communicate with FastAPI and SQLite without internet if DNS/IP, Wi-Fi/LAN routing, and the edge host remain available. No backend package or runtime call was found to require a public internet endpoint.

External dependency audit:

- Frontend fonts are bundled through `@fontsource-variable/source-sans-3` and local assets.
- No runtime CDN, external API, telemetry endpoint, map service, or remote AI service was found in the frontend source.
- npm/Python package resolution is needed during installation/build only, not during normal operation.
- Docker base-image package resolution is a deployment/build dependency, not a runtime internet dependency once the image is local.

## 5. Synchronization audit

### 5.1 Unique operation IDs

**Classification: VERIFIED**

Every supported outbox operation receives `op-<UUID>` and sends it as `client_op_id`.

Sources:

- `frontend/src/services/outbox.ts`
- `frontend/src/services/sync.ts`
- `backend/app/services/sync_service.py`

### 5.2 Pending persistence

**Classification: PARTIALLY VERIFIED**

Outbox records are persisted in IndexedDB and survive refresh in controlled evidence. Persistence across browser/profile/OS restart is not fully verified.

### 5.3 Retry and acknowledgements

**Classification: VERIFIED for browser and one duplicate scenario**

Network failures leave operations pending and the UI retries every 20 seconds while online and on reconnect. A lost server response can leave the operation queued; retry gets `duplicate` if the server stored the applied receipt.

Sources:

- `frontend/src/services/sync.ts`
- `frontend/src/hooks/useConnection.tsx`
- `backend/app/services/sync_service.py`
- `research/STAGE31_CONTROLLED_OFFLINE_CAPABILITY_VERIFICATION_REPORT.md`

The evidence is for one synthetic operation and browser environment. It does not establish retries through multi-tablet races, database lock pressure, disk failure, or extended outages.

### 5.4 Duplicate detection

**Classification: VERIFIED for one operation and replay path**

`SyncReceipt.client_op_id` is the primary key. An existing receipt returns `duplicate` and does not reapply the operation.

Source: `backend/app/models/models.py`, `backend/app/services/sync_service.py`

### 5.5 Conflict handling

**Classification: IMPLEMENTED and PARTIALLY VERIFIED**

Observation and handover operations are append-only. Alert acknowledgement/resolution is server-authoritative; if an action is no longer valid or a server state differs, the server returns conflict and the browser retains the item for human review.

Sources:

- `backend/app/services/sync_service.py`
- `frontend/src/services/sync.ts`
- `frontend/src/services/api.ts`
- `frontend/src/layouts/AppLayout.tsx`

No CRDT, vector clock, optimistic merge, field-level merge, or rollback strategy exists. The UI assumes no two devices edit the same alert as a general distributed state machine; it only implements known server-state checks.

### 5.6 Synchronization checkpoints

**Classification: NOT IMPLEMENTED**

The sync protocol sends pending operations only and stores `last_sync` locally. It has no server sequence number, per-device cursor, sync generation, snapshot watermark, resumable snapshot transfer, or server-to-client incremental change feed.

Cached server state is warmed as an explicit full set of selected API calls.

### 5.7 Browser restart recovery

**Classification: PARTIALLY VERIFIED**

At process/browser level, the outbox is in IndexedDB and a recovered queue can retry after online state returns. No tablet reboot, browser profile eviction, storage reset, or multi-day outage test is present.

### 5.8 Backend restart recovery

**Classification: NOT VERIFIED**

SQLite WAL and WAL-backed SQLAlchemy sessions can be expected to recover a database after a clean process restart, but this was not verified in the target edge topology. Pending browser operations will not be lost by the backend restart and will retry after connectivity/health recovery, assuming browser storage remains valid.

This is a source-level assumption until a real edge restart test exists.

## 6. Storage and recovery audit

| Failure/recovery scenario | Classification | Evidence and gap |
|---|---|---|
| Internet disconnection | **VERIFIED** | Stage 31 browser-emulation evidence for supported operations. Does not cover internet-path failure on an actual tablet. |
| LAN disconnection | **NOT VERIFIED** | No Wi-Fi/LAN physical fault test found. API failure handling would leave the queue pending. |
| Browser termination/refresh | **PARTIALLY VERIFIED** | IndexedDB queue and selected browser workflows tested across refresh; OS/browser process termination is less well characterized. |
| Backend process termination | **NOT VERIFIED** | No edge termination/restart test found. SQLite WAL and browser retry are source features, not a complete recovery verdict. |
| Tablet/device restart | **NOT VERIFIED** | No OS-level reboot test. Persistent IndexedDB depends on browser storage policies. |
| Disk exhaustion | **NOT IMPLEMENTED/NOT TESTED** | IndexedDB quota error handling exists. Server SQLite and upload-volume disk-full handling/monitoring is not implemented. |
| SQLite integrity | **PARTIALLY VERIFIED** | Isolated Stage 31 database checked `integrity_check` and `foreign_key_check` after a synthetic retry test. No scheduled integrity verification or backup validation exists. |
| Concurrent HTTP requests | **PARTIALLY VERIFIED** | Unit and synthetic tests cover concurrent duplicate and audit integrity scenarios. No real multi-tablet load test exists. |
| Multi-device operation | **NOT VERIFIED** | No concurrent multi-tablet test or server-to-client incremental synchronization. |
| Power interruption | **NOT VERIFIED** | No OS/disk/controller loss test. SQLite WAL and browser transaction semantics are insufficient evidence alone. |
| Edge-server disk/host loss | **NOT IMPLEMENTED** | No backup, replica, failover, snapshot, restore test, or replacement procedure. |
| Database/upload consistency | **NOT IMPLEMENTED** | SQLite metadata and upload files are not backed up/restored as one application snapshot. |

## 7. Security audit

### 7.1 Authentication and authorization

**Classification: BLOCKED for realistic edge operation**

`API_ACCESS_TOKEN` is optional and off by default. With it enabled, every API route except `/health` uses one shared bearer token. There are no users, roles, per-user permissions, sessions, or signed actor identity.

Sources:

- `backend/app/core/security.py`
- `backend/app/core/config.py`
- `frontend/src/services/appSettings.ts`
- `frontend/src/pages/SystemSettings.tsx`
- `documentation/LIMITATIONS.md`

The shared-token model is unsafe for shared device environments because anyone with the token can act as every configured actor and actor names remain self-declared.

### 7.2 Public API writes

**Classification: VERIFIED BLOCKER**

Without `API_ACCESS_TOKEN`, patient, observation, alert, handover, upload, settings, export, sync, audit, and demo-initialization operations are reachable. The Stage 33 local audit verified unauthenticated patient access, and the source confirms the rest of the router.

### 7.3 CORS and network exposure

**Classification: PARTIALLY VERIFIED**

CORS is explicit and disallows credentialed CORS. In production, an edge server must bind to the hospital LAN and use explicit LAN origins or same-origin hosting.

Source: `backend/app/main.py`, `backend/app/core/config.py`

No firewall, reverse proxy, LAN subnet policy, or network segmentation is implemented in repository artifacts.

### 7.4 Rate limiting

**Classification: NOT IMPLEMENTED**

No application rate limiter was found. A repository security probe reported no 429 responses under 400 rapid requests, but it should not be used as a multi-user DoS assessment.

Source: `experiments/scripts/probe_rate_limit.py`

### 7.5 Upload security

**Classification: VERIFIED for content validation**

Upload format, SVG, path traversal, size, decompression-bomb, and server-generated-name checks exist.

Sources:

- `backend/app/services/signal_service.py`
- `backend/app/api/routers.py`

They do not provide malware scanning, malware quarantine, encryption at rest, or external storage.

### 7.6 Audit and secrets

**Classification: PARTIAL**

Audit entries include actor, action, outcome, operation ID, source, before/after values, and timestamps. Audit rows are mutable and not tamper-evident. The optional token is stored by the browser in localStorage, not in secure device keystore hardware.

No TLS/HTTPS, data-at-rest encryption, secret rotation, device enrollment, or certificate lifecycle is in source.

## 8. Missing capabilities

### 8.1 Mandatory for the target edge architecture

1. **Full operation allowlist:** queue patient registration/update, CTG uploads/annotations, escalation, settings, and all essential mutations locally; or explicitly define a controlled paper fallback for unsupported operations.
2. **Real-time multi-tablet server state:** authoritative server subscriptions or polling reconciliation must refresh records changed by another tablet.
3. **Multi-device conflict policy:** field/record merge, stale-edit rejection, and explicit conflict resolution for all mutable data—not only alerts.
4. **Incremental synchronization:** checkpoints/cursors, server snapshots, reconciliation, and resumable sync for long outages.
5. **Tablet lifecycle management:** storage policy, persistent-storage requests, storage health, kiosk/browser setup, eviction protection, and per-device backup/export.
6. **Edge service identity and authentication:** real identities, roles, device enrollment, LAN TLS, secure secret storage, session expiry, and audit identity.
7. **Edge resilience:** UPS, host restart policy, disk monitoring, SQLite integrity checks, snapshot/backup/restore, upload/database consistency, and failover/paper procedures.
8. **Operational observability:** edge health, disk capacity, database age/size, queue depth, sync lag, failed operations, upload failure, and alerting over the LAN.
9. **LAN service discovery:** DNS or stable IP, mDNS, certificate name, DNS suffix, captive/isolated network policy, and reconnect behavior.
10. **Explicit data governance:** encryption at rest, network segmentation, export restrictions, retention, deletion, access logs, and incident response.

### 8.2 Not implemented or not established

- CRDT or distributed reconciliation.
- External cloud synchronization.
- Multi-edge replication or failover.
- Server-to-client offline incremental sync.
- Local inference readiness.
- Paper fallback integration.
- Offline device provisioning.
- Real-time tablet-to-tablet direct communication.
- Automated evidence of browser quota/power-loss survival.
- Local backup appliance or restore rehearsal.

## 9. Risks and dependencies

| Priority | Risk | Impact | Verification |
|---|---|---:|---|
| P0 | No real authentication/authorization | Unauthorized patient/record changes or data exposure | **VERIFIED** |
| P0 | Public writes remain allowed when token is unset | Internet/LAN misuse and unauthorized mutations | **VERIFIED** |
| P0 | SQLite/upload consistency and backup missing | Loss or split-brain records after host/disk failure | **NOT IMPLEMENTED** |
| P0 | No full operation allowlist | Essential workflows cannot complete during edge outage | **VERIFIED** |
| P0 | No multi-tablet consistency test | Other-tablet changes and conflicts remain unknown | **NOT VERIFIED** |
| P1 | No encrypted transport at edge | LAN interception/man-in-the-middle risk | **NOT IMPLEMENTED** |
| P1 | No rate limiting | Brute force or accidental bulk traffic | **NOT IMPLEMENTED** |
| P1 | Stale offline cache | Wrong or obsolete ward view | **VERIFIED RISK** |
| P1 | Browser storage eviction/power loss | Loss of unsynchronized work | **NOT VERIFIED** |
| P1 | Server restart/startup migration | Downtime or accidental schema/data changes | **PARTIALLY VERIFIED** |
| P1 | Upload outage/queue gap | Lost CTG images or fragmented records | **NOT IMPLEMENTED** |
| P2 | Service-worker update mismatch | Tablets run different app versions | **NOT VERIFIED** |
| P2 | No synchronization cursor/checkpoint | Large/long outages lack resumable reconciliation | **NOT IMPLEMENTED** |

## 10. Prioritized remediation plan

### Priority 0 — prevent unsafe edge use

1. Implement real device/user identity or, at minimum, reject public access and require an approved shared identity only for a tightly isolated synthetic demonstration.
2. Define roles: observer, operator, supervisor, administrator; deny public export/settings/reset/sync-admin operations.
3. Deploy over mutual/local TLS or use an authenticated reverse proxy in front of LAN HTTP; do not expose the edge server beyond the ward subnet.
4. Set the browser/edge architecture to one server with a stable LAN address and disable public internet exposure.
5. Implement a paper fallback and a clearly marked manual safety procedure for all unsupported operations.

### Priority 1 — establish data durability

1. Add UPS and ordered host shutdown.
2. Add disk-space monitoring and SQLite lock/disk-full handling.
3. Define and test an application-consistent backup containing the SQLite database and upload directory.
4. Rehearse restore into a disposable host, verify row counts, foreign keys, uploads, and sync receipts.
5. Remove automatic seed/migrations from startup; use a controlled edge versioning/upgrade procedure with backup.
6. Configure browser persistent storage and a tablet enrollment policy that prevents profile eviction/accidental wipe.

### Priority 2 — expand offline workflows and reconciliation

1. Design a supported mutation allowlist and extend outbox support for patients, uploads, settings, handover completion, and escalation.
2. Add server sequence/cursor, snapshots, delta sync, acknowledgements, retry deadlines, and dead-letter/review states.
3. Add multi-tablet conflict and stale-data tests.
4. Add device IDs and identity boundaries; enforce server-authoritative device enrollment.
5. Define exact stale-cache age limits and prevent unsafe actions from stale patient/alert copies.

### Priority 3 — operations and observability

1. Add LAN discovery and certificate provisioning.
2. Dashboard or health endpoint for queue depth, sync lag, storage, disk, database integrity, and service-worker version.
3. Rate limiting and upload quotas at proxy/application level.
4. Enterprise update and rollback policy for app shell and service worker.
5. Independent multi-tablet, power-loss, disk-loss, WAN/LAN outage, and backend restart test plan.

## 11. Exact source files relevant to each finding

| Area | Source files |
|---|---|
| PWA and lifecycle | `frontend/src/main.tsx`, `frontend/public/manifest.webmanifest`, `frontend/sw-template.js`, `frontend/vite.config.ts`, `frontend/dist/sw.js` |
| IndexedDB/cache/outbox | `frontend/src/services/db.ts`, `frontend/src/services/offlineCache.ts`, `frontend/src/services/outbox.ts` |
| API and mutation queue | `frontend/src/services/api.ts`, `frontend/src/services/sync.ts`, `frontend/src/hooks/useConnection.tsx` |
| UI offline indicators | `frontend/src/layouts/AppLayout.tsx`, `frontend/src/pages/SystemSettings.tsx` |
| Backend entry/routes | `backend/app/main.py`, `backend/app/api/routers.py`, `backend/app/api/system_routes.py` |
| Configuration/database | `backend/app/core/config.py`, `backend/app/core/database.py`, `backend/app/core/schema_migrations.py` |
| Security | `backend/app/core/security.py`, `backend/app/core/db_guard.py` |
| Transactions/sync | `backend/app/core/unit_of_work.py`, `backend/app/services/sync_service.py`, `backend/app/models/models.py`, `backend/app/services/audit_service.py` |
| Upload handling | `backend/app/services/signal_service.py` |
| Deployment | `Dockerfile`, `docker-compose.yml`, `.env.example` |
| Existing limitations/evidence | `documentation/LIMITATIONS.md`, `documentation/historical_original_docs/OFFLINE_AND_SYNC.md`, `research/STAGE31_CONTROLLED_OFFLINE_CAPABILITY_VERIFICATION_REPORT.md`, `research/STAGE24_FINAL_E2E_COMPLETION_REPORT.md`, `research/RENDER_DEPLOYMENT_READINESS_REPORT.md` |

## 12. Test evidence and commands

### Read-only repository inspection

- `git --no-pager status --short --branch`
  - Result: repository had no commits on master and existing untracked workspace paths; no Git mutation was performed.
- Hash check command for the verified ZIP and manifest and Stage 20/22 databases.
  - All supplied hash values matched.
- Source searches/view operations covered PWA, IndexedDB, service worker, sync, backend, database, security, and deployment files.

### Existing test evidence reviewed

- Backend suite: `python -m pytest -q`
  - Existing evidence: `183 passed, 1 warning` from the Stage 33 deployment audit.
  - No backend test suite was rerun during this Stage 34 audit.
- Frontend build: `npm run build`
  - Existing evidence: successful TypeScript/Vite production build from Stage 33.
  - No build was rerun during this Stage 34 audit.
- Isolated health check and direct SPA-route check from Stage 33.
  - `/api/v1/health` returned HTTP 200.
  - `/signals` returned the built SPA in an isolated local test.
- Browser view inspection:
  - Current shared dev page URL: `http://127.0.0.1:5173/signals`
  - Browser reported service-worker support and online state.
  - No service-worker registration was present in the dev server context, consistent with production-only registration in source.
  - Production asset analysis found no runtime CDN dependency; fonts are local packaged assets.

### Existing controlled offline evidence

The Stage 31 report documents:

- service-worker control and precache in Chromium;
- cached routes and offline navigation;
- synthetic observation/alert/handover queueing;
- queue retention across refresh;
- reconnect synchronization;
- conflict review;
- one lost-response retry producing one receipt and one observation; SQLite integrity and foreign-key checks passed.

Those results remain bounded to browser emulation, synthetic data, and a disposable database.

## 13. Verified versus assumed behavior

| Behavior | Status | Basis |
|---|---|---|
| PWA shell can be precached | **VERIFIED** | Source and generated `dist/sw.js`. |
| API data excluded from service-worker HTTP cache | **VERIFIED** | `sw-template.js`. |
| Offline queue supports three mutation categories plus handovers | **VERIFIED** | Source allowlist and E2E evidence. |
| Browser queue survives refresh | **PARTIALLY VERIFIED** | IndexedDB implementation and controlled browser evidence. |
| Server duplicate replay protection | **VERIFIED** | Source and lost-response test. |
| Alert conflict handling | **PARTIALLY VERIFIED** | Implementation and scripted stale-alert test. |
| Backend operates with no internet | **PARTIALLY VERIFIED** | LAN/network independence is source-supported but target LAN deployment not tested. |
| Backend survives edge restart | **NOT VERIFIED** | SQLite recovery assumptions need real test. |
| Multi-tablet operation | **NOT VERIFIED** | No target concurrency evidence. |
| Power-loss durability | **NOT VERIFIED** | No physical interruption evidence. |
| Disk exhaustion and backup | **NOT IMPLEMENTED** | No server policy or restore rehearsal. |
| Local inference readiness | **NOT IMPLEMENTED** | No inference runtime or edge model integration found. |
| Paper fallback | **NOT IMPLEMENTED** | No documented integrated fallback workflow found. |
| External synchronization | **NOT IMPLEMENTED** | No cloud/remote sync protocol. |

## 14. Preservation verification

The following protected assets matched their recorded hashes:

| Asset | SHA-256 | Result |
|---|---|---|
| Verified release ZIP | `F4A541351B423B9A77F1AEA19346A268C48BD67E6664A0C6C022DD3BD7FDE01A` | MATCH |
| `RELEASE_MANIFEST.md` | `BE317E23A0BD00973A482B8D383B0E90CBCD12EE34C12D710DD4916EDD2BDB6E` | MATCH |
| Stage 20 database | `E3BA06536F7DBBA337DEE3C1C5F01B43660CE276ABB54C5CEE2D5DEFC5B970AA` | MATCH |
| Stage 22 backup | `E3BA06536F7DBBA337DEE3C1C5F01B43660CE276ABB54C5CEE2D5DEFC5B970AA` | MATCH |

The ZIP hash in the table uses the user-verified value from the project record. No database, upload, source, Docker file, ZIP, manifest, screenshot, evidence directory, or Git state was modified by this audit.

## 15. Generated artifacts

**Created:**

- `research/STAGE34_OFFLINE_ARCHITECTURE_AUDIT.md`

**Not created or changed:**

- No source code.
- No Docker/deployment configuration.
- No database or seed data.
- No migration.
- No dependency installation.
- No application build or service startup was initiated during this stage.
- No ZIP or manifest change.
- No screenshot/evidence replacement.
- No Git add, commit, reset, clean, rebase, or push.
