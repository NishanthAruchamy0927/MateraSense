# Stage59A — CTG Engineering Report

## Status

**SYNTHETIC CTG ENGINEERING BASELINE VERIFIED**

Stage59A strengthens existing deterministic JSON/WFDB engineering only. It adds no model, clinical classification, fetal-distress score, threshold, or recommendation.

## Existing capabilities retained

- MaternaSense synthetic JSON v1 ingestion.
- Conservative WFDB format-16 ingestion for FHR and UC engineering channels.
- SHA-256 checksums and explicit missing segments.
- Parameterized discontinuity detection and odd-sized moving-average preprocessing.
- Generic count, missingness, mean, median, range, population variance, population standard deviation, RMS and discontinuity features.
- Separate research-only frontend visualizer.
- Existing UI text clearly separates engineering features from clinical interpretation.

## Stage59A evidence-backed improvements

1. JSON channel identities and units are validated against the supported engineering contract:
   - FHR: `bpm` or `engineering-bpm`
   - UC: `normalized-index`
2. JSON timestamp spacing is checked against `sampling_hz`; timestamps must begin at 0 seconds and remain strictly monotonic.
3. WFDB sampling metadata and gain/baseline metadata are checked for finite values.
4. Unsupported WFDB units and identities are rejected through the same supported-unit contract.
5. WFDB source provenance now includes the header SHA-256 and per-data-file SHA-256 values.
6. Feature output is versioned as `stage59a-engineering-features-v2` and reports sample count, duration and extraction configuration.
7. Both backend and frontend reject malformed metadata, unsupported units, non-finite values and inconsistent timestamps.

## Validation evidence

- Focused backend CTG module and benchmark: **34 passed**, 0 failed.
- Existing research/platform backend regression: **19 passed**, 0 failed.
- Focused CTG frontend tests: **8 passed**, 0 failed.
- TypeScript check: passed.
- Production build: passed, with existing Zod annotation and bundle-size warnings.

Exact commands and outputs are in [test-results.txt](./stage59a_evidence/test-results.txt).

## Remaining engineering gaps

- No resampling or clinical quality filtering.
- No continuous missing-sample recovery policy based on approved acquisition requirements.
- No multi-file WFDB missing-interleave behavior beyond the narrow format-16 implementation.
- No real header/record provenance verification without governed source files.
- No parser/API upload endpoint for the engineering module; ingestion is currently isolated Python/front-end functionality.
- No clinical feature definitions, labels or model target.

## Separation boundary

CTG engineering features remain separate from patient observations, alerts and clinical rules. No source change creates a fetal-health class, prediction score or clinical action. Existing clinical thresholds were not modified.

## Challenge requirements

Rows #29 and #30 remain **Partially implemented**. Stage59A strengthens synthetic engineering evidence but does not establish raw governed clinical ingestion or clinically defined feature extraction. Rows #31–39 are not promoted.
