# Stage39 — Reliable Tablet-to-Edge Synchronization Engine

## Final status

**SYNC ENGINE VERIFIED WITH LIMITATIONS**

The client synchronization flow was verified against the Stage38 API using synthetic
records and an isolated SQLite database. A committed response was deliberately lost in
the browser, then the same operation was retried and acknowledged as a duplicate with
the original receipt. The browser's IndexedDB outbox was empty after the validated
receipts were committed locally; SQLite contained four observations and four receipts,
and passed integrity and foreign-key checks.

The result is limited to this single-browser research prototype and does not establish
hospital-edge readiness, exactly-once delivery, physical network or power-loss
resilience, or multi-device correctness.

## Protocol compatibility

Stage37 records use a stable `key` as the operation ID, `op_type` set to
`observation.create`, `payload_version: 1`, a queued timestamp, and the original
observation payload. The outgoing Stage38 request uses `device_id` and an `operations`
array containing `client_op_id`, `op_type`, `queued_at`, optional `base_status`,
`payload_version`, and `payload`. The client preserves the stored ID and payload on
every retry; it does not add an actor field or substitute a new ID.

Stage38 computes the canonical payload fingerprint server-side. An applied result
includes the operation ID, observation ID, and receipt timestamp. A matching replay
returns `duplicate`, `original_status: applied`, and the original observation ID and
receipt time. A changed-payload replay is a conflict. Permanent rejection and
retryable-error results are distinct outcomes.

The client correlates each result to exactly one operation in the current batch before
acknowledging it. It requires a parseable receipt timestamp and, for observations, a
nonempty observation ID. A duplicate is accepted only when its original status is
`applied` and the server has not flagged a payload mismatch. HTTP success alone does
not acknowledge an operation.

## Implementation

Changed frontend files:

- `frontend/src/services/sync.ts`
- `frontend/src/services/db.ts`
- `frontend/src/services/outbox.ts`
- `frontend/src/hooks/useConnection.tsx`
- `frontend/src/layouts/AppLayout.tsx`
- `frontend/src/pages/SystemSettings.tsx`
- `frontend/tests/offline.test.ts`

No backend source, dependency manifest, package manifest, Stage38 report/evidence,
verified ZIP, or release manifest was changed.

The client sends eligible queue entries in ordered batches of up to 50. Same-tab
callers share a run, and Web Locks prevent a second browser context from concurrently
processing the same outbox. Retries retain the original operation ID and payload:
network errors, timeouts, retryable HTTP responses, and malformed or unconfirmed
results leave the operation in the outbox. Retry delay is bounded exponential backoff
(up to five minutes), respecting a bounded `Retry-After` when supplied. Requests time
out after 15 seconds. Permanent rejections and conflicts remain visible for review and
are not automatically discarded.

For observations, local acknowledgement archives the observation and removes the
outbox row in one IndexedDB read/write transaction. A failed local transaction leaves
the item retryable. The UI distinguishes backend availability from browser network
status and shows pending, acknowledged, and review counts, plus scheduled retry and
queue-read error information.

## Browser and recovery evidence

The browser used a loopback-only backend and the disposable database
`C:\Users\samik\AppData\Local\Temp\maternasense-stage39-sync-e2e-final2\stage39-edge-final2.db`.
The backend was initially empty. Only synthetic records were used.

During the browser flow, two pending synthetic operations were present in IndexedDB
when the queue was inspected. The browser origin was not reset before the flow, so
their creation provenance is not established by this stage; they were not manually
deleted or edited. While API routes were unavailable (the browser itself remained
online), the queue remained pending across a page reload. Two additional synthetic
observations were then queued locally. On reconnection, all four operations were
acknowledged, with one server observation and one receipt per operation.

For the final operation (`op-f14d1632-3279-4e7b-bb70-7aca4e94f02a`, synthetic FHR
value 138), a browser fetch wrapper allowed the real POST to reach Stage38 and receive
HTTP 200, recorded the `applied` response, then rejected the response to the
application to simulate a lost browser response after server commit. The client's
retry used the same operation ID; Stage38 returned HTTP 200 `duplicate` with
`original_status: applied`, observation
`657196f9-8964-40bd-a7a0-a35f54335c0f`, and the same receipt timestamp
`2026-12-15T14:36:06.740549+00:00`. The UI ended at **0 pending locally**,
**4 acknowledged by server**, and **0 requiring review**. SQLite contained four
observations and four receipts after the replay; the count did not increase on retry.

The browser network block and response loss were application/browser simulations, not
physical network disconnection. A page reload was tested; closing and reopening the
entire browser process was not. The Stage39 frontend suite also exercises a simulated
fresh module/browser restart, lost-response replay, partial failure, malformed
responses, retry timing, and concurrent sync prevention.

Machine-readable browser observations and final receipt values are in
`stage39_sync_engine_evidence/browser-sync-e2e.json`.

## Upload persistence assessment

Stage24A remains the evidence for upload validation: invalid text uploads receive
HTTP 400 and visible feedback without upload rows, while valid PNG content is accepted
despite misleading MIME metadata. This stage did not rerun or modify that workflow.
As recorded in Stage38, file writing and SQLite persistence are not one atomic
transaction; an interruption can leave an orphan file. Uploads are not associated
with observations, so offline upload-to-observation reconciliation remains future
work.

## Validation results

- Frontend: `npm test -- --reporter=dot` — **92 passed across 7 files**, 0 failed.
- Backend: `.venv\Scripts\python.exe -m pytest -q backend\tests` — **193 passed**,
  0 failed, 1 existing Starlette/httpx deprecation warning. No backend code changed.
- TypeScript: `tsc -b` within `npm run build` — passed.
- Production build: `npm run build` — passed. Existing build warnings remain: two
  unsupported-position PURE comments in installed Zod sources and a minified JavaScript
  chunk above the configured 900 kB warning threshold.
- Disposable database after backend shutdown: `PRAGMA integrity_check` returned `ok`;
  `PRAGMA foreign_key_check` returned no violations; counts were 1 patient,
  4 observations, and 4 sync receipts.
- Browser E2E: page reload with pending local work, API reconnection, response loss
  after server commit, same-ID duplicate replay, local acknowledgement, and final
  server/client counts were observed. The exact evidence is in the Stage39 evidence
  directory.

Exact test and database outputs are recorded in
`stage39_sync_engine_evidence/validation-results.json` and
`stage39_sync_engine_evidence/preservation-and-disposable-db.json`.

## Security and preservation limitations

The test backend was bound to loopback and used only synthetic data. This work does not
add staff authentication, RBAC, verified device identity, or public-write safeguards;
the Stage38 controlled-demo security limits remain. Do not expose this prototype write
API to an untrusted network.

The disposable backend process was stopped after testing. Read-only preservation
hashes matched the Stage38 baselines for the Stage20 database, Stage22 backup, verified
ZIP, and `RELEASE_MANIFEST.md`. No protected incident database or incident evidence
was accessed. No Git commands were run.

Not verified in this stage: a backend restart in the middle of a live batch, physical
network interruption, disk-full behavior, physical power loss, browser-process
shutdown/restart, multiple backend worker processes, multiple tablets, authentication
or RBAC, and production deployment. Existing Stage38 restart evidence is not a
substitute for those Stage39 scenarios.
