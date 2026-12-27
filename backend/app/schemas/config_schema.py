"""Typed schema for the editable threshold configuration.

The bounds below are TECHNICAL SANITY LIMITS that keep the configuration machine-usable (finite numbers of
the right type, positive intervals, min < max, urgent band inside critical band). They are NOT clinical
recommendations and do not endorse any threshold value. Values remain demonstration settings.
"""
from __future__ import annotations

from typing import Annotated, Any, Dict, List, Optional, Tuple

from pydantic import BaseModel, ConfigDict, Field, create_model

StrictInt = lambda lo, hi: Annotated[int, Field(strict=True, ge=lo, le=hi)]  # noqa: E731
StrictNum = lambda lo, hi: Annotated[float, Field(strict=True, ge=lo, le=hi, allow_inf_nan=False)]  # noqa: E731

# key -> (kind, lo, hi); kind is "int" or "float"
VALIDATION_SPEC: Dict[str, Tuple[str, float, float]] = {
    "fhr_min_bpm": ("int", 0, 400), "fhr_max_bpm": ("int", 0, 400),
    "pulse_min_bpm": ("int", 0, 400), "pulse_max_bpm": ("int", 0, 400),
    "sbp_min_mmhg": ("int", 0, 500), "sbp_max_mmhg": ("int", 0, 500),
    "dbp_min_mmhg": ("int", 0, 500), "dbp_max_mmhg": ("int", 0, 500),
    "temp_min_c": ("float", 0, 80), "temp_max_c": ("float", 0, 80),
    "dilation_min_cm": ("float", 0, 20), "dilation_max_cm": ("float", 0, 20),
    "contractions_min": ("int", 0, 60), "contractions_max": ("int", 0, 60),
    "contraction_duration_min_sec": ("int", 0, 3600), "contraction_duration_max_sec": ("int", 0, 3600),
    "duplicate_window_minutes": ("int", 0, 10080),
    "stale_observation_minutes": ("int", 1, 10080),
    "max_future_minutes": ("int", 0, 1440),
}
DEMO_ALERT_SPEC: Dict[str, Tuple[str, float, float]] = {
    "fhr_critical_low_bpm": ("int", 0, 400), "fhr_critical_high_bpm": ("int", 0, 400),
    "fhr_urgent_low_bpm": ("int", 0, 400), "fhr_urgent_high_bpm": ("int", 0, 400),
    "sbp_critical_high_mmhg": ("int", 0, 500), "dbp_critical_high_mmhg": ("int", 0, 500),
    "sbp_urgent_high_mmhg": ("int", 0, 500), "dbp_urgent_high_mmhg": ("int", 0, 500),
    "sbp_critical_low_mmhg": ("int", 0, 500),
    "pulse_urgent_high_bpm": ("int", 0, 400), "pulse_critical_high_bpm": ("int", 0, 400),
    "temp_urgent_high_c": ("float", 0, 80),
    "contractions_tachysystole_threshold": ("int", 0, 60),
    "overdue_active_minutes": ("int", 1, 10080), "overdue_latent_minutes": ("int", 1, 10080),
    "min_dilation_progress_hours": ("float", 0, 168),
}


def _build(name: str, spec: Dict[str, Tuple[str, float, float]]) -> type[BaseModel]:
    fields: Dict[str, Any] = {}
    for key, (kind, lo, hi) in spec.items():
        t = StrictInt(int(lo), int(hi)) if kind == "int" else StrictNum(float(lo), float(hi))
        fields[key] = (Optional[t], None)
    return create_model(name, __config__=ConfigDict(extra="forbid"), **fields)  # unknown keys -> 422


ValidationConfigPatch = _build("ValidationConfigPatch", VALIDATION_SPEC)
DemoAlertConfigPatch = _build("DemoAlertConfigPatch", DEMO_ALERT_SPEC)


class ClinicalConfigUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    validation: Optional[ValidationConfigPatch] = None  # type: ignore[valid-type]
    demo_alerts: Optional[DemoAlertConfigPatch] = None  # type: ignore[valid-type]
    reason: Optional[str] = Field(default=None, min_length=3, max_length=300)  # recorded in the version history


_PAIRS_MIN_MAX = [
    ("fhr_min_bpm", "fhr_max_bpm"), ("pulse_min_bpm", "pulse_max_bpm"), ("sbp_min_mmhg", "sbp_max_mmhg"),
    ("dbp_min_mmhg", "dbp_max_mmhg"), ("temp_min_c", "temp_max_c"), ("dilation_min_cm", "dilation_max_cm"),
    ("contractions_min", "contractions_max"), ("contraction_duration_min_sec", "contraction_duration_max_sec"),
]


def relation_errors(cfg: Dict[str, Dict[str, Any]]) -> List[str]:
    """Cross-field consistency of the MERGED configuration (not clinical correctness)."""
    errs: List[str] = []
    v, d = cfg["validation"], cfg["demo_alerts"]
    for lo, hi in _PAIRS_MIN_MAX:
        if not v[lo] < v[hi]:
            errs.append(f"validation.{lo} must be less than validation.{hi}")
    if not d["fhr_critical_low_bpm"] <= d["fhr_urgent_low_bpm"] < d["fhr_urgent_high_bpm"] <= d["fhr_critical_high_bpm"]:
        errs.append("demo_alerts FHR bands must satisfy critical_low <= urgent_low < urgent_high <= critical_high")
    for u, c in (("sbp_urgent_high_mmhg", "sbp_critical_high_mmhg"), ("dbp_urgent_high_mmhg", "dbp_critical_high_mmhg"),
                 ("pulse_urgent_high_bpm", "pulse_critical_high_bpm")):
        if not d[u] <= d[c]:
            errs.append(f"demo_alerts.{u} must not exceed demo_alerts.{c}")
    return errs
