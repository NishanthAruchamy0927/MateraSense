# Offline-First and Synchronisation Reliability Report (Stage 4)

**Status: IMPLEMENTED, VERIFIED** for the cases below; items marked BLOCKED/NOT TESTED were not exercised.

## Findings (original code)
1. `frontend/src/services/db.ts` **silently fell back to an in-memory store** when IndexedDB failed (probe: write "RESOLVED", read-back succeeded, `storageMode=memory`; `reports/stage4_baseline_memory_fallback_probe.log`). A clinician could believe an observation was queued when it would vanish on reload.
2. Server: mutation, receipt and audit were separate commits => duplicate rows after a crash/lost race (measured in Exp. B/I, C).
3. Client: bookkeeping failures (outbox update/removal, meta write) and unreadable server responses could abort a run.

## Implemented
* **Fail-closed storage**: `StorageUnavailableError` (kinds `unsupported|blocked|quota|io`); no memory fallback. Writes resolve only on `tx.oncomplete`. Enqueue failure surfaces as an explicit "NOT saved" error; a layout banner shows storage problems; the advisory cache degrades to a cache miss and never blocks the user.
* Sync client: removal/update/meta writes guarded (replay is idempotent); unreadable response leaves ops queued; unreadable outbox reported as a storage error, not as an empty queue; concurrent triggers share one run.
* Server: single-transaction operations (see Stage 2 report), concurrent-replay handling.
* **Deterministic conflict policy** (documented): observations and handovers append-only; alert transitions server-arbitrated (late transition on a resolved alert => `conflict`, kept visible, server wins); rejected ops are held for review, not resent automatically; receipts only for `applied`/`conflict`.
* Statement: this is **not** a distributed transaction. The browser queue and server are coordinated only by idempotent retry; the crash window between "server committed" and "browser removed the op" is closed by `duplicate` replies.

## Evidence
* Frontend: 19 tests on a real IndexedDB implementation (fake-indexeddb) covering durability across simulated restart, fail-closed, quota (simulated), aborted transactions, lost answers, partial failure, rejected/conflict, unreadable answers, 500/401, failed removal, concurrent triggers, unreadable outbox.
* Backend: crash-before-commit tests, batch isolation, concurrent replay (Stage 2 tests).
* **Real browser** (Chromium, persistent profile): Exp. A 10/10 trials: offline entry, full browser restart, outbox persisted, response lost after server applied, exactly one server record, drained (median 0.71 s reconnect-to-drained). Existing E2E 47/47.
* Exp. B/I: 92 real SIGKILLs: 0 duplicates/losses/integrity failures patched; original: 17 extra rows from 55 kills.
* Exp. H: 10,000 queued ops in Chromium: 0 lost; `getAll` 595 ms (a UI listing every refresh would be slow at that size: a recorded limitation).

## Not done / blocked
Real storage-quota exhaustion in a browser (BLOCKED; simulated only), multi-tab and multi-device concurrency (NOT TESTED), Safari/Firefox (NOT TESTED), real power loss and relaxed-durability behaviour (NOT TESTED), "stale offline cache" semantics beyond existing cache-age display (not re-audited), server restart with a client in mid-session beyond the kill experiments.
