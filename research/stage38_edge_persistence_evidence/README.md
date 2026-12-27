# Stage 38 Evidence

`backend-process-restart.json` records a synthetic operation committed by a local backend,
its response dropped by a loopback proxy, and the same operation replayed after a backend
process restart. It includes the isolated database path, receipt/observation IDs, timestamps,
record counts, database hash, and SQLite integrity checks.

`regression-results.json` records the backend/frontend test, type-check, and build outcomes.
The reproducible test code is in `backend/tests/test_offline_sync.py`,
`backend/tests/test_audit_integrity.py`, and `backend/tests/test_stage38_process_restart.py`.

All runtime test databases are disposable synthetic databases outside the project. No
protected database, incident evidence, or release archive is used as a test database.
