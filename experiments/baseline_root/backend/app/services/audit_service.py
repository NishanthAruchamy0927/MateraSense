from typing import Any, Dict, Optional

from sqlalchemy.orm import Session

from app.core.time_utils import utc_now
from app.models.models import AuditLog


def write_audit(
    db: Session,
    *,
    actor: str,
    action: str,
    entity_type: Optional[str] = None,
    entity_id: Optional[str] = None,
    outcome: str = "success",
    details: Optional[Dict[str, Any]] = None,
    commit: bool = True,
) -> AuditLog:
    """Append an audit record. Never include clinical values in ``details`` - identifiers and
    transition metadata only."""
    row = AuditLog(
        occurred_at=utc_now(),
        actor=(actor or "unknown")[:64],
        action=action[:96],
        entity_type=entity_type,
        entity_id=entity_id,
        outcome=outcome,
        details=details or {},
    )
    db.add(row)
    if commit:
        db.commit()
    return row
