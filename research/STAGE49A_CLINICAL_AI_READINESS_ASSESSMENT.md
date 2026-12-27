# Stage49A — Clinical Intelligence and AI Readiness Assessment

**Project:** `C:\Users\samik\Downloads\MaternaSense_AI_Research_Release\MaternaSense_AI_Research_Release`  
**Scope:** Read-only evidence assessment. No source, database, tests, datasets or application behavior changed.  
**Final status:** `CLINICAL INTELLIGENCE READINESS ASSESSED WITH BLOCKING EVIDENCE GAPS`

## 1. Executive summary

MaternaSense has substantial software reliability, offline capture/sync, timestamp, data-entry and rule-alert implementation. It does **not** contain a genuine machine-learning or CTG signal-processing capability in the inspected source. The challenge-facing clinical product therefore remains a research dashboard and rule-based prototype, not an AI predictor or medical device.

### Challenge-document scope

No separate official challenge specification file was identified in the repository. The matrix therefore uses the Stage49A requirement categories supplied in this task and the project’s public README/manuscript scope. This limitation is retained as a challenge-coverage evidence gap rather than inferred as a complete official requirements list.

## 2. Evidence-based capability summary

### Existing and tested

- Patient, observation, alert, handover and CTG upload models exist.
- Manual labour observations include FHR, maternal pulse/BP, temperature, contractions, contraction duration, cervical dilation, amniotic fluid and symptoms.
- Timestamp correction, validation preview and explicit warning confirmation are implemented.
- Observation corrections preserve correction history and invalid requests are rejected.
- Rule-based alerting covers FHR, BP, pulse, temperature, contraction frequency, amniotic fluid, static dilation and overdue observations.
- Alerts support duplicate suppression, acknowledgement, resolution, escalation simulation and history.
- CTG-style images are validated and generic image-quality checks are implemented.
- Uploads support manual annotation but explicitly set extraction status to `manually_annotated` and never claim automated extraction.
- Offline shell, IndexedDB queues and idempotent synchronization have substantial synthetic/browser evidence.
- Shift handovers can be generated from stored records and queued offline.

### Partially implemented or limited

- WHO Labour Care Guide is represented in a UI label and data fields, but it is explicitly not represented as WHO-compliant.
- Data validation is software-safety validation, not clinical validation.
- Alert thresholds are demonstration values configurable in the UI/API and have no verified clinical provenance in the repository.
- Patient timelines and trend views exist, but patient/role scope and approval workflows are not implemented.
- Offline operation is supported for tested workflows; real power-loss durability, quota exhaustion and multi-device operation remain limited.

### Not implemented or not verifiable

- Direct fetal-monitor, vital-device or monitor/OCR integration.
- Raw digital FHR/uterine-contraction ingestion or sampling metadata.
- Baseline/variability/acceleration/deceleration processing.
- Fetal distress risk estimation or 30–45-minute prediction.
- Dynamic complications, postpartum-haemorrhage or stalled-labour predictive models.
- Calibrated confidence, AUROC/AUPRC, lead time or false-alert-per-patient-hour evaluation.
- Suitably governed clinical outcome dataset, ethics approval or external validation.
- HMIS/ABDM/ABHA integration.
- Clinical blinded evaluation, human-factors study or alarm-fatigue evaluation.
- Secure hospital deployment, encrypted storage and authenticated clinical roles.

## 3. Clinical rule and alert audit

The alert engine is explicitly rule-based and calls values in `DEFAULT_CLINICAL_CONFIG` demonstration settings. Configuration can be versioned and observations/alerts record `config_version`. That establishes software traceability, not clinical threshold validity.

Core rules inspected:

| Rule | Trigger | Threshold/condition | Source status | Severity | Explanation/action | Test/limitation |
|---|---|---|---|---|---|---|
| FHR critical low/high | FHR | `<100` or `>175` default | No external clinical source identified | critical | Explicit clinician review; text says not validated alarm | Tested in lifecycle tests; threshold clinical validity absent |
| FHR urgent low/high | FHR | `<110` or `>160` default | No external clinical source identified | high | Explanation, clinician review | Software bands tested; no clinical reference |
| Severe high BP | SBP/DBP | `>=160/110` | No external clinical source identified | critical | Clinician review | Rule tested; clinical guideline source absent |
| Low SBP | SBP | `<=85` | No external clinical source identified | critical | Clinician review | Rule/software tests; clinical validity absent |
| Elevated BP | SBP/DBP | `>=140/90` | No external clinical source identified | high | Demonstration threshold | No evidence of pregnancy-specific/clinically approved interpretation |
| Maternal pulse critical/urgent | Pulse | `>=130` critical; `>=115` urgent | No external clinical source identified | critical/high | Demonstration explanation | Clinical source absent |
| Maternal temperature | Temperature | `>=38.0°C` | No external clinical source identified | high | Demonstration pyrexia threshold | Clinical source absent |
| Contraction frequency | Contractions/10 min | `>=6` | No external clinical source identified | high | Labour progression concern | Clinical source absent |
| Amniotic fluid | meconium/blood stained | Category match | No external clinical source identified | medium/high | Urgent review category | Software test coverage limited |
| Static cervical dilation | Active first stage, elapsed >=4h, no increase | Configurable 4h, no increase, dilation <10 | No external WHO/clinical source identified | medium | Static progression concern | Software logic only |
| Observation overdue | Elapsed since latest observation/admission | 30 min active/second stage, 60 min other | Configurable demo values | severity from engine | Resolved on new observation | Lifecycle test coverage |
| Data-quality warning | Validation warnings | Validation service output | Technical checks with some clinical plausibility bounds | medium | Validation explanations | Data-quality testing |

Duplicate alerts are suppressed by patient/category/triggering text and active/acknowledged status. History supports triggered/acknowledged/resolved/escalated events depending on routes. The UI explicitly labels values as demonstration and not a validated alarm. No evidence establishes an alarm-fatigue threshold, recommended clinical action protocol or automated escalation authority.

## 4. CTG readiness

The repository does not contain a raw CTG signal-processing pipeline:

- no `.edf`, `.wfdb`, `.csv` intrapartum signal ingestion pipeline or sampling-frequency contract verified;
- no FHR/uterine-contraction series ingestion into the model layer;
- no missing-sample/interpolation policy for continuous monitoring;
- no artifact detection, baseline estimation or variability calculation;
- no acceleration/deceleration detection;
- no contraction association or deceleration timing feature extraction;
- no trained model, feature table or prediction endpoint;
- uploaded images are sniffed, validated and assessed for generic image size/blank/contrast/exposure properties;
- manual annotation supports baseline FHR and notes only;
- no automated printed-CTG or monitor-display interpretation was implemented.

A research-grade pipeline would require a raw signal contract, provenance and quality labels, a preprocessing specification, clinically adjudicated feature definitions, a labelled outcome horizon, fixed train/test governance and independent clinical evaluation.

## 5. Predictive AI readiness

There is no suitable labelled research dataset or model implementation in the active application. The available public dataset inventory includes CTU-UHB continuous signals, UCI tabular CTG and ADFECGDB fetal ECG. It does not establish that CTU-UHB alone can support a 30–45-minute fetal-complication outcome model.

The project can support only retrospective software demonstrations today. A genuine early-warning predictor requires:

- a precisely defined target and prediction horizon;
- observation windows without future leakage;
- reliable timestamps and patient-level identifiers;
- patient-level temporal splits;
- external hospital validation;
- baseline and candidate models;
- sensitivity/specificity, AUROC/AUPRC, calibration, positive/negative predictive value, false alerts/patient-hour and lead time;
- subgroup and missing-data evaluation;
- clinician review and clinical utility analysis.

No such implementation or performance numbers exist. No 30–45-minute early-warning claim is supported.

## 6. Clinical safety and human factors

The workflow is clinician-facing and data-entry-first, but it is not clinician-blinded or clinically validated. Automation bias remains a risk if demonstration alerts are later presented like validated alarms. The UI should continue to state that alert values and recommendation text are prototype outputs.

Key safety gaps:

- no approved role/permission or patient scope;
- stale/missing observation handling is configurable but not clinically validated;
- no clinician override/reason framework for predictive output;
- no alarm-fatigue metric or review process;
- no uncertainty display for rule or model outputs;
- no clinical downtime/paper-fallback policy;
- no multi-patient prioritization policy based on clinically approved urgency.

Qualified clinicians must remain responsible for every clinical decision. MaternaSense is not a medical device and must not be described as a validated clinical decision-support product.

## 7. Claims disposition

| Claim | Status | Evidence | Safe alternative wording |
|---|---|---|---|
| AI-powered labour monitoring | NOT_SUPPORTED | Rule engine and no ML model | "Rule-based labour-monitoring research prototype" |
| Predictive fetal distress detection | NOT_SUPPORTED | No CTG model, labels or evaluation | "No predictive fetal-distress capability is implemented" |
| 30–45-minute early warning | NOT_SUPPORTED | No horizon-specific target or temporal evaluation | "Future early-warning research requires a governed labelled study" |
| CTG interpretation | NOT_SUPPORTED | Upload/manual annotation/image quality only | "CTG image upload with manual annotation and generic quality checks" |
| Automated clinical recommendations | NOT_SUPPORTED | Alert explanations contain no approved action protocol | "Demonstration alert explanations for clinician review" |
| Offline-ready clinical operation | SUPPORTED_WITH_LIMITATIONS | Synthetic browser/sync evidence | "Offline observation capture/retry for tested synthetic workflows" |
| Secure hospital deployment | NOT_SUPPORTED | Optional shared token, no TLS/PKI/roles | "Local research prototype with unresolved hospital security decisions" |
| WHO Labour Care Guide compliance | NOT_SUPPORTED | UI/data fields, but explicit disclaimer | "Labour Care Guide-inspired UI, not WHO-compliant" |
| HMIS/ABDM integration | NOT_IMPLEMENTED | No implementation or interface evidence | "No current HMIS/ABDM/ABHA integration" |
| Clinical validation | NOT_SUPPORTED | No human-subject or clinical-evaluation evidence | "Software prototype with synthetic-data testing" |

See `STAGE49A_CHALLENGE_REQUIREMENTS_MATRIX.md` for challenge coverage details.

- AI-powered labour monitoring: **NOT_SUPPORTED** or safe alternative "rule-based research prototype".
- Predictive fetal distress: **NOT_SUPPORTED**.
- 30–45-minute early warning: **NOT_SUPPORTED**.
- CTG interpretation: **NOT_SUPPORTED**.
- Automated clinical recommendations: **NOT_SUPPORTED**.
- Offline-ready clinical operation: **SUPPORTED_WITH_LIMITATIONS** for tested synthetic browser workflows only.
- WHO Labour Care Guide compliance: **NOT_SUPPORTED**.
- Secure hospital deployment: **NOT_SUPPORTED**.
- Rule-based alerting: **SUPPORTED_WITH_LIMITATIONS**.
- Digital labour observation capture: **SUPPORTED_WITH_LIMITATIONS**.

## 8. Recommended highest-priority milestone

**Priority 1 — Clinical workflow correctness and rule traceability.** First close observation schema and alert gaps with clinical subject-matter review, formal rule references, role-neutral workflow tests and explicit absence/uncertainty handling. Only then introduce a CTG data contract and predictive research.
