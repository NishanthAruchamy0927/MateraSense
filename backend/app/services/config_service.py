"""Threshold configuration with validation and an append-only version history.

* Every change (update or reset) is validated on the MERGED configuration, then written together with a
  ``ConfigVersion`` row in the caller's transaction (see ``unit_of_work.atomic``).
* ``current_config_version`` is the version number stamped on observations/alerts so a rule output can be
  traced to the exact thresholds in force. Version 0 means the built-in defaults (no row exists).
* ``changed_by`` is self-declared text, never authenticated identity.
"""
from __future__ import annotations

import hashlib
import json
from copy import deepcopy
from typing import Any, Dict, List, Optional

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.config import DEFAULT_CLINICAL_CONFIG
from app.core.time_utils import utc_now
from app.core.unit_of_work import commit_or_flush
from app.models.models import ConfigVersion, SystemSetting
from app.schemas.config_schema import relation_errors

CLINICAL_CONFIG_KEY = "clinical_thresholds"


class ConfigRejected(Exception):
    def __init__(self, errors: List[str]):
        super().__init__("; ".join(errors))
        self.errors = errors


def get_clinical_config(db: Session) -> Dict[str, Any]:
    row = db.query(SystemSetting).filter(SystemSetting.key == CLINICAL_CONFIG_KEY).first()
    if not row or not isinstance(row.value_json, dict):
        return deepcopy(DEFAULT_CLINICAL_CONFIG)

    merged = deepcopy(DEFAULT_CLINICAL_CONFIG)
    if "validation" in row.value_json and isinstance(row.value_json["validation"], dict):
        merged["validation"].update(row.value_json["validation"])
    if "demo_alerts" in row.value_json and isinstance(row.value_json["demo_alerts"], dict):
        merged["demo_alerts"].update(row.value_json["demo_alerts"])
    return merged


def current_config_version(db: Session) -> int:
    v = db.query(func.max(ConfigVersion.version)).scalar()
    return int(v or 0)


def config_hash(cfg: Dict[str, Any]) -> str:
    canonical = json.dumps({k: cfg[k] for k in ("validation", "demo_alerts")}, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode()).hexdigest()


def _changed(before: Dict[str, Any], after: Dict[str, Any]) -> List[str]:
    return sorted(f"{sec}.{k}" for sec in ("validation", "demo_alerts") for k, v in after[sec].items() if before[sec].get(k) != v)


def _write(db: Session, cfg: Dict[str, Any], before: Dict[str, Any], *, actor: str, reason: Optional[str],
           kind: str, operation_id: Optional[str]) -> ConfigVersion:
    row = db.query(SystemSetting).filter(SystemSetting.key == CLINICAL_CONFIG_KEY).first()
    if row:
        row.value_json = cfg
    else:
        db.add(SystemSetting(key=CLINICAL_CONFIG_KEY, value_json=cfg))
    prev = current_config_version(db)
    ver = ConfigVersion(
        previous_version=prev, config={k: cfg[k] for k in ("validation", "demo_alerts")}, config_sha256=config_hash(cfg),
        changed_by=(actor or "unknown")[:64], reason=reason, change_kind=kind, changed_fields=_changed(before, cfg),
        operation_id=operation_id, effective_at=utc_now(),
    )
    db.add(ver)
    commit_or_flush(db)
    return ver


def update_clinical_config(
    db: Session,
    validation: Dict[str, Any] | None = None,
    demo_alerts: Dict[str, Any] | None = None,
    *,
    actor: str = "unknown",
    reason: Optional[str] = None,
    operation_id: Optional[str] = None,
) -> Dict[str, Any]:
    before = get_clinical_config(db)
    current = deepcopy(before)
    for section, patch in (("validation", validation), ("demo_alerts", demo_alerts)):
        for k, v in (patch or {}).items():
            if k not in current[section]:
                raise ConfigRejected([f"Unknown {section} key: {k}"])
            current[section][k] = v
    errs = relation_errors(current)
    if errs:
        raise ConfigRejected(errs)
    if current == before:
        return current  # no-op: no version created
    _write(db, current, before, actor=actor, reason=reason, kind="update", operation_id=operation_id)
    return current


def reset_clinical_config(db: Session, *, actor: str = "unknown", reason: Optional[str] = None,
                          operation_id: Optional[str] = None) -> Dict[str, Any]:
    before = get_clinical_config(db)
    default_cfg = deepcopy(DEFAULT_CLINICAL_CONFIG)
    _write(db, default_cfg, before, actor=actor, reason=reason, kind="reset", operation_id=operation_id)
    return default_cfg


def config_history(db: Session, limit: int = 50, offset: int = 0) -> List[ConfigVersion]:
    return db.query(ConfigVersion).order_by(ConfigVersion.version.desc()).offset(offset).limit(limit).all()
