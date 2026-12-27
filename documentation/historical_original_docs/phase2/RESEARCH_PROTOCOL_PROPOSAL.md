# Phase 2 — Proposed Research Protocol

**Status:** Proposed decision framework. No clinical or research decision is finalized.  
**Clinical thresholds:** None specified; no threshold is to be implemented without evidence and approval.

## 1. Target population

**Proposed initial target:** patients in intrapartum skilled-care settings who meet an approved dataset or prospective cohort's monitoring, gestational-age, and outcome criteria.

**Final decision required:** exact institution/care level, gestational age, labour stage, parity, singleton/multiple gestation, intervention context, and whether emergency transfers are included.

## 2. Inclusion and exclusion criteria

### Candidate inclusion domains

- clinically or research-documented intrapartum episode;
- sufficient identifier to prevent episode/patient overlap;
- recorded maternal and fetal observations or approved CTG signal availability;
- documented outcome and observation timing;
- patient-level consent/ethics approval as applicable.

### Candidate exclusion domains

- no usable observation or signal and no independently valid label;
- confirmed post-outcome leakage;
- duplicate records or episodes that cannot be resolved;
- gestational-age or care-level categories explicitly outside the approved target;
- data with unresolved provenance or prohibited licence scope;
- records where label timing cannot be anchored to a prediction time.

The exact rule set must be frozen before analysis and must be reviewed by domain experts.

## 3. Primary endpoint

No primary endpoint is selected. Candidate endpoints require clinical expert approval and must have an exact data representation, time of onset, censoring rule, and prediction horizon.

Examples to evaluate in protocol review only:

- a predefined short-horizon adverse fetal outcome;
- a predefined maternal deterioration outcome;
- a composite outcome;
- an operational requirement such as clinician-reviewed abnormal progression.

None is approved and none implies a clinical threshold.

## 4. Secondary endpoints

- false-alert burden;
- missed-event burden;
- lead time, if the endpoint and prediction task support it;
- calibration;
- robustness to missing and poor-quality data;
- subgroup performance;
- clinician interpretation and response time;
- alert acknowledgement/resolution patterns;
- data-quality and uncertainty abstention behavior.

## 5. Prediction horizon

Candidate horizons must remain multiple explicit options until expert and data constraints are reviewed; no horizon is selected in this planning pass. Every candidate must specify prediction cutoff, outcome look-ahead, censoring, and whether interventions or post-outcutcome information are excluded.

## 6. Label definitions and adjudication

- Define each label at the clinical concept level and the data-implementation level.
- Document source field, timing, adjudication, missing/unknown handling, and censoring.
- Identify whether labels are recorded at discharge, from cord/biochemical measurements, from expert review, or from another source.
- Use independent or clinically reviewed adjudication where feasible.
- Record inter-rater agreement for expert-labelled signals or outcomes.
- Do not infer a clinical endpoint merely because a dataset has a numeric or categorical field.

## 7. Observation windows

Every modality requires:

- event time;
- receipt time;
- sample rate or observation interval;
- quality state;
- missingness;
- correction history;
- relationship to delivery or the selected outcome onset.

No feature may include post-prediction or post-outcome information.

## 8. Missing-data handling

- Describe missingness by variable, patient, time, modality, source, and outcome.
- Assess whether missingness is random or linked to quality or clinical state.
- Predefine complete-case, quality-gated, and model-supported missingness strategies.
- Test sensitivity to quality filters and imputation assumptions.
- Do not silently treat missing as normal or zero.

## 9. Baselines and comparators

Potential approved baselines:

- existing clinical/rule-based practice or accepted monitoring practice where evidence establishes the applicable comparator;
- maternal-only and fetal-only unimodal models;
- structured-rule baselines;
- quality-blind versus quality-aware variants;
- simple statistical or published methods that can be reproduced;
- no-alert/reference workflow for operational comparison where appropriate.

Exact baselines require Phase 2 approval and must be fixed before test-set examination.

## 10. Patient-level splitting

- Split by patient and all linked episodes/record identifiers.
- Prevent family/twin/hospital/device/encounter overlap across partitions.
- Fix preprocessing, feature selection, quality handling, calibration, and threshold policy on training/validation data only.
- Use a locked test set with no repeated tuning.
- Preserve split membership and hash the split manifest.

## 11. External validation

External validation should use an independent institution, geography, time period, sensor/device, or care setting where feasible. The same frozen protocol and model should be tested without tuning on the external cohort.

## 12. Leakage prevention

- prohibit post-outcome values;
- prohibit future observations in windowed features;
- prohibit preprocessing fitted on test data;
- prohibit patient/episode overlap;
- prohibit label-derived feature engineering;
- prohibit unblind split selection after test performance;
- archive all feature-code versions and audit data lineage.

## 13. Subgroup and bias analysis

Where data permit, report performance and calibration by relevant gestational age, parity, centre, care setting, data quality, device/source, and available demographic groups. Avoid unsupported causal conclusions and overinterpreting small subgroups.

## 14. Expert review gate

Clinical experts must approve:

- target population;
- endpoint and horizon;
- exclusions;
- label and adjudication;
- clinical relevance of metrics;
- false-alert/missed-alert trade-offs;
- alert presentation and escalation; and
- whether and when any threshold is suitable for research use.

No clinical threshold is proposed by this planning document.
