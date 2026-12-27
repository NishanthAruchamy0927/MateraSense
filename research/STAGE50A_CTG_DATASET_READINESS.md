# Stage50A — CTG Dataset Readiness

**Status:** `CTG PIPELINE IMPLEMENTED WITH DATASET OR VALIDATION LIMITATIONS`  
**Scope:** Candidate dataset review and synthetic engineering input. No data was downloaded or ingested.

## Candidate 1 — CTU-UHB Intrapartum Cardiotocography Database

- **Official name:** Open access intrapartum CTG database / CTU-UHB CTGDB.
- **Publisher/source:** Czech Technical University and University Hospital Brno; PhysioNet, https://physionet.org/content/ctu-uhb-ctgdb/1.0.0/
- **Access:** Public/open listing; access method and registration requirements should be confirmed directly before download.
- **License/permitted use:** No explicit license text was verified from the repository or directly accessible dataset license endpoint. The page says freely available to the worldwide research community, but that wording is not a substitute for a legal license. **Research use is blocked until the exact licence, redistribution, derived-artifact and commercial-use terms are approved.**
- **Format:** WFDB `.hea/.dat` and text metadata; individual CTG recordings contain FHR and UC signals.
- **Channels:** Fetal heart rate and uterine contraction signal.
- **Sampling:** Official page: 4 Hz.
- **Annotations:** Expert FIGO-based gold-standard evaluation is referenced but explicitly says not yet available in this release.
- **Identifiers:** Record-level identifiers and `.hea` metadata; no open patient-level identification workflow should be assumed.
- **Quality:** FHR availability >50% in each 30-minute window was a selection criterion. Missingness and artifact handling remain recording-specific.
- **Limitations:** Single-centre Czech cohort from 2010–2012, selected singleton pregnancies, term gestation, limited cesarean count, 552 recordings. It is not a representative external-validation cohort.
- **Legal status:** **NOT VERIFIED**; no download or ingestion was performed.

## Candidate 2 — UCI Cardiotocography

- **Official name:** Cardiotocography.
- **Publisher/source:** UCI Machine Learning Repository, https://archive.ics.uci.edu/dataset/193/cardiotocography
- **Access:** Public listing; exact download and reuse terms require verification.
- **License/permitted use:** Prior repository inventory reports CC BY 4.0, but Stage50A did not independently confirm licence text. **No reuse until terms are verified.**
- **Format:** 21-feature tabular data, not continuous FHR/UC waveforms.
- **Channels:** Engineered CTG features rather than raw time series.
- **Sampling:** Not applicable; no continuous sampling metadata.
- **Annotations/labels:** CLASS and NSP expert-pattern categories.
- **Limitations:** Clinical population, intrapartum status and centre are insufficiently established for the prompt's 30–45-minute outcome task.
- **Legal status:** **NOT VERIFIED**; unsuitable for genuine raw-signal ingestion regardless of licence.

## Candidate 3 — Abdominal and Direct Fetal Electrocardiogram Database

- **Official name:** Abdominal and Direct Fetal Electrocardiogram Database.
- **Publisher/source:** PhysioNet, https://physionet.org/content/adfecgdb/1.0.0/
- **Access:** Open listing; source describes consent and EDF/EDF+ signals.
- **License/permitted use:** No explicit license text was verified; exact reuse terms require confirmation.
- **Format:** EDF/EDF+; abdominal and direct fetal ECG.
- **Channels:** Four abdominal differential signals plus direct fetal ECG/reference information.
- **Sampling:** 1 kHz, 16-bit resolution, bandwidth 1–150 Hz.
- **Annotations:** Direct R-wave/reference markers verified by cardiologists.
- **Limitations:** Five women; fetal ECG method-specific; no uterine-activity and broad outcome cohort needed for CTG outcome research.
- **Legal status:** **NOT VERIFIED** for this project's reuse.

## Supported Stage50A input contract

Stage50A implements and tests a separate JSON contract and a minimal WFDB format-16 reader:

- JSON: `maternasense-ctg-research-json/v1`, explicit `synthetic: true` requirement.
- WFDB: format 16, matching `.dat/.hea` metadata, 16-bit little-endian samples, named FHR/UC channels, positive gain and complete file sizes.

No public or institutional data was downloaded. A real governed CTG dataset can only be used after a separate legal/data-governance decision and a change from the synthetic-only ingest boundary.
