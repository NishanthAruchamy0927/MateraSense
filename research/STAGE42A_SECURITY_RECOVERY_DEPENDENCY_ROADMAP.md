# Stage42A — Security and Recovery Dependency Closure

**Assessment type:** Read-only architecture decision and planning  
**Project root:** `C:\Users\samik\Downloads\MaternaSense_AI_Research_Release\MaternaSense_AI_Research_Release`  
**Final readiness:** `READY FOR LIMITED TECHNICAL IMPLEMENTATION`

## Executive decision

The reports and current source support a limited, synthetic-only technical workstream: define testable contracts, exercise SQLite snapshot/restore on disposable databases, design a database-plus-upload manifest, and build reconciliation checks on fixtures. These tasks do not require access to protected data or a decision about a real hospital identity provider, backup destination, or key custody.

This status is **not** approval to implement or deploy real authentication, enable clinical writes, enroll hospital devices, store real data, select a backup destination, or conduct a production restore. Those actions depend on external decisions below. Stage35A recommends a synthetic/disposable baseline before those decisions are closed; Stage40A and Stage41A establish that the current application is not security- or recovery-ready for real clinical use.

**Immediate start boundary:** isolated test contracts and harnesses using disposable synthetic SQLite databases, upload fixtures, and new browser profiles. Do not touch the existing browser profile/IndexedDB, uncertain Stage39 operations, protected databases, verified ZIP/manifest, deployment settings, or prior evidence.

## Evidence and implementation baseline

The following required reports were read in full:

- [Stage35 edge architecture design](./STAGE35_EDGE_ARCHITECTURE_DESIGN.md)
- [Stage35A architecture decision closure](./STAGE35A_ARCHITECTURE_DECISION_CLOSURE.md)
- [Stage40A security and identity readiness](./STAGE40A_SECURITY_IDENTITY_READINESS_REPORT.md)
- [Stage41A backup/recovery readiness](./STAGE41A_BACKUP_RECOVERY_READINESS_REPORT.md)
- [Stage38 edge persistence](./STAGE38_EDGE_PERSISTENCE_IMPLEMENTATION_REPORT.md)
- [Stage39 sync engine](./STAGE39_SYNC_ENGINE_IMPLEMENTATION_REPORT.md)
- [Stage39A post-redesign integration](./STAGE39A_POST_REDESIGN_INTEGRATION_REPORT.md)

Source spot-checks were limited to dependency-critical implementation boundaries: `backend/app/core/security.py`, `backend/app/core/database.py`, `backend/app/main.py`, `backend/app/services/sync_service.py`, `backend/app/api/routers.py`, `frontend/src/services/db.ts`, `outbox.ts`, `sync.ts`, and `backend/app/services/audit_service.py`.

Verified facts informing this plan:

- `require_access` returns successfully when `API_ACCESS_TOKEN` is unset; when set, one shared bearer secret is checked. `X-Actor` and the browser-generated `device_id` are not authenticated identities. Audit rows explicitly mark actor identity as self-declared.
- SQLite connections enable foreign keys and WAL. Startup creates missing tables, runs additive schema upgrades, and creates the upload directory. The Docker startup command runs `seed.py` before Uvicorn. There is no production backup/restore or restore-safe startup mode evidenced in the reviewed implementation.
- Stage38 commits the sync observation, generated events/alerts, receipt, and audit work in one database transaction. It verified idempotent retry and DB integrity on synthetic data, but not backup/restore, physical power loss, or disk-full recovery.
- Upload bytes are written to the filesystem before the related SQLite metadata/event/audit transaction. A handled DB exception removes the file, but interruption can leave an orphan. The file is not transactionally captured with SQLite, has no stored content checksum, and is not associated with an observation.
- Stage39 preserves operation IDs and payloads across retries and only acknowledges a correlated, validated receipt. The client stores acknowledged observations in `observationQueue` and removes their `outbox` row atomically. Rejected/conflicted operations remain reviewable.
- Stage39A records two operations of uncertain provenance. Do not access, reset, remove, or rewrite them: `op-db43b930-6913-4137-a13a-fdb35d8d3bb3` and `op-45f8fcf3-034b-4e05-a7df-8438e4db2f56`.
- A restore to a DB snapshot older than a tablet acknowledgement can lose both the server receipt and clinical row after the client has removed the operation from its outbox. Current code has no restore epoch or automatic reconciliation protocol to detect/repair that state.

No runtime, migration, seed, test, database, IndexedDB, Git, deployment, or protected-data operation was performed for this planning task.

## Phase 1 — Consolidated gap register

| Area | Current implementation | Identified gap and relationship | Dependencies | Decision owner | Risk | Acceptance criteria |
|---|---|---|---|---|---|---|
| Staff authentication | Optional shared bearer token; unset by default. No accounts, identity provider, or individual session. | The token is only a shared access gate and does not provide a reliable actor for authorization or audit. | Identity source, transport, device/session binding, account lifecycle. | External: hospital IT/security selects identity provider or governed local account service. | **Critical:** default API access is not individually authenticated; shared credential compromise is not attributable. | Every protected request has a validated individual principal; anonymous requests fail closed outside an explicitly isolated demo profile. |
| Authorization and staff roles | No staff roles, permissions, or ward/patient scope in the inspected implementation. | UI visibility or possession of the shared token does not restrict reads, writes, export, or administration. | Approved role/permission matrix and patient/ward scope; authenticated principal. | External: clinical/operations governance approves roles, scopes, break-glass and correction authority. | **Critical:** broad read/write/export access without least privilege. | Server-side default-deny policy covers each route/action and scope; test matrix proves allow and deny outcomes. |
| Device identity and enrollment | Browser creates/persists a random device ID; server accepts the submitted value. No enrollment or proof. | A client label cannot identify or authenticate a tablet; sync receipts currently store unverified device ID. | Approved device ownership/enrollment flow, MDM/platform key feasibility, TLS; identity for enrollment authority. | External: device owner, enrollment administrator, MDM and platform decision. | **High:** device impersonation and ambiguous queue provenance. | Server-issued active device identity is bound to an empirically supported key/credential; unknown devices are denied; existing operation IDs remain unchanged. |
| Device revocation | No device registry, revocation endpoint, or revocation status. | A lost/stolen or replaced tablet cannot be reliably blocked; revocation must not erase its pending queue. | Device enrollment, identity/authorization, offline queue reconciliation and support process. | External: lost-device authority, response time, replacement and data recovery policy. | **High:** revoked devices may continue to access the edge; queue ownership can be ambiguous. | Revocation blocks new access while preserving queued work and routing it through the approved review/reconciliation path without altering IDs/payloads. |
| Session management | No server-issued user session, expiration, logout/revoke, or refresh lifecycle. | Shared token persistence has no user-level lifetime; there is no request-time session/device check. | Staff identity, device enrollment, credential storage, clock/trust behavior. | External policy on session duration/idle lock; technical session mechanism chosen after IdP/MDM facts. | **High:** abandoned access persists; no user switch boundary. | Expiry, logout, revoke, refresh and concurrent user-switch tests pass; authorization is checked server-side per request. |
| Offline authentication | Offline shell and IndexedDB queues exist; no offline staff-auth or lease policy. | Connectivity loss, expired credentials and local capture are not separated by an approved actor policy. | Session design, offline access decision, MDM, queue actor attribution and paper fallback. | External: permitted offline actions, maximum offline period, user switching, stale-data policy and fallback. | **Critical:** offline capture can be attributed falsely or remain accessible to an unauthorized profile user. | Expired/unknown identity does not authorize new writes contrary to policy; accepted pending work is retained unchanged and clearly distinguished from acknowledged work. |
| LAN/TLS security | Docker exposes Uvicorn on `0.0.0.0:8000`; no TLS/PKI setup in reviewed deployment files. CORS has local origins but is not access control. | No verified server identity, encrypted transport, or network boundary for a hospital LAN. | Hospital CA/hostname, DNS, firewall/VLAN, MDM trust distribution, deployment design. | External: network team and PKI/IT approve topology, certificate authority and trust lifecycle. | **Critical:** credentials and data could be exposed or altered on an untrusted network; browser trust may fail. | Supported tablet reaches only the approved edge over trusted HTTPS; expired/wrong certificates fail; exposure is restricted and documented. |
| API write protection | Routers use `require_access`; no token means pass-through. Optional token applies equally, not by user/role. | Unauthenticated writes are possible in default/demo configuration; API route coverage is not granular. | Identity, session/device, RBAC, TLS, safe profile selection and deployment controls. | External: deployment profile and allowed public-health surface; technical route inventory. | **Critical:** unauthorized writes and disclosure. | Every protected read/write/export/admin endpoint has default-deny auth and permission tests; only explicitly approved liveness routes are public. |
| Audit integrity and attribution | Minimized audit rows are transactionally written; `actor_identity=self_declared`. Same SQLite DB. | No verified actor/device/session; no immutable/tamper-evident store, integrity chain, retention policy or independent checkpoint. Audit rollback accompanies DB restore. | Staff identity + device/session, approved event taxonomy/retention, DB transaction boundary, backup verification. | External: audit retention/tamper-evidence and access-review requirement. | **High:** false attribution, manipulation, rollback or loss of accountability. | Each protected mutation has server-derived actor/device/session and outcome; transactional completeness is tested; any required tamper-evidence is verified independently. |
| SQLite backup | SQLite WAL and FK pragmas; no production backup API, agent, schedule or snapshot procedure. | A live file copy is not established as SQLite-consistent; WAL, receipts, clinical rows, events and audit must be one DB generation. | SQLite/version/filesystem capture strategy; safe write fencing; backup destination/key/security decisions. | Technical after requirements; external for target/cadence/access. | **Critical:** unrecoverable server data or invalid snapshot. | Disposable concurrent-write snapshot tests restore cleanly with `integrity_check`, `foreign_key_check`, application consistency and receipt links. |
| Upload backup | Uploads reside in filesystem separately from SQLite metadata. | A DB-only backup loses bytes; a file-only capture can mismatch rows; no content hash or observation link. | Upload capture boundary, file checksum/manifest, reconciliation policy, destination/encryption. | External for allowed content/destination/retention; technical capture format. | **High:** missing or mismatched signal files and misleading metadata. | For each synthetic backup generation, files/metadata reconcile by stable ID/hash/size; missing/orphan files are explicitly reported, never silently accepted. |
| Backup consistency | Sync clinical changes + receipt + audit are in one SQLite transaction; uploads are not atomic with DB. | There is no cross-resource snapshot boundary. Tablets may still send operations while backups capture or restores occur. | Explicit write barrier/quiescence or journaled capture protocol; upload staging; sync gate and restore epoch. | Technical design subject to approved downtime/RPO; operator approves maintenance window/restore authority. | **Critical:** point-in-time drift or mixed DB/files; connected tablets can observe stale/restored state. | Backup capture has a declared consistent boundary across DB/files; restore fences all writes/sync until verified and reconciled. |
| Backup verification | Stage38 tested integrity of a disposable live test DB, not a backup artifact. No manifest/checksum/restore test pipeline. | No assurance an artifact is complete, authentic, decryptable, schema-compatible, or restorable. | Manifest/version format, hashes/signatures decision, key access, file scan, isolated restore tooling. | Technical for format; external for signing/key custody and verification authority. | **Critical:** apparently successful but unusable/corrupt backup. | Incomplete, altered, truncated, wrong-key or incompatible artifacts fail before promotion; periodic restore drill succeeds. |
| Restore procedures | Architecture reports propose isolated restore; no restore CLI or operational runbook found. Startup can create tables/run additive upgrades; Docker runs seeding. | Normal startup may mutate an unverified restore or seed an empty DB; restore-over-newer-data protection is absent. | Restore-safe startup, write/readiness fencing, backup verification, named approval, runbook. | External: who initiates/authorizes/validates/promotes. | **Critical:** overwrite, silent data loss, unintended seed/migration. | Restore uses new isolated paths/host; source and backups remain unchanged; read-only validation precedes explicit promotion; seed/migration cannot run unexpectedly. |
| RPO and RTO | Stage35/35A contain candidate frequencies and pilot estimates, not approved objectives. | No approved loss/downtime target to select cadence, retention, test duration or capacity. | Data scope, backup destination/cadence, restore process and operator staffing. | External: clinical operations/data governance/IT. | **High:** technical design can miss actual service and data-loss tolerance. | Values, measurement boundaries and owners are approved; drills demonstrate them. Do not treat 15-minute or 60-minute draft values as commitments. |
| Tablet queue reconciliation | Outbox keeps operation ID/payload; valid receipt required; ack moves observation to local queue archive and deletes outbox. | Old DB restore may omit already-acknowledged operations; no restore epoch, checkpoint, or acknowledged-row comparison exists. Existing queued provenance is uncertain. | Restore generation/epoch, receipt+observation verification, device identity, offline auth policy, UI/review workflow. | External: process for ambiguous/unattributed work and lost tablet; technical protocol. | **Critical:** acknowledged clinical operation can disappear after rollback without automatic detection. | Pending/rejected/conflict/acknowledged/uncertain cases have explicit tested outcomes; no operation ID/payload rewrite or automatic queue clearing; mismatches block ready status. |
| Edge-server replacement | Docker volume persists across ordinary container replacement; no backup-based replacement runbook or assessed recovery automation. | Named volume does not survive host/volume loss; hostname, certificates, config and uploads may not match the restored DB. | Verified backups, approved hardware/network/TLS, safe startup, restore tooling, reconciliation. | External: hardware, network, certificate and operator ownership. | **Critical:** prolonged outage or inconsistent replacement service. | Replacement drill restores into isolated host, validates all data and trust settings, reconnects synthetic clients and meets approved RTO/RPO. |
| Disaster recovery | Synthetic process restart and simulated browser outages were tested; no physical UPS/power/disk failure or end-to-end DR drill. | No complete detection, authority, communications, paper fallback, restore, tablet rejoin, rollback, or drill record. | All security/recovery controls above, approved continuity procedure, staff training and facilities. | External: hospital/operator incident command, paper fallback, notifications and physical infrastructure. | **Critical:** recovery could be unsafe, incomplete, or exceed tolerance. | Repeated technical and operator drills, with simulations separated from physical tests, prove recovery and rollback against approved objectives. |

## Phase 2 — Dependency analysis

### Dependency graph

```text
External identity + approved roles/scopes ──► Staff principal ──► Session management
                                            │                    │
                                            └──► Audit actor      └──► Offline-auth policy

MDM/device ownership + key feasibility + approved enrollment
                    ──► Device identity/enrollment ──► Device revocation
                                  │                       │
                                  ├──► Sync user/device binding
                                  └──► Audit device/session └──► queued-work review on reconnect

Network/VLAN + local CA/hostname ──► Trusted HTTPS ──► Auth/session/device credential transport

SQLite snapshot method ─┐
Upload snapshot protocol ├──► Cross-resource generation/manifest ──► Verified isolated restore
Backup destination/key ─┘                                                 │
                                                                          ├──► Restore epoch/fence
Existing Stage39 receipt semantics ────────────────────────────────────────┤
                                                                          ▼
                                                   Tablet queue reconciliation ──► write-ready promotion
```

Parallel work is possible only in isolated, non-production scopes: requirements-independent contract prototypes; synthetic SQLite snapshot and corruption tests; upload reconciliation against fixtures; and test-only audit schema/design. They must converge on one approved manifest, security boundary and restore epoch before an integrated edge can be called recoverable.

### Required cross-domain dependency conclusions

1. **Staff identity → audit attribution.** An audit `actor` becomes trustworthy only when derived from a validated staff principal, not `X-Actor` or a display name. Design the audit event to accept an immutable principal identifier and source context, but do not claim attribution before the identity provider and claim mapping are approved. Audit actor fields and auth must be developed/tested together.
2. **Device identity → synchronization.** Existing receipts fingerprint operation payloads and store submitted device IDs, but those IDs are self-declared. Enrollment must authenticate device identity before receipts can be bound to it. Preserve the existing operation ID and payload-hash semantics; device identity augments provenance and must not become a reason to regenerate queued IDs.
3. **Authentication → offline operation.** Offline capture must have a deliberate policy for user identity, session expiry, shared tablet and stale cached data. A login implementation alone cannot authorize offline writes. External policy determines permitted offline actions; technical tests can simulate expiry and ensure queues are preserved.
4. **Session expiry → pending observations.** Expiry should govern new actions/submission according to policy, not erase previously captured intent. The current client keeps pending work until a correlated receipt; preserve this. Expired credentials must yield a visible hold/review or allowed re-authenticated submission, never false acknowledgement or silent deletion.
5. **Device revocation → queued operations.** Revocation can stop future access, but queued data may have been created before theft/revocation and has no verified actor binding. A revoked device must not be allowed to submit normally; preserve its queue and route it to authorized review/recovery. The hospital must define the owner of the queued data and lost-device process.
6. **Backup consistency → operation receipts.** Stage38 commits supported sync mutation, generated events/alerts, receipt and audit atomically in SQLite. An SQLite-consistent snapshot therefore preserves those DB-side facts together. It does not include upload bytes or prove that receipts are still available to tablets; manifest and restore checks must verify receipt-to-observation relationships.
7. **Database restoration → tablet reconciliation.** An older restore can erase receipts for operations the tablet already acknowledged and removed from its outbox. Before restored edge writes resume, fence clients, establish a restore generation/epoch, compare available tablet operation state to restored receipts/records, and hold mismatches for explicit recovery. A normal successful database integrity check is insufficient.
8. **Upload storage → database recovery.** Upload files and metadata are not atomic; current metadata lacks file hashes and observation association. Capture the database and upload generation under one barrier or journaled protocol, then cross-check row/file hashes. Orphan/missing cases must be visible and reviewed; never guess links from filenames.
9. **TLS → local edge deployment.** Staff sessions, device credentials and clinical data cannot be protected merely by CORS or a local token. The hospital must approve local CA, DNS/hostname and network boundaries; technical HTTPS and certificate-failure tests can be prepared with test certificates but production trust distribution and binding must wait.
10. **Connected tablets during backup/restore.** Do not assume a backup can safely restore while tablets continue synchronizing. A SQLite online snapshot may be internally consistent, but restoring its older point under active clients can create duplicate/conflicting views and hide already-acknowledged work. Backups need a documented cross-resource boundary; restore must fence writes and synchronization, validate, establish the new epoch, reconcile, then explicitly re-enable clients.
11. **Startup and promotion.** The current FastAPI lifespan creates missing tables and upgrades schema; Docker starts a seed script before Uvicorn. Restore validation must run before ordinary startup. A production recovery profile must suppress seed/migration until an authorized, version-compatible restore is validated.
12. **Audit and restore history.** A database restore also rolls back the database audit table. The restore action itself therefore needs a separately protected recovery record or approved external checkpoint. The mechanism and retention depend on the organization's audit integrity policy.

## Phase 3 — External decision register

| Decision requiring approval | Decision owner | What depends on the decision | Must not be assumed |
|---|---|---|---|
| Staff identity provider: organization SSO/OIDC or governed local identity service | Hospital IT/security | Principal mapping, login/session implementation, credential lifecycle and outage behavior | That an IdP exists or that local credentials are authorized |
| Staff roles, permissions, ward/patient scopes, correction/export and break-glass rules | Clinical governance and operations | RBAC matrix, route permissions, review/approval workflow and test oracle | That proposed Nurse/Midwife/Obstetrician/Supervisor/Admin roles are approved |
| Tablet owner, assigned/shared-device model and enrollment authority | Clinical operations, IT/device owner | Enrollment ceremony, user switching, queue attribution and replacement support | That tablets are individually assigned or that a shared account is acceptable |
| MDM/kiosk/browser profile, storage persistence, lock, encryption, updates and remote wipe | Hospital IT/MDM and data governance | Supported device identity mechanism, offline cache policy, key protection, profile loss behavior | That browser storage is app-encrypted or survives OS/profile loss |
| Local CA, hostname/DNS, certificate trust, renewal, expiry and recovery | Hospital PKI/IT | HTTPS termination, tablet trust, device certificate design, replacement host process | That self-signed/plain HTTP is acceptable or that mTLS works in the chosen PWA platform |
| LAN/VLAN/firewall, management access, egress and allowed tablet-to-edge paths | Network/security team | Listener binding, CORS origins, network tests, deployment topology and external sync isolation | That localhost CORS defaults protect the service or that public exposure is allowed |
| Backup destination and whether copies may leave the site | Data governance and IT operations | Backup storage adapter, transfer controls, recovery reachability, offline copy design | Any cloud, external or removable-media target |
| Encryption standard, key custody, escrow/recovery, rotation, separation of duties | Security/key owner | Backup encryption, access control, restore credentials and key-loss tests | Key ownership, key escrow, or that encrypted but unrecoverable backups are acceptable |
| Retention and deletion policy for DB, uploads, receipts, audit, manifests and offline copies | Data governance/records owner | Rotation, lifecycle deletion, capacity planning and audit verification | Retention duration or deletion authority |
| RPO, RTO, backup frequency and full/offline cadence | Clinical operations, data governance and IT | Snapshot scheduling, storage sizing, restore-drill objectives and service readiness | Stage35/35A candidate numbers as approved commitments |
| Who initiates, authorizes, validates and promotes a restore; emergency authority | Hospital/operator incident governance | Restore workflow, separation of duties, outage communications and release gate | That engineering may independently restore or overwrite an edge |
| Offline access after session expiry; allowed operations, lease, user switching and stale-data limit | Clinical governance and security | Offline authentication, expiry behavior, action controls and test criteria | That a session can be ignored offline or that queued data should be deleted |
| Lost/revoked-device queue handling and data ownership | Clinical operations/security | Device revocation, reconnect review, staff attribution and replacement process | That queued work from a revoked device is automatically trusted or discarded |
| Paper fallback, notification, reconciliation and downtime procedure | Clinical operations | Offline UX, edge unavailable response, service restoration and drill scenarios | That a technical queue substitutes for clinical continuity policy |
| Upload/CTG workflow, file-to-observation association and storage governance | Clinical operations/data governance | Upload scope, offline queue decision, relationship schema, backup scope and retention | That current one-shot uploads are safely recoverable or can be dropped |
| Audit retention and required tamper-evidence | Compliance/audit governance | Hash chain/signing/external sink, key management, backup and restore checks | That an ordinary SQLite audit table is immutable |
| UPS, physical replacement, facilities, after-hours response and power-loss tests | Facilities/IT operations | Shutdown threshold, hardware test plan, RTO and edge replacement procedure | Stage35 runtime suggestion or lab simulation as a site capability |
| External synchronization permission and destination | Data governance/security | Connector scope, credentials, data flow and independent outage handling | That external synchronization is needed or approved |

## Phase 4 — Independently implementable technical foundations

| Candidate work | Decision | Justification and limits |
|---|---|---|
| Specify a versioned backup manifest and validation contract | **Can begin as design + synthetic fixtures.** | Stage35/35A and Stage41A call for DB/build/schema version, upload inventory, checksums and completion status. Define neutral fields and versioning without selecting a destination, retention or key custody. Avoid including secrets or real clinical content. |
| SQLite consistency testing on disposable databases | **Can begin now in isolated tests only.** | SQLite WAL/FK use and Stage38 transaction evidence are known, while backup is unverified. Test supported SQLite backup API or stopped-process methods against concurrent synthetic transactions; do not treat a checkpoint command as a backup or touch an existing database. |
| Upload-file reconciliation tool/prototype | **Can begin against generated fixtures and a disposable DB.** | Stage38 confirms the file/DB atomicity gap, and Stage41A identifies no checksums/observation association. Prototype report-only checks for missing/orphan/hash mismatch. Do not alter production schema or delete/quarantine existing files. Association policy remains open. |
| Backup checksum/completeness verification | **Can begin in tests.** | Hashes and manifest completeness are technical and policy-neutral for accidental corruption. A hash alone is not authenticity/tamper protection; signatures and keys require approval. |
| Restore verification using disposable copies | **Can begin in test harness; no operational restore.** | Isolated restoration and DB integrity/FK checks can be exercised synthetically without a destination decision. Build to a new temporary target and never overwrite source. No source path, browser profile or protected DB can be used. |
| Audit event schema/design | **Can begin as a non-migrating contract.** | Stage40A/Stage35A establish the need for server-derived actor/device/session and transactional audit. A principal-neutral event interface and tests using fake principals can be designed. Final fields, tamper mechanism, retention and any schema migration wait for policy and identity decisions. |
| Authentication interface/provider adapter | **Can begin as an interface and mock-provider contract, not production authentication.** | Provider-agnostic principal/session abstractions reduce coupling. A fake IdP can test fail-closed routing and actor propagation. Do not choose OIDC/local accounts, claim semantics, token storage or offline policy without approval. |
| Device enrollment interface | **Can begin as protocol/design and fake-device tests, not enrollment service activation.** | Server-side enrollment and revocation are clear needs, but key storage and enrollment authority are unresolved. Define interface and denial cases; production key type, pairing flow, MDM integration and replacement policy must wait. |
| TLS test harness | **Can begin with loopback-only self-issued test certificates.** | Certificate validation and wrong/expired-certificate failures are technically testable. This does not select the hospital CA, alter deployment config, distribute trust, or authorize LAN exposure. |
| Restore fence/epoch state-machine model | **Can begin as an isolated model and property tests.** | Stage35 describes server checkpoints; Stage41A identifies restore rollback of acknowledged receipts as the key gap. Model transitions with synthetic IDs and define invariants before changing client/server schemas. |
| Real backup scheduling, retention deletion, destination, encryption rollout, restore endpoints, device enrollment, role assignment or offline access | **Must wait.** | Each has external policy/security effects or may expose data, delete artifacts, change authentication, or impact clinical operation. No present approval permits these changes. |

## Phase 5 — Ordered implementation roadmap

Roadmap stages below describe future work only. This assessment did not execute them. Each stage requires a separate authorized implementation task and its own isolated test setup. “Rollback” means preserve originals and restore to a separate target; it never means deleting a queue, source DB, prior evidence, or only valid backup.

### Stage 0 — Decision closure and isolated test contract

- **Objective:** Record external decisions, system boundaries, synthetic-only policy and staged promotion authority; define contracts without selecting unavailable policy.
- **Prerequisites:** None for planning. No production change.
- **Files/modules likely affected:** New architecture/test documentation and isolated test harness only; no current application source, deployment, or evidence changes.
- **Database implications:** Ephemeral synthetic SQLite fixtures only; no schema migration.
- **Security implications:** Mark mock identity and test TLS as non-production. Preserve protected DB guard and existing Stage39 queue semantics.
- **Required tests:** Decision-register completeness; contract validation for identity, device, audit event, backup manifest, and restore states.
- **Failure-injection tests:** Tabletop lost tablet, edge loss, expired credentials offline, key unavailable, backup destination unavailable, restore approval unavailable.
- **Acceptance criteria:** Every unresolved external owner and dependency is named; exact synthetic test paths are isolated; no policy value is invented; Stage39 identifiers and receipt rules are explicit invariants.
- **Rollback/preservation:** No application, database, IndexedDB, deployment, prior report/evidence, ZIP/manifest, or Git changes.

### Stage 1 — Synthetic security and recovery test harness

- **Objective:** Create repeatable disposable test fixtures for fake identity/device principals, SQLite snapshots, uploads, and queue state transitions.
- **Prerequisites:** Stage0 boundary; test data fully synthetic and paths verified as disposable.
- **Files/modules likely affected:** Test-only backend fixtures and test utilities; frontend test helpers may use a new isolated browser context/profile. No production database/configuration change.
- **Database implications:** Unique temporary DB per run; assert resolved DB path is not a protected or existing user path; preserve DB plus WAL as test evidence when needed.
- **Security implications:** Mock credentials/certificates only; fail closed by default in tests; no actual secret or identity-provider dependency.
- **Required tests:** Test startup/teardown isolation, clean DB creation, DB/file fixture pairing, distinct browser profile, no cross-test queue reuse.
- **Failure-injection tests:** Test path collision, permission denial, process interruption, fixture cleanup failure. Never auto-delete an unresolved path.
- **Acceptance criteria:** Harness proves its target is a new disposable location and can be stopped/cleaned without touching project/release/protected state; test outputs clearly label simulations.
- **Rollback/preservation:** Remove only explicitly created per-run temporary artifacts after confirming their exact resolved path; no broad cleanup.

### Stage 2 — Provider-neutral identity, device and audit contracts

- **Objective:** Define interfaces and invariants before any identity provider, staff roles or device key mechanism is selected.
- **Prerequisites:** Stage0; Stage1 test harness.
- **Files/modules likely affected:** Test-only contract modules or architecture-facing interfaces around `backend/app/core/security.py`, audit service and sync request context; do not alter production route behavior yet.
- **Database implications:** No production schema change; fake principal/device data in disposable test DB only.
- **Security implications:** Explicitly distinguish authenticated user ID, display name, device ID, session ID and operation ID. Reject self-declared actor/device identity in contract tests. Mock principal must never be treated as deployment auth.
- **Required tests:** Missing/invalid principal, unknown device, revoked device, identity-provider unavailable, user/device mismatch, audit event actor binding.
- **Failure-injection tests:** Spoof `X-Actor`, substitute device ID, expired session, compromised test key, fake provider timeout.
- **Acceptance criteria:** Interfaces allow provider selection later; route authorization consumes a validated principal abstraction; no claim that real auth, enrollment, or attribution exists.
- **Rollback/preservation:** Keep this as design/test-only until external approvals; no IndexedDB transformation or production migration.

### Stage 3 — SQLite snapshot and DB-only restore proof

- **Objective:** Verify one selected SQLite-aware snapshot approach can preserve a consistent database image and restore it into a new disposable location.
- **Prerequisites:** Stage1; documented SQLite version and test filesystem; Stage0 test boundary. No production destination required.
- **Files/modules likely affected:** Test-only snapshot prototype around `backend/app/core/database.py`; future backup module behind no production scheduler.
- **Database implications:** Use generated DB with concurrent synthetic `atomic` writes, receipts, alerts/events and audit. Capture WAL-aware snapshot by candidate SQLite backup API or controlled shutdown. Do not mutate existing DB.
- **Security implications:** No real encryption keys or destination credentials. Snapshot artifacts remain synthetic and local to the test harness.
- **Required tests:** Snapshot/reopen, `PRAGMA integrity_check`, `foreign_key_check`, observation/event/alert/audit/receipt consistency, same-ID retry after restore.
- **Failure-injection tests:** Kill snapshot mid-copy, SQLite busy, truncated/corrupted artifact, disk-full in isolated quota, crash around transaction commit, WAL retained at capture.
- **Acceptance criteria:** Incomplete snapshots are rejected; valid snapshot restores and passes DB/application invariants; no conclusion of production RPO/RTO or physical resilience.
- **Rollback/preservation:** Source test DB stays unchanged and is hashed before/after; restore target is new; preserve prior known-good test artifacts until explicit test cleanup.

### Stage 4 — Upload manifest and cross-resource consistency proof

- **Objective:** Validate a coordinated generation containing DB and uploaded files, with explicit missing/orphan/hash outcomes.
- **Prerequisites:** Stage3; generated upload fixtures; choose a synthetic write-barrier/journal model for tests, not a site downtime policy.
- **Files/modules likely affected:** Test-only upload manifest/reconciliation code near `backend/app/api/routers.py` and signal service; later production areas may include `UploadedSignal` model.
- **Database implications:** Fixture DB includes synthetic upload metadata. Do not add columns or associate files with observations absent an approved product/data model decision.
- **Security implications:** Treat all fixture files as sensitive-like test material; no external transfer. Hashes prove accidental integrity only, not origin/tamper resistance.
- **Required tests:** Exact row-to-file matching, file hash/size, missing file, orphan file, duplicate metadata, path traversal attempt, capture boundary consistency.
- **Failure-injection tests:** Crash after file write before DB commit; remove or alter fixture; interrupt file copy; DB changes during capture; generation mismatch.
- **Acceptance criteria:** Manifest declares one cross-resource generation; all mismatches are visible and prevent “complete/healthy” status; tooling does not delete or guess associations.
- **Rollback/preservation:** Test-only generated files and DB; no current upload directory modification and no automatic orphan cleanup.

### Stage 5 — Authentication, device enrollment, authorization and trusted transport

- **Objective:** Implement approved security controls and bind every protected API action and audit event to a user, active device and session.
- **Prerequisites:** Hospital approval of identity provider, roles/scopes, enrollment/MDM/key feasibility, TLS/PKI/network, session and offline policies. Stages2 contract accepted; test TLS and isolated environment ready.
- **Files/modules likely affected:** `backend/app/core/security.py`, `config.py`, router dependencies, `system_routes.py`, `audit_service.py`; new identity/device/session services; `frontend/src/services/appSettings.ts`, `api.ts`, session UI; edge TLS/health/deployment modules only under separate deployment authorization.
- **Database implications:** Additive users/roles/devices/sessions and trusted audit references only after migration plan and backup-first validation; test migrations only on disposable DB.
- **Security implications:** Default-deny protected routes; no long-lived shared browser token; permission and record scope server-enforced; verified TLS; CORS remains defense-in-depth only.
- **Required tests:** Anonymous/invalid/expired session, IdP outage, wrong role/scope, export/admin access, unregistered/revoked device, audit identity spoof, CSRF/session storage as applicable, TLS hostname/expiry failure.
- **Failure-injection tests:** IdP/LAN unavailable, CA/certificate expiry, device revoke during active sync, edge restart with sessions, clock skew and MDM/key loss.
- **Acceptance criteria:** Approved routes fail closed unless explicitly public; every allowed mutation uses server-validated actor/device/session; route matrix and certificate tests pass; no assumed role policy.
- **Rollback/preservation:** No rollback that reopens anonymous writes. Maintain separately versioned synthetic deployment and preserve all queued work/receipts; schema migrations additive and rehearsed.

### Stage 6 — Sessions, offline access and revocation-aware queue handling

- **Objective:** Implement policy-approved offline session behavior without losing or misattributing pending operations.
- **Prerequisites:** Stage5; explicit decisions on session age, offline actions, shared tablets, revocation, queue ownership, stale-cache limits and paper fallback.
- **Files/modules likely affected:** `frontend/src/services/db.ts`, `outbox.ts`, `sync.ts`, `api.ts`, `appSettings.ts`, offline UX; backend auth/session/device-revocation and sync authorization.
- **Database implications:** Minimal additive metadata for new operations only if required. Existing operation IDs/payloads remain byte/semantics-stable; do not retrofit actor provenance by assumption.
- **Security implications:** Auth expiry controls new actions/submission according to approved policy; offline queues remain stored; revoked tablet operations are held for explicit review.
- **Required tests:** Offline expiry, browser restart, staff switch, device revoke, reconnect under another user, pending/acknowledged/rejected/conflict/uncertain states, persistent queue preservation.
- **Failure-injection tests:** Expire credential while offline; revoke tablet before reconnect; lost response after server commit; browser storage write failure/quota; attempt queue clear/reset paths.
- **Acceptance criteria:** No false acknowledgement; no deletion/re-keying/rewrite of queued operations; attribution is not fabricated; access and queue state communicate separately.
- **Rollback/preservation:** Non-destructive IndexedDB schema migration only after test; retain existing stores and all records, including the two uncertain-provenance operations, without accessing them.

### Stage 7 — Synchronization identity binding and restore-epoch protocol

- **Objective:** Bind new sync operations to authenticated user/device while making old-restore gaps detectable and recoverable.
- **Prerequisites:** Stages5–6; accepted protocol for unauthenticated legacy operations; documented snapshot/restore generation; security reviewer approval.
- **Files/modules likely affected:** `backend/app/services/sync_service.py`, `system_routes.py`, models/receipt/audit; `frontend/src/services/sync.ts`, `outbox.ts`, `db.ts`; recovery status/health interfaces.
- **Database implications:** Candidate fields/tables for user/device binding, server restore epoch, checkpoint/change journal and reconciliation outcomes. Add only after synthetic migration review; retain receipts and original hashes.
- **Security implications:** Device/user binding supplements existing idempotency; does not replace canonical payload fingerprint. Role authorization applies to each operation.
- **Required tests:** Same ID/same payload duplicate; changed payload conflict; legacy receipt; matching/missing receipt after older restore; user/device mismatch; partial batch and response loss; server-to-client checkpoint.
- **Failure-injection tests:** Restore DB to before a committed-and-acknowledged operation, then compare tablet archive; restore before pending operation; drop response, interrupt reconciliation, and disconnect network at each phase.
- **Acceptance criteria:** Edge stays fenced until restore epoch is communicated and reconciliation completes; pending operation uses same ID/payload; acknowledged-but-missing record raises visible review/block state; no silent reapply or invented actor.
- **Rollback/preservation:** Preserve old receipt semantics and compatibility path; never clear IndexedDB, synthesize new operation IDs, or discard review rows. Only use fresh test profiles.

### Stage 8 — Backup format, encryption, scheduling and access control

- **Objective:** Turn verified synthetic DB/upload capture into an operationally secured backup subsystem.
- **Prerequisites:** Stages3–4 passed; destination, encryption/key custody, retention, RPO/RTO, cadence, offline-copy and backup owner approved; security architecture available.
- **Files/modules likely affected:** New backup agent/CLI, manifest/reconciliation modules, configuration/monitoring, database and upload services, deployment volume/backup identity integration.
- **Database implications:** Backup history/integrity metadata only if approved; snapshot includes whole DB including observations, alerts/events, audit and sync receipts. Schema/version recorded.
- **Security implications:** Separate app and backup identities; encrypt in transit/at rest; key recovery/rotation tested; manifest signing only if approved; no normal app-account deletion of all backup copies.
- **Required tests:** Concurrent snapshot, manifest, hashes, encryption/decryption, access restrictions, scheduling, retention selection, job alerts, full restore, key rotation.
- **Failure-injection tests:** Missing/revoked key, destination unavailable, quota full, overlapping jobs, interrupted copy, checksum/signature mismatch, permissions error, retention cleanup interruption.
- **Acceptance criteria:** Only complete verified generations are published; approved cadence/retention enforced; artifacts decrypt and restore with authorized recovery credentials; independent copy policy demonstrably works.
- **Rollback/preservation:** Disable scheduling rather than remove backups; do not overwrite last verified generation; deletion only under approved retention policy and with verified replacement.

### Stage 9 — Isolated restore, edge replacement and disaster-recovery drills

- **Objective:** Prove operators can recover the edge and uploads without overwriting current state, then reconcile tablets before service resumes.
- **Prerequisites:** Stages5–8; restore authority, physical/IT owners, paper fallback, incident communications, RPO/RTO and support contacts approved.
- **Files/modules likely affected:** Restore verifier, write/readiness fencing, seed/migration controls, operator runbook, monitoring, edge deployment and replacement procedure.
- **Database implications:** Restore DB and uploads to a new path/host; validate versions, counts/checksums/integrity, foreign keys, receipts, audit and upload associations before promotion.
- **Security implications:** Separate restore initiator/approver, recoverable key access, trusted TLS identity for replacement, audit restore action outside the restored audit history as required.
- **Required tests:** Full restore, partial restore refusal, version mismatch, upload reconciliation, old-snapshot replay, server replacement, tablet rejoin and rollback.
- **Failure-injection tests:** Process/OS restart, simulated and controlled lab power loss, disk quota/corruption, host/volume loss, wrong key, lost network during recovery, interrupted restore, active clients attempting writes.
- **Acceptance criteria:** Verified service meets approved RPO/RTO; all active tablets are fenced until generation/epoch reconciliation; test evidence distinguishes software simulation from physical hardware; operators rehearse recovery and rollback.
- **Rollback/preservation:** Keep original server data and uploads unchanged until promotion authorization; retain failed restore target/evidence per policy; preserve pending/rejected/conflicted/uncertain browser operations.

### Stage 10 — Production deployment gate (separate from technical foundations)

- **Objective:** Decide whether the assembled controls and operational evidence are sufficient for a narrowly scoped deployment.
- **Prerequisites:** All previous stages accepted; external decisions documented; clinical, security, privacy, IT, facilities and data-governance sign-offs.
- **Files/modules likely affected:** Approved deployment configuration and operational docs; not modified by this roadmap.
- **Database implications:** Migration/backup/restore plan explicitly approved for a designated environment; no protected database altered without a separate authorized change.
- **Security implications:** Threat model, route permissions, TLS, MDM, audit, key management, incident response, vulnerability process and monitoring reviewed.
- **Required tests:** Full suite, multi-device browser tests, route authorization matrix, offline/session/revoke flows, backup/restore drills, physical edge hardware/network tests, operator tabletop.
- **Failure-injection tests:** Approved scope covering auth provider, LAN/CA, device loss, edge failure, backup loss, old restore and paper reconciliation.
- **Acceptance criteria:** Explicit organizational approval and tested evidence; no claim of hospital readiness, clinical validity or regulatory compliance beyond the approved scope.
- **Rollback/preservation:** Reversible deployment plan with retained prior verified backups and no queue reset; operator-authorized rollback only.

### Workstream separation

- **Can proceed immediately, limited to synthetic scope:** Stages0–4, plus provider-neutral interface/restore-epoch models from Stages2 and 7. These produce design/tests only and do not activate controls or change application behavior.
- **Security foundations that must wait:** Stages5–7 require decisions on identity, role scope, device enrollment, TLS/PKI, offline access and queue ownership. Mock-based contract tests can proceed, but live authentication/session/device policy cannot.
- **Backup foundations that must wait for external data policy:** Stage8 may build on the synthetic proof, but scheduling, encryption, retention, destination, key custody and operations require approval.
- **Production deployment and DR:** Stages9–10 require approvals, facilities/network ownership, restore authority, approved objectives, and physical/operator drills. No live restore while tablets can synchronize.

## Phase 6 — Overall readiness assessment

**`READY FOR LIMITED TECHNICAL IMPLEMENTATION`**

This status permits only isolated, synthetic, non-deployment work: contract design, fake-principal/security tests, disposable SQLite snapshot/restore experiments, generated upload fixtures, checksums/manifests, and reconciliation state-machine tests. The readiness boundary is intentionally narrower than “ready to implement security” or “ready for edge deployment.”

### May begin immediately

- Versioned backup manifest and validation contract using synthetic fixtures.
- SQLite-aware snapshot/restore experiments on newly created disposable DBs.
- Upload file/metadata reconciliation checks against generated test files.
- Hash/completeness failure tests; clearly distinguish checksum from authenticity.
- Fake identity/device interfaces and fail-closed contract tests, without selecting a provider or policy.
- Restore epoch and tablet-state reconciliation model/property tests using newly created synthetic queues.
- Test TLS certificate validation on loopback only.

### Must wait for explicit external decisions

- Production identity provider/local account service, credential lifecycle, staff role/scope matrix and break-glass.
- Device ownership, enrollment authority, MDM/platform key support, revoke/replacement and queued-work handling.
- HTTPS trust chain, hostname, network/VLAN/firewall/egress and production binding.
- Offline authentication, session expiry, staff switching, stale-cache and paper fallback policy.
- Backup destination, encryption/key custody, retention, cadence, RPO/RTO and backup ownership.
- Restore authorization, promotion authority, recovery communications and production edge replacement.
- Any production schema migration, synchronization protocol rollout, backup scheduling, deployment change or test against existing browser/database state.

No real-data or clinical use is supported by this decision. The Stage39 uncertain-provenance operation IDs remain a preservation issue, not test input. The verified ZIP, release manifest, protected databases, prior reports and evidence remain out of scope and unchanged.
