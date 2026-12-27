# Configuration Governance and Clinical Workflow Report (Stage 3)

**Status: IMPLEMENTED, VERIFIED** (27 backend tests, 2 frontend tests, plus existing workflow tests and a real-browser E2E).

## Configuration findings (original code)
`ClinicalConfigUpdate` accepted `Dict[str, Any]`; unknown keys were silently ignored and wrong types were persisted. **Probe on the original code** (`reports/stage3_baseline_config_probe.log`): setting `fhr_min_bpm` to the string `"abc"` was saved (HTTP 200) and every later observation entry crashed with `TypeError` (HTTP 500); an inverted FHR band was accepted.

## Implemented
* `schemas/config_schema.py`: per-key strict types (bool/str rejected; int fields reject fractions), technical sanity bounds, unknown keys/sections rejected, cross-field relations on the **merged** configuration (`min < max`; `critical_low <= urgent_low < urgent_high <= critical_high`; urgent <= critical). **These bounds are technical limits, not clinical recommendations; no threshold value is endorsed.**
* `config_versions` (append-only): version, previous version, full config, SHA-256, actor (self-declared), optional reason (3-300 chars), change kind (`update|reset`), changed fields, operation id, effective time. No-op updates create no version; reset creates a version and never deletes history. `GET /settings/history`.
* Provenance: observations and alerts carry `config_version` (0 = built-in defaults; NULL = created before versioning). Audit `settings.update` carries config version, reason flag and before/after for changed keys.
* Frontend: optional "reason" input; rejection messages show the specific errors (unit-tested helper).
* `reason` is optional (backward compatible); the audit records whether it was supplied. Making it mandatory is a policy decision for the authors.

## Research assessment (descriptive) verification
Independent hand-calculated expectations: OLS slope for regular sampling (2.0 bpm/h), irregular sampling (x = 0,1,3,5.5 h; y = 110,112,113,120 -> 30.375/17.6875 = 1.717), a 4-point case (1.1); outlier reported not filtered; <3 points flagged insufficient; coverage counts; gap sizes against configured intervals; boundary behaviour of every rule operator across 8 FHR values (hand-derived truth table); rule trace follows changed thresholds; missing values are "not evaluated".
**Defect found and fixed**: the assessment counted a corrected observation *and* its superseded original, double-counting one measurement in coverage and slopes. Superseded originals are now excluded from analysis (still stored) and `superseded_excluded` is reported.

## Workflow coverage
Patient registry/admission, observation entry/validation/correction, alert generation/acknowledge/resolve/escalate, event timeline, handover, manual CTG annotation, upload validation and research assessment are covered by the 107 original tests (unchanged), the new tests, and the real-browser E2E (47/47) that exercises registry, admission, observation, alerts, handover, offline and sync. Output categories remain separated in the UI/API: descriptive research output, demonstration alerts, experimental rules, clinical observations. No medical thresholds or recommendations were introduced.

## Limitations
Thresholds remain demonstration settings; no clinical validation; config actor is self-declared; versions are stamped only on observations/alerts created after this change (older rows are NULL).
