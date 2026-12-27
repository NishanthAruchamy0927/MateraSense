# MaternaSense AI — Database Incident Review

**Review date:** 2026-12-07  
**Project:** MaternaSense AI research prototype  
**Scope:** Incident investigation, preservation backup, and logical equivalence verification. No cleanup or restoration was performed.

## Incident summary

The Phase 1 audit report documents that an API verification request was sent to a pre-existing backend service before its database target had been confirmed. The request to `/settings/reseed-demo` returned success. The endpoint's reset behavior deletes clinical tables before reseeding demo data.

The audit subsequently recorded these audit-created artifacts:

- Patient identifier: `MS-PH1-AUDIT-001`
- Uploaded signal: `bfce7b64-c9ce-4eeb-b3d2-d400eb9527a0.svg`

The incident-affected database must not be treated as an untouched pre-incident baseline.

## Investigation

The application configuration defines the default SQLite URL as `sqlite:///./maternasense.db`. No workspace-root or backend `.env` file was present during the investigation. When run with the backend directory as its working directory, this relative URL resolves to:

`C:\Users\samik\Downloads\labour_monitoring\backend\maternasense.db`

This is the project database file that was inspected. The historical backend's actual database identity remains unconfirmed: current process inspection found no listener on port 8000 and no matching Python/Uvicorn process, and the earlier service's working directory or any environment override was not established.

The inspected project database passed `PRAGMA integrity_check` with result `ok`. `PRAGMA foreign_key_check` reported no violations.

| Table | Record count |
|---|---:|
| `alerts` | 11 |
| `clinical_events` | 46 |
| `handovers` | 2 |
| `observations` | 21 |
| `patients` | 11 |
| `system_settings` | 0 |
| `uploaded_signals` | 2 |
| **Total** | **93** |

The previously documented patient identifier and uploaded signal filename were both found in the inspected database/filesystem at investigation time. No patient row contents are included here.

## Preservation backup

A preservation-only backup was created outside the project workspace in:

`C:\Users\samik\Downloads\MaternaSense_Incident_Backups\20261207_230057`

The database backup is `maternasense.db` in that directory. It was made with Python's SQLite backup API using the source database opened read-only. The source and backup database file fingerprints were:

| Database | Size | SHA-256 |
|---|---:|---|
| Source `backend\maternasense.db` | 208,896 bytes | `510498A71EC5553FBBB971D87F77E760787B02F20360B130208625E6D7733E04` |
| Backup `20261207_230057\maternasense.db` | 208,896 bytes | `246DFA61BC68B716CFC2406DB41A2635F666C1B026EC5962F8D8CE7582716D61` |

Different physical SHA-256 hashes are possible and expected with SQLite's backup API: the API copies logical database contents into a new database file, and the resulting file need not have the same byte layout as the source. Logical equivalence was checked separately below.

The complete `backend\uploads\signals` directory was copied to the backup directory's `signals` subdirectory. All five source files had corresponding backup files with matching names and SHA-256 hashes. The source database size, modification timestamp, and SHA-256 hash matched before and after the backup operation. Source signal file names, sizes, modification timestamps, and hashes also matched before and after copying.

The backup verification reported that the backup database passed `integrity_check` (`ok`) and had no foreign-key violations. Its table names and per-table record counts matched the source.

## Logical equivalence verification

The source and backup databases were opened in SQLite read-only mode. The comparison covered all seven tables, their table/column definitions, indexes, triggers, views, and every row using deterministic serialization that preserved SQLite value types. Patient-sensitive row contents were not included in the comparison report.

**All 93 rows matched**: the per-table counts above sum to 93. The earlier requested figure of 91 does not match those verified counts; this report records the observed per-table values and their arithmetic total.

| Table | Source rows | Backup rows | Matching rows | Mismatches |
|---|---:|---:|---:|---:|
| `alerts` | 11 | 11 | 11 | 0 |
| `clinical_events` | 46 | 46 | 46 | 0 |
| `handovers` | 2 | 2 | 2 | 0 |
| `observations` | 21 | 21 | 21 | 0 |
| `patients` | 11 | 11 | 11 | 0 |
| `system_settings` | 0 | 0 | 0 | 0 |
| `uploaded_signals` | 2 | 2 | 2 | 0 |
| **Total** | **93** | **93** | **93** | **0** |

Results:

- Table names and schema/column definitions: **matched**
- Indexes: **matched**
- Triggers: **matched**
- Views: **matched**
- Row-by-row logical comparison: **matched; no differing or missing rows**
- `PRAGMA integrity_check`: **`ok` for both databases**
- `PRAGMA foreign_key_check`: **no violations in either database**

## Remaining uncertainties

- The original pre-incident database state is unavailable or unverified. No pre-incident copy containing its individual records was identified during the documented investigation.
- The historical backend may have used a different database path due to its working directory or environment configuration.
- The preservation backup contains the incident-affected state as inspected; it is not a recovered pre-incident baseline.

## Final status

- **Preservation backup:** verified.
- **Logical equivalence between inspected source and backup:** verified.
- **Original baseline recovery:** unresolved.
- **Cleanup/restoration:** not performed.

This report documents the incident and verification only. It does not authorize database cleanup, record deletion, or restoration.
