# Stage50A — CTG Ingestion Report

## Implemented ingestion

- `ingest_maternasense_json(raw)` validates the Stage50A synthetic JSON contract.
- `ingest_wfdb(hea_bytes, dat_files, synthetic=True)` validates a conservative WFDB format-16 subset.
- `checksum_bytes(raw)` provides SHA-256 provenance.

## JSON validation

The JSON parser rejects:

- unsupported format;
- non-synthetic data;
- missing record ID;
- invalid/zero/non-finite sampling frequency;
- missing/duplicate channels;
- unknown channel values;
- malformed values or NaN;
- non-monotonic or duplicate timestamps;
- empty sample arrays;
- malformed/truncated JSON.

## WFDB validation

The WFDB parser rejects:

- missing record/signal metadata;
- mismatched channel count;
- sampling frequency not positive;
- unsupported WFDB format;
- missing/ambiguous channel identity;
- missing units;
- non-positive gain;
- missing `.dat` files;
- truncated or size-inconsistent `.dat` files;
- non-monotonic time reconstructed from sample index/sampling frequency.

## Supported format limitation

The parser is deliberately narrow. It supports format 16 and known FHR/UC identity. It does not claim support for all WFDB formats, EDF/EDF+, annotations or CTU-specific extensions.

## Reproducible identity

For JSON input, the checksum is SHA-256 of the exact UTF-8 bytes. For WFDB input, the checksum is SHA-256 of the header plus sorted dat-file bytes. No original file is copied into a clinical record or upload directory.
