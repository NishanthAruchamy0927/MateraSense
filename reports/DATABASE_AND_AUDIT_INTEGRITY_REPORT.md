# Database and Audit Integrity Report (Stage 2)

**Status: IMPLEMENTED, VERIFIED** on disposable databases (never a project database).

## Findings in the original code (Stage 0 audit, confirmed by experiment)
* Every clinical mutation committed first and wrote its audit row afterwards (`write_audit(commit=True)`), so an audit failure left an unaudited committed change; observation + generated alerts committed separately; sync committed mutation, receipt and audit in three commits.
* `POST /alerts` wrote **no** audit row.
* A concurrent duplicate `POST /patients` raised an unhandled `IntegrityError` (HTTP 500).
* Concurrent delivery of the same sync operation created duplicate clinical rows (Experiment C).

## Design (code: `backend/app/core/unit_of_work.py`, `services/audit_service.py`, `routers.py`, `sync_service.py`)
* `atomic(db)`: nested-safe unit of work; services call `commit_or_flush`, which only flushes inside `atomic`; one COMMIT at the outermost exit; any exception (including a failing audit write) rolls back everything.
* Every mutation route now places mutation + events + alerts + audit in one transaction. Settings and handover generation/completion, alert acknowledge/resolve/escalate, signal upload (orphan file removed on failure), patient create/update, observation create/correct, monitoring sweep are covered.
* Sync: each operation is one transaction: mutation, alerts/events, **receipt**, **audit**; a lost race (`IntegrityError` on the receipt key) rolls back and returns `duplicate`; a loser whose validation already sees the winner's row is converted to `duplicate`; failures are isolated per operation and their error audit rows are written in their own guarded transaction.
* Audit schema v2 (additive columns): `operation_id`, `source` (`api|offline_sync|system`), `actor_identity` (`self_declared`), `before_values`, `after_values` (allow-listed, minimised), `schema_version`. `X-Operation-Id` is returned on every response.
* Migration: `core/schema_migrations.py` performs only `ALTER TABLE ... ADD COLUMN` and `CREATE INDEX IF NOT EXISTS`; idempotent; no row is rewritten or back-filled. It runs at application startup against whichever database the application is configured to use; **existing databases are therefore upgraded on first start of the new version** (additive; tested on a legacy-schema disposable DB with byte-identical historical rows). It was never run against any project database in this work.

## Data minimisation
Patient identifiers/labels, free-text notes and clinical values are **not** copied into audit rows (names of changed fields only; observation corrections record changed field *names*; both observation rows are retained in full). Before/after values exist only for non-identifying structural fields (stage, status, bed, gravida, para, gestational age, admission time), alert/handover status, and configuration values.

## Actor attribution
`actor` is whatever the client declares (`X-Actor` header or request body). There is no authentication or role system; the audit therefore attributes actions to *claims*. `actor_identity = self_declared` records this limitation; a test demonstrates spoofing.

## Tests (backend/tests/test_audit_integrity.py: 23)
Success path semantics; audit failure for 7 mutation types leaves **no** committed mutation (row counts and state compared); clinical failure after a partial write leaves no audit row; rejected operations create nothing; duplicate patient (sequential and concurrent); correction preserves originals and audits field names only; audit trace complete for a mixed workflow; sync crash before commit (audit-phase and receipt-phase) leaves nothing and a retry applies once; batch isolation; concurrent identical sync ops; additive migration properties. **Negative control**: the same failure-injection tests run against the original code: 11 of 12 fail there (`reports/stage2_baseline_negative_control.log`). A flaky substring assertion in my own test was found by repetition and replaced by a structural check; concurrency tests ran 80 times with 0 failures.

## Evidence
Backend suite 183 passed (this stage added 23; Stage 3 27; Stage 5 26; original 107). Experiments D, C, B/I, F (see evaluation report).

## Limitations
Single SQLite database only (no distributed transactions). Concurrent updates to the *same* alert/handover rely on SQLite's single-writer serialisation plus state checks; no optimistic version column exists. The audit log is mutable by anyone with database access (not tamper-evident). Demo initialisation (`seed_database`) still commits independently (initialisation of an empty demo database, not a clinical mutation).
