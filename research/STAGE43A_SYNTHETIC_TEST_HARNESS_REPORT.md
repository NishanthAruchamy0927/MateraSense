# Stage43A — Synthetic Security and Recovery Test Harness

**Project:** `C:\Users\samik\Downloads\MaternaSense_AI_Research_Release\MaternaSense_AI_Research_Release`  
**Assessment type:** Test-only implementation and focused verification  
**Final status:** `SYNTHETIC TEST HARNESS VERIFIED WITH LIMITATIONS`

## 1. Executive summary

Implemented a backend test-only harness that allocates a unique, owned directory directly beneath the system temporary directory; validates database and upload paths before use; creates a new SQLite database in WAL mode; writes deterministic synthetic upload fixtures and a run-scoped fixture manifest; and records run metadata in the new Stage43A evidence directory.

The final focused pytest execution passed **13 tests, 0 failed, 0 skipped**. Across four focused executions, 40 unique run records were written. A read-only audit confirmed each recorded database and upload path stayed beneath its recorded run root and all those run roots had been removed. Collision, protected-path, uncertain-ownership, setup interruption, write failure, permission-denial injection, and teardown retry behavior were exercised.

No application server, deployment, migration, seed, production database, existing upload data, browser profile, IndexedDB, protected Stage20/Stage22 data, release ZIP/manifest, or uncertain Stage39 operation was used. This is not a production security or recovery implementation and does not establish safety for browser-based workflows or arbitrary external data roots.

## 2. Scope and preservation boundaries

The change is limited to the requested synthetic test infrastructure and its evidence. No application source, dependency manifest, database schema, deployment configuration, IndexedDB, prior report, or existing evidence directory was edited.

The following remained out of scope and were not opened, hashed, copied, or modified:

- Protected Stage20 database and Stage22 backup.
- Original incident database and incident evidence.
- Existing application upload data.
- Existing browser profile and IndexedDB.
- Verified release ZIP and manifest.
- Existing evidence directories.
- The uncertain Stage39 operations `op-db43b930-6913-4137-a13a-fdb35d8d3bb3` and `op-45f8fcf3-034b-4e05-a7df-8438e4db2f56`.

No Git command was run. No app server or deployment was started. No migration or seed script was run.

## 3. Existing test infrastructure inspected

- [backend/pytest.ini](../backend/pytest.ini) sets `pythonpath = .` and `testpaths = tests`.
- [backend/tests/conftest.py](../backend/tests/conftest.py) creates a separate pytest temporary root, database parent, and upload directory at collection time; it sets test environment variables and validates its own paths. The focused tests do not request its `api_client` fixture and do not start `TestClient`.
- [backend/app/core/config.py](../backend/app/core/config.py) resolves the default database and upload locations beneath `backend/data/demo`.
- [backend/app/core/database.py](../backend/app/core/database.py) configures SQLite WAL and foreign-key pragmas when the application engine connects. The new harness does not import or use the application engine.
- [backend/app/core/db_guard.py](../backend/app/core/db_guard.py) protects the incident database for application startup. The harness adds independent path containment and ownership checks rather than relying on application startup.
- [frontend/vitest.config.ts](../frontend/vitest.config.ts) uses Vitest's Node environment; [frontend/package.json](../frontend/package.json) contains Vitest scripts and `fake-indexeddb`, but no browser test was necessary for this filesystem/database-only scope.

The pre-existing conftest's temporary directories are not owned by the new harness. They were left untouched rather than being inferred disposable or broadly cleaned.

## 4. New harness architecture

Implemented in [backend/tests/synthetic_harness.py](../backend/tests/synthetic_harness.py):

- The run root is a UUID-named, exclusive (`exist_ok=False`) direct child of the system temp directory. A caller cannot redirect it into the project or an arbitrary parent.
- The harness resolves and checks protected locations before creating/opening the database. It rejects the project tree, known application data/upload roots, the legacy protected DB path, the known preservation-backup path, active `MATERNA_TEST_*` paths, and caller-supplied `protected_paths`.
- Each root receives an exclusive ownership marker with a unique run ID and `synthetic-only` designation. Teardown requires a direct system-temp child, a matching marker, and no symlinks or escaping children. Unknown ownership fails closed and leaves the path in place.
- The database is a newly created file beneath the run root. The harness uses `sqlite3` directly, enables foreign keys and WAL, and creates only its synthetic metadata table. No application schema, migration, seed, or endpoint is involved.
- Upload fixtures are written exclusively under the run's `uploads` directory. Default content is deterministic and marked `SYNTHETIC-STAGE43A`; filenames are derived from the fixture label. `fixtures.json` links fixture labels and hashes to the run ID without clinical associations.
- Synthetic principal/device records are explicitly labelled and carry no credential.
- Each created run gets an exclusive `run-<UUID>.json` record under the new Stage43A evidence directory. Metadata contains run ID, timestamp, resolved root, database path, fixture directory, browser identifier (null), synthetic designation, and setup/teardown outcomes and attempts.
- A failed teardown records the failure and retains the run. A later explicit `close()` retry can remove it only after ownership is revalidated.

The `browser_state_used` metadata value is false. No browser context/profile support was implemented because this task did not require browser-driven tests; the harness does not connect to browser storage.

## 5. Files created or modified

Created:

- [backend/tests/synthetic_harness.py](../backend/tests/synthetic_harness.py)
- [backend/tests/test_synthetic_harness.py](../backend/tests/test_synthetic_harness.py)
- [research/stage43a_synthetic_test_harness_evidence/](./stage43a_synthetic_test_harness_evidence/)
- [research/stage43a_synthetic_test_harness_evidence/README.md](./stage43a_synthetic_test_harness_evidence/README.md)
- [research/stage43a_synthetic_test_harness_evidence/focused-test-results.json](./stage43a_synthetic_test_harness_evidence/focused-test-results.json)
- 40 unique `run-<UUID>.json` metadata records in the evidence directory, covering all four focused executions.
- This report.

No existing file was intentionally modified.

## 6. Disposable path isolation design

1. Require the system temporary directory itself as the allocation base.
2. Allocate a UUID root with exclusive directory creation; a collision raises without reusing the directory.
3. Validate that the root and all generated paths are outside the project and known protected locations.
4. Validate the candidate database before SQLite opens it. In particular, the application's default `backend/data/demo/maternasense_demo.db` candidate is rejected as protected without opening that candidate.
5. Create database and upload paths only after validation. SQLite WAL sidecars, if present, remain within the run root.
6. Persist metadata outside the run root using an exclusive output file in the exact new Stage43A evidence directory. Existing metadata files are never overwritten.
7. Remove only a direct temporary-directory child whose marker matches the run ID and whose children contain no symlink or path escape.
8. Refuse cleanup on missing/malformed/mismatched ownership markers, path overlap, or unsafe children.

The optional caller-provided `protected_paths` input is important where a deployment or test environment has additional external data roots not represented by the checked-in project defaults.

## 7. Synthetic fixture design

- **SQLite:** new file per run; WAL and foreign keys enabled; only the harness metadata table is created.
- **Uploads:** deterministic synthetic bytes and hashed filenames, written with exclusive-create mode; fixture manifest records each fixture's run ID, name, filename, byte count, and SHA-256.
- **Identity/device:** generated fake IDs are run-specific, visibly synthetic, and have no credential value.
- **Clinical data:** no clinical associations or real records are generated.
- **Browser:** no browser test or browser infrastructure was used; no existing profile or IndexedDB was accessed.

## 8. Focused test results

Final command (from the project root):

```powershell
& '.\.venv\Scripts\python.exe' -m pytest -q -c backend\pytest.ini backend\tests\test_synthetic_harness.py
```

Final result: **exit code 0 — 13 passed, 0 failed, 0 skipped** (`4.95s`). The selected environment reported Python 3.11.9. No dependencies were installed.

The suite covers normal database creation, unique run paths, protected and application-path rejection, collision preservation, permission-denied behavior, interrupted setup, fixture write failure, deterministic uploads and synthetic identities, no browser-state use, teardown failure/retry, uncertain ownership, and non-overlap with known application paths.

Across the four focused executions, the evidence directory contains 40 distinct run records. A post-run check confirmed:

- 40 unique run IDs.
- Every recorded database and upload path was beneath its corresponding root.
- All 40 recorded run roots were absent after teardown.
- All recorded final teardown outcomes were `succeeded`.
- No browser state was used.

The first development execution had 12 passes and one failure: cleanup correctly refused an unowned path but exposed the wrong exception type. The harness was corrected to surface `TeardownError`; each of the next three executions passed all 13 tests. This history is retained in [focused-test-results.json](./stage43a_synthetic_test_harness_evidence/focused-test-results.json).

## 9. Failure-injection results

| Scenario | Result | Evidence |
|---|---|---|
| Existing temp-root collision | PASS | Existing sentinel hash/content remained unchanged; allocation failed rather than reusing it. |
| Permission denied | PASS, simulated | Injected `PermissionError` at exclusive root creation; no run root was accepted. Native Windows ACL denial was not tested. |
| Interrupted setup | PASS, simulated | Injected after the ownership marker; failed setup metadata was recorded and explicit owned teardown succeeded. |
| Fixture creation failure | PASS, simulated | Injected write error; no fixture escaped the upload directory. |
| Teardown failure | PASS, simulated | Injected removal denial; directory remained and failure was recorded; explicit retry removed only the owned run. |
| Unknown ownership | PASS | Missing marker caused teardown refusal; sentinel remained unchanged until the test itself cleaned its known test-created directory. |
| Browser isolation | NOT APPLICABLE | No browser workflow was needed; no browser profile or IndexedDB was touched. |

## 10. Preservation verification

The harness's own write targets were checked against the project tree, known app-data/upload paths, active pytest test paths, and the known preservation-backup path. The path audit found all generated DB/upload targets in unique temporary roots, and the roots were removed only after marker validation.

Read-only SHA-256 values were collected after execution for existing non-data configuration and required roadmap/report files; the files were not targets of any edit:

| Existing file | SHA-256 |
|---|---|
| `backend/tests/conftest.py` | `ACCBBE656EC71D27263E6495408DEE6EB2D7D53B733BC900691A2C107323C617` |
| `backend/pytest.ini` | `B160D82F7811555051F8966D8E02750A985227C1D022208C784E606946F2EADA` |
| `frontend/package.json` | `2E17D62F716EC020BAEE75A939BC56072733A5161E0200ACE511751BFDC61951` |
| `frontend/vitest.config.ts` | `162CC91F9259279703060C0A7BA3C3F13D6635FFBBB866E980205BA04AA94566` |
| `research/STAGE42A_SECURITY_RECOVERY_DEPENDENCY_ROADMAP.md` | `1572CF931F0AC05E62D149ACEBD9AD5BD5C69885F79D1295668C1FAD040B2E65` |
| `research/STAGE38_EDGE_PERSISTENCE_IMPLEMENTATION_REPORT.md` | `0021568F0347F7543E3AB0154035944C80AF19AEC2D1D2707428C8AB9A60A152` |
| `research/STAGE39_SYNC_ENGINE_IMPLEMENTATION_REPORT.md` | `DC032E30045B7103EA46FF930CC0C443DB31E24AB2862031A8CA3F259CEBC7EF` |
| `research/STAGE39A_POST_REDESIGN_INTEGRATION_REPORT.md` | `1481230C937EE28BE8614AD5495891D26297491E84D4B04323859C697263721F` |

No before/after hash was attempted for protected databases, backups, release ZIP/manifest, existing upload data, browser state, or prior evidence because their explicit no-access boundaries prohibit opening or hashing them. The file-scoped changes were additions only.

## 11. Known limitations

1. Permission-denied behavior is failure-injected; Windows ACL semantics and locked-file behavior were not exercised.
2. Browser contexts and IndexedDB queues were not implemented or tested. No browser was started, which avoids the protected existing profile entirely.
3. The harness protects checked-in project data paths, the previously identified external preservation-backup path, and active `MATERNA_TEST_*` paths. Additional external application data locations must be provided through `protected_paths`; the harness deliberately does not read arbitrary database URLs or secrets.
4. The pre-existing pytest `conftest.py` allocates its own isolated temp root/upload directory at collection. It was left unchanged and is outside this harness's ownership/cleanup mechanism.
5. This verifies test isolation only. It does not validate production authentication, authorization, backup/restore, filesystem ACLs, power-loss behavior, or clinical safety.

## 12. Rollback instructions

No rollback was executed. If rollback is explicitly requested, remove only the Stage43A files listed in Section 5 after checking each exact path and confirming the evidence is no longer needed. Do not use wildcard cleanup, remove the project `.venv` based on assumption, or touch any application data, prior evidence, protected artifact, browser storage, release artifact, or Git state. The generated run roots were already removed by the harness after ownership verification.

## 13. Final readiness assessment

**`SYNTHETIC TEST HARNESS VERIFIED WITH LIMITATIONS`**

The harness passed the focused tests and its run records demonstrate unique temporary paths, containment, synthetic-only metadata, and ownership-checked cleanup. Browser-specific isolation remains intentionally unimplemented because no browser test was required or run.

**Stage2 readiness:** Stage2 from the Stage42A roadmap—provider-neutral identity, device, and audit contracts—may begin only as limited synthetic/test-only contract work using this harness. Browser queue work and production behavior remain outside the verified boundary. Stage2 has **not** been started.
