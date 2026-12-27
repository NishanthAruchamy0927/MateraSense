import os
import tempfile
from pathlib import Path

import pytest
from sqlalchemy.engine import make_url


BACKEND_DIR = Path(__file__).resolve().parents[1]
PROJECT_DIR = BACKEND_DIR.parent
PROTECTED_DATABASE = BACKEND_DIR / "maternasense.db"
PROTECTED_UPLOADS = BACKEND_DIR / "uploads" / "signals"
PRESERVATION_BACKUP = Path(
    r"C:\Users\samik\Downloads\MaternaSense_Incident_Backups\20261207_230057"
)


def _is_within(path: Path, parent: Path) -> bool:
    try:
        path.relative_to(parent)
        return True
    except ValueError:
        return False


def _validate_isolated_path(path: Path, root: Path, label: str) -> None:
    resolved = path.resolve()
    if not resolved.is_absolute():
        raise ValueError(f"{label} must be absolute: {resolved}")
    if not _is_within(resolved, root):
        raise ValueError(f"{label} must be inside the disposable test root: {resolved}")
    if _is_within(resolved, PROJECT_DIR.resolve()) or _is_within(
        PROJECT_DIR.resolve(), resolved
    ):
        raise ValueError(f"{label} overlaps the protected project directory: {resolved}")
    if _is_within(resolved, PRESERVATION_BACKUP.resolve()) or _is_within(
        PRESERVATION_BACKUP.resolve(), resolved
    ):
        raise ValueError(f"{label} overlaps the preservation backup: {resolved}")


try:
    TEST_ROOT = Path(
        tempfile.mkdtemp(prefix="maternasense-pytest-")
    ).resolve(strict=True)
    TEST_DATABASE = TEST_ROOT / "database" / "maternasense-test.db"
    TEST_UPLOADS = TEST_ROOT / "uploads" / "signals"

    _validate_isolated_path(TEST_ROOT, TEST_ROOT, "Test root")
    _validate_isolated_path(TEST_DATABASE, TEST_ROOT, "DATABASE_URL path")
    _validate_isolated_path(TEST_UPLOADS, TEST_ROOT, "UPLOAD_DIR")
    if TEST_DATABASE == PROTECTED_DATABASE.resolve():
        raise ValueError("DATABASE_URL points to the protected project database")
    if _is_within(TEST_DATABASE, PRESERVATION_BACKUP.resolve()):
        raise ValueError("DATABASE_URL points into the preservation backup")
    if _is_within(TEST_UPLOADS, PROTECTED_UPLOADS.resolve()) or _is_within(
        PROTECTED_UPLOADS.resolve(), TEST_UPLOADS
    ):
        raise ValueError("UPLOAD_DIR overlaps the original signal directory")

    TEST_DATABASE.parent.mkdir(parents=True, exist_ok=True)
    TEST_UPLOADS.mkdir(parents=True, exist_ok=True)

    os.environ["DATABASE_URL"] = f"sqlite:///{TEST_DATABASE.as_posix()}"
    os.environ["UPLOAD_DIR"] = str(TEST_UPLOADS)
    os.environ["OVERDUE_SWEEP_SECONDS"] = "0"  # no background task during tests
    os.environ["API_ACCESS_TOKEN"] = ""
    os.environ["MATERNA_TEST_ROOT"] = str(TEST_ROOT)
    os.environ["MATERNA_TEST_DATABASE"] = str(TEST_DATABASE)
    os.environ["MATERNA_TEST_UPLOADS"] = str(TEST_UPLOADS)

    configured_url = make_url(os.environ["DATABASE_URL"])
    if configured_url.drivername != "sqlite" or not configured_url.database:
        raise ValueError("DATABASE_URL must identify a file-backed SQLite database")
    configured_database = Path(configured_url.database).resolve()
    _validate_isolated_path(configured_database, TEST_ROOT, "DATABASE_URL path")
    if configured_database != TEST_DATABASE.resolve():
        raise ValueError("DATABASE_URL did not resolve to the allocated test database")
    if not configured_database.is_absolute():
        raise ValueError("DATABASE_URL path must be absolute")

    from app.core.config import settings
    from app.core.database import engine

    global_engine_database = engine.url.database
    if engine.dialect.name != "sqlite" or not global_engine_database:
        raise ValueError("The application global engine is not file-backed SQLite")
    _validate_isolated_path(
        Path(global_engine_database), TEST_ROOT, "Global SQLAlchemy engine"
    )
    if Path(global_engine_database).resolve() != TEST_DATABASE.resolve():
        raise ValueError("The global SQLAlchemy engine is not using the test database")
    if Path(settings.UPLOAD_DIR).resolve() != TEST_UPLOADS.resolve():
        raise ValueError("Application settings are not using the test upload directory")
except Exception as exc:
    pytest.exit(f"MaternaSense fail-closed test isolation setup failed: {exc}", returncode=4)


# ---------------------------------------------------------------------------------------------
# Shared fixtures for the completion-pass test suites (each test gets its own disposable DB).
# ---------------------------------------------------------------------------------------------
@pytest.fixture()
def api_client(tmp_path):
    from fastapi.testclient import TestClient
    from sqlalchemy import create_engine, event
    from sqlalchemy.orm import sessionmaker

    from app.core.database import Base, get_db
    from app.main import app

    db_file = tmp_path / "isolated_test.db"
    test_engine = create_engine(
        f"sqlite:///{db_file}", connect_args={"check_same_thread": False}, future=True
    )

    @event.listens_for(test_engine, "connect")
    def enable_sqlite_constraints(connection, _record):
        cursor = connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.execute("PRAGMA journal_mode=WAL")
        cursor.close()

    Session = sessionmaker(autocommit=False, autoflush=False, bind=test_engine, future=True)
    Base.metadata.create_all(bind=test_engine)

    def override_get_db():
        db = Session()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as c:
        c.session_factory = Session  # type: ignore[attr-defined]
        yield c
    app.dependency_overrides.clear()
    test_engine.dispose()


def make_patient(client, identifier="MS-T-001", bed="LR-01", hours_ago=3, stage="active_first"):
    from datetime import timedelta

    from app.core.time_utils import utc_now

    res = client.post(
        "/api/v1/patients",
        json={
            "patient_identifier": identifier,
            "display_label": f"Synthetic {identifier}",
            "bed_number": bed,
            "admission_time": (utc_now() - timedelta(hours=hours_ago)).isoformat(),
            "labour_stage": stage,
        },
    )
    assert res.status_code == 201, res.text
    return res.json()


def make_obs(client, patient_id, minutes_ago=5, **vals):
    from datetime import timedelta

    from app.core.time_utils import utc_now

    body = {"recorded_at": (utc_now() - timedelta(minutes=minutes_ago)).isoformat(), "fetal_heart_rate": 140, "allow_warnings": True, **vals}
    res = client.post(f"/api/v1/patients/{patient_id}/observations", json=body)
    assert res.status_code == 201, res.text
    return res.json()
