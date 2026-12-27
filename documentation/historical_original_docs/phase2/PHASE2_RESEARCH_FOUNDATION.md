# Phase 2 — Research Foundation

**Status:** Planning only; not Phase 2 implementation completion.  
**Evidence date:** 2026-12-08  
**Scope:** Research foundation and proposed protocol only. No dataset was downloaded, no protected database was accessed, and no model, clinical rule, or threshold was implemented.

## 1. Research question

MaternaSense should investigate:

> In an approved intrapartum cohort, does quality-aware integration of structured maternal observations, labour-progression measures, and fetal monitoring signals improve prespecified early-warning discrimination and calibration relative to defined unimodal and existing clinical/rule-based baselines, while controlling false-alert and missed-alert burden?

This remains a provisional research question. The master prompt does not establish a final population, care setting, exact outcome, prediction horizon, modalities, or comparator.

## 2. Proposed scope

### Target population

To be decided through Phase 2 approval: intrapartum patients receiving skilled monitoring in the intended care setting. Planning should initially consider singleton pregnancies in active labour, while documenting gestational-age, stage, referral, emergency, device, and care-level exclusions.

### Intended users

- Midwives and labour-ward nurses.
- Obstetric clinicians responsible for review and escalation.
- Shift leads and researchers conducting controlled evaluation.
- System administrators for approved research deployments only.

### Intended workflow

Structured observations and approved signal sources provide a timestamped record. Deterministic validation and future model outputs, if approved, remain separate from clinician decisions. Alerts require data-quality status, source provenance, uncertainty, and clinician review. They must not diagnose or initiate treatment.

### Primary research objective

Determine whether a prespecified multimodal early-warning approach improves discrimination and calibration for an approved clinically meaningful outcome relative to appropriate unimodal and clinical/rule-based baselines.

### Secondary objectives

- Measure false-alert and missed-event burden.
- Measure robustness to missing, stale, ambiguous, or poor-quality inputs.
- Assess calibration and uncertainty communication.
- Compare subgroups and centres if data permit.
- Assess clinician understanding and alert response in later human-factor work.
- Evaluate whether quality-aware fusion outperforms ignoring or naively imputing quality.

### Proposed prediction or warning tasks

No task is approved until Phase 2 protocol approval. Candidate tasks to evaluate later may include:

1. a short-horizon warning based on a predefined fetal or maternal adverse outcome;
2. quality-sensitive fusion of structured and continuous observations;
3. abstention or deferred review when signal quality is inadequate.

These are proposals, not established clinical requirements.

## 3. Clinical and operational boundaries

- The system is research-only until legal, ethics, privacy, clinical-governance, quality, and security approvals are documented.
- Observations, rule results, model predictions, and clinician decisions must remain distinguishable.
- No autonomous diagnosis, triage, treatment, or escalation action.
- Existing care standards and local protocols govern patient management.
- Synthetic data may support interface and software testing only.
- A public dataset is not automatically representative of the intended care setting.

## 4. Hypotheses to test

- H1: Explicit signal-quality features improve robustness and reduce unstable outputs compared with multimodal fusion without quality state.
- H2: Approved multimodal fusion may improve discrimination or calibration over maternal-only and fetal-only baselines for a predefined endpoint.
- H3: Explicit missingness and abstention behavior may reduce misleading outputs during poor-quality or incomplete monitoring.
- H4: A transparent evidence/uncertainty presentation may improve clinician interpretation in a controlled study.
- H5: Offline operation may preserve essential workflow continuity, but this requires a separately approved architecture and usability validation.

## 5. Literature support gaps

Clinical expert review is required for:

- endpoint relevance and outcome timing;
- inclusion/exclusion criteria;
- CTG and maternal observation definitions;
- label adjudication;
- acceptable false-alert/missed-alert trade-offs;
- deployment context and human escalation workflow.

See `LITERATURE_REVIEW.md` for traceable sources.

## 6. Phase 2 exit assessment

Pending evidence in the companion documents:

- [ ] Research question documented: proposed.
- [ ] Traceable literature: proposed sources require final link and citation verification.
- [ ] Candidate datasets assessed: inventory proposed.
- [ ] Endpoint and label plan: proposed, expert approval unresolved.
- [ ] Patient-level splitting and leakage prevention: proposed.
- [ ] Evaluation metrics and external validation: proposed.
- [ ] Governance and safety: proposed.
- [ ] Unresolved decisions: documented.
- [ ] No implementation or protected-data changes: confirmable from this planning-only scope.
