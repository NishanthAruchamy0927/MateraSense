# Research functionality and maturity

| Capability | Status | Clinically validated |
|---|---|---|
| Structured observation entry, validation, timeline | **Implemented** | No |
| Alert lifecycle (acknowledge, resolve, escalate-simulated, history) | **Implemented** | No |
| Rule-based demonstration alerts | **Demonstration** (editable demo thresholds) | No |
| Research assessment: data completeness, trend descriptors, rule trace | **Experimental** | No |
| Image-file quality checks for CTG uploads | **Implemented** (generic engineering heuristics) | No |
| Automated CTG digitisation / interpretation | **Not implemented** | - |
| Trained early-warning / ML model | **Not implemented** (no approved data or labels) | - |

The same table is served live by `GET /api/v1/system/info` and rendered in *Settings*.

## Research assessment (`GET /api/v1/patients/{id}/research-assessment?window_hours=6`)
Deterministic and fully inspectable. For one patient over a window it returns:
* **Data completeness** - recorded vs expected observations (expected = window / configured demo interval), every gap longer than the interval, and per-parameter missing counts. Missing data is never treated as normal.
* **Trend descriptors** - first/last/min/max and least-squares slope per hour for each parameter with at least 3 values. No direction is interpreted.
* **Rule trace** - every comparison the demonstration alert engine makes on the latest observation, with the configuration key and threshold, and whether it was crossed.
* **Model block** - `trained: false`, `validated: false`, no training data, threshold source = editable demonstration configuration.

It returns **no score, probability, prediction, diagnosis or recommendation** (asserted in tests).

## Why there is no trained model
No approved dataset, labels or clinical protocol exist in the project; `docs/phase2/` documents the planning, dataset inventory and governance work needed first. Training on synthetic seed data would only reproduce the rules that generated it and must not be presented as validation. The research pipeline needed to proceed (transparent logging of inputs, thresholds and rule traces) is in place; model training is blocked on data and approvals, not on code.

## Image quality checks (not CTG quality)
Resolution, contrast, blank/uniform detection and exposure of the uploaded *image file*, with the thresholds shown beside each result. Explicitly not a CTG signal-quality index.
