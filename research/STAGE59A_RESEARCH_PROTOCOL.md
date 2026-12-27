# Stage59A — Governed CTG Research Protocol Draft

## Purpose and scope

This document defines a future research protocol only. No real data may be accessed, no model may be trained and no clinical claim may be made without explicit governance approval.

## Proposed research question

**Proposed outcome:** Among prospectively defined intrapartum CTG records, can a specified window of available raw-signal features predict a predeclared neonatal or intrapartum clinical outcome before the record’s end?

The exact outcome remains **UNRESOLVED** until a clinical lead selects and approves a clinically meaningful, measurable, time-stamped endpoint.

## Prediction target

- Outcome definition: unresolved; must define exact numerator/denominator and source records.
- Index time: unresolved; must be clinically specified and available before prediction.
- Prediction horizon: unresolved; no default 30/45-minute horizon is approved.
- Observation window: unresolved; must be selected before model development.
- Event timestamp: unresolved; requires synchronized acquisition, outcome and clinical-record timestamps.
- Inclusion/exclusion: unresolved; must define gestational age, singleton/multiple, mode, data quality, intervention and availability rules.
- Censoring: unresolved; must define delivery, transfer, missingness and competing-intervention handling.

## Data and provenance requirements

Before any download or processing:

1. Authoritative licence or data-use agreement must be available.
2. Ethics/consent status must be explicitly verified.
3. De-identification and re-identification controls must be approved.
4. Derived-artifact, publication and redistribution rights must be approved.
5. Dataset version and record-level provenance must be immutable.
6. Source-file hashes and acquisition metadata must be preserved.

## Leakage prevention

The protocol must prespecify:

- Patient-level splits, preventing duplicate patients from crossing partitions.
- Institution/site-level holdout where records originate from multiple hospitals.
- Time-based holdout for prospective temporal generalization.
- An explicit feature availability cutoff at index time.
- Exclusion of delivery outcome, subsequent treatment, post-outcome measurements and later clinician interpretations.
- Removal of duplicate or repeated record windows with a patient-record linkage audit.
- A leakage review performed on every feature and preprocessing step.

Random row-level splitting is not sufficient.

## Evaluation

Future evaluation must prespecify:

- Sensitivity and specificity at clinically justified operating points.
- AUROC and AUPRC.
- Calibration curves and calibration error with confidence intervals.
- Missing-data sensitivity analyses.
- Subgroup evaluation by institution, gestational age, delivery mode and known demographic factors where governance permits.
- External validation on an independent institution/dataset, if the intended-use population requires it.
- Bootstrap or other uncertainty intervals and sample-size/power justification.
- Threshold-selection protocol frozen before test-set evaluation.

Accuracy alone is insufficient because class imbalance, treatment timing and false-alert harm may dominate aggregate accuracy.

## Clinical governance

No real-data access or model work may proceed until:

- Named clinical lead and research sponsor approve intended use and exclusions.
- Data custodian approves access and permitted processing.
- Ethics/privacy/legal review approves data, consent and derived artifacts.
- Clinical outcome definitions are approved by domain experts.
- A device/software/clinical safety review defines whether and how results may be displayed.
- Institutional review confirms that no prediction is presented as an approved alarm or recommendation.

## Exclusions

This stage does not include model training, real-record ingestion, outcomes, clinical thresholds, diagnosis, prediction scores, device integration or clinical deployment.

## Unresolved decisions

All of the following remain unresolved until governance review: endpoint, index time, horizon, observation window, inclusion/exclusion, censoring, target population, comparator, operating thresholds, subgroup plan, external-validation site and publication restrictions.
