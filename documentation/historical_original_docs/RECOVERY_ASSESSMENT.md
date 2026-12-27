# MaternaSense AI — Read-Only Database Recovery Assessment

**Assessment date:** 2026-12-09  
**Project:** `C:\Users\samik\Downloads\labour_monitoring`  
**Scope:** Read-only review of the incident reports and the existing project/backup databases. No database, upload, backup, source file, or report was modified; no service or API action was performed.

## Executive conclusion

**A verified pre-incident database backup does not exist.** The only documented database backup is a preservation copy of the database state inspected after the incident. It is not a recovery copy from before `/settings/reseed-demo` ran.

Restoration is therefore **not currently justified or technically supported**. The current evidence supports preserving the incident-affected database and the preservation backup as forensic/incident state, unless a separately verifiable pre-incident copy is later found.

## 1. Is a verified pre-incident backup available?

**No.** The available evidence distinguishes two database states:

| State | Location | SHA-256 | Documented status |
|---|---|---|---|
| Current/project database | `backend/maternasense.db` | `510498A71EC5553FBBB971D87F77E760787B02F20360B130208625E6D7733E04` | Inspected after the incident; incident-affected |
| Preservation backup | `C:\Users\samik\Downloads\MaternaSense_Incident_Backups\20261207_230057\maternasense.db` | `246DFA61BC68B716CFC2406DB41A2635F666C1B026EC5962F8D8CE7582716D61` | Logically verified copy of the incident-affected project state |

The source and backup hashes differ physically. This is expected for SQLite's backup API, and the incident review verified logical equivalence instead: the 93 rows matched across 11 alerts, 46 clinical events, 2 handovers, 21 observations, 11 patients, 0 system settings, and 2 uploaded signals.

The incident review explicitly concludes that no pre-incident copy containing individual original records was identified and that the original baseline is unresolved.

## 2. Timestamp documentation

### Preservation backup timestamp

The backup directory name documents an incident-backup timestamp:

`20261207_230057`

This is interpreted as **2026-12-07 23:00:57** from the documented directory name. The filesystem timestamp independently reported 2026-12-07 17:30:57 UTC for backup database creation; this may reflect timezone/host timestamp representation and should not be treated as an independently proven local incident time until the report or filesystem metadata is reconciled.

The incident report does not document the backup database as a pre-incident snapshot. It documents it as preservation-only.

### Project database timestamp

The project database's filesystem `LastWriteTimeUtc` is **2026-12-07 14:24:53 UTC**. This corresponds to the incident-time row timestamps shown in `DATABASE_INCIDENT_REVIEW.md` and `PHASE1_AUDIT_REPORT.md`.

The reports document incident and backup evidence, but they do not provide a separately authenticated backup certificate or a pre-incident file timestamp showing which exact historical row set existed before reseeding.

### Timestamp sufficiency

The backup timestamp is sufficient to identify **when the preservation copy was placed**. It is not sufficient to prove that any database state predating `/settings/reseed-demo` was captured.

## 3. Can the backup be distinguished from the current database?

**Yes, but only as a physically/logically distinguished preservation copy—not as a pre-incident copy.**

The backups are distinguishable because:

- The project database hash is `510498A71EC5553FBBB971D87F77E760787B02F20360B130208625E6D7733E04`.
- The preservation database hash is `246DFA61BC68B716CFC2406DB41A2635F666C1B026EC5962F8D8CE7582716D61`.
- The backup path is outside the project workspace.
- The backup directory is timestamped `20261207_230057`.
- The incident report verified that both databases contain the same incident-affected 93 logical rows.

They should not be distinguished by assuming that physical SHA-256 equality is required. SQLite backup API output need not be byte-for-byte identical to the source. Logical equivalence is the appropriate distinction and has already been documented.

The following cannot be distinguished from the current evidence:

- whether any original patient row was destroyed by reseeding and later recreated with identical-looking synthetic values;
- whether a recreated seeded row differs in a field or ID from the original pre-incident row;
- whether historical clinical-event, alert, handover, or signal rows were replaced rather than merely recreated;
- whether an unlogged database external to `backend/maternasense.db` was used by the historical backend.

## 4. Evidence required before restoration

Restoration must not begin unless all materially applicable evidence below is available and approved:

1. **A candidate pre-incident database** with an owner-verifiable creation or modification time before the incident and a cryptographic fingerprint.
2. **Proof that the candidate is the database used by the pre-incident application**, including its effective database path, backend working directory, and environment configuration.
3. **Pre/post row-level evidence** for every affected table, or an exportable synthetic identifier/row manifest that demonstrates exact equivalence to the desired historical state.
4. **Independent signal and upload inventory** before restoration, including source and backup hashes, filenames, sizes, and timestamps.
5. **A verified preservation snapshot** of the current incident-affected database and signal directory, so restoration can be rolled back if it is later approved.
6. **An explicit owner decision** identifying the restoration target and authorizing replacement of the current database/upload state.
7. **A restoration plan with rollback**, using an isolated copy first. The copy must preserve the current incident database unchanged until the target is validated.
8. **Post-restoration evidence**: integrity check, foreign-key check, per-table counts, stable record-ID comparison, signal-to-record linkage, and independent SHA-256 verification.
9. **A test against an isolated service/database**, not against the project database, after restoration or candidate approval.

No current report provides all of these items. In particular, no pre-incident database copy or pre-incident individual-record export is identified.

## 5. Is restoration necessary, or is preservation sufficient?

### Recommendation: preserve first; do not restore

Preservation is currently sufficient and safer. It maintains the incident-affected state and an independently located logical copy while avoiding the risk of replacing uncertain state with another uncertain state.

Restoration is **not currently necessary to close the incident-evidence phase** because:

- the incident database is intact and readable;
- SQLite integrity and foreign-key checks passed;
- the source and backup were verified logically equal;
- the audit-created patient and signal can be identified;
- no original patient evidence was proven lost because no pre-incident snapshot establishes the exact historical contents;
- replacing the database could erase even the current known incident state.

Restoration should only become a separate, owner-approved recovery project if a verified pre-incident baseline is found or if the owner explicitly accepts a reproducible seed/reset baseline despite the loss of historical evidence.

## Final determination

- **Verified pre-incident database backup:** No.
- **Backup timestamp documented:** A preservation-backup directory timestamp of `20261207_230057` is documented; no verified pre-incident timestamp is documented.
- **Backup distinguished from incident database:** Yes, by location and separate hash, and logically verified as equal to the incident-affected state—not equal to an unknown pre-incident state.
- **Evidence needed before restoration:** Pre-incident candidate backup, database identity proof, row-level evidence, signal inventory, owner approval, isolated rollback copy, and post-restoration validation.
- **Recommended disposition:** Continue preservation-only. Do not restore or overwrite the project database now.
