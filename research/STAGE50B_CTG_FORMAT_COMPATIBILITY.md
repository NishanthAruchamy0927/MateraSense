# Stage50B — CTG Format Compatibility

## JSON contract

Supported: `maternasense-ctg-research-json/v1`

Compatibility controls:

- exact format token;
- synthetic designation;
- channel identity/count;
- finite sampling frequency;
- monotonic timestamps;
- finite or null values;
- unknown-channel rejection;
- SHA-256 of exact input bytes;
- no governed real data acceptance.

## WFDB format-16 subset

Supported with narrow validation:

- record channel count;
- positive sampling frequency;
- sample count;
- format 16;
- 16-bit little-endian signed samples;
- complete `.dat` size;
- positive gain;
- known FHR/UC identity;
- unit metadata;
- shared or separate `.dat` file names;
- monotonic reconstructed time axis.

The parser accepts standard and legacy test header layouts. It does not guess missing identity or units.

## Unsupported formats

Rejected explicitly:

- WFDB formats other than 16;
- EDF/EDF+;
- unlisted channels;
- missing channel descriptions;
- missing units;
- missing/invalid gain;
- missing sample count;
- truncated or size-inconsistent `.dat`;
- non-monotonic reconstructed time.

## CTU-UHB compatibility assessment

CTU-UHB is known to provide WFDB FHR/UC signals at 4 Hz. This establishes format plausibility only. The exact CTU-UHB header fields and `.dat` format were not inspected from an actual approved recording. Therefore actual CTU-UHB compatibility remains **FORMAT ADAPTER REQUIRED / REAL-FILE REFERENCE EXAMPLES UNAVAILABLE**.

## UCI compatibility

Not compatible with raw signal ingestion. UCI is tabular and needs a separate data-column contract, not the WFDB adapter.

## ADFECGDB compatibility

Not compatible with the FHR/UC subset. EDF/EDF+ and fetal ECG channels require a separate format adapter and no clinical interpretation should be inferred.
