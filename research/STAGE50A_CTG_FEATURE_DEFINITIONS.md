# Stage50A — CTG Engineering Feature Definitions

All features are mathematical summaries of provided engineering samples. They are not fetal heart-rate interpretations or clinical indicators.

| Feature | Definition | Unit | Input requirements | Missing-data behavior | Implementation |
|---|---|---|---|---|---|
| count | number of finite present samples | count | one channel | missing excluded | `extract_features` |
| missing_count | number of null samples | count | one channel | counted, not filled | `extract_features` |
| missing_fraction | missing_count / total samples | fraction | one channel | direct ratio | `extract_features` |
| mean | sum(present)/count(present) | channel unit | finite present values | missing excluded | `statistics.fmean` |
| median | middle present value | channel unit | finite present values | missing excluded | `statistics.median` |
| minimum | minimum present value | channel unit | finite present values | missing excluded | Python min |
| maximum | maximum present value | channel unit | finite present values | missing excluded | Python max |
| population variance | mean squared deviation from mean | unit² | present count can be one; variance 0 | missing excluded | `statistics.pvariance` |
| population stddev | square root population variance | channel unit | present count | missing excluded | `math.sqrt` |
| RMS | square root mean of squared present values | channel unit | finite present values | missing excluded | `statistics.fmean(v*v)` |
| discontinuity count | absolute adjacent step > explicit threshold | count | explicit threshold and time-ordered channel | missing values do not reset prior sample for explicit discontinuity detection | `detect_discontinuities` |

No baseline estimation, variability clinical band, acceleration/deceleration detection or risk score is implemented.

Scientific references are not claimed for these generic descriptive statistics. A clinical feature requires a separately reviewed definition and source.
