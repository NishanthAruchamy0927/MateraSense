# Stage50B — CTG Signal Validation

## Moving-average semantics

Stage50A uses an odd, centered `window_samples` moving average:

- edge samples use the available side of the window;
- missing values remain `null` and are not interpolated;
- present samples are averaged from the present neighboring values only;
- raw samples remain preserved.

Limitations: short-term variability can be damped or shifted, and averaging across missing segments or discontinuities can distort short features. It is not a clinical filter or artifact removal algorithm.

## Missing segments

Missing values are detected as explicit contiguous segments with start/end time and sample count.

## Discontinuities

Discontinuity detection uses caller-specified absolute step size and does not reset the previous value on a missing sample. This means gaps do not create artificial continuity across them. The threshold is engineering-only.

## Feature conventions

- Count: finite present samples.
- Missing fraction: missing_count / total_samples.
- Mean/median/min/max: present values only.
- Variance: population variance (`statistics.pvariance`).
- RMS: root mean of squared present values.
- Discontinuities: absolute adjacent finite value differences above caller threshold.

## Numerical stability

Pydantic/JSON ingestion rejects NaN and infinity. Python statistics functions operate on finite float values. WFDB 16-bit values are decoded with gain/baseline and checked via finite parser behavior.

## Checksum reproducibility

JSON: exact decoded raw-byte SHA-256.
WFDB: SHA-256 of header plus sorted `.dat` bytes. The implementation records source inventory and checksum type.

## Processing provenance

Moving average v1 records method, version, window size, centered alignment, missing-interpolation flag and raw-preserved flag.

## Technical defects found and corrected

Stage50B identified and corrected:

- standard WFDB header gain/baseline parsing ambiguity;
- missing support for explicit standard-layout tests;
- unsupported WFDB format test coverage;
- checksum object stringability;
- discontinuity handling across missing values;
- moving-average boundary/odd-window tests;
- quality warning helper.

No real-data result or clinical feature claim was added.
