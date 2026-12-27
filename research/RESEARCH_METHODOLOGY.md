# Research Methodology (Stage 9)

## 1. Problem statement
Offline-capable clinical-observation software must keep three records consistent across failures: the clinical data, the idempotency record that lets a client safely retry, and the audit trail. In the pre-change code base (Stage 0), these were committed in separate transactions, which suggested crash windows producing duplicate clinical rows, unaudited rows and stuck operations. The problem is to *measure* these effects, fix them with minimal architectural change, and measure again.

## 2. Research questions
* **RQ1 (offline continuity)** Do supported workflows continue offline, survive a full browser restart, and recover when the first sync response is lost?
* **RQ2 (sync reliability / recovery)** After real server crashes during synchronisation, is any data lost or duplicated, is the database intact, how long is recovery?
* **RQ3 (idempotency)** Do duplicate or concurrent deliveries of one operation create duplicate clinical rows?
* **RQ4 (audit integrity)** Does every committed clinical mutation have an audit record (and vice versa) when audit writing fails?
* **RQ5 (timestamp consistency)** Do equivalent instants stay equivalent across input, API, storage, export, sync, parsing and display?
* **RQ6 (data integrity)** Are correction history and rollback preserved?
* **RQ7 (cost)** Does the transactional design add measurable latency or resource cost?

## 3. Objectives
(i) Implement the transactional design; (ii) evaluate it against the unmodified system under the same workloads; (iii) preserve all raw data and scripts so the evaluation can be repeated; (iv) state limits and non-claims explicitly.

## 4. Intended and non-intended use
*Intended*: a research prototype for studying offline-first reliability with **synthetic data**. *Not intended / not claimed*: clinical use, diagnosis, treatment decisions, outcome improvement, predictive analytics, automated CTG interpretation, WHO Labour Care Guide compliance, medical-device status, regulatory compliance, authenticated user identity, tamper-evident auditing.

## 5. System description
* **Architecture** (Fig. architecture): React 18/TypeScript PWA; IndexedDB stores `cache` (advisory), `outbox` (durable queue) and `meta`; FastAPI service layer; SQLite (WAL, foreign keys on).
* **Data model**: patients, observations (corrections are new rows linked by `corrects_observation_id`; originals never mutated), alerts, clinical events, handovers, uploaded signals, `system_settings`, `config_versions` (append-only), `audit_log` (schema v2), `sync_receipts`.
* **Synchronisation model**: the client assigns a `client_op_id`; the server processes each operation in **one SQLite transaction** that contains the mutation, generated alerts/events, the receipt (primary key = op id) and the audit row. A retry finds the receipt and returns `duplicate`. A concurrent loser (primary-key conflict) rolls back and returns `duplicate`. Rejected operations are not receipted (the user may correct and resend). Conflict policy: observations/handovers are append-only; alert transitions are server-arbitrated (first writer wins; a late transition on an already-resolved alert returns `conflict`). The browser removes an operation only after the server answers `applied` or `duplicate`. This is **not a distributed transaction**; consistency across browser and server relies on idempotent retry.
* **Audit model**: one row per mutation attempt; `operation_id` correlates rows to a request (`X-Operation-Id`) or sync op; `actor` is self-declared (`actor_identity = self_declared`); before/after values are minimised (allow-listed non-identifying fields; names-only for free text and for observation corrections).
* **Storage policy**: fail-closed. If IndexedDB is unavailable, full or blocked, queued writes are *refused* with an explicit message; there is no in-memory fallback.

## 6. Experimental protocol
See `experiments/EXPERIMENT_PROTOCOL.md` (experiments A-I; comparator; fault-injection definition; statistics). Synthetic data generation: seeded pseudo-random scripts create patients (labelled "Synthetic ..."), observation values within plausible ranges, and timestamps spaced to satisfy the validation rules; no real patient data, no external datasets.

## 7. Test environment and workload assumptions
Linux container, 1 logical CPU, ~4 GB RAM, Python 3.12.3, Node 22, Chromium 158 via Playwright; full versions are captured in each raw result (`env`) and in `REPRODUCIBILITY_GUIDE.md`. Workloads are small (hundreds to ~10,000 operations) and closed-loop; they do not model real clinical arrival patterns.

## 8. Metrics
Counts of: extra clinical rows, missing rows, unacknowledged operations, committed rows without audit, audit rows without entity, rows without receipt; SQLite `integrity_check` and foreign-key violations; instant-equality mismatches; latency (median, p95, p99), throughput, server CPU fraction and RSS; recovery times (restart-to-healthy, reconnect-to-applied, reconnect-to-drained); IndexedDB put/getAll latency and size.

## 9. Statistical methods
Wilson score intervals for proportions; "rule of three" upper bounds for zero events; median/percentiles; ranges across repeats; bootstrap intervals only where n >= 8 independent trials. No hypothesis tests and no significance claims (several cells have only 3 repeats). Comparisons are descriptive.

## 10. Threats to validity
* **Internal**: synthetic faults model failure *points*, not real fault distributions; the harness shares one CPU with the server; some fixtures needed repair during development (bugs in my scripts were found and fixed before final runs - see the stage reports) and results come only from final, unmodified runs.
* **Construct**: "duplicate rows" is measured as rows beyond unique operations; "recovery" for kills includes harness-inserted delay (reported separately).
* **External**: one code base, SQLite, one machine, Linux/Python 3.12/Node 22; no Windows or Python 3.11 runs; no real clinicians, no real devices, no multi-tab or multi-device runs, no real power-loss.
* **Conclusion**: no formal significance testing; small repeat counts for performance.
* **Comparator**: the baseline is the same product before the change; superiority over *other* systems is neither tested nor claimed.

## 11. Limitations
Not clinically validated; actors are unauthenticated; audit is not tamper-evident; optional single shared token only; no rate limiting; Chromium IndexedDB durability defaults to *relaxed*; quota exhaustion untested in a real browser; browsers other than Chromium untested; Python dependency upgrades tested only on 3.12.
