# Stage50A — CTG Signal Quality and Preprocessing

## Missing segments

`detect_missing_segments` merges adjacent `null` values and reports channel, start/end time and sample count. Missing values remain distinguishable from zero.

## Discontinuity detection

`detect_discontinuities` accepts an explicit `max_step` parameter and reports a time and absolute value difference. It is an engineering discontinuity detector, not a clinical artifact or alarm classifier.

## Moving-average preprocessing

`preprocess_moving_average` implements an odd-window centered moving average. It:

- skips missing values inside the calculation window;
- never interpolates a missing sample;
- preserves raw samples in `raw`;
- records method, version, window size, alignment and missing-interpolation status.

No resampling, substantial interpolation or filtering with an unverified clinical rationale is implemented.

## Quality warnings

The module represents missing segments and discontinuities explicitly. It does not fabricate signal-quality indices, clinical grades or fetal-condition interpretations.

## Known limitations

- no waveform artifact model;
- no baseline/variability algorithm;
- no acceleration/deceleration detection;
- no external filter parameter review;
- no resampling without a separate scientifically justified contract;
- no clinical validation of discontinuity thresholds.
