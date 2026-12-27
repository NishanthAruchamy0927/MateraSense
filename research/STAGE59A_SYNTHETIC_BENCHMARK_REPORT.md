# Stage59A — Synthetic Benchmark Report

## Benchmark scope

The benchmark contains deterministic, explicitly synthetic JSON and narrow WFDB format-16 fixtures. It does not contain real patient data, real CTG recordings or clinical outcome labels.

## Corpus inventory

- `valid_4hz_missing.json`: valid 4 Hz JSON, 4 samples, FHR missing at 0.5 s.
- `invalid_unit.json`: malformed engineering unit rejected.
- `missing_metadata.json`: missing channel name rejected.
- `corrupted.json`: truncated JSON rejected.
- `wfdb_valid/synthetic.hea`: 4 Hz, 2-channel format-16 header.
- `wfdb_valid/synthetic.dat`: 4 interleaved FHR/UC samples.
- `wfdb_valid/truncated.dat`: truncated 16-bit data rejected.

The fixtures are under [synthetic_benchmark/fixtures](./stage59a_evidence/synthetic_benchmark/fixtures/), with SHA-256 inventory in [manifest.sha256](./stage59a_evidence/synthetic_benchmark/manifest.sha256).

## Known-answer features

For `valid_4hz_missing.json`:

- Sample count: 4
- Sampling: 4 Hz
- Duration: 0.75 s
- FHR present count: 3
- FHR missing count: 1
- FHR missing fraction: 0.25
- FHR mean: 142.66666666666666
- FHR median: 142.0
- FHR population variance: 6.222222222222222
- FHR minimum: 140.0
- FHR maximum: 146.0
- FHR discontinuity count at 3-engineering-unit threshold: 1

The benchmark version is `stage59a-engineering-features-v2`. Repeated extraction produces byte-equivalent Python dictionary values in the test environment.

## Coverage

The corpus and tests cover valid JSON, supported WFDB, missing samples, discontinuities, invalid units, missing metadata, malformed JSON, non-finite metadata, timestamp inconsistency, unsupported formats, truncated data and source-file hashes.

Not covered:

- Multi-day discontinuity patterns from real acquisition hardware.
- Real channel naming variations.
- EDF/EDF+, ECG-derived fetal signals or printed CTG processing.
- Clinical quality, accuracy, annotation agreement or outcome labels.
- Large-signal loss, power interruption or resampling requirements.

## Determinism verification

All fixture hashes were independently re-read and compared to the manifest. Mismatch count: **0**. The verification result is in [fixture-hash-verification.txt](./stage59a_evidence/fixture-hash-verification.txt).

## Limitations

Synthetic known answers prove software behavior only. They cannot demonstrate clinical validity, predictive performance or compatibility with every real CTG acquisition system.
