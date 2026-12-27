# Stage35A — Architecture Decision Closure and Implementation Readiness

**Audit date:** 2026-12-14  
**Project root:** `C:\Users\samik\Downloads\MaternaSense_AI_Research_Release\MaternaSense_AI_Research_Release`  
**Primary design:** `research/STAGE35_EDGE_ARCHITECTURE_DESIGN.md`  
**Final readiness status:** `READY WITH EXPLICIT PRECONDITIONS`

## 1. Executive summary

Stage35 contains a workable minimum-edge concept and preserves the existing PWA, IndexedDB, FastAPI, SQLite, `atomic` unit-of-work, and `SyncReceipt` foundations. It is sufficiently precise to proceed with controlled implementation planning, but it is not yet safe to implement or pilot as a clinical hospital system until authentication, device enrollment, LAN/TLS, role policy, backup ownership, and recovery objectives are closed.

The architecture can support the MVP in one SQLite-authoritative edge host. It should not be treated as multi-master or CRDT-based. Observations must remain append-only. Mutable resources require optimistic versions and explicit conflict handling. Browser state remains a durable intent/cache layer, never a second system of record.

The main implementation incompatibility is that the current prototype has no users, roles, server-issued devices, sessions, server sequences, entity versions, per-device checkpoints, upload outbox, or server-to-client delta protocol. The current shared bearer token and `X-Actor` text are explicitly not authentication.

## 2. Open-question closure register

Fourteen open decisions are identified from Stage35.

| # | Exact question | Why it matters | Alternatives | Recommended option | Decision owner | Status |
|---|---|---|---|---|---|---|
| 1 | Which local identity source will authenticate staff? | Every mutation needs a stable user identity and role. | A. Approved hospital OIDC/SSO. B. Local account database in FastAPI. C. Kiosk-only shared account. | Use a hospital or intranet OIDC/identity-provider integration when available; for an isolated pilot, use a locally managed identity service with short-lived sessions. Do not use the shared bearer token or self-declared names. | External/hospital IT; technical integration | **REQUIRES EXTERNAL DECISION** |
| 2 | Which local certificate authority and certificate lifecycle will protect the edge? | Tablets need stable HTTPS trust and device credential revocation. | A. Hospital PKI. B. Intranet CA. C. Per-host self-signed certificate. D. Plain HTTP. | Use a hospital PKI or managed local CA. Require HTTPS and managed certificate renewal. Optionally add mTLS after device identity is implemented. Plain HTTP is not acceptable. | External/hospital IT | **REQUIRES EXTERNAL DECISION** |
| 3 | Which tablet MDM and browser policy will manage devices/storage/updates? | Browser eviction, profile loss, certificate trust, kiosk mode, and app updates are operational controls. | A. Hospital MDM. B. OS-managed kiosk policy. C. Manually configured devices. | Require MDM/enterprise browser management for any real deployment. Standardize approved Chromium version, profile persistence, StorageManager policy, update/rollback, and certificate trust. | External/hospital IT and clinical operations | **REQUIRES EXTERNAL DECISION** |
| 4 | Which staff roles and route permissions are required? | Preventing unauthorized local writes depends on least privilege. | A. Minimal Observer/Operator/Supervisor/Admin. B. Ward-local custom roles. C. Shared operator role. | Adopt the Stage35 five-role model with the permission matrix, then add ward/patient scope later if required. No shared-identity exception for real clinical use. | External clinical/operations governance; technical implementation | **REQUIRES EXTERNAL DECISION** |
| 5 | Which LAN/VLAN/DNS/firewall topology will isolate the edge? | The server must be discoverable locally without public internet exposure. | A. Dedicated clinical VLAN plus internal DNS. B. Isolated subnet with fixed IP. C. Public internet reverse proxy. | Use a dedicated clinical VLAN, DHCP reservation or internal DNS name, local TLS certificate, deny internet egress, and prohibit direct public exposure. | External network team | **REQUIRES EXTERNAL DECISION** |
| 6 | What UPS runtime and controlled-shutdown threshold is required? | Power interruption can damage data or prevent a coherent snapshot. | A. Short ride-through for graceful shutdown. B. Multi-minute runtime. C. Longer runtime for backup/sync. | Require an UPS sized for at least 15 minutes beyond the approved orderly application/host shutdown time, with a trigger for process stop and SQLite snapshot. Exact runtime requires a site survey. | External facilities/operator; technical shutdown trigger | **REQUIRES EXTERNAL DECISION** |
| 7 | Which backup location and protection policy will be used? | Database, uploads, and receipts must be recoverable without exposure or cross-host copying. | A. Encrypted local backup appliance. B. Offline removable media under access control. C. Approved secure internal backup. D. Internet backup. | Use an encrypted local/offline backup target on separate media and access control. Do not use public cloud storage unless separately approved. | External data governance and IT operations | **REQUIRES EXTERNAL DECISION** |
| 8 | What RPO/RTO, backup frequency, and audit retention are required? | Recovery design depends on acceptable lost work and downtime. | A. 5–15 minute RPO and hourly restore. B. 1-hour RPO. C. 24-hour RPO. | Recommended MVP: 15-minute SQLite snapshot/WAL backup interval and daily full snapshot, with RTO of 60 minutes for the synthetic pilot. Ratify exact values externally. | External clinical operations/data governance | **REQUIRES EXTERNAL DECISION** |
| 9 | Is external synchronization permitted, and by what destination? | External sync changes the threat model and record ownership. | A. Disabled. B. Approved connector to an internal regional service. C. Public cloud sync. | Disable external sync for the MVP. If later approved, use a separate connector with allowlisted destination, separate credentials, and no effect on LAN liveness. | External hospital/data-governance decision | **REQUIRES EXTERNAL DECISION** |
| 10 | Which local AI modules, hardware, and model status are approved? | AI can consume resources and must not become a clinical dependency. | A. No AI in MVP. B. Local CTG/OCR/speech experimental service. C. Cloud AI. | Keep all AI out of the MVP. Future modules are edge-local, isolated, and experimental; do not use cloud APIs. | External model governance and hardware decision | **BLOCKED** |
| 11 | Which CTG upload/annotation workflow is essential and permitted? | Upload and manual annotation currently lack a queue and can be a physical/data-integrity boundary. | A. View/upload only while connected. B. Upload queue and metadata in device. C. Paper-only fallback. | Minimum safe decision: keep CTG image upload LAN-only with paper/manual fallback until upload outbox and dual database/file recovery exist. | External clinical operations/data governance | **REQUIRES EXTERNAL DECISION** |
| 12 | May a patient be created or provisionally identified offline? | Offline patient identity is the main risk for duplicated or orphan records. | A. Provisional server-issued IDs by edge. B. Pre-provisioned patient registry. C. Client-generated identity. | Never allow client-generated canonical identities. Pre-provision patients while connected or use server-issued provisional IDs only when the edge is connected; offline creation is not an MVP capability. | Technical recommendation; external policy confirmation | **RESOLVED** |
| 13 | Is browser storage considered sufficient confidentiality and persistence? | IndexedDB is not an authenticated encrypted vault and browser eviction remains possible. | A. Rely on platform/browser storage. B. Add MDM disk encryption and secure profile. C. Avoid persistent clinical content offline. | Require MDM/device full-disk encryption and persistent browser profiles. Do not claim browser IndexedDB is encrypted or power-loss durable. | External data governance plus MDM | **REQUIRES EXTERNAL DECISION** |
| 14 | Is ordinary append-only audit sufficient or is signed/tamper-evident audit required? | The current audit table is mutable and should not be misrepresented. | A. Append-only application audit. B. Signed checkpoints/export. C. Cryptographic tamper-evidence. | MVP requires server-enforced append-only mutation rules and protected export. Signed export/checkpoints may be added later. Cryptographic tamper-evidence is not required unless hospital policy explicitly requires it. | Technical recommendation; external audit requirement | **RESOLVED** |

### Closure summary

- **Open questions considered:** 14.
- **Technically resolved:** 2 (`#12`, `#14`).
- **Resolved with a strong technical recommendation but requiring external confirmation:** 10 (`#1`–`#9`, `#13`).
- **Blocked on external governance/model decisions:** 2 (`#10`, `#11`).
- **Total exact choices recommended:** 14.

## 3. Architecture consistency review

### 3.1 Tablet identity and patient association

**Finding:** not internally complete as written.

Stage35 defines a client device and user identity but does not distinguish ward scope, assigned patient scope, and server-issued identity from local storage. The current code stores `maternasense_device_id` in localStorage and the browser, and sync payloads send `device_id` with no server enrollment check.

Required closure:

- `device_id` must be issued and registered by the edge.
- `user_id` comes from an authenticated session, never `X-Actor` or operator name.
- `patient_id` must refer to an edge patient record.
- Ward/patient authorization must be server-enforced.
- Browser local device state cannot prove device trust.

### 3.2 Local authentication and session expiry

**Finding:** the design is consistent only if offline authentication is bounded.

Do not implement “offline mode means ignore auth.” Use a short-lived signed or server-issued offline session token and a grace policy. The tablet may allow already-authorized, locally rendered workflows while disconnected from the edge; it must refuse to accept a mutation once storage, certificate, device, or session validity is outside policy.

The current prototype has no session/revoke service and stores an optional token in localStorage. This must change before implementation.

### 3.3 Edge-server authority

**Finding:** consistent with the existing implementation.

One SQLite instance remains server-authoritative. The browser is a cache/outbox. FastAPI must own patient identity, mutable state, sequence, receipts, audit, and sync checkpoints. No browser cache or outbox is authoritative.

### 3.4 Offline observation capture

**Finding:** consistent in principle, but patient enrollment policy is required.

The existing `submitObservationOrQueue` supports observation operations and stores an operation ID. It must retain the original `recorded_at`, `recorded_by`, patient ID, payload hash, and server checkpoint/version. Observations remain append-only.

New observations should only target a server-known patient ID. Offline patient creation is excluded from the MVP.

### 3.5 Operation IDs and idempotency

**Finding:** compatible, with one format and binding correction.

Existing IDs match `op-<UUID>`. It is internally sufficient if server-issued device binding is added. Stage35's proposed `op:<device>:<ULID>` contains `:` and is already accepted by Pydantic because the regex allows colon. If it is adopted, exact canonical payload hash and `device_id` binding must be added.

Recommended ID rule:

- generated once by the registered browser/app instance;
- `op-<UUIDv7>` for MVP compatibility;
- immutable across retries and browser restarts;
- payload hash stored with the outbox row;
- receipt bound to device, user, operation ID, and payload hash;
- mismatch with a reused ID is a hard quarantine/security event.

### 3.6 Acknowledgement semantics

**Finding:** mostly consistent, but conflict with current `SyncReceipt.status` metadata.

Current `SyncReceipt.status` permits the comment meaning `applied | conflict | rejected`, and rejected operations are not receipted. Stage35 defines a duplicate and a batch result `rejected`; it should clarify that a server rejection is not an idempotency receipt unless the same validation outcome is intentionally persisted. Recommended split:

- applied/conflict receipts are durably stored;
- rejected operations are stored in an explicit `operation_outcomes` review table or are identified as non-receipted validation outcomes;
- retrying a corrected operation uses a new operation ID or explicit correction policy;
- a batch response always contains one outcome for every operation.

### 3.7 Multi-device synchronization

**Finding:** missing in current code and a necessary Stage35 extension.

Existing sync sends from a browser and receives duplicate/applied/conflict/rejected. It has no server sequence, checkpoint, entity version, or server-to-device delta. Multi-device cache visibility must be solved before implementation is called complete.

A server change journal is required. Tablets request changes with opaque per-device checkpoints. Independent observations from two tablets do not conflict by replacing data; they append separate observations.

### 3.8 Conflict resolution

**Finding:** append-only observations are safe; mutable state is only partially defined.

Observations never silently overwrite. Alert acknowledgement/resolution currently uses server state and returns conflict. Patient updates and corrections need versions and explicit policies. No CRDT or last-write-wins behavior is compatible with this architecture.

Corrections must create a new correction record. Withdrawn or superseded records remain traceable.

### 3.9 SQLite transactions

**Finding:** compatible with the existing `atomic` unit-of-work.

Each operation transaction can include the mutation, receipt, audit, and generated server sequence. Batch operations remain independent. Existing non-sync route callers may commit outside `atomic`; those routes need an implementation review before being included in offline workflows.

Recommended SQLite settings for a single edge host:

- bounded busy timeout;
- foreign keys on every connection;
- explicit synchronous/WAL policy decided for host/UPS;
- one application process instance until HA is separately designed;
- disk-full readiness checks before writes.

### 3.10 Backup and restore

**Finding:** Stage35 is conceptually consistent but currently unsupported.

No backup agent exists. The restore procedure must coordinate SQLite and upload volume. A stopped-process or SQLite backup API snapshot is required. The tablet checkpoint may need a global snapshot epoch to prevent stale caches after restore.

Before restore promotion:

- database integrity and foreign-key checks must pass;
- upload metadata/file checksums must match;
- server sequence and sync receipts must be coherent;
- pending operations from tablets must be reconciled against restored state;
- restore must not discard a newer database silently.

### 3.11 Upload storage

**Finding:** Stage35 is compatible but upload durability remains separate from SQLite.

Existing upload validation is reusable. The server metadata and file write are not a database transaction. Future implementation needs an upload operation ID, state, checksum, and reconciliation process.

### 3.12 Network interruption and recovery

**Finding:** consistent with a temporary browser and edge outage, with two corrections.

- Internet loss must not affect LAN health or normal browser sync.
- LAN loss must leave already queued operations pending and must not change them to a server acknowledgement.
- Edge restart must not affect outbox operation IDs.
- External sync is not a prerequisite for local operation.

### 3.13 Local AI availability

**Finding:** consistent and correctly separated.

No essential operation should depend on AI. AI outputs need separate tables/objects and human acceptance. OCR/speech/text results must never silently become observations.

## 4. Existing implementation compatibility

### 4.1 Reuse list

- `frontend/src/services/db.ts`
- `frontend/src/services/outbox.ts`
- `frontend/src/services/sync.ts`
- `frontend/src/services/api.ts` queue-aware methods
- `frontend/src/hooks/useConnection.tsx`
- `frontend/src/layouts/AppLayout.tsx`
- `frontend/sw-template.js`
- `frontend/vite.config.ts`
- `frontend/src/main.tsx`
- `backend/app/core/unit_of_work.py`
- `backend/app/services/sync_service.py`
- `backend/app/models/models.py`
- `backend/app/core/db_guard.py`
- `backend/app/services/signal_service.py`
- `backend/app/services/audit_service.py`
- `backend/app/main.py`

### 4.2 Required modifications

| Area | Existing file/component | Required change |
|---|---|---|
| Authentication | `backend/app/core/security.py` | Replace optional shared token with authenticated user/device/session dependencies. |
| Browser credentials | `frontend/src/services/appSettings.ts` | Remove long-lived token from localStorage and bind UI to authenticated session. |
| Sync request | `backend/app/api/system_routes.py` | Add user/device/session, batch ID, payload hash, base sequence and base version. |
| Sync frontend | `frontend/src/services/sync.ts` | Add checkpoints, payload hash, mismatch handling, bounded backoff and partial acknowledgements. |
| Outbox | `frontend/src/services/outbox.ts` | Add payload hash, server sequence, entity version, review state and upload linkage. |
| IndexedDB | `frontend/src/services/db.ts` | Schema migration, new stores for server state and upload outbox; preserve existing outbox. |
| API mutations | `frontend/src/services/api.ts` | Extend queue allowlist or explicitly mark unsupported operations. |
| Sync server | `backend/app/services/sync_service.py` | Bind device/user, add payload hash, sequence and change journal. |
| Server models | `backend/app/models/models.py` | Add users, roles, devices, sessions, checkpoints, change journal, entity versions and upload state. |
| Audit | `backend/app/services/audit_service.py` | Add authenticated actor/device/session, sequence and protected append semantics. |
| Upload | `backend/app/services/signal_service.py`, `backend/app/api/routers.py` | Add operation/upload state, checksums and retry-safe commit. |
| Startup | `backend/app/main.py`, `Dockerfile`, `backend/app/core/schema_migrations.py` | Separate migration/startup; remove automatic seeding and fixed start assumptions. |
| UI | `AppLayout.tsx`, `SystemSettings.tsx`, pages | Show enrolled identity/device, stale state, oldest pending, review/conflict and storage failure. |

### 4.3 Missing components

- identity provider or local user/session service;
- role and permission middleware;
- registered-device/certificate model;
- server change journal and per-device checkpoint;
- entity version fields;
- server-to-client delta API;
- payload hash and payload-mismatch handling;
- upload outbox/checksum/reconciliation;
- backup agent and restore validation;
- disk/readiness/backup health endpoints;
- LAN certificate configuration;
- rate limiting;
- external sync connector (optional/future);
- local AI isolation (optional/future).

### 4.4 Unsupported Stage35 assumptions

- “browser restart is safe” is only partial evidence today.
- “persistent storage” is requested but browser-granted persistence is not guaranteed.
- “server delta” is not present.
- “device certificate” cannot be assumed to exist in the PWA; browser/device key handling requires a platform design.
- “offline auth grace” is not implemented.
- “full essential mutation allowlist” is not present.
- “CTG upload queue” is not present.
- “backup restore” is not present.
- “no internet dependency” is true for runtime code, but LAN DNS/TLS deployment has not been implemented.
- “one edge process” is compatible with current SQLite, but startup migrations and backup coordination are not.

## 5. Eventual database changes

At minimum add or modify:

- `users` and `roles` plus role/permission joins;
- `devices` and `device_sessions`;
- `sync_receipts`: authenticated `user_id`, `payload_hash`, `base_status/base_version`, `server_sequence`, `received_at`, `receipt_id`;
- `server_change` or `change_journal`: sequence, entity type/id, operation ID, event type, payload/tombstone;
- `device_checkpoints`: device ID, user/ward scope, checkpoint, last sync;
- optimistic version fields on mutable patient/alert/config/observation-correction entities;
- `upload_operations` and upload chunks/files metadata;
- `backup_snapshots` and integrity/restore history;
- `audit_log`: `actor_user_id`, `actor_role`, `device_id`, `device_session_id`, `server_sequence`;
- `operation_outcomes` for rejected and error outcomes if they are retained for review and retries;
- `paper_fallback_events` only if the approved fallback workflow requires electronic reconciliation.

No migration or seed change is made in this stage. Future migrations must be additive-first and backup-first, and must refuse preserved/protected database paths.

## 6. Eventual API and frontend changes

### API

- `POST /auth/session`, device enrollment/session endpoints;
- `POST /sync/batch` with payload hash/checkpoint/session metadata;
- `GET /sync/delta` or snapshot endpoint;
- `GET /sync/checkpoints`/device status;
- upload begin/chunk/commit/status endpoints;
- conflict review endpoints;
- `GET /health/live`, `/health/ready`, `/health/edge`;
- restricted backup status endpoints for administrators;
- permission checks on every existing route;
- explicit server sequence in mutation responses.

### Frontend

- authenticated session/device status;
- stale cache age and server sequence;
- pending/rejected/conflict counts with bounded queue actions;
- offline patient enrollment policy;
- storage and persistent-storage indicators;
- conflict review and discard policy;
- upload pending/retry/quarantine states;
- paper-fallback banner and reconciliation action;
- no hidden automatic write of self-declared names.

## 7. Safe implementation sequence

### Stage 0 — Closure and isolated edge baseline

**Objective:** establish exact identity/network/backup scope and a synthetic LAN edge.

**Likely files/modules:** `.env` profiles, FastAPI config, Docker/config docs; no protected database.

**Database implications:** disposable synthetic SQLite only.

**API implications:** health profile and no public write in a synthetic pilot.

**Frontend implications:** app remains same-origin; configure edge hostname and stale-state copy.

**Security implications:** external decisions in table 2, network policy, local TLS, role model.

**Automated tests:** configuration, protected-database guard, health and CORS tests.

**Failure-injection:** internet loss, LAN loss, invalid certificate, unregistered device.

**Acceptance:** approved LAN/TLS/auth/backup boundaries; no real or incident data.

**Rollback/preservation:** backup config only; no source/schema/data changes in this stage.

### Stage 1 — Edge process, startup and readiness

**Objective:** make the edge process start, stop and report write readiness predictably.

**Likely files:** `backend/app/main.py`, `backend/app/core/config.py`, `backend/app/core/database.py`, `backend/app/core/schema_migrations.py`, `Dockerfile`, `docker-compose.yml`.

**Database implications:** explicit migration state and backup metadata only after Stage0 approval.

**API implications:** liveness/readiness/edge health endpoints.

**Frontend implications:** display edge readiness only, not an internet status.

**Security implications:** fixed port, LAN binding, token-free public-write protection; remove startup reseed.

**Automated tests:** startup, clean restart, disk readiness, DB integrity, upload-directory writable.

**Failure-injection:** hard process kill, disk full, missing upload directory, interrupted migration.

**Acceptance:** no write readiness unless DB/upload state is safe; no seed or protected DB access.

**Rollback:** maintain prior container/image and database snapshot; no destructive reset.

### Stage 2 — Identity, device and role foundations

**Objective:** remove anonymous API writes and self-declared actor identity.

**Likely files:** `backend/app/core/security.py`, `routers.py`, `system_routes.py`, `appSettings.ts`, settings page.

**Database implications:** users, roles, permissions, devices, sessions, audit actor IDs.

**API implications:** session/device enrollment and authorization dependencies.

**Frontend implications:** login/device status, logout/session expiry and role-based UI.

**Security implications:** HTTPS/mTLS or equivalent device proof, CSRF/session policy, revocation, no shared token.

**Automated tests:** valid/invalid/expired session, wrong role, wrong ward, unknown device, revoked device.

**Failure-injection:** edge restart with active sessions, certificate expiration, revoke while sync is active.

**Acceptance:** every mutating API route requires authenticated user plus registered active device.

**Rollback:** disable only a synthetic build; preserve audit and users; do not revert by exposing anonymous write.

### Stage 3 — Outbox hardening and complete MVP operation scope

**Objective:** make safe local operations durable and eliminate false saves.

**Likely files:** `db.ts`, `outbox.ts`, `api.ts`, `sync.ts`, UI pages.

**Database implications:** IndexedDB schema v2 with cache/server-state/upload stores and payload hashes.

**API implications:** new operation allowlist and payload contracts.

**Frontend implications:** pending/oldest queue, stale cache, storage failure, paper fallback.

**Security implications:** queued data scoped to enrolled device/user, no cache cleanup of outbox.

**Automated tests:** unit tests for outbox and storage errors; browser tests for refresh and browser termination.

**Failure-injection:** quota, profile reset, browser termination after write, corrupted cache, expired auth.

**Acceptance:** no supported mutation disappears from queue and no false saved status appears.

**Rollback:** keep schema migration non-destructive and leave the prior outbox untouched.

### Stage 4 — Sync receipts, checkpoints and delta reconciliation

**Objective:** provide recoverable no-duplicate multi-tablet synchronization.

**Likely files:** `sync.ts`, `sync_service.py`, `system_routes.py`, `models.py`, `unit_of_work.py`.

**Database implications:** payload hash, server sequence, change journal, per-device checkpoint, entity version.

**API implications:** batch/session metadata, partial result contract, delta/snapshot endpoints.

**Frontend implications:** checkpoint persistence and acknowledged/unacknowledged/result handling.

**Security implications:** device/user payload binding and mismatch quarantine.

**Automated tests:** concurrent duplicate, lost response, partial batch, stale version, restart in sync.

**Failure-injection:** TCP response loss, process kill after commit, process kill before commit, 2-tablet concurrency.

**Acceptance:** one observation per operation, no silent overwrite, all unacknowledged operations remain pending.

**Rollback:** maintain old sync endpoint during migration behind compatibility flag; do not disable receipts or destructive reset.

### Stage 5 — Upload durability and offline scope decision

**Objective:** either add a durable upload queue or formally keep uploads LAN-only with fallback.

**Likely files:** `signal_service.py`, `routers.py`, `api.ts`, signal page.

**Database implications:** upload operation state/checksum/chunk and file metadata.

**API implications:** durable upload start/commit/status endpoints.

**Frontend implications:** pending/upload conflict/quarantine UI.

**Security implications:** encrypted storage policy, upload permissions, malware/quarantine policy.

**Automated tests:** duplicate commit, interruption, checksum mismatch, metadata/file mismatch, disk full.

**Failure-injection:** server restart, browser termination, partial file upload, restore mismatch.

**Acceptance:** no false upload success and no orphan metadata/file pair without review.

**Rollback:** retain existing one-shot upload endpoint and disable queue UI until upload queue is proven.

### Stage 6 — Backup, restore and UPS

**Objective:** ensure application-consistent recovery.

**Likely files:** new backup/restore modules and edge operations docs; controlled changes to startup/migration and readiness.

**Database implications:** snapshot manifest, upload checksum, sequence/receipt integrity and restore history.

**API implications:** administrator-only backup status and restore verification; no public restore.

**Frontend implications:** backup age and storage/edge readiness status.

**Security implications:** encrypted backups, separate backup credentials, protected restore approval.

**Automated tests:** snapshot, checksum, restore, foreign-key/integrity checks, sequence/receipt consistency.

**Failure-injection:** power loss, restore over newer data, missing upload, corrupted snapshot.

**Acceptance:** restore drill passes using synthetic/disposable data and documented RPO/RTO.

**Rollback:** preserve original database and upload volume unchanged; restore only to isolated host.

### Stage 7 — AI isolation (optional)

**Objective:** add local experimental model modules after foundations are accepted.

**Likely files:** new model service/inference adapter and AI result tables; no changes to clinical observation writes.

**Database implications:** model metadata, predictions, provenance and human review.

**API implications:** separate `/ai/*` endpoints with role and model status.

**Frontend implications:** clearly labelled experimental result and accept/reject flow.

**Security implications:** no cloud dependency, model artifacts protected, no AI actor identity mistaken for clinician.

**Automated tests:** unavailable model, invalid output, timeout, model mismatch, human override.

**Failure-injection:** model process crash, GPU/disk failure, stale model artifact.

**Acceptance:** manual workflows continue; no AI result becomes a clinical observation or alert automatically.

**Rollback:** disable AI endpoints/process and preserve clinical workflow.

## 8. Mandatory safety properties

### 8.1 No lost acknowledged observations

An operation may leave the outbox only after `applied` or matching `duplicate` receipt. Network or response loss leaves it pending. A matching server receipt is required.

### 8.2 No duplicate observations

Primary-keyed receipts prevent repeated application. Payload hash and operation/device/user binding prevent false duplicate or ID reuse.

### 8.3 No silent overwrite

Observations are append-only. Corrections create correction records. Alerts use server-authoritative state and conflict review. Mutable entities require versions and explicit resolution.

### 8.4 Recoverable interrupted sync

Batch, response, process, browser and edge restart recovery must preserve operation IDs and server checkpoints. Partial batch results are processed independently.

### 8.5 Explicit conflicts

Conflict/rejected/error states remain visible and actionable. No automatic discard of clinical data.

### 8.6 Unauthorized writes

No mutating route may be reachable without authenticated user and active enrolled device. Role and ward/patient scope must be server-enforced.

### 8.7 No reseeding

Production and edge startup must not call `seed.py` or destructive reset. Demo initialization must remain disabled outside isolated synthetic environments.

### 8.8 Verifiable backup and restore

Backups include database, uploads, receipts, sequence, audit and manifest/checksums. Restore must run integrity and consistency tests before promotion.

### 8.9 Offline operation

Essential MVP operations continue over local LAN even if internet is lost. If LAN/edge/storage is unavailable, operations are queued only when they can be durably stored or routed to paper fallback.

### 8.10 Evidence boundary

- Browser/network simulation establishes software behavior only.
- Physical tablet reboot, UPS/power cut, disk failure, and hospital LAN behavior require a real or controlled laboratory test and remain unverified until executed.
- Synthetic database and test-only evidence does not establish clinical effectiveness or regulatory readiness.

## 9. Readiness decision and preconditions

`READY WITH EXPLICIT PRECONDITIONS`

Implementation may begin only as a synthetic/disposable Stage0–1 baseline. Clinical/edge implementation stops before authentication and write activation until the listed external decisions are available.

### Preconditions for implementation stages

| Stage | Preconditions |
|---|---|
| Stage0 | Organization identity source or explicit isolated account model; network owner; edge hostname/certificate plan; backup owner; RPO/RTO direction. |
| Stage1 | Stable LAN deployment profile; no public write; no seed startup; TLS plan; disk/UPS policy. |
| Stage2 | Exact staff roles, identity provider, tablet ownership, device enrollment and revocation policy. |
| Stage3 | Approved in/out-of-scope operation allowlist, MDM/browser persistence decision and paper fallback. |
| Stage4 | Payload canonicalization, entity version policy, checkpoint retention, conflict review policy. |
| Stage5 | CTG upload/annotation workflow decision and data governance approval. |
| Stage6 | UPS runtime, backup location, retention, restore approval and RPO/RTO exact values. |
| Stage7 | AI governance, hardware, model validation and no-clinical-decision policy. |

## 10. Compatibility findings and blockers

### Existing architecture incompatibilities

1. `API_ACCESS_TOKEN` is optional and is not authentication.
2. `X-Actor` is self-declared and `actor_identity=self_declared`.
3. `device_id` is randomly stored in browser localStorage and not enrolled.
4. Sync supports only four operation types and no patient-create or upload queue.
5. No server sequence/change journal/per-device checkpoint exists.
6. No entity versions or server-to-client delta reconciliation exist.
7. `SyncReceipt.status` comments include rejected but rejected operations are not receipted.
8. Startup may call seed and additive migrations; edge startup needs separation and backup.
9. SQLite and uploads are separate without a tested snapshot/restore coordinator.
10. No LAN TLS, PKI, mTLS, MDM, role service, rate limiter or session revoke list exists.
11. No external sync connector exists and none is required for the MVP.

### Remaining blockers

- hospital identity source and staff role confirmation;
- LAN/VLAN/TLS/certificate/network ownership;
- MDM/tablet persistence policy;
- CTG upload/paper-fallback policy;
- backup location/RPO/RTO/retention approval;
- decision to disable external sync for MVP;
- decision on backup/audit integrity minimum.

## 11. Preservation and evidence verification

No implementation activity was performed.

Rechecked project state and preserved artifact hashes:

- Verified ZIP: `F4A541351B423B9A77F1AEA19346A268C48BD67E6664A0C6C022DD3BD7FDE01A`
- `RELEASE_MANIFEST.md`: `BE317E23A0BD00973A482B8D383B0E90CBCD12EE34C12D710DD4916EDD2BDB6E`
- Stage20 database: `E3BA06536F7DBBA337DEE3C1C5F01B43660CE276ABB54C5CEE2D5DEFC5B970AA`
- Stage22 backup: `E3BA06536F7DBBA337DEE3C1C5F01B43660CE276ABB54C5CEE2D5DEFC5B970AA`

No database, source, migration, seed, test, Docker, environment, screenshot, ZIP, manifest, evidence directory or manuscript was modified.

No Git mutation was performed. Git remains an existing repository state with no commits and no project-specific mutation added by this stage.

## 12. Exact files inspected

- `research/STAGE35_EDGE_ARCHITECTURE_DESIGN.md`
- `research/STAGE34_OFFLINE_ARCHITECTURE_AUDIT.md`
- `research/STAGE31_CONTROLLED_OFFLINE_CAPABILITY_VERIFICATION_REPORT.md`
- `research/RENDER_DEPLOYMENT_READINESS_REPORT.md`
- `frontend/src/main.tsx`
- `frontend/public/manifest.webmanifest`
- `frontend/sw-template.js`
- `frontend/vite.config.ts`
- `frontend/src/services/db.ts`
- `frontend/src/services/outbox.ts`
- `frontend/src/services/offlineCache.ts`
- `frontend/src/services/sync.ts`
- `frontend/src/services/api.ts`
- `frontend/src/services/appSettings.ts`
- `frontend/src/hooks/useConnection.tsx`
- `frontend/src/layouts/AppLayout.tsx`
- `frontend/src/pages/SystemSettings.tsx`
- `backend/app/main.py`
- `backend/app/core/config.py`
- `backend/app/core/database.py`
- `backend/app/core/security.py`
- `backend/app/core/db_guard.py`
- `backend/app/core/unit_of_work.py`
- `backend/app/core/schema_migrations.py`
- `backend/app/models/models.py`
- `backend/app/services/sync_service.py`
- `backend/app/services/audit_service.py`
- `backend/app/services/signal_service.py`
- `backend/app/api/routers.py`
- `backend/app/api/system_routes.py`
- `backend/seed.py`
- `backend/requirements.txt`
- `.env.example`
- `Dockerfile`
- `docker-compose.yml`
- `documentation/LIMITATIONS.md`
- `documentation/historical_original_docs/OFFLINE_AND_SYNC.md`

No read-only browser test was required for this decision review. Existing browser evidence was used without new browser mutation.
