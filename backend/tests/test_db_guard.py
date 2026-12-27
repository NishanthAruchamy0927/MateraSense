"""Safety tests for the protected incident database and the destructive seed paths."""
import sqlite3
from pathlib import Path

import pytest

import seed
from app.core import db_guard
from app.core.config import BACKEND_DIR, Settings, settings
from app.core.db_guard import ProtectedDatabaseError, assert_database_safe, database_protection_reason
from conftest import make_patient


def _make_db(path: Path, patient_identifier: str | None) -> Path:
    conn = sqlite3.connect(path)
    conn.execute("CREATE TABLE patients (id TEXT PRIMARY KEY, patient_identifier TEXT)")
    if patient_identifier:
        conn.execute("INSERT INTO patients VALUES ('x', ?)", (patient_identifier,))
    conn.commit()
    conn.close()
    return path


def test_legacy_incident_filename_is_refused(tmp_path):
    with pytest.raises(ProtectedDatabaseError):
        assert_database_safe(f"sqlite:///{(tmp_path / 'maternasense.db').as_posix()}")


def test_renamed_copy_of_incident_database_is_refused_by_fingerprint(tmp_path):
    copy = _make_db(tmp_path / "totally_innocent_name.db", db_guard.INCIDENT_FINGERPRINT_PATIENT)
    assert database_protection_reason(copy)
    with pytest.raises(ProtectedDatabaseError):
        assert_database_safe(f"sqlite:///{copy.as_posix()}")


def test_incident_evidence_directory_is_refused(tmp_path):
    d = tmp_path / "incident_evidence"
    d.mkdir()
    assert database_protection_reason(d / "anything.db")


def test_ordinary_demo_database_is_allowed(tmp_path):
    assert_database_safe(f"sqlite:///{_make_db(tmp_path / 'demo.db', 'MS-SYN-001').as_posix()}")
    assert_database_safe(f"sqlite:///{(tmp_path / 'does_not_exist_yet.db').as_posix()}")


def test_fingerprint_check_does_not_modify_the_file(tmp_path):
    copy = _make_db(tmp_path / "copy.db", db_guard.INCIDENT_FINGERPRINT_PATIENT)
    before = copy.read_bytes()
    database_protection_reason(copy)
    assert copy.read_bytes() == before


def test_default_database_is_isolated_absolute_and_not_the_incident_file():
    default = Settings(DATABASE_URL=Settings.model_fields["DATABASE_URL"].default)
    path = db_guard.sqlite_path_from_url(default.DATABASE_URL)
    assert path.is_absolute()
    assert path.name != "maternasense.db"
    assert "data" in path.parts and "demo" in path.parts
    assert not database_protection_reason(path)


def test_relative_sqlite_url_resolves_against_backend_dir_not_cwd(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    s = Settings(DATABASE_URL="sqlite:///./some_demo.db")
    resolved = db_guard.sqlite_path_from_url(s.DATABASE_URL)
    assert resolved == (BACKEND_DIR / "some_demo.db").resolve()


def test_legacy_reseed_endpoint_is_gone_and_deletes_nothing(api_client):
    p = make_patient(api_client)
    res = api_client.post("/api/v1/settings/reseed-demo")
    assert res.status_code == 410
    assert api_client.get(f"/api/v1/patients/{p['id']}").status_code == 200


def test_demo_initialize_never_touches_existing_data(api_client):
    p = make_patient(api_client)
    res = api_client.post("/api/v1/settings/demo-data/initialize")
    assert res.status_code == 200
    assert res.json()["seeded"] is False
    patients = api_client.get("/api/v1/patients").json()
    assert [x["id"] for x in patients] == [p["id"]]  # nothing added, nothing removed


def test_seed_reset_requires_exact_confirmation_path(tmp_path, monkeypatch):
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker

    from app.core.database import Base

    eng = create_engine(f"sqlite:///{(tmp_path / 'demo_x.db').as_posix()}", future=True)
    Base.metadata.create_all(bind=eng)
    monkeypatch.setattr(seed, "engine", eng)
    db = sessionmaker(bind=eng, future=True)()
    try:
        with pytest.raises(seed.UnsafeSeedOperation):
            seed.seed_database(db, reset_existing=True)
        with pytest.raises(seed.UnsafeSeedOperation):
            seed.seed_database(db, reset_existing=True, confirm_reset_path=str(tmp_path / "other.db"))
    finally:
        db.close()
        eng.dispose()


def test_seed_is_idempotent_and_labels_everything_synthetic(tmp_path, monkeypatch):
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker

    from app.core.database import Base
    from app.models.models import Alert, Observation, Patient

    eng = create_engine(f"sqlite:///{(tmp_path / 'demo_y.db').as_posix()}", future=True)
    Base.metadata.create_all(bind=eng)
    monkeypatch.setattr(seed, "engine", eng)
    db = sessionmaker(bind=eng, future=True)()
    try:
        first = seed.seed_database(db)
        assert first["seeded"] is True
        counts = (db.query(Patient).count(), db.query(Observation).count(), db.query(Alert).count())
        second = seed.seed_database(db)
        assert second["seeded"] is False
        assert counts == (db.query(Patient).count(), db.query(Observation).count(), db.query(Alert).count())
        assert all(p.is_synthetic for p in db.query(Patient))
        ids = sorted(p.patient_identifier for p in db.query(Patient))
        assert ids[0] == "MS-SYN-001" and all(i.startswith("MS-SYN-") for i in ids)
    finally:
        db.close()
        eng.dispose()


def test_seed_refuses_a_protected_database(tmp_path, monkeypatch):
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker

    protected = _make_db(tmp_path / "renamed.db", db_guard.INCIDENT_FINGERPRINT_PATIENT)
    eng = create_engine(f"sqlite:///{protected.as_posix()}", future=True)
    monkeypatch.setattr(seed, "engine", eng)
    db = sessionmaker(bind=eng, future=True)()
    try:
        with pytest.raises(seed.UnsafeSeedOperation):
            seed.seed_database(db)
    finally:
        db.close()
        eng.dispose()
