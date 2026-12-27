# Stage 38 — Edge Server Persistence and Recovery

**Status: `EDGE PERSISTENCE VERIFIED WITH LIMITATIONS`**

This verification covers synthetic research-prototype data only. It does not establish
clinical validity, hospital-edge readiness, exactly-once delivery, or physical power-loss
resilience.

## Compatibility assessment

The existing `POST /api/v1/sync/batch` endpoint was retained. The Stage 37 IndexedDB
outbox already creates a stable `op-<UUID>` key and sends it as `client_op_id`, along
with `op_type`, `queued_at`, payload version 1, payload hash, and the observation payload.
For `observation.create`, the payload's `patient_id` selects the local server-side patient;
the remaining supported fields are validated by `ObservationCreate` and passed to the
existing observation service. That service appends the observation and may also create
clinical events and demonstration alerts. The operation's audit record, those mutations,
and its receipt share the same outer database transaction.

The API continues to accept omitted `payload_version` as legacy version 1. Version 1 is
supported; other versions receive an explicit `rejected` result and are not receipted.
The client-provided hash is not trusted as the idempotency authority: the server computes
and stores its own canonical fingerprint from the normalized versioned payload. Date/time
values are JSON-normalized before hashing so typed handover timestamps can be fingerprinted
consistently.

Stage 35/35A decisions about authenticated staff identity, device enrollment, roles,
multi-device synchronization, and deployment remain unresolved. No identity or device
registration rules were invented. The existing router access guard was not changed; its
shared API token remains optional in controlled demo configuration, and `device_id` and
actor values are not authenticated identities.

## Implementation changes

- `backend/app/models/models.py`: added nullable `SyncReceipt.observation_id` with a
  restrictive foreign key to `observations`, plus a database check requiring every
  applied `observation.create` receipt to link to its observation.
- `backend/app/core/schema_migrations.py`: added an additive association column and index.
  Existing successful observation receipts are linked only when their stored result
  identifies an observation that still exists. Insert/update triggers enforce the link
  on upgraded SQLite databases that cannot receive the new table check through `ALTER TABLE`.
- `backend/app/services/sync_service.py`: serializes this process's SQLite sync writers;
  validates unknown observation fields; distinguishes operation-type/payload conflicts;
  refuses to claim an unfingerprinted legacy receipt as a verified duplicate; returns the
  original observation ID and server receipt timestamp on replay; and returns sanitized
  `retryable_error` outcomes rather than exposing internal exception types.
- `frontend/src/services/sync.ts`: renamed the local hash result variable. Previously,
  `const payloadHash = await payloadHash(...)` shadowed the hash function in its temporal
  dead zone. It caused sync requests never to reach `fetch`; the offline sync tests
  reproduced this before the fix.
- `backend/tests/conftest.py`: configures test SQLite connections with the production
  foreign-key and WAL pragmas.
- Focused coverage was added/extended in `backend/tests/test_offline_sync.py`,
  `backend/tests/test_audit_integrity.py`, and
  `backend/tests/test_stage38_process_restart.py`.

No dependency manifest or lockfile changed. No standalone API or synchronization
documentation was added because prior-stage documentation is preserved; this report is the
Stage 38 implementation record.

## Processing and transaction behavior

The externally visible per-operation outcomes are `applied`, `duplicate`, `conflict`,
`rejected`, and `retryable_error`. A successful observation response and persisted receipt
include the observation ID and server `received_at` timestamp. A replay with the same
operation type, version, and payload returns `duplicate` with the original ID and timestamp.
Reusing an ID with changed payload or operation type returns `conflict` without replacing
the original observation. Invalid payloads and unsupported versions are rejected without
an accepted receipt. Rejected warning-gated operations remain eligible for a same-ID
confirmed resend, consistent with the existing client contract.

The observation service flushes within the sync operation's outer `atomic` scope. The
observation, generated events/alerts, receipt, and audit record therefore commit together
or roll back together. The receipt primary key and its observation foreign key/check
constraint provide database enforcement in addition to the service logic. A process-local
lock serializes concurrent sync threads; database uniqueness remains the fallback guard.
This is at-least-once request delivery with idempotent server processing, not exactly-once
delivery.

## Recovery and failure-injection results

| Scenario | Observed result |
|---|---|
| Same ID and same payload | First request `applied`; retries `duplicate`; one observation and one receipt; original receipt timestamp returned |
| Same ID with changed payload or operation type | `conflict`; original observation unchanged |
| Invalid observation or unsupported version | `rejected`; no accepted receipt |
| Audit failure after observation flush | `retryable_error`; transaction left no observation/event/alert/receipt; same-ID retry applied |
| Injected SQLite receipt constraint failure | `retryable_error`; observation and receipt rolled back; same-ID retry applied after removing the test trigger |
| Six concurrent same-ID requests | One `applied`, five `duplicate`; exactly one observation and one receipt |
| Database path unavailable before receipt lookup | `retryable_error`; no receipt created |
| Committed request with response dropped, followed by backend restart | Replay returned HTTP 200 `duplicate` with the original observation ID and receipt timestamp |
| SQLite integrity and foreign-key checks | `integrity_check=ok`; zero foreign-key violations |
| Physical disk-full simulation | Not run; safely exhausting the host filesystem was not appropriate |

The persisted restart probe began with zero patients, observations, alerts, handovers, and
receipts. After the synthetic request and replay it contained 1 patient, 1 observation,
1 rule-generated demonstration alert, 0 handovers, and 1 receipt. The replay's observation
ID was `feac035f-83e0-4b4c-8704-3fc8929b5316`; its original and replayed receipt timestamp
was `2026-12-15T13:54:09.242419+00:00`. These synthetic values are evidence of persistence
only, not clinical interpretation.

Reproducible evidence is in
[`stage38_edge_persistence_evidence/`](./stage38_edge_persistence_evidence/):

- `backend-process-restart.json` records the loopback response-drop, two backend launches,
  initial/final counts, receipt/observation IDs, timestamp, SQLite checks, database path,
  size, and SHA-256.
- `failure-injection-results.json` summarizes the focused rollback and retry matrix.
- `regression-results.json` records the test, type-check, build, and preservation outcomes.

The disposable restart-test database is outside the project at
`C:\Users\samik\AppData\Local\Temp\maternasense-stage38-edge-evidence-rerun-20261215\test_committed_operation_repla0\stage38-restart.db`.
It is a synthetic-only database (180,224 bytes; SHA-256
`70032B74D2556938D51C25A349ABB2A741439A6BCA1225E7813DBA2F7279B9E0`). The probe bound
the backend to loopback and stopped both backend processes after use.

## Upload persistence assessment

Stage 24A remains the evidence for upload validation; this stage did not repeat or alter
that workflow. It verified that text renamed `.png` and `.txt` files reached the upload
endpoint, received HTTP 400, were visibly rejected, and created no upload record; valid
PNG bytes were accepted regardless of misleading filename/MIME metadata. The current
configured limit is 10 MiB.

Uploads are content-validated, written to a server-generated filesystem path, then stored
as an `UploadedSignal` row with its audit/event data in a database transaction. An
exception during that transaction rolls back and removes the file. A process interruption
between writing the file and committing the database row can still leave an orphan file;
the filesystem and SQLite are not one atomic transaction. `UploadedSignal` can optionally
reference a patient, but it has no observation association. Therefore, uploaded files
cannot currently be reliably reconciled to a particular offline observation. Future
reconciliation requires an explicit association and an orphan-file reconciliation process.

## Regression results

- Backend full suite: **193 passed**, 0 failed, 0 skipped. One existing Starlette/httpx
  deprecation warning remains.
- Focused persistence suite: **45 passed**, 0 failed.
- Frontend: `npm test` — **80 passed across 7 files**.
- TypeScript: `npx tsc -b --pretty false` — passed.
- Production build: `npm run build` — passed. Rollup warned about two installed Zod
  annotations and the generated JS bundle exceeded the configured 900 kB warning
  threshold. No dependency changes were made.
- Changed Python files passed syntax checks and the editor Problems check reported no
  errors for changed Python/TypeScript files.

The build output directory and TypeScript build-info cache created by validation were
removed afterward. No test server was left running.

## Preservation and limitations

Read-only before/after SHA-256 checks matched:

- Stage 20 database:
  `E3BA06536F7DBBA337DEE3C1C5F01B43660CE276ABB54C5CEE2D5DEFC5B970AA`
- Stage 22 backup:
  `E3BA06536F7DBBA337DEE3C1C5F01B43660CE276ABB54C5CEE2D5DEFC5B970AA`
- Verified ZIP:
  `F4A541351B423B9A77F1AEA19346A268C48BD67E6664A0C6C022DD3BD7FDE01A`
- `RELEASE_MANIFEST.md`:
  `BE317E23A0BD00973A482B8D383B0E90CBCD12EE34C12D710DD4916EDD2BDB6E`

No protected incident database or incident evidence was accessed. The Stage 20/22
databases, earlier reports, screenshots, release ZIP, and manifest were not modified.
No Git operation was run. All test databases and records were synthetic and isolated.

Remaining limitations:

- The process-local lock does not prove behavior with multiple backend worker processes
  concurrently writing the same SQLite file; that scenario was not tested.
- A legacy receipt without a stored payload fingerprint cannot be safely matched to an
  incoming retry and is returned as `conflict` for review.
- Client/device identity is self-declared; the optional shared token is not staff
  authentication or RBAC. Do not expose this controlled-demo write API to an untrusted
  network.
- Upload filesystem/database atomicity and observation association remain unresolved.
- Disk-full behavior, physical power loss, backup/restore, and production deployment were
  not verified.
