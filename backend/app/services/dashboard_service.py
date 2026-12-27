from typing import Any, Dict, List
from sqlalchemy.orm import Session

from app.core.time_utils import ensure_utc, utc_isoformat, utc_now
from app.models.models import Alert, ClinicalEvent, Observation, Patient
from app.schemas.schemas import ClinicalEventOut, DashboardResponse, PatientSummaryRow
from app.services.alert_engine import check_and_sync_overdue_alerts
from app.services.config_service import get_clinical_config


def build_patient_summary(
    db: Session,
    patient: Patient,
    overdue_active_min: int,
    overdue_latent_min: int,
) -> PatientSummaryRow:
    now = utc_now()
    latest_obs = (
        db.query(Observation)
        .filter(Observation.patient_id == patient.id)
        .order_by(Observation.recorded_at.desc())
        .first()
    )
    active_alerts = (
        db.query(Alert)
        .filter(Alert.patient_id == patient.id, Alert.status != "resolved")
        .all()
    )

    threshold = (
        overdue_active_min if patient.labour_stage in ("active_first", "second_stage") else overdue_latent_min
    )
    last_time = ensure_utc(latest_obs.recorded_at) if latest_obs else None
    ref_time = last_time or ensure_utc(patient.admission_time)
    elapsed_min = int((now - ref_time).total_seconds() // 60) if ref_time else None
    is_overdue = bool(
        patient.status == "active" and elapsed_min is not None and elapsed_min > threshold
    )

    severities = {a.severity for a in active_alerts}
    categories = {a.category for a in active_alerts}
    if "critical" in severities or "critical_review" in categories:
        alert_level = "critical"
    elif active_alerts or is_overdue or (latest_obs and latest_obs.data_quality_status == "warning"):
        alert_level = "review"
    else:
        alert_level = "stable"

    # Deterministic urgency score for prioritisation
    urgency_score = 0
    for a in active_alerts:
        if a.severity == "critical":
            urgency_score += 50
        elif a.severity == "high":
            urgency_score += 25
        elif a.severity == "medium":
            urgency_score += 10
        else:
            urgency_score += 5
        if a.status == "active":
            urgency_score += 10
    if is_overdue:
        urgency_score += 15
    if patient.labour_stage == "second_stage":
        urgency_score += 10
    elif patient.labour_stage == "active_first":
        urgency_score += 5

    return PatientSummaryRow(
        id=patient.id,
        patient_identifier=patient.patient_identifier,
        display_label=patient.display_label,
        bed_number=patient.bed_number,
        labour_stage=patient.labour_stage,
        status=patient.status,
        admission_time=ensure_utc(patient.admission_time) or now,
        latest_fhr=latest_obs.fetal_heart_rate if latest_obs else None,
        latest_maternal_pulse=latest_obs.maternal_pulse if latest_obs else None,
        latest_systolic_bp=latest_obs.systolic_bp if latest_obs else None,
        latest_diastolic_bp=latest_obs.diastolic_bp if latest_obs else None,
        latest_cervical_dilation_cm=latest_obs.cervical_dilation_cm if latest_obs else None,
        last_observation_time=last_time,
        minutes_since_last_observation=elapsed_min,
        is_overdue=is_overdue,
        overdue_threshold_minutes=threshold,
        data_quality_status=latest_obs.data_quality_status if latest_obs else "no_data",
        current_alert_level=alert_level,
        active_alert_count=len(active_alerts),
        unacknowledged_alert_count=sum(1 for a in active_alerts if a.status == "active"),
        urgency_score=urgency_score,
        is_synthetic=patient.is_synthetic,
    )


def build_dashboard_data(db: Session) -> DashboardResponse:
    check_and_sync_overdue_alerts(db)
    cfg = get_clinical_config(db)["demo_alerts"]
    overdue_active_min = int(cfg["overdue_active_minutes"])
    overdue_latent_min = int(cfg["overdue_latent_minutes"])

    active_patients = db.query(Patient).filter(Patient.status == "active").all()
    summaries = [
        build_patient_summary(db, p, overdue_active_min, overdue_latent_min)
        for p in active_patients
    ]
    summaries.sort(key=lambda s: (-s.urgency_score, s.bed_number))

    active_alerts = db.query(Alert).filter(Alert.status != "resolved").all()
    unacknowledged_alerts = [a for a in active_alerts if a.status == "active"]
    acknowledged_alerts = [a for a in active_alerts if a.status == "acknowledged"]

    # Recent clinical events across active ward
    recent_ev_rows = (
        db.query(ClinicalEvent)
        .order_by(ClinicalEvent.occurred_at.desc())
        .limit(15)
        .all()
    )
    patient_lookup = {p.id: p for p in db.query(Patient).all()}
    recent_events: List[ClinicalEventOut] = []
    for ev in recent_ev_rows:
        p = patient_lookup.get(ev.patient_id)
        recent_events.append(
            ClinicalEventOut(
                id=ev.id,
                patient_id=ev.patient_id,
                patient_identifier=p.patient_identifier if p else None,
                bed_number=p.bed_number if p else None,
                event_type=ev.event_type,
                summary=ev.summary,
                details=ev.details or {},
                actor=ev.actor,
                occurred_at=ensure_utc(ev.occurred_at) or utc_now(),
                is_synthetic=ev.is_synthetic,
            )
        )

    # Trend charts from actual stored observations across top active patients (last 24 entries)
    active_ids = [p.id for p in active_patients]
    recent_obs = (
        db.query(Observation)
        .filter(Observation.patient_id.in_(active_ids) if active_ids else False)
        .order_by(Observation.recorded_at.desc())
        .limit(36)
        .all()
    )
    recent_obs.reverse()

    fhr_trends: List[Dict[str, Any]] = []
    maternal_trends: List[Dict[str, Any]] = []
    for obs in recent_obs:
        p = patient_lookup.get(obs.patient_id)
        ts = ensure_utc(obs.recorded_at)
        label = ts.strftime("%H:%M") if ts else ""
        pid = p.patient_identifier if p else obs.patient_id[:6]
        if obs.fetal_heart_rate is not None:
            fhr_trends.append(
                {
                    "time": label,
                    "timestamp": utc_isoformat(ts) if ts else "",
                    "patient_identifier": pid,
                    "fhr": obs.fetal_heart_rate,
                }
            )
        if obs.maternal_pulse is not None or obs.systolic_bp is not None:
            maternal_trends.append(
                {
                    "time": label,
                    "timestamp": utc_isoformat(ts) if ts else "",
                    "patient_identifier": pid,
                    "pulse": obs.maternal_pulse,
                    "systolic_bp": obs.systolic_bp,
                    "diastolic_bp": obs.diastolic_bp,
                }
            )

    metrics = {
        "total_active_patients": len(summaries),
        "patients_requiring_review": sum(1 for s in summaries if s.current_alert_level in ("critical", "review")),
        "critical_review_patients": sum(1 for s in summaries if s.current_alert_level == "critical"),
        "stable_patients": sum(1 for s in summaries if s.current_alert_level == "stable"),
        "critical_alerts": sum(1 for a in active_alerts if a.severity == "critical"),
        "active_alerts": len(active_alerts),
        "unacknowledged_alerts": len(unacknowledged_alerts),
        "acknowledged_alerts": len(acknowledged_alerts),
        "overdue_observations": sum(1 for s in summaries if s.is_overdue),
    }

    return DashboardResponse(
        prototype_notice="Research prototype — not for clinical decision-making. Synthetic demonstration data only.",
        generated_at=utc_now(),
        metrics=metrics,
        patients=summaries,
        recent_events=recent_events,
        fhr_trends=fhr_trends,
        maternal_trends=maternal_trends,
    )
