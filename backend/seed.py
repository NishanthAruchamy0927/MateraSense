"""
Deterministic synthetic-data seed script for MaternaSense AI (Research Prototype).
Every generated record is explicitly marked as synthetic (is_synthetic=True).
"""
import argparse
import sys
from datetime import timedelta
from pathlib import Path
from typing import Any, Dict, List
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import Base, SessionLocal, engine
from app.core.db_guard import database_protection_reason, sqlite_path_from_url
from app.core.time_utils import utc_now
from app.models.models import (
    Alert,
    ClinicalEvent,
    Handover,
    Observation,
    Patient,
    SystemSetting,
    UploadedSignal,
)
from app.schemas.schemas import ValidationResult
from app.services.alert_engine import check_and_sync_overdue_alerts, evaluate_observation_alerts
from app.services.handover_service import build_handover_summary


SYNTHETIC_CTG_SVG = """<svg xmlns="http://www.w3.org/2000/svg" width="800" height="320" viewBox="0 0 800 320">
  <rect width="800" height="320" fill="#f8fafc"/>
  <g stroke="#e2e8f0" stroke-width="1">
    <line x1="0" y1="40" x2="800" y2="40"/><line x1="0" y1="80" x2="800" y2="80"/>
    <line x1="0" y1="120" x2="800" y2="120"/><line x1="0" y1="160" x2="800" y2="160"/>
    <line x1="0" y1="220" x2="800" y2="220"/><line x1="0" y1="270" x2="800" y2="270"/>
  </g>
  <text x="16" y="24" font-family="monospace" font-size="12" fill="#475569">SYNTHETIC DEMO CTG TRACE (NOT A REAL PATIENT) - 1 cm/min</text>
  <polyline fill="none" stroke="#0f172a" stroke-width="2"
    points="20,98 50,94 80,102 110,96 140,89 170,95 200,104 230,98 260,92 290,99 320,108 350,126 380,115 410,97 440,94 470,99 500,95 530,88 560,96 590,101 620,97 650,93 680,100 710,96 740,94 770,98"/>
  <text x="16" y="205" font-family="monospace" font-size="11" fill="#64748b">TOCO (SYNTHETIC)</text>
  <polyline fill="none" stroke="#0284c7" stroke-width="2"
    points="20,285 90,285 120,235 150,285 260,285 290,230 325,285 450,285 485,232 520,285 650,285 685,238 720,285 770,285"/>
</svg>
"""


DEMO_DATASET_VERSION = "synthetic-demo-v1"


class UnsafeSeedOperation(RuntimeError):
    """Raised when a seed/reset request is not explicitly confirmed or targets a protected database."""


def _engine_db_path() -> Path | None:
    return sqlite_path_from_url(engine.url.render_as_string(hide_password=False))


def seed_database(
    db: Session,
    reset_existing: bool = False,
    confirm_reset_path: str | None = None,
) -> Dict[str, Any]:
    """Create the deterministic synthetic demonstration dataset.

    * Default behaviour is IDEMPOTENT and NON-DESTRUCTIVE: if any patient already exists the
      function returns without touching anything.
    * ``reset_existing=True`` deletes clinical tables. It is only allowed from the command line
      with an explicit ``confirm_reset_path`` equal to the resolved database file, and never for a
      protected (incident) database. It is deliberately not reachable over HTTP.
    """
    db_path = _engine_db_path()
    if db_path is not None:
        reason = database_protection_reason(db_path)
        if reason:
            raise UnsafeSeedOperation(f"Refusing to seed: {reason}")

    if reset_existing:
        if db_path is None or not confirm_reset_path or Path(confirm_reset_path).resolve() != db_path.resolve():
            raise UnsafeSeedOperation(
                "Reset refused: pass --confirm-reset with the exact resolved database path "
                f"({db_path}) to confirm destructive reset."
            )
        db.query(ClinicalEvent).delete()
        db.query(Alert).delete()
        db.query(Handover).delete()
        db.query(UploadedSignal).delete()
        db.query(Observation).delete()
        db.query(Patient).delete()
        db.commit()
    elif db.query(Patient).count() > 0:
        return {"seeded": False, "message": "Database already contains records; nothing was changed."}

    now = utc_now()

    synthetic_cases: List[Dict[str, Any]] = [
        {
            "patient_identifier": "MS-SYN-001",
            "display_label": "Synthetic Case 001 (Demo)",
            "bed_number": "LR-01",
            "admission_offset_min": 280,
            "status": "active",
            "labour_stage": "active_first",
            "gravida": 1,
            "para": 0,
            "gestational_age_weeks": 39.4,
            "risk_notes": "Synthetic primigravida in active first stage; demo late-deceleration review case.",
            "observations": [
                {"offset_min": 240, "fhr": 138, "pulse": 84, "sbp": 118, "dbp": 76, "temp": 36.8, "cont": 3, "dur": 38, "dil": 4.0, "fluid": "clear"},
                {"offset_min": 120, "fhr": 134, "pulse": 88, "sbp": 122, "dbp": 78, "temp": 36.9, "cont": 4, "dur": 45, "dil": 5.5, "fluid": "clear"},
                {"offset_min": 14, "fhr": 96, "pulse": 92, "sbp": 124, "dbp": 80, "temp": 37.0, "cont": 4, "dur": 50, "dil": 6.5, "fluid": "meconium_stained", "notes": "Synthetic demo: FHR drop noted post-contraction."},
            ],
        },
        {
            "patient_identifier": "MS-SYN-002",
            "display_label": "Synthetic Case 002 (Demo)",
            "bed_number": "LR-02",
            "admission_offset_min": 310,
            "status": "active",
            "labour_stage": "active_first",
            "gravida": 2,
            "para": 1,
            "gestational_age_weeks": 38.2,
            "risk_notes": "Synthetic gestational hypertension demo scenario.",
            "observations": [
                {"offset_min": 200, "fhr": 142, "pulse": 86, "sbp": 138, "dbp": 88, "temp": 36.7, "cont": 3, "dur": 35, "dil": 4.5, "fluid": "clear"},
                {"offset_min": 20, "fhr": 146, "pulse": 96, "sbp": 164, "dbp": 112, "temp": 37.0, "cont": 4, "dur": 42, "dil": 6.0, "fluid": "clear", "symptoms": ["headache", "blurred_vision"]},
            ],
        },
        {
            "patient_identifier": "MS-SYN-003",
            "display_label": "Synthetic Case 003 (Demo)",
            "bed_number": "LR-03",
            "admission_offset_min": 420,
            "status": "active",
            "labour_stage": "second_stage",
            "gravida": 1,
            "para": 0,
            "gestational_age_weeks": 40.1,
            "risk_notes": "Synthetic second-stage patient with overdue observation window.",
            "observations": [
                {"offset_min": 150, "fhr": 132, "pulse": 90, "sbp": 116, "dbp": 74, "temp": 36.9, "cont": 4, "dur": 50, "dil": 8.5, "fluid": "clear"},
                {"offset_min": 48, "fhr": 148, "pulse": 94, "sbp": 120, "dbp": 78, "temp": 37.1, "cont": 5, "dur": 55, "dil": 10.0, "fluid": "clear"},
            ],
        },
        {
            "patient_identifier": "MS-SYN-004",
            "display_label": "Synthetic Case 004 (Demo)",
            "bed_number": "LR-04",
            "admission_offset_min": 390,
            "status": "active",
            "labour_stage": "active_first",
            "gravida": 3,
            "para": 2,
            "gestational_age_weeks": 39.0,
            "risk_notes": "Synthetic tachysystole & maternal pyrexia demonstration.",
            "observations": [
                {"offset_min": 180, "fhr": 140, "pulse": 88, "sbp": 118, "dbp": 74, "temp": 37.2, "cont": 4, "dur": 40, "dil": 5.0, "fluid": "clear"},
                {"offset_min": 18, "fhr": 166, "pulse": 118, "sbp": 122, "dbp": 76, "temp": 38.3, "cont": 6, "dur": 52, "dil": 7.0, "fluid": "clear"},
            ],
        },
        {
            "patient_identifier": "MS-SYN-005",
            "display_label": "Synthetic Case 005 (Demo)",
            "bed_number": "LR-05",
            "admission_offset_min": 360,
            "status": "active",
            "labour_stage": "active_first",
            "gravida": 1,
            "para": 0,
            "gestational_age_weeks": 39.6,
            "risk_notes": "Synthetic slow cervical dilation progression demo.",
            "observations": [
                {"offset_min": 300, "fhr": 136, "pulse": 82, "sbp": 114, "dbp": 72, "temp": 36.8, "cont": 2, "dur": 32, "dil": 4.0, "fluid": "clear"},
                {"offset_min": 25, "fhr": 139, "pulse": 84, "sbp": 116, "dbp": 74, "temp": 36.9, "cont": 3, "dur": 35, "dil": 4.0, "fluid": "clear"},
            ],
        },
        {
            "patient_identifier": "MS-SYN-006",
            "display_label": "Synthetic Case 006 (Demo)",
            "bed_number": "LR-06",
            "admission_offset_min": 160,
            "status": "active",
            "labour_stage": "active_first",
            "gravida": 2,
            "para": 1,
            "gestational_age_weeks": 38.6,
            "risk_notes": "Synthetic stable progression baseline.",
            "observations": [
                {"offset_min": 90, "fhr": 134, "pulse": 80, "sbp": 112, "dbp": 70, "temp": 36.7, "cont": 3, "dur": 40, "dil": 5.0, "fluid": "clear"},
                {"offset_min": 12, "fhr": 138, "pulse": 82, "sbp": 114, "dbp": 72, "temp": 36.8, "cont": 4, "dur": 44, "dil": 6.5, "fluid": "clear"},
            ],
        },
        {
            "patient_identifier": "MS-SYN-007",
            "display_label": "Synthetic Case 007 (Demo)",
            "bed_number": "LR-07",
            "admission_offset_min": 190,
            "status": "active",
            "labour_stage": "latent",
            "gravida": 1,
            "para": 0,
            "gestational_age_weeks": 39.1,
            "risk_notes": "Synthetic latent phase routine monitoring.",
            "observations": [
                {"offset_min": 120, "fhr": 140, "pulse": 78, "sbp": 110, "dbp": 70, "temp": 36.6, "cont": 2, "dur": 25, "dil": 2.0, "fluid": "intact"},
                {"offset_min": 22, "fhr": 142, "pulse": 80, "sbp": 112, "dbp": 72, "temp": 36.7, "cont": 2, "dur": 28, "dil": 3.0, "fluid": "intact"},
            ],
        },
        {
            "patient_identifier": "MS-SYN-008",
            "display_label": "Synthetic Case 008 (Demo)",
            "bed_number": "LR-08",
            "admission_offset_min": 210,
            "status": "active",
            "labour_stage": "latent",
            "gravida": 4,
            "para": 3,
            "gestational_age_weeks": 37.9,
            "risk_notes": "Synthetic latent phase with overdue routine check.",
            "observations": [
                {"offset_min": 82, "fhr": 136, "pulse": 84, "sbp": 120, "dbp": 76, "temp": 36.8, "cont": 2, "dur": 30, "dil": 3.0, "fluid": "intact"},
            ],
        },
        {
            "patient_identifier": "MS-SYN-009",
            "display_label": "Synthetic Case 009 (Demo)",
            "bed_number": "LR-09",
            "admission_offset_min": 140,
            "status": "active",
            "labour_stage": "active_first",
            "gravida": 2,
            "para": 1,
            "gestational_age_weeks": 40.3,
            "risk_notes": "Synthetic stable active labour case.",
            "observations": [
                {"offset_min": 75, "fhr": 130, "pulse": 76, "sbp": 116, "dbp": 72, "temp": 36.6, "cont": 3, "dur": 40, "dil": 5.0, "fluid": "clear"},
                {"offset_min": 10, "fhr": 132, "pulse": 79, "sbp": 118, "dbp": 74, "temp": 36.7, "cont": 4, "dur": 42, "dil": 7.0, "fluid": "clear"},
            ],
        },
        {
            "patient_identifier": "MS-SYN-010",
            "display_label": "Synthetic Case 010 (Discharged Demo)",
            "bed_number": "POST-01",
            "admission_offset_min": 600,
            "status": "discharged",
            "labour_stage": "postpartum",
            "gravida": 2,
            "para": 2,
            "gestational_age_weeks": 39.5,
            "risk_notes": "Synthetic discharged postpartum record for registry filtering demo.",
            "observations": [
                {"offset_min": 420, "fhr": 135, "pulse": 80, "sbp": 118, "dbp": 74, "temp": 36.8, "cont": 4, "dur": 45, "dil": 9.0, "fluid": "clear"},
                {"offset_min": 240, "fhr": None, "pulse": 76, "sbp": 114, "dbp": 72, "temp": 36.7, "cont": 0, "dur": 0, "dil": 10.0, "fluid": "absent", "notes": "Synthetic postpartum discharge check."},
            ],
        },
    ]

    created_patients: List[Patient] = []
    for case in synthetic_cases:
        admission_ts = now - timedelta(minutes=case["admission_offset_min"])
        patient = Patient(
            patient_identifier=case["patient_identifier"],
            display_label=case["display_label"],
            bed_number=case["bed_number"],
            admission_time=admission_ts,
            status=case["status"],
            labour_stage=case["labour_stage"],
            gravida=case["gravida"],
            para=case["para"],
            gestational_age_weeks=case["gestational_age_weeks"],
            risk_notes=case["risk_notes"],
            is_synthetic=True,
        )
        db.add(patient)
        db.flush()
        created_patients.append(patient)

        db.add(
            ClinicalEvent(
                patient_id=patient.id,
                event_type="admission",
                summary=f"Synthetic patient {patient.patient_identifier} admitted to {patient.bed_number}",
                details={"bed_number": patient.bed_number, "labour_stage": patient.labour_stage},
                actor="seed_script",
                occurred_at=admission_ts,
                is_synthetic=True,
            )
        )

        for idx, o in enumerate(case["observations"]):
            obs_ts = now - timedelta(minutes=o["offset_min"])
            obs = Observation(
                patient_id=patient.id,
                recorded_at=obs_ts,
                fetal_heart_rate=o.get("fhr"),
                maternal_pulse=o.get("pulse"),
                systolic_bp=o.get("sbp"),
                diastolic_bp=o.get("dbp"),
                temperature_c=o.get("temp"),
                contractions_per_10min=o.get("cont"),
                contraction_duration_sec=o.get("dur"),
                cervical_dilation_cm=o.get("dil"),
                amniotic_fluid=o.get("fluid"),
                maternal_symptoms=o.get("symptoms", []),
                clinician_notes=o.get("notes"),
                data_quality_status="valid",
                validation_warnings=[],
                is_correction=False,
                recorded_by="seed_demo_nurse",
                is_synthetic=True,
            )
            db.add(obs)
            db.flush()

            db.add(
                ClinicalEvent(
                    patient_id=patient.id,
                    event_type="observation",
                    summary=(
                        f"Observation logged (FHR: {obs.fetal_heart_rate or '-'} bpm, "
                        f"Pulse: {obs.maternal_pulse or '-'} bpm, "
                        f"BP: {obs.systolic_bp or '-'}/{obs.diastolic_bp or '-'} mmHg)"
                    ),
                    details={"observation_id": obs.id},
                    actor="seed_demo_nurse",
                    occurred_at=obs_ts,
                    is_synthetic=True,
                )
            )
            db.commit()

            # Evaluate alerts only on the latest active observation for active patients
            if patient.status == "active" and idx == len(case["observations"]) - 1:
                evaluate_observation_alerts(
                    db,
                    patient,
                    obs,
                    ValidationResult(is_valid=True, status="valid", errors=[], warnings=[]),
                )

    check_and_sync_overdue_alerts(db)

    # Seed one sample synthetic CTG SVG uploaded signal for Signal Analysis demo
    settings.upload_path.mkdir(parents=True, exist_ok=True)
    demo_sig_filename = "seed-synthetic-ctg-001.svg"
    (settings.upload_path / demo_sig_filename).write_text(SYNTHETIC_CTG_SVG, encoding="utf-8")
    from app.services.signal_service import assess_image_quality

    db.add(
        UploadedSignal(
            patient_id=created_patients[0].id,
            original_filename="synthetic_ctg_trace_case001.svg",
            stored_filename=demo_sig_filename,
            content_type="image/svg+xml",
            file_size_bytes=len(SYNTHETIC_CTG_SVG.encode("utf-8")),
            extraction_status="pending_algorithm",
            status_message="Image received — extraction algorithm pending.",
            signal_quality_score=None,
            confidence_score=None,
            uncertainty_note="Automated CTG digitization is not implemented in Phase 1; manual annotation required.",
            extracted_values={
                "baseline_fhr": None,
                "variability_bpm": None,
                "accelerations_present": None,
                "decelerations_type": None,
                "contractions_per_10min": None,
                "manual_notes": "Sample synthetic CTG trace provided for Phase 1 demonstration.",
                "extraction_algorithm_implemented": False,
                "image_quality": assess_image_quality(SYNTHETIC_CTG_SVG.encode("utf-8"), "svg"),
            },
            is_synthetic=True,
        )
    )

    existing_marker = db.query(SystemSetting).filter(SystemSetting.key == "demo_dataset").first()
    marker = {"dataset": DEMO_DATASET_VERSION, "synthetic": True, "seeded_at": now.isoformat()}
    if existing_marker:
        existing_marker.value_json = marker
    else:
        db.add(SystemSetting(key="demo_dataset", value_json=marker))

    # Seed one draft handover
    build_handover_summary(
        db=db,
        outgoing_staff_id="RN-DEMO-DAY-01",
        incoming_staff_id="RN-DEMO-EVE-02",
        patient_id=None,
        save_draft=True,
    )
    db.commit()

    return {"seeded": True, "patients": len(created_patients)}


def _main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Initialise the isolated synthetic demonstration database (idempotent by default)."
    )
    parser.add_argument(
        "--db-path",
        help="Explicit SQLite file to seed. Overrides DATABASE_URL. Protected incident databases are refused.",
    )
    parser.add_argument("--reset", action="store_true", help="DESTRUCTIVE: delete clinical tables first.")
    parser.add_argument(
        "--confirm-reset",
        metavar="DB_PATH",
        help="Required with --reset: the exact resolved database path being reset.",
    )
    args = parser.parse_args(argv)

    if args.db_path:
        # Must be applied before the app modules create their engine, so re-exec through env.
        import os
        import subprocess

        target = Path(args.db_path).resolve()
        if os.environ.get("DATABASE_URL", "") != f"sqlite:///{target.as_posix()}":
            env = dict(os.environ, DATABASE_URL=f"sqlite:///{target.as_posix()}")
            return subprocess.call([sys.executable, __file__, *[a for a in (argv or sys.argv[1:])]], env=env)

    db_path = _engine_db_path()
    print(f"Target database : {db_path}")
    print(f"Upload directory: {settings.UPLOAD_DIR}")
    Base.metadata.create_all(bind=engine)
    session = SessionLocal()
    try:
        result = seed_database(
            session, reset_existing=args.reset, confirm_reset_path=args.confirm_reset
        )
        print(f"Seed result: {result}")
        return 0
    except UnsafeSeedOperation as exc:
        print(f"REFUSED: {exc}", file=sys.stderr)
        return 2
    finally:
        session.close()


if __name__ == "__main__":
    sys.exit(_main())
