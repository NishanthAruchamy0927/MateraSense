from copy import deepcopy
from typing import Any, Dict
from sqlalchemy.orm import Session

from app.core.config import DEFAULT_CLINICAL_CONFIG
from app.models.models import SystemSetting

CLINICAL_CONFIG_KEY = "clinical_thresholds"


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


def update_clinical_config(
    db: Session,
    validation: Dict[str, Any] | None = None,
    demo_alerts: Dict[str, Any] | None = None,
) -> Dict[str, Any]:
    current = get_clinical_config(db)
    if validation:
        for k, v in validation.items():
            if k in current["validation"]:
                current["validation"][k] = v
    if demo_alerts:
        for k, v in demo_alerts.items():
            if k in current["demo_alerts"]:
                current["demo_alerts"][k] = v

    row = db.query(SystemSetting).filter(SystemSetting.key == CLINICAL_CONFIG_KEY).first()
    if row:
        row.value_json = current
    else:
        row = SystemSetting(key=CLINICAL_CONFIG_KEY, value_json=current)
        db.add(row)
    db.commit()
    db.refresh(row)
    return current


def reset_clinical_config(db: Session) -> Dict[str, Any]:
    default_cfg = deepcopy(DEFAULT_CLINICAL_CONFIG)
    row = db.query(SystemSetting).filter(SystemSetting.key == CLINICAL_CONFIG_KEY).first()
    if row:
        row.value_json = default_cfg
    else:
        row = SystemSetting(key=CLINICAL_CONFIG_KEY, value_json=default_cfg)
        db.add(row)
    db.commit()
    return default_cfg
