# Stage49A — Predictive AI Research Feasibility

## 1. Current predictive capability

**No predictive AI model is implemented or evaluated.** The current application contains:

- rule-based alert thresholds;
- image quality heuristics;
- manual CTG annotation fields;
- offline and software-reliability experiments.

These are not machine-learning prediction, fetal-distress detection or 30–45-minute early warning.

## 2. Retrospective classification versus early warning

| Category | Current evidence |
|---|---|
| Retrospective classification | UCI CTG features and CTU-UHB discussion are planned dataset candidates only; no active experiment identifies a retained clinical target |
| Early-warning prediction | No patient-level temporal label or horizon evaluation |
| Risk scoring | Configurable rule bands exist, but are not calibrated model scores |
| Clinical decision support | Not validated; no approved action or clinician oversight study |
| Diagnosis | Not attempted; no clinical label or validation |

## 3. Dataset and target feasibility

The historical dataset inventory identifies three candidates:

- **CTU-UHB Intrapartum CTG:** continuous FHR and uterine-contraction signal candidate, 552 selected recordings; outcome metadata includes cord blood and neonatal outcomes. No dataset was downloaded or ingested. License, exact permitted use and future-label construction require verification.
- **UCI Cardiotocography:** 2,126 tabular feature rows; contains expert NSP/CLASS patterns but is not established as an intrapartum temporal cohort. It is not suitable alone for 30–45-minute prediction.
- **ADFECGDB:** five women; fetal ECG method research, not a validated CTG/outcome cohort.

No repository inventory establishes a suitable real hospital cohort for external validation. The synthetic seed observations are not clinical training data.

## 4. Proposed rigorous research design

### Prediction target

Choose a clinically governed outcome before model development, for example a clearly specified intrapartum deterioration/outcome composite. It must be defined by a clinician and include label adjudication, event time and exclusion criteria.

### Prediction horizon

Use the intended 30–45-minute horizon only after data time resolution can support it. The model should be trained to produce the probability of the prespecified outcome within a fixed 30-minute or 45-minute window, not to a vague label with retrospective chart information.

### Observation window

Freeze an observation window ending at a defined prediction timestamp. Raw values, CTG features and static variables must contain no future outcome information. Use only measurements available at that timestamp.

### Label construction

Create a time-indexed outcome table with:

- patient identifier;
- prediction timestamp;
- observation-window start/end;
- outcome event time;
- censoring rules;
- missing/outcome-unknown handling;
- adjudicated label source.

### Split governance

Split by patient, never by observation row. Preserve a temporal holdout and, if possible, a hospital-level external validation cohort. Lock preprocessing and threshold selection before test evaluation.

### Temporal leakage prevention

Exclude post-prediction measurements, intervention/outcome fields and any derived result known only after the event. Check every feature for timestamp and source availability.

### Baseline models

Start with simple logistic/temporal baselines and current-rule baselines. Compare candidate models against the rule engine and a no-AI baseline. Do not claim superiority without uncertainty intervals and prespecified utility thresholds.

### Evaluation

Report sensitivity, specificity, AUROC, AUPRC, calibration slope/intercept or calibration plot, positive predictive value, negative predictive value, false alerts per patient-hour, lead time distribution and 95% confidence intervals.

Use decision-curve or net-benefit analysis only if a clinically accepted action threshold exists. Add subgroup performance by institution, gestational stage and relevant protected attributes only when sample size and governance permit.

### External validation

Hospital-level or site-level validation is required before deployment-like claims. Prospective silent-mode evaluation should precede clinician-facing use.

## 5. CTG research requirements

A 30–45-minute CTG model requires:

- fixed sampling and signal format;
- missing-data and artifact handling;
- baseline and variability definitions;
- acceleration/deceleration extraction;
- contraction association;
- image/OCR only in separate, labelled and validated data streams;
- signal-quality thresholds and exclusion policy;
- an auditable feature manifest;
- independent feature and model review.

Manual image annotation cannot substitute for raw waveform evidence.

## 6. Blocking evidence gaps

- no governed clinical cohort;
- no outcome/label adjudication protocol;
- no prediction horizon or observation window;
- no ethics or data-use approval;
- no external hospital dataset;
- no model or evaluation scripts;
- no calibration or uncertainty framework;
- no clinical review or prospective evaluation;
- no 30–45-minute lead-time evidence.

## 7. Recommended sequence

1. Define and approve a single clinical target and horizon.
2. Secure a de-identified or governed institutional cohort.
3. Construct a patient-level temporal label table.
4. Build a leakage-safe public-dataset baseline.
5. Evaluate calibration and utility, not only discrimination.
6. Reproduce on an independent hospital cohort.
7. Conduct blinded clinician review before any workflow integration.
