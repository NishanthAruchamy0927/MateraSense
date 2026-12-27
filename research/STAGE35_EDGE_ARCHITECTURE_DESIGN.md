# Stage 35 — Evidence-Based Edge Architecture Design

**Audit date:** 2026-12-14  
**Project root:** `C:\Users\samik\Downloads\MaternaSense_AI_Research_Release\MaternaSense_AI_Research_Release`  
**Primary input:** `research/STAGE34_OFFLINE_ARCHITECTURE_AUDIT.md`  
**Final status:** `DESIGN COMPLETE WITH OPEN QUESTIONS`

## 1. Executive summary

This stage defines an implementable, minimum viable hospital-edge architecture that retains the existing React PWA, IndexedDB outbox, FastAPI/SQLAlchemy service, and SQLite idempotency foundation. It does not replace those components unnecessarily. It adds the missing controls required for a bounded offline deployment: authenticated users and registered devices, encrypted local transport, role permissions, all essential mutations in the outbox, server-to-tablet change synchronization, backup/restore, disk-health controls, conflict review, and operational observability.

The proposed topology is:

- multiple Chromium/PWA labour-room tablets on a dedicated hospital LAN;
- one on-site edge server running FastAPI and SQLite with its database and uploads on a UPS-backed persistent volume;
- no essential workflow requiring public internet or cloud AI;
- optional external synchronization isolated behind a later, separately authorized connector;
- paper fallback for operations that cannot be completed because the edge is unavailable or storage cannot accept writes.

No silent last-write-wins policy is allowed. Observations are append-only and preserve the original recorded timestamp and source. Mutable clinical state such as alert acknowledgement/resolution uses server validation and conflict review. Patient identity and equipment-identifying fields require server authority.

The design is “offline-first,” not “fully disconnected,” and is an implementation design, not evidence of clinical or hospital readiness. Several unresolved decisions remain: organization-specific identity-provider choice, tablet management platform, LAN certificate authority, UPS duration, backup appliance, and whether external synchronization is permitted at all.

## 2. Existing architecture assessment

### What should be retained

| Existing component | Retain | Reason |
|---|---|---|
| React 18/TypeScript/Vite PWA | Yes | Provides a tested app shell and direct-route support. |
| Service worker and local asset precache | Yes | Keeps already-built views available after a successful warm-up. |
| IndexedDB `cache/outbox/meta` schema | Yes | Provides browser persistence and queue isolation. Extend rather than replace. |
| `tryOrQueue` pattern | Yes | Reuse for all mutations that have a safe offline semantics. |
| UUID operation identifiers | Format may evolve | Existing `op-<UUID>` and server `client_op_id` path provides useful idempotency. |
| `SyncReceipt` primary key | Yes | Retain the receipt model and add sequence/device/user metadata. |
| Atomic SQLite mutation scope | Yes | Retains transaction boundaries for each operation. |
| Protected-database guard | Yes | Retain fail-closed protection against legacy incident data. |
| Upload validation and server-generated names | Yes | Reuse content sniffing, SVG restrictions, traversal guards, and 10 MiB limits. |
| FastAPI same-origin SPA hosting | Yes | Simplifies TLS and CORS; keep the frontend and API under one edge origin. |

### What must be modified

- replace the optional shared bearer token with real local user authentication and role checks;
- move browser access tokens out of localStorage into secure browser/session storage or an edge-managed device session mechanism;
- register and attest tablets as devices; do not trust a client-generated device ID as identity;
- expand the outbox operation allowlist to cover all essential workflows or provide paper fallback;
- add server sequence numbers and per-device checkpoints for server-to-tablet reconciliation;
- add stale-data/optimistic-version fields to mutable resources;
- add disk-health, database-integrity, upload-integrity, queue-depth, and backup monitoring;
- add startup/lifecycle separation between schema migration and service startup;
- add an explicit external-sync connector rather than exposing SQLite or direct cloud database access;
- remove automatic seeding and destructive startup behavior from any edge deployment.

### What genuinely needs new development

- local identity provider or approved intranet identity integration;
- role and permission middleware;
- tablet device enrollment and revocation;
- mTLS or local TLS/certificate management;
- server sequence/cursor tables and delta snapshot API;
- synchronized server-to-client cache invalidation;
- conflict review with explicit user decisions;
- upload queue and resumable upload protocol, or paper fallback for CTG uploads;
- backup/restore agent with application-consistent snapshots and periodic restore drills;
- edge health dashboard and LAN observability;
- external connector, replication policy, and credential separation, if external synchronization is approved;
- online/offline test harness for physical tablets and edge power transitions.

### Source references

- Existing PWA: `frontend/src/main.tsx`, `frontend/public/manifest.webmanifest`, `frontend/sw-template.js`, `frontend/vite.config.ts`
- Existing browser storage/sync: `frontend/src/services/db.ts`, `frontend/src/services/offlineCache.ts`, `frontend/src/services/outbox.ts`, `frontend/src/services/sync.ts`, `frontend/src/services/api.ts`
- Existing backend: `backend/app/main.py`, `backend/app/core/config.py`, `backend/app/core/database.py`, `backend/app/core/unit_of_work.py`
- Existing sync and data model: `backend/app/services/sync_service.py`, `backend/app/models/models.py`, `backend/app/api/system_routes.py`
- Existing security: `backend/app/core/security.py`, `backend/app/core/db_guard.py`, `documentation/LIMITATIONS.md`

## 3. Proposed architecture

### 3.1 Logical topology

```text
[Hospital LAN]
  ┌────────────┐    mTLS/TLS + local token     ┌───────────────────────┐
  │ Tablet A   │◄────────────────────────────►│                       │
  │ PWA        │                               │ FastAPI edge server   │
  │ IndexedDB  │                               │ - authz enforcement   │
  └────────────┘                               │ - SQLite authority    │
  ┌────────────┐    mTLS/TLS + local token     │ - upload volume       │
  │ Tablet B   │◄────────────────────────────►│ - audit log           │
  └────────────┘                               │ - backup agent        │
                                                │ - sync checkpoints     │
  [Dedicated nurse/user devices]               └───────────┬───────────┘
                                                             │
                                                     [UPS + persistent disk]
                                                             │
                                             optional isolated external connector
                                                             │
                                                    [approved destination]
```

### 3.2 Responsibility boundary

1. The PWA is a patient-data client and operation submitter; it is not the system of record.
2. The edge server is the server-authoritative source for patient identity, records, mutable state, receipt status, and audit semantics.
3. SQLite is the authoritative local data store for the on-site deployment.
4. Browser IndexedDB is a validated cache and durable local intent/outbox, not a second master database.
5. External synchronization is optional and must not affect LAN workflow availability.
6. Paper fallback is the controlled non-electronic continuity path for any essential action that cannot be written durably.

### 3.3 Network and hostname model

Use a stable LAN hostname such as `maternasense.edge.local` and a hospital-controlled DNS entry or DHCP reservation. The hostname must match a locally issued TLS certificate. Tablets must not depend on internet DNS or public certificate validation.

Recommended constraints:

- edge server reachable only on a dedicated clinical VLAN;
- tablet and edge egress to the public internet denied by default;
- external synchronization allowed only through a separate connector with allowlisted destination and no direct tablet-internet access;
- direct tablet-to-tablet communication not required;
- a configured host or DNS outage must not prevent all installed app-shell routes from loading.

### 3.4 Deployment unit

Keep FastAPI, built Vite assets, SQLite, uploads, and backup tools in a single edge host for the minimum viable deployment. Do not run multiple API instances against one SQLite file until a documented locking/HA design exists. Add SQLite backup and UPS before adding HA or replication.

## 4. Device architecture

### 4.1 Tablet responsibilities

Each tablet should:

- run the installed PWA in approved Chromium-managed kiosk mode;
- install and retain the app shell after one successful local edge connection;
- request persistent storage during enrollment;
- store a device certificate and short-lived user session through the browser platform's approved secure mechanism;
- submit observations and other supported operations to the edge server;
- durably queue operations in IndexedDB when the edge is unavailable;
- show operation state: pending, syncing, applied, rejected, conflict, and needs review;
- poll or receive server changes and update the cache;
- allow read access only for server-confirmed/cached state;
- prevent clinical mutation from an stale or unconfirmed record where the server requires a version;
- preserve unsynchronized work after browser restart;
- provide a paper-fallback banner and manual handoff procedure for blocked workflows;
- allow explicit logout and enrollment revocation.

### 4.2 PWA responsibilities

Retain:

- service-worker app-shell precaching;
- direct-route fallback to `index.html`;
- bundled fonts and assets;
- HTTP bypass for `/api/`, `/docs`, `/openapi.json`;
- IndexedDB cache and outbox transactions;
- current online/offline and pending queue indicators.

Add or modify:

- a service-worker version manifest tied to edge schema compatibility;
- cache freshness metadata and server snapshot sequence;
- stale-cache labels with data-age and last successful sync;
- a first-run edge warm-cache check before clinical use;
- storage-estimate and persistent-storage status on every startup;
- block or prominently warning-mutate if storage is unavailable or read-only;
- explicit update/rollback policy and minimum compatible app versions;
- no sensitive API response in Cache Storage; leave server data only in encrypted-at-rest or approved IndexedDB storage if institutional data policy permits.

### 4.3 IndexedDB design

Keep database `maternasense`, and evolve with explicit object stores or versioned schemas:

| Store | Contents | Policy |
|---|---|---|
| `cache` | last-known server snapshots | advisory, stale-labelled, replaceable |
| `outbox` | durable operation intents | retain until acknowledged, rejected/conflict-reviewed, or explicitly discarded |
| `meta` | device enrollment, last sync, server snapshot, app version | recoverable metadata |
| `server_state` (new) | server sequence, entity versions, deleted tombstones | reconciliation authority |
| `upload_outbox` (new) | upload ID, image metadata, chunks/checksum state | retain with operation intent; never silently discard |
| `paper_fallback` (new optional) | event IDs/printed fallback handoff records | only if required by procedure |

IndexedDB writes must remain transactionally committed before UI displays “saved on this device.” Browser transaction commit alone should not be claimed as OS/power durable. Persistent storage and kiosk enrollment must be managed on the device.

### 4.4 Device identification

Replace the current browser-only random local key with two identifiers:

- `device_id`: server-issued, stable cryptographic identifier for a registered tablet;
- `device_key`: private key or device certificate held in browser/platform secure storage when available;
- `user_id`: authenticated session identity;
- `session_id`: short-lived session correlated to audit records;
- `operation_id`: globally unique operation key.

The existing `op-<UUID>` format is sufficient initially if every ID is globally unique and validated. Recommended format:

`op-{device_id}-{ULID-or-UUIDv7}`

The full server field can remain a 64-character maximum string. Device and user values must not be self-declared.

### 4.5 Local authentication

Do not use the existing shared token as the complete design. Minimum choices:

- short-lived local sessions from a hospital-approved identity provider or local account service;
- strong first-session enrollment for tablets;
- server-side session and device revoke lists;
- passkeys or organization-managed device identity where available;
- no persistent plaintext password or shared API token in browser localStorage.

Open decision: whether a local identity provider is required or institution-managed single sign-on is available. Until that is resolved, the edge system should use enrolled accounts and reject authentication-by-name.

### 4.6 Offline UX

The tablet should separate:

- LAN unavailable: local queue can accept supported operations;
- edge storage unavailable: refuse the mutation;
- server authentication expired: do not accept operations under an unauthenticated actor;
- stale data: show last-server-sequence and cache age;
- pending sync: show count and oldest age;
- conflict/rejection: require explicit review;
- irreversible loss risk: show persistent, non-dismissable storage failure;
- internet unavailable: not an error, because internet is not required;
- external sync unavailable: do not change LAN health or local operation availability.

### 4.7 Device restart recovery

At startup:

1. verify device enrollment and certificate;
2. restore browser/app shell;
3. open IndexedDB;
4. verify persistent storage and report losses;
5. recover `outbox` and `upload_outbox` in queue order;
6. retrieve server health and authentication status;
7. synchronize rejected/conflict items without overwriting them;
8. run delta reconciliation;
9. mark stale cache clearly before allowing record actions that require current server state.

Acceptance: after a tablet/browser restart, pending operations retain IDs and payloads and synchronize once or remain visibly pending.

## 5. Edge-server architecture

### 5.1 FastAPI responsibilities

Retain FastAPI and split responsibilities into modules:

- authentication/device enrollment;
- patient and clinical record authority;
- observation validation and event generation;
- alert state transitions;
- handover and upload operations;
- sync batch and delta snapshot endpoints;
- audit and receipt services;
- backup and restore status;
- health/readiness/metrics;
- external synchronization connector as a separate process or service.

No sync or external connector should bypass role checks or audit services.

### 5.2 Server-authoritative records

The edge server owns:

- canonical patient identity and bed assignment;
- patient and observation version state;
- alert status and acknowledgement/resolution state;
- handover status;
- upload metadata and file-to-record association;
- clinical configuration versions;
- device and user enrollment;
- operation receipts;
- audit records;
- server sequence and sync checkpoints.

Observations should remain append-only. Corrections should create a correction record referencing a prior observation rather than silently overwriting it.

### 5.3 SQLite transaction boundaries

Retain `atomic` for one operation. Each operation transaction must include only the operation-specific mutation and its receipt/audit side effects.

Enhancements:

- set a bounded SQLite busy timeout;
- configure a deliberate journal mode and synchronous setting for the hospital host;
- run `PRAGMA foreign_keys=ON` on every connection;
- use a single edge instance and serialized mutation path for the minimum viable design;
- store upload metadata and DB state in separate transactions if the file cannot be transactionally committed, with an explicit upload state machine;
- keep incoming batch operations independent: one failed operation must not stop all later operations, but partial HTTP results must include a per-operation status;
- define that receipts are only created for non-rejected applied/conflict outcomes.

A backup and snapshot service must coordinate SQLite and the upload volume to produce a consistent point.

### 5.4 Local network access

Same-origin hosting is preferred: FastAPI serves the Vite build and API under a stable edge hostname. If split hosting is necessary, CORS must be limited to an explicit tablet/app origin and HTTPS only.

The edge host should:

- listen on a dedicated LAN interface;
- be blocked from internet egress except approved external-sync destination;
- serve an internal TLS certificate chain;
- require mutual TLS for device sessions or an equivalent device enrollment mechanism;
- expose only required ports;
- use rate limiting and request-size limits;
- reject unknown device IDs;
- have a liveness and readiness endpoint distinct from a fully operational database/upload check.

### 5.5 Authentication and role-based permissions

Minimum roles:

| Role | Permissions |
|---|---|
| Observer | read assigned or ward records |
| Operator | capture observations, upload signal files, acknowledge/resolve alerts as policy permits |
| Supervisor | review conflicts/rejections, correction workflow, handovers |
| Administrator | device/user/enrollment management, configuration, exports, backup controls |
| Sync connector | only outbound read/application operations defined for approved external sync |

Server-side authorization must check every route. UI role visibility is not authorization.

Permission examples:

- `observation:create`, `observation:correct`, `observation:read`
- `patient:create/update/read`
- `alert:acknowledge/resolve/escalate/read`
- `handover:create/complete/read`
- `upload:create/read/manual:correct`
- `sync:submit/read-deltas`
- `audit:read`, `export:download`, `admin:device`, `admin:config`

### 5.6 Audit logging

Retain `AuditLog` and strengthen it:

- authenticated `actor_user_id` and `actor_role`, plus optional display name;
- enrolled `device_id` and certificate/device session ID;
- operation ID and server sequence;
- before/after minimised values;
- outcome and reason code;
- immutable append-only storage or protected export chain;
- time source and clock synchronization status;
- retention policy and backup protection;
- signed export/checkpoint if tamper-evidence becomes a requirement.

Existing audit logs remain mutable unless a future append-only mechanism is implemented. Do not claim cryptographic tamper-evidence.

### 5.7 Health and readiness

Retain `/api/v1/health` for basic liveness, but add:

- `/health/live`: process reachable;
- `/health/ready`: authenticated DB query, required upload directory writable, disk reserve available, SQLite integrity-at-recent-checkpoint, migration state compatible;
- `/health/edge`: device count, pending sync count, oldest pending queue, last snapshot, upload failures, backup age;
- liveness must not fail because external synchronization is disconnected;
- readiness must fail if no safe write is possible.

### 5.8 Idempotency

The existing `client_op_id`/`SyncReceipt` design should remain the core. Add:

- `device_id`, authenticated `user_id`, operation namespace, hash of canonical payload;
- status `applied`, `duplicate`, `conflict`, `rejected`, `error`;
- original result and server sequence;
- payload fingerprint for detecting reuse of an operation ID with a different payload;
- uniqueness constraint for the operation ID;
- receipt verification of device/user binding;
- separate table or record for server-generated state changes.

If an operation ID is reused with a different payload, reject it and alert an administrator. Never treat that as the original operation.

## 6. Data ownership

| Data | Owner | Tablet copy | Recovery rule |
|---|---|---|---|
| Patient canonical identity | Edge server | IndexedDB cache | Never create a second identity offline; use pre-provisioned patients or a server-issued provisional ID with reconciliation policy. |
| Observation | Edge server; tablet retains durable intent | Outbox plus server-confirmed cache | Append-only; duplicate retries cannot create more than one server observation. |
| Alert state | Edge server | Outbox base version plus cached status | Conflict on stale status; no silent overwrite. |
| Handover | Edge server | Outbox and cached snapshot | Append-only; tablet copy marked pending until receipt. |
| CTG image | Edge server metadata and upload volume | Local upload outbox/file store | File and metadata must share an upload ID; incomplete state is repairable. |
| Audit | Edge server | no authoritative tablet copy | Tablet may cache acknowledgements but not own audit. |
| Configuration | Edge server | cached version | Server version is authoritative; tablet rejects stale config mutations. |
| User identity | Identity service/edge | short-lived session only | No self-declared actor. |
| Sync receipt | Edge server | local acknowledgement cache | Receipt is authority for whether to drop an outbox row. |
| Backup | Edge backup subsystem | none | Restore requires verification and controlled promotion. |

The existing UI deliberately warns that other devices' changes are not visible offline. That warning should remain until delta reconciliation is implemented and tested.

## 7. Synchronization protocol

### 7.1 Operation ID format

Recommended:

```text
op_id = "op:" + base32(device_id) + ":" + uuid_v7_or_ulid
```

For compatibility with current code, `op-<UUID>` is acceptable provided:

- minimum 8 characters remain but a UUID/ULID is recommended;
- IDs are cryptographically unique and never regenerated while retrying;
- duplicate payload reuse is fingerprint-checked;
- IDs survive browser profile restart;
- ID namespace is not device-self-declared by the server.

### 7.2 Sync request contract

`POST /api/v1/sync/batch`

```json
{
  "device_id": "server-issued-device-id",
  "device_session_id": "short-lived-session-id",
  "base_server_sequence": 12345,
  "batch_id": "uuid",
  "operations": [
    {
      "client_op_id": "op-...",
      "op_type": "observation.create",
      "queued_at": "2026-12-14T17:00:00Z",
      "base_status": null,
      "base_version": "entity-version-optional",
      "payload_hash": "sha256-canonical-payload",
      "payload": {}
    }
  ]
}
```

The existing Pydantic `SyncOperation` contract can be extended. `batch_id` enables batch tracing but must not be a replacement for operation-level idempotency.

### 7.3 Sync response contract

```json
{
  "server_time": "2026-12-14T17:00:01Z",
  "server_sequence": 12346,
  "batch_id": "uuid",
  "checkpoint": "opaque-server-cursor",
  "results": [
    {
      "client_op_id": "op-...",
      "status": "applied|duplicate|conflict|rejected|error",
      "server_sequence": 12346,
      "receipt_id": "optional",
      "original_status": "applied",
      "detail": "human-readable-safe-detail"
    }
  ],
  "changes": {
    "has_more": false,
    "server_sequence": 12346,
    "entities": []
  }
}
```

Retention: 50 operations per batch is a suitable start. Larger batches should be configurable and not exceed a bounded request size.

### 7.4 Acknowledgement semantics

- `applied`: server committed mutation, receipt, audit and sequence; browser may remove outbox row.
- `duplicate`: receipt exists and the payload hash matches; browser may remove the row only after receipt identity match.
- `conflict`: server kept its state and recorded conflict evidence; browser moves row to review queue.
- `rejected`: operation was validated and made no mutation; browser moves row to review/reject queue and does not retry automatically unless the user changes payload.
- `error`: operation had no established receipt and may be retried; browser keeps it pending.
- unreadable response: no outbox row may be removed; browser retries and receives duplicate/applied result.

### 7.5 Retry policy

Retain a bounded exponential-backoff retry policy rather than a fixed 20-second loop forever:

- immediate retry after server connection;
- attempts at 5s, 15s, 30s, 1m, 5m, 15m, and 30m;
- keep pending operations indefinitely while storage is available;
- stop retrying `rejected` or `conflict` rows until a person edits or discards them;
- retry `error` only for operations without a receipt;
- cap concurrent synchronization to one browser run;
- never remove an operation on network timeout or unreadable response;
- expose oldest pending age and retry count to users/administrators.

### 7.6 Duplicate detection

The existing `sync_receipts` primary key remains the core. Server processing must:

1. authenticate device and user;
2. validate canonical operation schema;
3. check receipt;
4. if receipt exists, compare payload hash and return duplicate or mismatch;
5. otherwise process operation and receipt in one server transaction;
6. return every operation independently, including in a partial batch.

For observations and handovers, append-only behavior is preserved. Duplicate `observation.create` must not create a second server row.

### 7.7 Conflict detection

Retain alert status `base_status` and add version fields for all mutable resources.

Conflict is required when:

- an alert's expected status/version differs from server state;
- a patient is discharged/deactivated in a way invalidating the operation;
- a handover or correction references a stale or missing server entity;
- a configuration update is based on an old version;
- a correction targets an observation already corrected or withdrawn.

Conflict must preserve server state and place a review record in the tablet queue.

### 7.8 Partial batch handling

- process operations sequentially or by bounded independent transactions;
- one bad operation must not invalidate a batch;
- return a result for every operation, in stable client-op order;
- never return a top-level 200 with missing per-operation responses;
- persist receipt and audit only for completed applied/conflict operations;
- leave `error` operations without receipts for retry;
- rejected operations are not receipted and may be corrected/resubmitted with a new or the same operation ID after payload correction, with server policy explicit.

### 7.9 Synchronization checkpoints

Add a server sequence table or change journal:

- every committed authoritative mutation increments a monotonic SQLite sequence;
- entities carry `server_sequence` and optimistic version;
- tablet sends `base_server_sequence` or opaque checkpoint;
- server returns changes in bounded pages with `next_checkpoint` and `has_more`;
- deleted/withdrawn resources return tombstones;
- checkpoint is per device because receipt processing and cache warming differ;
- if a checkpoint is too old or lost, return a full snapshot plus a new checkpoint;
- external sync connector uses the same sequence in a separate, authorized process.

SQLite remains the source of truth. Do not use browser “last sync time” alone as a checkpoint.

### 7.10 Interrupted synchronization

- batch response loss: retry; duplicate receipts let the server report the original state;
- browser restart: outbox and checkpoint persist separately; resume pending batches;
- edge restart: reconnect, validate database readiness, resume delta fetch;
- partial response: process acknowledgements present in the response, retain all unacknowledged IDs;
- mismatch result: quarantine operation for review rather than silently dropping or reapplying.

## 8. Failure recovery matrix

| Scenario | Expected behavior | Record ownership | Recovery procedure | Acceptance test |
|---|---|---|---|---|
| Internet loss | LAN continues; external sync pauses; local operations remain available | Edge server, tablet outbox as temporary copy | Resume external connector only; no internet-dependent workflow | 72-hour internet disconnect with synthetic operations, no user-visible edge outage |
| LAN loss | PWA stays usable for supported cached operations; unsupported/server-only operations refuse or show fallback | Tablet owns pending intent; edge owns canonical state | Reconnect to LAN; health-check, authenticate, drain queue, reconcile server changes | Tablet/edge Wi-Fi link dropped and restored on multiple tablets |
| Tablet browser termination | Pending IndexedDB rows remain; in-flight operation is not assumed applied | Tablet intent until edge receipt | Reload PWA, revalidate auth/storage, retry pending | Hard browser-process kill after queue write and after sync response loss |
| Tablet OS restart | App shell/storage availability restored; queue preserved if browser profile is intact | Tablet intent, edge authority | Device enrolment check, storage check, queue/delta recovery | OS reboot and profile persistence test |
| Edge-server restart | Write readiness pauses; tablets keep queue; no duplicate application after restart | Edge SQLite/receipts and tablet outbox | Verify DB, integrity, uploads, migrations, then health-ready; tablets resume sync | Graceful and hard process restart with in-flight batch |
| Interrupted SQLite transaction | Commit/rollback atomicity; no observation without receipt/audit according to transaction policy | Edge server | SQLite rollback/WAL recovery | process-kill at injected commit boundaries; synthetic DB integrity check |
| Disk exhaustion | Refuse writes before corruption; preserve existing reads if allowed; alert | Edge/UPS/backup systems | Free capacity on controlled host, restore disk reserve, restart readiness, never destructively delete records | fill disposable disk to threshold and verify safe fail/queue/recovery |
| Partial synchronization | Each operation receives independent status; acknowledged rows remove only after confirmed receipt | Edge receipt, tablet outbox | resume unacknowledged operations and fetch delta | drop TCP response after apply, after batch prefix, and before commit |
| Duplicate requests | compare payload hash and return original receipt | Edge server | no mutation; tablet removes only matching result | same operation 10 times concurrently across tablets |
| Multiple tablets submit observations | append-only server commits; server sequence/audit identifies source/user/device | Edge server | delta reconciliation, no conflict for independent observations | concurrent synthetic observations on 2+ tablets |
| Same alert edited on multiple tablets | server authoritative version check; conflict/fallback review | Edge server | supervisor or defined policy reviews conflict | stale acknowledgement vs resolve interleaving |
| Edge-server power interruption | UPS/SQLite WAL recovery; browser queues remain | Edge SQLite and upload volume | clean energy shutdown or WAL recovery; verify integrity before ready | controlled power-off test in disposable lab environment |
| Backup restoration | pre-backup to current state must be reconciled; no stale backup promoted blindly | Edge backup owner | restore on isolated host; verify database, uploads, receipt IDs, sequence, synthetic markers | restore oldest/recent backup; checksum and application consistency |
| Browser storage quota | reject mutation before false saved state; pending UI remains | Tablet | request more storage or clear cache only; never clear outbox; paper fallback | quota simulation and real quota exhaustion |
| Paper fallback | transfer data to paper record with local protocol, mark not electronically received | Human/edge reconciliation owner | controlled transcription to edge once connectivity is restored and preserve original paper audit | tabletop and timed drill |
| External sync outage | LAN operations remain independent | Edge local records | connector queue/retry; no effect on edge authority | isolate external destination, run LAN operations |
| Corrupt cached snapshot | ignore/refresh affected cache entry; use server after reconnect | Edge server; cache advisory | clear cache entry only, not outbox | corrupt IndexedDB cache and verify outbox retention |

## 9. Security architecture

### 9.1 Local authentication

Implement a local identity service or integrate approved hospital identity. Users authenticate with organization-issued credentials or passkeys. Sessions expire and are revocable. Device and user are separate identities.

Tablet sessions must not place bearer secrets in general localStorage. At minimum use short-lived sessions and server revoke; browser-platform secure storage is preferred.

### 9.2 Role-based authorization

Enforce permissions in FastAPI dependencies, not React. Every mutation route performs:

- authenticated user check;
- role/permission check;
- enrolled active device check;
- resource/ward scope check;
- audit binding;
- request validation.

### 9.3 Device registration

A new tablet must be enrolled by an administrator, receive a server-issued device ID and certificate/session credential, and report app/build, OS, storage policy, and certificate expiration. Revocation removes server access immediately and must trigger local sign-out.

### 9.4 Secure local communication

- same-origin HTTPS on the edge hostname;
- internal PKI or a managed local CA;
- certificate pinning only if operationally maintainable;
- mutual TLS or device enrollment for stronger device authentication;
- dedicated clinical LAN/subnet;
- firewall deny internet egress and restrict management ports;
- no cloud-only dependency for essential operations.

### 9.5 Session expiration

- short-lived access session;
- refresh or reauthentication under local policy;
- cache the last user? only as UI label, never as authorization;
- lock the PWA after inactivity when hospital policy requires;
- revoke on lost/stolen tablet;
- require re-enrollment after certificate/device-key rotation.

### 9.6 Audit integrity

Maintain append-only audit semantics at the application and database level. Export signed audit checkpoints when tamper-evidence is required, but do not claim tamper-evidence from a normal SQLite table. Prevent normal API clients from updating/deleting audit rows.

### 9.7 API protection

Retain body/size limits and add:

- authentication and rate limiting;
- request id validation;
- allowlisted operation types;
- maximum batch count and payload size;
- CORS allowlist;
- role and device checks;
- generic error responses;
- no credential or payload in logs;
- no public reset/export endpoints;
- protected `/docs` and `/openapi.json` or remove them in the edge production profile.

### 9.8 Pending operation protection

- queue entries must be scoped to the authenticated device and app profile;
- payload data must remain protected according to institutional device policy;
- browser storage should support but not claim full encryption;
- outbox rows must not be cleared by cache cleanup;
- loss or corruption must be conspicuous;
- external exports require administrator approval.

## 10. Backup and restore strategy

### 10.1 What to back up

An application-consistent snapshot must contain:

- SQLite database/WAL/checkpoint state;
- upload files and metadata;
- encrypted configuration and certificates (separately protected);
- app build/version and migration state;
- audit/export checkpoints;
- sync receipt and server sequence state;
- backup manifest and checksums.

The existing SQLite backup should use a SQLite-aware backup API or stopped-process snapshot, not copying live database files as an assumed-consistent operation.

### 10.2 Backup policy

Minimum design:

- UPS with controlled shutdown;
- continuous WAL or SQLite backup service;
- snapshot every 15–60 minutes depending on approved recovery point objective;
- full offline snapshot at least daily;
- 3-2-1-style backup where compatible with local data governance, including an internal offline copy;
- no backup to internet storage unless explicitly approved;
- backup encryption and access control;
- device and upload data included;
- test restore on a disposable host;
- protect backup from the normal application account.

### 10.3 Restore procedure

1. stop the application and sync connector;
2. validate snapshot manifest and checksums;
3. restore to an isolated synthetic or approved recovery host;
4. run integrity and foreign-key checks;
5. verify upload files and metadata;
6. verify sync receipts and server sequence;
7. compare record counts and sample synthetic or approved test data;
8. start in read-only verification mode;
9. obtain operational approval;
10. promote backup and start tablets with a full reconciliation plan.

Do not silently restore over a newer database. Preserve a copy of both database states and obtain an explicit data-owner decision if restore would discard records.

### 10.4 Recovery point objectives

Open decisions:

- maximum tolerated loss of operations;
- maximum tolerated edge downtime;
- backup frequency;
- required audit retention;
- whether external synchronization is allowed;
- whether UPS provides enough runtime for orderly backup/shutdown.

## 11. Future local AI architecture

### 11.1 CTG signal analysis

Place future CTG analysis in a separate edge-side process. It may receive an uploaded signal copy and output an experimental annotation, but not alter or replace clinician-entered observations.

Records should include:

- `model_id`, `model_version`, `model_status`;
- input signal checksum;
- processing time and engine/device;
- confidence and uncertainty;
- validated-or-experimental label;
- no automatic clinical decision or intervention;
- human review and override history.

### 11.2 OCR

OCR runs locally on edge/approved workstation hardware and is an assistance proposal only. Extracted values require operator confirmation and become clinician-entered or correction records. No OCR output is an observation until accepted and audit-bound.

### 11.3 Hindi/Gujarati speech recognition

Use a locally packaged speech model and local inference. Capture audio only under explicit user/data-governance policy. Speech-to-text is an editable draft. Do not silently record audio or place transcriptions into clinical observations without confirmation.

### 11.4 Predictive research models

Models run locally or in a separate internal research service. Outputs remain experimental and excluded from clinical decision and alert rules unless separately validated and governed. Model output must not be mixed with server-observation fields.

### 11.5 Offline AI dependency rule

No essential workflow may wait for cloud inference. If inference is unavailable:

- keep manual entry/upload active;
- mark analysis pending or unavailable;
- do not substitute a fabricated value;
- preserve source and uncertainty;
- never create a clinical diagnosis/prediction automatically.

## 12. Implementation stages

### Stage 0 — Architecture decisions and synthetic edge environment

**Reuse:** `backend/app/main.py`, `backend/app/core/config.py`, FastAPI test setup.

**Modify:** environment configuration and deployment documentation only, in a future implementation stage; no source changes in this stage.

**New:** edge configuration profile, synthetic edge host, threat model, device/user/backup policy documents.

**Database implications:** no production migration; synthetic database only.

**API changes:** none yet.

**Tests:** architecture review, stable LAN host test, synthetic certificate setup.

**Failure validation:** internet loss, edge DNS loss, LAN only.

**Exit criteria:** approved threat model, identity choice, backup target, and LAN address plan.

**Risks:** unresolved identity provider or hospital policy may invalidate the design.

### Stage 1 — Secure edge process and readiness

**Reuse:** FastAPI, Docker/same-origin assets, SQLite, protected DB guard, health route.

**Modify:** Docker start command, startup migration policy, CORS, environment variables, health routes, logging.

**New:** local TLS configuration, liveness/readiness endpoints, disk-monitoring service, edge config profile.

**Database implications:** add migration state and backup state tables; no automatic startup seed/migration.

**API changes:** `/health/live`, `/health/ready`, `/health/edge`.

**Tests:** startup, clean shutdown, hard process kill, SQLite integrity, disk full, LAN reachability.

**Exit criteria:** edge writes become ready only after DB/upload checks; internet is unnecessary.

**Risks:** startup migration or fixed port may block edge rollout.

### Stage 2 — Authentication, device enrollment, and authorization

**Reuse:** `backend/app/core/security.py`, `frontend/src/services/appSettings.ts`, FastAPI router dependencies.

**Modify:** shared-token and self-declared actor code; add server-authenticated user/device claims; route permission checks.

**New:** user/device tables, enrollment service, session service, role definitions, device revocation.

**Database implications:** users, roles, permissions, devices, sessions, audit actor IDs.

**API changes:** login/enrollment/session revoke; all existing mutating routes gain role/device dependencies.

**Tests:** unauthorized route, invalid device, expired session, role denial, token/session revocation, audit identity.

**Exit criteria:** no mutation by anonymous user or unregistered device.

**Risks:** identity provider choice, account lifecycle, shared tablets.

### Stage 3 — Durable outbox expansion and storage UX

**Reuse:** `db.ts`, `outbox.ts`, `api.ts`, `tryOrQueue`, existing UI queue.

**Modify:** add all essential operation types or explicitly exclude unsupported ones from UI; expand IndexedDB schema; update cache freshness; improve storage failure handling.

**New:** `upload_outbox`, server change cache, cache freshness UI, paper-fallback workflow.

**Database implications:** browser IndexedDB schema and server entities as needed.

**API changes:** operation allowlist and upload sync contract.

**Tests:** browser termination, profile restart, quota exhaustion, cache corruption, in-flight write.

**Exit criteria:** essential actions are queueable or formally blocked with paper fallback; no false saved state.

**Risks:** browser eviction and encrypted local storage limitations.

### Stage 4 — Synchronization checkpoints and delta reconciliation

**Reuse:** `sync.ts`, `sync_service.py`, `SyncReceipt`, atomic unit-of-work, alert conflict handling.

**Modify:** sync contracts, per-device cursor, payload hash, base versions, batch partial status, server sequence.

**New:** change journal/checkpoint tables, snapshot/delta endpoints, tombstones, sync dashboard.

**Database implications:** server sequence, entity versions, sync checkpoints, payload hash/device binding.

**API changes:** response contract and delta endpoints.

**Tests:** lost response, partial batch, duplicate, stale base version, restart in middle, multi-tablet independent observations.

**Exit criteria:** acknowledged rows remove once; unacknowledged rows retry; server changes reconcile; conflicts do not overwrite.

**Risks:** SQLite sequence scalability and snapshot correctness.

### Stage 5 — CTG and upload local durability

**Reuse:** upload validation and server-generated names.

**Modify:** upload endpoint for resumable/chunked or one-shot queue; metadata state; UI to distinguish pending upload.

**New:** `upload_outbox`, chunk/checksum protocol, quarantine state, storage reconciliation job.

**Database implications:** upload state/association/checksum/operation ID tables.

**API changes:** upload start/chunk/commit/status endpoints or retry-safe create-upload endpoint.

**Tests:** interrupted upload, duplicate commit, disk full, server restart, metadata/file mismatch.

**Exit criteria:** no false upload success; file and metadata can be reconciled or explicitly quarantined.

**Risks:** 10 MiB limit, browser memory, storage redundancy.

### Stage 6 — Backup, restore, and UPS procedures

**Reuse:** SQLite, upload volume, audit exports.

**Modify:** startup migration and backup interfaces.

**New:** backup agent, snapshot manifest/checksum, restore utility, UPS/shutdown integration.

**Database implications:** backup metadata, sequence, integrity history.

**API changes:** backup status/read-only administration, not public restore endpoints.

**Tests:** scheduled snapshot, restore, receipt/sequence validation, database/upload consistency, power interruption.

**Exit criteria:** restore drill passes on isolated synthetic data with documented recovery point objective.

**Risks:** data governance and backup media security.

### Stage 7 — Operational hardening and future AI isolation

**Reuse:** FastAPI health, audit, outbox, edge process.

**Modify:** observability and update policy.

**New:** metrics/dashboard, alerting, certificate lifecycle, model sandbox, external sync connector boundary.

**Database implications:** model metadata and experimental result tables only; no clinical model outputs in server-authoritative observation fields.

**API changes:** AI result review endpoints, model status endpoints.

**Tests:** model unavailable, invalid model output, local-only inference, external sync unavailable, service worker mismatch.

**Exit criteria:** essential operations continue independent of AI/cloud; experimental outputs are labelled and never auto-clinical.

**Risks:** model validation, resource constraints, data governance.

## 13. Acceptance criteria

### Minimum viable edge acceptance

1. Multiple tablets can read and capture observations with the edge server reachable on a local LAN and with public internet disconnected.
2. The app shell and selected routes remain usable after browser cache warm-up and internet disconnection.
3. A browser/process/tablet restart does not lose pending operations or their operation IDs.
4. Edge restart does not duplicate observations or receipts.
5. An observation submitted concurrently by multiple tablets is committed once per operation and visible once per canonical record.
6. A stale alert action does not overwrite server state and appears in conflict review.
7. SQLite plus uploads survive controlled edge restart and restore drills.
8. Disk exhaustion produces a safe read/write status and does not corrupt or silently discard records.
9. Anonymous, unregistered, expired-session, wrong-role, and wrong-device requests are denied.
10. Audit entries identify authenticated user and registered device; self-declared names do not act as identity.
11. External sync is disabled by default and does not participate in local LAN liveness.
12. Unsupported mutations are explicitly disabled or have paper fallback procedures.
13. No essential workflow depends on a public CDN, internet DNS, cloud API, or internet-resolved AI service.

### Test evidence required

- test run report for unit/integration/API/sync;
- browser E2E on at least one supported tablet browser and at least two devices;
- LAN disconnect and reconnect traces;
- browser and tablet restart traces;
- edge process and power interruption traces on disposable infrastructure;
- disk exhaustion and restore results;
- backup checksum and restore verification;
- auth and role test matrix;
- conflict and duplicate test matrix;
- paper-fallback drill log;
- no real patient data.

## 14. Risks and unresolved decisions

| Risk/decision | Required resolution |
|---|---|
| Identity source | Choose local account service or approved intranet identity provider. |
| Certificate authority | Define hospital LAN PKI or internal certificate management and renewal. |
| Tablet management | Choose kiosk/browser MDM, storage policy, OS update, and profile backup. |
| Staff role model | Confirm ward roles and minimum permission matrix. |
| Edge VLAN/network | Define IP/DNS/firewall and internet egress policy. |
| UPS capacity | Select runtime and controlled-shutdown behavior. |
| Backup location | Choose local/offline backup target and access governance. |
| Recovery objectives | Approve maximum operation loss and edge downtime. |
| External sync approval | Decide whether and how external sync is permitted. |
| Local AI models | Decide approved hardware, model validation, and operation.
| CTG workflow | Decide whether image upload and annotation are essential and how multi-device images are reconciled. |
| Provisional patient identity | Approve a policy for patients registered only offline or require pre-enrollment. |
| Browser encryption | Determine whether standard browser storage is adequate under local data governance. |
| Audit integrity | Decide whether normal append-only audit or signed/tamper-evident audit is required. |

## 15. Explicitly unsupported claims

This design does **not** claim:

- that the current implementation is a complete offline hospital system;
- that current browser storage is power-loss durable or encrypted;
- that LAN, tablet, or edge recovery has been physically tested;
- that no internet is needed for every operation in the current code;
- that patient/alert/setting mutations have complete offline support;
- that the current shared-token or self-declared actor is authentication;
- that the audit log is tamper-evident;
- that SQLite is a replicated or highly available database;
- that external synchronization exists;
- that multi-tablet conflict-free synchronization exists;
- that CTG/OCR/speech/predictive models are clinically validated;
- that a full hospital deployment is safe.

Current evidence supports only a partial offline foundation. Implementation must proceed in the ordered stages with synthetic and disposable test environments before any clinical or hospital pilot.

## 16. Exact files inspected

### Primary audit and implementation sources

- `research/STAGE34_OFFLINE_ARCHITECTURE_AUDIT.md`
- `frontend/src/main.tsx`
- `frontend/public/manifest.webmanifest`
- `frontend/sw-template.js`
- `frontend/vite.config.ts`
- `frontend/src/services/db.ts`
- `frontend/src/services/offlineCache.ts`
- `frontend/src/services/outbox.ts`
- `frontend/src/services/sync.ts`
- `frontend/src/services/api.ts`
- `frontend/src/services/appSettings.ts`
- `frontend/src/hooks/useConnection.tsx`
- `frontend/src/layouts/AppLayout.tsx`
- `backend/app/main.py`
- `backend/app/core/config.py`
- `backend/app/core/database.py`
- `backend/app/core/db_guard.py`
- `backend/app/core/security.py`
- `backend/app/core/unit_of_work.py`
- `backend/app/core/schema_migrations.py`
- `backend/app/models/models.py`
- `backend/app/services/sync_service.py`
- `backend/app/services/audit_service.py`
- `backend/app/services/signal_service.py`
- `backend/app/api/routers.py`
- `backend/app/api/system_routes.py`
- `backend/app/api/__init__.py` (where route assembly was cross-checked)
- `backend/seed.py`
- `backend/requirements.txt`
- `.env.example`
- `Dockerfile`
- `docker-compose.yml`
- `documentation/LIMITATIONS.md`
- `documentation/historical_original_docs/OFFLINE_AND_SYNC.md`
- `research/STAGE31_CONTROLLED_OFFLINE_CAPABILITY_VERIFICATION_REPORT.md`
- `research/STAGE24_FINAL_E2E_COMPLETION_REPORT.md`
- `research/RENDER_DEPLOYMENT_READINESS_REPORT.md`

### No implementation activity

No source, database, Docker file, deployment configuration, test, seed script, migration, ZIP, manifest, evidence directory, screenshot, or manuscript was modified.

The Git working-tree state was rechecked before report creation; no Git mutation was performed.

Protected artifact hashes remain unchanged:

- ZIP: `F4A541351B423B9A77F1AEA19346A268C48BD67E6664A0C6C022DD3BD7FDE01A`
- `RELEASE_MANIFEST.md`: `BE317E23A0BD00973A482B8D383B0E90CBCD12EE34C12D710DD4916EDD2BDB6E`
- Stage 20 database: `E3BA06536F7DBBA337DEE3C1C5F01B43660CE276ABB54C5CEE2D5DEFC5B970AA`
- Stage 22 backup: `E3BA06536F7DBBA337DEE3C1C5F01B43660CE276ABB54C5CEE2D5DEFC5B970AA`
