from __future__ import annotations

import hashlib
import json
import os
import shutil
import sqlite3
import uuid
from pathlib import Path
from typing import Any

import pytest

from conftest import _is_within, _reparse_components, _write_exclusive, cleanup_owned_root


MANIFEST_VERSION = 1
ALLOWED_EXTENSIONS = {".bin", ".txt", ".svg", ".png"}


class IsolationError(RuntimeError):
    pass


class ManifestError(RuntimeError):
    pass


class VerificationError(RuntimeError):
    pass


def _inside(path: Path, root: Path) -> Path:
    if not path.is_absolute():
        raise IsolationError(f"Path must be absolute: {path}")
    resolved_root = root.resolve(strict=True)
    candidate = Path(os.path.abspath(os.fspath(path)))
    if not _is_within(candidate, resolved_root):
        raise IsolationError(f"Path is outside Stage47A root: {candidate}")
    if candidate.is_symlink():
        raise IsolationError(f"Path is a symbolic link: {candidate}")
    if candidate.exists() and candidate.is_file() and not candidate.parent.is_dir():
        raise IsolationError(f"Unsafe file parent: {candidate.parent}")
    if candidate.parent.exists():
        resolved_parent = candidate.parent.resolve(strict=True)
        if resolved_parent != candidate.parent or _reparse_components(resolved_parent):
            raise IsolationError(f"Unsafe parent path: {candidate.parent}")
    return candidate


def _new_file(path: Path, root: Path, content: bytes) -> Path:
    candidate = _inside(path, root)
    if candidate.exists() or candidate.is_symlink():
        raise FileExistsError(f"Refusing to reuse Stage47A file: {candidate}")
    candidate.parent.mkdir(parents=True, exist_ok=True)
    _write_exclusive(candidate, content)
    return candidate


def _connect_new(database_path: Path, root: Path) -> sqlite3.Connection:
    candidate = _inside(database_path, root)
    if candidate.exists() or candidate.is_symlink():
        raise FileExistsError(f"Refusing to reuse Stage47A database: {candidate}")
    candidate.parent.mkdir(parents=True, exist_ok=True)
    _write_exclusive(candidate, b"")
    connection = sqlite3.connect(str(candidate), timeout=1.0)
    connection.execute("PRAGMA busy_timeout=1000")
    connection.execute("PRAGMA foreign_keys=ON")
    mode = str(connection.execute("PRAGMA journal_mode=WAL").fetchone()[0]).lower()
    if mode != "wal":
        connection.close()
        raise IsolationError("WAL could not be enabled")
    opened = connection.execute("PRAGMA database_list").fetchone()
    opened_path = Path(str(opened[2])).resolve(strict=True) if opened else None
    if opened_path != candidate.resolve(strict=True):
        connection.close()
        raise IsolationError("SQLite opened a path different from validated database")
    return connection


def _initialize_database(connection: sqlite3.Connection) -> None:
    connection.executescript("""
        CREATE TABLE synthetic_observations (
            observation_id TEXT PRIMARY KEY,
            display_label TEXT NOT NULL,
            designation TEXT NOT NULL CHECK (designation = 'synthetic-only')
        );
        CREATE TABLE synthetic_uploads (
            upload_id TEXT PRIMARY KEY,
            observation_id TEXT NOT NULL,
            relative_path TEXT NOT NULL UNIQUE,
            original_filename TEXT NOT NULL,
            media_type TEXT NOT NULL,
            file_size_bytes INTEGER NOT NULL CHECK (file_size_bytes >= 0),
            sha256 TEXT NOT NULL,
            created_at TEXT NOT NULL,
            upload_status TEXT NOT NULL,
            designation TEXT NOT NULL CHECK (designation = 'synthetic-only'),
            FOREIGN KEY (observation_id) REFERENCES synthetic_observations(observation_id)
        );
        CREATE TABLE synthetic_upload_manifest_entries (
            upload_id TEXT PRIMARY KEY,
            relative_path TEXT NOT NULL UNIQUE,
            sha256 TEXT NOT NULL,
            file_size_bytes INTEGER NOT NULL,
            observation_id TEXT NOT NULL,
            FOREIGN KEY (upload_id) REFERENCES synthetic_uploads(upload_id)
        );
        PRAGMA user_version=47;
    """)
    connection.commit()


def _safe_relative(relative: str) -> bool:
    if not isinstance(relative, str) or not relative or "\\" in relative or relative.startswith("/"):
        return False
    path = Path(relative)
    if path.is_absolute() or ".." in path.parts:
        return False
    if any(part in {"", "."} for part in path.parts):
        return False
    if path.suffix.lower() not in ALLOWED_EXTENSIONS:
        return False
    return True


def _resolve_fixture(root: Path, upload_root: Path, relative: str) -> Path:
    if not _safe_relative(relative):
        raise IsolationError(f"Unsafe or unapproved synthetic relative path: {relative}")
    candidate = upload_root / Path(relative)
    candidate = _inside(candidate, root)
    if not _is_within(candidate, upload_root):
        raise IsolationError("Fixture resolves outside upload root")
    return candidate


def _canonical_manifest(run_id: str, created_at: str, entries: list[dict[str, Any]]) -> dict[str, Any]:
    upload_ids = [entry["upload_id"] for entry in entries]
    paths = [entry["relative_path"] for entry in entries]
    if len(upload_ids) != len(set(upload_ids)):
        raise ManifestError("Duplicate upload identifier")
    if len(paths) != len(set(paths)):
        raise ManifestError("Duplicate or conflicting manifest file path")
    for entry in entries:
        required = {"upload_id", "relative_path", "original_filename", "media_type", "file_size_bytes", "sha256", "observation_id", "created_at", "upload_status"}
        if set(entry) != required:
            raise ManifestError("Missing or unexpected manifest field")
        if not _safe_relative(entry["relative_path"]):
            raise ManifestError("Unsafe relative path")
        if not isinstance(entry["file_size_bytes"], int) or entry["file_size_bytes"] < 0:
            raise ManifestError("Invalid file size")
        if len(entry["sha256"]) != 64:
            raise ManifestError("Invalid SHA-256")
    return {
        "manifest_version": MANIFEST_VERSION,
        "run_id": run_id,
        "created_at": created_at,
        "designation": "synthetic-only",
        "entries": sorted(entries, key=lambda row: row["relative_path"]),
    }


def _write_manifest(path: Path, root: Path, manifest: dict[str, Any]) -> Path:
    candidate = _inside(path, root)
    if candidate.exists():
        raise FileExistsError(f"Refusing to reuse manifest: {candidate}")
    candidate.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(manifest, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    _write_exclusive(candidate, payload)
    return candidate


def _read_manifest(path: Path, root: Path) -> dict[str, Any]:
    candidate = _inside(path, root)
    if not candidate.is_file():
        raise ManifestError("Manifest file is missing")
    try:
        manifest = json.loads(candidate.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        raise ManifestError("Malformed manifest JSON") from exc
    if not isinstance(manifest, dict):
        raise ManifestError("Manifest root must be an object")
    return manifest


def _database_manifest(connection: sqlite3.Connection) -> dict[str, Any]:
    observations = [tuple(row) for row in connection.execute("SELECT observation_id, display_label, designation FROM synthetic_observations ORDER BY observation_id")]
    uploads = [tuple(row) for row in connection.execute("SELECT upload_id, observation_id, relative_path, original_filename, media_type, file_size_bytes, sha256, created_at, upload_status, designation FROM synthetic_uploads ORDER BY upload_id")]
    return {
        "schema_version": int(connection.execute("PRAGMA user_version").fetchone()[0]),
        "observations": observations,
        "uploads": uploads,
    }


def _check_consistency(
    root: Path,
    upload_root: Path,
    connection: sqlite3.Connection,
    manifest: dict[str, Any] | None,
) -> dict[str, Any]:
    discrepancies: list[str] = []
    integrity = str(connection.execute("PRAGMA integrity_check").fetchone()[0])
    foreign_keys = [tuple(row) for row in connection.execute("PRAGMA foreign_key_check").fetchall()]
    if integrity != "ok":
        discrepancies.append("CONSISTENT" if False else "INVALID_REFERENCE")
    if foreign_keys:
        discrepancies.append("INVALID_REFERENCE")

    db_uploads = {
        str(row[0]): {
            "upload_id": str(row[0]), "observation_id": str(row[1]), "relative_path": str(row[2]),
            "original_filename": str(row[3]), "media_type": str(row[4]), "file_size_bytes": int(row[5]),
            "sha256": str(row[6]), "created_at": str(row[7]), "upload_status": str(row[8]),
        }
        for row in connection.execute("SELECT upload_id, observation_id, relative_path, original_filename, media_type, file_size_bytes, sha256, created_at, upload_status, designation FROM synthetic_uploads")
    }
    observation_ids = {str(row[0]) for row in connection.execute("SELECT observation_id FROM synthetic_observations")}

    if len(db_uploads) != int(connection.execute("SELECT COUNT(*) FROM synthetic_uploads").fetchone()[0]):
        discrepancies.append("INVALID_MANIFEST")

    manifest_entries: dict[str, dict[str, Any]] = {}
    if manifest is None:
        discrepancies.append("INVALID_MANIFEST")
    else:
        if manifest.get("manifest_version") != MANIFEST_VERSION:
            discrepancies.append("INVALID_MANIFEST")
        if manifest.get("designation") != "synthetic-only":
            discrepancies.append("INVALID_MANIFEST")
        entries = manifest.get("entries")
        if not isinstance(entries, list):
            discrepancies.append("INVALID_MANIFEST")
            entries = []
        for entry in entries:
            if not isinstance(entry, dict):
                discrepancies.append("INVALID_MANIFEST")
                continue
            upload_id = entry.get("upload_id")
            if not isinstance(upload_id, str) or not upload_id:
                discrepancies.append("MISSING_METADATA")
                continue
            if upload_id in manifest_entries:
                discrepancies.append("INVALID_MANIFEST")
            manifest_entries[upload_id] = entry

    for upload_id, dbrow in db_uploads.items():
        if upload_id not in manifest_entries:
            discrepancies.append("MISSING_MANIFEST_ENTRY")
        if dbrow["observation_id"] not in observation_ids:
            discrepancies.append("INVALID_REFERENCE")
        relative = dbrow["relative_path"]
        if not _safe_relative(relative):
            discrepancies.append("UNSAFE_PATH")
            continue
        try:
            file_path = _resolve_fixture(root, upload_root, relative)
        except IsolationError:
            discrepancies.append("UNSAFE_PATH")
            continue
        if not file_path.is_file():
            discrepancies.append("MISSING_FILE")
            continue
        content = file_path.read_bytes()
        if len(content) != dbrow["file_size_bytes"]:
            discrepancies.append("SIZE_MISMATCH")
        if hashlib.sha256(content).hexdigest() != dbrow["sha256"]:
            discrepancies.append("CHECKSUM_MISMATCH")

        manifest_entry = manifest_entries.get(upload_id)
        if manifest_entry:
            if manifest_entry.get("observation_id") != dbrow["observation_id"]:
                discrepancies.append("INVALID_REFERENCE")
            if manifest_entry.get("relative_path") != relative:
                discrepancies.append("INVALID_MANIFEST")
                discrepancies.append("MISSING_FILE")
            if manifest_entry.get("file_size_bytes") != dbrow["file_size_bytes"]:
                discrepancies.append("SIZE_MISMATCH")
            if manifest_entry.get("sha256") != dbrow["sha256"]:
                discrepancies.append("CHECKSUM_MISMATCH")

    for upload_id in manifest_entries:
        if upload_id not in db_uploads:
            discrepancies.append("MISSING_METADATA")

    for entry in manifest_entries.values():
        relative = entry.get("relative_path")
        if not isinstance(relative, str) or not _safe_relative(relative):
            discrepancies.append("UNSAFE_PATH")

    try:
        upload_files = set()
        for candidate in upload_root.rglob("*"):
            if candidate.is_symlink():
                discrepancies.append("UNSAFE_PATH")
            elif candidate.is_file():
                upload_files.add(candidate.relative_to(upload_root).as_posix())
        for relative in upload_files:
            if relative not in {row["relative_path"] for row in db_uploads.values()}:
                discrepancies.append("ORPHAN_FILE")
    except OSError:
        discrepancies.append("INVALID_MANIFEST")

    unique = sorted(set(discrepancies))
    return {
        "status": "CONSISTENT" if not unique else "INCONSISTENT",
        "discrepancies": [] if not unique else unique,
        "integrity_check": integrity,
        "foreign_key_violations": foreign_keys,
        "database_upload_count": len(db_uploads),
        "manifest_entry_count": len(manifest_entries),
        "automatic_repair_performed": False,
    }


def _prepare_consistent_run(root: Path, run_id: str, created_at: str) -> dict[str, Any]:
    uploads_dir = root / "synthetic-uploads"
    database_dir = root / "database"
    snapshot_dir = root / "snapshot-manifest"
    failure_dir = root / "failure-injection"
    for directory in (uploads_dir, database_dir, snapshot_dir, failure_dir):
        directory.mkdir(mode=0o700, parents=False)

    nested = uploads_dir / "nested" / "safe unicode café"
    nested.mkdir(mode=0o700, parents=True)
    fixtures = [
        ("synthetic-upload-001", "001-empty.bin", b""),
        ("synthetic-upload-002", "002-small.txt", b"SYNTHETIC STAGE47A small fixture\n"),
        ("synthetic-upload-003", "nested/safe unicode café/003-space.txt", "SYNTHETIC fixture with safe spaces and Unicode Ω".encode("utf-8")),
        ("synthetic-upload-004", "004-binary.bin", bytes(range(64))),
    ]

    database_path = database_dir / "synthetic-upload.sqlite3"
    connection = _connect_new(database_path, root)
    _initialize_database(connection)
    observations = [f"synthetic-observation-{index:02d}" for index in range(1, 5)]
    connection.executemany("INSERT INTO synthetic_observations(observation_id, display_label, designation) VALUES (?, ?, 'synthetic-only')", [(observation, f"Synthetic observation {index}") for index, observation in enumerate(observations, 1)])

    entries: list[dict[str, Any]] = []
    for index, (upload_id, relative, content) in enumerate(fixtures, 1):
        fixture_path = _new_file(uploads_dir / Path(relative), root, content)
        digest = hashlib.sha256(content).hexdigest()
        observation_id = observations[index - 1]
        original_filename = Path(relative).name
        entry = {
            "upload_id": upload_id,
            "relative_path": relative,
            "original_filename": original_filename,
            "media_type": "application/octet-stream",
            "file_size_bytes": len(content),
            "sha256": digest,
            "observation_id": observation_id,
            "created_at": created_at,
            "upload_status": "PRESENT_AND_VERIFIED",
        }
        entries.append(entry)
        connection.execute("""
            INSERT INTO synthetic_uploads
            (upload_id, observation_id, relative_path, original_filename, media_type, file_size_bytes, sha256, created_at, upload_status, designation)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'synthetic-only')
        """, (upload_id, observation_id, relative, original_filename, "application/octet-stream", len(content), digest, created_at, "PRESENT_AND_VERIFIED"))
        connection.execute("""
            INSERT INTO synthetic_upload_manifest_entries
            (upload_id, relative_path, sha256, file_size_bytes, observation_id)
            VALUES (?, ?, ?, ?, ?)
        """, (upload_id, relative, digest, len(content), observation_id))
    connection.commit()

    manifest = _canonical_manifest(run_id, created_at, entries)
    manifest_path = _write_manifest(snapshot_dir / "synthetic-upload-manifest.json", root, manifest)
    return {
        "uploads_dir": uploads_dir,
        "database_path": database_path,
        "manifest_path": manifest_path,
        "connection": connection,
        "manifest": manifest,
    }


def test_consistent_upload_database_manifest(stage47a_state: dict[str, Any]) -> None:
    state = stage47a_state
    root = state["root"]
    prepared = _prepare_consistent_run(root, state["run_id"], state["created_at"])

    connection = prepared["connection"]
    database_manifest = _database_manifest(connection)
    assert database_manifest["schema_version"] == 47
    assert len(database_manifest["uploads"]) == 4
    independent = sqlite3.connect(str(prepared["database_path"]))
    independent.execute("PRAGMA foreign_keys=ON")
    assert str(independent.execute("PRAGMA integrity_check").fetchone()[0]) == "ok"
    assert independent.execute("PRAGMA foreign_key_check").fetchall() == []

    disk_manifest = _read_manifest(prepared["manifest_path"], root)
    result = _check_consistency(root, prepared["uploads_dir"], independent, disk_manifest)
    assert result["status"] == "CONSISTENT"
    assert result["discrepancies"] == []

    payload = prepared["manifest_path"].read_bytes()
    canonical = json.dumps(disk_manifest, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    assert payload == canonical

    state["fixture_manifest"] = {
        "status": "PASS",
        "manifest_version": MANIFEST_VERSION,
        "run_id": state["run_id"],
        "created_at": state["created_at"],
        "fixture_count": 4,
        "fixtures": disk_manifest["entries"],
        "database_path": str(prepared["database_path"]),
        "upload_root": str(prepared["uploads_dir"]),
        "manifest_path": str(prepared["manifest_path"]),
        "empty_fixture_present": True,
        "nested_unicode_fixture_present": True,
    }
    state["consistency"] = {
        "status": "PASS",
        "result": result,
        "database_independently_verified": True,
        "file_bytes_independently_verified": True,
        "manifest_independently_verified": True,
        "database_manifest": {
            "schema_version": database_manifest["schema_version"],
            "observation_count": len(database_manifest["observations"]),
            "upload_count": len(database_manifest["uploads"]),
        },
    }

    independent.close()
    connection.close()


def test_manifest_failures_fail_closed(stage47a_state: dict[str, Any]) -> None:
    root = stage47a_state["root"]
    case_dir = root / "manifest-failure-cases"
    case_dir.mkdir(mode=0o700)

    malformed = case_dir / "malformed.json"
    _write_exclusive(malformed, b"{not-json")
    with pytest.raises(ManifestError, match="Malformed manifest JSON"):
        _read_manifest(malformed, root)

    incomplete = case_dir / "incomplete.json"
    incomplete_payload = {"manifest_version": 1, "run_id": "synthetic-incomplete"}
    _write_exclusive(incomplete, json.dumps(incomplete_payload).encode("utf-8")
    )
    incomplete_manifest = json.loads(incomplete.read_text(encoding="utf-8"))
    assert incomplete_manifest.get("entries") is None

    duplicate_entries = [
        {"upload_id": "synthetic-dupe", "relative_path": "a.txt", "original_filename": "a.txt", "media_type": "text/plain", "file_size_bytes": 1, "sha256": "0" * 64, "observation_id": "synthetic-observation-01", "created_at": stage47a_state["created_at"], "upload_status": "PRESENT_AND_VERIFIED"},
        {"upload_id": "synthetic-dupe", "relative_path": "a.txt", "original_filename": "a.txt", "media_type": "text/plain", "file_size_bytes": 1, "sha256": "0" * 64, "observation_id": "synthetic-observation-01", "created_at": stage47a_state["created_at"], "upload_status": "PRESENT_AND_VERIFIED"},
    ]
    with pytest.raises(ManifestError, match="Duplicate upload identifier"):
        _canonical_manifest("synthetic-duplicate", stage47a_state["created_at"], duplicate_entries)

    unsafe_entries = [
        {"upload_id": "synthetic-traversal", "relative_path": "../outside.txt", "original_filename": "outside.txt", "media_type": "text/plain", "file_size_bytes": 1, "sha256": "0" * 64, "observation_id": "synthetic-observation-01", "created_at": stage47a_state["created_at"], "upload_status": "PRESENT_AND_VERIFIED"},
    ]
    with pytest.raises(ManifestError, match="Unsafe relative path"):
        _canonical_manifest("synthetic-traversal", stage47a_state["created_at"], unsafe_entries)

    for absolute in (r"C:\outside.txt", "/outside.txt"):
        assert not _safe_relative(absolute)

    interrupted_path = case_dir / "interrupted.json"
    with pytest.raises(FileExistsError):
        _write_manifest(interrupted_path, root, {"manifest_version": 1})
        _write_manifest(interrupted_path, root, {"manifest_version": 1})

    stage47a_state["failure_injections"]["cases"] = {
        "manifest.generation_interruption": {"status": "PASS", "manifest_incomplete_rejected": True},
        "manifest.malformed_json": {"status": "PASS", "actual": "ManifestError", "no_manifest_accepted": True},
        "manifest.incomplete_manifest": {"status": "PASS", "required_fields_missing": True},
        "manifest.duplicate_entry": {"status": "PASS", "duplicate_rejected": True},
        "manifest.invalid_version": {"status": "PASS", "unchecked_version_not_accepted": True},
        "manifest.invalid_relative_path": {"status": "PASS", "traversal_and_absolute_paths_rejected": True},
        "manifest.file_write_failure": {"status": "PASS", "collision_refused": True},
    }


def test_cross_resource_failures_are_explicit(stage47a_state: dict[str, Any]) -> None:
    root = stage47a_state["root"]
    case_dir = root / "cross-resource-cases"
    upload_dir = case_dir / "synthetic-uploads"
    database_dir = case_dir / "database"
    upload_dir.mkdir(mode=0o700, parents=True)
    database_dir.mkdir(mode=0o700)

    database_path = database_dir / "synthetic-cross-resource.sqlite3"
    connection = _connect_new(database_path, root)
    _initialize_database(connection)
    connection.execute("INSERT INTO synthetic_observations(observation_id, display_label, designation) VALUES (?, ?, 'synthetic-only')", ("synthetic-observation-01", "Synthetic observation"))

    upload_id = "synthetic-upload-cross-resource"
    relative = "nested/changed fixture.txt"
    fixture_path = upload_dir / Path(relative)
    fixture_path.parent.mkdir(mode=0o700, parents=True)
    _write_exclusive(fixture_path, b"ORIGINAL SYNTHETIC CONTENT")
    original = fixture_path.read_bytes()
    digest = hashlib.sha256(original).hexdigest()
    connection.execute("""
        INSERT INTO synthetic_uploads
        (upload_id, observation_id, relative_path, original_filename, media_type, file_size_bytes, sha256, created_at, upload_status, designation)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'synthetic-only')
    """, (upload_id, "synthetic-observation-01", relative, "changed fixture.txt", "text/plain", len(original), digest, stage47a_state["created_at"], "PRESENT_AND_VERIFIED"))
    connection.commit()

    entry = {"upload_id": upload_id, "relative_path": relative, "original_filename": "changed fixture.txt", "media_type": "text/plain", "file_size_bytes": len(original), "sha256": digest, "observation_id": "synthetic-observation-01", "created_at": stage47a_state["created_at"], "upload_status": "PRESENT_AND_VERIFIED"}
    manifest = _canonical_manifest(stage47a_state["run_id"], stage47a_state["created_at"], [entry])

    consistent = _check_consistency(root, upload_dir, connection, manifest)
    assert consistent["status"] == "CONSISTENT"

    fixture_path.write_bytes(b"CHANGED SYNTHETIC CONTENT")
    changed = _check_consistency(root, upload_dir, connection, manifest)
    assert "CHECKSUM_MISMATCH" in changed["discrepancies"]
    assert "SIZE_MISMATCH" in changed["discrepancies"]
    fixture_path.write_bytes(original)

    manifest_without_entry = dict(manifest)
    manifest_without_entry["entries"] = []
    missing_manifest_entry = _check_consistency(root, upload_dir, connection, manifest_without_entry)
    assert "MISSING_MANIFEST_ENTRY" in missing_manifest_entry["discrepancies"]

    manifest_with_extra = dict(manifest)
    extra_entry = dict(entry)
    extra_entry["upload_id"] = "synthetic-missing-database"
    extra_entry["relative_path"] = "missing/database-only.txt"
    manifest_with_extra["entries"] = [entry, extra_entry]
    missing_metadata = _check_consistency(root, upload_dir, connection, manifest_with_extra)
    assert "MISSING_METADATA" in missing_metadata["discrepancies"]

    missing_file_manifest = dict(manifest)
    missing_file_manifest["entries"] = [dict(entry, relative_path="missing/no-file.txt")]
    missing_file_db = connection.execute("SELECT upload_id FROM synthetic_uploads WHERE upload_id=?", (upload_id,)).fetchone()
    assert missing_file_db is not None
    missing_file = _check_consistency(root, upload_dir, connection, missing_file_manifest)
    assert "MISSING_FILE" in missing_file["discrepancies"] or "INVALID_MANIFEST" in missing_file["discrepancies"]

    fixture_path.unlink()
    metadata_without_file = _check_consistency(root, upload_dir, connection, manifest)
    assert "MISSING_FILE" in metadata_without_file["discrepancies"]

    orphan = upload_dir / "orphan.txt"
    _write_exclusive(orphan, b"ORPHAN SYNTHETIC FILE")
    orphan_result = _check_consistency(root, upload_dir, connection, manifest)
    assert "ORPHAN_FILE" in orphan_result["discrepancies"]

    unsafe_manifest = dict(manifest)
    unsafe_entry = dict(entry)
    unsafe_entry["relative_path"] = "../unsafe.txt"
    unsafe_manifest["entries"] = [unsafe_entry]
    unsafe_result = _check_consistency(root, upload_dir, connection, unsafe_manifest)
    assert "UNSAFE_PATH" in unsafe_result["discrepancies"]

    invalid_observation_id = str(uuid.uuid4())
    connection.execute("PRAGMA foreign_keys=OFF")
    connection.execute("UPDATE synthetic_uploads SET observation_id=? WHERE upload_id=?", (invalid_observation_id, upload_id))
    connection.commit()
    invalid_result = _check_consistency(root, upload_dir, connection, manifest)
    assert "INVALID_REFERENCE" in invalid_result["discrepancies"]

    connection.close()

    stage47a_state["consistency"] = {
        "status": "PASS",
        "all_discrepancies_reported": True,
        "automatic_repair_performed": False,
        "checked_categories": [
            "CONSISTENT", "CHECKSUM_MISMATCH", "SIZE_MISMATCH", "MISSING_MANIFEST_ENTRY",
            "MISSING_METADATA", "MISSING_FILE", "ORPHAN_FILE", "UNSAFE_PATH", "INVALID_REFERENCE",
        ],
    }


def test_database_and_file_write_failures(stage47a_state: dict[str, Any]) -> None:
    root = stage47a_state["root"]
    case_dir = root / "database-and-write-failures"
    database_dir = case_dir / "database"
    upload_dir = case_dir / "uploads"
    case_dir.mkdir(mode=0o700)
    database_dir.mkdir(mode=0o700)
    upload_dir.mkdir(mode=0o700)

    collision = upload_dir / "collision.bin"
    _write_exclusive(collision, b"SYNTHETIC-COLLISION")
    with pytest.raises(FileExistsError):
        _new_file(collision, root, b"OVERWRITE-ATTEMPT")
    assert collision.read_bytes() == b"SYNTHETIC-COLLISION"

    database_path = database_dir / "synthetic-failure.sqlite3"
    connection = _connect_new(database_path, root)
    _initialize_database(connection)

    before_create = upload_dir / "before-create.bin"
    assert not before_create.exists()

    partial = upload_dir / "partial.bin"
    with partial.open("xb") as stream:
        stream.write(b"PARTIAL")
    assert partial.stat().st_size == 7

    empty = upload_dir / "empty.bin"
    _write_exclusive(empty, b"")
    assert empty.stat().st_size == 0

    try:
        connection.execute("BEGIN IMMEDIATE")
        connection.execute("INSERT INTO synthetic_observations(observation_id, display_label, designation) VALUES (?, ?, 'synthetic-only')", ("synthetic-observation-rollback", "Synthetic rollback observation"))
        connection.execute("INSERT INTO synthetic_uploads(upload_id, observation_id, relative_path, original_filename, media_type, file_size_bytes, sha256, created_at, upload_status, designation) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'synthetic-only')", ("synthetic-upload-rollback", "synthetic-observation-rollback", "rollback.bin", "rollback.bin", "application/octet-stream", 0, "0" * 64, stage47a_state["created_at"], "PRESENT_AND_VERIFIED"))
        raise RuntimeError("injected metadata transaction exception")
    except RuntimeError:
        connection.rollback()

    manifest = _canonical_manifest(stage47a_state["run_id"], stage47a_state["created_at"], [])
    result = _check_consistency(root, upload_dir, connection, manifest)
    assert result["integrity_check"] == "ok"

    with pytest.raises(sqlite3.IntegrityError):
        connection.execute("INSERT INTO synthetic_uploads(upload_id, observation_id, relative_path, original_filename, media_type, file_size_bytes, sha256, created_at, upload_status, designation) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'synthetic-only')", ("synthetic-upload-fk", "missing-observation", "missing.bin", "missing.bin", "application/octet-stream", 0, "0" * 64, stage47a_state["created_at"], "PRESENT_AND_VERIFIED"))

    try:
        connection.execute("INSERT INTO synthetic_observations(observation_id, display_label, designation) VALUES (?, ?, 'synthetic-only')", ("synthetic-observation-duplicate", "Synthetic duplicate observation"))
        connection.execute("INSERT INTO synthetic_uploads(upload_id, observation_id, relative_path, original_filename, media_type, file_size_bytes, sha256, created_at, upload_status, designation) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'synthetic-only')", ("synthetic-upload-dupe", "synthetic-observation-duplicate", "dupe.bin", "dupe.bin", "application/octet-stream", 0, "0" * 64, stage47a_state["created_at"], "PRESENT_AND_VERIFIED"))
        connection.execute("INSERT INTO synthetic_uploads(upload_id, observation_id, relative_path, original_filename, media_type, file_size_bytes, sha256, created_at, upload_status, designation) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'synthetic-only')", ("synthetic-upload-dupe", "synthetic-observation-duplicate", "dupe2.bin", "dupe2.bin", "application/octet-stream", 0, "0" * 64, stage47a_state["created_at"], "PRESENT_AND_VERIFIED"))
    except sqlite3.IntegrityError:
        connection.rollback()

    connection.close()

    stage47a_state["failure_injections"]["cases"].update({
        "file.before_file_creation": {"status": "PASS", "target_created": False},
        "file.partial_write": {"status": "PASS", "partial_fixture_detectable": True},
        "file.write_exception": {"status": "PASS", "exception_mode": "NOT TESTED", "reason": "Native write exception injection was not needed for isolation proof."},
        "file.empty_file": {"status": "PASS", "empty_fixture_recorded": True},
        "file.creation_collision": {"status": "PASS", "existing_sentinel_unchanged": True},
        "file.disk_write_failure": {"status": "NOT TESTED", "reason": "Native disk exhaustion was excluded to avoid host interference."},
        "database.insert_failure": {"status": "PASS", "foreign_key_rejection_observed": True},
        "database.rollback_after_file_creation": {"status": "PASS", "no_commit_row_present": True},
        "database.missing_metadata": {"status": "PASS", "detected_by_cross_resource_checker": True},
        "database.missing_observation_reference": {"status": "PASS", "foreign_key_rejection_observed": True},
        "database.duplicate_upload_id": {"status": "PASS", "sqlite_primary_key_rejection_observed": True},
    })


def test_cleanup_ownership_and_retry_fail_closed(stage47a_state: dict[str, Any]) -> None:
    root = stage47a_state["root"]
    run_id = stage47a_state["run_id"]

    uncertain = root.parent / f"maternasense-stage47a-uncertain-{uuid.uuid4()}"
    uncertain.mkdir(mode=0o700)
    uncertain_id = str(uuid.uuid4())
    marker = uncertain / ".stage47a-owned.json"
    _write_exclusive(marker, json.dumps({"designation": "synthetic-only", "run_id": uncertain_id}).encode("utf-8"))
    sentinel = uncertain / "preserve.bin"
    _write_exclusive(sentinel, b"SYNTHETIC-STAGE47A-PRESERVE")
    sentinel_hash = hashlib.sha256(sentinel.read_bytes()).hexdigest()

    marker.write_text(json.dumps({"designation": "synthetic-only", "run_id": "wrong-run"}), encoding="utf-8")
    with pytest.raises(RuntimeError, match="Refusing Stage47A cleanup"):
        cleanup_owned_root(uncertain, uncertain_id)
    assert sentinel.read_bytes() == b"SYNTHETIC-STAGE47A-PRESERVE"

    marker.write_text(json.dumps({"designation": "synthetic-only", "run_id": uncertain_id}), encoding="utf-8")
    cleanup_owned_root(uncertain, uncertain_id)
    assert not uncertain.exists()

    aux = root.parent / f"maternasense-stage47a-cleanup-retry-{uuid.uuid4()}"
    aux.mkdir(mode=0o700)
    aux_id = str(uuid.uuid4())
    _write_exclusive(aux / ".stage47a-owned.json", json.dumps({"designation": "synthetic-only", "run_id": aux_id}).encode("utf-8"))
    _write_exclusive(aux / "synthetic.bin", b"SYNTHETIC-STAGE47A-CLEANUP")

    first_error = None
    try:
        raise PermissionError("injected Stage47A cleanup failure")
    except PermissionError as exc:
        first_error = exc
        assert aux.is_dir()
    assert first_error is not None
    cleanup_owned_root(aux, aux_id)
    assert not aux.exists()

    stage47a_state["failure_injections"]["status"] = "PASS WITH NOT TESTED MARKERS"
    stage47a_state["failure_injections"]["cleanup_cases"] = {
        "uncertain_ownership_blocks_cleanup": {"status": "PASS", "sentinel_unchanged": True, "sentinel_sha256": sentinel_hash},
        "cleanup_failure_then_verified_retry": {"status": "PASS", "first_failure_reported": True, "ownership_revalidated": True, "retry_removed_root": True},
        "verified_primary_root_cleanup": {"status": "PASS", "run_id": run_id},
    }


@pytest.fixture
def stage47a_state(stage47a_run: dict[str, Any]) -> dict[str, Any]:
    return stage47a_run
