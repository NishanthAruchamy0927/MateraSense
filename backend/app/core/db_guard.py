"""Protected-database guard.

Background: the Phase 1 audit accidentally ran a destructive demo reseed against a pre-existing
database (see docs/DATABASE_INCIDENT_REVIEW.md). The incident-affected database is evidence and
must never be opened by the application, re-seeded, migrated, or modified.

This module fails closed. The application refuses to start (and the seed CLI refuses to run) if
the configured SQLite file looks like the protected incident artifact, identified by:

1. its legacy file name (``maternasense.db``), or
2. living inside an ``incident_evidence`` directory, or
3. containing the incident fingerprint patient identifier (``MS-PH1-AUDIT-001``) - this catches
   copies of the database that were renamed or moved.

The fingerprint check opens the file strictly read-only (``mode=ro``).
"""
from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Optional

from sqlalchemy.engine import make_url

LEGACY_INCIDENT_DB_NAMES = {"maternasense.db"}
INCIDENT_FINGERPRINT_PATIENT = "MS-PH1-AUDIT-001"
EVIDENCE_DIR_NAMES = {"incident_evidence", "maternasense_incident_backups"}


class ProtectedDatabaseError(RuntimeError):
    """Raised when the configured database is (or appears to be) the protected incident artifact."""


def sqlite_path_from_url(database_url: str) -> Optional[Path]:
    url = make_url(database_url)
    if url.get_backend_name() != "sqlite" or not url.database or url.database == ":memory:":
        return None
    return Path(url.database)


def _contains_fingerprint(path: Path) -> bool:
    if not path.is_file():
        return False
    try:
        uri = f"file:{path.resolve().as_posix()}?mode=ro"
        conn = sqlite3.connect(uri, uri=True, timeout=2)
        try:
            row = conn.execute(
                "SELECT 1 FROM patients WHERE patient_identifier = ? LIMIT 1",
                (INCIDENT_FINGERPRINT_PATIENT,),
            ).fetchone()
            return row is not None
        finally:
            conn.close()
    except sqlite3.Error:
        # Not a readable SQLite DB with a patients table (e.g. brand new / empty file): not the incident DB.
        return False


def database_protection_reason(path: Path) -> Optional[str]:
    """Return a human-readable reason if ``path`` must not be used, else None."""
    resolved = path.resolve()
    if resolved.name.lower() in LEGACY_INCIDENT_DB_NAMES:
        return (
            f"'{resolved.name}' is the legacy file name of the protected incident database. "
            "Use a different file name (default: data/demo/maternasense_demo.db)."
        )
    if any(part.lower() in EVIDENCE_DIR_NAMES for part in resolved.parts):
        return "The path is inside an incident-evidence directory."
    if _contains_fingerprint(resolved):
        return (
            f"The file contains incident fingerprint patient '{INCIDENT_FINGERPRINT_PATIENT}'; "
            "it is a copy of the protected incident database."
        )
    return None


def assert_database_safe(database_url: str) -> None:
    path = sqlite_path_from_url(database_url)
    if path is None:
        return
    reason = database_protection_reason(path)
    if reason:
        raise ProtectedDatabaseError(
            "Refusing to use this database because it is protected incident evidence. "
            + reason
            + " See docs/DATABASE_INCIDENT_REVIEW.md."
        )
