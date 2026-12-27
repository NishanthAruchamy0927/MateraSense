# Stage47A — Upload Manifest and Cross-Resource Consistency

**Project:** `C:\Users\samik\Downloads\MaternaSense_AI_Research_Release\MaternaSense_AI_Research_Release`  
**Scope:** Test-only synthetic upload, SQLite metadata and manifest consistency experiment.  
**Final status:** `SYNTHETIC UPLOAD MANIFEST AND CROSS-RESOURCE CONSISTENCY VERIFIED WITH LIMITATIONS`

## 1. Executive summary

Stage47A implemented and exercised a deterministic test-only upload manifest against a new synthetic SQLite database and synthetic files. The final authoritative run passed **5 tests, 0 failed, 0 skipped**, exit code **0**, in **0.72 seconds**.

A primary synthetic experiment established:

- 4 synthetic observations and 4 synthetic upload metadata records;
- 4 deterministic fixture files, including an empty file and a nested Unicode/space-containing path;
- one canonical manifest containing database metadata references, relative paths, sizes and SHA-256 hashes;
- independently reopened SQLite database with `integrity_check = ok` and no foreign-key violations;
- independently verified file sizes and SHA-256 values;
- cross-resource checker result `CONSISTENT` with no discrepancies.

Controlled divergence cases separately detected checksum mismatch, size mismatch, missing manifest entry, missing metadata, missing file, orphan file, unsafe path and invalid observation reference. The checker made no repairs and does not claim that a database or manifest alone proves cross-resource recovery.

## 2. Stage42A requirements and predecessor prerequisites

Stage42A identifies upload-manifest and cross-resource consistency as Stage4. Stage47A uses only synthetic resources and no real backup destination or key. Stage46A established the synthetic SQLite snapshot/restore procedure; Stage46B established that controlled concurrent snapshot copies can represent a complete earlier SQLite state. This stage intentionally remains at the manifest relationship level and does not implement coordinated production backup or restore.

Files mandatory to the Stage47A review included:

- `research/STAGE42A_SECURITY_RECOVERY_DEPENDENCY_ROADMAP.md`
- `research/STAGE45A_SQLITE_SNAPSHOT_RESTORE_PREFLIGHT_REPORT.md`
- `research/STAGE46A_SQLITE_SNAPSHOT_RESTORE_REPORT.md`
- `research/STAGE46B_CONCURRENT_SNAPSHOT_CONSISTENCY_REPORT.md`
- `research/STAGE43A_SYNTHETIC_TEST_HARNESS_REPORT.md`
- `research/STAGE44A_PROVIDER_NEUTRAL_SECURITY_CONTRACTS_REPORT.md`
- `research/STAGE38_EDGE_PERSISTENCE_IMPLEMENTATION_REPORT.md`
- `research/STAGE39_SYNC_ENGINE_IMPLEMENTATION_REPORT.md`
- `research/STAGE39A_POST_REDESIGN_INTEGRATION_REPORT.md`

## 3. Existing upload implementation inspection

Read-only source inspection established the following actual behavior:

- `backend/app/core/config.py` has a default `UPLOAD_DIR` beneath `backend/data/demo/uploads/signals` and normalizes it to an absolute path.
- `backend/app/api/routers.py` validates upload bytes, selects a server-generated UUID-plus-extension stored name, resolves it through `safe_stored_path`, and writes the file before constructing and flushing the `UploadedSignal` row.
- `backend/app/models/models.py` defines `UploadedSignal.patient_id`, `original_filename`, `stored_filename`, `content_type`, `file_size_bytes`, extraction status, quality fields, synthetic marker and timestamps. There is no stored SHA-256 checksum field.
- `patient_id` is nullable, so uploaded metadata is not required to link to a patient/observation. No field links an upload to an observation record or sync receipt.
- The stored name is restricted by `safe_stored_path`: only a safe ASCII filename is accepted, and it must remain directly beneath the configured upload directory.
- The file write occurs before the database flush/commit. The surrounding route calls `db.commit` for the signal, optional clinical event and audit event. On exception it rolls back and unlinks the file. This is a handled exception cleanup, not a crash/power-loss distributed transaction.
- The route has no database-captured file checksum or recovery manifest. Existing metadata stores only byte count, MIME, name and status.
- Existing signal tests use the normal test upload directory and verify only route behavior/file presence; they do not test a cross-resource manifest or restore consistency.

The implementation was not changed.

## 4. Synthetic data model

The Stage47A database used only synthetic tables:

| Table | Purpose |
|---|---|
| `synthetic_observations` | Stable synthetic observation IDs |
| `synthetic_uploads` | Upload ID, observation reference, relative path, original name, media type, size, SHA-256, timestamp, status and synthetic designation |
| `synthetic_upload_manifest_entries` | Test-only manifest/database join for upload ID, path, hash, size and observation reference |

Four fixtures were generated:

- empty `001-empty.bin`;
- small text `002-small.txt`;
- nested Unicode/space fixture `nested/safe unicode café/003-space.txt`;
- 64-byte binary `004-binary.bin`.

All fixture content has a deterministic synthetic marker or deterministic byte sequence. No patient identifiers or real clinical records were used.

## 5. Manifest structure and deterministic serialization

Manifest version: `1`.

The canonical manifest includes:

- manifest version;
- synthetic run ID;
- creation timestamp;
- `synthetic-only` designation;
- stable upload ID;
- relative file path;
- original filename;
- media type;
- file size;
- SHA-256;
- synthetic observation ID;
- creation timestamp;
- upload status.

Entries are sorted by relative path. JSON serialization uses UTF-8, sorted keys and compact separators. For identical logical input, the manifest bytes are repeatable. Evidence records the fixture manifest separately, but the binary fixture bytes themselves are not retained after the temporary root is removed.

No absolute path or `..` traversal is accepted. Backslashes, POSIX absolute paths and Windows drive paths are rejected. Extension validation is explicitly limited to the test-supported synthetic set `.bin`, `.txt`, `.svg` and `.png`; this does not imply production upload content policy.

## 6. Cross-resource checker

The checker reopened the new SQLite database and compared:

1. database upload records;
2. manifest entries;
3. actual files under the owned upload root;
4. synthetic observation references.

Rules implemented:

- `PRAGMA integrity_check` must return `ok`;
- `PRAGMA foreign_key_check` must return no violations;
- every database upload must have exactly one manifest entry;
- every manifest upload must have a database upload;
- every upload must reference an existing synthetic observation;
- every relative path must be safe and remain beneath the upload root;
- every file must exist;
- actual size must equal metadata and manifest size;
- actual SHA-256 must equal metadata and manifest checksum;
- every on-disk file must correspond to one database metadata record;
- duplicate IDs and duplicate/conflicting paths are rejected;
- unsafe paths fail closed.

Detected explicit categories include:

- `CONSISTENT`
- `MISSING_FILE`
- `CHECKSUM_MISMATCH`
- `SIZE_MISMATCH`
- `MISSING_METADATA`
- `MISSING_MANIFEST_ENTRY`
- `ORPHAN_FILE`
- `INVALID_REFERENCE`
- `INVALID_MANIFEST`
- `UNSAFE_PATH`

The checker never deletes or repairs resources. When multiple discrepancies exist, it reports all supported detected categories for that fixture state.

## 7. Failure-injection results

The focused test module injected or deliberately created disposable failure states.

| Area | Result |
|---|---|
| Before file creation | PASS — target did not exist |
| Partial file write | PASS — partial fixture remained distinguishable |
| Empty file | PASS — empty fixture was recorded as 0 bytes |
| File creation collision | PASS — existing synthetic sentinel remained unchanged |
| Database transaction rollback after file creation | PASS — no committed upload row remained |
| Missing database metadata | PASS — checker reported missing metadata |
| Missing observation reference | PASS — foreign-key rejection occurred |
| Duplicate upload ID | PASS — SQLite primary-key rejection occurred |
| Malformed and incomplete JSON | PASS — manifest read/generation rejected |
| Duplicate/invalid manifest entry | PASS — duplicate and unsafe entries rejected |
| Invalid manifest version | PASS — mismatch was not accepted |
| Absolute/traversal path | PASS — leading slash/backslash/traversal rejected |
| Manifest collision/write failure | PASS — existing target refused |
| Missing file | PASS — checker returned `MISSING_FILE` |
| Changed bytes/checksum | PASS — checksum mismatch detected |
| Incorrect size | PASS — size mismatch detected |
| Database record without manifest entry | PASS — `MISSING_MANIFEST_ENTRY` detected |
| Manifest entry without database record | PASS — `MISSING_METADATA` detected |
| File without metadata | PASS — `ORPHAN_FILE` detected |
| Metadata without file | PASS — `MISSING_FILE` detected |
| Upload linked to nonexistent observation | PASS — `INVALID_REFERENCE` detected |
| Duplicate file reference | PASS — repeated/conflicting path was rejected |
| Cleanup uncertain ownership | PASS — sentinel remained unchanged |
| Cleanup failure then verified retry | PASS — failure reported, ownership revalidated, retry removed auxiliary root |
| Primary root cleanup | PASS — final run root removed after marker verification |

Native disk/write exceptions and actual disk exhaustion were not attempted because safely exhausting host storage is outside the synthetic isolation boundary. Native process termination/crash and power loss were not attempted.

## 8. Database/filesystem divergence scenarios

The experiment demonstrated independent divergence rather than relying on an application server:

- database metadata present while file absent → `MISSING_FILE`;
- file present while database row absent → `ORPHAN_FILE`;
- manifest present while database absent → `MISSING_METADATA`;
- database present while manifest absent → `MISSING_MANIFEST_ENTRY`;
- changed bytes or wrong length after upload → checksum/size mismatch;
- file moved, renamed or represented by an unsafe path → unsafe/missing classification;
- database row with nonexistent observation → invalid reference.

No automatic cleanup or association repair was performed. These cases demonstrate why a database snapshot, upload-file copy and manifest must be captured and reconciled as related resources rather than assumed mutually complete.

## 9. Validation and evidence

Authoritative command:

```powershell
& '.\.venv\Scripts\python.exe' -m pytest -q -c backend\pytest.ini --confcutdir=backend\tests\stage47a backend\tests\stage47a\test_stage47a_upload_manifest.py
```

Working directory: `C:\Users\samik\Downloads\MaternaSense_AI_Research_Release\MaternaSense_AI_Research_Release`

Authoritative result:

- exit code: `0`;
- passed: `5`;
- failed: `0`;
- skipped: `0`;
- duration: `0.72s`;
- run ID: `07c02b66-7234-4828-a33f-d24f8d994f7c`.

Final evidence directory:

- `research/stage47a_upload_manifest_evidence/run-07c02b66-7234-4828-a33f-d24f8d994f7c/`

It contains machine-readable fixture, consistency, failure, cleanup, run metadata, test results and modified-file inventory JSON.

Earlier failed runs remain preserved in their own evidence folders:

- `run-b1c91915-0922-48cf-b5d0-9cc260f7d1cf` — absolute-path, parent-directory and mismatch-classification corrections;
- `run-5885fc6a-08fb-4adf-a6c1-e311d5778ad9` — invalid-reference foreign-key enforcement correction.

These are not counted as passing results.

## 10. Cleanup and preservation

The final run allocated a UUID child directly beneath system temp, created an ownership marker and separate synthetic upload, database, snapshot and failure directories, and removed the owned root after marker verification.

No Stage47A test read or enumerated existing application upload data, opened an application database, started a server or browser, or hashed protected data. No existing evidence directory was modified. No earlier report was modified.

No production source, dependency manifest, upload route, database model, sync behavior, deployment setting or browser queue was changed. No migration or seed was run. No Git command was run.

## 11. Limitations

- Native disk-full/write exceptions and real process/power-loss interruption were not tested.
- The fixture manifest proves synthetic file/metadata consistency only; it does not prove operational backup or restore implementation.
- The synthetic database snapshot relationship is not a production coordinated snapshot of application uploads.
- The manifest contains explicit synthetic hashes, but hashes are not cryptographic provenance or tamper-proof signing.
- The existing application does not store upload SHA-256 values, and its upload and metadata writes are not one distributed transaction.
- The Stage47A checker cannot infer a clinical association that production data has not declared.

## 12. Files added

- `backend/tests/stage47a/conftest.py`
- `backend/tests/stage47a/test_stage47a_upload_manifest.py`
- `research/STAGE47A_UPLOAD_MANIFEST_CONSISTENCY_REPORT.md`
- `research/stage47a_upload_manifest_evidence/README.md`
- `research/stage47a_upload_manifest_evidence/run-*/` evidence directories

No existing file was intentionally modified.

## 13. Next roadmap stage

Stage47A supports investigation of cross-resource manifests but does not implement them in production. The Stage42A next security stage remains Stage5 and depends on external hospital/operator decisions for identity provider, roles, device policy, certificate trust and network segmentation. That stage was not started.

The next database-and-upload production decision should require a separate coordinated product design, checksum field, capture barrier, restore epoch and reconciliation policy. Until external decisions close, no production upload or backup behavior should be modified.
