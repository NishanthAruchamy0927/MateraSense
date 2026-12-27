# Stage57A — Prioritized Gap-Closure Roadmap

## Planning assumptions

The remaining development-window length was not supplied. Estimates below are person-days of focused engineering, excluding review/approval waits and external participant or hardware availability. Do not treat the estimate as a commitment. The verified prototype is to remain synthetic-only while these decisions are open.

The three groups distinguish software work from study work and external approval. The three milestones are maximum; no Stage58A execution is authorized by this roadmap.

## Group 1 — Finish now (no external support required)

### M1 — Reproducible synthetic verification and demo reliability

**Scope**

- Resolve the known pytest `conftest` import/collection collision without changing archived fixtures’ write scope or broadening test execution into previous evidence directories.
- Keep the explicitly enumerated top-level suite reproducible; define a separately isolated invocation for archived suites only if its fixture paths and ownership can be proven safe.
- Retain one documented Windows synthetic launch path, fresh DB/uploads/browser context, health check, screenshot output and explicit shutdown behavior.
- Exercise the existing verified Stage56A journey as a regression smoke; do not re-run the whole suite in this assessment.
- Preserve test/build warning visibility and state prior run evidence is not a fresh result.

**Effort:** 2–5 engineering days.

**Challenge rows affected:** Supports test evidence for existing implemented rows #2–6, #8–12, #17, #23, #25, #43, #45, #48–49 and #56–58; does not itself change any row status.

**Dependencies:** None external; requires isolated temporary paths and existing pinned project toolchain.

**Acceptance criteria**

1. A clean Windows checkout can run the documented synthetic app path without using project, protected or prior-stage databases/evidence.
2. The top-level regression suite runs in a stable explicit scope; unfiltered collection either resolves or is intentionally excluded with a precise, repeatable command.
3. Archived tests are never silently executed against previous-stage evidence.
4. One fresh real-browser run preserves the 70/70 Stage56 journey contract or equivalent assertions, with fresh synthetic DB/uploads and retained evidence.
5. Test collection and build warnings remain visible; no assertions are weakened to make a run green.

**Verification strategy:** Focused collection-only check first, then explicit top-level backend regression, frontend tests, TypeScript/build only if code changes warrant them, and one fresh isolated Chromium smoke. No Stage39 uncertain operation or existing IndexedDB is opened.

**Risks:** Pytest plugin/path changes can accidentally import archived fixtures; test cleanup may overwrite prior evidence; baseline environment drift. Mitigate with explicit path resolution and fresh run IDs.

**Explicit exclusions:** Clinical thresholds, authentication, public hosting, real data, deploying, new model claims, challenge-count promotion.

## Group 2 — Research foundations

### M2 — Governed CTG research protocol and reproducible engineering baseline

**Scope**

- Obtain a written dataset decision before any real file access: official license/terms, attribution, permitted use, ethics/consent/de-identification and derived artifact rules.
- Until cleared, strengthen only the existing synthetic JSON/WFDB engineering contract and benchmark: deterministic known answers, missingness, sampling/channel metadata, unit rejection, integrity hashes and versioned features.
- Define, but do not train a clinical model until approved, the prediction target/horizon, timestamped observation window, event-time labels, leakage exclusions, patient-level splits, site/time holdout, metrics, calibration and uncertainty plan.
- Identify how to keep CTG engineering features separate from clinical interpretation and application alerts.

**Effort:** 5–10 engineering/research days for protocol and synthetic baseline; actual data qualification and modeling are gated and separately estimated after approval.

**Challenge rows affected:** #29–30 (partial engineering foundations); informs #31–39 but does not complete them.

**Dependencies:** Written permission for any real dataset; named research/clinical advisor; dataset custodian. No dataset download is part of this roadmap absent approval.

**Acceptance criteria**

1. Each real-data candidate has a recorded authoritative license/use decision and provenance record.
2. Synthetic benchmark is deterministic and contains no clinical-performance claim.
3. Protocol specifies one outcome, index time, observation window and horizon, exclusion/censoring rules, patient-level/site-level splits and prespecified metrics.
4. Feature availability is time-bounded and a leakage review is documented.
5. No model is exposed in the user workflow; engineering output remains research-only.

**Verification strategy:** Unit tests with synthetic known-answer files; verify hashes and parser rejections; peer review protocol and leakage checklist; do not run on protected data.

**Risks:** Public access may be mistaken for legal permission; candidate dataset selection bias; synthetic signal distributions may be mistaken for clinical evidence.

**Explicit exclusions:** Clinical prediction, training or performance claims, external validation, deploying a model, using CTG uploads as a substitute for raw samples.

## Group 3 — External dependency

### M3 — Institutionally governed clinical/security/device pilot decision gate

**Scope**

- Convene clinical safety, hospital IT/security, device owners, privacy/data governance and operational leads.
- Decide intended use, excluded use, rule provenance, approval workflow, alarm/escalation authority, record/override rights, staff roles and language requirements.
- Select an identity provider/session/device enrollment strategy; approve TLS/PKI, rate limiting, network segmentation, audit retention, backup destination, encryption/key custody, RPO/RTO, restore authority and offline identity/queue policy.
- Select target tablets/monitors and obtain vendor protocol/hardware/sandbox access.
- Obtain institutional partnership, legal dataset/DUA and ethics/consent approvals for research data.
- Scope controlled pilot evidence with prospective/usability/translation/operational protocols; no production launch until each approval is separately complete.

**Effort:** 15–30+ engineering days after decisions and credentials, plus unbounded institutional review, hardware procurement, study recruitment and validation time.

**Challenge rows affected:** #1, #7, #10, #13–16, #18–28, #31–44, #46–47, #50–55, #59–60. No requirement automatically qualifies from approval alone; implementation and evidence remain required.

**Dependencies:** Named hospital/clinical partner, ethics and legal review, authorized dataset access, target device/hardware, IT identity/PKI authority, integration sandbox credentials and deployment owner.

**Acceptance criteria**

1. Intended-use and safety boundary is signed by clinical owner.
2. Authentication, authorization, device identity, offline policy and audit design are approved and tested in a separate non-production environment.
3. Backup/restore policy has approved RPO/RTO, destination/key custody, DB+upload consistency, restore drill and tablet reconciliation.
4. Any hardware/integration path has vendor-approved interface testing and failure behavior.
5. Research model claims, if later pursued, meet prespecified external validation and clinical oversight criteria before clinician-facing use.

**Verification strategy:** Separate security assessment, integration conformance, human-factors/clinical protocol, data governance audit, controlled hardware/outage drills, and independent validation. All gates need evidence, not design documents alone.

**Risks:** Scope creep into clinical decision support before governance; identity policy and offline persistence conflict; data leakage or invalid labels; trial and deployment confusion.

**Explicit exclusions:** Assuming synthetic Stage48 security tests equal app security; assigning real clinical thresholds, staff roles or policy by engineering judgment; public deployment, real patient data, unvalidated AI.

## Priority order and recommended next step

1. **Approve M1** as the only near-term implementation milestone. It closes the known test-reproducibility issue and protects the already verified demo without adding clinical scope.
2. Treat M2 as protocol/engineering work only after a data-governance owner is named; synthetic contract tests may proceed without real records.
3. Do not schedule M3 implementation until its institutional owners and approvals exist. Its calendar duration is not credibly estimable from coding effort alone.

**Specific next action:** authorize a bounded M1 task to isolate/fix pytest collection without executing Stage48C or any archived evidence-writing fixture, then reproduce the Stage56A synthetic run using a fresh temporary database and browser context. No further milestone should start automatically.
