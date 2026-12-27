# Stage46A — SQLite Snapshot and Restore Proof

**Project:** `C:\Users\samik\Downloads\MaternaSense_AI_Research_Release\MaternaSense_AI_Research_Release`  
**Scope:** Synthetic-only, quiescent SQLite source; no application database or production backup/restore behavior.  
**Final status:** `SYNTHETIC SQLITE SNAPSHOT AND RESTORE VERIFIED WITH LIMITATIONS`

## 1. Executive summary

Stage46A created a relational synthetic SQLite database, made a snapshot with Python's standard-library `Connection.backup()`, independently reopened and verified the snapshot, restored it into a second new path, and independently verified the restored database. The source, snapshot, and restored database had matching schema version, tables, row counts, stable identifiers and expected relationships. Both integrity checks returned `ok`; both foreign-key checks returned no violations. Logical manifests before and after the operation confirmed the source and verified snapshot were unchanged.

The final focused pytest run passed **5 tests, 0 failed, 0 skipped**, exit code **0**, in **1.39 seconds** as printed by pytest. The machine-readable pytest-session duration is 1.367801 seconds. All SQLite files were in a unique Stage46A-owned temporary root; the root and auxiliary cleanup-test roots were removed after ownership checks. No database artifact was retained.

**Concurrent snapshot consistency is NOT TESTED.** The primary source was quiescent as required by the Stage46A procedure. Interruptions were controlled Python exceptions, not host termination or power failure. This does not establish production recovery readiness, a production RPO/RTO, or crash/power-loss durability.

## 2. Stage42A and Stage45A requirements addressed

- Implements the Stage42A Stage3 DB-only proof using a newly created disposable synthetic database and a SQLite-aware backup API.
- Uses the Stage45A environment facts: Python 3.11.9, SQLite runtime 3.45.1, and its documented NTFS/system-temp isolation constraints.
- Verifies the snapshot and restored database by reopening them independently, running integrity and foreign-key checks, and comparing full logical manifests.
- Adds failure and interruption simulations without interacting with application databases, uploads, browser state, or prior-stage evidence.
- Does not satisfy or claim the Stage42A roadmap's concurrent-writer snapshot test. That remains an explicit follow-up limitation; this stage follows the more specific Stage46A instruction to use a quiescent primary source and report concurrent behavior as not tested.

## 3. Files inspected and design decisions

Required research and evidence read:

- `research/STAGE42A_SECURITY_RECOVERY_DEPENDENCY_ROADMAP.md`
- `research/STAGE45A_SQLITE_SNAPSHOT_RESTORE_PREFLIGHT_REPORT.md`
- `research/stage45a_sqlite_preflight_evidence/capability-results-final-verified-17.json`
- `research/stage45a_sqlite_preflight_evidence/test-results.json`
- `research/STAGE43A_SYNTHETIC_TEST_HARNESS_REPORT.md`
- `research/STAGE44A_PROVIDER_NEUTRAL_SECURITY_CONTRACTS_REPORT.md`
- `research/STAGE38_EDGE_PERSISTENCE_IMPLEMENTATION_REPORT.md`
- `research/STAGE39_SYNC_ENGINE_IMPLEMENTATION_REPORT.md`
- `research/STAGE39A_POST_REDESIGN_INTEGRATION_REPORT.md`

Test, configuration, and source conventions inspected:

- `backend/tests/stage45a/test_stage45a_sqlite_preflight.py`
- `backend/tests/synthetic_harness.py`
- `backend/tests/security_contracts.py`
- `backend/tests/conftest.py`
- `backend/pytest.ini`
- `backend/app/core/database.py`
- `backend/app/core/config.py`
- `backend/app/core/db_guard.py`
- `backend/app/core/unit_of_work.py`

The prompt's exact Stage45A path `backend/tests/test_stage45a_sqlite_preflight.py` does not exist; the actual module is under `backend/tests/stage45a/` and was inspected. The implementation uses standard-library `sqlite3` directly and does not import the application engine or database guard. The application database was never connected to.

The Stage43A harness was reviewed but not imported: its run-metadata output is hard-coded to the earlier Stage43A evidence directory. Stage46A instead uses a dedicated local pytest `conftest.py` and new Stage46A evidence run directories. The test module is under `backend/tests/stage46a/` rather than directly in `backend/tests/` so `--confcutdir` can prevent the broad existing application `conftest.py` from allocating separate test paths and importing the application engine.

Implementation follows the inspected SQLite conventions by enabling foreign keys and WAL on each created database connection and committing the synthetic dataset in an explicit transaction. It intentionally does not import `backend/app/core/database.py`, whose module initialization configures the app engine, or `db_guard.py`, whose protected-database check may read a configured SQLite file.

## 4. Synthetic source database and logical manifest

The final run ID was `11380241-87a8-471a-97c7-59b53d4598d4`. The source, snapshot and restore targets were:

- Source: `C:\Users\samik\AppData\Local\Temp\maternasense-stage46a-11380241-87a8-471a-97c7-59b53d4598d4\primary-proof\synthetic-source.sqlite3`
- Snapshot: `C:\Users\samik\AppData\Local\Temp\maternasense-stage46a-11380241-87a8-471a-97c7-59b53d4598d4\primary-proof\synthetic-snapshot.sqlite3`
- Restore: `C:\Users\samik\AppData\Local\Temp\maternasense-stage46a-11380241-87a8-471a-97c7-59b53d4598d4\primary-proof\synthetic-restored.sqlite3`

The run root was newly allocated with exclusive directory creation directly beneath system temp. The test verified its resolved path, reparse-point components, ownership marker, project/evidence separation and distinct source/snapshot/restore targets before opening a database. New database files were created exclusively after path validation. SQLite's `PRAGMA database_list` confirmed the opened destination path.

Schema version is `1`, and every inserted row is marked `synthetic-only`:

| Table | Rows | Stable IDs | Relationships |
|---|---:|---|---|
| `synthetic_patients` | 3 | `synthetic-patient-01` through `synthetic-patient-03` | Parent rows |
| `synthetic_observations` | 36 | `synthetic-observation-001` through `synthetic-observation-036` | 12 observations per patient; FK to patients |
| `synthetic_audit_events` | 36 | `synthetic-audit-001` through `synthetic-audit-036` | One audit row per observation; composite FK checks observation/patient pair |

Payloads and labels are deterministic synthetic strings. No real patient, staff, clinical, or operation data was used. Exact expected schema columns, row counts, stable IDs and row-level relationship lists are in `logical-dataset-manifest.json`.

## 5. Snapshot creation and independent verification

1. Created and committed the synthetic source while no writer was active.
2. Read and checked its logical manifest against the deterministic expected manifest.
3. Verified a new destination path inside the owned root, distinct from source and restore.
4. Copied with `sqlite3.Connection.backup()` and closed both connections.
5. Reopened the snapshot independently.
6. Ran `PRAGMA integrity_check` (`ok`) and `PRAGMA foreign_key_check` (zero violations).
7. Compared schema version, table structure, row counts, identifiers and every expected relationship with the source manifest.
8. Reopened and checked the source again; its logical manifest matched its pre-snapshot manifest.

**Snapshot result: PASS.** A successfully created file was not treated as sufficient evidence; independent logical and database checks passed.

## 6. Restore procedure and verification

1. Independently verified the snapshot before using it as a restore source.
2. Checked a second new destination path inside the owned root, distinct from source and snapshot.
3. Used `Connection.backup()` to copy only into that new path; no existing file was opened as a destination.
4. Closed both connections and reopened the restore destination independently.
5. Ran `integrity_check` (`ok`) and `foreign_key_check` (zero violations).
6. Compared the restored manifest to the original expected manifest.
7. Reverified source and snapshot after restoration; both logical manifests matched their pre-restore versions.

**Restore result: PASS.** Source and snapshot were logically unchanged. Snapshot and restore result files contain the full verification records.

## 7. Failure-injection matrix

All injections used only new synthetic artifacts in a Stage46A temporary root. Failures were not converted to successful status, and existing collision sentinels were preserved.

| Operation | Injected case | Result |
|---|---|---|
| Snapshot | Existing destination collision | PASS — refused before SQLite open; sentinel content/hash unchanged. |
| Snapshot | Destination outside owned root | PASS — refused before probing/opening or creating the target. |
| Snapshot | Missing source/open failure | PASS — rejected; destination was not created. |
| Snapshot | Backup API failure | PASS — injected closed destination raised `ProgrammingError`; incomplete artifact failed verification; source remained valid. |
| Snapshot | Interrupted during copy | PASS — progress callback raised after a page; partial destination failed independent verification. |
| Snapshot | Incomplete empty SQLite artifact | PASS — valid SQLite integrity alone was insufficient; missing schema/logical manifest rejected. |
| Snapshot | Integrity check failure | PASS — injected non-`ok` result rejected; no physical corruption used. |
| Snapshot | Foreign-key verification failure | PASS — an orphan row in a disposable synthetic fixture was detected and rejected. |
| Restore | Existing destination collision | PASS — refused; sentinel content/hash unchanged. |
| Restore | Destination outside owned root | PASS — refused before probing/opening or creating the target. |
| Restore | Invalid snapshot | PASS — malformed synthetic bytes rejected before destination creation. |
| Restore | Incomplete snapshot | PASS — empty SQLite database rejected before restoration. |
| Restore | Backup API failure | PASS — injected closed destination raised; partial restore rejected; verified snapshot remained readable. |
| Restore | Interrupted during copy | PASS — partial restore failed independent verification. |
| Restore | Restored integrity failure | PASS — injected non-`ok` result rejected; no physical corruption used. |
| Restore | Restored relationship mismatch | PASS — altered synthetic links that remained referentially valid did not match the manifest and were rejected. |
| Cleanup | Verified ownership | PASS — marker/run ID checked, then the owned auxiliary root was removed. |
| Cleanup | Uncertain ownership | PASS — missing marker blocked cleanup and preserved the sentinel; cleanup proceeded only after the marker was restored and revalidated. |
| Cleanup | Simulated cleanup failure/retry | PASS — first failure was reported and the root retained; explicit retry revalidated the marker and removed only that root. |

The JSON failure matrix also records six interruption boundaries: before snapshot creation, during snapshot copy, after snapshot copy but before verification, before restore creation, during restore copy, and after restore copy but before verification. Destinations interrupted during copy were not accepted. A complete copy interrupted after creation remained **unverified at that point**; a later independent verification established it was logically valid. These are exception simulations, not process crashes.

## 8. Immutability and cleanup

Logical manifests—not file hashes—were used to compare source and snapshot before and after the experiment. No protected files, application databases, release files, or earlier evidence were hashed. Source, snapshot, restore, incomplete destinations and failure fixtures were removed with their owned root; no database was retained.

The first development execution passed all five test bodies but exposed a Windows cleanup error: a source SQLite connection remained open when a destination-collision check raised. `shutil.rmtree` partially removed that run's root and its marker before reporting `WinError 32`. That failed execution is preserved in `run-3ae75ead-b5f5-4eba-9b23-3853325b0557/`; it is not represented as a passing run. The helper was corrected to validate the destination before opening the source and to put destination creation inside the connection `try/finally`. A subsequent run passed, then a final run passed with corrected evidence metadata.

Because the partial first cleanup had removed its marker, a retry through the marker-only helper correctly could not proceed. Before cleaning the remaining files, the exact root, Stage46A run ID, synthetic designation, failed-cleanup record, direct-temp containment, absence of reparse points, and exact remaining child inventory were cross-checked against the saved run evidence. Only that specific run root was then removed. The independent recovery record is `run-3ae75ead-b5f5-4eba-9b23-3853325b0557/cleanup-recovery.json`. No unowned path was deleted. The final run's root and all auxiliary cleanup-test roots were removed after their ownership checks.

## 9. Validation and evidence

Final command (PowerShell, from the project root):

```powershell
Set-Location 'C:\Users\samik\Downloads\MaternaSense_AI_Research_Release\MaternaSense_AI_Research_Release'; & '.\.venv\Scripts\python.exe' -m pytest -q -c backend\pytest.ini --confcutdir=backend\tests\stage46a backend\tests\stage46a\test_stage46a_sqlite_snapshot_restore.py
```

Final output: `5 passed in 1.39s`, exit code **0**, **5 passed / 0 failed / 0 skipped**. The first run had 5 passed test bodies but exited 1 because teardown failed; this is separately recorded and the ownership-checked cleanup recovery is documented. The second run passed all 5 tests in 1.93s. The final authoritative run is `run-11380241-87a8-471a-97c7-59b53d4598d4/`.

The evidence directory includes:

- `logical-dataset-manifest.json`
- `snapshot-verification.json`
- `restore-verification.json`
- `failure-injection-results.json`
- `cleanup-verification.json`
- `focused-test-results.json`
- `run-metadata.json`
- `modified-files.json`

Earlier run folders preserve the initial teardown failure and subsequent successful run; no evidence files were overwritten. The final run records Python/SQLite versions, exact command, counts, exit code, elapsed time, resolved root/database paths, setup/teardown outcomes and explicit no-server/no-application-DB/no-browser-state assertions.

## 10. Preservation and implementation boundary

Only new Stage46A test files, this report, and the new Stage46A evidence files were added. No existing application source, dependency manifest, database schema, deployment configuration, prior report/evidence, release ZIP/manifest, browser state, or Stage39 uncertain-provenance operation was accessed or changed. No application server, deployment, migration, seed, or full application test suite was run. No Git command was run.

**Production backup and restore were not implemented.** No scheduler, restore endpoint, application database behavior, upload manifest, or operational recovery workflow was added. No upload fixture was needed or created.

## 11. Limitations and next roadmap stage

- `Concurrent snapshot consistency: NOT TESTED`; the primary experiment intentionally used a quiescent source. No uncontrolled writers were started.
- Interrupted copy tests raised controlled exceptions through SQLite's progress callback; no host process kill, OS restart, disk-full event, or power loss was simulated.
- Integrity failures used an injected result; foreign-key and relationship failures used disposable synthetic database contents.
- The result proves only the tested Python 3.11.9 / SQLite 3.45.1 / Windows temporary-volume behavior and the test harness's isolation checks. It does not prove other SQLite builds/filesystems or physical durability.
- No application-level receipt, sync idempotency, audit, alert, or production schema invariant was exercised; the fixtures are intentionally independent of production models.
- This is not a hospital recovery-readiness decision and does not establish RPO/RTO.

The next roadmap item is Stage4, the synthetic upload-manifest and cross-resource consistency proof, but **Stage4 was not started**. Before it begins, the project owner should decide whether the Stage42A concurrent synthetic-write requirement needs a separate controlled Stage3 supplement; this Stage46A result explicitly leaves that behavior unverified.

## 12. Final status

**`SYNTHETIC SQLITE SNAPSHOT AND RESTORE VERIFIED WITH LIMITATIONS`**
