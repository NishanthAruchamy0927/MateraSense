import os
import sys
from datetime import timedelta
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

# Ensure backend root is on sys.path
BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.config import settings
from app.core.database import Base, engine, get_db
from app.core.time_utils import utc_now
from app.main import app


PROJECT_DIR = Path(__file__).resolve().parents[2]
PROTECTED_DATABASE = PROJECT_DIR / "backend" / "maternasense.db"
PROTECTED_UPLOADS = PROJECT_DIR / "backend" / "uploads" / "signals"
PRESERVATION_BACKUP = Path(
    r"C:\Users\samik\Downloads\MaternaSense_Incident_Backups\20261207_230057"
)


def _is_within(path: Path, parent: Path) -> bool:
    try:
        path.resolve().relative_to(parent.resolve())
        return True
    except ValueError:
        return False


def test_global_engine_uses_absolute_disposable_sqlite_database():
    database_path = Path(engine.url.database)
    test_root = Path(os.environ["MATERNA_TEST_ROOT"])
    assert engine.dialect.name == "sqlite"
    assert database_path.is_absolute()
    assert database_path.resolve() == Path(os.environ["MATERNA_TEST_DATABASE"]).resolve()
    assert _is_within(database_path, test_root)


def test_global_engine_does_not_use_protected_project_database():
    database_path = Path(engine.url.database).resolve()
    assert database_path != PROTECTED_DATABASE.resolve()
    assert not _is_within(database_path, PROTECTED_DATABASE.parent.resolve())


def test_global_engine_does_not_use_preservation_backup():
    database_path = Path(engine.url.database).resolve()
    assert not _is_within(database_path, PRESERVATION_BACKUP.resolve())


def test_upload_directory_does_not_overlap_protected_paths():
    upload_path = Path(settings.UPLOAD_DIR).resolve()
    assert not _is_within(upload_path, PROTECTED_UPLOADS.resolve())
    assert not _is_within(PROTECTED_UPLOADS.resolve(), upload_path)
    assert not _is_within(upload_path, PRESERVATION_BACKUP.resolve())


def test_configured_paths_are_inside_unique_disposable_test_root():
    test_root = Path(os.environ["MATERNA_TEST_ROOT"]).resolve()
    database_path = Path(engine.url.database).resolve()
    upload_path = Path(settings.UPLOAD_DIR).resolve()
    assert test_root.name.startswith("maternasense-pytest-")
    assert _is_within(database_path, test_root)
    assert _is_within(upload_path, test_root)
    assert database_path != upload_path


@pytest.fixture()
def client(tmp_path: Path):
    db_file = tmp_path / "test_maternasense.db"
    test_engine = create_engine(
        f"sqlite:///{db_file}",
        connect_args={"check_same_thread": False},
        future=True,
    )
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine, future=True)
    Base.metadata.create_all(bind=test_engine)

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()
    test_engine.dispose()


def _create_sample_patient(client: TestClient, identifier: str = "MS-TEST-001", bed: str = "LR-10"):
    admission_time = (utc_now() - timedelta(hours=3)).isoformat()
    res = client.post(
        "/api/v1/patients",
        json={
            "patient_identifier": identifier,
            "display_label": f"Synthetic Test {identifier}",
            "bed_number": bed,
            "admission_time": admission_time,
            "status": "active",
            "labour_stage": "active_first",
            "gravida": 1,
            "para": 0,
            "gestational_age_weeks": 39.2,
            "risk_notes": "Synthetic test patient",
            "is_synthetic": True,
        },
    )
    assert res.status_code == 201, res.text
    return res.json()


def test_health_check(client: TestClient):
    res = client.get("/api/v1/health")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "ok"
    assert body["database_connected"] is True


def test_dashboard_counts_separate_patient_and_alert_scopes(client: TestClient):
    critical_patient = _create_sample_patient(client, "MS-DASH-CRITICAL", "LR-20")
    client.patch(
        f"/api/v1/patients/{critical_patient['id']}",
        json={"admission_time": (utc_now() - timedelta(hours=50)).isoformat()},
    )
    stale_recorded_at = (utc_now() - timedelta(hours=49)).isoformat()
    observation = client.post(
        f"/api/v1/patients/{critical_patient['id']}/observations",
        json={
            "recorded_at": stale_recorded_at,
            "fetal_heart_rate": 90,
            "maternal_pulse": 88,
            "systolic_bp": 118,
            "diastolic_bp": 76,
            "temperature_c": 37.0,
            "contractions_per_10min": 3,
            "contraction_duration_sec": 40,
            "cervical_dilation_cm": 4.0,
            "amniotic_fluid": "clear",
            "recorded_by": "Synthetic test",
            "allow_warnings": True,
            "is_synthetic": True,
        },
    )
    assert observation.status_code == 201, observation.text

    dashboard = client.get("/api/v1/dashboard")
    assert dashboard.status_code == 200
    metrics = dashboard.json()["metrics"]
    assert metrics["total_active_patients"] == 1
    assert metrics["patients_requiring_review"] == 1
    assert metrics["critical_review_patients"] == 1
    assert metrics["stable_patients"] == 0
    assert metrics["overdue_observations"] == 1
    assert metrics["critical_alerts"] >= 1
    assert metrics["active_alerts"] == metrics["unacknowledged_alerts"]


def test_patient_creation_and_persistence(client: TestClient):
    created = _create_sample_patient(client, "MS-TEST-010", "LR-12")
    assert created["patient_identifier"] == "MS-TEST-010"
    assert created["is_synthetic"] is True

    # Retrieve via list and detail endpoints to verify SQLite persistence
    list_res = client.get("/api/v1/patients")
    assert list_res.status_code == 200
    assert any(p["patient_identifier"] == "MS-TEST-010" for p in list_res.json())

    detail_res = client.get(f"/api/v1/patients/{created['id']}")
    assert detail_res.status_code == 200
    assert detail_res.json()["patient"]["bed_number"] == "LR-12"


def test_observation_creation_and_timeline(client: TestClient):
    patient = _create_sample_patient(client)
    res = client.post(
        f"/api/v1/patients/{patient['id']}/observations",
        json={
            "fetal_heart_rate": 136,
            "maternal_pulse": 82,
            "systolic_bp": 118,
            "diastolic_bp": 76,
            "temperature_c": 36.8,
            "contractions_per_10min": 3,
            "contraction_duration_sec": 40,
            "cervical_dilation_cm": 5.5,
            "amniotic_fluid": "clear",
            "maternal_symptoms": [],
            "clinician_notes": "Routine synthetic check",
        },
    )
    assert res.status_code == 201, res.text
    body = res.json()
    assert body["observation"]["fetal_heart_rate"] == 136
    assert body["validation"]["status"] == "valid"

    obs_list = client.get(f"/api/v1/patients/{patient['id']}/observations").json()
    assert len(obs_list) == 1

    timeline = client.get(f"/api/v1/patients/{patient['id']}/timeline").json()
    assert any(ev["event_type"] == "observation" for ev in timeline)


def test_validation_rejects_impossible_and_invalid_observations(client: TestClient):
    patient = _create_sample_patient(client)

    # 1. Impossible FHR & DBP >= SBP
    bad_res = client.post(
        f"/api/v1/patients/{patient['id']}/observations",
        json={
            "fetal_heart_rate": 320,
            "maternal_pulse": 82,
            "systolic_bp": 90,
            "diastolic_bp": 110,
        },
    )
    assert bad_res.status_code == 422
    detail = bad_res.json()["detail"]
    codes = {e["code"] for e in detail["validation"]["errors"]}
    assert "IMPOSSIBLE_FHR" in codes
    assert "DBP_EXCEEDS_SBP" in codes

    # Verify nothing was silently persisted
    obs_list = client.get(f"/api/v1/patients/{patient['id']}/observations").json()
    assert len(obs_list) == 0

    # 2. Future timestamp rejected
    future_res = client.post(
        f"/api/v1/patients/{patient['id']}/observations",
        json={
            "recorded_at": (utc_now() + timedelta(hours=2)).isoformat(),
            "fetal_heart_rate": 140,
            "maternal_pulse": 80,
        },
    )
    assert future_res.status_code == 422
    assert any(
        e["code"] == "FUTURE_TIMESTAMP"
        for e in future_res.json()["detail"]["validation"]["errors"]
    )

    # 3. Duplicate observation within window rejected
    valid_payload = {
        "fetal_heart_rate": 135,
        "maternal_pulse": 80,
        "systolic_bp": 120,
        "diastolic_bp": 78,
        "cervical_dilation_cm": 5.0,
    }
    first = client.post(f"/api/v1/patients/{patient['id']}/observations", json=valid_payload)
    assert first.status_code == 201
    dup = client.post(f"/api/v1/patients/{patient['id']}/observations", json=valid_payload)
    assert dup.status_code == 422
    assert any(
        e["code"] == "DUPLICATE_OBSERVATION"
        for e in dup.json()["detail"]["validation"]["errors"]
    )


def test_observation_payload_rejects_nonfinite_coerced_and_unit_ambiguous_values(client: TestClient):
    patient = _create_sample_patient(client)
    invalid_payloads = [
        (b'{"fetal_heart_rate":140,"temperature_c":NaN}', {}),
        (b'{"fetal_heart_rate":140,"temperature_c":Infinity}', {}),
        (None, {"fetal_heart_rate": "140"}),
        (None, {"fetal_heart_rate": 140.5}),
        (None, {"fetal_heart_rate": 140, "temperature_unit": "F"}),
    ]
    for raw_body, payload in invalid_payloads:
        if raw_body is not None:
            response = client.post(
                f"/api/v1/patients/{patient['id']}/observations",
                content=raw_body,
                headers={"Content-Type": "application/json"},
            )
        else:
            response = client.post(f"/api/v1/patients/{patient['id']}/observations", json=payload)
        assert response.status_code == 422, (raw_body or payload, response.text)

    assert client.get(f"/api/v1/patients/{patient['id']}/observations").json() == []


def test_empty_observation_is_rejected_when_optional_fluid_is_not_supplied(client: TestClient):
    patient = _create_sample_patient(client)
    response = client.post(
        f"/api/v1/patients/{patient['id']}/observations",
        json={"fetal_heart_rate": None, "amniotic_fluid": None},
    )
    assert response.status_code == 422
    assert any(
        issue["code"] == "EMPTY_OBSERVATION"
        for issue in response.json()["detail"]["validation"]["errors"]
    )


def test_validation_detects_maternal_fetal_confusion_warning(client: TestClient):
    patient = _create_sample_patient(client)
    res = client.post(
        f"/api/v1/patients/{patient['id']}/observations",
        json={
            "fetal_heart_rate": 84,
            "maternal_pulse": 138,
            "systolic_bp": 118,
            "diastolic_bp": 74,
            "allow_warnings": True,
        },
    )
    assert res.status_code == 201
    body = res.json()
    assert body["validation"]["status"] == "warning"
    assert any(w["code"] == "POSSIBLE_SWAPPED_HR" for w in body["validation"]["warnings"])
    assert any(a["category"] == "data_quality_warning" for a in body["generated_alerts"])


def test_alert_generation_acknowledgement_and_resolution(client: TestClient):
    patient = _create_sample_patient(client)
    obs_res = client.post(
        f"/api/v1/patients/{patient['id']}/observations",
        json={
            "fetal_heart_rate": 92,
            "maternal_pulse": 96,
            "systolic_bp": 168,
            "diastolic_bp": 114,
            # Explicit: warnings now require confirmation by default (fail-closed API default).
            "allow_warnings": True,
        },
    )
    assert obs_res.status_code == 201
    alerts = obs_res.json()["generated_alerts"]
    assert len(alerts) >= 1
    assert any(a["category"] == "critical_review" for a in alerts)

    alert_id = alerts[0]["id"]
    ack_res = client.post(
        f"/api/v1/alerts/{alert_id}/acknowledge",
        json={"acknowledged_by": "RN-TEST-01"},
    )
    assert ack_res.status_code == 200
    assert ack_res.json()["status"] == "acknowledged"
    assert ack_res.json()["acknowledged_by"] == "RN-TEST-01"

    esc_res = client.post(
        f"/api/v1/alerts/{alert_id}/escalate",
        json={"actor": "RN-TEST-01", "reason": "Demo escalation check"},
    )
    assert esc_res.status_code == 200
    assert esc_res.json()["escalation_level"] == 1

    res_res = client.post(
        f"/api/v1/alerts/{alert_id}/resolve",
        json={"resolved_by": "OB-TEST-02", "resolution_notes": "Reviewed in prototype test"},
    )
    assert res_res.status_code == 200
    assert res_res.json()["status"] == "resolved"


def test_handover_generation_and_completion(client: TestClient):
    patient = _create_sample_patient(client, "MS-TEST-HO", "LR-15")
    client.post(
        f"/api/v1/patients/{patient['id']}/observations",
        json={
            "fetal_heart_rate": 144,
            "maternal_pulse": 86,
            "systolic_bp": 124,
            "diastolic_bp": 80,
            "cervical_dilation_cm": 6.0,
        },
    )

    gen_res = client.post(
        "/api/v1/handovers/generate",
        json={
            "outgoing_staff_id": "RN-DAY-01",
            "incoming_staff_id": "RN-NIGHT-01",
            "save_draft": True,
        },
    )
    assert gen_res.status_code == 200
    handover = gen_res.json()
    assert "MS-TEST-HO" in handover["summary_text"]
    assert handover["status"] == "draft"

    comp_res = client.post(
        f"/api/v1/handovers/{handover['id']}/complete",
        json={"outgoing_staff_id": "RN-DAY-01", "incoming_staff_id": "RN-NIGHT-01"},
    )
    assert comp_res.status_code == 200
    assert comp_res.json()["status"] == "completed"


def test_signal_upload_does_not_fake_extraction(client: TestClient):
    patient = _create_sample_patient(client, "MS-TEST-SIG", "LR-16")
    svg_bytes = b"<svg xmlns='http://www.w3.org/2000/svg' width='100' height='50'></svg>"
    res = client.post(
        "/api/v1/signals/upload",
        data={"patient_id": patient["id"]},
        files={"file": ("demo_ctg.svg", svg_bytes, "image/svg+xml")},
    )
    assert res.status_code == 201
    sig = res.json()
    assert sig["extraction_status"] == "pending_algorithm"
    # Wording changed in the completion pass: the old text ("extraction algorithm pending") implied the
    # feature was forthcoming. All behavioural assertions are unchanged; only the exact message differs.
    assert "not implemented" in sig["status_message"].lower()
    assert "manual annotation" in sig["status_message"].lower()
    assert sig["extracted_values"]["extraction_algorithm_implemented"] is False
    uploaded_file = Path(settings.UPLOAD_DIR) / sig["stored_filename"]
    assert uploaded_file.is_file()
    assert _is_within(uploaded_file, Path(os.environ["MATERNA_TEST_UPLOADS"]))
