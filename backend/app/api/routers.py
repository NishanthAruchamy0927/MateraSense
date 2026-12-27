import uuid
from typing import List, Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, Request, Response, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.core.security import actor_from_request, require_access
from app.core.time_utils import ensure_utc, utc_isoformat, utc_now
from app.core.unit_of_work import atomic
from sqlalchemy.exc import IntegrityError
from app.models.models import (
    Alert,
    ClinicalEvent,
    FollowUpTask,
    Handover,
    Observation,
    Patient,
    UploadedSignal,
)
from app.schemas.schemas import (
    AlertAcknowledgeRequest,
    AlertCreate,
    AlertEscalateRequest,
    AlertOut,
    AlertResolveRequest,
    ClinicalConfigUpdate,
    ClinicalEventOut,
    DashboardResponse,
    FollowUpTaskComplete,
    FollowUpTaskCreate,
    FollowUpTaskOut,
    HandoverCompleteRequest,
    HandoverGenerateRequest,
    HandoverOut,
    HandoverReceiptRequest,
    ObservationCorrectionCreate,
    ObservationCreate,
    ObservationOut,
    ObservationSubmitResponse,
    PatientCreate,
    PatientDetailResponse,
    PatientOut,
    PatientSummaryRow,
    PatientUpdate,
    SignalManualCorrectionRequest,
    UploadedSignalOut,
    ValidationResult,
)
from app.services.alert_engine import (
    AlertStateError,
    acknowledge_alert,
    check_and_sync_overdue_alerts,
    escalate_alert,
    evaluate_observation_alerts,
    resolve_alert,
)
from app.services.clinical_rule_registry import rule_metadata
from app.services.config_service import (
    get_clinical_config,
    reset_clinical_config,
    update_clinical_config,
)
from app.services.dashboard_service import build_dashboard_data, build_patient_summary
from app.services.audit_service import minimised_diff, write_audit
from app.services.config_service import ConfigRejected, config_history, current_config_version
from app.services.handover_service import HandoverStateError, build_handover_summary, complete_handover
from app.services.observation_service import ObservationRejected, record_correction, record_observation
from app.services.signal_service import (
    UploadRejected,
    assess_image_quality,
    safe_stored_path,
    validate_upload,
)
from app.services.validation_service import validate_observation

# Every route on `router` requires the optional shared access token (when configured).
# `public_router` only exposes the health probe so connectivity checks work before sign-in.
router = APIRouter(dependencies=[Depends(require_access)])
public_router = APIRouter()


def _paginate(query, response: Response, limit: int, offset: int):
    total = query.count()
    response.headers["X-Total-Count"] = str(total)
    return query.offset(offset).limit(limit)


def _serialize_alert(alert: Alert, patient: Optional[Patient] = None) -> AlertOut:
    return AlertOut(
        id=alert.id,
        patient_id=alert.patient_id,
        patient_identifier=patient.patient_identifier if patient else None,
        bed_number=patient.bed_number if patient else None,
        observation_id=alert.observation_id,
        category=alert.category,
        severity=alert.severity,
        triggering_observation=alert.triggering_observation,
        explanation=alert.explanation,
        rule_metadata=alert.rule_metadata or rule_metadata("MANUAL-API"),
        status=alert.status,
        escalation_level=alert.escalation_level,
        acknowledged_by=alert.acknowledged_by,
        acknowledged_at=ensure_utc(alert.acknowledged_at),
        resolved_by=alert.resolved_by,
        resolved_at=ensure_utc(alert.resolved_at),
        resolution_notes=alert.resolution_notes,
        is_synthetic=alert.is_synthetic,
        created_at=ensure_utc(alert.created_at) or utc_now(),
        updated_at=ensure_utc(alert.updated_at) or utc_now(),
    )


def _serialize_follow_up_task(task: FollowUpTask) -> FollowUpTaskOut:
    patient = task.patient
    return FollowUpTaskOut(
        id=task.id,
        patient_id=task.patient_id,
        patient_identifier=patient.patient_identifier if patient else None,
        bed_number=patient.bed_number if patient else None,
        alert_id=task.alert_id,
        title=task.title,
        description=task.description,
        owner=task.owner,
        status=task.status,
        due_at=ensure_utc(task.due_at),
        source_type=task.source_type,
        source_id=task.source_id,
        completed_at=ensure_utc(task.completed_at),
        completed_by=task.completed_by,
        is_synthetic=task.is_synthetic,
        created_at=ensure_utc(task.created_at) or utc_now(),
        updated_at=ensure_utc(task.updated_at) or utc_now(),
    )


def _serialize_signal(sig: UploadedSignal) -> UploadedSignalOut:
    return UploadedSignalOut(
        id=sig.id,
        patient_id=sig.patient_id,
        original_filename=sig.original_filename,
        stored_filename=sig.stored_filename,
        content_type=sig.content_type,
        file_size_bytes=sig.file_size_bytes,
        extraction_status=sig.extraction_status,
        status_message=sig.status_message,
        signal_quality_score=sig.signal_quality_score,
        confidence_score=sig.confidence_score,
        uncertainty_note=sig.uncertainty_note,
        extracted_values=sig.extracted_values or {},
        image_url=f"{settings.API_V1_PREFIX}/signals/{sig.id}/image",
        is_synthetic=sig.is_synthetic,
        created_at=ensure_utc(sig.created_at) or utc_now(),
        updated_at=ensure_utc(sig.updated_at) or utc_now(),
    )


@public_router.get("/health", tags=["System"])
def health_check(db: Session = Depends(get_db)):
    patient_count = db.query(Patient).count()
    return {
        "status": "ok",
        "app": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "prototype_notice": "Research prototype — not for clinical decision-making.",
        "database_connected": True,
        "patient_count": patient_count,
        "timestamp": utc_isoformat(utc_now()),
    }


@router.get("/dashboard", response_model=DashboardResponse, tags=["Dashboard"])
def get_dashboard(db: Session = Depends(get_db)):
    return build_dashboard_data(db)


# ---------------- PATIENTS ----------------
@router.get("/patients", response_model=List[PatientSummaryRow], tags=["Patients"])
def list_patients(
    response: Response,
    status_filter: Optional[str] = Query(default=None, alias="status"),
    search: Optional[str] = Query(default=None, max_length=80),
    limit: int = Query(default=200, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
):
    cfg = get_clinical_config(db)["demo_alerts"]
    overdue_active = int(cfg["overdue_active_minutes"])
    overdue_latent = int(cfg["overdue_latent_minutes"])

    query = db.query(Patient)
    if status_filter in ("active", "discharged"):
        query = query.filter(Patient.status == status_filter)
    if search:
        escaped = search.strip().replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        term = f"%{escaped}%"
        query = query.filter(
            (Patient.patient_identifier.ilike(term, escape="\\"))
            | (Patient.display_label.ilike(term, escape="\\"))
            | (Patient.bed_number.ilike(term, escape="\\"))
        )

    patients = _paginate(query.order_by(Patient.bed_number.asc()), response, limit, offset).all()
    return [build_patient_summary(db, p, overdue_active, overdue_latent) for p in patients]


def _audit(db: Session, request: Request, *, actor: str, action: str, **kw):
    """Audit row inside the caller's transaction, correlated by the request's operation id."""
    return write_audit(
        db, actor=actor, action=action, operation_id=getattr(request.state, "operation_id", None),
        source="api", commit=False, **kw,
    )


_PATIENT_AUDIT_VALUES = ("labour_stage", "status", "bed_number", "gravida", "para", "gestational_age_weeks", "admission_time")
_PATIENT_AUDIT_FLAGS = ("patient_identifier", "display_label", "risk_notes")
_OBS_FIELDS = (
    "fetal_heart_rate", "maternal_pulse", "systolic_bp", "diastolic_bp", "temperature_c",
    "contractions_per_10min", "contraction_duration_sec", "cervical_dilation_cm",
    "amniotic_fluid", "maternal_symptoms", "clinician_notes",
)


@router.post("/patients", response_model=PatientOut, status_code=status.HTTP_201_CREATED, tags=["Patients"])
def create_patient(payload: PatientCreate, request: Request, db: Session = Depends(get_db)):
    existing = (
        db.query(Patient)
        .filter(Patient.patient_identifier == payload.patient_identifier)
        .first()
    )
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Patient identifier '{payload.patient_identifier}' already exists.",
        )

    patient = Patient(
        patient_identifier=payload.patient_identifier.strip(),
        display_label=payload.display_label.strip(),
        bed_number=payload.bed_number.strip(),
        admission_time=ensure_utc(payload.admission_time) or utc_now(),
        status=payload.status,
        labour_stage=payload.labour_stage,
        gravida=payload.gravida,
        para=payload.para,
        gestational_age_weeks=payload.gestational_age_weeks,
        risk_notes=payload.risk_notes,
        is_synthetic=True,
    )
    db.add(patient)
    try:
        db.flush()
    except IntegrityError:  # lost a race against a concurrent request with the same identifier
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Patient identifier '{payload.patient_identifier}' already exists.",
        )

    db.add(
        ClinicalEvent(
            patient_id=patient.id,
            event_type="admission",
            summary=f"Synthetic patient {patient.patient_identifier} admitted to Bed {patient.bed_number} ({patient.labour_stage.replace('_', ' ')})",
            details={"bed_number": patient.bed_number, "labour_stage": patient.labour_stage},
            actor="registry",
            occurred_at=patient.admission_time,
            is_synthetic=True,
        )
    )
    _audit(db, request, actor=actor_from_request(request), action="patient.create",
           entity_type="patient", entity_id=patient.id,
           details={"patient_identifier": patient.patient_identifier},
           after={k: getattr(patient, k) if k != "admission_time" else utc_isoformat(patient.admission_time)
                  for k in _PATIENT_AUDIT_VALUES})
    try:
        db.commit()  # patient + admission event + audit row: one transaction
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Patient identifier '{payload.patient_identifier}' already exists.",
        )
    db.refresh(patient)
    return patient


@router.get("/patients/{patient_id}", response_model=PatientDetailResponse, tags=["Patients"])
def get_patient_detail(patient_id: str, db: Session = Depends(get_db)):
    patient = db.query(Patient).filter(Patient.id == patient_id).first()
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found.")

    cfg = get_clinical_config(db)["demo_alerts"]
    summary = build_patient_summary(
        db, patient, int(cfg["overdue_active_minutes"]), int(cfg["overdue_latent_minutes"])
    )
    observations = (
        db.query(Observation)
        .filter(Observation.patient_id == patient.id)
        .order_by(Observation.recorded_at.desc())
        .all()
    )
    alerts = (
        db.query(Alert)
        .filter(Alert.patient_id == patient.id)
        .order_by(Alert.created_at.desc())
        .all()
    )
    events = (
        db.query(ClinicalEvent)
        .filter(ClinicalEvent.patient_id == patient.id)
        .order_by(ClinicalEvent.occurred_at.desc())
        .all()
    )
    signals = (
        db.query(UploadedSignal)
        .filter(UploadedSignal.patient_id == patient.id)
        .order_by(UploadedSignal.created_at.desc())
        .all()
    )

    return PatientDetailResponse(
        patient=patient,
        summary=summary,
        observations=observations,
        alerts=[_serialize_alert(a, patient) for a in alerts],
        events=[
            ClinicalEventOut(
                id=ev.id,
                patient_id=ev.patient_id,
                patient_identifier=patient.patient_identifier,
                bed_number=patient.bed_number,
                event_type=ev.event_type,
                summary=ev.summary,
                details=ev.details or {},
                actor=ev.actor,
                occurred_at=ensure_utc(ev.occurred_at) or utc_now(),
                is_synthetic=ev.is_synthetic,
            )
            for ev in events
        ],
        signals=[_serialize_signal(s) for s in signals],
    )


@router.patch("/patients/{patient_id}", response_model=PatientOut, tags=["Patients"])
def update_patient(patient_id: str, payload: PatientUpdate, request: Request, db: Session = Depends(get_db)):
    patient = db.query(Patient).filter(Patient.id == patient_id).first()
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found.")

    changes = payload.model_dump(exclude_unset=True)
    if "admission_time" in changes and changes["admission_time"] is not None:
        changes["admission_time"] = ensure_utc(changes["admission_time"])

    old_stage = patient.labour_stage
    old_status = patient.status
    before_snapshot = {k: getattr(patient, k) for k in _PATIENT_AUDIT_VALUES + _PATIENT_AUDIT_FLAGS}
    for field, val in changes.items():
        setattr(patient, field, val)

    if "labour_stage" in changes and changes["labour_stage"] != old_stage:
        db.add(
            ClinicalEvent(
                patient_id=patient.id,
                event_type="status_change",
                summary=f"Labour stage updated: {old_stage} -> {patient.labour_stage}",
                details={"from": old_stage, "to": patient.labour_stage},
                actor="clinician",
                occurred_at=utc_now(),
                is_synthetic=True,
            )
        )
    if "status" in changes and changes["status"] != old_status:
        db.add(
            ClinicalEvent(
                patient_id=patient.id,
                event_type="status_change",
                summary=f"Patient status updated: {old_status} -> {patient.status}",
                details={"from": old_status, "to": patient.status},
                actor="clinician",
                occurred_at=utc_now(),
                is_synthetic=True,
            )
        )

    after_snapshot = {k: getattr(patient, k) for k in _PATIENT_AUDIT_VALUES + _PATIENT_AUDIT_FLAGS}
    diff = minimised_diff(before_snapshot, after_snapshot, _PATIENT_AUDIT_VALUES, _PATIENT_AUDIT_FLAGS)
    _audit(db, request, actor=actor_from_request(request), action="patient.update",
           entity_type="patient", entity_id=patient.id,
           details={"fields": sorted(changes.keys()), "changed_fields": diff["changed_fields"]},
           before=diff["before"], after=diff["after"])
    db.commit()  # field changes + status events + audit row: one transaction
    db.refresh(patient)
    return patient


@router.get("/patients/{patient_id}/timeline", response_model=List[ClinicalEventOut], tags=["Patients"])
def get_patient_timeline(patient_id: str, db: Session = Depends(get_db)):
    patient = db.query(Patient).filter(Patient.id == patient_id).first()
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found.")
    events = (
        db.query(ClinicalEvent)
        .filter(ClinicalEvent.patient_id == patient_id)
        .order_by(ClinicalEvent.occurred_at.desc())
        .all()
    )
    return [
        ClinicalEventOut(
            id=ev.id,
            patient_id=ev.patient_id,
            patient_identifier=patient.patient_identifier,
            bed_number=patient.bed_number,
            event_type=ev.event_type,
            summary=ev.summary,
            details=ev.details or {},
            actor=ev.actor,
            occurred_at=ensure_utc(ev.occurred_at) or utc_now(),
            is_synthetic=ev.is_synthetic,
        )
        for ev in events
    ]


# ---------------- OBSERVATIONS & VALIDATION ----------------
@router.get("/patients/{patient_id}/observations", response_model=List[ObservationOut], tags=["Observations"])
def list_observations(patient_id: str, db: Session = Depends(get_db)):
    patient = db.query(Patient).filter(Patient.id == patient_id).first()
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found.")
    return (
        db.query(Observation)
        .filter(Observation.patient_id == patient_id)
        .order_by(Observation.recorded_at.desc())
        .all()
    )


@router.post("/patients/{patient_id}/observations/validate", response_model=ValidationResult, tags=["Observations"])
def preview_observation_validation(
    patient_id: str,
    payload: ObservationCreate,
    db: Session = Depends(get_db),
):
    patient = db.query(Patient).filter(Patient.id == patient_id).first()
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found.")
    return validate_observation(db, patient, payload, is_correction=False)


@router.post(
    "/patients/{patient_id}/observations",
    response_model=ObservationSubmitResponse,
    status_code=status.HTTP_201_CREATED,
    tags=["Observations"],
)
def create_observation(
    patient_id: str,
    payload: ObservationCreate,
    request: Request,
    db: Session = Depends(get_db),
):
    patient = db.query(Patient).filter(Patient.id == patient_id).first()
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found.")

    try:
        with atomic(db):  # observation + event + alerts + audit commit together or not at all
            obs, validation, generated_alerts = record_observation(db, patient, payload)
            _audit(db, request, actor=actor_from_request(request, payload.recorded_by),
                   action="observation.create", entity_type="observation", entity_id=obs.id,
                   details={"patient_id": patient.id, "alerts_generated": len(generated_alerts)})
    except ObservationRejected as exc:
        raise HTTPException(
            status_code=422,
            detail={"message": exc.message, "validation": exc.validation.model_dump()},
        )
    return ObservationSubmitResponse(
        observation=obs,
        validation=validation,
        generated_alerts=[_serialize_alert(a, patient) for a in generated_alerts],
    )


@router.post(
    "/observations/{observation_id}/correct",
    response_model=ObservationSubmitResponse,
    status_code=status.HTTP_201_CREATED,
    tags=["Observations"],
)
def correct_observation(
    observation_id: str,
    payload: ObservationCorrectionCreate,
    request: Request,
    db: Session = Depends(get_db),
):
    original = db.query(Observation).filter(Observation.id == observation_id).first()
    if not original:
        raise HTTPException(status_code=404, detail="Original observation not found.")
    patient = db.query(Patient).filter(Patient.id == original.patient_id).first()
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found.")

    changed_obs_fields = [f for f in _OBS_FIELDS if getattr(original, f) != getattr(payload, f)]
    try:
        with atomic(db):  # correction row + event + alerts + audit commit together or not at all
            corrected, validation, generated_alerts = record_correction(db, patient, original, payload)
            # Only field NAMES are audited: both observation rows are retained in full, so values are not duplicated.
            _audit(db, request, actor=actor_from_request(request, payload.recorded_by),
                   action="observation.correct", entity_type="observation", entity_id=corrected.id,
                   details={"patient_id": patient.id, "corrects": original.id,
                            "changed_fields": changed_obs_fields, "reason_recorded": bool(payload.correction_reason)})
    except ObservationRejected as exc:
        raise HTTPException(
            status_code=422,
            detail={"message": exc.message, "validation": exc.validation.model_dump()},
        )
    return ObservationSubmitResponse(
        observation=corrected,
        validation=validation,
        generated_alerts=[_serialize_alert(a, patient) for a in generated_alerts],
    )


# ---------------- ALERTS ----------------
@router.get("/alerts", response_model=List[AlertOut], tags=["Alerts"])
def list_alerts(
    response: Response,
    status_filter: Optional[str] = Query(default=None, alias="status"),
    category: Optional[str] = Query(default=None),
    patient_id: Optional[str] = Query(default=None),
    limit: int = Query(default=500, ge=1, le=1000),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
):
    query = db.query(Alert)
    if status_filter in ("active", "acknowledged", "resolved"):
        query = query.filter(Alert.status == status_filter)
    if category:
        query = query.filter(Alert.category == category)
    if patient_id:
        query = query.filter(Alert.patient_id == patient_id)

    alerts = _paginate(query.order_by(Alert.created_at.desc()), response, limit, offset).all()
    patients = {p.id: p for p in db.query(Patient).all()}
    return [_serialize_alert(a, patients.get(a.patient_id)) for a in alerts]


@router.post("/alerts", response_model=AlertOut, status_code=status.HTTP_201_CREATED, tags=["Alerts"])
def create_alert(payload: AlertCreate, request: Request, db: Session = Depends(get_db)):
    patient = db.query(Patient).filter(Patient.id == payload.patient_id).first()
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found.")

    alert = Alert(
        patient_id=patient.id,
        observation_id=payload.observation_id,
        category=payload.category,
        severity=payload.severity,
        triggering_observation=payload.triggering_observation,
        explanation=f"{payload.explanation} [Rule MANUAL-API: UNVERIFIED — MANUAL ALERT; no diagnosis or clinical recommendation is established.]",
        rule_metadata=rule_metadata("MANUAL-API", category=str(payload.category), severity=str(payload.severity)),
        status="active",
        escalation_level=0,
        is_synthetic=True,
    )
    db.add(alert)
    db.flush()
    db.add(
        ClinicalEvent(
            patient_id=patient.id,
            event_type="alert_triggered",
            summary=f"Manual/API alert created: {payload.triggering_observation}",
            details={"alert_id": alert.id, "category": payload.category, "severity": payload.severity, "rule_id": "MANUAL-API", "rule_metadata": rule_metadata("MANUAL-API", category=str(payload.category), severity=str(payload.severity))},
            actor="api",
            occurred_at=utc_now(),
            is_synthetic=True,
        )
    )
    _audit(db, request, actor=actor_from_request(request, "api"), action="alert.create",
           entity_type="alert", entity_id=alert.id,
           details={"patient_id": patient.id, "category": payload.category, "severity": payload.severity})
    db.commit()  # alert + event + audit row: one transaction (previously this route wrote no audit row)
    db.refresh(alert)
    return _serialize_alert(alert, patient)


@router.post("/alerts/{alert_id}/acknowledge", response_model=AlertOut, tags=["Alerts"])
def ack_alert(alert_id: str, payload: AlertAcknowledgeRequest, request: Request, db: Session = Depends(get_db)):
    alert = db.query(Alert).filter(Alert.id == alert_id).first()
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found.")
    before_state = {"status": alert.status, "escalation_level": alert.escalation_level}
    try:
        with atomic(db):  # state change + event + audit commit together or not at all
            updated = acknowledge_alert(db, alert, payload.acknowledged_by)
            _audit(db, request, actor=payload.acknowledged_by, action="alert.acknowledge", entity_type="alert", entity_id=alert_id,
                   before=before_state, after={"status": updated.status, "escalation_level": updated.escalation_level})
    except AlertStateError as exc:
        raise HTTPException(status_code=409, detail=exc.message)
    patient = db.query(Patient).filter(Patient.id == updated.patient_id).first()
    return _serialize_alert(updated, patient)


@router.post("/alerts/{alert_id}/resolve", response_model=AlertOut, tags=["Alerts"])
def res_alert(alert_id: str, payload: AlertResolveRequest, request: Request, db: Session = Depends(get_db)):
    alert = db.query(Alert).filter(Alert.id == alert_id).first()
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found.")
    before_state = {"status": alert.status, "escalation_level": alert.escalation_level}
    try:
        with atomic(db):  # state change + event + audit commit together or not at all
            updated = resolve_alert(db, alert, payload.resolved_by, payload.resolution_notes)
            _audit(db, request, actor=payload.resolved_by, action="alert.resolve", entity_type="alert", entity_id=alert_id,
                   before=before_state, after={"status": updated.status, "escalation_level": updated.escalation_level})
    except AlertStateError as exc:
        raise HTTPException(status_code=409, detail=exc.message)
    patient = db.query(Patient).filter(Patient.id == updated.patient_id).first()
    return _serialize_alert(updated, patient)


@router.post("/alerts/{alert_id}/escalate", response_model=AlertOut, tags=["Alerts"])
def esc_alert(alert_id: str, payload: AlertEscalateRequest, request: Request, db: Session = Depends(get_db)):
    alert = db.query(Alert).filter(Alert.id == alert_id).first()
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found.")
    before_state = {"status": alert.status, "escalation_level": alert.escalation_level}
    try:
        with atomic(db):  # state change + event + audit commit together or not at all
            updated = escalate_alert(db, alert, payload.actor, payload.reason)
            _audit(db, request, actor=payload.actor, action="alert.escalate", entity_type="alert", entity_id=alert_id,
                   before=before_state, after={"status": updated.status, "escalation_level": updated.escalation_level})
    except AlertStateError as exc:
        raise HTTPException(status_code=409, detail=exc.message)
    patient = db.query(Patient).filter(Patient.id == updated.patient_id).first()
    return _serialize_alert(updated, patient)


# ---------------- FOLLOW-UP TASKS / REMINDERS ----------------
@router.get("/tasks", response_model=List[FollowUpTaskOut], tags=["Tasks"])
def list_follow_up_tasks(
    status_filter: Optional[str] = Query(default=None, alias="status"),
    patient_id: Optional[str] = Query(default=None),
    limit: int = Query(default=200, ge=1, le=500),
    db: Session = Depends(get_db),
):
    q = db.query(FollowUpTask)
    if status_filter in ("open", "completed", "cancelled"):
        q = q.filter(FollowUpTask.status == status_filter)
    if patient_id:
        q = q.filter(FollowUpTask.patient_id == patient_id)
    tasks = q.order_by(FollowUpTask.status.desc(), FollowUpTask.due_at.asc(), FollowUpTask.created_at.desc()).limit(limit).all()
    return [_serialize_follow_up_task(t) for t in tasks]


@router.post("/tasks", response_model=FollowUpTaskOut, status_code=201, tags=["Tasks"])
def create_follow_up_task(payload: FollowUpTaskCreate, request: Request, db: Session = Depends(get_db)):
    if payload.patient_id:
        patient = db.query(Patient).filter(Patient.id == payload.patient_id).first()
        if not patient:
            raise HTTPException(status_code=404, detail="Patient not found.")
    if payload.alert_id:
        alert = db.query(Alert).filter(Alert.id == payload.alert_id).first()
        if not alert:
            raise HTTPException(status_code=404, detail="Alert not found.")
        if payload.patient_id and alert.patient_id != payload.patient_id:
            raise HTTPException(status_code=409, detail="Task patient and alert patient do not match.")
    due_at = ensure_utc(payload.due_at) if payload.due_at else None
    task = FollowUpTask(
        patient_id=payload.patient_id,
        alert_id=payload.alert_id,
        title=payload.title.strip(),
        description=payload.description.strip() if payload.description else None,
        owner=payload.owner.strip(),
        status="open",
        due_at=due_at,
        source_type=payload.source_type,
        source_id=payload.source_id,
        is_synthetic=True,
    )
    db.add(task)
    db.flush()
    if task.patient_id:
        db.add(ClinicalEvent(
            patient_id=task.patient_id,
            event_type="follow_up_task_created",
            summary=f"Follow-up task created: {task.title}",
            details={"task_id": task.id, "owner": task.owner, "due_at": utc_isoformat(due_at) if due_at else None, "alert_id": task.alert_id},
            actor=task.owner,
            occurred_at=utc_now(),
            is_synthetic=True,
        ))
    _audit(db, request, actor=task.owner, action="task.create", entity_type="task", entity_id=task.id,
           details={"patient_id": task.patient_id, "alert_id": task.alert_id, "source_type": task.source_type})
    db.commit()
    db.refresh(task)
    return _serialize_follow_up_task(task)


@router.post("/tasks/{task_id}/complete", response_model=FollowUpTaskOut, tags=["Tasks"])
def complete_follow_up_task(task_id: str, payload: FollowUpTaskComplete, request: Request, db: Session = Depends(get_db)):
    task = db.query(FollowUpTask).filter(FollowUpTask.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found.")
    if task.status != "open":
        raise HTTPException(status_code=409, detail=f"Task is already {task.status}.")
    task.status = "completed"
    task.completed_at = utc_now()
    task.completed_by = payload.completed_by.strip()
    task.updated_at = utc_now()
    if task.patient_id:
        db.add(ClinicalEvent(patient_id=task.patient_id, event_type="follow_up_task_completed",
                             summary=f"Follow-up task completed: {task.title}", details={"task_id": task.id},
                             actor=task.completed_by, occurred_at=task.completed_at, is_synthetic=True))
    _audit(db, request, actor=task.completed_by, action="task.complete", entity_type="task", entity_id=task.id,
           before={"status": "open"}, after={"status": "completed"})
    db.commit()
    db.refresh(task)
    return _serialize_follow_up_task(task)


@router.post("/tasks/{task_id}/cancel", response_model=FollowUpTaskOut, tags=["Tasks"])
def cancel_follow_up_task(task_id: str, request: Request, db: Session = Depends(get_db)):
    task = db.query(FollowUpTask).filter(FollowUpTask.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found.")
    if task.status != "open":
        raise HTTPException(status_code=409, detail=f"Task is already {task.status}.")
    task.status = "cancelled"
    task.updated_at = utc_now()
    actor = actor_from_request(request, task.owner)
    _audit(db, request, actor=actor, action="task.cancel", entity_type="task", entity_id=task.id,
           before={"status": "open"}, after={"status": "cancelled"})
    db.commit()
    db.refresh(task)
    return _serialize_follow_up_task(task)


# ---------------- SHIFT HANDOVER ----------------
@router.get("/handovers", response_model=List[HandoverOut], tags=["Handovers"])
def list_handovers(
    response: Response,
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
):
    q = db.query(Handover).order_by(Handover.created_at.desc())
    return _paginate(q, response, limit, offset).all()


@router.get("/handovers/{handover_id}", response_model=HandoverOut, tags=["Handovers"])
def get_handover(handover_id: str, db: Session = Depends(get_db)):
    handover = db.query(Handover).filter(Handover.id == handover_id).first()
    if not handover:
        raise HTTPException(status_code=404, detail="Handover not found.")
    return handover


@router.post("/handovers/generate", response_model=HandoverOut, tags=["Handovers"])
def generate_handover(payload: HandoverGenerateRequest, request: Request, db: Session = Depends(get_db)):
    if payload.patient_id:
        patient = db.query(Patient).filter(Patient.id == payload.patient_id).first()
        if not patient:
            raise HTTPException(status_code=404, detail="Patient not found.")
    with atomic(db):  # overdue-alert sweep + saved draft + audit commit together or not at all
        check_and_sync_overdue_alerts(db)
        handover = build_handover_summary(
            db=db,
            outgoing_staff_id=payload.outgoing_staff_id,
            incoming_staff_id=payload.incoming_staff_id,
            patient_id=payload.patient_id,
            save_draft=payload.save_draft,
            shift_label=payload.shift_label,
            handover_notes=payload.handover_notes,
            outstanding_actions=payload.outstanding_actions,
        )
        if payload.save_draft:
            _audit(db, request, actor=payload.outgoing_staff_id, action="handover.generate",
                   entity_type="handover", entity_id=handover.id)
    return handover


def _confirm_handover_receipt(
    handover_id: str,
    received_by: str,
    outgoing_staff_id: Optional[str],
    request: Request,
    db: Session = Depends(get_db),
):
    handover = db.query(Handover).filter(Handover.id == handover_id).first()
    if not handover:
        raise HTTPException(status_code=404, detail="Handover not found.")
    try:
        with atomic(db):
            before_state = {"status": handover.status}
            done = complete_handover(
                db=db,
                handover=handover,
                outgoing_staff_id=outgoing_staff_id,
                received_by=received_by,
            )
            _audit(db, request, actor=done.received_by, action="handover.receipt_confirm",
                   entity_type="handover", entity_id=handover_id,
                   before=before_state, after={"status": done.status, "received_by": done.received_by,
                                               "received_at": utc_isoformat(ensure_utc(done.received_at))})
    except HandoverStateError as exc:
        raise HTTPException(status_code=409, detail=str(exc))
    return done


@router.post("/handovers/{handover_id}/receipt", response_model=HandoverOut, tags=["Handovers"])
def confirm_handover_receipt(
    handover_id: str,
    payload: HandoverReceiptRequest,
    request: Request,
    db: Session = Depends(get_db),
):
    return _confirm_handover_receipt(handover_id, payload.received_by, None, request, db)


@router.post("/handovers/{handover_id}/complete", response_model=HandoverOut, tags=["Handovers"])
def mark_handover_complete(
    handover_id: str,
    payload: HandoverCompleteRequest,
    request: Request,
    db: Session = Depends(get_db),
):
    received_by = payload.received_by or payload.incoming_staff_id
    if not received_by or len(received_by.strip()) < 2:
        raise HTTPException(status_code=422, detail="Incoming staff receipt identity is required.")
    return _confirm_handover_receipt(
        handover_id, received_by, payload.outgoing_staff_id, request, db
    )


# ---------------- SIGNAL ANALYSIS (IMAGE UPLOAD + MANUAL ANNOTATION; NO AUTOMATED CTG INTERPRETATION) ----------------
@router.get("/signals", response_model=List[UploadedSignalOut], tags=["Signals"])
def list_signals(
    response: Response,
    patient_id: Optional[str] = Query(default=None),
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
):
    query = db.query(UploadedSignal)
    if patient_id:
        query = query.filter(UploadedSignal.patient_id == patient_id)
    rows = _paginate(query.order_by(UploadedSignal.created_at.desc()), response, limit, offset).all()
    return [_serialize_signal(r) for r in rows]


@router.post("/signals/upload", response_model=UploadedSignalOut, status_code=status.HTTP_201_CREATED, tags=["Signals"])
async def upload_signal_image(
    request: Request,
    file: UploadFile = File(...),
    patient_id: Optional[str] = Form(default=None),
    db: Session = Depends(get_db),
):
    if patient_id:
        patient = db.query(Patient).filter(Patient.id == patient_id).first()
        if not patient:
            raise HTTPException(status_code=404, detail="Patient not found.")

    # Read at most limit+1 bytes so oversized uploads are rejected without buffering them fully.
    raw_bytes = await file.read(settings.MAX_UPLOAD_BYTES + 1)
    if len(raw_bytes) > settings.MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail=f"File exceeds the {settings.MAX_UPLOAD_BYTES // (1024 * 1024)} MB prototype limit.")
    try:
        sniffed = validate_upload(raw_bytes)
    except UploadRejected as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    # The stored name is server-generated; the client file name and declared MIME type are never trusted.
    stored_filename = f"{uuid.uuid4()}{sniffed.extension}"
    dest = safe_stored_path(settings.upload_path, stored_filename)
    dest.write_bytes(raw_bytes)
    original = (file.filename or "ctg_upload")[:200].replace("\\", "/").rsplit("/", 1)[-1] or "ctg_upload"

    quality = assess_image_quality(raw_bytes, sniffed.fmt)
    signal = UploadedSignal(
        patient_id=patient_id or None,
        original_filename=original,
        stored_filename=stored_filename,
        content_type=sniffed.content_type,
        file_size_bytes=len(raw_bytes),
        extraction_status="pending_algorithm",
        status_message="Image received - automated CTG interpretation is not implemented; manual annotation only.",
        signal_quality_score=None,
        confidence_score=None,
        uncertainty_note=(
            "No automated CTG digitisation or interpretation exists in this prototype. "
            "Image-quality checks describe the image file only."
        ),
        extracted_values={
            "baseline_fhr": None,
            "variability_bpm": None,
            "accelerations_present": None,
            "decelerations_type": None,
            "contractions_per_10min": None,
            "manual_notes": "",
            "extraction_algorithm_implemented": False,
            "image_quality": quality,
        },
        is_synthetic=True,
    )
    db.add(signal)
    db.flush()
    if patient_id:
        db.add(
            ClinicalEvent(
                patient_id=patient_id,
                event_type="signal_upload",
                summary=f"CTG image uploaded ({signal.original_filename}) - manual annotation only",
                details={"signal_id": signal.id, "filename": signal.original_filename},
                actor=actor_from_request(request, "clinician"),
                occurred_at=utc_now(),
                is_synthetic=True,
            )
        )
    try:
        _audit(db, request, actor=actor_from_request(request), action="signal.upload",
               entity_type="signal", entity_id=signal.id, details={"format": sniffed.fmt, "bytes": len(raw_bytes)})
        db.commit()  # signal row + event + audit row: one transaction
    except Exception:
        db.rollback()
        dest.unlink(missing_ok=True)  # do not leave an orphan file without a database record
        raise
    db.refresh(signal)
    return _serialize_signal(signal)


_IMAGE_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    # Even if a malicious SVG slipped through, this policy forbids script and all network access.
    "Content-Security-Policy": "default-src 'none'; img-src data:; style-src 'unsafe-inline'; sandbox",
    "Cache-Control": "private, max-age=300",
}


@router.get("/signals/{signal_id}/image", tags=["Signals"])
def get_signal_image(signal_id: str, db: Session = Depends(get_db)):
    sig = db.query(UploadedSignal).filter(UploadedSignal.id == signal_id).first()
    if not sig:
        raise HTTPException(status_code=404, detail="Signal not found.")
    try:
        file_path = safe_stored_path(settings.upload_path, sig.stored_filename)
    except UploadRejected:
        raise HTTPException(status_code=404, detail="Signal image file missing from storage.")
    if not file_path.is_file():
        raise HTTPException(status_code=404, detail="Signal image file missing from storage.")
    media = {".png": "image/png", ".jpg": "image/jpeg", ".webp": "image/webp", ".svg": "image/svg+xml"}.get(
        file_path.suffix.lower()
    )
    if media is None:
        raise HTTPException(status_code=404, detail="Signal image file missing from storage.")
    return FileResponse(path=str(file_path), media_type=media, headers=_IMAGE_HEADERS)


@router.patch("/signals/{signal_id}/manual", response_model=UploadedSignalOut, tags=["Signals"])
def update_signal_manual_values(
    signal_id: str,
    payload: SignalManualCorrectionRequest,
    request: Request,
    db: Session = Depends(get_db),
):
    sig = db.query(UploadedSignal).filter(UploadedSignal.id == signal_id).first()
    if not sig:
        raise HTTPException(status_code=404, detail="Signal not found.")

    before_status = sig.extraction_status
    extracted = dict(sig.extracted_values or {})
    if payload.baseline_fhr is not None:
        extracted["baseline_fhr"] = payload.baseline_fhr
    if payload.variability_bpm is not None:
        extracted["variability_bpm"] = payload.variability_bpm
    if payload.accelerations_present is not None:
        extracted["accelerations_present"] = payload.accelerations_present
    if payload.decelerations_type is not None:
        extracted["decelerations_type"] = payload.decelerations_type
    if payload.contractions_per_10min is not None:
        extracted["contractions_per_10min"] = payload.contractions_per_10min
    if payload.manual_notes is not None:
        extracted["manual_notes"] = payload.manual_notes
    extracted["manually_verified_by"] = payload.corrected_by

    sig.extracted_values = extracted
    if payload.signal_quality_score is not None:
        sig.signal_quality_score = payload.signal_quality_score
    sig.extraction_status = "manually_annotated"
    sig.status_message = "Manual values recorded by operator; no automated CTG interpretation exists."
    sig.uncertainty_note = "Values were entered manually by the operator and have not been verified by software."

    _audit(db, request, actor=payload.corrected_by, action="signal.annotate", entity_type="signal",
           entity_id=signal_id, before={"extraction_status": before_status}, after={"extraction_status": sig.extraction_status})
    db.commit()  # annotation + audit row: one transaction
    db.refresh(sig)
    return _serialize_signal(sig)


# ---------------- SETTINGS ----------------
@router.get("/settings", tags=["Settings"])
def get_settings_endpoint(db: Session = Depends(get_db)):
    return get_clinical_config(db)


@router.put("/settings", tags=["Settings"])
def update_settings_endpoint(payload: ClinicalConfigUpdate, request: Request, db: Session = Depends(get_db)):
    before_cfg = get_clinical_config(db)
    try:
        with atomic(db):
            result = update_clinical_config(
                db,
                validation=payload.validation.model_dump(exclude_none=True) if payload.validation else None,
                demo_alerts=payload.demo_alerts.model_dump(exclude_none=True) if payload.demo_alerts else None,
                actor=actor_from_request(request), reason=payload.reason,
                operation_id=getattr(request.state, "operation_id", None),
            )
            _settings_update_audit(db, request, payload, before_cfg, result)
    except ConfigRejected as exc:
        raise HTTPException(status_code=422,
                            detail={"message": "Configuration rejected.", "errors": exc.errors})
    return result


def _settings_update_audit(db, request, payload, before_cfg, result):
    changed = {sec: {k: v for k, v in result[sec].items() if before_cfg[sec].get(k) != v}
               for sec in ("validation", "demo_alerts")}
    _audit(db, request, actor=actor_from_request(request), action="settings.update", entity_type="settings",
           details={"sections": [k for k in ("validation", "demo_alerts") if getattr(payload, k)],
                    "config_version": current_config_version(db), "reason_provided": bool(payload.reason)},
           before={sec: {k: before_cfg[sec][k] for k in ch} for sec, ch in changed.items() if ch},
           after={sec: ch for sec, ch in changed.items() if ch})


@router.get("/settings/history", tags=["Settings"])
def settings_history(response: Response, limit: int = Query(default=50, ge=1, le=200),
                     offset: int = Query(default=0, ge=0), db: Session = Depends(get_db)):
    """Append-only threshold version history (newest first). ``changed_by`` is self-declared."""
    rows = config_history(db, limit, offset)
    return {
        "current_version": current_config_version(db),
        "versions": [
            {"version": r.version, "previous_version": r.previous_version, "change_kind": r.change_kind,
             "changed_by": r.changed_by, "reason": r.reason, "changed_fields": r.changed_fields,
             "config_sha256": r.config_sha256, "operation_id": r.operation_id,
             "effective_at": utc_isoformat(r.effective_at)}
            for r in rows
        ],
    }


@router.post("/settings/reset", tags=["Settings"])
def reset_settings_endpoint(request: Request, db: Session = Depends(get_db)):
    """Resets only the editable *threshold configuration* to defaults. Clinical records are untouched."""
    before_cfg = get_clinical_config(db)
    with atomic(db):
        result = reset_clinical_config(db, actor=actor_from_request(request), reason="reset to built-in defaults",
                                       operation_id=getattr(request.state, "operation_id", None))
        _audit(db, request, actor=actor_from_request(request), action="settings.reset", entity_type="settings",
               details={"config_version": current_config_version(db)},
               before={s: before_cfg[s] for s in ("validation", "demo_alerts")},
               after={s: result[s] for s in ("validation", "demo_alerts")})
    return result


@router.post("/settings/reseed-demo", tags=["Settings"], include_in_schema=False)
def reseed_demo_data_removed():
    """Removed. This endpoint deleted clinical tables and caused the Phase 1 database incident."""
    raise HTTPException(
        status_code=status.HTTP_410_GONE,
        detail=(
            "Destructive reseed over HTTP has been removed. Use POST /api/v1/settings/demo-data/initialize "
            "(non-destructive, only seeds an empty database) or the seed.py command-line tool."
        ),
    )
