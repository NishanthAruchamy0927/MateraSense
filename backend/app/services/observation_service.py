"""Observation recording shared by the REST route and the offline-sync route."""
from __future__ import annotations

from typing import List, Tuple

from sqlalchemy.orm import Session
from app.core.unit_of_work import atomic, commit_or_flush

from app.core.time_utils import ensure_utc, utc_now
from app.models.models import Alert, ClinicalEvent, Observation, Patient
from app.schemas.schemas import ObservationCorrectionCreate, ObservationCreate, ValidationResult
from app.services.alert_engine import evaluate_observation_alerts
from app.services.config_service import current_config_version
from app.services.validation_service import validate_observation


class ObservationRejected(Exception):
    """Validation failed (hard error) or warnings need explicit confirmation."""

    def __init__(self, message: str, validation: ValidationResult):
        super().__init__(message)
        self.message = message
        self.validation = validation


def record_observation(
    db: Session, patient: Patient, payload: ObservationCreate
) -> Tuple[Observation, ValidationResult, List[Alert]]:
    validation = validate_observation(db, patient, payload, is_correction=False)
    if not validation.is_valid:
        raise ObservationRejected("Observation rejected by clinical data validation service.", validation)
    if validation.warnings and not payload.allow_warnings:
        raise ObservationRejected(
            "Observation triggered data-quality warnings requiring confirmation.", validation
        )

    # One transaction for observation + event + generated alerts (all-or-nothing).
    with atomic(db):
        recorded_at = ensure_utc(payload.recorded_at) or utc_now()
        obs = Observation(
            patient_id=patient.id,
            recorded_at=recorded_at,
            fetal_heart_rate=payload.fetal_heart_rate,
            maternal_pulse=payload.maternal_pulse,
            systolic_bp=payload.systolic_bp,
            diastolic_bp=payload.diastolic_bp,
            temperature_c=payload.temperature_c,
            contractions_per_10min=payload.contractions_per_10min,
            contraction_duration_sec=payload.contraction_duration_sec,
            cervical_dilation_cm=payload.cervical_dilation_cm,
            amniotic_fluid=payload.amniotic_fluid,
            maternal_symptoms=payload.maternal_symptoms,
            clinician_notes=payload.clinician_notes,
            config_version=current_config_version(db),
            data_quality_status=validation.status,
            validation_warnings=[w.model_dump() for w in validation.warnings],
            is_correction=False,
            recorded_by=payload.recorded_by,
            is_synthetic=True,
        )
        db.add(obs)
        db.flush()
        db.add(
            ClinicalEvent(
                patient_id=patient.id,
                event_type="observation",
                summary=(
                    f"Observation recorded (FHR: {obs.fetal_heart_rate or '-'} bpm, "
                    f"Pulse: {obs.maternal_pulse or '-'} bpm, "
                    f"BP: {obs.systolic_bp or '-'}/{obs.diastolic_bp or '-'} mmHg)"
                ),
                details={"observation_id": obs.id, "data_quality_status": obs.data_quality_status},
                actor=obs.recorded_by,
                occurred_at=recorded_at,
                is_synthetic=True,
            )
        )
        commit_or_flush(db)
        db.refresh(obs)
        alerts = evaluate_observation_alerts(db, patient, obs, validation)
        return obs, validation, alerts


def record_correction(
    db: Session,
    patient: Patient,
    original: Observation,
    payload: ObservationCorrectionCreate,
) -> Tuple[Observation, ValidationResult, List[Alert]]:
    validation = validate_observation(db, patient, payload, is_correction=True)
    if not validation.is_valid:
        raise ObservationRejected("Corrected observation rejected by data-quality validation.", validation)
    if validation.warnings and not payload.allow_warnings:
        raise ObservationRejected(
            "Correction has data-quality warnings requiring explicit confirmation.", validation
        )

    with atomic(db):
        recorded_at = ensure_utc(payload.recorded_at) or ensure_utc(original.recorded_at) or utc_now()
        corrected = Observation(
            patient_id=patient.id,
            recorded_at=recorded_at,
            fetal_heart_rate=payload.fetal_heart_rate,
            maternal_pulse=payload.maternal_pulse,
            systolic_bp=payload.systolic_bp,
            diastolic_bp=payload.diastolic_bp,
            temperature_c=payload.temperature_c,
            contractions_per_10min=payload.contractions_per_10min,
            contraction_duration_sec=payload.contraction_duration_sec,
            cervical_dilation_cm=payload.cervical_dilation_cm,
            amniotic_fluid=payload.amniotic_fluid,
            maternal_symptoms=payload.maternal_symptoms,
            clinician_notes=payload.clinician_notes,
            config_version=current_config_version(db),
            data_quality_status="corrected" if not validation.warnings else "warning",
            validation_warnings=[warning.model_dump() for warning in validation.warnings],
            is_correction=True,
            corrects_observation_id=original.id,
            correction_reason=payload.correction_reason,
            recorded_by=payload.recorded_by,
            is_synthetic=True,
        )
        db.add(corrected)
        db.flush()
        db.add(
            ClinicalEvent(
                patient_id=patient.id,
                event_type="observation_correction",
                summary=f"Observation corrected by {payload.recorded_by}: {payload.correction_reason}",
                details={
                    "original_observation_id": original.id,
                    "corrected_observation_id": corrected.id,
                    "reason": payload.correction_reason,
                },
                actor=payload.recorded_by,
                occurred_at=utc_now(),
                is_synthetic=True,
            )
        )
        alerts = evaluate_observation_alerts(db, patient, corrected, validation)
        commit_or_flush(db)
        db.refresh(corrected)
        return corrected, validation, alerts
