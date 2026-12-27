# MaternaSense AI — Phase 2 Planning Report

**Status:** Planning complete as a document package; Phase 2 implementation is not authorized and Phase 2 exit is not automatically complete.  
**Scope:** Research foundation, literature, dataset inventory, protocol proposal, evaluation, governance, and open decisions.

## 1. Documents inspected

- `MASTER_DEVELOPMENT_PROMPT.md`
- `MASTER_PROMPT_CORRECTION_REPORT.md`
- `MASTER_PROMPT_FINAL_VERIFICATION_REPORT.md`
- `docs/PHASE1_AUDIT_REPORT.md`
- `docs/KNOWN_LIMITATIONS.md`
- `docs/DATABASE_INCIDENT_REVIEW.md`

## 2. Planning documents created

- `docs/phase2/PHASE2_RESEARCH_FOUNDATION.md`
- `docs/phase2/LITERATURE_REVIEW.md`
- `docs/phase2/DATASET_INVENTORY.md`
- `docs/phase2/RESEARCH_PROTOCOL_PROPOSAL.md`
- `docs/phase2/EVALUATION_PLAN.md`
- `docs/phase2/DATA_GOVERNANCE_AND_SAFETY.md`
- `docs/phase2/PHASE2_OPEN_DECISIONS.md`
- `docs/phase2/PHASE2_PLANNING_REPORT.md`

## 3. Research sources verified

Verified planning sources include:

- WHO Labour Care Guide User's Manual 2021;
- WHO intrapartum care recommendations 2018;
- WHO digital health system strengthening guideline 2019;
- FIGO intrapartum CTG consensus 2015;
- Chudáček et al. open intrapartum CTG database 2014;
- Blumenthal et al. maternal early-warning retrospective validation 2019;
- Arnolds et al. obstetric early-warning/eCART comparison 2022;
- Klumpner et al. labour-unit maternal automated alert implementation 2018;
- Ray et al. alert-fatigue systematic review 2026;
- FDA CDS software guidance 2022;
- TRIPOD+AI 2024.

All external claims should be checked against the source documents before future publication or clinical-rule work.

## 4. Dataset candidates and actual accessibility

- **CTU-UHB CTG:** publicly listed open-access PhysioNet project; strongest initial intrapartum signal candidate. Governing licence text should be confirmed before use.
- **UCI Cardiotocography:** publicly listed UCI dataset; tabular feature and label benchmark only, with uncertain clinical population metadata and no continuous waveform.
- **ADFECGDB:** publicly listed fetal ECG dataset; too small and method-specific for intrapartum outcome validation.
- No verified registration-only or institutional-collaboration candidate was identified in this planning pass.

No dataset was downloaded or ingested.

## 5. Major proposed decisions

- Keep the approved quality-aware multimodal research direction provisional.
- Use CTU-UHB for an initial public intrapartum CTG benchmark only after terms and protocol approval.
- Use UCI for tabular baseline/pipeline experiments only if population and label provenance are adequate.
- Do not define a clinical endpoint, horizon, or threshold yet.
- Require patient-level splitting and explicit leakage prevention.
- Require locked operating-point, false-alert, missed-alert, and patient-harm policy before test-set results.
- Require external validation where feasible and expert clinical review.
- Keep the project research-only until governance and real-care deployment approvals are complete.

## 6. Exit-criteria assessment

| Criterion | Status | Evidence |
|---|---|---|
| Research question documented | Partially complete | A provisional question and hypotheses are documented; population/outcome/horizon remain open. |
| Literature traceable | Partially complete | Sources and official/DOI URLs are listed; primary-text verification for some PDFs remains limited. |
| Candidate datasets assessed | Complete for planning inventory | CTU-UHB, UCI, and ADFECGDB assessed; no verified registration-only or institutional candidate found. |
| Endpoint and label definitions proposed | Proposed, not approved | Protocol alternatives and expert-review gates documented; no final endpoint exists. |
| Data splitting and leakage prevention | Proposed | Patient-level, overlap prevention, future-information, and test lock rules documented. |
| Evaluation metrics and validation | Proposed | Discrimination, calibration, alert burden, lead time, subgroups, robustness, and external validation documented. |
| Governance and safety | Proposed | Provenance, licence, privacy, ethics, audit, human oversight, and real-care boundaries documented. |
| Unresolved decisions listed | Complete | Open decisions are enumerated. |
| No implementation/protected changes | Complete | No code or protected data changes made. |

## 7. Phase 2 planning exit conclusion

**Phase 2 planning is not declared complete or approved.** The planning package provides a traceable research foundation and identifies unresolved expert/owner decisions, but the master prompt requires Phase 2 acceptance and a frozen protocol before later implementation. The final endpoint, population, horizon, dataset approval, licence, and clinical governance remain open.

## 8. Protected-data confirmation

No application code, database, original signal, backup, incident report, or other protected project file was modified. No dataset was downloaded or ingested.

## 9. Recommended next action

Obtain human/clinical review of:

1. target population and intended care setting;
2. primary endpoint and prediction horizon;
3. label/adjudication strategy;
4. candidate baselines;
5. CTU-UHB/UCI feasibility and licence approval;
6. external-validation feasibility;
7. alert-burden trade-offs;
8. offline architecture and real-care governance scope;
9. 8-pass versus 13-named-test evidence reconciliation.

Do not begin implementation or Phase 3 until the owner/clinical/research review approves the Phase 2 protocol.
