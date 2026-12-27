# Stage49B — Observation Validation Audit

## 1. Existing validation behavior

The validation service in `backend/app/services/validation_service.py` provides:

- timezone/future timestamp validation;
- admission-before-recorded timestamp validation;
- physically plausible range checks;
- systolic/diastolic pair and ordering checks;
- incomplete blood-pressure warning/error handling;
- empty-observation rejection;
- missing FHR/maternal vital warnings;
- maternal/fetal HR confusion warnings;
- stale observation warnings;
- duplicate observation rejection.

## 2. Unit handling

| Parameter | Unit | Software handling | Clinical status |
|---|---|---|---|
| Fetal heart rate | bpm | integer, 40–240 technical validation | not clinically approved |
| Maternal pulse | bpm | integer, 30–220 technical validation | not clinically approved |
| Systolic BP | mmHg | integer, 50–260 technical validation | not clinically approved |
| Diastolic BP | mmHg | integer, 25–160 technical validation | not clinically approved |
| Temperature | °C | float, 32–42.5 technical validation | not clinically approved |
| Cervical dilation | cm | float, 0–10 | no WHO-compliance claim |
| Contractions | count/10 min | integer, 0–12 | no clinical guideline claim |
| Contraction duration | seconds | integer, 0–180 | no clinical guideline claim |
| Amniotic fluid | category | discrete category | no clinical interpretation claim |

Units are fixed and displayed consistently in the UI/API. No alternate units or conversion are implemented.

## 3. Missing, stale and duplicate data

- Missing FHR in a non-postpartum episode creates a warning.
- Missing maternal pulse or BP creates a warning; both BP values together are required.
- Missing temperature and contraction fields do not automatically invalidate an observation, as long as one measurement exists.
- Stale observations generate a warning unless the entry is a correction.
- Duplicate observations within the configured window reject identical measurements.

Stage49B expanded duplicate matching to include temperature, contractions, contraction duration, amniotic fluid, maternal symptoms and clinician notes. It also preserves the original timestamp/window behavior.

## 4. Contradictory observations

Existing checks include:

- diastolic BP >= systolic BP;
- FHR exactly equal to maternal pulse;
- FHR/pulse swap-like pattern;
- close low FHR/pulse values.

These remain software warnings and do not establish a diagnosis or confirm sensor confusion.

## 5. Failure modes

- `NaN`/infinite values are rejected by Pydantic input handling for relevant floats.
- Future and pre-admission timestamps are rejected.
- Duplicate values only match recent entries and can miss near-identical values because notes or omitted fields differ.
- Stale thresholds are configurable and do not represent approved clinical timeliness.
- Missing temperature or contraction fields do not block the whole observation by design.

## 6. Tests

Focused backend tests cover:

- valid/invalid observations;
- impossible FHR, pulse, BP, temperature, dilation and contraction values;
- incomplete BP;
- future timestamp;
- stale observation;
- duplicate observation;
- duplicate matching with additional fields;
- offline rejection and warning confirmation;
- replay behavior.

## 7. Clinical approval required

Technical ranges and warning text must not be represented as WHO or national guidance without an authoritative review. The project should obtain a unit/timestamp/missing-value policy and duplicate-matching rules approved for the actual care context.
