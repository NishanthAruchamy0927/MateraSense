# Phase 2 — Open Decisions Requiring Approval

**Status:** Decision queue. No item below is resolved by this planning package.

## Clinical decisions

1. Target population and intended care setting.
2. Exact target population age/gestational-age/stage criteria.
3. Inclusion and exclusion criteria.
4. Primary endpoint and exact outcome definition.
5. Secondary endpoints and prioritization.
6. Prediction horizon, if predictive modelling is approved.
7. Observation windows and allowable data-lag.
8. Label source and adjudication process.
9. Use of cord-blood, Apgar, NICU, or clinician-annotated CTG fields as research labels.
10. Missing-data and quality-gating policy.
11. Alert-burden and missed-event trade-offs.
12. Applicable clinical/rule-based comparators.
13. Whether a maternal-only, fetal-only, or multimodal research model is in scope.

## Dataset decisions

14. Which dataset(s) may be used and whether licences permit intended use.
15. Whether CTU-UHB is approved for initial signal research.
16. Whether UCI Cardiotocography is restricted to tabular baseline/pipeline use.
17. Whether ADFECGDB is needed for method-specific fetal ECG research.
18. Whether an external or institutional cohort is required before Phase 5.
19. Whether real patient data may be used outside CTU-UHB/UCI public terms.

## Research governance decisions

20. Ethics/IRB or equivalent review basis.
21. Consent/waiver and withdrawal/deletion approach.
22. Data retention, export, and access-control policy.
23. Data custodianship and institutional responsibilities.
24. Publication, derived-model, and data redistribution permissions.
25. External validation partner availability.

## Engineering and operational decisions

26. Offline architecture only after deployment model, storage, synchronization, conflict, and browser/device matrix approval.
27. Identity and authorization requirements.
28. Audit-log and backup requirements.
29. Whether predictive modelling is included or explicitly excluded.
30. Whether agentic clinical assistance is in scope and, if yes, what bounded permissions are approved.

## Incident and baseline decisions

31. Final disposition of the incident-affected project database.
32. Whether to treat any records in the preservation backup as research evidence (the default is no).
33. Whether and how to reconcile the 8-pass/13-named-test evidence discrepancy.

## Phase 2 approval gate

No Phase 3 or Phase 5 work should begin until the approved protocol is documented and owner/clinical/research reviewers confirm:

- target population;
- endpoint and horizon;
- label/adjudication;
- inclusion/exclusion;
- baselines;
- splitting and leakage prevention;
- external-validation strategy;
- evaluation and operating-point policy.
