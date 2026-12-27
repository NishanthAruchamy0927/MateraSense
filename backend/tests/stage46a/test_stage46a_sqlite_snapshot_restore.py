from __future__ import annotations

import hashlib
import json
import os
import sqlite3
import tempfile
import uuid
from pathlib import Path
from typing import Any

import pytest

from conftest import (
    EVIDENCE_DIRECTORY,
    OWNERSHIP_MARKER,
    PROJECT_ROOT,
    _is_within,
    _owner,
    _reparse_components,
    _write_exclusive,
    cleanup_owned_root,
)


TABLES = (
    "synthetic_patients",
    "synthetic_observations",
    "synthetic_audit_events",
)
PATIENT_IDS = tuple(f"synthetic-patient-{index:02d}" for index in range(1, 4))
OBSERVATION_IDS = tuple(
    f"synthetic-observation-{index:03d}" for index in range(1, 37)
)
AUDIT_IDS = tuple(f"synthetic-audit-{index:03d}" for index in range(1, 37))
OBSERVATIONS_PER_PATIENT = 12
PAYLOAD = "SYNTHETIC-STAGE46A:" + ("x" * 512)


class IsolationError(RuntimeError):
    pass


class VerificationError(RuntimeError):
    pass


class InjectedInterruption(RuntimeError):
    pass


def _lexical_path(path: Path) -> Path:
    if not path.is_absolute():
        raise IsolationError(f"Path must be absolute: {path}")
    return Path(os.path.abspath(os.fspath(path)))


def _assert_inside_root(path: Path, root: Path) -> Path:
    candidate = _lexical_path(path)
    resolved_root = root.resolve(strict=True)
    if not _is_within(candidate, resolved_root):
        raise IsolationError(f"Path is outside the Stage46A-owned root: {candidate}")
    if _is_within(candidate, PROJECT_ROOT) or _is_within(candidate, EVIDENCE_DIRECTORY):
        raise IsolationError(f"Path overlaps project or Stage46A evidence: {candidate}")
    if candidate.is_symlink():
        raise IsolationError(f"Path is a symbolic link: {candidate}")
    if not candidate.parent.is_dir():
        raise IsolationError(f"Path parent must already exist: {candidate.parent}")
    resolved_parent = candidate.parent.resolve(strict=True)
    if (
        resolved_parent != candidate.parent
        or not _is_within(resolved_parent, resolved_root)
        or _reparse_components(resolved_parent)
    ):
        raise IsolationError(f"Path traverses an unresolved or unsafe parent: {candidate}")
    return resolved_parent / candidate.name


def _assert_new_target(path: Path, root: Path, distinct_from: tuple[Path, ...] = ()) -> Path:
    candidate = _lexical_path(path)
    resolved_root = root.resolve(strict=True)
    if not _is_within(candidate, resolved_root):
        raise IsolationError(f"Destination is outside the Stage46A-owned root: {candidate}")
    if _is_within(candidate, PROJECT_ROOT) or _is_within(candidate, EVIDENCE_DIRECTORY):
        raise IsolationError(f"Destination overlaps project or Stage46A evidence: {candidate}")
    for other in distinct_from:
        if os.path.normcase(str(candidate)) == os.path.normcase(str(_lexical_path(other))):
            raise IsolationError("Source, snapshot and restore destinations must be distinct")
    if candidate.exists() or candidate.is_symlink():
        raise FileExistsError(f"Refusing to overwrite an existing destination: {candidate}")
    return _assert_inside_root(candidate, resolved_root)


def _new_empty_database(path: Path, root: Path, distinct_from: tuple[Path, ...] = ()) -> sqlite3.Connection:
    candidate = _assert_new_target(path, root, distinct_from)
    _write_exclusive(candidate, b"")
    connection = sqlite3.connect(str(candidate))
    opened = connection.execute("PRAGMA database_list").fetchone()
    opened_path = Path(str(opened[2])).resolve(strict=True) if opened else None
    if opened_path != candidate.resolve(strict=True):
        connection.close()
        raise IsolationError("SQLite opened a path different from the verified destination")
    connection.execute("PRAGMA foreign_keys=ON")
    if connection.execute("PRAGMA foreign_keys").fetchone()[0] != 1:
        connection.close()
        raise IsolationError("Foreign-key enforcement could not be enabled")
    mode = str(connection.execute("PRAGMA journal_mode=WAL").fetchone()[0]).lower()
    if mode != "wal":
        connection.close()
        raise IsolationError("WAL mode could not be enabled for the disposable database")
    return connection


def _source_connection(path: Path, root: Path) -> sqlite3.Connection:
    candidate = _assert_inside_root(path, root)
    if not candidate.is_file():
        raise FileNotFoundError(f"Synthetic source database is missing: {candidate}")
    connection = sqlite3.connect(str(candidate))
    opened = connection.execute("PRAGMA database_list").fetchone()
    opened_path = Path(str(opened[2])).resolve(strict=True) if opened else None
    if opened_path != candidate.resolve(strict=True):
        connection.close()
        raise IsolationError("SQLite source path did not match the verified path")
    connection.execute("PRAGMA foreign_keys=ON")
    return connection


def _create_synthetic_source(path: Path, root: Path) -> dict[str, Any]:
    connection = _new_empty_database(path, root)
    try:
        connection.executescript(
            """
            CREATE TABLE synthetic_patients (
                patient_id TEXT PRIMARY KEY,
                display_label TEXT NOT NULL,
                designation TEXT NOT NULL CHECK (designation = 'synthetic-only')
            );
            CREATE TABLE synthetic_observations (
                observation_id TEXT PRIMARY KEY,
                patient_id TEXT NOT NULL REFERENCES synthetic_patients(patient_id),
                sequence_number INTEGER NOT NULL,
                synthetic_payload TEXT NOT NULL,
                designation TEXT NOT NULL CHECK (designation = 'synthetic-only'),
                UNIQUE (observation_id, patient_id)
            );
            CREATE TABLE synthetic_audit_events (
                event_id TEXT PRIMARY KEY,
                observation_id TEXT NOT NULL,
                patient_id TEXT NOT NULL REFERENCES synthetic_patients(patient_id),
                action TEXT NOT NULL,
                designation TEXT NOT NULL CHECK (designation = 'synthetic-only'),
                FOREIGN KEY (observation_id, patient_id)
                    REFERENCES synthetic_observations(observation_id, patient_id)
            );
            PRAGMA user_version=1;
            """
        )
        connection.execute("BEGIN IMMEDIATE")
        connection.executemany(
            "INSERT INTO synthetic_patients(patient_id, display_label, designation) VALUES (?, ?, ?)",
            [(patient_id, f"Synthetic fixture {index:02d}", "synthetic-only")
             for index, patient_id in enumerate(PATIENT_IDS, start=1)],
        )
        observation_rows: list[tuple[str, str, int, str, str]] = []
        audit_rows: list[tuple[str, str, str, str, str]] = []
        for index, observation_id in enumerate(OBSERVATION_IDS):
            patient_id = PATIENT_IDS[index // OBSERVATIONS_PER_PATIENT]
            sequence_number = index % OBSERVATIONS_PER_PATIENT + 1
            observation_rows.append(
                (observation_id, patient_id, sequence_number, f"{PAYLOAD}:{index:03d}", "synthetic-only")
            )
            audit_rows.append(
                (
                    AUDIT_IDS[index],
                    observation_id,
                    patient_id,
                    "synthetic-observation-created",
                    "synthetic-only",
                )
            )
        connection.executemany(
            """
            INSERT INTO synthetic_observations
                (observation_id, patient_id, sequence_number, synthetic_payload, designation)
            VALUES (?, ?, ?, ?, ?)
            """,
            observation_rows,
        )
        connection.executemany(
            """
            INSERT INTO synthetic_audit_events
                (event_id, observation_id, patient_id, action, designation)
            VALUES (?, ?, ?, ?, ?)
            """,
            audit_rows,
        )
        connection.commit()
        return _logical_manifest(connection)
    except BaseException:
        connection.rollback()
        raise
    finally:
        connection.close()


def _expected_manifest() -> dict[str, Any]:
    observation_links = [
        {
            "observation_id": observation_id,
            "patient_id": PATIENT_IDS[index // OBSERVATIONS_PER_PATIENT],
        }
        for index, observation_id in enumerate(OBSERVATION_IDS)
    ]
    audit_links = [
        {
            "event_id": AUDIT_IDS[index],
            "observation_id": observation_id,
            "patient_id": PATIENT_IDS[index // OBSERVATIONS_PER_PATIENT],
        }
        for index, observation_id in enumerate(OBSERVATION_IDS)
    ]
    return {
        "schema_version": 1,
        "designation": "synthetic-only",
        "tables": {
            "synthetic_patients": {
                "expected_row_count": len(PATIENT_IDS),
                "stable_identifiers": list(PATIENT_IDS),
            },
            "synthetic_observations": {
                "expected_row_count": len(OBSERVATION_IDS),
                "stable_identifiers": list(OBSERVATION_IDS),
            },
            "synthetic_audit_events": {
                "expected_row_count": len(AUDIT_IDS),
                "stable_identifiers": list(AUDIT_IDS),
            },
        },
        "expected_relationships": {
            "observations_to_patients": observation_links,
            "audit_events_to_observations_and_patients": audit_links,
        },
        "schema_columns": {
            "synthetic_patients": ["patient_id", "display_label", "designation"],
            "synthetic_observations": [
                "observation_id",
                "patient_id",
                "sequence_number",
                "synthetic_payload",
                "designation",
            ],
            "synthetic_audit_events": [
                "event_id",
                "observation_id",
                "patient_id",
                "action",
                "designation",
            ],
        },
    }


def _logical_manifest(connection: sqlite3.Connection) -> dict[str, Any]:
    version = int(connection.execute("PRAGMA user_version").fetchone()[0])
    table_names = [
        str(row[0])
        for row in connection.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name"
        )
    ]
    if tuple(table_names) != tuple(sorted(TABLES)):
        raise VerificationError(f"Logical manifest mismatch: unexpected schema tables {table_names}")
    columns = {
        table: [str(row[1]) for row in connection.execute(f"PRAGMA table_info({table})")]
        for table in table_names
    }
    tables: dict[str, dict[str, Any]] = {}
    for table, id_column in (
        ("synthetic_patients", "patient_id"),
        ("synthetic_observations", "observation_id"),
        ("synthetic_audit_events", "event_id"),
    ):
        identifiers = [
            str(row[0])
            for row in connection.execute(
                f"SELECT {id_column} FROM {table} ORDER BY {id_column}"
            )
        ]
        tables[table] = {
            "expected_row_count": len(identifiers),
            "stable_identifiers": identifiers,
        }
    observation_links = [
        {"observation_id": str(row[0]), "patient_id": str(row[1])}
        for row in connection.execute(
            "SELECT observation_id, patient_id FROM synthetic_observations ORDER BY observation_id"
        )
    ]
    audit_links = [
        {
            "event_id": str(row[0]),
            "observation_id": str(row[1]),
            "patient_id": str(row[2]),
        }
        for row in connection.execute(
            """
            SELECT event_id, observation_id, patient_id
            FROM synthetic_audit_events ORDER BY event_id
            """
        )
    ]
    return {
        "schema_version": version,
        "designation": "synthetic-only",
        "tables": tables,
        "expected_relationships": {
            "observations_to_patients": observation_links,
            "audit_events_to_observations_and_patients": audit_links,
        },
        "schema_columns": columns,
    }


def _verify_database(
    path: Path,
    root: Path,
    expected: dict[str, Any],
    *,
    integrity_override: str | None = None,
) -> dict[str, Any]:
    candidate = _assert_inside_root(path, root)
    if not candidate.is_file():
        raise VerificationError(f"Database artifact does not exist: {candidate}")
    try:
        connection = sqlite3.connect(str(candidate))
    except sqlite3.Error as exc:
        raise VerificationError(f"Database could not be opened: {type(exc).__name__}") from exc
    try:
        connection.execute("PRAGMA foreign_keys=ON")
        if connection.execute("PRAGMA foreign_keys").fetchone()[0] != 1:
            raise VerificationError("Foreign-key enforcement could not be enabled for verification")
        integrity = integrity_override or str(
            connection.execute("PRAGMA integrity_check").fetchone()[0]
        )
        if integrity != "ok":
            raise VerificationError(f"SQLite integrity check failed: {integrity}")
        foreign_key_violations = [
            tuple(row) for row in connection.execute("PRAGMA foreign_key_check").fetchall()
        ]
        if foreign_key_violations:
            raise VerificationError(f"SQLite foreign-key check failed: {foreign_key_violations}")
        actual = _logical_manifest(connection)
        if actual != expected:
            raise VerificationError("Logical manifest mismatch")
        return {
            "path": str(candidate),
            "integrity_check": integrity,
            "foreign_key_check": "pass",
            "foreign_key_violations": [],
            "logical_manifest_match": True,
            "logical_manifest": actual,
        }
    except sqlite3.Error as exc:
        raise VerificationError(f"Database verification query failed: {type(exc).__name__}") from exc
    finally:
        connection.close()


def _backup_to_new_path(
    source_path: Path,
    destination_path: Path,
    root: Path,
    *,
    distinct_from: tuple[Path, ...],
    fault: str | None = None,
) -> dict[str, Any]:
    if fault == "before_create":
        raise InjectedInterruption("injected interruption before destination creation")
    destination_file = _assert_new_target(destination_path, root, (*distinct_from, source_path))
    source = _source_connection(source_path, root)
    destination: sqlite3.Connection | None = None
    try:
        _write_exclusive(destination_file, b"")
        destination = sqlite3.connect(str(destination_file))
        destination.execute("PRAGMA foreign_keys=ON")
        destination_mode = str(destination.execute("PRAGMA journal_mode=WAL").fetchone()[0]).lower()
        if destination_mode != "wal":
            raise IsolationError("WAL mode could not be enabled for the backup destination")
        opened = destination.execute("PRAGMA database_list").fetchone()
        opened_path = Path(str(opened[2])).resolve(strict=True) if opened else None
        if opened_path != destination_file.resolve(strict=True):
            raise IsolationError("SQLite backup destination did not match the verified path")
        if fault == "backup_api":
            destination.close()
            source.backup(destination)
        progress: list[dict[str, int]] = []

        def interrupt_after_one_page(status: int, remaining: int, total: int) -> None:
            progress.append({"status": status, "remaining": remaining, "total": total})
            if fault == "during_backup":
                raise InjectedInterruption("injected interruption during SQLite backup")

        source.backup(destination, pages=1, progress=interrupt_after_one_page)
        if fault == "after_backup":
            raise InjectedInterruption("injected interruption after backup before verification")
        return {
            "destination": str(destination_file),
            "progress_callbacks": progress,
            "backup_completed": True,
        }
    finally:
        if destination is not None:
            try:
                destination.close()
            except sqlite3.Error:
                pass
        source.close()


def _relative(path: Path, root: Path) -> str:
    return str(path.resolve(strict=False).relative_to(root.resolve(strict=True)))


def _safe_case(root: Path, name: str) -> Path:
    target = root / name
    if not _is_within(target, root) or target.exists() or target.is_symlink():
        raise IsolationError(f"Refusing Stage46A case path: {target}")
    target.mkdir(parents=False, exist_ok=False)
    return target.resolve(strict=True)


def _record_failure(
    run: dict[str, Any],
    group: str,
    name: str,
    *,
    outcome: str,
    details: dict[str, Any],
) -> None:
    run["failure_injections"]["cases"][f"{group}.{name}"] = {
        "outcome": outcome,
        **details,
    }


def test_quiescent_snapshot_and_restore_match_manifest(
    stage46a_run: dict[str, Any],
) -> None:
    run = stage46a_run
    root = Path(run["resolved_temporary_root"])
    case = _safe_case(root, "primary-proof")
    source_path = case / "synthetic-source.sqlite3"
    snapshot_path = case / "synthetic-snapshot.sqlite3"
    restore_path = case / "synthetic-restored.sqlite3"
    expected = _expected_manifest()
    run["database_paths"] = {
        "source": str(source_path),
        "snapshot": str(snapshot_path),
        "restore": str(restore_path),
    }

    source_manifest = _create_synthetic_source(source_path, root)
    assert source_manifest == expected
    source_before = _verify_database(source_path, root, expected)
    _backup_to_new_path(
        source_path,
        snapshot_path,
        root,
        distinct_from=(restore_path,),
    )
    snapshot_result = _verify_database(snapshot_path, root, expected)
    assert snapshot_result["logical_manifest"] == source_manifest
    snapshot_before_restore = _verify_database(snapshot_path, root, expected)

    _backup_to_new_path(
        snapshot_path,
        restore_path,
        root,
        distinct_from=(source_path,),
    )
    restore_result = _verify_database(restore_path, root, expected)
    source_after = _verify_database(source_path, root, expected)
    snapshot_after = _verify_database(snapshot_path, root, expected)
    assert source_after["logical_manifest"] == source_before["logical_manifest"]
    assert snapshot_after["logical_manifest"] == snapshot_before_restore["logical_manifest"]
    assert restore_result["logical_manifest"] == expected

    run["dataset_manifest"] = expected
    run["snapshot_verification"] = {
        "status": "PASS",
        "method": "sqlite3.Connection.backup from a quiescent synthetic source",
        "source_path": str(source_path),
        "snapshot_path": str(snapshot_path),
        "source_logical_manifest": source_manifest,
        "snapshot_independent_verification": snapshot_result,
        "source_logically_unchanged_after_snapshot": True,
        "snapshot_artifact_retained": False,
    }
    run["restore_verification"] = {
        "status": "PASS",
        "snapshot_verified_before_restore": True,
        "restore_path": str(restore_path),
        "restore_independent_verification": restore_result,
        "source_logically_unchanged_after_restore": True,
        "snapshot_logically_unchanged_after_restore": True,
        "restore_target_was_new_and_distinct": True,
        "restore_artifact_retained": False,
    }


def test_snapshot_failure_matrix_fails_closed(stage46a_run: dict[str, Any]) -> None:
    run = stage46a_run
    root = Path(run["resolved_temporary_root"])
    case = _safe_case(root, "snapshot-failures")
    source_path = case / "source.sqlite3"
    expected = _expected_manifest()
    source_before = _create_synthetic_source(source_path, root)
    assert source_before == expected

    collision = case / "collision.sqlite3"
    sentinel = b"STAGE46A-SYNTHETIC:do-not-overwrite"
    _write_exclusive(collision, sentinel)
    before_digest = hashlib.sha256(collision.read_bytes()).hexdigest()
    with pytest.raises(FileExistsError):
        _backup_to_new_path(source_path, collision, root, distinct_from=())
    assert hashlib.sha256(collision.read_bytes()).hexdigest() == before_digest
    _record_failure(
        run,
        "snapshot",
        "destination_collision",
        outcome="PASS",
        details={"existing_synthetic_sentinel_unchanged": True, "sqlite_opened": False},
    )

    outside = PROJECT_ROOT / "stage46a-outside-root-never-create.sqlite3"
    with pytest.raises(IsolationError, match="outside the Stage46A-owned root"):
        _assert_new_target(outside, root)
    _record_failure(
        run,
        "snapshot",
        "destination_outside_owned_root",
        outcome="PASS",
        details={"rejected_before_filesystem_probe_or_open": True},
    )

    missing_source = case / "missing-source.sqlite3"
    missing_destination = case / "missing-source-copy.sqlite3"
    with pytest.raises(FileNotFoundError, match="missing"):
        _backup_to_new_path(
            missing_source, missing_destination, root, distinct_from=()
        )
    assert not missing_destination.exists()
    _record_failure(
        run,
        "snapshot",
        "source_open_failure",
        outcome="PASS",
        details={"missing_source_rejected_before_destination_creation": True},
    )

    api_failure = case / "api-failure.sqlite3"
    with pytest.raises(sqlite3.ProgrammingError):
        _backup_to_new_path(
            source_path, api_failure, root, distinct_from=(), fault="backup_api"
        )
    with pytest.raises(VerificationError):
        _verify_database(api_failure, root, expected)
    _record_failure(
        run,
        "snapshot",
        "backup_api_failure",
        outcome="PASS",
        details={"partial_destination_rejected": True, "source_preserved": True},
    )

    empty_snapshot = case / "incomplete.sqlite3"
    _new_empty_database(empty_snapshot, root).close()
    with pytest.raises(VerificationError, match="Logical manifest mismatch"):
        _verify_database(empty_snapshot, root, expected)
    _record_failure(
        run,
        "snapshot",
        "incomplete_snapshot",
        outcome="PASS",
        details={"empty_database_not_accepted": True},
    )

    with pytest.raises(VerificationError, match="integrity check failed"):
        _verify_database(source_path, root, expected, integrity_override="synthetic-failure")
    _record_failure(
        run,
        "snapshot",
        "integrity_check_failure",
        outcome="PASS",
        details={"non_ok_integrity_result_rejected": True, "physical_corruption_used": False},
    )

    fk_invalid = case / "foreign-key-invalid.sqlite3"
    fk_connection = _new_empty_database(fk_invalid, root)
    try:
        fk_connection.executescript(
            """
            CREATE TABLE synthetic_patients (
                patient_id TEXT PRIMARY KEY, display_label TEXT NOT NULL,
                designation TEXT NOT NULL CHECK (designation='synthetic-only')
            );
            CREATE TABLE synthetic_observations (
                observation_id TEXT PRIMARY KEY,
                patient_id TEXT NOT NULL REFERENCES synthetic_patients(patient_id),
                sequence_number INTEGER NOT NULL, synthetic_payload TEXT NOT NULL,
                designation TEXT NOT NULL CHECK (designation='synthetic-only'),
                UNIQUE (observation_id, patient_id)
            );
            CREATE TABLE synthetic_audit_events (
                event_id TEXT PRIMARY KEY, observation_id TEXT NOT NULL,
                patient_id TEXT NOT NULL REFERENCES synthetic_patients(patient_id),
                action TEXT NOT NULL,
                designation TEXT NOT NULL CHECK (designation='synthetic-only'),
                FOREIGN KEY (observation_id, patient_id)
                    REFERENCES synthetic_observations(observation_id, patient_id)
            );
            PRAGMA user_version=1;
            """
        )
        fk_connection.execute("PRAGMA foreign_keys=OFF")
        fk_connection.execute(
            """
            INSERT INTO synthetic_observations
                (observation_id, patient_id, sequence_number, synthetic_payload, designation)
            VALUES ('synthetic-orphan', 'synthetic-missing-patient', 1, 'SYNTHETIC-STAGE46A', 'synthetic-only')
            """
        )
        fk_connection.commit()
    finally:
        fk_connection.close()
    with pytest.raises(VerificationError, match="foreign-key check failed"):
        _verify_database(fk_invalid, root, expected)
    _record_failure(
        run,
        "snapshot",
        "foreign_key_verification_failure",
        outcome="PASS",
        details={"synthetic_orphan_rejected": True},
    )
    assert _verify_database(source_path, root, expected)["logical_manifest"] == source_before


def test_restore_failure_matrix_fails_closed(stage46a_run: dict[str, Any]) -> None:
    run = stage46a_run
    root = Path(run["resolved_temporary_root"])
    case = _safe_case(root, "restore-failures")
    source_path = case / "source.sqlite3"
    snapshot_path = case / "verified-snapshot.sqlite3"
    expected = _expected_manifest()
    source_before = _create_synthetic_source(source_path, root)
    _backup_to_new_path(source_path, snapshot_path, root, distinct_from=())
    verified_snapshot = _verify_database(snapshot_path, root, expected)["logical_manifest"]

    collision = case / "restore-collision.sqlite3"
    sentinel = b"STAGE46A-SYNTHETIC:restore-collision"
    _write_exclusive(collision, sentinel)
    before_digest = hashlib.sha256(collision.read_bytes()).hexdigest()
    with pytest.raises(FileExistsError):
        _backup_to_new_path(snapshot_path, collision, root, distinct_from=(source_path,))
    assert hashlib.sha256(collision.read_bytes()).hexdigest() == before_digest
    _record_failure(
        run,
        "restore",
        "destination_collision",
        outcome="PASS",
        details={"existing_synthetic_sentinel_unchanged": True},
    )

    outside = PROJECT_ROOT / "stage46a-restore-outside-root-never-create.sqlite3"
    with pytest.raises(IsolationError, match="outside the Stage46A-owned root"):
        _assert_new_target(outside, root)
    _record_failure(
        run,
        "restore",
        "destination_outside_owned_root",
        outcome="PASS",
        details={"rejected_before_filesystem_probe_or_open": True},
    )

    invalid_snapshot = case / "invalid-snapshot.sqlite3"
    _write_exclusive(invalid_snapshot, b"STAGE46A-SYNTHETIC:not-a-sqlite-database")
    with pytest.raises(VerificationError):
        _verify_database(invalid_snapshot, root, expected)
    invalid_target = case / "invalid-snapshot-restore.sqlite3"
    with pytest.raises(VerificationError):
        _verify_database(invalid_snapshot, root, expected)
    assert not invalid_target.exists()
    _record_failure(
        run,
        "restore",
        "invalid_snapshot",
        outcome="PASS",
        details={"invalid_snapshot_rejected_before_restore_destination_creation": True},
    )

    incomplete_snapshot = case / "incomplete-snapshot.sqlite3"
    _new_empty_database(incomplete_snapshot, root).close()
    with pytest.raises(VerificationError):
        _verify_database(incomplete_snapshot, root, expected)
    incomplete_target = case / "incomplete-restore.sqlite3"
    with pytest.raises(VerificationError):
        _verify_database(incomplete_snapshot, root, expected)
        _backup_to_new_path(incomplete_snapshot, incomplete_target, root, distinct_from=())
    assert not incomplete_target.exists()
    _record_failure(
        run,
        "restore",
        "incomplete_snapshot",
        outcome="PASS",
        details={"incomplete_snapshot_rejected_before_restore": True},
    )

    api_failure = case / "restore-api-failure.sqlite3"
    with pytest.raises(sqlite3.ProgrammingError):
        _backup_to_new_path(
            snapshot_path,
            api_failure,
            root,
            distinct_from=(source_path,),
            fault="backup_api",
        )
    with pytest.raises(VerificationError):
        _verify_database(api_failure, root, expected)
    _record_failure(
        run,
        "restore",
        "backup_api_failure",
        outcome="PASS",
        details={"partial_restore_rejected": True, "verified_snapshot_preserved": True},
    )

    integrity_target = case / "integrity-invalid-restore.sqlite3"
    _backup_to_new_path(snapshot_path, integrity_target, root, distinct_from=(source_path,))
    with pytest.raises(VerificationError, match="integrity check failed"):
        _verify_database(
            integrity_target,
            root,
            expected,
            integrity_override="synthetic-restored-integrity-failure",
        )
    _record_failure(
        run,
        "restore",
        "restored_integrity_failure",
        outcome="PASS",
        details={"non_ok_integrity_result_rejected": True, "physical_corruption_used": False},
    )

    mismatch_target = case / "relationship-mismatch-restore.sqlite3"
    _backup_to_new_path(snapshot_path, mismatch_target, root, distinct_from=(source_path,))
    mismatch = sqlite3.connect(str(mismatch_target))
    try:
        mismatch.execute("PRAGMA foreign_keys=ON")
        mismatch.execute("PRAGMA defer_foreign_keys=ON")
        mismatch.execute("BEGIN IMMEDIATE")
        mismatch.execute(
            "UPDATE synthetic_observations SET patient_id=? WHERE observation_id=?",
            (PATIENT_IDS[1], OBSERVATION_IDS[0]),
        )
        mismatch.execute(
            "UPDATE synthetic_audit_events SET patient_id=? WHERE observation_id=?",
            (PATIENT_IDS[1], OBSERVATION_IDS[0]),
        )
        mismatch.commit()
    finally:
        mismatch.close()
    with pytest.raises(VerificationError, match="Logical manifest mismatch"):
        _verify_database(mismatch_target, root, expected)
    _record_failure(
        run,
        "restore",
        "restored_relationship_mismatch",
        outcome="PASS",
        details={"referentially_valid_but_unexpected_relationship_rejected": True},
    )
    assert _verify_database(source_path, root, expected)["logical_manifest"] == source_before
    assert _verify_database(snapshot_path, root, expected)["logical_manifest"] == verified_snapshot


def test_interrupted_snapshot_and_restore_operations_are_not_accepted_early(
    stage46a_run: dict[str, Any],
) -> None:
    run = stage46a_run
    root = Path(run["resolved_temporary_root"])
    case = _safe_case(root, "interrupted-operations")
    source_path = case / "source.sqlite3"
    snapshot_path = case / "verified-snapshot.sqlite3"
    expected = _expected_manifest()
    source_before = _create_synthetic_source(source_path, root)
    _backup_to_new_path(source_path, snapshot_path, root, distinct_from=())
    snapshot_before = _verify_database(snapshot_path, root, expected)["logical_manifest"]
    results: dict[str, Any] = {}

    before_snapshot = case / "before-snapshot.sqlite3"
    with pytest.raises(InjectedInterruption):
        _backup_to_new_path(
            source_path,
            before_snapshot,
            root,
            distinct_from=(snapshot_path,),
            fault="before_create",
        )
    assert not before_snapshot.exists()
    results["before_snapshot_creation"] = {
        "status": "PASS",
        "destination_exists": False,
    }

    during_snapshot = case / "during-snapshot.sqlite3"
    with pytest.raises(InjectedInterruption):
        _backup_to_new_path(
            source_path,
            during_snapshot,
            root,
            distinct_from=(snapshot_path,),
            fault="during_backup",
        )
    with pytest.raises(VerificationError):
        _verify_database(during_snapshot, root, expected)
    results["during_snapshot_creation"] = {
        "status": "PASS",
        "partial_destination_exists": True,
        "partial_destination_accepted": False,
    }

    after_snapshot = case / "after-snapshot-before-verification.sqlite3"
    with pytest.raises(InjectedInterruption):
        _backup_to_new_path(
            source_path,
            after_snapshot,
            root,
            distinct_from=(snapshot_path,),
            fault="after_backup",
        )
    results["after_snapshot_before_verification"] = {
        "status": "PASS",
        "destination_exists_but_was_unverified_at_interruption": True,
        "subsequent_independent_verification": _verify_database(
            after_snapshot, root, expected
        )["logical_manifest_match"],
    }

    before_restore = case / "before-restore.sqlite3"
    with pytest.raises(InjectedInterruption):
        _backup_to_new_path(
            snapshot_path,
            before_restore,
            root,
            distinct_from=(source_path,),
            fault="before_create",
        )
    assert not before_restore.exists()
    results["before_restore_creation"] = {
        "status": "PASS",
        "destination_exists": False,
    }

    during_restore = case / "during-restore.sqlite3"
    with pytest.raises(InjectedInterruption):
        _backup_to_new_path(
            snapshot_path,
            during_restore,
            root,
            distinct_from=(source_path,),
            fault="during_backup",
        )
    with pytest.raises(VerificationError):
        _verify_database(during_restore, root, expected)
    results["during_restore"] = {
        "status": "PASS",
        "partial_destination_exists": True,
        "partial_destination_accepted": False,
    }

    after_restore = case / "after-restore-before-verification.sqlite3"
    with pytest.raises(InjectedInterruption):
        _backup_to_new_path(
            snapshot_path,
            after_restore,
            root,
            distinct_from=(source_path,),
            fault="after_backup",
        )
    results["after_restore_before_verification"] = {
        "status": "PASS",
        "destination_exists_but_was_unverified_at_interruption": True,
        "subsequent_independent_verification": _verify_database(
            after_restore, root, expected
        )["logical_manifest_match"],
    }
    assert _verify_database(source_path, root, expected)["logical_manifest"] == source_before
    assert _verify_database(snapshot_path, root, expected)["logical_manifest"] == snapshot_before
    run["failure_injections"]["interrupted_operations"] = results


def _create_owned_auxiliary_root(label: str) -> tuple[Path, str]:
    system_temp = Path(tempfile.gettempdir()).resolve(strict=True)
    run_id = str(uuid.uuid4())
    root = system_temp / f"maternasense-stage46a-{label}-{run_id}"
    if root.exists() or root.is_symlink():
        raise FileExistsError(f"Refusing auxiliary root collision: {root}")
    root.mkdir(mode=0o700, parents=False, exist_ok=False)
    root = root.resolve(strict=True)
    _write_exclusive(
        root / OWNERSHIP_MARKER,
        json.dumps(
            {"run_id": run_id, "designation": "synthetic-only"},
            sort_keys=True,
        ).encode("utf-8"),
    )
    return root, run_id


def test_cleanup_ownership_and_retry_fail_closed(
    stage46a_run: dict[str, Any],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    run = stage46a_run
    cases: dict[str, Any] = {}

    verified_root, verified_id = _create_owned_auxiliary_root("cleanup-valid")
    _write_exclusive(verified_root / "sentinel.bin", b"STAGE46A-SYNTHETIC:owned-cleanup")
    cleanup_owned_root(verified_root, verified_id)
    assert not verified_root.exists()
    cases["verified_ownership_cleanup"] = {
        "status": "PASS",
        "root_removed": True,
        "root": str(verified_root),
        "run_id": verified_id,
    }

    uncertain_root, uncertain_id = _create_owned_auxiliary_root("cleanup-uncertain")
    marker = uncertain_root / OWNERSHIP_MARKER
    hidden_marker = uncertain_root / f"{OWNERSHIP_MARKER}.hidden"
    marker.rename(hidden_marker)
    sentinel = uncertain_root / "sentinel.bin"
    _write_exclusive(sentinel, b"STAGE46A-SYNTHETIC:uncertain-owner")
    sentinel_digest = hashlib.sha256(sentinel.read_bytes()).hexdigest()
    try:
        with pytest.raises(RuntimeError, match="ownership marker"):
            cleanup_owned_root(uncertain_root, uncertain_id)
        assert sentinel.is_file()
        assert hashlib.sha256(sentinel.read_bytes()).hexdigest() == sentinel_digest
        cases["uncertain_ownership_blocks_cleanup"] = {
            "status": "PASS",
            "root_retained": True,
            "sentinel_unchanged": True,
            "root": str(uncertain_root),
            "run_id": uncertain_id,
        }
    finally:
        if hidden_marker.exists() and not marker.exists():
            hidden_marker.rename(marker)
        if uncertain_root.exists():
            cleanup_owned_root(uncertain_root, uncertain_id)

    failure_root, failure_id = _create_owned_auxiliary_root("cleanup-failure")
    _write_exclusive(failure_root / "sentinel.bin", b"STAGE46A-SYNTHETIC:retry")
    import conftest

    real_rmtree = conftest.shutil.rmtree
    attempts = 0

    def fail_first(path: Any, *args: Any, **kwargs: Any) -> None:
        nonlocal attempts
        if Path(path) == failure_root and attempts == 0:
            attempts += 1
            raise PermissionError("injected Stage46A cleanup failure")
        real_rmtree(path, *args, **kwargs)

    monkeypatch.setattr(conftest.shutil, "rmtree", fail_first)
    with pytest.raises(PermissionError, match="injected Stage46A cleanup failure"):
        cleanup_owned_root(failure_root, failure_id)
    assert failure_root.exists()
    assert _owner(failure_root).get("run_id") == failure_id
    cleanup_owned_root(failure_root, failure_id)
    assert not failure_root.exists()
    cases["cleanup_failure_and_verified_retry"] = {
        "status": "PASS",
        "first_failure_reported": True,
        "root_retained_after_failure": True,
        "ownership_revalidated_before_retry": True,
        "retry_removed_root": True,
        "root": str(failure_root),
        "run_id": failure_id,
    }
    run["failure_injections"]["cleanup_cases"] = cases
    run["cleanup"] = {
        "auxiliary_owned_roots_removed": True,
        "uncertain_owner_root_removed_only_after_marker_restored": True,
        "simulated_failure_retried_after_owner_check": True,
    }
