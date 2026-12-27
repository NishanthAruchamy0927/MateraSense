# Stage49A — Clinical Intelligence Implementation Roadmap

**Roadmap status:** Proposed substantial milestones only; no implementation is authorized by this assessment.

## Milestone 1 — Clinical workflow correctness and rule traceability

**Objective:** Close data-model, validation and rule provenance gaps before clinical intelligence work.

**Dependencies:** Qualified obstetric/clinical subject-matter review; approved role matrix; safety and human-factor requirements.

**Required evidence:** Clinical rule reference matrix, data dictionary, timestamp policy, missing-value policy, alert ownership and action protocol, clinician-reviewed acceptance cases.

**Complexity:** Medium.

**Acceptance:** Every rule has an approved source and rationale; no UI text misrepresents demonstration thresholds as alarms; corrected observations and timelines preserve history; alert ack/escalate/resolve actions require approved actors.

**Clinical/institutional approval:** Obstetrics, midwifery, nursing, clinical safety and governance review.

**Safety risks:** Incorrect thresholds, alert fatigue, workflow disruption and ambiguous correction authority.

## Milestone 2 — Genuine CTG signal-processing contract and research pipeline

**Objective:** Acquire and preprocess de-identified raw CTG or fetal-ECG/CTG-compatible data and implement a reproducible signal-analysis pipeline.

**Dependencies:** Milestone 1; governed dataset; data-use licence/ethics; clinical signal definitions.

**Required evidence:** Raw-signal format, sampling metadata, missing/artifact policy, baseline/variability/acceleration/deceleration definitions, feature registry and reproducible validation scripts.

**Complexity:** High.

**Acceptance:** Independent replay produces the same features; quality exclusions are visible; no image-only/manual-annotation claim is treated as signal extraction; clinically adjudicated features have provenance.

**Approvals:** Institutional ethics/data governance and obstetric clinical review.

**Safety risks:** Digitization errors, artifact misclassification and unsupported clinical interpretation.

## Milestone 3 — Predictive AI research platform

**Objective:** Build leakage-safe retrospective/early-warning research only.

**Dependencies:** Defined target/horizon, governed patient-level dataset, external validation cohort, CTG pipeline if required.

**Required evidence:** Patient-level temporal splits, frozen preprocessing, baseline candidates, AUROC/AUPRC, calibration, sensitivity/specificity, PPV/NPV, false alerts per patient-hour, lead-time and subgroup intervals.

**Complexity:** High to very high.

**Acceptance:** Prespecified protocol passes; no future information; independent external test; calibration and clinical utility assessed; model cards and uncertainty report exist.

**Approvals:** Ethics, data governance, independent clinical review and statistical review.

**Safety risks:** Leakage, class imbalance, false reassurance, false alerts and overgeneralization.

## Milestone 4 — Clinical evaluation and human factors

**Objective:** Evaluate usability, alarm burden and human understanding without patient harm.

**Dependencies:** Milestone 1; prototype or research model from Milestone 3; approved study protocol.

**Required evidence:** Blinded clinician evaluation, override/acknowledge reasons, alarm-fatigue measurement, mental workload, false-positive/false-negative review and failure-mode analysis.

**Complexity:** High.

**Acceptance:** Clinicians identify the uncertainty and decision support context; no study claims clinical outcome benefit; fail-safe downgrade and stop rules pass.

**Approvals:** Human-subject ethics, clinical safety and hospital operations.

**Safety risks:** Automation bias, cognitive overload and misunderstanding model recommendations.

## Milestone 5 — Controlled integration and challenge-ready deployment research

**Objective:** Integrate only approved devices/interfaces and validate the edge, offline and HMIS/ABDM test environments.

**Dependencies:** External decisions; Stages5–10 security/recovery work; clinical evidence; institutional sign-off.

**Required evidence:** Device contract tests, OCR/signal integration where approved, tablet/MDM assessment, network/TLS, HMIS/ABDM sandbox integration, physical power/edge drills and operator tabletop.

**Complexity:** High.

**Acceptance:** Narrowly scoped pilot only after organizational approval; reversible rollback and no queue reset; no clinical claims beyond measured evidence.

**Approvals:** IT, security, network, clinical safety, privacy and institutional governance.

**Safety risks:** Network failure, authentication/device failure, stale predictions, misintegrated records and unapproved automation.

## Consolidated priority order

1. Clinical workflow/rule correctness.
2. Genuine CTG and signal data pipeline.
3. Leakage-safe predictive AI research.
4. Clinical/human-factor evaluation.
5. Controlled integration and challenge deployment research.

No milestone may be started as a clinical-validation claim until the applicable institutional, ethics and technical evidence is available.
