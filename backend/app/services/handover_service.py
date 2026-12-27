from copy import deepcopy
from typing import Any, Dict, List, Optional
from sqlalchemy.orm import Session
from app.core.unit_of_work import commit_or_flush

from app.core.time_utils import ensure_utc, utc_isoformat, utc_now
from app.models.models import Alert, ClinicalEvent, FollowUpTask, Handover, Observation, Patient
from app.services.config_service import get_clinical_config


class HandoverStateError(ValueError):
    pass


def _format_patient_block(
    db: Session,
    patient: Patient,
    overdue_active_min: int,
    overdue_latent_min: int,
) -> Dict[str, Any]:
    now = utc_now()
    recent_observations = (
        db.query(Observation)
        .filter(Observation.patient_id == patient.id)
        .order_by(Observation.recorded_at.desc())
        .limit(3)
        .all()
    )
    latest_obs = recent_observations[0] if recent_observations else None
    active_alerts = (
        db.query(Alert)
        .filter(Alert.patient_id == patient.id, Alert.status != "resolved")
        .order_by(Alert.created_at.desc())
        .all()
    )
    recent_events = (
        db.query(ClinicalEvent)
        .filter(ClinicalEvent.patient_id == patient.id)
        .order_by(ClinicalEvent.occurred_at.desc())
        .limit(4)
        .all()
    )

    threshold = (
        overdue_active_min if patient.labour_stage in ("active_first", "second_stage") else overdue_latent_min
    )
    ref_ts = ensure_utc(latest_obs.recorded_at) if latest_obs else ensure_utc(patient.admission_time)
    elapsed_min = int((now - ref_ts).total_seconds() // 60) if ref_ts else 0
    is_overdue = elapsed_min > threshold

    pending_actions: List[str] = []
    unack = [a for a in active_alerts if a.status == "active"]
    if unack:
        pending_actions.append(f"Acknowledge and review {len(unack)} unacknowledged alert(s).")
    if is_overdue:
        pending_actions.append(f"Record overdue observation ({elapsed_min} min since last entry; limit {threshold} min).")
    if latest_obs and latest_obs.data_quality_status == "warning":
        pending_actions.append("Verify observation flagged with data-quality warning.")
    open_tasks = (
        db.query(FollowUpTask)
        .filter(FollowUpTask.patient_id == patient.id, FollowUpTask.status == "open")
        .order_by(FollowUpTask.due_at.asc(), FollowUpTask.created_at.desc())
        .all()
    )
    for task in open_tasks:
        due = f" due {utc_isoformat(ensure_utc(task.due_at))}" if task.due_at else ""
        pending_actions.append(f"{task.title} — owner: {task.owner}{due}")
    if not pending_actions:
        pending_actions.append(f"Continue routine monitoring (next observation due within {max(0, threshold - elapsed_min)} min).")

    obs_summary = None
    if latest_obs:
        obs_summary = {
            "recorded_at": utc_isoformat(ensure_utc(latest_obs.recorded_at)),
            "fetal_heart_rate": latest_obs.fetal_heart_rate,
            "maternal_pulse": latest_obs.maternal_pulse,
            "systolic_bp": latest_obs.systolic_bp,
            "diastolic_bp": latest_obs.diastolic_bp,
            "temperature_c": latest_obs.temperature_c,
            "contractions_per_10min": latest_obs.contractions_per_10min,
            "cervical_dilation_cm": latest_obs.cervical_dilation_cm,
            "amniotic_fluid": latest_obs.amniotic_fluid,
        }

    return {
        "patient_id": patient.id,
        "patient_identifier": patient.patient_identifier,
        "display_label": patient.display_label,
        "bed_number": patient.bed_number,
        "labour_stage": patient.labour_stage,
        "latest_observation": obs_summary,
        "recent_observations": [
            {
                "id": obs.id,
                "recorded_at": utc_isoformat(ensure_utc(obs.recorded_at)),
                "fetal_heart_rate": obs.fetal_heart_rate,
                "maternal_pulse": obs.maternal_pulse,
                "systolic_bp": obs.systolic_bp,
                "diastolic_bp": obs.diastolic_bp,
                "temperature_c": obs.temperature_c,
                "contractions_per_10min": obs.contractions_per_10min,
                "cervical_dilation_cm": obs.cervical_dilation_cm,
                "amniotic_fluid": obs.amniotic_fluid,
            }
            for obs in recent_observations
        ],
        "is_overdue": is_overdue,
        "minutes_since_last_observation": elapsed_min,
        "active_alerts": [
            {
                "id": a.id,
                "category": a.category,
                "severity": a.severity,
                "status": a.status,
                "triggering_observation": a.triggering_observation,
                "explanation": a.explanation,
                "created_at": utc_isoformat(ensure_utc(a.created_at)),
                "acknowledged_by": a.acknowledged_by,
                "acknowledged_at": utc_isoformat(ensure_utc(a.acknowledged_at)) if a.acknowledged_at else None,
            }
            for a in active_alerts
        ],
        "open_tasks": [
            {
                "id": task.id,
                "title": task.title,
                "description": task.description,
                "owner": task.owner,
                "status": task.status,
                "due_at": utc_isoformat(ensure_utc(task.due_at)) if task.due_at else None,
                "created_at": utc_isoformat(ensure_utc(task.created_at)),
                "alert_id": task.alert_id,
            }
            for task in open_tasks
        ],
        "recent_events": [
            {
                "occurred_at": utc_isoformat(ensure_utc(ev.occurred_at)),
                "event_type": ev.event_type,
                "summary": ev.summary,
            }
            for ev in recent_events
        ],
        "pending_actions": pending_actions,
    }


def build_handover_summary(
    db: Session,
    outgoing_staff_id: str,
    incoming_staff_id: str,
    patient_id: Optional[str] = None,
    save_draft: bool = True,
    shift_label: str = "Unspecified shift",
    handover_notes: Optional[str] = None,
    outstanding_actions: Optional[List[str]] = None,
) -> Handover:
    """
    Deterministic template-based shift handover generated strictly from stored DB records.
    """
    cfg = get_clinical_config(db)["demo_alerts"]
    overdue_active = int(cfg["overdue_active_minutes"])
    overdue_latent = int(cfg["overdue_latent_minutes"])

    query = db.query(Patient)
    if patient_id:
        query = query.filter(Patient.id == patient_id)
        scope = "patient"
    else:
        query = query.filter(Patient.status == "active")
        scope = "ward"

    patients = query.order_by(Patient.bed_number.asc()).all()
    blocks = [_format_patient_block(db, p, overdue_active, overdue_latent) for p in patients]

    # Sort blocks so highest acuity / most active alerts appear first in handover
    blocks.sort(
        key=lambda b: (
            -sum(1 for a in b["active_alerts"] if a["severity"] == "critical"),
            -sum(1 for a in b["active_alerts"] if a["severity"] == "high"),
            -int(b["is_overdue"]),
            b["bed_number"],
        )
    )

    now = utc_now()
    lines: List[str] = [
        "MATERNASENSE AI — DETERMINISTIC SHIFT HANDOVER SUMMARY (RESEARCH PROTOTYPE)",
        f"Generated At: {now.strftime('%Y-%m-%d %H:%M UTC')}",
        f"Shift: {shift_label}",
        f"Outgoing Staff: {outgoing_staff_id} | Incoming Staff: {incoming_staff_id}",
        f"Scope: {'Single Patient' if scope == 'patient' else 'Active Labour Ward'} ({len(blocks)} patient(s))",
        "Staff identities are self-declared demo identities, not authenticated accounts.",
        "Notice: Generated strictly from stored synthetic prototype database records.",
        "=" * 72,
    ]

    for b in blocks:
        obs = b["latest_observation"]
        obs_line = (
            f"FHR {obs['fetal_heart_rate'] or '-'} bpm | Pulse {obs['maternal_pulse'] or '-'} bpm | "
            f"BP {obs['systolic_bp'] or '-'}/{obs['diastolic_bp'] or '-'} mmHg | "
            f"Dilation {obs['cervical_dilation_cm'] if obs['cervical_dilation_cm'] is not None else '-'} cm | "
            f"Contractions {obs['contractions_per_10min'] if obs['contractions_per_10min'] is not None else '-'}/10m"
            if obs
            else "No observations recorded yet."
        )
        lines.append(
            f"\n[{b['patient_identifier']}] Bed {b['bed_number']} — Stage: {b['labour_stage'].replace('_', ' ').title()}"
            f" {'[OVERDUE]' if b['is_overdue'] else ''}"
        )
        lines.append(f"  Latest Vitals ({b['minutes_since_last_observation']}m ago): {obs_line}")
        if b["active_alerts"]:
            alert_txt = "; ".join(
                f"[{a['severity'].upper()}/{a['status']}] {a['triggering_observation']}"
                for a in b["active_alerts"]
            )
            lines.append(f"  Active Alerts: {alert_txt}")
        else:
            lines.append("  Active Alerts: None")
        if b["recent_events"]:
            ev_txt = "; ".join(ev["summary"] for ev in b["recent_events"][:2])
            lines.append(f"  Recent Events: {ev_txt}")
        lines.append(f"  Pending Actions: {' '.join(b['pending_actions'])}")

    actions = outstanding_actions or []
    if handover_notes:
        lines.extend(["", "Handover Notes:", handover_notes])
    if actions:
        lines.extend(["", "Outstanding Actions:"])
        lines.extend(f"- {action}" for action in actions)

    summary_text = "\n".join(lines)
    summary_data = {
        "generated_at": utc_isoformat(now),
        "shift_label": shift_label,
        "handover_notes": handover_notes,
        "outstanding_actions": actions,
        "patient_count": len(blocks),
        "overdue_count": sum(1 for b in blocks if b["is_overdue"]),
        "total_active_alerts": sum(len(b["active_alerts"]) for b in blocks),
        "patients": blocks,
    }

    handover = Handover(
        patient_id=patient_id,
        scope=scope,
        outgoing_staff_id=outgoing_staff_id,
        incoming_staff_id=incoming_staff_id,
        status="draft",
        summary_text=summary_text,
        summary_data=summary_data,
        is_synthetic=True,
    )
    if save_draft:
        db.add(handover)
        commit_or_flush(db)
        db.refresh(handover)
    return handover


def complete_handover(
    db: Session,
    handover: Handover,
    received_by: str,
    outgoing_staff_id: Optional[str] = None,
) -> Handover:
    if handover.status == "completed":
        raise HandoverStateError("Handover is already completed.")
    if outgoing_staff_id and outgoing_staff_id.strip() != handover.outgoing_staff_id:
        raise HandoverStateError("Outgoing staff identity cannot change after handover creation.")
    if received_by.strip() != handover.incoming_staff_id:
        raise HandoverStateError("Receipt must be confirmed by the self-declared incoming staff member.")
    handover.status = "completed"
    handover.received_by = received_by.strip()
    handover.received_at = utc_now()
    handover.completed_at = handover.received_at
    handover.confirmed_snapshot = deepcopy(handover.summary_data)

    target_patient_ids = (
        [handover.patient_id]
        if handover.patient_id
        else [p["patient_id"] for p in handover.summary_data.get("patients", [])]
    )
    for pid in target_patient_ids:
        db.add(
            ClinicalEvent(
                patient_id=pid,
                event_type="handover",
                summary=f"Shift handover receipt confirmed ({handover.outgoing_staff_id} -> {handover.incoming_staff_id})",
                details={"handover_id": handover.id, "scope": handover.scope},
                actor=handover.received_by,
                occurred_at=handover.received_at,
                is_synthetic=True,
            )
        )

    commit_or_flush(db)
    db.refresh(handover)
    return handover
