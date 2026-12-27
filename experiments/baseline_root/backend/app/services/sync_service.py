"""Idempotent processing of operations queued by the offline-first browser client.

Conflict policy (documented in docs/OFFLINE_AND_SYNC.md)
---------------------------------------------------------
* Every queued operation carries a client-generated ``client_op_id``. The server records a
  receipt for each; re-sending an operation returns the stored result and applies nothing twice.
* ``observation.create`` is append-only. Observations never overwrite anything, so they cannot
  conflict with another device's data. If validation rejects one (a hard error, or warnings that
  need confirmation) it is reported as ``rejected`` and kept in the client's queue for review -
  never dropped. Rejections are not receipted, so after the user confirms warnings the same
  operation can be resent.
* ``alert.acknowledge`` / ``alert.resolve`` are state transitions and the SERVER IS AUTHORITATIVE.
  If the alert is no longer in a state the transition is valid from (someone else already
  acknowledged/resolved it), the operation is reported as ``conflict``; nothing is overwritten.
* ``handover.create`` is append-only: a handover created offline is stored as a new record, flagged
  as client-generated.
* Operations in a batch are processed in the order given, each in its own transaction.
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional

from pydantic import ValidationError
from sqlalchemy.orm import Session

from app.core.time_utils import ensure_utc, utc_isoformat, utc_now
from app.models.models import Alert, ClinicalEvent, Handover, Patient, SyncReceipt
from app.schemas.schemas import ObservationCreate
from app.services.alert_engine import AlertStateError, acknowledge_alert, resolve_alert
from app.services.audit_service import write_audit
from app.services.observation_service import ObservationRejected, record_observation

SUPPORTED_OPS = {"observation.create", "alert.acknowledge", "alert.resolve", "handover.create"}


def _result(status: str, detail: str, **extra: Any) -> Dict[str, Any]:
    return {"status": status, "detail": detail, **extra}


def _clamp_past(dt, now):
    dt = ensure_utc(dt)
    if dt is None or dt > now:
        return now
    return dt


def _apply_observation(db: Session, op: Dict[str, Any]) -> Dict[str, Any]:
    payload = dict(op["payload"])
    patient_id = payload.pop("patient_id", None)
    patient = db.query(Patient).filter(Patient.id == patient_id).first() if patient_id else None
    if not patient:
        return _result("rejected", "Patient not found on the server; observation kept for review.")
    try:
        data = ObservationCreate(**payload)
    except ValidationError as exc:
        return _result("rejected", "Observation payload is malformed.", errors=exc.errors(include_url=False, include_input=False, include_context=False))
    try:
        obs, validation, alerts = record_observation(db, patient, data)
    except ObservationRejected as exc:
        return _result("rejected", exc.message, validation=exc.validation.model_dump())
    return _result(
        "applied", "Observation recorded.",
        observation_id=obs.id, patient_id=patient.id, generated_alert_ids=[a.id for a in alerts],
    )


def _apply_alert_transition(db: Session, op: Dict[str, Any], kind: str) -> Dict[str, Any]:
    payload = op["payload"]
    alert = db.query(Alert).filter(Alert.id == payload.get("alert_id")).first()
    if not alert:
        return _result("rejected", "Alert not found on the server.")
    now = utc_now()
    at = _clamp_past(op.get("queued_at"), now)
    actor = str(payload.get("actor") or "unknown")[:64]
    extra = {"offline_queued_at": utc_isoformat(at), "synced_at": utc_isoformat(now), "via": "offline_sync"}
    try:
        if kind == "acknowledge":
            acknowledge_alert(db, alert, actor, at=at, extra=extra)
        else:
            resolve_alert(db, alert, actor, payload.get("notes"), at=at, extra=extra)
    except AlertStateError as exc:
        return _result(
            "conflict",
            f"{exc.message} The server state was kept; nothing was overwritten.",
            alert_id=alert.id,
            server_status=exc.current_status,
            server_acknowledged_by=alert.acknowledged_by,
            server_resolved_by=alert.resolved_by,
            client_expected_status=op.get("base_status"),
        )
    return _result("applied", f"Alert {kind}d.", alert_id=alert.id, server_status=alert.status)


def _apply_handover(db: Session, op: Dict[str, Any]) -> Dict[str, Any]:
    p = op["payload"]
    outgoing = str(p.get("outgoing_staff_id") or "").strip()
    incoming = str(p.get("incoming_staff_id") or "").strip()
    text = str(p.get("summary_text") or "")
    if len(outgoing) < 2 or len(incoming) < 2 or not text:
        return _result("rejected", "Handover payload is incomplete.")
    patient_id: Optional[str] = p.get("patient_id") or None
    if patient_id and not db.query(Patient).filter(Patient.id == patient_id).first():
        return _result("rejected", "Patient not found on the server.")
    now = utc_now()
    data = dict(p.get("summary_data") or {})
    data.update(source="offline_client", generated_offline=True, synced_at=utc_isoformat(now))
    h = Handover(
        patient_id=patient_id,
        scope="patient" if patient_id else "ward",
        outgoing_staff_id=outgoing[:64],
        incoming_staff_id=incoming[:64],
        status="completed",
        summary_text=text,
        summary_data=data,
        completed_at=_clamp_past(p.get("completed_at") or op.get("queued_at"), now),
        created_at=_clamp_past(op.get("queued_at"), now),
        is_synthetic=True,
    )
    db.add(h)
    db.flush()
    targets = [patient_id] if patient_id else [x.get("patient_id") for x in data.get("patients", []) if x.get("patient_id")]
    known = {pid for (pid,) in db.query(Patient.id).filter(Patient.id.in_(targets)).all()} if targets else set()
    for pid in targets:
        if pid in known:
            db.add(ClinicalEvent(
                patient_id=pid, event_type="handover",
                summary=f"Shift handover completed offline ({outgoing} -> {incoming})",
                details={"handover_id": h.id, "scope": h.scope, "via": "offline_sync"},
                actor=outgoing[:64], occurred_at=h.completed_at, is_synthetic=True,
            ))
    db.commit()
    return _result("applied", "Handover stored.", handover_id=h.id)


def process_batch(db: Session, device_id: str, operations: List[Dict[str, Any]], actor: str) -> List[Dict[str, Any]]:
    results: List[Dict[str, Any]] = []
    for op in operations:
        op_id = op["client_op_id"]
        existing = db.query(SyncReceipt).filter(SyncReceipt.client_op_id == op_id).first()
        if existing:
            results.append({"client_op_id": op_id, **existing.result, "status": "duplicate",
                            "original_status": existing.status})
            continue
        try:
            if op["op_type"] == "observation.create":
                res = _apply_observation(db, op)
            elif op["op_type"] == "alert.acknowledge":
                res = _apply_alert_transition(db, op, "acknowledge")
            elif op["op_type"] == "alert.resolve":
                res = _apply_alert_transition(db, op, "resolve")
            elif op["op_type"] == "handover.create":
                res = _apply_handover(db, op)
            else:  # defensive: schema already restricts this
                res = _result("rejected", "Unsupported operation type.")
        except Exception as exc:  # isolate failures: one bad op must not lose the rest
            db.rollback()
            res = _result("error", f"Server error while applying operation ({type(exc).__name__}).")
            write_audit(db, actor=actor, action=f"sync.{op['op_type']}", outcome="error",
                        details={"client_op_id": op_id, "device_id": device_id})
            results.append({"client_op_id": op_id, **res})
            continue  # transient errors are NOT receipted so the client may retry

        # A rejected operation changed nothing on the server, so it is NOT receipted: the user may
        # correct or confirm it and resend under the same id. Applied and conflict outcomes ARE
        # receipted so a replay can never apply twice or silently drop a conflict.
        if res["status"] != "rejected":
            db.add(SyncReceipt(client_op_id=op_id, device_id=device_id[:64], op_type=op["op_type"],
                               status=res["status"], result=res, queued_at=ensure_utc(op.get("queued_at"))))
            db.commit()
        write_audit(db, actor=actor, action=f"sync.{op['op_type']}",
                    entity_type=op["op_type"].split(".")[0], entity_id=res.get("observation_id") or res.get("alert_id") or res.get("handover_id"),
                    outcome=res["status"] if res["status"] != "applied" else "success",
                    details={"client_op_id": op_id, "device_id": device_id})
        results.append({"client_op_id": op_id, **res})
    return results
