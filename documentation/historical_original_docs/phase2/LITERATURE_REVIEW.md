# Phase 2 — Literature Review

**Access date:** 2026-12-08  
**Status:** Traceable planning evidence. Not a systematic review and not evidence that MaternaSense is clinically effective.

## 1. WHO Labour Care Guide and intrapartum care

### WHO. _WHO labour care guide: user's manual_ (2021)
- **Organization:** World Health Organization.
- **Stable URL:** https://www.who.int/publications/i/item/9789240017566
- **Objective:** Implementation and use of the Labour Care Guide by skilled health personnel.
- **Population:** No study population; implementation guidance.
- **Methodology:** Clinical guideline/implementation manual, not a device trial.
- **Main findings:** The guide supports evidence-based, respectful, woman-centred care; it organizes labour observations and actions.
- **Limitations:** It does not validate an AI alert system or clinical thresholds.
- **MaternaSense relevance:** Use as a workflow and evidence-organization anchor, not as authority for autonomous alerts.

### WHO. _WHO recommendations: intrapartum care for a positive childbirth experience_ (2018)
- **Organization:** World Health Organization.
- **Stable URL:** https://www.who.int/publications/i/item/9789241550215
- **Objective:** Global intrapartum-care recommendations.
- **Population:** Policy-makers, managers, health professionals, and women receiving intrapartum care.
- **Methodology:** Evidence-based guideline process.
- **Limitations:** Global recommendations require local adaptation and do not validate MaternaSense.
- **MaternaSense relevance:** Defines the broader clinical-care context and human oversight requirements.

### WHO. _WHO guideline: recommendations on digital interventions for health system strengthening_ (2019)
- **Organization:** World Health Organization.
- **Stable URL:** https://www.who.int/publications/i/item/9789241550505
- **Objective:** Assess digital health interventions.
- **Methodology:** Evidence and guideline framework covering benefits, harms, acceptability, feasibility, resource use, and equity.
- **Limitations:** Broad guidance, not an offline-first architecture standard or obstetric validation.
- **MaternaSense relevance:** Reinforces implementation, acceptability, equity, and harms review.

## 2. CTG interpretation and signal quality

### Ayres-de-Campos D, Spong CY, Chandraharan E; FIGO Intrapartum Fetal Monitoring Expert Consensus Panel. (2015)
- **Title:** FIGO consensus guidelines on intrapartum fetal monitoring: Cardiotocography.
- **Journal:** International Journal of Gynecology & Obstetrics.
- **DOI:** https://doi.org/10.1016/j.ijgo.2015.06.020
- **Method:** Practice guideline/consensus.
- **Main evidence/status:** Authoritative clinical interpretation context.
- **Limitations:** Consensus guidance is not evidence of AI effectiveness and may require local adoption and expert review.
- **MaternaSense relevance:** Relevant to CTG interpretation concepts; no threshold should be encoded without clinical review.

### Chudáček V, Spilka J, Burša M, Janků P, Hruban L, Huptych M, Lhotská L. (2014)
- **Title:** Open access intrapartum CTG database.
- **Journal:** BMC Pregnancy and Childbirth 14:16.
- **DOI:** https://doi.org/10.1186/1471-2393-14-16
- **Stable dataset URL:** https://physionet.org/content/ctu-uhb-ctgdb/1.0.0/
- **Population:** 552 selected intrapartum CTG recordings from 9,164 collected at one Czech hospital, 2010–2012.
- **Method:** Public continuous FHR and uterine-contraction signal database.
- **Findings:** Provides FHR/UC signals and fetal/delivery/cord-blood outcomes.
- **Limitations:** Selected singleton/term-like cohort, one centre, explicit signal-quality inclusion, limited vaginal/cesarean representation, and expert gold-standard CTG labels were unavailable on the record.
- **MaternaSense relevance:** Initial signal-quality, feature, and outcome research candidate; not sufficient for external validation or clinical claims.

## 3. Maternal early-warning and labour-floor alerting

### Blumenthal EA et al. (2019)
- **Title:** A Validation Study of Maternal Early Warning Systems: A Retrospective Cohort Study.
- **Journal:** American Journal of Perinatology.
- **DOI:** https://doi.org/10.1055/s-0039-1681097
- **Population:** 79 maternal morbidity cases and 123 controls at one US facility.
- **Method:** Retrospective comparison of MEOWS, MERC, MEWS, and MEWT.
- **Findings:** Sensitivity and specificity differed across tools; no tool had both high sensitivity and specificity in that sample.
- **Limitations:** Retrospective, single-centre, small event sample, population/outcome dependence.
- **MaternaSense relevance:** Demonstrates alert trade-offs and need for setting-specific, prespecified evaluation.

### Arnolds DE et al. (2022)
- **Title:** Comparison of early warning scores for predicting clinical deterioration and infection in obstetric patients.
- **Journal:** BMC Pregnancy and Childbirth.
- **DOI:** https://doi.org/10.1186/s12884-022-04631-0
- **Population:** 19,611 obstetric patients at one US institution from 2008–2018.
- **Method:** Retrospective comparison of obstetric/general scores and eCART.
- **Limitations:** Not restricted to intrapartum care; rare events and retrospective design.
- **MaternaSense relevance:** Supports predefining endpoints and measuring low-prevalence false-alert consequences.

### Klumpner TT et al. (2018)
- **Title:** Use of a novel electronic maternal surveillance system to generate automated alerts on the labor and delivery unit.
- **Journal:** BMC Anesthesiology.
- **DOI:** https://doi.org/10.1186/s12871-018-0540-6
- **Population:** 64 monitored beds over 91 days; subset details for 34 rooms.
- **Method:** Retrospective implementation/paging-frequency analysis.
- **Findings:** Automated paging occurred frequently; isolated vital-sign triggers were also frequent in a smaller subset.
- **Limitations:** Did not establish improved outcomes and used a specific implementation.
- **MaternaSense relevance:** Supports alert-volume and escalation review, not outcome validity or fetal-signal fusion.

## 4. Alert fatigue and decision support

### Ray CE et al. (2026)
- **Title:** Alert fatigue measurement in clinical decision support: a systematic review.
- **Journal:** Journal of the American Medical Informatics Association.
- **DOI:** https://doi.org/10.1093/jamia/ocag064
- **Method:** Systematic review of systematic reviews.
- **Findings:** Definitions and operational measures of alert fatigue vary; alert volume, overrides, and acceptance are commonly used but not universally equivalent.
- **Limitations:** Not obstetric-specific and not a trial of MaternaSense.
- **MaternaSense relevance:** Use multiple burden and response measures rather than count alone.

### U.S. FDA (2022)
- **Title:** Clinical Decision Support Software: Guidance for Industry and Food and Drug Administration Staff.
- **Organization:** U.S. Food and Drug Administration.
- **Stable URL:** https://www.fda.gov/regulatory-information/search-fda-guidance-documents/clinical-decision-support-software
- **Main point:** Certain CDS functions may remain clinician-reviewable rather than replace independent clinical reasoning.
- **Limitation:** It does not determine MaternaSense regulatory status or replace jurisdiction-specific review.
- **MaternaSense relevance:** Intended use, transparency, and independent clinician review must be planned.

## 5. Reporting and external validation

### Collins GS et al. (2024)
- **Title:** TRIPOD+AI: updated guidance for reporting clinical prediction models that use regression or machine learning.
- **Journal:** BMJ.
- **DOI:** https://doi.org/10.1136/bmj-2023-078378
- **Method:** Consensus reporting guidance.
- **MaternaSense relevance:** Requires transparent population, preprocessing, model development, validation, calibration, and limitations reporting.
- **Limitations:** Reporting guidance does not prove model validity.

## 6. Evidence-supported facts versus project hypotheses

**Source-supported:** maternal early-warning approaches trade sensitivity and specificity; low event prevalence makes false-alert burden important; CTG research must account for signal quality and cohort selection; digital systems require human factors, governance, and transparent reporting.

**Project hypotheses:** quality-aware multimodal fusion may improve discrimination or calibration; abstention during low-quality input may improve safety; offline-first continuity may help low-connectivity settings. These require approved data, evaluation, and human review.
