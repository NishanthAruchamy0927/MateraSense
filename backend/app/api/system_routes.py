import sys
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Literal, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response
from pydantic import BaseModel, Field, TypeAdapter, ValidationError, field_validator, model_validator
from sqlalchemy import inspect as sa_inspect
from sqlalchemy.orm import Session

from app.api.routers import _paginate, _serialize_alert
from app.core.config import BACKEND_DIR, settings
from app.core.database import engine, get_db
from app.core.db_guard import database_protection_reason, sqlite_path_from_url
from app.core.security import access_control_enabled, actor_from_request, require_access
from app.core.time_utils import ensure_utc, require_aware_utc, utc_isoformat, utc_now
from app.models.models import (
    Alert,
    AuditLog,
    ClinicalEvent,
    Handover,
    Observation,
    Patient,
    SyncReceipt,
    SystemSetting,
    UploadedSignal,
)
from app.schemas.schemas import (
    AlertOut,
    ClinicalEventOut,
    ObservationOut,
    SyncHandoverPayload,
)
from app.services.alert_engine import check_and_sync_overdue_alerts
from app.services.audit_service import write_audit
from app.core.unit_of_work import atomic
from app.services.research_service import build_research_assessment
from app.services.sync_service import SUPPORTED_OPS, process_batch

router = APIRouter(dependencies=[Depends(require_access)])

DISCLAIMER = (
    "Research prototype for controlled demonstration only. Not a clinically validated medical device, "
    "not approved for clinical deployment, and must not be used to diagnose, triage, or make decisions "
    "about patient care. All seeded records are synthetic."
)

# Single source of truth for what the project does and does not do. Rendered in Settings and docs.
FEATURE_MATURITY: List[Dict[str, Any]] = [
    {"feature": "Patient registry, observations, timeline", "status": "implemented", "clinically_validated": False,
     "note": "Persistent local storage with validation and an audit trail."},
    {"feature": "Observation data validation", "status": "implemented", "clinically_validated": False,
     "note": "Rejects physically impossible values; limits are configurable engineering bounds."},
    {"feature": "Alert lifecycle (acknowledge, resolve, escalate, history)", "status": "implemented", "clinically_validated": False,
     "note": "Workflow tooling. Alerts are NOT validated clinical alarms."},
    {"feature": "Rule-based demonstration alerts", "status": "demonstration", "clinically_validated": False,
     "note": "Thresholds are editable demonstration values, not clinical guidance."},
    {"feature": "Research assessment (completeness, trends, rule trace)", "status": "experimental", "clinically_validated": False,
     "note": "Descriptive statistics only. No learned model, no score, no prediction."},
    {"feature": "Digital Labour Care Guide observation entry", "status": "demonstration", "clinically_validated": False,
     "note": "WHO-inspired structured entry; not a certified implementation of the WHO Labour Care Guide."},
    {"feature": "Shift handover (template summary)", "status": "implemented", "clinically_validated": False,
     "note": "Deterministic template from stored records; not an independent clinical assessment."},
    {"feature": "Offline-first PWA with queued sync", "status": "implemented", "clinically_validated": False,
     "note": "Single-device prototype; see docs/OFFLINE_AND_SYNC.md for the conflict policy and limits."},
    {"feature": "CTG image upload, manual annotation, image-file quality checks", "status": "implemented", "clinically_validated": False,
     "note": "Quality checks describe the image file only."},
    {"feature": "Ward assistant (Google Gemini)", "status": "experimental", "clinically_validated": False,
     "note": "Optional; off without an API key. Looks up recorded data and drafts tasks for confirmation. Sends the data it reads to Google. No clinical advice."},
    {"feature": "Automated CTG digitisation / interpretation", "status": "not_implemented", "clinically_validated": False,
     "note": "Not implemented. No automated FHR extraction or CTG classification exists."},
    {"feature": "Trained predictive / early-warning ML model", "status": "not_implemented", "clinically_validated": False,
     "note": "No suitable approved dataset or labels exist; none has been fabricated."},
    {"feature": "Per-user authentication, roles, and device-bound identity", "status": "not_implemented", "clinically_validated": False,
     "note": "Only an optional shared access token. Actor names are self-declared."},
    {"feature": "Multi-device real-time synchronisation", "status": "not_implemented", "clinically_validated": False,
     "note": "Idempotent queued sync with conflict reporting; no live multi-device replication."},
]


def _row_dict(obj) -> Dict[str, Any]:
    out: Dict[str, Any] = {}
    for col in sa_inspect(obj.__class__).columns:
        val = getattr(obj, col.key)
        out[col.key] = utc_isoformat(val) if isinstance(val, datetime) else val
    return out


# ---------------------------------------------------------------- system info
@router.get("/system/info", tags=["System"])
def system_info(db: Session = Depends(get_db)):
    path = sqlite_path_from_url(settings.DATABASE_URL)
    marker = db.query(SystemSetting).filter(SystemSetting.key == "demo_dataset").first()
    return {
        "app": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "environment": settings.APP_ENV,
        "disclaimer": DISCLAIMER,
        "database": {
            "engine": engine.dialect.name,
            "file_name": path.name if path else None,
            "protected_incident_database": bool(path and database_protection_reason(path)),
            "patients": db.query(Patient).count(),
            "observations": db.query(Observation).count(),
            "alerts": db.query(Alert).count(),
            "demo_dataset": marker.value_json if marker else None,
        },
        "access_control": {
            "enabled": access_control_enabled(),
            "mode": "shared bearer token" if access_control_enabled() else "none - controlled demo environment only",
        },
        "uploads": {"max_bytes": settings.MAX_UPLOAD_BYTES, "formats": ["PNG", "JPEG", "WebP", "SVG"]},
        "feature_maturity": FEATURE_MATURITY,
        "timestamp": utc_isoformat(utc_now()),
    }


# ---------------------------------------------------------------- research
@router.get("/patients/{patient_id}/research-assessment", tags=["Research"])
def research_assessment(
    patient_id: str,
    window_hours: int = Query(default=6, ge=1, le=24),
    db: Session = Depends(get_db),
):
    patient = db.query(Patient).filter(Patient.id == patient_id).first()
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found.")
    return build_research_assessment(db, patient, window_hours)


# ---------------------------------------------------------------- alert fatigue (synthetic workload metrics)
@router.get("/alerts/fatigue", tags=["Monitoring"])
def alert_fatigue_report(db: Session = Depends(get_db)):
    """Descriptive synthetic/research-only alert workload metrics, not a clinical fatigue measure."""
    alerts = db.query(Alert).all()
    active = [alert for alert in alerts if alert.status == "active"]
    acknowledged = [alert for alert in alerts if alert.status == "acknowledged"]
    resolved = [alert for alert in alerts if alert.status == "resolved"]
    escalated = [alert for alert in alerts if (alert.escalation_level or 0) > 0]

    delays = []
    for alert in acknowledged:
        created = ensure_utc(alert.created_at)
        acknowledged_at = ensure_utc(alert.acknowledged_at)
        if created and acknowledged_at:
            delay = (acknowledged_at - created).total_seconds()
            if delay >= 0:
                delays.append(delay)

    keys = {(alert.patient_id, alert.category, alert.triggering_observation) for alert in alerts}
    duplicate_like_rows = max(0, len(alerts) - len(keys))
    average_delay = (sum(delays) / len(delays)) if delays else None

    return {
        "designation": "synthetic-research-metrics",
        "clinical_measure": False,
        "alert_counts": {
            "total": len(alerts),
            "active": len(active),
            "acknowledged": len(acknowledged),
            "resolved": len(resolved),
            "escalated": len(escalated),
        },
        "acknowledgment": {
            "counted": len(delays),
            "average_delay_seconds": average_delay,
            "unacknowledged": len(active),
        },
        "duplicate_observation": {
            "duplicate_like_rows_observed": duplicate_like_rows,
            "method": "same patient/category/triggering-observation key count; not a count of clinician alert attempts",
        },
        "limitation": "Descriptive synthetic workload metrics only; no clinical alarm-fatigue target is established.",
    }


# ---------------------------------------------------------------- alert detail
class AlertDetailOut(AlertOut):
    history: List[ClinicalEventOut] = Field(default_factory=list)
    supporting_observation: Optional[ObservationOut] = None
    generated_by: str
    is_validated_clinical_alarm: bool = False


@router.get("/alerts/{alert_id}", response_model=AlertDetailOut, tags=["Alerts"])
def alert_detail(alert_id: str, db: Session = Depends(get_db)):
    alert = db.query(Alert).filter(Alert.id == alert_id).first()
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found.")
    patient = db.query(Patient).filter(Patient.id == alert.patient_id).first()
    events = (
        db.query(ClinicalEvent)
        .filter(ClinicalEvent.patient_id == alert.patient_id, ClinicalEvent.event_type.like("alert_%"))
        .order_by(ClinicalEvent.occurred_at.asc())
        .all()
    )
    history = [
        ClinicalEventOut(
            id=e.id, patient_id=e.patient_id,
            patient_identifier=patient.patient_identifier if patient else None,
            bed_number=patient.bed_number if patient else None,
            event_type=e.event_type, summary=e.summary, details=e.details or {}, actor=e.actor,
            occurred_at=ensure_utc(e.occurred_at) or utc_now(), is_synthetic=e.is_synthetic,
        )
        for e in events
        if (e.details or {}).get("alert_id") == alert_id
    ]
    obs = db.query(Observation).filter(Observation.id == alert.observation_id).first() if alert.observation_id else None
    base = _serialize_alert(alert, patient)
    return AlertDetailOut(
        **base.model_dump(),
        history=history,
        supporting_observation=ObservationOut.model_validate(obs) if obs else None,
        generated_by="Configurable demonstration rule engine (not a validated alarm)"
        if alert.category != "manual" else "Manual entry",
    )


# ---------------------------------------------------------------- monitoring sweep (explicit write)
@router.post("/monitoring/sweep", tags=["Monitoring"])
def run_overdue_sweep(request: Request, db: Session = Depends(get_db)):
    """Create overdue-observation alerts where the configured interval has been exceeded.

    This is an explicit write operation. GET endpoints no longer create alerts as a side effect."""
    with atomic(db):  # created alerts + their audit row commit together or not at all
        created = check_and_sync_overdue_alerts(db)
        if created:
            write_audit(db, actor=actor_from_request(request, "system"), action="monitoring.sweep",
                        operation_id=getattr(request.state, "operation_id", None), source="api",
                        details={"alerts_created": len(created)}, commit=False)
    return {"alerts_created": len(created)}


# ---------------------------------------------------------------- offline sync
class SyncOperation(BaseModel):
    client_op_id: str = Field(..., min_length=8, max_length=64, pattern=r"^[A-Za-z0-9._:-]+$")
    op_type: Literal["observation.create", "observation.correct", "alert.acknowledge", "alert.resolve", "handover.create"]
    queued_at: datetime
    base_status: Optional[str] = Field(default=None, max_length=24)
    payload_version: int = Field(default=1, ge=1, le=100)
    payload_hash: Optional[str] = Field(default=None, min_length=64, max_length=64, pattern=r"^[a-fA-F0-9]{64}$")
    payload: Dict[str, Any]

    @field_validator("queued_at")
    @classmethod
    def normalize_queued_at(cls, value: datetime) -> datetime:
        return require_aware_utc(value)

    @model_validator(mode="after")
    def normalize_operation_timestamps(self):
        if self.op_type in ("observation.create", "observation.correct") and self.payload.get("recorded_at") is not None:
            try:
                recorded_at = TypeAdapter(datetime).validate_python(self.payload["recorded_at"])
            except ValidationError:
                return self
            normalized = require_aware_utc(recorded_at)
            self.payload["recorded_at"] = utc_isoformat(normalized)
        elif self.op_type == "handover.create":
            handover_payload = SyncHandoverPayload.model_validate(self.payload)
            normalized_payload = handover_payload.model_dump(
                mode="python", exclude_unset=True
            )
            if handover_payload.summary_data is not None:
                normalized_payload["summary_data"] = (
                    handover_payload.summary_data.model_dump(
                        mode="json", exclude_unset=True
                    )
                )
            self.payload = normalized_payload
        return self


class SyncBatchRequest(BaseModel):
    device_id: str = Field(..., min_length=3, max_length=64, pattern=r"^[A-Za-z0-9._:-]+$")
    operations: List[SyncOperation] = Field(..., min_length=1, max_length=100)


@router.post("/sync/batch", tags=["Sync"])
def sync_batch(payload: SyncBatchRequest, request: Request, db: Session = Depends(get_db)):
    assert all(op.op_type in SUPPORTED_OPS for op in payload.operations)
    results = process_batch(
        db, payload.device_id, [op.model_dump() for op in payload.operations],
        actor=actor_from_request(request, payload.device_id),
    )
    summary: Dict[str, int] = {}
    for r in results:
        summary[r["status"]] = summary.get(r["status"], 0) + 1
    return {"server_time": utc_isoformat(utc_now()), "summary": summary, "results": results}


@router.get("/sync/receipts", tags=["Sync"])
def sync_receipts(response: Response, limit: int = Query(default=50, ge=1, le=500), offset: int = Query(default=0, ge=0),
                  db: Session = Depends(get_db)):
    q = db.query(SyncReceipt).order_by(SyncReceipt.processed_at.desc())
    return [_row_dict(r) for r in _paginate(q, response, limit, offset).all()]


# ---------------------------------------------------------------- audit trail & export
@router.get("/audit", tags=["System"])
def audit_trail(response: Response, limit: int = Query(default=100, ge=1, le=1000), offset: int = Query(default=0, ge=0),
                action: Optional[str] = Query(default=None, max_length=96), db: Session = Depends(get_db)):
    q = db.query(AuditLog)
    if action:
        q = q.filter(AuditLog.action == action)
    return [_row_dict(r) for r in _paginate(q.order_by(AuditLog.occurred_at.desc()), response, limit, offset).all()]


@router.get("/export", tags=["System"])
def export_all(request: Request, db: Session = Depends(get_db)):
    """Full JSON export of stored records (synthetic in this prototype). Signal files are not embedded."""
    bundle = {
        "export_schema_version": 1,
        "exported_at": utc_isoformat(utc_now()),
        "disclaimer": DISCLAIMER,
        "environment": settings.APP_ENV,
        "tables": {
            "patients": [_row_dict(r) for r in db.query(Patient).order_by(Patient.created_at).all()],
            "observations": [_row_dict(r) for r in db.query(Observation).order_by(Observation.recorded_at).all()],
            "alerts": [_row_dict(r) for r in db.query(Alert).order_by(Alert.created_at).all()],
            "clinical_events": [_row_dict(r) for r in db.query(ClinicalEvent).order_by(ClinicalEvent.occurred_at).all()],
            "handovers": [_row_dict(r) for r in db.query(Handover).order_by(Handover.created_at).all()],
            "uploaded_signals_metadata": [_row_dict(r) for r in db.query(UploadedSignal).order_by(UploadedSignal.created_at).all()],
            "audit_log": [_row_dict(r) for r in db.query(AuditLog).order_by(AuditLog.occurred_at).limit(5000).all()],
        },
    }
    bundle["counts"] = {k: len(v) for k, v in bundle["tables"].items()}
    write_audit(db, actor=actor_from_request(request), action="data.export", details={"counts": bundle["counts"]})
    stamp = utc_now().strftime("%Y%m%d-%H%M%S")
    import json

    return Response(
        content=json.dumps(bundle, indent=2, default=str),
        media_type="application/json",
        headers={"Content-Disposition": f'attachment; filename="maternasense-export-{stamp}.json"'},
    )


# ---------------------------------------------------------------- safe demo-data initialisation
@router.post("/settings/demo-data/initialize", tags=["Settings"])
def initialize_demo_data(request: Request, db: Session = Depends(get_db)):
    """Seed the synthetic demo dataset ONLY if the database has no patients. Never deletes anything."""
    if str(BACKEND_DIR) not in sys.path:
        sys.path.insert(0, str(BACKEND_DIR))
    from seed import UnsafeSeedOperation, seed_database

    try:
        result = seed_database(db, reset_existing=False)
    except UnsafeSeedOperation as exc:
        raise HTTPException(status_code=403, detail=str(exc))
    write_audit(db, actor=actor_from_request(request), action="demo_data.initialize",
                outcome="success" if result.get("seeded") else "rejected", details=result)
    return result
