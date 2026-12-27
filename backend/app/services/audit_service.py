"""Audit trail.

Semantics (audit schema v2)
---------------------------
* One row per mutation attempt that reached the service layer. ``outcome`` is success | rejected |
  conflict | error | duplicate.
* ``operation_id`` correlates every row produced by one HTTP request (header ``X-Operation-Id``) or
  one offline sync operation (the client's ``client_op_id``).
* ``actor`` is SELF-DECLARED text (``X-Actor`` header or request body). ``actor_identity`` records that
  fact explicitly (``self_declared``); it must never be presented as authenticated identity.
* ``before_values`` / ``after_values`` hold only allow-listed, minimised fields (see ``minimised_diff``).
  Free text, names and clinical notes are never copied into the audit log; for observation corrections
  only the names of changed fields are kept, because both observation rows are retained in full.
* Rows written with ``commit=False`` (the default inside ``atomic``) commit or roll back together with
  the clinical mutation, so a committed mutation always has its audit row and vice versa.
"""
from __future__ import annotations

from typing import Any, Dict, Iterable, Optional

from sqlalchemy.orm import Session

from app.core.time_utils import utc_now
from app.core.unit_of_work import commit_or_flush
from app.models.models import AuditLog

AUDIT_SCHEMA_VERSION = 2


def minimised_diff(
    before: Dict[str, Any], after: Dict[str, Any], allow: Iterable[str], flag_only: Iterable[str] = ()
) -> Dict[str, Any]:
    """Return {changed_fields, before, after}. Values are included only for ``allow`` fields; fields in
    ``flag_only`` are reported as changed without their values."""
    allow_set, flag_set = set(allow), set(flag_only)
    b: Dict[str, Any] = {}
    a: Dict[str, Any] = {}
    changed = []
    for key in sorted(set(before) | set(after)):
        if before.get(key) == after.get(key):
            continue
        if key in allow_set:
            b[key] = _plain(before.get(key))
            a[key] = _plain(after.get(key))
            changed.append(key)
        elif key in flag_set:
            changed.append(key)
    return {"changed_fields": changed, "before": b, "after": a}


def _plain(v: Any) -> Any:
    if hasattr(v, "isoformat"):
        return v.isoformat()
    return v


def write_audit(
    db: Session,
    *,
    actor: str,
    action: str,
    entity_type: Optional[str] = None,
    entity_id: Optional[str] = None,
    outcome: str = "success",
    details: Optional[Dict[str, Any]] = None,
    operation_id: Optional[str] = None,
    source: Optional[str] = "api",
    before: Optional[Dict[str, Any]] = None,
    after: Optional[Dict[str, Any]] = None,
    commit: bool = True,
) -> AuditLog:
    """Append an audit record. ``commit=True`` commits immediately unless inside ``atomic`` (then it only
    flushes, so the row shares the caller's transaction)."""
    row = AuditLog(
        occurred_at=utc_now(),
        actor=(actor or "unknown")[:64],
        action=action[:96],
        entity_type=entity_type,
        entity_id=entity_id,
        outcome=outcome,
        details=details or {},
        operation_id=(operation_id or None) and str(operation_id)[:64],
        source=source,
        actor_identity="self_declared",
        before_values=before,
        after_values=after,
        schema_version=AUDIT_SCHEMA_VERSION,
    )
    db.add(row)
    if commit:
        commit_or_flush(db)
    else:
        db.flush()
    return row
