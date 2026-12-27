# Stage50B — CTG Dataset Qualification

**Project:** MaternaSense AI Research Prototype  
**Scope:** Dataset qualification and synthetic end-to-end pipeline validation. No real data downloaded or ingested.  
**Final status:** `CTG PIPELINE VERIFIED WITH SYNTHETIC DATA ONLY — DATASET ACCESS BLOCKED`

## 1. Candidates

### CTU-UHB Intrapartum Cardiotocography Database

- Official page: https://physionet.org/content/ctu-uhb-ctgdb/1.0.0/
- Publication: Chudáček et al., Open access intrapartum CTG database, BMC Pregnancy and Childbirth 2014, 14:16.
- Format: WFDB `.hea/.dat` with FHR and uterine contraction channels.
- Sampling: 4 Hz in the official description.
- Population: 552 selected recordings from 9164 collected at UHB, 2010–2012. Singleton, gestational age >36 weeks, stage-2 duration ≤30 minutes and FHR availability >50% in each 30-minute window in the selection criteria.
- Outcomes: umbilical cord pH/pCO2/pO2/base excess, Apgar and neonatal evaluation metadata are described. Gold-standard expert annotations are stated unavailable in the release.
- Patient/study identifiers: record-level identifiers only in the repository view; no independent patient-level external split was verified.
- Limitations: single Czech centre, selected term/singleton population, 46 cesarean deliveries, limited external diversity and no available expert annotations.
- Signal suitability: **Strongest candidate for an engineering WFDB compatibility and quality benchmark**, subject to licence review.
- Legal use: **BLOCKED — licence/redistribution/derived-use terms not independently verified**.

### UCI Cardiotocography

- Official page: https://archive.ics.uci.edu/dataset/193/cardiotocography
- Format: tabular feature-engineered records, not continuous FHR/UC waveforms.
- Record count: 2,126 rows in prior verified repository metadata.
- Labels: CLASS and NSP categories, with expert consensus described.
- Limitations: no continuous timestamps/sampling metadata, incomplete clinical population provenance, no established intrapartum longitudinal cohort.
- Signal suitability: **NOT SUITABLE** for the Stage50A raw WFDB/CTG format pipeline.
- Legal use: **BLOCKED — exact licence/reuse terms not independently verified**.

### ADFECGDB

- Official page: https://physionet.org/content/adfecgdb/1.0.0/
- Format: EDF/EDF+ with four abdominal fetal-ECG channels and direct fetal ECG, 1 kHz, 16-bit.
- Record count: 5 women; 38–41 weeks gestation in the description.
- Annotation: verified direct R-wave markers.
- Limitations: method-specific fetal ECG, no uterine-activity channel and too small for clinical outcome/external validation.
- Legal use: **BLOCKED — exact licence/reuse terms not independently verified**.

## 2. Qualification decision

No candidate is currently qualified for real-data ingestion by this project because no official licence/data-use agreement could be verified and no data was downloaded. CTU-UHB remains the leading format candidate only; UCI is not a raw signal candidate; ADFECGDB is a fetal-ECG adapter candidate, not CTG/UC outcome data.

## 3. Required human/governance review

Before data download:

1. Confirm exact licence and redistribution terms.
2. Confirm academic/commercial use permission.
3. Confirm data-use agreement and attribution requirements.
4. Confirm ethics, consent and permitted de-identification handling.
5. Confirm whether model/derived artifacts may be published or redistributed.
6. Choose a legal CTU-UHB, institutional or other governed acquisition path.

No access restriction was bypassed.
