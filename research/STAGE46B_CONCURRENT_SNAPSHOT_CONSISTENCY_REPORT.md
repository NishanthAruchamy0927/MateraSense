# Stage46B — Concurrent Synthetic SQLite Snapshot Consistency

**Project:** `C:\Users\samik\Downloads\MaternaSense_AI_Research_Release\MaternaSense_AI_Research_Release`  
**Scope:** Isolated synthetic SQLite concurrency only.  
**Final status:** `CONCURRENT SYNTHETIC SQLITE SNAPSHOT CONSISTENCY VERIFIED WITH LIMITATIONS`

## 1. Executive summary

Stage46B ran a bounded deterministic writer concurrently with Python's SQLite `Connection.backup()` API in three independent disposable repetitions. In every repetition, a separate writer connection committed six internally complete synthetic batches while the backup progressed. Each batch contains three synthetic transactions and six synthetic items. The source and snapshot connections remained separate, used explicit transactions, enabled foreign keys and WAL, and used a bounded busy timeout.

Every accepted snapshot passed:

- `PRAGMA integrity_check` = `ok`
- `PRAGMA foreign_key_check` = no violations
- expected synthetic schema/version
- primary-key and relationship consistency
- complete-batch validation
- batch summary counts matching actual transaction and item counts
- exclusion of uncommitted or invalid batches

The snapshot can represent an earlier valid point in time. It did not contain partial batches and did not need to contain all later writer commits. The three snapshots each contained one complete batch, while their final source databases contained six committed batches.

The final authoritative rerun passed **4 tests, 0 failed, 0 skipped**, exit code **0**, in **1.10 seconds**. Concurrent SQLite consistency was established only for the controlled synthetic workload on this Windows/Python/SQLite environment. It does not establish crash, power-loss, process-termination, physical hardware, application, hospital, or production recovery durability.

## 2. Mandatory files inspected

### Mandatory Stage46B inputs

- `research/STAGE42A_SECURITY_RECOVERY_DEPENDENCY_ROADMAP.md`
- `research/STAGE45A_SQLITE_SNAPSHOT_RESTORE_PREFLIGHT_REPORT.md`
- `research/STAGE46A_SQLITE_SNAPSHOT_RESTORE_REPORT.md`
- `backend/tests/stage46a/test_stage46a_sqlite_snapshot_restore.py`
- `backend/tests/stage46a/conftest.py`
- `backend/tests/synthetic_harness.py`
- Stage45A capability evidence in `research/stage45a_sqlite_preflight_evidence/`
- `research/STAGE38_EDGE_PERSISTENCE_IMPLEMENTATION_REPORT.md`
- `research/STAGE39_SYNC_ENGINE_IMPLEMENTATION_REPORT.md`
- `research/STAGE39A_POST_REDESIGN_INTEGRATION_REPORT.md`

### Implementation conventions inspected

- `backend/app/core/database.py`
- `backend/app/core/unit_of_work.py`
- `backend/tests/conftest.py`
- `backend/pytest.ini`

The application engine convention enables foreign keys and WAL on connect. Its module-level initialization was not imported for Stage46B. Stage46B used direct `sqlite3` connections after validating all paths, avoiding application database and SQLAlchemy setup.

## 3. Files added

- `backend/tests/stage46b/conftest.py`
- `backend/tests/stage46b/test_stage46b_concurrent_snapshot.py`
- `research/STAGE46B_CONCURRENT_SNAPSHOT_CONSISTENCY_REPORT.md`
- `research/stage46b_concurrent_snapshot_evidence/README.md`
- `research/stage46b_concurrent_snapshot_evidence/run-057ed559-78b1-42d6-ba9c-88f87b142077/initial-failure-and-correction.json`
- Final-authoritative evidence under `research/stage46b_concurrent_snapshot_evidence/run-eed85712-8e7f-4f4a-88c9-25365edf5836/`

No earlier report or evidence directory was modified. No production source or dependency file was added or changed.

## 4. Synthetic database schema

Each repetition used a new file-backed database with schema version `46` and three synthetic tables:

| Table | Relationship and invariant |
|---|---|
| `synthetic_write_batches` | Primary key batch ID, transaction/item summary counts, and `synthetic-only` designation |
| `synthetic_transactions` | Primary-key transaction ID; foreign key to batch; three rows per batch |
| `synthetic_transaction_items` | Primary-key item ID; foreign key to transaction and batch; two rows per transaction, six per batch |

Every writer transaction was one explicit `BEGIN IMMEDIATE` / commit scope. The batch row, three transaction rows and six item rows were inserted together, then committed atomically. The only exception tests deliberately rolled back uncommitted or injected-error batches.

No patient-like, staff, incident, audit, receipt, upload or real clinical identifiers were used.

## 5. Writer synchronization design

Each repetition used a finite writer thread and a main backup thread.

1. A new disposable source and snapshot path were allocated under the run root.
2. The source was initialized with the synthetic schema and no writer batches.
3. The writer started and waited for the backup to begin.
4. The backup opened the destination and called `source_connection.backup(..., pages=1, progress=...)`.
5. The progress callback waited for the writer's first committed batch, set the overlap boundary, then allowed backup copying to continue.
6. The writer committed six deterministic batches at 20 ms intervals.
7. The backup completed, both connections closed, and the snapshot was reopened independently.

Separate SQLite connections were used for source, snapshot and writer operations. The source and snapshot connections were not shared across threads. A writer join timeout and backup progress timeout bounded execution.

## 6. Repetition results

| Repetition | Attempted batches | Committed batches | Final source count | Snapshot count | Integrity | Foreign keys |
|---|---:|---:|---:|---:|---|---|
| repeat-01 | 6 | 6 | 6 | 1 | `ok` | Pass |
| repeat-02 | 6 | 6 | 6 | 1 | `ok` | Pass |
| repeat-03 | 6 | 6 | 6 | 1 | `ok` | Pass |

All three final sources contained six complete batches. All three snapshots contained batch 1, a complete committed batch representing a valid earlier state. No snapshot contained an uncommitted, partial or unknown batch.

The snapshot count is not required to equal the final source count. The accepted consistency rule is that every accepted snapshot represents a structurally and logically valid database state, whether or not later writer batches were included.

## 7. Logical consistency verification

For every accepted snapshot, the verifier:

- confirmed the schema is only the three synthetic tables;
- checked the user schema version;
- ran `PRAGMA integrity_check` and required exactly `ok`;
- ran `PRAGMA foreign_key_check` and required no rows;
- verified all batch, transaction and item primary keys are unique by SQLite constraints;
- verified every snapshot batch has exactly the recorded transaction count;
- joined items to transactions and verified the actual item count equals the batch summary;
- verified every item and transaction belongs to a recorded batch;
- verified the snapshot batch ID exists in the committed writer manifest;
- refused any snapshot that contains more batches than the final source.

No snapshot was accepted from mere successful backup completion. Independent reopening and logical validation were mandatory.

## 8. Failure-injection results

| Case | Result |
|---|---|
| Writer rollback before commit | PASS — partial batch rolled back; source batch count remained zero in the failure fixture |
| Writer exception during transaction | PASS — partial batch rolled back; source batch count remained zero |
| Backup API exception | PASS — closed destination raised `ProgrammingError` and was rejected |
| Controlled backup interruption | PASS — partial destination was reopened and failed logical verification |
| Destination collision | PASS — existing synthetic sentinel remained unchanged |
| Destination outside owned root | PASS — rejected before open or creation |
| Incomplete snapshot | PASS — database without synthetic schema was rejected |
| Integrity verification failure | NOT TESTED — physical corruption was not introduced |
| Foreign-key verification failure | NOT TESTED — synthetic orphan data was not introduced to the concurrent test database |
| Busy/locked database response | NOT TESTED — no deterministic lock response was safely reproducible without weakening snapshot isolation |
| Cleanup uncertain ownership | PASS — sentinel remained unchanged until the marker was restored and revalidated |
| Cleanup failure then verified retry | PASS — failure was reported, then owner-checked retry removed the auxiliary root |
| Primary-owned-root cleanup | PASS — final run root was removed after marker/run-ID verification |

For the source-after-failure fixture, final integrity and foreign-key checks passed and the source contained the expected synthetic batch only.

## 9. Interruption and recovery boundary

The interruption case raised a controlled Python exception through the SQLite backup progress callback. It was not host termination or process termination. It showed that an incomplete destination is not accepted and the source remains logically consistent.

Explicitly not tested:

- OS process termination while a backup or transaction is in progress;
- machine or backend crash;
- OS restart;
- physical power loss;
- disk-full recovery;
- SQLite crash recovery after a real damaged file;
- actual locked/permission-denied filesystem behavior;
- multi-process writers;
- uncontrolled writer load;
- application backup or restore behavior.

## 10. Initial run and correction history

The initial Stage46B run, `057ed559-78b1-42d6-ba9c-88f87b142077`, produced an internal pytest evidence-hook error:

- The `pytest_runtest_logreport` hook incorrectly accessed `report.config`, which `TestReport` does not provide.
- The session-finish metadata helper also initially expected a teardown key that had not been initialized.

The root retained the synthetic marker and three repetition directories. After exact run-ID/marker/synthetic/child verification, it was removed through an ownership-checked cleanup. The history is preserved at `run-057ed559-78b1-42d6-ba9c-88f87b142077/initial-failure-and-correction.json`.

The correction replaced report-hook state with a module-local outcomes list and initialized the cleanup teardown key. The focused rerun passed all four tests.

## 11. Cleanup and preservation

The final authoritative run was `eed85712-8e7f-4f4a-88c9-25365edf5836`. Its owner marker matched the run ID and synthetic designation, and the run root was removed after ownership validation.

The first failed run root was also removed only after:

- exact run-ID/marker verification;
- synthetic-only designation verification;
- direct-child-of-system-temp verification;
- exact child inventory and no reparse-point assumption;
- evidence/run-ID association.

No unrelated temporary path was removed.

Preservation audit:

- No application server started.
- No application or protected SQLite database was opened.
- No existing upload directory or browser profile was opened.
- No existing browser/IndexedDB state was accessed.
- No migrations or seeds ran.
- No deployment or dependency manifest changed.
- No release ZIP or manifest changed.
- No earlier report or evidence directory was modified.
- No Git command was run.

## 12. Exact command and result

From the project root:

```powershell
& '.\.venv\Scripts\python.exe' -m pytest -q -c backend\pytest.ini --confcutdir=backend\tests\stage46b backend\tests\stage46b\test_stage46b_concurrent_snapshot.py
```

Final result:

- Exit code: `0`
- Passed: `4`
- Failed: `0`
- Skipped: `0`
- Duration: `1.10 seconds`
- Final authoritative evidence: `research/stage46b_concurrent_snapshot_evidence/run-eed85712-8e7f-4f4a-88c9-25365edf5836/`

## 13. Limitations and Stage4 recommendation

Stage46B proves consistency only for bounded synthetic transactions with SQLite `Connection.backup()` on the tested Windows environment. It does not prove physical crash durability or production backup semantics.

The Stage46A concurrent gap is closed for this synthetic experiment. A future Stage4 may proceed to synthetic database-plus-upload consistency using a separately owned Stage46C or Stage47 evidence area, but Stage4 was not started in this stage.

No production backup scheduling, encryption, restore command, upload transaction coupling, tablet reconciliation, or recovery epoch behavior was implemented.

## 14. Final status

**`CONCURRENT SYNTHETIC SQLITE SNAPSHOT CONSISTENCY VERIFIED WITH LIMITATIONS`**
