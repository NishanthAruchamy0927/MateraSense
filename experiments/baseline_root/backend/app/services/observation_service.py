"""Observation recording shared by the REST route and the offline-sync route."""
from __future__ import annotations

from typing import List, Tuple

from sqlalchemy.orm import Session

from app.core.time_utils import ensure_utc, utc_now
from app.models.models import Alert, ClinicalEvent, Observation, Patient
from app.schemas.schemas import ObservationCreate, ValidationResult
from app.services.alert_engine import evaluate_observation_alerts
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
    db.commit()
    db.refresh(obs)
    alerts = evaluate_observation_alerts(db, patient, obs, validation)
    return obs, validation, alerts
