from datetime import datetime, timedelta
from typing import Any, Dict, List
from sqlalchemy.orm import Session

from app.core.time_utils import ensure_utc, utc_isoformat, utc_now
from app.models.models import Observation, Patient
from app.schemas.schemas import ObservationCreate, ValidationIssue, ValidationResult
from app.services.config_service import get_clinical_config


def validate_observation(
    db: Session,
    patient: Patient,
    payload: ObservationCreate,
    is_correction: bool = False,
) -> ValidationResult:
    """
    Reusable validation service for maternal & fetal observations.
    - Rejects physically impossible values & invalid timestamps
    - Detects missing core observations
    - Detects suspicious maternal/fetal value confusion
    - Identifies duplicate entries & stale observations
    - Never silently modifies invalid clinical data
    """
    cfg = get_clinical_config(db)["validation"]
    errors: List[ValidationIssue] = []
    warnings: List[ValidationIssue] = []

    now = utc_now()
    recorded_at = ensure_utc(payload.recorded_at) or now
    admission_time = ensure_utc(patient.admission_time)

    # 1. Timestamp validation
    max_future = now + timedelta(minutes=int(cfg["max_future_minutes"]))
    if recorded_at > max_future:
        errors.append(
            ValidationIssue(
                field="recorded_at",
                code="FUTURE_TIMESTAMP",
                reason=f"Observation timestamp ({utc_isoformat(recorded_at)}) is more than {cfg['max_future_minutes']} minutes in the future.",
                suggested_correction=f"Set timestamp to current time ({now.strftime('%Y-%m-%d %H:%M UTC')}) or earlier.",
            )
        )

    if admission_time and recorded_at < (admission_time - timedelta(minutes=5)):
        errors.append(
            ValidationIssue(
                field="recorded_at",
                code="BEFORE_ADMISSION",
                reason="Observation timestamp precedes patient admission time.",
                suggested_correction=f"Verify timestamp is on or after admission ({admission_time.strftime('%Y-%m-%d %H:%M UTC')}).",
            )
        )

    # 2. Physically impossible range checks
    fhr = payload.fetal_heart_rate
    if fhr is not None and (fhr < cfg["fhr_min_bpm"] or fhr > cfg["fhr_max_bpm"]):
        errors.append(
            ValidationIssue(
                field="fetal_heart_rate",
                code="IMPOSSIBLE_FHR",
                reason=f"Fetal heart rate {fhr} bpm is outside physically plausible bounds ({cfg['fhr_min_bpm']}–{cfg['fhr_max_bpm']} bpm).",
                suggested_correction="Re-measure fetal heart rate and enter a value within 40–240 bpm.",
            )
        )

    pulse = payload.maternal_pulse
    if pulse is not None and (pulse < cfg["pulse_min_bpm"] or pulse > cfg["pulse_max_bpm"]):
        errors.append(
            ValidationIssue(
                field="maternal_pulse",
                code="IMPOSSIBLE_PULSE",
                reason=f"Maternal pulse {pulse} bpm is outside physically plausible bounds ({cfg['pulse_min_bpm']}–{cfg['pulse_max_bpm']} bpm).",
                suggested_correction="Re-check maternal pulse oximeter or radial pulse.",
            )
        )

    sbp = payload.systolic_bp
    if sbp is not None and (sbp < cfg["sbp_min_mmhg"] or sbp > cfg["sbp_max_mmhg"]):
        errors.append(
            ValidationIssue(
                field="systolic_bp",
                code="IMPOSSIBLE_SBP",
                reason=f"Systolic BP {sbp} mmHg is outside physically plausible bounds ({cfg['sbp_min_mmhg']}–{cfg['sbp_max_mmhg']} mmHg).",
                suggested_correction="Verify sphygmomanometer reading.",
            )
        )

    dbp = payload.diastolic_bp
    if dbp is not None and (dbp < cfg["dbp_min_mmhg"] or dbp > cfg["dbp_max_mmhg"]):
        errors.append(
            ValidationIssue(
                field="diastolic_bp",
                code="IMPOSSIBLE_DBP",
                reason=f"Diastolic BP {dbp} mmHg is outside physically plausible bounds ({cfg['dbp_min_mmhg']}–{cfg['dbp_max_mmhg']} mmHg).",
                suggested_correction="Verify diastolic blood pressure reading.",
            )
        )

    if sbp is not None and dbp is not None and dbp >= sbp:
        errors.append(
            ValidationIssue(
                field="diastolic_bp",
                code="DBP_EXCEEDS_SBP",
                reason=f"Diastolic BP ({dbp} mmHg) cannot be greater than or equal to Systolic BP ({sbp} mmHg).",
                suggested_correction="Check whether systolic and diastolic values were swapped.",
            )
        )

    if (sbp is not None and dbp is None) or (dbp is not None and sbp is None):
        errors.append(
            ValidationIssue(
                field="systolic_bp",
                code="INCOMPLETE_BP",
                reason="Both systolic and diastolic blood pressure values are required together.",
                suggested_correction="Enter both systolic and diastolic BP values.",
            )
        )

    temp = payload.temperature_c
    if temp is not None and (temp < cfg["temp_min_c"] or temp > cfg["temp_max_c"]):
        errors.append(
            ValidationIssue(
                field="temperature_c",
                code="IMPOSSIBLE_TEMPERATURE",
                reason=f"Temperature {temp} °C is outside plausible human bounds ({cfg['temp_min_c']}–{cfg['temp_max_c']} °C).",
                suggested_correction="Confirm thermometer unit (°C) and re-measure.",
            )
        )

    dilation = payload.cervical_dilation_cm
    if dilation is not None and (dilation < cfg["dilation_min_cm"] or dilation > cfg["dilation_max_cm"]):
        errors.append(
            ValidationIssue(
                field="cervical_dilation_cm",
                code="IMPOSSIBLE_DILATION",
                reason=f"Cervical dilation {dilation} cm must be between {cfg['dilation_min_cm']} and {cfg['dilation_max_cm']} cm.",
                suggested_correction="Enter cervical dilation between 0 and 10 cm.",
            )
        )

    contractions = payload.contractions_per_10min
    if contractions is not None and (contractions < cfg["contractions_min"] or contractions > cfg["contractions_max"]):
        errors.append(
            ValidationIssue(
                field="contractions_per_10min",
                code="IMPOSSIBLE_CONTRACTIONS",
                reason=f"Contractions count ({contractions}/10 min) is outside bounds ({cfg['contractions_min']}–{cfg['contractions_max']}).",
                suggested_correction="Count contractions over a 10-minute window (0–12).",
            )
        )

    duration = payload.contraction_duration_sec
    if duration is not None and (
        duration < cfg["contraction_duration_min_sec"] or duration > cfg["contraction_duration_max_sec"]
    ):
        errors.append(
            ValidationIssue(
                field="contraction_duration_sec",
                code="IMPOSSIBLE_CONTRACTION_DURATION",
                reason=f"Contraction duration ({duration}s) is outside plausible bounds (0–{cfg['contraction_duration_max_sec']}s).",
                suggested_correction="Measure contraction duration in seconds (typically 20–90s).",
            )
        )

    # Ensure at least one clinical measurement is present
    has_any_vital = any(
        v is not None
        for v in [
            fhr,
            pulse,
            sbp,
            dbp,
            temp,
            contractions,
            dilation,
            payload.amniotic_fluid,
        ]
    )
    if not has_any_vital:
        errors.append(
            ValidationIssue(
                field="fetal_heart_rate",
                code="EMPTY_OBSERVATION",
                reason="At least one clinical measurement must be provided.",
                suggested_correction="Record FHR, maternal vitals, contractions, or cervical dilation.",
            )
        )

    # 3. Missing key observations (warnings)
    if fhr is None and patient.labour_stage != "postpartum":
        warnings.append(
            ValidationIssue(
                field="fetal_heart_rate",
                code="MISSING_FHR",
                reason="Fetal heart rate was not recorded in this observation.",
                suggested_correction="Measure and document fetal heart rate if clinically applicable.",
            )
        )
    if pulse is None or sbp is None:
        warnings.append(
            ValidationIssue(
                field="maternal_pulse",
                code="MISSING_MATERNAL_VITALS",
                reason="Core maternal vitals (pulse or blood pressure) are incomplete.",
                suggested_correction="Complete maternal pulse and blood pressure measurements.",
            )
        )

    # 4. Suspicious maternal/fetal heart rate confusion
    if fhr is not None and pulse is not None:
        if fhr == pulse:
            warnings.append(
                ValidationIssue(
                    field="fetal_heart_rate",
                    code="POSSIBLE_MATERNAL_FETAL_CONFUSION",
                    reason=f"Fetal heart rate ({fhr} bpm) exactly equals maternal pulse ({pulse} bpm); Doppler may be picking up maternal pulse.",
                    suggested_correction="Simultaneously palpate maternal radial pulse while auscultating FHR to differentiate.",
                )
            )
        elif fhr < 100 and pulse >= 115:
            warnings.append(
                ValidationIssue(
                    field="fetal_heart_rate",
                    code="POSSIBLE_SWAPPED_HR",
                    reason=f"FHR ({fhr} bpm) is in typical adult range while maternal pulse ({pulse} bpm) is in fetal range—possible value swap.",
                    suggested_correction=f"Verify whether FHR is {pulse} bpm and maternal pulse is {fhr} bpm before saving.",
                )
            )
        elif abs(fhr - pulse) <= 5 and fhr < 110:
            warnings.append(
                ValidationIssue(
                    field="fetal_heart_rate",
                    code="SIMILAR_LOW_HR",
                    reason=f"FHR ({fhr} bpm) is within 5 bpm of maternal pulse ({pulse} bpm); verify maternal artifact.",
                    suggested_correction="Confirm distinct fetal heart rate signal.",
                )
            )

    # 5. Stale observation & Duplicate detection against recent stored observations
    stale_limit = now - timedelta(minutes=int(cfg["stale_observation_minutes"]))
    if recorded_at < stale_limit and not is_correction:
        warnings.append(
            ValidationIssue(
                field="recorded_at",
                code="STALE_OBSERVATION",
                reason=f"Observation timestamp is older than {cfg['stale_observation_minutes']} minutes (retrospective entry).",
                suggested_correction="Confirm retrospective timestamp is intentional and note reason.",
            )
        )

    if not is_correction:
        recent_obs = (
            db.query(Observation)
            .filter(Observation.patient_id == patient.id)
            .order_by(Observation.recorded_at.desc())
            .limit(5)
            .all()
        )
        dup_window = timedelta(minutes=int(cfg["duplicate_window_minutes"]))
        for prev in recent_obs:
            prev_ts = ensure_utc(prev.recorded_at)
            if prev_ts and abs((recorded_at - prev_ts).total_seconds()) <= dup_window.total_seconds():
                same_vitals = (
                    prev.fetal_heart_rate == fhr
                    and prev.maternal_pulse == pulse
                    and prev.systolic_bp == sbp
                    and prev.diastolic_bp == dbp
                    and prev.temperature_c == temp
                    and prev.contractions_per_10min == contractions
                    and prev.contraction_duration_sec == duration
                    and prev.cervical_dilation_cm == dilation
                    and prev.amniotic_fluid == payload.amniotic_fluid
                    and (prev.maternal_symptoms or []) == (payload.maternal_symptoms or [])
                    and (prev.clinician_notes or None) == (payload.clinician_notes or None)
                )
                if same_vitals:
                    errors.append(
                        ValidationIssue(
                            field="recorded_at",
                            code="DUPLICATE_OBSERVATION",
                            reason=f"Identical vitals already recorded for this patient within {cfg['duplicate_window_minutes']} minutes ({prev_ts.strftime('%H:%M UTC')}).",
                            suggested_correction="Use 'Correct Entry' if updating an existing observation, or enter newly measured values.",
                        )
                    )
                    break

    if errors:
        return ValidationResult(is_valid=False, status="rejected", errors=errors, warnings=warnings)
    if warnings:
        return ValidationResult(is_valid=True, status="warning", errors=[], warnings=warnings)
    return ValidationResult(is_valid=True, status="valid", errors=[], warnings=[])
