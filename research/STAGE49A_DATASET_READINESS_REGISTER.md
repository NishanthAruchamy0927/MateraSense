# Stage49A — Dataset Readiness Register

**Scope:** Repository documentation and inventory only. No dataset was downloaded or ingested. Protected databases and patient records were not inspected.

| Dataset | Location | Format/modality | Records/files | Labels/outcomes | Provenance | License | Consent/ethics/de-identification | Suitability | Missing metadata/leakage risk |
|---|---|---|---|---|---|---|---|---|---|
| CTU-UHB Intrapartum Cardiotocography | `documentation/historical_original_docs/phase2/DATASET_INVENTORY.md` plans it; no local data found | Continuous FHR/uterine-contraction signal, 4 Hz | 552 selected recordings in inventory; no local files verified | Cord pH, Apgar, delivery mode and other maternal/fetal outcomes documented; expert annotations listed unavailable | University Hospital Brno, Czech Republic, 2010–2012 | Not confirmed; governing terms require verification | Public research record; consent/ethics details and de-identification status not established from this repository | Strongest candidate for early signal-quality and intrapartum benchmark research; insufficient alone for external validation or 30–45-minute prediction | Exact timing, file availability, license, missingness and label construction require verification; selected cohort bias/leakage risk |
| UCI Cardiotocography | Dataset inventory only | 21-feature tabular CTG | 2,126 rows in inventory; no local file verified | CLASS and NSP pattern categories; expert consensus mentioned | UCI record; clinical population not fully documented | Inventory reports CC BY 4.0, to be confirmed | Ethics/de-identification details not established | Tabular baseline/pipeline debugging only; not a continuous intrapartum time series | Gestational/intrapartum status, center and timestamps missing; repeated row/target leakage risk only if misused temporally |
| ADFECGDB | Dataset inventory only | Abdominal/direct fetal ECG, 1 kHz | 5 women in inventory; no local files verified | Fetal R-wave markers; no CTG/UC outcome model | PhysioNet listing | No explicit license confirmed | Consent/ethics/de-identification not established | Adjunct for fetal ECG or signal-quality research only | Too small for clinical/outcome validation; no CTG or broad outcome association |
| Synthetic seed observations | `backend/seed.py`, synthetic demo database generated at runtime | Tabular application records | Verifiable only from source/seed, not as clinical dataset | Synthetic FHR/BP/dilation/contraction values and synthetic alerts | Repository-generated | Repository software provenance; no clinical data license | Synthetic and de-identification is irrelevant; explicitly non-clinical | Software/UI/test data only | Cannot support model labels, performance or clinical conclusions |
| Experiment synthetic workloads | `experiments/raw_results/`, scripts and reports | Timing, failure and offline operational data | Verifiable by experiment scripts/raw files | Software reliability labels, not clinical outcomes | Repository scripts/sandbox | No clinical license | No real patient data | Software reliability benchmark only | 1-vCPU/Linux and synthetic workload; no clinical model validity |

## Dataset inventory conclusion

No verified local clinical or external-validation dataset exists in this assessment. The repository contains planning-level public dataset references and synthetic software data. It has no documented ethics approval, governed hospital cohort or suitable 30–45-minute labelled patient-level dataset.

## Acquisition plan

### Public research datasets

- Confirm licence, reuse restrictions and provenance for CTU-UHB and UCI.
- Download only if an approved protocol and license permit it.
- Verify every file hash and metadata record against the official release.

### Institutional collaboration

- Obtain a governed obstetric dataset with timestamped CTG, labour observations and defined outcomes.
- Establish a data-use agreement and permitted derived data handling.
- Require institutional ethics approval and patient consent or legally approved waiver process.

### Governance

- Define de-identification and re-identification controls.
- Assign a dataset custodian and data steward.
- Freeze data documentation, schema and label definitions.
- Enforce patient-level split custody and prohibit outcome fields in observation windows.
- Keep an external hospital test set unseen by model developers.
- Document subgroup coverage, missingness and uncertainty.

No dataset acquisition or institutional contact was performed in Stage49A.
