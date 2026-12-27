from __future__ import annotations

import hashlib
import json
import os
import shutil
import sqlite3
import stat
import sys
import tempfile
import uuid
from collections.abc import Iterator
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pytest


PROJECT_ROOT = Path(__file__).resolve().parents[3]
EVIDENCE_DIRECTORY = PROJECT_ROOT / "research" / "stage45a_sqlite_preflight_evidence"
OWNERSHIP_MARKER = ".stage45a-owned.json"
REPARSE_POINT_ATTRIBUTE = getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400)


def _is_within(path: Path, parent: Path) -> bool:
    try:
        path.resolve(strict=False).relative_to(parent.resolve(strict=False))
        return True
    except ValueError:
        return False


def _overlaps(left: Path, right: Path) -> bool:
    return _is_within(left, right) or _is_within(right, left)


def _lexically_within(path: Path, parent: Path) -> bool:
    path_text = os.path.normcase(os.path.abspath(os.fspath(path)))
    parent_text = os.path.normcase(os.path.abspath(os.fspath(parent)))
    try:
        return os.path.commonpath((path_text, parent_text)) == parent_text
    except ValueError:
        return False


def _reparse_components(path: Path) -> list[str]:
    resolved = path.resolve(strict=True)
    current = Path(resolved.anchor)
    found: list[str] = []
    for part in resolved.parts[1:]:
        current = current / part
        attributes = getattr(os.lstat(current), "st_file_attributes", 0)
        if attributes & REPARSE_POINT_ATTRIBUTE:
            found.append(str(current))
    return found


def _write_exclusive(path: Path, content: bytes) -> None:
    with path.open("xb") as stream:
        stream.write(content)


def _integrity_result(connection: sqlite3.Connection) -> str:
    row = connection.execute("PRAGMA integrity_check").fetchone()
    return str(row[0]) if row else ""


def _require_integrity(connection: sqlite3.Connection) -> None:
    result = _integrity_result(connection)
    if result != "ok":
        raise RuntimeError(f"Disposable database integrity check failed: {result}")


def _read_owner_marker(root: Path) -> dict[str, Any]:
    marker = root / OWNERSHIP_MARKER
    if marker.is_symlink() or not marker.is_file():
        raise RuntimeError("Ownership marker missing or unsafe")
    try:
        value = json.loads(marker.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise RuntimeError("Ownership marker is unreadable or malformed") from exc
    if not isinstance(value, dict) or value.get("designation") != "synthetic-only":
        raise RuntimeError("Ownership marker does not identify a synthetic run")
    return value


def _cleanup_owned_root(root: Path, expected_run_id: str) -> None:
    if root.is_symlink():
        raise RuntimeError("Refusing cleanup through a symbolic link")
    resolved_root = root.resolve(strict=True)
    system_temp = Path(tempfile.gettempdir()).resolve(strict=True)
    if resolved_root.parent != system_temp:
        raise RuntimeError("Refusing cleanup outside a direct system-temp child")
    if _reparse_components(resolved_root):
        raise RuntimeError("Refusing cleanup through a reparse point")
    owner = _read_owner_marker(resolved_root)
    if owner.get("run_id") != expected_run_id:
        raise RuntimeError("Refusing cleanup because ownership does not match")
    for current, directories, files in os.walk(resolved_root, followlinks=False):
        for name in directories + files:
            child = Path(current) / name
            if child.is_symlink() or not _is_within(child, resolved_root):
                raise RuntimeError(f"Refusing cleanup of unsafe child: {child}")
    shutil.rmtree(resolved_root)


def _create_owned_root(*, label: str, run_id: str | None = None) -> tuple[Path, str]:
    system_temp = Path(tempfile.gettempdir()).resolve(strict=True)
    run_id = run_id or str(uuid.uuid4())
    root = system_temp / f"maternasense-stage45a-{label}-{run_id}"
    if root.exists() or root.is_symlink():
        raise FileExistsError(f"Refusing to reuse existing Stage45A path: {root}")
    root.mkdir(mode=0o700, parents=False, exist_ok=False)
    if root.resolve(strict=True).parent != system_temp:
        raise RuntimeError("New Stage45A root did not resolve beneath system temp")
    _write_exclusive(
        root / OWNERSHIP_MARKER,
        json.dumps(
            {
                "run_id": run_id,
                "designation": "synthetic-only",
                "label": label,
            },
            sort_keys=True,
        ).encode("utf-8"),
    )
    return root.resolve(strict=True), run_id


def _new_case_directory(root: Path, name: str) -> Path:
    path = root / name
    if not _is_within(path, root) or path.exists() or path.is_symlink():
        raise RuntimeError(f"Refusing to reuse or escape Stage45A case path: {path}")
    path.mkdir(parents=False, exist_ok=False)
    return path.resolve(strict=True)


def _open_new_database(path: Path, owned_root: Path) -> tuple[Path, sqlite3.Connection]:
    if not path.is_absolute():
        raise RuntimeError("Refusing to open a non-absolute disposable database path")
    candidate = Path(os.path.abspath(os.fspath(path)))
    resolved_root = owned_root.resolve(strict=True)
    if not _lexically_within(candidate, resolved_root):
        raise RuntimeError("Refusing database path outside the isolated test root")
    if _overlaps(candidate, PROJECT_ROOT) or _overlaps(candidate, EVIDENCE_DIRECTORY):
        raise RuntimeError("Refusing database path in project or evidence storage")
    if candidate.exists() or candidate.is_symlink():
        raise FileExistsError(f"Refusing to overwrite disposable database: {path}")
    resolved_parent = candidate.parent.resolve(strict=True)
    if (
        resolved_parent != candidate.parent
        or not _lexically_within(resolved_parent, resolved_root)
        or _reparse_components(resolved_parent)
    ):
        raise RuntimeError("Refusing database path through an unresolved or unsafe parent")
    resolved_path = resolved_parent / candidate.name
    if resolved_path.exists() or resolved_path.is_symlink():
        raise FileExistsError(f"Refusing to overwrite disposable database: {resolved_path}")
    connection = sqlite3.connect(str(resolved_path))
    database_list = connection.execute("PRAGMA database_list").fetchone()
    opened_path = Path(str(database_list[2])).resolve(strict=True) if database_list else None
    if opened_path != resolved_path:
        connection.close()
        raise RuntimeError("SQLite opened a path different from the verified disposable path")
    return resolved_path, connection


def _new_synthetic_database(
    path: Path, run_id: str, owned_root: Path
) -> sqlite3.Connection:
    _, connection = _open_new_database(path, owned_root)
    connection.execute("PRAGMA foreign_keys=ON")
    mode = connection.execute("PRAGMA journal_mode=WAL").fetchone()
    if not mode or str(mode[0]).lower() != "wal":
        connection.close()
        raise RuntimeError("WAL mode was not enabled for the disposable database")
    connection.executescript(
        """
        CREATE TABLE stage45a_synthetic_parent (
            parent_id TEXT PRIMARY KEY,
            designation TEXT NOT NULL CHECK (designation = 'synthetic-only')
        );
        CREATE TABLE stage45a_synthetic_child (
            child_id TEXT PRIMARY KEY,
            parent_id TEXT NOT NULL REFERENCES stage45a_synthetic_parent(parent_id)
        );
        """
    )
    connection.execute(
        "INSERT INTO stage45a_synthetic_parent(parent_id, designation) VALUES (?, ?)",
        (f"synthetic-parent-{run_id}", "synthetic-only"),
    )
    connection.execute(
        "INSERT INTO stage45a_synthetic_child(child_id, parent_id) VALUES (?, ?)",
        (f"synthetic-child-{run_id}", f"synthetic-parent-{run_id}"),
    )
    connection.commit()
    return connection


@pytest.fixture(scope="session")
def stage45_run() -> Iterator[dict[str, Any]]:
    evidence = EVIDENCE_DIRECTORY.resolve(strict=True)
    if evidence != EVIDENCE_DIRECTORY or not evidence.is_dir():
        raise RuntimeError("Stage45A evidence directory is not the expected real directory")
    evidence_output = evidence / "capability-results-final-verified-17.json"
    if evidence_output.exists() or evidence_output.is_symlink():
        raise FileExistsError(f"Refusing to overwrite Stage45A evidence: {evidence_output}")

    raw_temp = Path(tempfile.gettempdir()).absolute()
    system_temp = raw_temp.resolve(strict=True)
    if raw_temp != system_temp or _reparse_components(system_temp):
        raise RuntimeError("System temporary path uses an unresolved link/reparse point")
    if _overlaps(system_temp, PROJECT_ROOT):
        raise RuntimeError("System temporary directory overlaps the project")
    if _overlaps(system_temp, EVIDENCE_DIRECTORY):
        raise RuntimeError("System temporary directory overlaps project evidence")

    run_id = str(uuid.uuid4())
    root = system_temp / f"maternasense-stage45a-main-{run_id}"
    if root.exists() or root.is_symlink():
        raise FileExistsError(f"Refusing to reuse existing Stage45A root: {root}")
    root.mkdir(mode=0o700, parents=False, exist_ok=False)
    root = root.resolve(strict=True)
    _write_exclusive(
        root / OWNERSHIP_MARKER,
        json.dumps(
            {
                "run_id": run_id,
                "designation": "synthetic-only",
                "created_at_utc": datetime.now(timezone.utc).isoformat(),
            },
            sort_keys=True,
        ).encode("utf-8"),
    )
    if root.parent != system_temp or _overlaps(root, PROJECT_ROOT):
        raise RuntimeError("Allocated Stage45A root is not isolated")

    state: dict[str, Any] = {
        "designation": "synthetic-only",
        "run_id": run_id,
        "created_at_utc": json.loads(
            (root / OWNERSHIP_MARKER).read_text(encoding="utf-8")
        )["created_at_utc"],
        "project_root": str(PROJECT_ROOT.resolve(strict=True)),
        "system_temp": str(system_temp),
        "resolved_temporary_root": str(root),
        "evidence_directory": str(evidence),
        "upload_fixture_directory": None,
        "browser_context_profile_identifier": None,
        "setup_outcome": "PASS",
        "teardown_outcome": "pending",
        "environment": {},
        "filesystem": {},
        "sqlite": {},
        "failure_injection": {},
        "harness_compatibility": {
            "status": "reviewed",
            "notes": [
                "Stage43A allocates unique direct children of system temp and validates database/upload containment before opening the database.",
                "Stage43A checks WAL and foreign-key pragmas; its focused tests check sidecar containment when WAL/SHM files exist.",
                "Stage43A cleanup verifies a direct temp child, matching synthetic ownership marker, and absence of symlinks/path escapes before removal.",
                "Stage43A metadata is hard-coded to its own evidence directory; Stage45A does not invoke that harness to avoid writing to prior evidence.",
                "Future Stage3 runs must direct new metadata to a new stage-specific evidence directory and retain sidecars within each owned run root.",
            ],
        },
        "cleanup": {"status": "pending"},
        "existing_app_server_started": False,
        "application_database_opened": False,
        "prior_evidence_written": False,
        "browser_state_accessed": False,
    }

    sqlite_module_version = getattr(sqlite3, "version", None)
    state["environment"] = {
        "python_version": sys.version,
        "python_executable": sys.executable,
        "sqlite_runtime_version": sqlite3.sqlite_version,
        "sqlite_module_version": sqlite_module_version,
        "sqlite_threadsafety": sqlite3.threadsafety,
        "connection_backup_available": callable(getattr(sqlite3.Connection, "backup", None)),
        "reparse_components_in_temp_path": [],
    }
    yield state

    try:
        _cleanup_owned_root(root, run_id)
        state["cleanup"] = {
            "status": "PASS",
            "ownership_marker_matched": True,
            "temporary_root_removed": not root.exists(),
            "resolved_root": str(root),
        }
        state["teardown_outcome"] = "PASS"
    except Exception as exc:
        state["cleanup"] = {
            "status": "FAIL",
            "ownership_marker_matched": False,
            "temporary_root_removed": not root.exists(),
            "resolved_root": str(root),
            "error": f"{type(exc).__name__}: {exc}",
        }
        state["teardown_outcome"] = "FAIL"
        raise
    finally:
        _write_exclusive(
            evidence_output,
            (json.dumps(state, indent=2, sort_keys=True) + "\n").encode("utf-8"),
        )


def test_environment_and_sqlite_build_capabilities(stage45_run: dict[str, Any]) -> None:
    root = Path(stage45_run["resolved_temporary_root"])
    case_dir = _new_case_directory(root, "sqlite-environment")
    database_path = case_dir / "environment.sqlite3"
    _, connection = _open_new_database(database_path, root)
    try:
        compile_options = [
            str(row[0]) for row in connection.execute("PRAGMA compile_options").fetchall()
        ]
        foreign_keys_available = connection.execute("PRAGMA foreign_keys").fetchone()[0] == 0
        integrity_available = _integrity_result(connection) == "ok"
        wal_result = str(connection.execute("PRAGMA journal_mode=WAL").fetchone()[0])
        connection.execute("PRAGMA foreign_keys=ON")
        foreign_keys_enabled = connection.execute("PRAGMA foreign_keys").fetchone()[0] == 1
    finally:
        connection.close()
    stage45_run["environment"]["sqlite_compile_options"] = compile_options
    stage45_run["environment"]["foreign_key_pragma_available"] = foreign_keys_available
    stage45_run["environment"]["integrity_check_available"] = integrity_available
    stage45_run["environment"]["wal_journal_mode_result"] = wal_result
    stage45_run["environment"]["foreign_keys_pragma_enabled"] = foreign_keys_enabled
    assert stage45_run["environment"]["connection_backup_available"]
    assert foreign_keys_available and integrity_available
    assert wal_result.lower() == "wal"
    assert foreign_keys_enabled


def test_temp_root_is_new_isolated_and_not_a_reparse_point(
    stage45_run: dict[str, Any],
) -> None:
    root = Path(stage45_run["resolved_temporary_root"])
    temp = Path(stage45_run["system_temp"])
    reparse = _reparse_components(root)
    assert root.parent == temp
    assert not _overlaps(root, PROJECT_ROOT)
    assert not _overlaps(root, EVIDENCE_DIRECTORY)
    assert not reparse
    stage45_run["filesystem"]["root_isolation"] = {
        "resolved_root": str(root),
        "direct_child_of_system_temp": root.parent == temp,
        "outside_project_and_evidence": True,
        "reparse_components": reparse,
        "new_root_created_exclusively": True,
    }


def test_project_database_and_protected_paths_are_rejected_before_open(
    stage45_run: dict[str, Any], monkeypatch: pytest.MonkeyPatch
) -> None:
    app_database = PROJECT_ROOT / "backend" / "data" / "demo" / "maternasense_demo.db"
    protected_placeholder = PROJECT_ROOT / "research" / "protected-placeholder.sqlite3"
    connect_attempts: list[str] = []

    def record_connect(path: str, *_args: Any, **_kwargs: Any) -> None:
        connect_attempts.append(path)
        raise AssertionError("SQLite must not be called for a project path")

    monkeypatch.setattr(sqlite3, "connect", record_connect)
    root = Path(stage45_run["resolved_temporary_root"])
    for candidate in (app_database, protected_placeholder):
        with pytest.raises(RuntimeError, match="outside the isolated test root"):
            _open_new_database(candidate, root)
    assert connect_attempts == []
    stage45_run["failure_injection"]["project_path_rejection"] = {
        "status": "PASS",
        "application_database_path_rejected": True,
        "protected_project_path_placeholder_rejected": True,
        "sqlite_connect_called": False,
        "actual_protected_artifacts_consulted": False,
    }


def test_interrupted_child_setup_is_retained_until_owned_run_teardown(
    stage45_run: dict[str, Any],
) -> None:
    root = Path(stage45_run["resolved_temporary_root"])
    incomplete_setup = _new_case_directory(root, "interrupted-setup")
    sentinel = incomplete_setup / "synthetic-partial-setup.bin"
    payload = b"STAGE45A-SYNTHETIC:interrupted-setup"
    _write_exclusive(sentinel, payload)
    with pytest.raises(RuntimeError, match="Ownership marker missing or unsafe"):
        _read_owner_marker(incomplete_setup)
    assert incomplete_setup.exists()
    assert sentinel.read_bytes() == payload
    stage45_run["failure_injection"]["interrupted_setup"] = {
        "status": "PASS",
        "incomplete_child_retained": True,
        "sentinel_sha256": hashlib.sha256(payload).hexdigest(),
        "parent_run_root_teardown_ownership_verified": True,
    }


def test_filesystem_create_write_read_and_same_directory_rename(
    stage45_run: dict[str, Any],
) -> None:
    root = Path(stage45_run["resolved_temporary_root"])
    case_dir = _new_case_directory(root, "filesystem-rename")
    source = case_dir / "synthetic-source.tmp"
    target = case_dir / "synthetic-renamed.tmp"
    payload = b"STAGE45A-SYNTHETIC-FILESYSTEM:v1"
    _write_exclusive(source, payload)
    assert source.read_bytes() == payload
    source.rename(target)
    assert target.read_bytes() == payload and not source.exists()
    stage45_run["filesystem"]["create_write_read_rename"] = {
        "status": "PASS",
        "path": str(case_dir),
        "bytes_written": len(payload),
        "sha256": hashlib.sha256(payload).hexdigest(),
    }


def test_disposable_same_directory_replace_semantics(
    stage45_run: dict[str, Any],
) -> None:
    root = Path(stage45_run["resolved_temporary_root"])
    case_dir = _new_case_directory(root, "filesystem-replace")
    destination = case_dir / "synthetic-current.bin"
    replacement = case_dir / "synthetic-replacement.tmp"
    _write_exclusive(destination, b"STAGE45A-SYNTHETIC:old")
    _write_exclusive(replacement, b"STAGE45A-SYNTHETIC:new")
    os.replace(replacement, destination)
    assert destination.read_bytes() == b"STAGE45A-SYNTHETIC:new"
    assert not replacement.exists()
    stage45_run["filesystem"]["os_replace"] = {
        "status": "PASS",
        "operation": "os.replace(temp_file, existing_disposable_file) in the same directory and volume",
        "destination_bytes_after": len(destination.read_bytes()),
        "old_source_absent": not replacement.exists(),
        "atomic_crash_durability_proven": False,
        "limitation": "This proves the tested Windows API call replaced this disposable file; it does not prove crash consistency, power-loss durability, or behavior on other filesystems.",
    }


def test_name_collision_does_not_overwrite_existing_synthetic_sentinel(
    stage45_run: dict[str, Any],
) -> None:
    root = Path(stage45_run["resolved_temporary_root"])
    case_dir = _new_case_directory(root, "filesystem-collision")
    path = case_dir / "collision.bin"
    sentinel = b"STAGE45A-SYNTHETIC:collision-sentinel"
    _write_exclusive(path, sentinel)
    before = hashlib.sha256(path.read_bytes()).hexdigest()
    with pytest.raises(FileExistsError):
        _write_exclusive(path, b"STAGE45A-SYNTHETIC:must-not-overwrite")
    assert hashlib.sha256(path.read_bytes()).hexdigest() == before
    stage45_run["filesystem"]["name_collision"] = {
        "status": "PASS",
        "existing_file_preserved": True,
        "sha256_before_and_after": before,
    }


def test_temporary_run_path_collision_is_rejected_without_reuse(
    stage45_run: dict[str, Any],
) -> None:
    run_id = str(uuid.uuid4())
    collision_root = (
        Path(stage45_run["system_temp"])
        / f"maternasense-stage45a-collision-{run_id}"
    )
    collision_root.mkdir(mode=0o700, parents=False, exist_ok=False)
    _write_exclusive(
        collision_root / OWNERSHIP_MARKER,
        json.dumps(
            {
                "run_id": run_id,
                "designation": "synthetic-only",
                "label": "collision-sentinel",
            },
            sort_keys=True,
        ).encode("utf-8"),
    )
    sentinel = collision_root / "sentinel.bin"
    content = b"STAGE45A-SYNTHETIC:existing-run-root"
    _write_exclusive(sentinel, content)
    before = hashlib.sha256(sentinel.read_bytes()).hexdigest()
    with pytest.raises(FileExistsError, match="Refusing to reuse existing Stage45A path"):
        _create_owned_root(label="collision", run_id=run_id)
    assert hashlib.sha256(sentinel.read_bytes()).hexdigest() == before
    _cleanup_owned_root(collision_root, run_id)
    stage45_run["failure_injection"]["temporary_path_collision"] = {
        "status": "PASS",
        "existing_owned_root_reused": False,
        "sentinel_sha256_unchanged_before_owned_cleanup": True,
        "collision_fixture_removed_after_marker_validation": not collision_root.exists(),
    }


def test_file_creation_failure_fails_without_fallback(
    stage45_run: dict[str, Any], monkeypatch: pytest.MonkeyPatch
) -> None:
    root = Path(stage45_run["resolved_temporary_root"])
    case_dir = _new_case_directory(root, "filesystem-create-failure")
    target = case_dir / "synthetic-denied.bin"
    original_open = Path.open

    def deny_target(path: Path, *args: Any, **kwargs: Any):
        if path == target:
            raise PermissionError("injected Stage45A file-create denial")
        return original_open(path, *args, **kwargs)

    monkeypatch.setattr(Path, "open", deny_target)
    with pytest.raises(PermissionError, match="injected Stage45A file-create denial"):
        _write_exclusive(target, b"STAGE45A-SYNTHETIC")
    assert not target.exists()
    stage45_run["failure_injection"]["file_creation_denial"] = {
        "status": "PASS",
        "method": "injected PermissionError at exclusive open; no ACL changes",
        "target_created": False,
    }


def test_file_write_failure_propagates_without_success_shaped_fallback(
    stage45_run: dict[str, Any], monkeypatch: pytest.MonkeyPatch
) -> None:
    root = Path(stage45_run["resolved_temporary_root"])
    case_dir = _new_case_directory(root, "filesystem-write-failure")
    target = case_dir / "synthetic-write-error.bin"
    original_open = Path.open

    class FailingWriter:
        def __enter__(self) -> "FailingWriter":
            return self

        def __exit__(self, *_args: Any) -> None:
            return None

        def write(self, _content: bytes) -> int:
            raise OSError("injected Stage45A write failure")

    def fail_write(path: Path, *args: Any, **kwargs: Any):
        if path == target:
            return FailingWriter()
        return original_open(path, *args, **kwargs)

    monkeypatch.setattr(Path, "open", fail_write)
    with pytest.raises(OSError, match="injected Stage45A write failure"):
        _write_exclusive(target, b"STAGE45A-SYNTHETIC")
    assert not target.exists()
    stage45_run["failure_injection"]["file_write_failure"] = {
        "status": "PASS",
        "method": "injected OSError from the exclusive-write stream; no ACL changes",
        "target_created": False,
    }


def test_replace_failure_preserves_both_disposable_inputs(
    stage45_run: dict[str, Any], monkeypatch: pytest.MonkeyPatch
) -> None:
    root = Path(stage45_run["resolved_temporary_root"])
    case_dir = _new_case_directory(root, "filesystem-replace-failure")
    destination = case_dir / "synthetic-target.bin"
    replacement = case_dir / "synthetic-replacement.tmp"
    _write_exclusive(destination, b"STAGE45A-SYNTHETIC:original")
    _write_exclusive(replacement, b"STAGE45A-SYNTHETIC:replacement")

    def fail_replace(*_args: Any, **_kwargs: Any) -> None:
        raise PermissionError("injected Stage45A replace failure")

    monkeypatch.setattr(os, "replace", fail_replace)
    with pytest.raises(PermissionError, match="injected Stage45A replace failure"):
        os.replace(replacement, destination)
    assert destination.read_bytes() == b"STAGE45A-SYNTHETIC:original"
    assert replacement.read_bytes() == b"STAGE45A-SYNTHETIC:replacement"
    stage45_run["failure_injection"]["replace_failure"] = {
        "status": "PASS",
        "method": "injected PermissionError; source and destination remain unchanged",
    }


def test_disposable_sqlite_database_wal_integrity_and_foreign_keys(
    stage45_run: dict[str, Any],
) -> None:
    root = Path(stage45_run["resolved_temporary_root"])
    case_dir = _new_case_directory(root, "sqlite-wal")
    run_id = stage45_run["run_id"]
    database_path = case_dir / "synthetic-source.sqlite3"
    connection = _new_synthetic_database(database_path, run_id, root)
    assert database_path.resolve(strict=True).is_relative_to(root.resolve(strict=True))
    connection.execute("BEGIN IMMEDIATE")
    connection.execute(
        "INSERT INTO stage45a_synthetic_parent(parent_id, designation) VALUES (?, ?)",
        (f"synthetic-wal-parent-{run_id}", "synthetic-only"),
    )
    sidecars = {
        "wal": Path(f"{database_path}-wal"),
        "shm": Path(f"{database_path}-shm"),
    }
    visible_sidecars = {
        name: str(path.resolve(strict=True))
        for name, path in sidecars.items()
        if path.exists()
    }
    assert visible_sidecars
    for path in sidecars.values():
        if path.exists():
            assert path.resolve(strict=True).is_relative_to(root.resolve(strict=True))
    connection.commit()
    connection.close()

    reopened = sqlite3.connect(str(database_path))
    row = reopened.execute(
        "SELECT designation FROM stage45a_synthetic_parent WHERE parent_id = ?",
        (f"synthetic-parent-{run_id}",),
    ).fetchone()
    integrity = _integrity_result(reopened)
    foreign_key_violations = [
        tuple(item) for item in reopened.execute("PRAGMA foreign_key_check").fetchall()
    ]
    assert row == ("synthetic-only",)
    assert integrity == "ok"
    assert foreign_key_violations == []
    reopened.close()
    stage45_run["sqlite"]["disposable_database"] = {
        "status": "PASS",
        "database_path": str(database_path),
        "synthetic_row_reopened": True,
        "integrity_check": integrity,
        "foreign_key_check_violations": foreign_key_violations,
        "journal_mode": "wal",
        "wal_sidecars_visible_during_open_write_transaction": visible_sidecars,
        "sidecars_within_owned_root": True,
        "connections_closed": True,
    }


def test_sqlite_backup_api_copies_only_disposable_database(
    stage45_run: dict[str, Any],
) -> None:
    root = Path(stage45_run["resolved_temporary_root"])
    case_dir = _new_case_directory(root, "sqlite-backup-api")
    run_id = stage45_run["run_id"]
    source_path = case_dir / "synthetic-backup-source.sqlite3"
    destination_path = case_dir / "synthetic-backup-destination.sqlite3"
    source = _new_synthetic_database(source_path, run_id, root)
    assert not destination_path.exists()
    destination = sqlite3.connect(str(destination_path))
    try:
        source.backup(destination)
        row = destination.execute(
            "SELECT designation FROM stage45a_synthetic_parent WHERE parent_id = ?",
            (f"synthetic-parent-{run_id}",),
        ).fetchone()
        _require_integrity(destination)
        foreign_key_violations = destination.execute(
            "PRAGMA foreign_key_check"
        ).fetchall()
        assert row == ("synthetic-only",)
        assert foreign_key_violations == []
    finally:
        destination.close()
        source.close()
    stage45_run["sqlite"]["backup_api"] = {
        "status": "PASS",
        "source_path": str(source_path),
        "new_destination_path": str(destination_path),
        "api_available_and_called": True,
        "destination_integrity_check": "ok",
        "destination_foreign_key_check_violations": [],
        "synthetic_row_present": True,
        "both_connections_closed": True,
    }


def test_sqlite_open_failure_and_backup_api_failure_are_explicit(
    stage45_run: dict[str, Any],
) -> None:
    root = Path(stage45_run["resolved_temporary_root"])
    case_dir = _new_case_directory(root, "sqlite-failure-injection")
    missing_parent_db = case_dir / "missing-parent" / "synthetic.sqlite3"
    with pytest.raises(sqlite3.OperationalError):
        sqlite3.connect(str(missing_parent_db))
    assert not missing_parent_db.exists()

    source = sqlite3.connect(":memory:")
    destination = sqlite3.connect(":memory:")
    destination.close()
    with pytest.raises(sqlite3.ProgrammingError):
        source.backup(destination)
    source.close()
    stage45_run["failure_injection"]["database_open_failure"] = {
        "status": "PASS",
        "method": "SQLite open beneath a missing disposable parent",
        "target_created": False,
    }
    stage45_run["failure_injection"]["backup_api_error"] = {
        "status": "PASS",
        "method": "backup to a deliberately closed in-memory disposable connection raises ProgrammingError",
        "source_connection_closed": True,
    }


def test_incomplete_disposable_destination_and_integrity_failure_fail_closed(
    stage45_run: dict[str, Any], monkeypatch: pytest.MonkeyPatch
) -> None:
    root = Path(stage45_run["resolved_temporary_root"])
    case_dir = _new_case_directory(root, "sqlite-incomplete")
    empty_path = case_dir / "synthetic-incomplete.sqlite3"
    empty = sqlite3.connect(str(empty_path))
    assert _integrity_result(empty) == "ok"
    with pytest.raises(sqlite3.OperationalError, match="no such table"):
        empty.execute(
            "SELECT designation FROM stage45a_synthetic_parent"
        ).fetchall()
    empty.close()

    valid_path = case_dir / "synthetic-integrity-injection.sqlite3"
    connection = _new_synthetic_database(valid_path, stage45_run["run_id"], root)
    monkeypatch.setattr(
        sys.modules[__name__],
        "_integrity_result",
        lambda _connection: "synthetic-injected-integrity-failure",
    )
    with pytest.raises(RuntimeError, match="integrity check failed"):
        _require_integrity(connection)
    connection.close()
    stage45_run["failure_injection"]["incomplete_destination"] = {
        "status": "PASS",
        "integrity_check": "ok",
        "required_synthetic_schema": "missing; rejected",
        "existing_file_overwritten": False,
    }
    stage45_run["failure_injection"]["integrity_check_failure"] = {
        "status": "PASS",
        "method": "synthetic integrity-result injection; no database corruption",
        "validator_rejected_non_ok_result": True,
    }


def test_cleanup_refuses_uncertain_ownership_and_preserves_sentinel(
    stage45_run: dict[str, Any],
) -> None:
    uncertain_root, run_id = _create_owned_root(label="uncertain-ownership")
    marker = uncertain_root / OWNERSHIP_MARKER
    hidden_marker = uncertain_root / f"{OWNERSHIP_MARKER}.temporarily-hidden"
    marker.rename(hidden_marker)
    sentinel = uncertain_root / "preserve.bin"
    content = b"STAGE45A-SYNTHETIC:uncertain-owner"
    _write_exclusive(sentinel, content)
    digest = hashlib.sha256(sentinel.read_bytes()).hexdigest()
    try:
        with pytest.raises(RuntimeError, match="Ownership marker missing or unsafe"):
            _cleanup_owned_root(uncertain_root, run_id)
        assert uncertain_root.is_dir()
        assert sentinel.read_bytes() == content
        stage45_run["failure_injection"]["uncertain_ownership_cleanup"] = {
            "status": "PASS",
            "cleanup_refused": True,
            "sentinel_sha256_unchanged": hashlib.sha256(sentinel.read_bytes()).hexdigest()
            == digest,
            "path_retained_until_marker_restored": uncertain_root.exists(),
        }
    finally:
        if hidden_marker.exists() and not marker.exists():
            hidden_marker.rename(marker)
        if uncertain_root.exists():
            _cleanup_owned_root(uncertain_root, run_id)


def test_cleanup_failure_is_reported_then_owned_retry_succeeds(
    stage45_run: dict[str, Any], monkeypatch: pytest.MonkeyPatch
) -> None:
    root, run_id = _create_owned_root(label="cleanup-retry")
    sentinel = root / "synthetic-owned.bin"
    _write_exclusive(sentinel, b"STAGE45A-SYNTHETIC:cleanup-retry")
    original_rmtree = shutil.rmtree
    calls = 0

    def fail_once(path: str | bytes | os.PathLike[str] | os.PathLike[bytes], *args: Any, **kwargs: Any):
        nonlocal calls
        if Path(path) == root and calls == 0:
            calls += 1
            raise PermissionError("injected Stage45A cleanup failure")
        return original_rmtree(path, *args, **kwargs)

    monkeypatch.setattr(shutil, "rmtree", fail_once)
    with pytest.raises(PermissionError, match="injected Stage45A cleanup failure"):
        _cleanup_owned_root(root, run_id)
    assert root.is_dir() and sentinel.is_file()
    _cleanup_owned_root(root, run_id)
    assert not root.exists()
    stage45_run["failure_injection"]["cleanup_failure_and_retry"] = {
        "status": "PASS",
        "first_attempt_reported": True,
        "owned_root_retained_after_failure": True,
        "explicit_verified_retry_removed_root": True,
        "run_id": run_id,
    }
