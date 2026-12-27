"""Test-only infrastructure for isolated Stage43A synthetic experiments."""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import sqlite3
import tempfile
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable, Iterable, Optional


PROJECT_ROOT = Path(__file__).resolve().parents[2]
BACKEND_ROOT = PROJECT_ROOT / "backend"
KNOWN_PROTECTED_PATHS = (
    PROJECT_ROOT,
    BACKEND_ROOT / "data",
    BACKEND_ROOT / "uploads",
    BACKEND_ROOT / "maternasense.db",
    Path(r"C:\Users\samik\Downloads\MaternaSense_Incident_Backups\20261207_230057"),
)
OWNERSHIP_MARKER = ".stage43a-owned.json"
EVIDENCE_DIRECTORY = PROJECT_ROOT / "research" / "stage43a_synthetic_test_harness_evidence"


class IsolationError(RuntimeError):
    """Raised when isolation or ownership cannot be proven."""


class HarnessSetupError(RuntimeError):
    def __init__(self, message: str, run: "SyntheticRun") -> None:
        super().__init__(message)
        self.run = run


class TeardownError(IsolationError):
    """Raised when a harness-owned directory cannot be safely removed."""


def _resolved(path: Path) -> Path:
    return path.expanduser().resolve(strict=False)


def _is_within(path: Path, parent: Path) -> bool:
    try:
        _resolved(path).relative_to(_resolved(parent))
        return True
    except ValueError:
        return False


def _overlaps(left: Path, right: Path) -> bool:
    return _is_within(left, right) or _is_within(right, left)


def _active_test_paths() -> tuple[Path, ...]:
    values = (
        os.environ.get("MATERNA_TEST_ROOT"),
        os.environ.get("MATERNA_TEST_DATABASE"),
        os.environ.get("MATERNA_TEST_UPLOADS"),
    )
    return tuple(Path(value) for value in values if value)


def _assert_temp_base(base: Path, project_root: Path) -> Path:
    try:
        resolved_base = base.resolve(strict=True)
        system_temp = Path(tempfile.gettempdir()).resolve(strict=True)
    except OSError as exc:
        raise IsolationError(f"Cannot resolve temporary directory: {exc}") from exc
    if not resolved_base.is_dir():
        raise IsolationError(f"Temporary base is not a directory: {resolved_base}")
    if resolved_base != system_temp:
        raise IsolationError("Temporary base must be the system temporary directory itself.")
    if _overlaps(resolved_base, project_root):
        raise IsolationError("Temporary base overlaps the project directory.")
    return resolved_base


def _assert_target_safe(
    target: Path,
    root: Path,
    label: str,
    protected_paths: Iterable[Path],
) -> Path:
    resolved_target = _resolved(target)
    resolved_root = root.resolve(strict=True)
    for protected in protected_paths:
        if _overlaps(resolved_target, protected):
            raise IsolationError(f"{label} overlaps a protected path: {resolved_target}")
    if not resolved_target.is_absolute() or not _is_within(resolved_target, resolved_root):
        raise IsolationError(f"{label} must resolve inside this run directory: {resolved_target}")
    if resolved_target.exists() or resolved_target.is_symlink():
        raise IsolationError(f"{label} already exists; refusing to reuse it: {resolved_target}")
    return resolved_target


def _read_marker(root: Path) -> dict[str, str]:
    marker = root / OWNERSHIP_MARKER
    try:
        if marker.is_symlink() or not marker.is_file():
            raise IsolationError(f"Ownership marker is missing or unsafe: {marker}")
        payload = json.loads(marker.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise IsolationError(f"Cannot verify ownership marker at {marker}: {exc}") from exc
    if not isinstance(payload, dict) or payload.get("designation") != "synthetic-only":
        raise IsolationError(f"Ownership marker is malformed: {marker}")
    return payload


def cleanup_owned_run(root: Path, expected_run_id: str) -> None:
    """Remove only a direct child of system temp with a matching ownership marker."""
    if root.is_symlink():
        raise TeardownError("Refusing cleanup: run directory is a symbolic link.")
    resolved_root = root.resolve(strict=True)
    system_temp = Path(tempfile.gettempdir()).resolve(strict=True)
    if resolved_root.parent != system_temp:
        raise TeardownError("Refusing cleanup: run directory is not a direct child of system temp.")
    if resolved_root.is_symlink() or _overlaps(resolved_root, PROJECT_ROOT):
        raise TeardownError("Refusing cleanup: run directory is linked or overlaps the project.")
    try:
        marker = _read_marker(resolved_root)
    except IsolationError as exc:
        raise TeardownError(f"Refusing cleanup: ownership marker is unproven: {exc}") from exc
    if marker.get("run_id") != expected_run_id:
        raise TeardownError("Refusing cleanup: ownership marker run ID does not match.")
    for current, dirs, files in os.walk(resolved_root, followlinks=False):
        current_path = Path(current)
        for name in dirs + files:
            child = current_path / name
            if child.is_symlink() or not _is_within(child, resolved_root):
                raise TeardownError(f"Refusing cleanup: unsafe child path: {child}")
    shutil.rmtree(resolved_root)


def _write_new_file(path: Path, content: bytes) -> None:
    with path.open("xb") as stream:
        stream.write(content)


@dataclass
class SyntheticRun:
    run_id: str
    created_at: str
    root: Path
    database_path: Path
    upload_directory: Path
    protected_paths: tuple[Path, ...]
    connection: sqlite3.Connection
    metadata_output_path: Path
    setup_outcome: str = "in_progress"
    teardown_outcome: str = "not_started"
    teardown_attempts: list[str] = field(default_factory=list)
    browser_context_id: Optional[str] = None
    _closed: bool = field(default=False, repr=False)

    def metadata(self) -> dict[str, object]:
        return {
            "run_id": self.run_id,
            "created_at": self.created_at,
            "resolved_temporary_root": str(self.root),
            "database_path": str(self.database_path),
            "upload_fixture_directory": str(self.upload_directory),
            "browser_context_or_profile_id": self.browser_context_id,
            "browser_state_used": False,
            "designation": "synthetic-only",
            "setup_outcome": self.setup_outcome,
            "teardown_outcome": self.teardown_outcome,
            "teardown_attempts": list(self.teardown_attempts),
        }

    def create_upload_fixture(
        self, fixture_name: str, content: Optional[bytes] = None
    ) -> tuple[Path, str]:
        if not fixture_name or any(char not in "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_" for char in fixture_name):
            raise ValueError("Fixture name must contain only ASCII letters, digits, '-' or '_'.")
        if content is None:
            content = f"SYNTHETIC-STAGE43A:{fixture_name}:v1".encode("ascii")
        if not content.startswith(b"SYNTHETIC-STAGE43A:"):
            raise ValueError("Fixture content must carry the synthetic Stage43A marker.")
        name_digest = hashlib.sha256(fixture_name.encode("ascii")).hexdigest()[:12]
        path = self.upload_directory / f"synthetic-{name_digest}.bin"
        _assert_target_safe(path, self.root, "Upload fixture", self.protected_paths)
        _write_new_file(path, content)
        resolved = path.resolve(strict=True)
        if not _is_within(resolved, self.upload_directory):
            raise IsolationError("Upload fixture escaped its isolated fixture directory.")
        digest = hashlib.sha256(content).hexdigest()
        manifest_path = self.upload_directory / "fixtures.json"
        fixture_entry = {
            "fixture_name": fixture_name,
            "file_name": resolved.name,
            "sha256": digest,
            "size_bytes": len(content),
        }
        manifest = {
            "run_id": self.run_id,
            "designation": "synthetic-only",
            "fixtures": [],
        }
        if manifest_path.exists():
            if manifest_path.is_symlink() or not _is_within(manifest_path, self.root):
                raise IsolationError("Fixture manifest path is unsafe.")
            try:
                existing = json.loads(manifest_path.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError) as exc:
                raise IsolationError("Fixture manifest cannot be verified.") from exc
            if (
                not isinstance(existing, dict)
                or existing.get("run_id") != self.run_id
                or existing.get("designation") != "synthetic-only"
                or not isinstance(existing.get("fixtures"), list)
            ):
                raise IsolationError("Fixture manifest ownership is unproven.")
            manifest = existing
            manifest["fixtures"].append(fixture_entry)
            manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
        else:
            manifest["fixtures"].append(fixture_entry)
            _write_new_file(
                manifest_path,
                json.dumps(manifest, indent=2).encode("utf-8") + b"\n",
            )
        return resolved, digest

    def synthetic_principal(self) -> dict[str, str | bool | None]:
        return {
            "designation": "synthetic-only",
            "principal_id": f"synthetic-principal-{self.run_id}",
            "display_label": "Synthetic test principal",
            "credential": None,
        }

    def synthetic_device(self) -> dict[str, str | bool]:
        return {
            "designation": "synthetic-only",
            "device_id": f"synthetic-device-{self.run_id}",
            "display_label": "Synthetic test device",
        }

    def _persist_metadata(self, *, create: bool = False) -> None:
        output = self.metadata_output_path
        if output.parent.resolve(strict=True) != EVIDENCE_DIRECTORY.resolve(strict=True):
            raise IsolationError("Run metadata may only be persisted to the Stage43A evidence directory.")
        if output.is_symlink():
            raise IsolationError("Refusing to persist run metadata through a symbolic link.")
        encoded = json.dumps(self.metadata(), indent=2).encode("utf-8") + b"\n"
        if create:
            _write_new_file(output, encoded)
            return
        if not output.is_file():
            raise IsolationError(f"Run metadata record is missing: {output}")
        try:
            existing = json.loads(output.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise IsolationError(f"Cannot verify existing run metadata: {output}") from exc
        if not isinstance(existing, dict) or existing.get("run_id") != self.run_id:
            raise IsolationError("Refusing to overwrite metadata without matching run ownership.")
        output.write_bytes(encoded)

    def close(self) -> None:
        if self._closed:
            return
        self.teardown_outcome = "in_progress"
        try:
            self.connection.close()
            cleanup_owned_run(self.root, self.run_id)
        except Exception as exc:
            self.teardown_outcome = f"failed: {type(exc).__name__}"
            self.teardown_attempts.append(self.teardown_outcome)
            self._write_run_metadata()
            self._persist_metadata()
            raise TeardownError(f"Safe teardown failed; run directory retained at {self.root}: {exc}") from exc
        self.teardown_outcome = "succeeded"
        self.teardown_attempts.append(self.teardown_outcome)
        self._closed = True
        self._persist_metadata()

    def _write_run_metadata(self) -> None:
        metadata_path = self.root / "run-metadata.json"
        if not self.root.exists() or _read_marker(self.root).get("run_id") != self.run_id:
            raise IsolationError("Cannot write run metadata without verified directory ownership.")
        if metadata_path.is_symlink():
            raise IsolationError("Refusing to write run metadata through a symbolic link.")
        encoded = json.dumps(self.metadata(), indent=2).encode("utf-8") + b"\n"
        if metadata_path.exists():
            metadata_path.write_bytes(encoded)
        else:
            _write_new_file(metadata_path, encoded)


def create_synthetic_run(
    *,
    evidence_directory: Path,
    temporary_base: Optional[Path] = None,
    protected_paths: Iterable[Path] = (),
    database_path: Optional[Path] = None,
    after_marker: Optional[Callable[[Path], None]] = None,
) -> SyntheticRun:
    """Allocate and initialize a uniquely owned synthetic run without importing the app."""
    project_root = PROJECT_ROOT.resolve(strict=True)
    system_temp = Path(tempfile.gettempdir()).resolve(strict=True)
    base = _assert_temp_base(temporary_base or system_temp, project_root)
    run_id = str(uuid.uuid4())
    root_candidate = base / f"maternasense-stage43a-{run_id}"
    try:
        resolved_evidence = evidence_directory.resolve(strict=True)
    except OSError as exc:
        raise IsolationError(f"Evidence directory must already exist: {exc}") from exc
    if resolved_evidence != EVIDENCE_DIRECTORY.resolve(strict=True) or not resolved_evidence.is_dir():
        raise IsolationError("Evidence output is restricted to the new Stage43A evidence directory.")
    metadata_output_path = resolved_evidence / f"run-{run_id}.json"
    if metadata_output_path.exists() or metadata_output_path.is_symlink():
        raise IsolationError("Run metadata destination already exists; refusing to overwrite it.")
    resolved_protected = tuple(
        _resolved(path)
        for path in (*KNOWN_PROTECTED_PATHS, *_active_test_paths(), *protected_paths)
    )
    if any(_overlaps(root_candidate, protected) for protected in resolved_protected):
        raise IsolationError("Allocated run root would overlap a protected path.")
    try:
        root_candidate.mkdir(mode=0o700, parents=False, exist_ok=False)
    except OSError:
        raise
    root = root_candidate.resolve(strict=True)
    if root.parent != base or _overlaps(root, project_root):
        raise IsolationError("Allocated run root is not a new isolated child of the temporary base.")
    marker_path = root / OWNERSHIP_MARKER
    created_at = datetime.now(timezone.utc).isoformat()
    marker_payload = {
        "run_id": run_id,
        "designation": "synthetic-only",
        "created_at": created_at,
    }
    _write_new_file(marker_path, json.dumps(marker_payload, sort_keys=True).encode("utf-8"))

    run = SyntheticRun(
        run_id=run_id,
        created_at=created_at,
        root=root,
        database_path=root / "database" / "synthetic.sqlite3",
        upload_directory=root / "uploads",
        protected_paths=resolved_protected,
        connection=sqlite3.connect(":memory:"),
        metadata_output_path=metadata_output_path,
    )
    try:
        db_target = database_path or (root / "database" / "synthetic.sqlite3")
        run.database_path = _assert_target_safe(
            db_target, root, "Database", resolved_protected
        )
        run.upload_directory = _assert_target_safe(
            root / "uploads", root, "Upload directory", resolved_protected
        )
        if after_marker is not None:
            after_marker(root)
        run.database_path.parent.mkdir(parents=True, exist_ok=False)
        run.upload_directory.mkdir(parents=False, exist_ok=False)
        if run.database_path.parent.is_symlink() or run.upload_directory.is_symlink():
            raise IsolationError("A harness directory was replaced by a symbolic link.")
        if not _is_within(run.database_path, root) or not _is_within(run.upload_directory, root):
            raise IsolationError("A harness path escaped the isolated run directory.")
        run.connection.close()
        run.connection = sqlite3.connect(str(run.database_path))
        run.connection.execute("PRAGMA foreign_keys=ON")
        mode = run.connection.execute("PRAGMA journal_mode=WAL").fetchone()
        if not mode or mode[0].lower() != "wal":
            raise IsolationError("SQLite refused WAL mode for the isolated synthetic database.")
        run.connection.execute(
            "CREATE TABLE synthetic_run_metadata (run_id TEXT PRIMARY KEY, designation TEXT NOT NULL)"
        )
        run.connection.execute(
            "INSERT INTO synthetic_run_metadata (run_id, designation) VALUES (?, ?)",
            (run.run_id, "synthetic-only"),
        )
        run.connection.commit()
        run.setup_outcome = "succeeded"
        run._write_run_metadata()
        run._persist_metadata(create=True)
        return run
    except Exception as exc:
        run.setup_outcome = f"failed: {type(exc).__name__}"
        run._write_run_metadata()
        if not run.metadata_output_path.exists():
            run._persist_metadata(create=True)
        else:
            run._persist_metadata()
        raise HarnessSetupError(
            f"Synthetic run setup failed; owned directory retained for explicit review: {root}: {exc}",
            run,
        ) from exc
