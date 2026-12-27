# Phase 2 — Dataset Inventory and Feasibility

**Status:** Planning inventory only.  
**Access date:** 2026-12-08  
**No datasets downloaded or ingested.**

## 1. CTU-UHB Intrapartum Cardiotocography Database

- **Official source:** PhysioNet; https://physionet.org/content/ctu-uhb-ctgdb/1.0.0/
- **Access class:** Publicly accessible/open-access listing. Registration or approval not identified on the dataset page reviewed.
- **Modality:** Continuous FHR and uterine-contraction signals at 4 Hz plus header metadata.
- **Population:** 552 selected recordings from 9,164 collected at University Hospital Brno, Czech Republic, 2010–2012.
- **Selection:** Singleton pregnancies, >36 weeks, no known developmental defects, stage 2 ≤30 minutes, FHR availability >50% in each 30-minute window, and umbilical arterial analysis available.
- **Variables/labels:** Maternal age, parity, gravidity, delivery mode, duration, meconium, measurement type, fetal sex/birth weight, cord-blood pH/pCO₂/pO₂/base excess, Apgar, NICU/seizure/O₂ outcomes, and expert annotations listed as unavailable on the page.
- **License:** No explicit dataset license text was confirmed in the reviewed page. Governing reuse and redistribution terms require verification before use.
- **Missingness:** Substantial signal-quality/missingness concerns are intentional in downstream analysis, but no unverified missingness proportions should be reported.
- **Class imbalance:** Not verified on the inventory page; must be measured from frozen labels.
- **Representativeness:** Single hospital, selected term/singleton cohort, majority vaginal deliveries, and 46 cesarean deliveries. Poor generalizability to diverse settings, preterm pregnancies, complex cases, or low-resource systems.
- **Suitability:** Strongest current candidate for intrapartum CTG signal-quality and fetal-monitoring benchmark work. It is insufficient alone for external validation or clinical claims.

## 2. UCI Cardiotocography

- **Official source:** UCI Machine Learning Repository; https://archive.ics.uci.edu/dataset/193/cardiotocography
- **Access class:** Public download repository.
- **Modality:** Feature-engineered tabular CTG variables, not continuous FHR/UC waveforms.
- **Population:** Official metadata does not establish intrapartum status or a detailed clinical population in the reviewed page.
- **Variables/labels:** 21 predictor features and two targets; CLASS uses 10 pattern codes and NSP uses normal/suspect/pathologic categories. Three obstetricians assigned labels and a consensus was reported.
- **License:** UCI presents the record under CC BY 4.0; current terms should be confirmed before reuse.
- **Sample size:** 2,126 rows reported by UCI metadata.
- **Missingness:** UCI reports no missing values in the tabular file.
- **Class imbalance:** Not verified without extracting and measuring; do not assume proportions.
- **Representativeness:** Clinical population, gestational age, intrapartum status, and centre are not sufficiently established in the reviewed metadata.
- **Suitability:** Useful for tabular feature/pattern baselines and pipeline debugging. Not a continuous-signal intrapartum cohort or a substitute for outcome validation.

## 3. Abdominal and Direct Fetal Electrocardiogram Database (ADFECGDB)

- **Official source:** PhysioNet; https://physionet.org/content/adfecgdb/1.0.0/
- **Access class:** Public listing. No credentialing requirement verified on the project page.
- **Modality:** Abdominal fetal ECG channels plus direct fetal ECG; 1 kHz, 16-bit signals and fetal R-wave markers.
- **Population:** Five women in labour, 38–41 weeks, according to the verified project description.
- **Variables/labels:** Fetal R-wave markers and multichannel ECG signals. No CTG/UC or broad maternal/delivery outcome model is established.
- **License:** No explicit dataset license text was confirmed; verify governing terms.
- **Missingness/quality:** Not suitable for missingness or class-imbalance estimates for obstetric outcomes.
- **Representativeness:** Extremely small participant count and scalp-electrode context constrain generalization.
- **Suitability:** Adjunct for fetal ECG beat detection or signal-quality research, not CTG or clinical outcome validation.

## 4. Additional access categories

### Registration or approval

No clearly relevant intrapartum CTG dataset requiring credentialed institutional approval was verified in this limited feasibility pass.

### Institutional collaboration

No specific external obstetric dataset was verified as requiring institutional collaboration. This remains a likely route for broader external validation but requires future partner selection and governance.

### Synthetic or simulated

The project seed CTG and UI records are synthetic demonstration data. They are suitable only for UI/software testing, not clinical evidence or model performance. No verified official synthetic intrapartum outcome dataset was included here.

## 5. Initial ranking

1. **CTU-UHB:** strongest public candidate for initial intrapartum signal analysis.
2. **UCI Cardiotocography:** separate tabular benchmark only after label and population provenance are checked.
3. **ADFECGDB:** method-specific fetal-ECG adjunct, not an outcome-validation cohort.

## 6. Required owner and expert decisions

- Whether the approved objective can be answered with CTU-UHB labels and its selected population.
- Which endpoint, horizon, and comparator are clinically meaningful.
- Whether additional external cohorts are required.
- Whether the UCI tabular NSP/CLASS labels may be used as research labels and how expert adjudication should be handled.
- Data licence review and permitted derived-artifact handling.
