# Phase 2 — Evaluation Plan

**Status:** Proposed; no performance values are claimed or calculated.

## 1. Required frozen protocol

Before test-set examination, freeze:

- outcome and horizon;
- eligibility and observation windows;
- label/adjudication rules;
- missingness/quality handling;
- candidate baselines;
- primary and secondary metrics;
- operating-point policy;
- confidence-interval method;
- subgroup list;
- external-validation cohorts;
- result and threshold selection rules.

## 2. Metrics proposed

### Discrimination

- **AUROC:** overall discrimination; useful only with appropriate prevalence and calibration context.
- **AUPRC:** important for rare outcomes where false alerts and prevalence matter.
- **Sensitivity/recall:** missed-event burden.
- **Specificity:** ability to avoid negative-case alerts.
- **Precision/positive predictive value:** false-alert burden at an operating point.
- **F1:** secondary summary, sensitive to class balance and threshold; not to replace sensitivity/precision trade-off analysis.

These metrics cannot be interpreted until the endpoint, unit of analysis, prevalence, and horizon are confirmed.

### Calibration

- calibration plots;
- Brier score;
- appropriate calibration intercept/slope or grouped calibration;
- calibration by time, centre, quality, and clinically relevant subgroup if sample size permits.

Calibration analysis is required because alert probabilities must not be mistaken for certainty.

### Operational burden

- alerts per patient-hour or patient-day;
- false alerts per patient-hour;
- missed events;
- duplicate-alert count;
- time to clinician acknowledgement/resolution;
- override/abandonment rates in usability studies;
- abstention/deferred-review rate for low-quality input.

Numerical acceptable limits must not be invented. Expert/operational approval is required.

### Lead time

Where event timing permits, report lead time from prediction to label onset or confirmed outcome. Lead-time results require censoring and treatment-intervention rules.

### Subgroup and robustness analysis

Report performance and calibration by available centre, care setting, gestational age, parity, data quality, device/source, and demographic subgroups where data permit. For small subgroups, report uncertainty and avoid definitive conclusions.

### Missing and poor-quality robustness

Test sensitivity to:

- removed observations;
- low-quality signal segments;
- stale observations;
- inconsistent modalities;
- missing maternal or fetal variables;
- changes in sampling rate or device.

A quality-aware abstention result must be compared against forced prediction and simple imputation.

## 3. Baseline and ablation requirements

At minimum, compare against:

- approved existing clinical/rule-based practice or accepted monitoring practice;
- maternal-only and fetal-only approaches;
- quality-blind and quality-aware variants;
- simple reproducible statistical baselines;
- relevant published methods where reproducible.

Planned ablations include:

- remove each modality;
- remove quality features;
- remove missingness indicators;
- remove fusion;
- replace/disable calibration;
- replace/disable uncertainty/abstention.

Ablations must be predefined and not selected after test-set performance is observed.

## 4. Confidence intervals and repeated evaluation

Use patient-level or cluster-aware bootstrap or repeated split evaluation. Report confidence intervals and exact partitioning. Do not treat repeated internal folds as external validation.

## 5. Test-set and external-validation rule

- One locked held-out test set.
- No test-set tuning, threshold selection, or result-driven metric selection.
- External validation in independent institution/time/device cohort where feasible.
- No recalibration or threshold retuning on the external test set if that is not part of the preregistered protocol.

## 6. Operating-point policy

Before test-set results:

- define trade-offs among false-alert burden, missed-alert burden, patient harm, lead time, and clinician workload;
- identify allowed operating-point rules;
- specify comparison with prespecified baselines;
- prohibit post hoc selection of thresholds or metrics to improve appearance;
- require clinical approval of any threshold intended for research or later prototyping.

No numerical clinical threshold or acceptable burden is proposed here.

## 7. Model and synthetic-data reporting

Synthetic data may support software and workflow testing only. Every result must state data type and evidence classification. No synthetic or retrospective result may be presented as clinical effectiveness.
