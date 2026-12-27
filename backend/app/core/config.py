from pathlib import Path
from typing import Any, Dict, List, Optional
from pydantic import SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


DEFAULT_CLINICAL_CONFIG: Dict[str, Any] = {
    "disclaimer": "Research prototype — not for clinical decision-making. Demonstration thresholds only.",
    "validation": {
        "fhr_min_bpm": 40,
        "fhr_max_bpm": 240,
        "pulse_min_bpm": 30,
        "pulse_max_bpm": 220,
        "sbp_min_mmhg": 50,
        "sbp_max_mmhg": 260,
        "dbp_min_mmhg": 25,
        "dbp_max_mmhg": 160,
        "temp_min_c": 32.0,
        "temp_max_c": 42.5,
        "dilation_min_cm": 0.0,
        "dilation_max_cm": 10.0,
        "contractions_min": 0,
        "contractions_max": 12,
        "contraction_duration_min_sec": 0,
        "contraction_duration_max_sec": 180,
        "duplicate_window_minutes": 5,
        "stale_observation_minutes": 90,
        "max_future_minutes": 5,
    },
    "demo_alerts": {
        "fhr_critical_low_bpm": 100,
        "fhr_critical_high_bpm": 175,
        "fhr_urgent_low_bpm": 110,
        "fhr_urgent_high_bpm": 160,
        "sbp_critical_high_mmhg": 160,
        "dbp_critical_high_mmhg": 110,
        "sbp_urgent_high_mmhg": 140,
        "dbp_urgent_high_mmhg": 90,
        "sbp_critical_low_mmhg": 85,
        "pulse_urgent_high_bpm": 115,
        "pulse_critical_high_bpm": 130,
        "temp_urgent_high_c": 38.0,
        "contractions_tachysystole_threshold": 6,
        "overdue_active_minutes": 30,
        "overdue_latent_minutes": 60,
        "min_dilation_progress_hours": 4.0,
    },
}


BACKEND_DIR = Path(__file__).resolve().parents[2]
PROJECT_DIR = BACKEND_DIR.parent
DEFAULT_DATA_DIR = BACKEND_DIR / "data" / "demo"


def _resolve_sqlite_url(url: str) -> str:
    """Make SQLite URLs absolute and CWD-independent.

    Relative SQLite paths historically resolved against the process working directory,
    which made the *actual* database file ambiguous (see docs/DATABASE_INCIDENT_REVIEW.md).
    Relative paths are now resolved against the backend directory, deterministically.
    """
    prefix = "sqlite:///"
    if not url.startswith(prefix) or url.startswith("sqlite:///:memory:") or url == "sqlite://":
        return url
    raw = url[len(prefix):]
    path = Path(raw)
    # "sqlite:////abs/path" -> raw == "/abs/path"; Windows "sqlite:///C:/x" -> raw == "C:/x"
    if not path.is_absolute():
        path = (BACKEND_DIR / path).resolve()
    return f"{prefix}{path.as_posix()}"


class Settings(BaseSettings):
    APP_NAME: str = "MaternaSense AI"
    APP_VERSION: str = "1.0.0-research-prototype"
    API_V1_PREFIX: str = "/api/v1"
    # Environment label shown in the UI: demo | research | test
    APP_ENV: str = "demo"
    # Default database is an isolated *demo* database. It is never the legacy incident database.
    DATABASE_URL: str = f"sqlite:///{(DEFAULT_DATA_DIR / 'maternasense_demo.db').as_posix()}"
    UPLOAD_DIR: str = str(DEFAULT_DATA_DIR / "uploads" / "signals")
    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173,http://localhost:4173,http://127.0.0.1:4173,http://localhost:8000,http://127.0.0.1:8000"
    OVERDUE_ACTIVE_MINUTES: int = 30
    OVERDUE_LATENT_MINUTES: int = 60
    # Optional shared access token. When set, every API route except /health requires
    # "Authorization: Bearer <token>". Unset = controlled demo mode (clearly flagged in the UI).
    API_ACCESS_TOKEN: Optional[str] = None
    # Directory of the built frontend (frontend/dist). Served by the backend for single-origin use.
    FRONTEND_DIST: Optional[str] = None
    # Seconds between background overdue-observation sweeps. 0 disables the sweep.
    OVERDUE_SWEEP_SECONDS: int = 60
    MAX_UPLOAD_BYTES: int = 10 * 1024 * 1024
    # Ward assistant (Google Gemini). Unset = the assistant is off and nothing is sent to Google.
    GEMINI_API_KEY: Optional[SecretStr] = None
    GEMINI_MODEL: str = "gemini-helium"

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    @model_validator(mode="after")
    def _normalise_paths(self) -> "Settings":
        object.__setattr__(self, "DATABASE_URL", _resolve_sqlite_url(self.DATABASE_URL))
        up = Path(self.UPLOAD_DIR)
        if not up.is_absolute():
            up = (BACKEND_DIR / up).resolve()
        object.__setattr__(self, "UPLOAD_DIR", str(up))
        return self

    @property
    def cors_origins_list(self) -> List[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]

    @property
    def upload_path(self) -> Path:
        path = Path(self.UPLOAD_DIR)
        path.mkdir(parents=True, exist_ok=True)
        return path

    @property
    def frontend_dist_path(self) -> Optional[Path]:
        candidate = Path(self.FRONTEND_DIST) if self.FRONTEND_DIST else (PROJECT_DIR / "frontend" / "dist")
        return candidate if (candidate / "index.html").is_file() else None


settings = Settings()
