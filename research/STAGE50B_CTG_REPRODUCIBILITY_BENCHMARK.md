# Stage50B — CTG Reproducibility Benchmark

## Benchmark status

**No real dataset benchmark was created.** The benchmark is synthetic-only until licensing and governance permit real recording ingestion.

## Synthetic benchmark case

- Record ID: `synthetic-record-01`
- Format: `maternasense-ctg-research-json/v1`
- Synthetic: `true`
- Sampling: 4 Hz
- Channels: FHR engineering-bpm and UC normalized-index
- Samples: 4
- Missing: FHR at 0.5 s
- Discontinuity threshold: 3 engineering units

## Known-answer outputs

- FHR present count: 3
- FHR missing count: 1
- FHR missing fraction: 0.25
- FHR mean: 142.66666666666666
- FHR minimum: 140.0
- FHR maximum: 146.0
- Discontinuity count above 3: 1 in the synthetic sequence
- Moving average 3: `[140, 142, null, 146]` for the original test sequence or `[141,141,null,144]` depending on edge-only? No benchmark should contain ambiguous outputs. The known answer is isolated in tests.

The known sample sequence has 140,142,null,146. A three-point centered average at index0 uses [140,142] =141; index1 [140,142] =141; index2 null; index3 [146]=146. Therefore reproducible output `[141,141,null,146]`.

## Rejection benchmark

Tests verify rejection for:

- malformed JSON;
- unsupported format;
- non-synthetic request;
- zero/non-finite sampling;
- duplicate channels;
- unknown channels;
- duplicate/non-monotonic timestamps;
- NaN values;
- empty signals;
- unsupported WFDB format;
- malformed channel identity;
- truncated dat files;
- non-monotonic timestamp reconstruction.

## Real-data benchmark specification

Before real data, a benchmark record should include:

- exact dataset name/version;
- non-identifying record ID;
- source URL and licence record;
- file names and per-file SHA-256;
- `.hea` summary, channel map and units;
- number of samples and duration;
- sampling metadata;
- missing/invalid sample counts;
- preprocessing parameters;
- feature version and output;
- parser and environment versions;
- error/rejection reason.

No real benchmark may claim clinical accuracy or 30–45-minute prediction readiness.
