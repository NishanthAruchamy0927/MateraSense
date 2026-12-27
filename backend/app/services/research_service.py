"""Transparent research-oriented observation analysis (EXPERIMENTAL, NOT VALIDATED).

What this is
------------
A deterministic, fully inspectable descriptive analysis of one patient's *stored* observations:

* data completeness (expected vs recorded observations and gaps, using the configured demo
  observation interval),
* plain least-squares trend descriptors per parameter (slope per hour, first/last/min/max),
* a rule trace showing exactly which configurable *demonstration* thresholds the latest
  observation crossed (same comparisons as the demo alert engine).

What this is NOT
----------------
* It is not a trained model; no dataset exists in this project and none has been fabricated.
* It does not produce a risk score, probability, diagnosis, triage category or recommendation.
* Thresholds come from the editable demonstration configuration, not from clinical guidance.
* It has not been clinically validated. Output must not influence patient care.
"""
from __future__ import annotations

from datetime import timedelta
from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session

from app.core.time_utils import ensure_utc, utc_isoformat, utc_now
from app.models.models import Alert, Observation, Patient
from app.services.config_service import get_clinical_config

MODEL_INFO = {
    "id": "descriptive-trace-v0",
    "kind": "Transparent descriptive analysis (no learned model)",
    "trained": False,
    "validated": False,
    "training_data": "None. No dataset has been used; none has been fabricated.",
    "threshold_source": "Editable demonstration configuration (Settings); not clinical guidance.",
}

LIMITATIONS = [
    "Experimental research output. Not a validated clinical alarm, score or diagnosis.",
    "Thresholds are demonstration values and have not been established as safe clinical thresholds.",
    "Trend slopes are descriptive statistics over sparse manual observations and are sensitive to timing and noise.",
    "Missing observations are reported as gaps; absence of data is not evidence of normal findings.",
    "Must not be used to diagnose, triage or make decisions about patient care.",
]

TREND_PARAMS = [
    ("fetal_heart_rate", "Fetal heart rate", "bpm"),
    ("maternal_pulse", "Maternal pulse", "bpm"),
    ("systolic_bp", "Systolic BP", "mmHg"),
    ("diastolic_bp", "Diastolic BP", "mmHg"),
    ("temperature_c", "Temperature", "°C"),
    ("contractions_per_10min", "Contractions per 10 min", "/10 min"),
    ("cervical_dilation_cm", "Cervical dilation", "cm"),
]

# (parameter attribute, label, operator, config key, level)
RULES = [
    ("fetal_heart_rate", "FHR", "<", "fhr_critical_low_bpm", "critical"),
    ("fetal_heart_rate", "FHR", ">", "fhr_critical_high_bpm", "critical"),
    ("fetal_heart_rate", "FHR", "<", "fhr_urgent_low_bpm", "high"),
    ("fetal_heart_rate", "FHR", ">", "fhr_urgent_high_bpm", "high"),
    ("systolic_bp", "Systolic BP", ">=", "sbp_critical_high_mmhg", "critical"),
    ("diastolic_bp", "Diastolic BP", ">=", "dbp_critical_high_mmhg", "critical"),
    ("systolic_bp", "Systolic BP", "<=", "sbp_critical_low_mmhg", "critical"),
    ("systolic_bp", "Systolic BP", ">=", "sbp_urgent_high_mmhg", "high"),
    ("diastolic_bp", "Diastolic BP", ">=", "dbp_urgent_high_mmhg", "high"),
    ("maternal_pulse", "Maternal pulse", ">=", "pulse_critical_high_bpm", "critical"),
    ("maternal_pulse", "Maternal pulse", ">=", "pulse_urgent_high_bpm", "high"),
    ("temperature_c", "Temperature", ">=", "temp_urgent_high_c", "high"),
    ("contractions_per_10min", "Contractions", ">=", "contractions_tachysystole_threshold", "high"),
]


def _compare(value: float, op: str, threshold: float) -> bool:
    return {
        "<": value < threshold,
        ">": value > threshold,
        "<=": value <= threshold,
        ">=": value >= threshold,
    }[op]


def _slope_per_hour(points: List[tuple]) -> Optional[float]:
    """Ordinary least-squares slope of value against time (hours)."""
    n = len(points)
    if n < 3:
        return None
    t0 = points[0][0]
    xs = [(t - t0).total_seconds() / 3600.0 for t, _ in points]
    ys = [float(v) for _, v in points]
    mx = sum(xs) / n
    my = sum(ys) / n
    denom = sum((x - mx) ** 2 for x in xs)
    if denom == 0:
        return None
    return sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / denom


def build_research_assessment(db: Session, patient: Patient, window_hours: int = 6) -> Dict[str, Any]:
    cfg = get_clinical_config(db)["demo_alerts"]
    now = utc_now()
    start = now - timedelta(hours=window_hours)

    stage_active = patient.labour_stage in ("active_first", "second_stage")
    interval_key = "overdue_active_minutes" if stage_active else "overdue_latent_minutes"
    interval_min = int(cfg[interval_key])

    all_obs: List[Observation] = (
        db.query(Observation)
        .filter(Observation.patient_id == patient.id)
        .order_by(Observation.recorded_at.asc())
        .all()
    )
    # A correction supersedes the row it corrects; counting both would double-count one measurement and
    # bias coverage and trend slopes. Originals are retained in storage and simply not analysed.
    superseded_ids = {o.corrects_observation_id for o in all_obs if o.corrects_observation_id}
    superseded_excluded = sum(1 for o in all_obs if o.id in superseded_ids)
    all_obs = [o for o in all_obs if o.id not in superseded_ids]
    window_obs = [o for o in all_obs if (ensure_utc(o.recorded_at) or now) >= start]

    # ---- data completeness -------------------------------------------------
    gaps: List[Dict[str, Any]] = []
    timeline = [ensure_utc(o.recorded_at) for o in window_obs]
    anchor = [start] if not timeline else []
    prev = None
    for ts in anchor + timeline + [now]:
        if prev is not None:
            minutes = (ts - prev).total_seconds() / 60.0
            if minutes > interval_min:
                gaps.append(
                    {"from": utc_isoformat(prev), "to": utc_isoformat(ts), "minutes": round(minutes),
                     "open_ended": ts == now}
                )
        prev = ts
    coverage = {}
    for attr, label, unit in TREND_PARAMS:
        recorded = sum(1 for o in window_obs if getattr(o, attr) is not None)
        coverage[attr] = {"label": label, "recorded": recorded, "of": len(window_obs),
                          "missing": len(window_obs) - recorded}

    # ---- trends --------------------------------------------------------------
    trends = []
    for attr, label, unit in TREND_PARAMS:
        pts = [(ensure_utc(o.recorded_at), getattr(o, attr)) for o in window_obs if getattr(o, attr) is not None]
        entry: Dict[str, Any] = {"parameter": attr, "label": label, "unit": unit, "n": len(pts)}
        if len(pts) >= 3:
            vals = [float(v) for _, v in pts]
            slope = _slope_per_hour(pts)
            entry.update(
                insufficient_data=False,
                first=vals[0], last=vals[-1], change=round(vals[-1] - vals[0], 2),
                minimum=min(vals), maximum=max(vals),
                slope_per_hour=None if slope is None else round(slope, 3),
            )
        else:
            entry.update(insufficient_data=True,
                         note="At least 3 recorded values in the window are needed for a trend descriptor.")
        entry["points"] = [{"t": utc_isoformat(t), "v": v} for t, v in pts]
        trends.append(entry)

    # ---- rule trace on latest observation -------------------------------------
    latest = all_obs[-1] if all_obs else None
    trace: List[Dict[str, Any]] = []
    if latest:
        for attr, label, op, key, level in RULES:
            observed = getattr(latest, attr)
            threshold = cfg[key]
            trace.append(
                {
                    "parameter": label,
                    "observed": observed,
                    "comparison": f"{op} {threshold}",
                    "rule_key": key,
                    "threshold": threshold,
                    "level": level,
                    "evaluated": observed is not None,
                    "crossed": bool(observed is not None and _compare(observed, op, threshold)),
                }
            )

    active_alerts = (
        db.query(Alert)
        .filter(Alert.patient_id == patient.id, Alert.status != "resolved")
        .order_by(Alert.created_at.desc())
        .all()
    )

    return {
        "label": "EXPERIMENTAL RESEARCH OUTPUT - not validated, not a clinical alarm",
        "generated_at": utc_isoformat(now),
        "patient_id": patient.id,
        "patient_identifier": patient.patient_identifier,
        "model": MODEL_INFO,
        "window": {
            "hours": window_hours,
            "start": utc_isoformat(start),
            "end": utc_isoformat(now),
            "observation_count": len(window_obs),
        },
        "data_completeness": {
            "expected_interval_minutes": interval_min,
            "interval_source": f"{interval_key} (demonstration configuration)",
            "expected_observations": max(1, int((window_hours * 60) // interval_min)),
            "recorded_observations": len(window_obs),
            "superseded_excluded": superseded_excluded,
            "gaps": gaps,
            "parameter_coverage": coverage,
        },
        "trends": trends,
        "latest_observation_at": utc_isoformat(ensure_utc(latest.recorded_at)) if latest else None,
        "demo_rule_trace": trace,
        "active_alerts": [
            {"id": a.id, "category": a.category, "severity": a.severity, "status": a.status,
             "triggering_observation": a.triggering_observation}
            for a in active_alerts
        ],
        "limitations": LIMITATIONS,
    }
