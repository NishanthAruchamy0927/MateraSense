# Stage 16 — External Technical Review Handoff

## Final status

**HANDOFF READY WITH DOCUMENTED LIMITATIONS — AWAITING EXTERNAL REVIEWER**

This is an evidence-package handoff, not a formal submission or peer-review result. No genuine independent external technical review or independent replication has occurred yet.

## A. Project identity

**Title:** Closing the Commit-Receipt-Audit Crash Window in an Offline-First Labour-Observation Prototype: A Fault-Injection Case Study

**Research objective:** Evaluate whether a single-database transaction around clinical mutation, synchronisation receipt, generated alerts/events, and audit writing removes measured duplicate-row and audit-gap windows in an offline-first labour-observation prototype.

**System architecture:** React 18/TypeScript PWA with IndexedDB cache and outbox; FastAPI/SQLAlchemy service; SQLite with WAL and foreign-key enforcement. Browser and server are coordinated by idempotent retry and committed sync receipts.

**Main technical contribution:** A documented, synthetic fault-injection and real-SIGKILL comparison of the original implementation against patched variants, together with browser restart/lost-answer, timestamp, correction-history, performance, and outbox-volume evidence.

**Research scope:** Engineering reliability of one code base and SQLite deployment under synthetic faults and a shared 1-vCPU Linux sandbox. The work does not establish a clinical outcome, safety effect, regulatory property, or general superiority over other systems.

## B. What is being reviewed

1. Commit–receipt–audit atomicity and rollback scope in the evaluated mutation and synchronisation routes.
2. Sync receipt uniqueness, duplicate response semantics, and retry behavior.
3. Crash recovery after synthetic fault injection and real SIGKILL process termination.
4. IndexedDB outbox persistence, browser restart recovery, lost synchronisation answers, and fail-closed storage behavior.
5. Timestamp consistency across API, SQLite, export, sync, and frontend parsing/formatting.
6. Audit completeness, actor identity, provenance minimisation, tamper-evident limitations, and access-control scope.
7. Performance and outbox-volume measurements, including the three-repeat and shared-machine limitations.
8. Bibliographic support and whether the evidence is described within the stated environment and denominators.

## C. Evidence access

### Verified frozen baseline

- ZIP: `C:\Users\samik\Downloads\MaternaSense_AI_Research_Release_final.zip`
- ZIP size: 3,306,440 bytes
- ZIP SHA-256: `F4A541351B423B9A77F1AEA19346A268C48BD67E6664A0C6C022DD3BD7FDE01A`
- Manifest: `C:\Users\samik\Downloads\MaternaSense_AI_Research_Release\MaternaSense_AI_Research_Release\RELEASE_MANIFEST.md`
- Manifest size: 33,884 bytes
- Manifest SHA-256: `BE317E23A0BD00973A482B8D383B0E90CBCD12EE34C12D710DD4916EDD2BDB6E`
- ZIP internal manifest: 273 entries; zero missing entries, size mismatches, or hash mismatches in the read-only ZIP check.

The ZIP is the frozen evidence baseline. Do not assume that the extracted working directory is identical to the ZIP. In particular, use screenshot files inside the ZIP because all 14 extracted screenshot copies differ in size and SHA-256 from the manifest/ZIP versions.

### Final manuscript candidate

- Path: `C:\Users\samik\Downloads\MaternaSense_AI_Research_Release\MaternaSense_AI_Research_Release\research\IEEE_MANUSCRIPT_FINAL_REVIEWED.md`
- Size: 28,938 bytes
- SHA-256: `F563BF6F24890B800D1CA1B72AA1110BEAA0D98BFA9AEF1F915ECFE5093B80BE`
- This final-reviewed manuscript is post-ZIP and is not included in the verified ZIP.

### Protocol and results

- Protocol: `C:\Users\samik\Downloads\MaternaSense_AI_Research_Release\MaternaSense_AI_Research_Release\experiments\EXPERIMENT_PROTOCOL.md`
- Protocol SHA-256: `860E0A138A37E6AEA0416538D532551FE0DD835C8D908E17BC4FDE71B489BD48`
- Results: `C:\Users\samik\Downloads\MaternaSense_AI_Research_Release\MaternaSense_AI_Research_Release\experiments\EXPERIMENT_RESULTS.md`
- Results SHA-256: `A56BFA5ECD06CCAB9357FAD5F8FA228A0426250391DF606E3E5D381E11F6C355`
- Raw JSON: `C:\Users\samik\Downloads\MaternaSense_AI_Research_Release\MaternaSense_AI_Research_Release\experiments\raw_results\`
- Analysis scripts: `C:\Users\samik\Downloads\MaternaSense_AI_Research_Release\MaternaSense_AI_Research_Release\experiments\analysis\`
- Experiment scripts: `C:\Users\samik\Downloads\MaternaSense_AI_Research_Release\MaternaSense_AI_Research_Release\experiments\scripts\`

### Implementation snapshot

- Backend: `C:\Users\samik\Downloads\MaternaSense_AI_Research_Release\MaternaSense_AI_Research_Release\backend\app\`
- Frontend: `C:\Users\samik\Downloads\MaternaSense_AI_Research_Release\MaternaSense_AI_Research_Release\frontend\src\`
- Backend tests: `C:\Users\samik\Downloads\MaternaSense_AI_Research_Release\MaternaSense_AI_Research_Release\backend\tests\`
- Frontend tests: `C:\Users\samik\Downloads\MaternaSense_AI_Research_Release\MaternaSense_AI_Research_Release\frontend\tests\`
- Baseline comparator: `C:\Users\samik\Downloads\MaternaSense_AI_Research_Release\MaternaSense_AI_Research_Release\experiments\baseline_root\`

### Prior review and reconciliation documents

- Same-agent independent-style technical review: `research/INDEPENDENT_TECHNICAL_REVIEW.md`, SHA-256 `6730C9E461E3E543C1E2A8245237BDFB2E0E8CE0614C9F3526EB491BA2212891`
- Stage 11 reconciliation: `research/STAGE11_REVIEW_RECONCILIATION.md`, SHA-256 `22D67168775E46A449DC117D81908930E5B499BAE1E6F7C72E0B7F205A151813`
- Stage 12 evidence audit: `research/STAGE12_FINAL_EVIDENCE_AUDIT.md`, SHA-256 `446B50703CE02E81127A0B9ED3B713ACC48B27EE8A090A4CD2CF4A8552`
- Stage 14 freeze audit: `research/STAGE14_FINAL_FREEZE_AUDIT.md`, SHA-256 `8E5C9FCE1D8F96FCD69B376921604515B52BCCB24D60E499CDEAB9ABA47CEC48`
- Stage 15 discrepancy/reference report: `research/STAGE15_DISCREPANCY_AND_REFERENCE_REPORT.md`, SHA-256 `D88CFDEDE4C1C1FFEC6C449427118DFFAF7C12E6B2F9639F3BE3B95237D2DC61`
- Submission checklist: `research/FINAL_SUBMISSION_CHECKLIST.md`

## D. Known limitations

- All experiments use synthetic data and seeded synthetic workloads or faults.
- No real-patient evaluation or human-subject evidence is included.
- No clinical validation, medical-device status, diagnostic/predictive model, outcome improvement, or patient-safety claim is supported.
- Audit actors are self-declared and audit rows are not tamper-evident.
- Optional shared-token access control is not authentication or role-based authorization.
- No demonstrated multi-process, multi-instance, or distributed-concurrency correctness exists in the current evidence.
- No distributed exactly-once guarantee is claimed; the evidence supports one server-side record per unique operation in the tested retry and fault scenarios.
- Experiment G uses three 5-second repeats per cell and is descriptive rather than statistically conclusive.
- Experiment E generated and retained 1560 vectors and 49,920 path comparisons. This is not 49,920 independent observations. Backend dependency attribution remains unresolved.
- Experiment A used ten fresh Chromium profiles and measured seven properties across the same profiles.
- Experiment H tested 30,000 readbacks across repeated runs, not 30,000 independent observations. It does not establish OS-level persistence or power-loss durability.
- Storage quota exhaustion, power loss, multi-tab, multi-device, and additional-browser evidence is not available.
- The release was tested in Linux/Python 3.12/Node 22/Chromium 158; Windows/Python 3.11 final-release verification remains outstanding.
- Reference [11] is Google corporate technical documentation, not a verified formal academic publication. Year and formal citation metadata are not fully established.
- The 14 extracted E2E screenshots differ from the verified ZIP/manifest versions. Review screenshots inside the verified ZIP.
- No genuine independent external review or independent replication has occurred.
- The 80-concurrency-repetition claim is unsupported by a retained command, script, log, or raw result and should not be used as evidence.

## E. Reviewer instructions

Ask the external reviewer to:

1. Independently reproduce at least one transaction-failure experiment: audit-write rollback or receipt-phase rollback.
2. Reproduce at least one real-crash-recovery experiment or validate the retained SIGKILL raw data and kill timing methodology.
3. Trace raw C/D, B/I, E, F, G, and H result files into the aggregate tables and check for denominator or aggregation errors.
4. Inspect `atomic()`, SQLAlchemy sessions, SQLite pragmas, receipt primary-key handling, rollback behavior, and exception isolation.
5. Inspect frontend IndexedDB transactions, outbox ordering, lost-answer handling, retry behavior, and storage-failure classification.
6. Evaluate audit completeness separately from tamper resistance and actor identity.
7. Verify the Wilson intervals, rule-of-three bounds, clustered trial structure, and three-repeat performance interpretation.
8. Verify bibliography [1], [8], [9], [10], and [11], with particular attention to [11] as technical documentation.
9. Identify unsupported novelty, clinical, durability, concurrency, or scalability claims.
10. Report the exact environment, commands, interpreter versions, package versions, browser version, and source revision or package hash used.

## F. Reviewer feedback template

### Reviewer identity and expertise

- Reviewer name or anonymized identifier:
- Institutional affiliation:
- Relevant expertise:

### Independence declaration

- Did not implement the system: Yes / No
- Did not generate or aggregate the experiments: Yes / No
- Conflicts of interest:

### Environment and versions

- OS:
- Python:
- FastAPI/Starlette/SQLAlchemy:
- Node/npm:
- Chromium:
- Hardware/CPU/RAM:
- Commands used:

### Experiments reproduced

- Experiment(s):
- Raw files checked:
- Deviations:
- Reproducibility result:

### Major issues

- Issue:
- Evidence:
- Severity:
- Recommended correction:

### Minor issues

- Issue:
- Evidence:
- Recommended correction:

### Evidence gaps

- Missing configuration:
- Missing raw record:
- Missing reproduction step:

### Overall recommendation

- Accept for further consideration.
- Major revision.
- Reject.
- Unable to assess.

### Overall rationale

Provide an evidence-grounded rationale and identify which claims remain overstated or unsupported.

## G. Author response tracker

| Reviewer comment | Severity | Evidence required | Author response | Change made | Verification status |
|---|---|---|---|---|---|
|  |  |  |  |  |  |
|  |  |  |  |  |  |
|  |  |  |  |  |  |

## H. Human confirmation checklist

- [ ] Confirm author names, affiliations, corresponding author, funding, and conflicts.
- [ ] Select target journal or conference.
- [ ] Check target-venue formatting and submission requirements.
- [ ] Confirm whether any institutional ethics or data-governance declaration applies.
- [ ] Resolve the target-venue citation format for reference [11].
- [ ] Obtain genuine independent technical review.
- [ ] Obtain independent experiment replication.
- [ ] Decide whether to verify the release on Windows/Python 3.11.
- [ ] Reconcile or document the 14 screenshot working-copy discrepancies.
- [ ] Reconcile the extracted protocol/results versions with the verified ZIP if a clean working package is required.

## Handoff status

**HANDOFF READY WITH DOCUMENTED LIMITATIONS — AWAITING EXTERNAL REVIEWER**

This handoff is not formal submission readiness, peer review, or an assertion that all evidence is correct.