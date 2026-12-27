# Phase 2 — Data Governance and Safety

**Status:** Research governance requirements for future approved work.

## 1. Data provenance

- Record data source, custodian, licence, terms, access date, approval path, and schema version.
- Maintain a controlled dataset manifest with file hashes and access class.
- Preserve source identifiers only where approved; prohibit copying unauthorized data into source repositories.
- Distinguish raw, de-identified, derived, and synthetic data.

## 2. Licensing and permitted use

- Obtain and archive data-use agreements or verified licence terms.
- Document permitted research use, derived models, publication, redistribution, retention, and commercial use.
- Verify CTU-UHB, UCI, and any later dataset terms before download or reuse.
- Do not infer consent or ethics status from public availability.

## 3. Privacy and de-identification

- Remove or tokenize direct identifiers only through an approved process.
- Assess quasi-identifiers and re-identification risk.
- Keep free-text clinical notes out of unapproved datasets.
- Prevent real-patient data in prompts, screenshots, issue reports, commits, or public artifacts.
- Test derived datasets and model outputs for privacy leakage.

## 4. Consent and institutional approvals

- Document consent/waiver basis, ethics or IRB equivalent review, renewal status, and permitted uses.
- Record institutional approval and data-sharing conditions.
- Define withdrawal and deletion handling if applicable.
- No clinical or external dataset use until approved governance is documented.

## 5. Retention and access control

- Define retention, export, deletion, and backup rules.
- Use least-privilege access and separate research, clinical, administrative, and audit roles.
- Record user/device access and data exports.
- Prevent incident-affected database, preservation backup, and original signal files from becoming research data sources unless separately approved.

## 6. Auditability

- Record dataset lineage, transformations, feature versions, model versions, analyses, and result artifacts.
- Keep immutable or appropriately tamper-resistant logs for future deployed or research review systems.
- Separate clinical and research records from general application logs where feasible.
- Retain protocol and result archives so later claims can be traced to evidence.

## 7. Clinical oversight

- Clinician review is mandatory for endpoint, label, threshold, rule, alert wording, and escalation decisions.
- Observations, deterministic rules, and model predictions must remain separate.
- Display source, timestamp, data-quality state, uncertainty, and limitations.
- No autonomous diagnosis, triage, treatment, or treatment initiation.
- Clinician decisions remain the responsibility of authorized clinical personnel.

## 8. Research-only use

- Synthetic data is not clinical evidence.
- Retrospective and public-dataset findings do not establish clinical effectiveness.
- Human usability findings do not establish patient safety or mortality benefit.
- Prototype outputs must be labelled research-only and not for clinical decision-making.

## 9. Real-world deployment boundary

Real-world deployment requires jurisdiction-specific and independently documented legal, ethics, privacy, clinical-governance, quality, and security approvals. Working software or publication does not authorize deployment. Until then, retain the research-only or archived-prototype outcome.

## 10. Project-specific protected assets

Do not access, reseed, restore, migrate, delete, or overwrite:

- `backend/maternasense.db`;
- `backend/uploads/signals/`;
- the preservation backup;
- existing incident reports or original signal records.

Future test environments require disposable databases and upload directories with fail-closed protected-path checks.
