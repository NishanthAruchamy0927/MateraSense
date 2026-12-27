# Stage41A — Backup, Restore and Disaster Recovery Readiness Assessment

**Assessment type:** Read-only architecture and implementation audit  
**Project root:** `C:\Users\samik\Downloads\MaternaSense_AI_Research_Release\MaternaSense_AI_Research_Release`  
**Final status:** `NOT READY — RECOVERY ARCHITECTURE GAPS`

## Executive summary

The application has persistent SQLite storage, a separate upload-file directory, and a browser-side IndexedDB cache/outbox. It does **not** implement scheduled or automated backup, an application-consistent database-plus-upload snapshot, retention/rotation, backup encryption or access controls, restore automation, or a tested operational recovery runbook. A Docker named volume preserves data across ordinary container replacement, but is not a backup.

The existing database transaction boundary is useful: a committed sync observation, generated events/alerts, audit row, and `SyncReceipt` are written together. The SQLite database runs in WAL mode. Neither property provides a backup copy. Upload files remain outside that transaction: the upload endpoint writes a file and then commits metadata/audit records in SQLite. An exception in the handled database path removes the file, but process interruption between file write and database commit can leave an orphan. Conversely, loss of a file leaves metadata pointing to a missing asset. The database row has no stored content checksum, and uploads have no observation association.

Stage38 verified synthetic persistence/retry and database integrity in a disposable environment. It explicitly did not verify backup/restore, disk-full behavior, or physical power-loss recovery. Stage39/39A verified selected synchronization behavior using synthetic data and simulations, not restoration of an edge database or the two uncertain-provenance tablet records.

The proposed recovery approach is a coordinated, SQLite-aware snapshot plus a versioned upload-file set and manifest, followed by isolated restore validation and explicit tablet reconciliation. RPO, RTO, destination, retention, encryption-key custody, and restore authority remain unapproved external decisions. The two uncertain-provenance operation IDs from Stage39 remain untouched and must not be cleared or rewritten.

## Scope, evidence, and preservation

### Mandatory reports reviewed

- [Stage35 edge architecture design](./STAGE35_EDGE_ARCHITECTURE_DESIGN.md)
- [Stage35A architecture decision closure](./STAGE35A_ARCHITECTURE_DECISION_CLOSURE.md)
- [Stage38 edge persistence report](./STAGE38_EDGE_PERSISTENCE_IMPLEMENTATION_REPORT.md)
- [Stage39 sync engine report](./STAGE39_SYNC_ENGINE_IMPLEMENTATION_REPORT.md)
- [Stage39A post-redesign integration report](./STAGE39A_POST_REDESIGN_INTEGRATION_REPORT.md)
- [Stage40A security and identity readiness report](./STAGE40A_SECURITY_IDENTITY_READINESS_REPORT.md)

Stage35's backup section is a proposal, not implementation evidence. Stage35A explicitly says no backup agent exists, calls for coordination between SQLite and uploads, and notes that tablet checkpoint/snapshot-epoch behavior may be needed. Stage38 records upload/database atomicity limitations and explicitly lists backup/restore as unverified. Stage39/39A do not claim physical power-loss or restore validation.

### Current implementation inspected

- `backend/app/core/config.py`, `database.py`, `unit_of_work.py`, `db_guard.py`
- `backend/app/main.py`
- `backend/app/models/models.py`
- `backend/app/api/routers.py`
- `backend/app/services/signal_service.py`, `audit_service.py`, `sync_service.py`
- `frontend/src/services/db.ts`, `outbox.ts`, `sync.ts`
- `Dockerfile`, `docker-compose.yml`
- Search of backend application code for backup/snapshot/restore functionality and recovery-related paths

This was a static code/configuration review. No database file, protected Stage20/Stage22 artifact, browser profile, IndexedDB contents, or queued operation was opened. No server, migration, seed, backup, restore, test, or Git command was run. No project file was changed except this report.

The two Stage39 uncertain-provenance operations remain unresolved and untouched:

- `op-db43b930-6913-4137-a13a-fdb35d8d3bb3`
- `op-45f8fcf3-034b-4e05-a7df-8438e4db2f56`

## Phase 1 — Current backup assessment

| Capability | Verified current state | Conclusion |
|---|---|---|
| Automated database backups | No backup agent or SQLite backup API/snapshot routine found in `backend/app`. The application opens one configured database through SQLAlchemy. | Not implemented. |
| Consistent SQLite snapshots | SQLite connections enable `foreign_keys=ON` and `journal_mode=WAL`. No production checkpoint/backup sequence was found. A Stage38 test uses `PRAGMA wal_checkpoint(FULL)` for a disposable restart/integrity probe; this is test evidence, not an automated snapshot workflow. | Not implemented. Copying a live main database file without WAL-aware coordination is not established as consistent. |
| Upload-file backups | Upload files are written under `UPLOAD_DIR`; no backup/copy/checksum workflow for them was found. | Not implemented. |
| Scheduling | No in-application scheduler or scheduled backup configuration found. The background overdue-alert sweeper is unrelated to backups. | Not implemented. |
| Retention and rotation | No backup retention, rotation, expiry, or restore-point selection policy is implemented. | Not implemented; policy requires approval. |
| Backup integrity verification | No backup manifest/checksum/restore-verification pipeline found. Stage38's disposable test checks database integrity and foreign keys after its restart probe, not backup artifacts. | Not implemented. |
| Backup encryption | No backup encryption or key-management mechanism found. Host or volume encryption is not established by this source review. | Not implemented/verified. |
| Backup access controls | The Docker application runs as an unprivileged `maternasense` user and owns `/data`, but no separate backup identity, destination ACL, immutable copy, or backup deletion boundary is configured. | No backup-specific access control. |
| Recovery documentation | Stage35/35A describe proposed snapshot and restore procedures; Stage38/39 reports document limitations and test evidence. No current operational restore runbook or executable recovery tool was found in the application modules. | Design guidance exists; operational procedure is not ready or drilled. |
| Restore automation | No restore utility, recovery command, or restore endpoint found in application code. | Not implemented. |
| Persistent storage | Docker Compose mounts a named `maternasense_data` volume at `/data`, where the configured SQLite DB and upload directory reside. This supports container persistence but not independent recovery from volume loss, corruption, or deletion. | Persistence only; not backup. |

### Relevant startup and storage behavior

- Default configuration places the demo SQLite database under `backend/data/demo` and uploads under `backend/data/demo/uploads/signals`; the paths are independently configurable.
- The Docker image configures the SQLite file as `/data/maternasense_demo.db`, uploads as `/data/uploads/signals`, and mounts `/data` as a volume.
- SQLite starts in WAL mode and enables foreign keys per connection. No explicit `synchronous` policy or ongoing WAL backup/checkpoint service was found in application startup.
- FastAPI startup calls `Base.metadata.create_all()` and the additive `upgrade_schema()` routine, then creates the upload directory. A restore must therefore be validated before the normal application is started; startup can make additive schema changes.
- The Docker command runs `seed.py` before Uvicorn. The image documentation describes this as non-destructive seeding of an empty database. A recovery deployment must still explicitly disable demo seeding and verify the restored data before application startup; an empty/partial restore must not silently become a seeded demo.

## Phase 2 — Data consistency and recovery dependencies

| Data class | Current location/relationship | Recovery requirement and risk |
|---|---|---|
| Patient, observation, alert, event, handover, configuration | SQLite tables. Clinical mutations generally use `atomic()` for transactionally related writes. | Restore the whole DB from one SQLite-consistent point; do not pick tables from different backups. Validate foreign keys and application-level links. |
| Observation operation receipts | `sync_receipts` table keyed by `client_op_id`; applied observation receipts link to observations with a restrictive foreign key/check constraint. | Restore observations and receipts together. A restore that has one but not the other can violate constraints or lose retry/idempotency knowledge. Verify receipt-to-observation linkage and payload-fingerprint history. |
| Clinical observations and generated alerts/events | Written together with audit/receipt for Stage38 sync operations; alerts may reference observations. | Preserve transaction consistency and validate counts/associations; an observation and its generated event/alert must not be split across snapshots. |
| Audit records | SQLite `audit_log`, often written in the mutation transaction. | Include audit rows in the same DB snapshot. Audit is not cryptographically tamper-evident and a restore can roll audit history back with the database. Validate presence/continuity to the extent available; do not claim immutable history. |
| Uploaded files | Filesystem under `UPLOAD_DIR`; not in SQLite. Server-generated filename; SQLite metadata stored separately in `uploaded_signals`. | A database-only backup cannot restore image bytes. A file-only snapshot can contain orphan files. Coordinate a quiescence/barrier or journaled capture point and reconcile each metadata row to exactly one verified file. |
| File metadata and association | `UploadedSignal` stores filename, MIME/content type, size, optional patient ID, timestamps and status. No content hash or observation foreign key. | Current metadata cannot prove file contents match the original. Future manifests need per-file size/hash; patient association is optional and observation association is absent. |
| IndexedDB pending observations | Browser database `maternasense` has `cache`, `outbox`, `meta`, and `observationQueue` stores. Outbox rows preserve operation IDs and payloads; local observation acknowledgements archive an `acknowledged` observation row and delete its outbox row atomically. | Edge restore does not restore tablets. Never clear a tablet queue as a shortcut. Pending work must retain IDs/payloads; acknowledged local archives may be the only indication that a client previously received a receipt. |
| Sync acknowledgements | Client only removes an outbox item after a correlated valid `applied` or matching `duplicate` receipt; network/malformed/unconfirmed outcomes stay pending. Rejected/conflict rows remain for review and are not automatically resent. | Reconcile server receipt state with each tablet's durable state. An older restore may lack a receipt already acknowledged by a tablet, while the tablet's outbox item has been removed. There is no current global restore epoch/checkpoint/delta reconciliation to detect this automatically. |
| Application and schema version | Build is in the image; no backup manifest or schema-version capture/restore compatibility workflow found. Startup performs additive schema initialization/upgrades. | Record application build, schema/migration version and backup tool version. Validate compatibility on an isolated copy before promotion; avoid automatic migration of an unverified restore. |

### Consequence of restoring an older database

If a snapshot predates an operation that is still pending on a tablet, retrying the same operation ID is consistent with the Stage39 protocol: if the receipt exists in the restored database, a matching payload returns the original duplicate receipt; if the older database predates the operation, the unchanged operation may be applied once to the restored database. The operation ID and payload must not be regenerated.

The harder case is a database snapshot older than an operation that had already been acknowledged on a tablet. The client atomically archives the observation as acknowledged and deletes the outbox row. A restored older edge database can lack both the clinical row and its receipt, and the current client does not automatically resubmit acknowledged archive rows. Without a restore epoch, server checkpoint, or explicit reconciliation workflow, the loss can be silent unless detected during recovery. This is a critical design gap.

For rejected or conflicted operations, retain their current local review state and payload. Do not treat them as pending or auto-retry them during restore. Operations with uncertain acknowledgement status stay in the client queue and must be resolved by the existing receipt validation semantics. Preserve both older uncertain-provenance records without inspecting or changing them.

## Phase 3 — Failure scenarios

The recovery procedures below are future proposals, not operations performed during this assessment. “Possible loss” is relative to the last verified, application-consistent recovery point and any preserved tablet intent; no numeric RPO is assumed.

| Scenario | Detection | Proposed recovery | Possible data loss | Required validation / evidence |
|---|---|---|---|---|
| 1. Edge-server process crash | Process supervisor/health probe reports unavailable; current app has a public health route but no backup/readiness status. | Restart only after checking storage availability and SQLite state; preserve original DB/WAL and upload volume. Allow SQLite recovery, run integrity/FK checks on a protected copy or controlled maintenance window, then reconnect tablets. | Usually transactions not committed at crash; committed data remains only if storage is sound. In-flight upload can leave an orphan file. | Synthetic crash-at-transaction-boundary tests; integrity/FK checks; verify receipt/observation/audit atomicity and upload metadata/files. |
| 2. Operating-system restart | Service/process startup and health checks; current app has no backup-aware readiness gate. | Confirm persistent volume mounted and correct DB/upload paths before starting; inspect logs; avoid seed/migration on an unverified restore. | Depends on storage durability, WAL state, and shutdown; no OS restart evidence establishes the loss bound. | Controlled restart test on disposable host; check DB/WAL recovery, receipt consistency, files, service readiness and no unintended seed. |
| 3. Sudden power loss | Host/UPS event logs; database checks and service health after reboot. | Keep host out of write-ready state; preserve original media; recover from SQLite/WAL only under a documented procedure; if uncertain, restore verified snapshot to isolated replacement. | Recent committed writes may be lost/corrupt depending on storage/SQLite sync policy; in-flight uploads may be orphaned or metadata/file inconsistent. | Controlled laboratory power-interruption tests with synthetic data and selected hardware/UPS; physical power loss is not simulated by browser tests. Validate integrity, receipts, files and tablet queues. |
| 4. Disk full | OS volume monitoring/logs, failed writes; current app does not expose disk reserve readiness. | Stop/restrict writes safely; do not delete DB/WAL/uploads or queued tablet operations to free space. Preserve media, free space under approved operations, validate DB, then resume; restore only if integrity fails. | Last uncommitted operations may fail; WAL growth or file write may be partial; attempted upload can have no row or partial file. | Isolated disk-quota/fill injection; verify explicit write failure/no false success, DB integrity, no lost acknowledged operation, orphan detection and recovery. No host filesystem exhaustion was attempted here. |
| 5. SQLite corruption | Startup/query failures, integrity check; no routine integrity monitor is implemented. | Stop writes; preserve a forensic copy without modifying protected data; restore last verified SQLite-aware snapshot to an isolated host; reconcile newer tablet intent. | Changes after last good snapshot; possibly receipts/audit/records together. Do not assume upload files are aligned with DB. | Corruption injection only on disposable copy; integrity/FK checks; compare receipt/observation and audit invariants; application smoke check on isolated restore. |
| 6. Accidental database deletion | Missing configured SQLite path or failed database connection; startup may create tables and Docker may seed an empty DB. | Stop application immediately to avoid creating/seeding a replacement at that path. Preserve remaining files; identify approved backup; restore into a new isolated path and validate before switching. | All DB changes since the last usable backup; uploads may remain but lose metadata/association. | Delete only a disposable test DB; confirm detection prevents empty database startup/seeding; restore database and file set and compare manifest/integrity. |
| 7. Upload directory loss | Missing/unreadable files when serving metadata references; no current scheduled file-to-row scanner. | Stop upload mutations; restore matching upload set from the same backup generation as DB; verify hashes and metadata links; quarantine unmatched files/rows for explicit review. | All uploaded files since last file backup, while metadata may survive; a DB-only restore cannot recover content. | Synthetic directory-loss drill; per-file checksum and row audit; missing/orphan classification; verify no fabricated/empty image is presented as recovered. |
| 8. Partial backup | Job exit/manifest incomplete; no current backup-job status or manifest. | Mark artifact invalid and never promote. Retain the last known-good generation; retry into a new staging location; do not overwrite the valid backup. | No application data loss if a prior verified generation remains; otherwise RPO is undefined. | Interrupt backup at each phase; reject incomplete manifest/size/checksum mismatch; prove prior valid backup remains selectable. |
| 9. Corrupted backup | Checksum, signature, decompression, SQLite integrity/FK, or file hash failure; no current verification pipeline. | Quarantine as unusable; do not attempt in-place repair or promote; select a different verified restore point and investigate. | Data since the last good backup; possible no recoverable point if all copies share damage. | Bit-flip/truncation tests on disposable backup; verify every corruption is detected before promotion and recovery chooses an intact copy. |
| 10. Failed restore | Restore tool error, failed startup/read-only check, integrity mismatch or missing files. | Keep source/current production state untouched; restore to a fresh isolated target; diagnose from logs and repeat with another backup. Do not overwrite the only database or backup. | No additional loss if isolated. In-place restore could damage the only current copy; avoid it. | Repeatable restore-failure injection; immutable source artifact hashes; validate rollback leaves target and original unchanged. |
| 11. Old backup restoration | Manifest timestamp/schema/build and stored record/receipt state differ from known current state; current system has no restore epoch. | Require named operator authorization; preserve current server copy; restore to separate host; compare records/receipts/checkpoints and files; establish a recovery epoch and reconcile tablets before writes. | All server changes newer than snapshot unless recovered from tablets or another log. Acknowledged client rows may have left the outbox. | Restore an older synthetic snapshot; verify duplicate/idempotency behavior, acknowledged-operation gap detection, queue preservation, conflict/recovery audit and no false green health. |
| 12. Tablet replacement | Device unavailable; local queue/cache not present on replacement. Current app has no device enrollment or tablet backup mechanism. | Enroll replacement under approved policy; do not copy unknown browser profiles. Reconcile recoverable work from edge receipts/backups or an approved support process; paper fallback where records cannot be established. | Pending-only observations that existed solely in lost tablet IndexedDB and never reached edge may be lost. | Synthetic tablet loss/replacement drill with pending, rejected, conflicted, acknowledged and uncertain operations; prove no duplicate operation IDs or silent deletion. |
| 13. Edge-server replacement | Host/storage failure; no documented infrastructure-as-code or restore automation assessed. | Provision approved replacement; secure it and validate config/version; restore DB and upload snapshot to isolated paths; run full integrity and reconciliation; only then point tablets to the replacement. | Writes since last valid backup; possible configuration/certificate loss if not separately protected; disconnected tablets retain only their local state. | Full replacement rehearsal on disposable host, including DNS/certificate, upload files, startup/seed suppression, DB checks and reconnecting test tablet. |
| 14. Network outage during recovery | Tablets cannot reach edge; connectivity/health probe fails. | Keep edge in maintenance/not-ready state; retain all local queues and review states; do not mark operations acknowledged or clear caches/outbox. Use approved paper continuity process if required. Restore network/TLS trust, verify edge, then reconnect and reconcile with same IDs. | Edge may restore successfully, but pending tablet-only data remains unsent until reconnection; lost tablets remain a separate loss risk. | Simulated network isolation with synthetic clients; recovery after reconnection; verify same IDs/payloads, receipt validation, no false ack and correct conflict handling. Physical LAN tests remain required. |

### Evidence boundary

- Stage38 synthetic process restart and lost-response tests show persistence and idempotent retry for the tested database; they are not backup/restore tests.
- Stage39/39A browser request-loss and offline behavior was simulated. It does not test physical power loss, edge media failure, restore of an older DB, or recovery of an IndexedDB profile.
- No physical UPS, power-cut, disk-failure, storage-controller, or hospital LAN recovery test is evidenced by the reviewed reports.

## Phase 4 — Proposed recovery architecture

This is a candidate design only. It does not select a hospital backup destination, encryption key owner, retention duration, or recovery authority.

1. **Define a backup consistency boundary.** Use a SQLite-aware backup API or an approved stopped-process snapshot, not an uncoordinated copy of a live `.db` file. Define how WAL state is included and how the capture boundary is recorded. Do not rely on `wal_checkpoint(FULL)` alone as a backup.
2. **Coordinate SQLite and uploads.** Establish a brief controlled write barrier or a versioned upload journal/snapshot protocol. Capture DB and upload set as one generation. Ensure uploads are not modified between metadata and content capture. Include all files referenced by `uploaded_signals` and record their hashes/sizes; classify unreferenced files separately for review.
3. **Create a manifest.** Include unique backup ID, capture start/end and consistency boundary, application/build and schema/migration versions, database artifact hash/size, per-upload path/ID/hash/size, file-to-row reconciliation result, SQLite integrity/FK result, receipt/observation counts and consistency results, tool version, and completion status. Do not include credentials or encryption keys in the manifest.
4. **Encrypt and control access.** Encrypt data in transit and at rest using a hospital-approved method. Separate backup read/write/delete identities from the application process. Keep a protected/immutable or offline copy only if approved. Key custody, recovery, rotation, and loss handling must be owned and tested; encryption without recoverable key custody is not recovery.
5. **Schedule and retain according to approved objectives.** Support configurable snapshots and full/offline copies, but set frequency, retention, number of generations, off-site/local placement and deletion policy only after the RPO/RTO and data-governance decisions. Failed or incomplete generations must never replace a known-good one.
6. **Verify each backup before declaring it usable.** Verify manifest completeness, hashes/signature if approved, SQLite `integrity_check` and `foreign_key_check`, application-level receipt/observation links, file hashes/metadata links, and application/schema compatibility. Periodically perform a restore test; a checksum-only pass is not proof of restorability.
7. **Restore into isolation first.** Stop or fence writers; retain the current DB and uploads unchanged; decrypt/verify the selected generation; restore into a new directory/host; run DB and file checks; start in read-only/no-seed mode; verify record/receipt/audit counts and selected synthetic records; record the restore decision and operator authorization.
8. **Reconcile before promotion.** Compare the restored point with tablet state. Introduce a server-visible restore epoch/snapshot marker and deliberate client reconciliation before returning to write-ready status. Preserve pending, rejected, conflict, and acknowledged archive records. Keep operation IDs and payloads unchanged; use receipt/hash matching, not wall-clock timestamps alone.
9. **Handle partial recovery explicitly.** If the DB is valid but uploads are missing, do not report full readiness or silently drop metadata; restore matching files or keep affected uploads visibly unavailable and under review. If files exist but DB metadata is missing, quarantine them and reconcile using manifests, not filename guesses.
10. **Document operator procedure.** Provide a versioned runbook covering detection/escalation, authority to stop writes and restore, backup selection, evidence preservation, staged restore, validation checklist, tablet rejoin/reconciliation, paper fallback, communications, rollback, and post-incident review. Ensure the procedure is available offline and tested by the actual operators.

Checksums detect accidental corruption but do not by themselves prove authenticity or prevent a privileged attacker from replacing both data and manifest. If tamper evidence is required, use a separately protected signature/append-only destination and define key custody with the organization.

## Phase 5 — RPO/RTO and decisions

No RPO or RTO is approved by this assessment. Stage35 contains candidate scheduling guidance (15–60-minute snapshots and a daily offline snapshot); Stage35A records a suggested 15-minute/daily schedule and 60-minute synthetic-pilot RTO. These are design proposals, not site-approved service objectives and must not be treated as operational commitments.

### Hospital/operator decisions required

1. Maximum acceptable loss of committed edge changes (RPO), including observations, alert lifecycle changes, audit, receipts, handovers, configuration, and uploads.
2. Maximum acceptable time to restore service (RTO), including staffing, infrastructure replacement, validation and tablet reconciliation.
3. Backup cadence, full versus incremental strategy, and how WAL-aware capture aligns with the chosen RPO.
4. Retention periods for operational backups, audit records, uploaded signals, and any offline/immutable copies.
5. Approved destination(s): local backup appliance, approved internal backup service, removable/offline media, or other explicitly authorized location; whether copies may leave the site.
6. Whether an offline/air-gapped copy is required and how it is transported, stored, inventoried, and tested.
7. Encryption standard and key custody: key owner, escrow/recovery, access approvals, rotation, separation of duties, and lost-key response.
8. Who may initiate a restore, who authorizes it, who validates it, and who approves return to service. These may need to be different people.
9. Whether any data-loss window requires paper fallback, incident declaration, or clinical/operator notification; define how paper records reconcile after recovery.
10. Whether browser profile/IndexedDB backup is permitted at all, considering sensitive data and device-management policy. The present design has no approved tablet backup/recovery mechanism.
11. Who owns UPS sizing, power-event monitoring, edge hardware replacement, storage monitoring, and after-hours response.
12. Whether external replication is permitted; no external synchronization or backup destination is assumed.

### Technical decisions after policy closure

1. SQLite-aware capture mechanism and WAL/checkpoint strategy for the selected SQLite version and filesystem.
2. How to coordinate DB and upload capture: quiesce, upload journal, immutable upload generation, or another tested protocol.
3. Manifest schema, canonical serialization, hash algorithms, optional signatures, and compatibility/versioning policy.
4. Encryption implementation and integration with the approved key custodian; separation between application and backup credentials.
5. Scheduler/retention implementation, atomic publish of complete generations, failure alerting, and storage-capacity safeguards.
6. Restore validation tooling: SQLite integrity/FK checks, model-level consistency, file reconciliation, app/schema compatibility, and read-only startup profile that suppresses seed and migrations until approved.
7. Restore epoch and tablet recovery protocol, including how acknowledged archive rows are reconciled without clearing IndexedDB or regenerating operation IDs.
8. Monitoring and evidence format for backup age, last successful restore test, volume capacity, checksums, and recovery readiness.
9. Test environment and failure-injection approach using only disposable synthetic DBs and browser profiles; define physical lab tests separately from software simulations.

## Phase 6 — IndexedDB and synchronization recovery rules

| Tablet state at edge recovery | Required behavior |
|---|---|
| Pending / retryable error | Retain exact operation ID and payload. After the restored edge is validated, submit the same ID. A matching restored receipt returns the original duplicate; absence of a receipt in an older snapshot permits the server to process the same ID once in that restored database. |
| Synchronizing / response uncertain | Do not infer success from HTTP status or restore timestamp. Keep the row and retry with the same ID after service readiness; acknowledge only after existing receipt correlation/hash validation succeeds. |
| Acknowledged locally | Preserve the local archived row and its server result. Compare its operation ID and receipt with restored server state. If the restored DB predates that acknowledgement, raise a recovery discrepancy for explicit reconciliation; current code does not automatically recreate an outbox row from the acknowledged archive. |
| Rejected | Keep the current rejected payload/result visible. Do not automatically retry, rewrite, or drop it during restore. A human-authorized correction/resubmission follows the existing operation policy. |
| Conflict | Keep the conflict and server result for review. Restore must not force a stale server status or mark it applied. Resolve through the existing explicit review path after server state is validated. |
| Two uncertain-provenance Stage39 records | Do not read, delete, reset, rewrite, or re-key them. Continue to treat their provenance and relation to any disposable environment as unknown. |

The current frontend keeps acknowledged synthetic observation rows in `observationQueue` while deleting their `outbox` row in one IndexedDB transaction. This gives a local archive but not a full synchronization checkpoint or a recovery protocol. The client has no server restore epoch or delta reconciliation mechanism evidenced in the inspected code. Do not clear the browser database, recreate operations from scratch, or use a new operation ID as a substitute for reconciliation.

## Phase 7 — Dependency-ordered future implementation plan

All work below is future implementation and must be separately authorized. Use synthetic/disposable databases and isolated browser profiles. Do not target the Stage20/22 artifacts or existing browser queue.

### Stage A — Close recovery policy and inventory boundaries

- **Objective:** Approve service objectives and identify authoritative data/storage boundaries before code or infrastructure decisions.
- **Likely modules:** Architecture/operations documentation; configuration inventory; no application behavior change.
- **Database/file implications:** Document configured DB and upload paths/volumes and included tables/files; do not open protected databases.
- **Security dependencies:** Hospital data classification, destination approval, backup access roles, identity/security readiness and key-custody decisions.
- **Automated tests:** No application tests yet; validate the decision register and configuration inventory.
- **Failure injection:** Tabletop scenarios for loss of host, volume, upload directory, key, network, and staff availability.
- **Restore validation:** Define the evidence required before any restored service may be promoted.
- **Acceptance:** Named decision owners approve RPO/RTO, scope, retention, destination, encryption/key custody, and restore authority; no unapproved data destination.
- **Rollback:** No data/system mutation; defer implementation if approvals are absent.

### Stage B — Safe edge lifecycle and write fencing

- **Objective:** Make backup/restore maintenance states explicit and prevent startup migration/seeding or writes against an unverified restore.
- **Likely modules:** `backend/app/main.py`, `backend/app/core/config.py`, `database.py`, `schema_migrations.py`, `Dockerfile`, `docker-compose.yml`, health/readiness endpoints.
- **Database/file implications:** Add explicit backup/restore state only if justified; keep existing clinical schema unchanged until design approval. Keep separate paths and verify volume mounts.
- **Security dependencies:** Default-deny deployment mode, approved privileged maintenance identity, separation of backup and application accounts.
- **Automated tests:** Startup with valid/missing/wrong DB, maintenance/read-only mode, migration compatibility gate, seed suppression, mounted-volume checks.
- **Failure injection:** Kill during startup/migration; missing or read-only upload mount; disk reserve exhausted; interrupted maintenance-state transition.
- **Restore validation:** Confirm the application cannot become write-ready before restore checks and approval.
- **Acceptance:** A restore target can be isolated and inspected without changing the source or silently seeding/migrating it; readiness accurately reflects safe-write state.
- **Rollback:** Preserve pre-change image and data; never roll back by deleting WAL, uploads, or queue data.

### Stage C — SQLite-consistent database snapshot

- **Objective:** Produce a complete SQLite backup at a recorded consistent point.
- **Likely modules:** New backup service/CLI; `backend/app/core/database.py`; config and operational logging.
- **Database/file implications:** Use SQLite-aware API or controlled stopped-process snapshot; capture DB plus WAL/checkpoint state; include schema/build/receipt metadata; write into staging and publish only after validation.
- **Security dependencies:** Approved destination, encryption, key retrieval and backup write identity.
- **Automated tests:** Concurrent read/write snapshot semantics, transaction-boundary consistency, manifest/hash creation, restore to disposable DB, integrity/FK checks.
- **Failure injection:** Kill snapshot process during copy/commit, corrupt/truncate artifact, full destination, SQLite busy/locked, interrupted WAL checkpoint.
- **Restore validation:** Reopen snapshot independently; run `integrity_check`, `foreign_key_check`, receipt-observation linkage and application-level consistency checks.
- **Acceptance:** Every published snapshot passes all verification and can be restored in isolation; incomplete generations are not selectable.
- **Rollback:** Keep source DB untouched; discard only a specifically identified incomplete staging artifact under the approved cleanup policy.

### Stage D — Coordinated upload snapshot and reconciliation

- **Objective:** Keep the filesystem upload set consistent with the chosen database snapshot.
- **Likely modules:** `backend/app/api/routers.py`, `services/signal_service.py`, `models/models.py`; new upload manifest/reconciliation module.
- **Database/file implications:** Add stored file checksum/size and explicit upload state only after schema review; do not assume `patient_id` binds an image to an observation. Coordinate writes with snapshot barrier or journal.
- **Security dependencies:** Same destination/key controls as DB backup; upload contents treated as sensitive; access separated from ordinary app user.
- **Automated tests:** Every DB row maps to verified file, missing/orphan detection, duplicate names, checksum mismatch, path safety, interrupted metadata/file commit.
- **Failure injection:** Crash between file write and DB commit; remove/alter a file in a synthetic backup; interrupt file copy mid-generation; DB and file capture boundary mismatch.
- **Restore validation:** Verify every manifest file and referenced metadata row; quarantine unmatched files/rows; confirm no broken link is reported as healthy.
- **Acceptance:** A complete DB+upload generation is verifiably aligned, or affected records remain explicitly unavailable/review-required.
- **Rollback:** Do not delete orphan files or metadata automatically; restore into a new isolated directory and retain original source files.

### Stage E — Manifest, encryption, access controls, schedule and retention

- **Objective:** Operate verifiable backup generations under approved security and service objectives.
- **Likely modules:** New scheduler/backup worker, manifest library, configuration, monitoring/alerts, deployment/volume policy.
- **Database/file implications:** Store manifests outside the live DB or in a separately protected control store; do not make a manifest pointer the only backup copy.
- **Security dependencies:** Approved encryption/key custody, destination, backup identities, immutable/offline-copy policy, audit and retention authorization.
- **Automated tests:** Encryption/decryption with test keys, unauthorized read/delete, rotation, key-unavailable behavior, schedule overlap, retention selection, failed-job alert.
- **Failure injection:** Key loss/revocation, permissions change, destination outage, partial upload, clock/timezone error, disk full, concurrent jobs.
- **Restore validation:** Decrypt and restore at least one generation using the documented recovery credentials in an isolated environment; test that retained generations remain usable after rotation.
- **Acceptance:** Schedule meets approved RPO; retention and deletion meet policy; each successful job is complete, encrypted, access-controlled and monitored.
- **Rollback:** Disable scheduling without deleting existing generations; retain last verified backup and logs until policy-authorized removal.

### Stage F — Isolated restore tool and recovery runbook

- **Objective:** Make restore predictable, non-destructive, independently verifiable, and operator-executable.
- **Likely modules:** New restore CLI/service, DB/file validation, read-only startup profile, operational runbook and status reporting.
- **Database/file implications:** Restore to new paths/host; validate SQLite, audit/receipt continuity, linked observations, file checksums and schema compatibility before promotion.
- **Security dependencies:** Separate initiator/approver roles, authenticated access, key custody, evidence preservation and audit of restore actions.
- **Automated tests:** Restore full and partial generations, incompatible version, wrong key, corrupted manifest, missing upload, existing target protections, rollback.
- **Failure injection:** Terminate restore at each phase; simulate target disk full and permission errors; prove original state remains untouched.
- **Restore validation:** Read-only application verification on synthetic records; compare backup manifest, counts, checksums, `integrity_check`, FK check and receipt links; require named approval.
- **Acceptance:** Repeated clean restore drill passes from approved media without overwriting original DB/files and with complete evidence.
- **Rollback:** Discard/retain failed isolated target per policy; never restore over the only current source or delete the only valid backup.

### Stage G — Tablet reconciliation and restore-epoch protocol

- **Objective:** Reconcile edge restore with tablet queues without loss, false acknowledgement, or duplicate operations.
- **Likely modules:** `frontend/src/services/db.ts`, `outbox.ts`, `sync.ts`; `backend/app/services/sync_service.py`, `system_routes.py`, sync models; device identity work from Stage40A.
- **Database/file implications:** Add a restore epoch/snapshot marker and reliable receipt/checkpoint metadata only after protocol and migration review. Existing IDs/payloads remain unchanged.
- **Security dependencies:** Authenticated user/device identity, approved lost-device policy, role for conflict/recovery review.
- **Automated tests:** pending/acknowledged/rejected/conflict/uncertain operations across backup-before/after commit points; missing receipt, existing duplicate, changed payload, partial batch.
- **Failure injection:** Lost response, restore to older snapshot after client ack, network interruption during recovery, tablet restart mid-reconciliation.
- **Restore validation:** Compare client archive/outbox IDs with restored receipts and records; no automatic deletion or regenerated operation IDs; unresolved mismatch is visible and blocks full readiness.
- **Acceptance:** Every operation is either matched to a valid receipt, safely applied with the same ID, or retained for explicit review; no queue is cleared as a recovery shortcut.
- **Rollback:** Keep old sync behavior behind a tested compatibility strategy; preserve all IndexedDB stores and server receipts during protocol rollback.

### Stage H — End-to-end recovery drills and operational handoff

- **Objective:** Demonstrate operational recovery against approved objectives and document evidence.
- **Likely modules:** Test harness, backup/restore tools, monitoring, offline runbook; physical edge/UPS/storage lab.
- **Database/file implications:** Disposable synthetic DBs and upload fixtures only for drills; no Stage20/22 or user database.
- **Security dependencies:** Operator participation, approved roles/keys/destination, incident communications and restore authority.
- **Automated tests:** Repeat full suite for backup, restore, file reconciliation, sync receipts and API readiness; verify test exit codes and artifact checksums.
- **Failure injection:** Process crash, OS restart, simulated and controlled lab power loss, disk quota, corruption, backup interruption, host/volume loss, key/destination/network failure.
- **Restore validation:** Timed restore and data-reconciliation exercise measured against approved RPO/RTO; include tablet reconnection and audit trail.
- **Acceptance:** Repeated drills pass, all recovery gaps have owners, and operators can execute/rollback the runbook. Simulations are labelled separately from physical tests.
- **Rollback:** Return service to known-good image and preserved data only after explicit authorization; keep failed drill evidence and preserve pending tablet work.

## Readiness decision

**`NOT READY — RECOVERY ARCHITECTURE GAPS`**

No production backup, coordinated upload snapshot, retention, encryption/access-control scheme, restore utility, restore epoch, or verified restore drill exists in the inspected implementation. RPO/RTO, destination, encryption-key custody, retention, recovery authority, and continuity policy remain external decisions. The current evidence supports selected synthetic persistence and idempotent synchronization only; it does not establish recoverability after data loss.
