"""Static traceability metadata for the prototype's demonstration alert rules.

This registry does not establish a clinical guideline or recommendation. Rules that do not have
verified source pages or approved clinical applicability remain explicitly unverified.
"""
from __future__ import annotations

from typing import Any, Dict


UNVERIFIED_STATUS = "UNVERIFIED — DEMONSTRATION RULE ONLY"


CLINICAL_RULES: Dict[str, Dict[str, Any]] = {
    "DQ-001": {"rule_id": "DQ-001", "parameter": "validation warnings", "unit": "code", "approval_status": UNVERIFIED_STATUS, "source_status": "NO AUTHORITATIVE SOURCE IDENTIFIED", "source_guideline": None, "source_version": None, "population_context": "prototype only"},
    "FHR-CRITICAL-LOW-HIGH": {"rule_id": "FHR-CRITICAL-LOW-HIGH", "parameter": "fetal_heart_rate", "unit": "bpm", "approval_status": UNVERIFIED_STATUS, "source_status": "NO AUTHORITATIVE SOURCE IDENTIFIED", "source_guideline": None, "source_version": None, "population_context": "not clinically applicable until approved"},
    "FHR-URGENT-LOW-HIGH": {"rule_id": "FHR-URGENT-LOW-HIGH", "parameter": "fetal_heart_rate", "unit": "bpm", "approval_status": UNVERIFIED_STATUS, "source_status": "NO AUTHORITATIVE SOURCE IDENTIFIED", "source_guideline": None, "source_version": None, "population_context": "not clinically applicable until approved"},
    "BP-SEVERE-HIGH": {"rule_id": "BP-SEVERE-HIGH", "parameter": "systolic/diastolic blood pressure", "unit": "mmHg", "approval_status": UNVERIFIED_STATUS, "source_status": "NO AUTHORITATIVE SOURCE IDENTIFIED", "source_guideline": None, "source_version": None, "population_context": "pregnancy context not established"},
    "BP-CRITICAL-LOW": {"rule_id": "BP-CRITICAL-LOW", "parameter": "systolic blood pressure", "unit": "mmHg", "approval_status": UNVERIFIED_STATUS, "source_status": "NO AUTHORITATIVE SOURCE IDENTIFIED", "source_guideline": None, "source_version": None, "population_context": "pregnancy context not established"},
    "BP-URGENT-HIGH": {"rule_id": "BP-URGENT-HIGH", "parameter": "systolic/diastolic blood pressure", "unit": "mmHg", "approval_status": UNVERIFIED_STATUS, "source_status": "NO AUTHORITATIVE SOURCE IDENTIFIED", "source_guideline": None, "source_version": None, "population_context": "pregnancy context not established"},
    "PULSE-CRITICAL-HIGH": {"rule_id": "PULSE-CRITICAL-HIGH", "parameter": "maternal_pulse", "unit": "bpm", "approval_status": UNVERIFIED_STATUS, "source_status": "NO AUTHORITATIVE SOURCE IDENTIFIED", "source_guideline": None, "source_version": None, "population_context": "not clinically applicable until approved"},
    "PULSE-URGENT-HIGH": {"rule_id": "PULSE-URGENT-HIGH", "parameter": "maternal_pulse", "unit": "bpm", "approval_status": UNVERIFIED_STATUS, "source_status": "NO AUTHORITATIVE SOURCE IDENTIFIED", "source_guideline": None, "source_version": None, "population_context": "not clinically applicable until approved"},
    "TEMP-URGENT-HIGH": {"rule_id": "TEMP-URGENT-HIGH", "parameter": "temperature_c", "unit": "°C", "approval_status": UNVERIFIED_STATUS, "source_status": "NO AUTHORITATIVE SOURCE IDENTIFIED", "source_guideline": None, "source_version": None, "population_context": "not clinically applicable until approved"},
    "CONTRACTIONS-HIGH-FREQUENCY": {"rule_id": "CONTRACTIONS-HIGH-FREQUENCY", "parameter": "contractions_per_10min", "unit": "contractions/10 min", "approval_status": UNVERIFIED_STATUS, "source_status": "NO AUTHORITATIVE SOURCE IDENTIFIED", "source_guideline": None, "source_version": None, "population_context": "labour stage context not clinically approved"},
    "AMNIOTIC-FLUID-NONCLEAR": {"rule_id": "AMNIOTIC-FLUID-NONCLEAR", "parameter": "amniotic_fluid", "unit": "category", "approval_status": UNVERIFIED_STATUS, "source_status": "NO AUTHORITATIVE SOURCE IDENTIFIED", "source_guideline": None, "source_version": None, "population_context": "category interpretation not clinically approved"},
    "DILATION-STATIC": {"rule_id": "DILATION-STATIC", "parameter": "cervical_dilation_cm", "unit": "cm and hours", "approval_status": UNVERIFIED_STATUS, "source_status": "NO AUTHORITATIVE SOURCE IDENTIFIED", "source_guideline": None, "source_version": None, "population_context": "active first stage only in code; clinical applicability unverified"},
    "OBS-OVERDUE": {"rule_id": "OBS-OVERDUE", "parameter": "observation interval", "unit": "minutes", "approval_status": UNVERIFIED_STATUS, "source_status": "NO AUTHORITATIVE SOURCE IDENTIFIED", "source_guideline": None, "source_version": None, "population_context": "stage-dependent prototype interval"},
    "MANUAL-API": {"rule_id": "MANUAL-API", "parameter": "caller supplied alert", "unit": "not applicable", "approval_status": "UNVERIFIED — MANUAL ALERT", "source_status": "NO AUTOMATED RULE", "source_guideline": None, "source_version": None, "population_context": "manual/API prototype alert"},
}


def rule_metadata(rule_id: str, **parameters: Any) -> Dict[str, Any]:
    base = dict(CLINICAL_RULES.get(rule_id, CLINICAL_RULES["MANUAL-API"]))
    base["parameters"] = {key: value for key, value in parameters.items()}
    base["clinical_recommendation"] = None
    base["diagnosis_established"] = False
    return base
