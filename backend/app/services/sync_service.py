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

import logging
import threading
from typing import Any, Dict, List, Optional
import hashlib
import json

from fastapi.encoders import jsonable_encoder
from pydantic import ValidationError
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.time_utils import ensure_utc, utc_isoformat, utc_now
from app.core.unit_of_work import atomic
from app.models.models import Alert, ClinicalEvent, Handover, Observation, Patient, SyncReceipt
from app.schemas.schemas import ObservationCorrectionCreate, ObservationCreate
from app.services.alert_engine import AlertStateError, acknowledge_alert, resolve_alert
from app.services.audit_service import write_audit
from app.services.observation_service import ObservationRejected, record_correction, record_observation

SUPPORTED_OPS = {"observation.create", "observation.correct", "alert.acknowledge", "alert.resolve", "handover.create"}
logger = logging.getLogger(__name__)
_sync_lock = threading.RLock()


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
    unexpected = sorted(set(payload) - set(ObservationCreate.model_fields))
    if unexpected:
        return _result("rejected", "Observation payload contains unsupported fields.", fields=unexpected)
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


def _apply_observation_correction(db: Session, op: Dict[str, Any]) -> Dict[str, Any]:
    payload = dict(op["payload"])
    patient_id = payload.pop("patient_id", None)
    original_id = payload.pop("observation_id", None)
    unexpected = sorted(set(payload) - set(ObservationCorrectionCreate.model_fields))
    if unexpected:
        return _result("rejected", "Correction payload contains unsupported fields.", fields=unexpected)
    original = db.query(Observation).filter(Observation.id == original_id).first() if original_id else None
    if not original:
        return _result("rejected", "Original observation not found on the server; correction kept for review.")
    if not patient_id or original.patient_id != patient_id:
        return _result("rejected", "Correction patient does not match the original observation.")
    patient = db.query(Patient).filter(Patient.id == patient_id).first()
    if not patient:
        return _result("rejected", "Patient not found on the server.")
    try:
        data = ObservationCorrectionCreate(**payload)
    except ValidationError as exc:
        return _result(
            "rejected",
            "Correction payload is malformed.",
            errors=exc.errors(include_url=False, include_input=False, include_context=False),
        )
    try:
        corrected, validation, alerts = record_correction(db, patient, original, data)
    except ObservationRejected as exc:
        return _result("rejected", exc.message, validation=exc.validation.model_dump())
    return _result(
        "applied",
        "Observation correction recorded as a separate history row.",
        observation_id=corrected.id,
        patient_id=patient.id,
        corrects_observation_id=original.id,
        generated_alert_ids=[alert.id for alert in alerts],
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
        status="draft",
        summary_text=text,
        summary_data=data,
        completed_at=None,
        created_at=_clamp_past(op.get("queued_at"), now),
        is_synthetic=True,
    )
    db.add(h)
    db.flush()
    db.flush()
    return _result("applied", "Offline handover draft stored; incoming staff receipt is still required.", handover_id=h.id)


def _audit_op(db: Session, actor: str, op: Dict[str, Any], device_id: str, res: Dict[str, Any], *, commit: bool) -> None:
    write_audit(
        db, actor=actor, action=f"sync.{op['op_type']}",
        entity_type=op["op_type"].split(".")[0],
        entity_id=res.get("observation_id") or res.get("alert_id") or res.get("handover_id"),
        outcome=res["status"] if res["status"] != "applied" else "success",
        details={"client_op_id": op["client_op_id"], "device_id": device_id,
                 "payload_version": op.get("payload_version", 1),
                 "payload_hash": canonical_payload_hash(op)},
        operation_id=op["client_op_id"], source="offline_sync", commit=commit,
    )


def _apply(db: Session, op: Dict[str, Any]) -> Dict[str, Any]:
    if op["op_type"] == "observation.create":
        return _apply_observation(db, op)
    if op["op_type"] == "observation.correct":
        return _apply_observation_correction(db, op)
    if op["op_type"] == "alert.acknowledge":
        return _apply_alert_transition(db, op, "acknowledge")
    if op["op_type"] == "alert.resolve":
        return _apply_alert_transition(db, op, "resolve")
    if op["op_type"] == "handover.create":
        return _apply_handover(db, op)
    return _result("rejected", "Unsupported operation type.")  # defensive: schema already restricts this


class _ConcurrentWinner(Exception):
    """Another request committed this client_op_id while we were validating; discard our attempt."""

    def __init__(self, receipt: "SyncReceipt"):
        self.receipt = receipt


def canonical_payload_hash(op: Dict[str, Any]) -> str:
    version = op.get("payload_version", 1)
    canonical = json.dumps(jsonable_encoder({
        "payload_version": version, "payload": op.get("payload", {}),
    }), sort_keys=True,
                           separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def _duplicate(existing: SyncReceipt, op: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    if op is not None:
        if existing.op_type != op["op_type"]:
            return {
                "client_op_id": existing.client_op_id,
                "status": "conflict",
                "detail": "The operation ID was already received for a different operation type.",
                "original_status": existing.status,
                "payload_mismatch": True,
            }
        incoming_hash = canonical_payload_hash(op)
        original_hash = getattr(existing, "payload_hash", None)
        if not original_hash or incoming_hash != original_hash:
            return {
                "client_op_id": existing.client_op_id,
                "status": "conflict",
                "detail": (
                    "The original receipt has no payload fingerprint; the retry cannot be verified."
                    if not original_hash else
                    "The operation ID was already received with a different payload. Investigate before retrying."
                ),
                "original_status": existing.status,
                "payload_mismatch": True,
            }
    return {"client_op_id": existing.client_op_id, **existing.result, "status": "duplicate",
            "original_status": existing.status,
            "received_at": utc_isoformat(existing.received_at or existing.processed_at)}


def process_batch(db: Session, device_id: str, operations: List[Dict[str, Any]], actor: str) -> List[Dict[str, Any]]:
    """Serialize this process's SQLite sync writers; DB constraints remain the cross-process guard."""
    with _sync_lock:
        return _process_batch(db, device_id, operations, actor)


def _process_batch(db: Session, device_id: str, operations: List[Dict[str, Any]], actor: str) -> List[Dict[str, Any]]:
    """Each operation is ONE database transaction containing: the clinical mutation, any alerts/events it
    generates, the idempotency receipt, and the audit row. Either all of them are committed or none are.

    Consequence (the crash window of the previous design is closed): there is no state in which the
    clinical change is committed but its receipt is not, so a retry can never apply an operation twice.
    This is a single-database transaction, not a distributed one; the browser queue is released only after
    the server's response is processed (see frontend sync client).
    """
    results: List[Dict[str, Any]] = []
    for op in operations:
        op_id = op["client_op_id"]
        payload_version = op.get("payload_version", 1)
        payload_hash = canonical_payload_hash(op)
        try:
            existing = db.query(SyncReceipt).filter(SyncReceipt.client_op_id == op_id).first()
        except Exception:
            db.rollback()
            logger.exception("Could not read sync receipt for operation %s", op_id)
            results.append({"client_op_id": op_id, **_result(
                "retryable_error", "Temporary storage failure while processing operation; retry with the same operation ID."
            )})
            continue
        if existing:
            results.append(_duplicate(existing, op))
            continue
        received_at = utc_now()
        if payload_version != 1:
            results.append({"client_op_id": op_id, **_result(
                "rejected", f"Unsupported payload version: {payload_version}. This operation was not applied.",
                received_at=utc_isoformat(received_at),
            )})
            continue
        try:
            with atomic(db):
                res = _apply(db, op)
                if res["status"] == "rejected":
                    # A concurrent replay of the same op may have committed between our receipt check and our
                    # validation (which then sees its observation). Report that as a duplicate, not a rejection.
                    winner = db.query(SyncReceipt).filter(SyncReceipt.client_op_id == op_id).first()
                    if winner:
                        raise _ConcurrentWinner(winner)
                # Rejected operations changed nothing and are NOT receipted, so the user may correct or
                # confirm and resend under the same id. Applied and conflict outcomes ARE receipted.
                res["received_at"] = utc_isoformat(received_at)
                if res["status"] != "rejected":
                    db.add(SyncReceipt(client_op_id=op_id, device_id=device_id[:64], op_type=op["op_type"],
                                       status=res["status"], result=res,
                                       queued_at=ensure_utc(op.get("queued_at")),
                                       payload_version=payload_version,
                                       payload_hash=payload_hash,
                                       received_at=received_at,
                                       processed_at=received_at,
                                       observation_id=res.get("observation_id")))
                _audit_op(db, actor, op, device_id, res, commit=False)
            results.append({"client_op_id": op_id, **res})
        except _ConcurrentWinner as cw:
            results.append(_duplicate(cw.receipt, op))
        except IntegrityError:
            # Another request committed the same client_op_id first: our whole attempt rolled back.
            winner = db.query(SyncReceipt).filter(SyncReceipt.client_op_id == op_id).first()
            if winner:
                results.append(_duplicate(winner, op))
            else:
                logger.exception("Sync operation %s failed a database constraint", op_id)
                results.append({"client_op_id": op_id, **_result(
                    "retryable_error", "Temporary storage failure while processing operation; retry with the same operation ID."
                )})
        except Exception:  # isolate failures: one bad op must not lose the rest
            logger.exception("Sync operation %s failed before its receipt committed", op_id)
            res = _result(
                "retryable_error", "Temporary server failure while processing operation; retry with the same operation ID."
            )
            try:  # best effort, in its own transaction; its failure must not abort the batch
                with atomic(db):
                    _audit_op(db, actor, op, device_id, res, commit=False)
            except Exception:
                db.rollback()
            results.append({"client_op_id": op_id, **res})  # transient: NOT receipted, client may retry
    return results
