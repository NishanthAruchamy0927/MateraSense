from __future__ import annotations

import json
import os
import shutil
import sqlite3
import stat
import sys
import tempfile
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pytest


PROJECT_ROOT = Path(__file__).resolve().parents[3]
EVIDENCE_DIRECTORY = PROJECT_ROOT / "research" / "stage46a_sqlite_snapshot_restore_evidence"
OWNERSHIP_MARKER = ".stage46a-owned.json"
REPARSE_POINT_ATTRIBUTE = getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400)
EVIDENCE_FILES = (
    "run-metadata.json",
    "logical-dataset-manifest.json",
    "snapshot-verification.json",
    "restore-verification.json",
    "failure-injection-results.json",
    "cleanup-verification.json",
    "focused-test-results.json",
    "modified-files.json",
)


def _is_within(path: Path, parent: Path) -> bool:
    try:
        path.resolve(strict=False).relative_to(parent.resolve(strict=False))
        return True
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


def _owner(root: Path) -> dict[str, Any]:
    marker = root / OWNERSHIP_MARKER
    if marker.is_symlink() or not marker.is_file():
        raise RuntimeError("Stage46A ownership marker is missing or unsafe")
    try:
        payload = json.loads(marker.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise RuntimeError("Stage46A ownership marker is unreadable") from exc
    if not isinstance(payload, dict) or payload.get("designation") != "synthetic-only":
        raise RuntimeError("Stage46A ownership marker is invalid")
    return payload


def cleanup_owned_root(root: Path, expected_run_id: str) -> None:
    if root.is_symlink():
        raise RuntimeError("Refusing Stage46A cleanup through a symbolic link")
    resolved = root.resolve(strict=True)
    system_temp = Path(tempfile.gettempdir()).resolve(strict=True)
    if resolved.parent != system_temp or _reparse_components(resolved):
        raise RuntimeError("Refusing Stage46A cleanup outside a direct non-reparse temp child")
    if _owner(resolved).get("run_id") != expected_run_id:
        raise RuntimeError("Refusing Stage46A cleanup because run ownership does not match")
    for current, directories, files in os.walk(resolved, followlinks=False):
        for name in directories + files:
            child = Path(current) / name
            if child.is_symlink() or not _is_within(child, resolved):
                raise RuntimeError(f"Refusing Stage46A cleanup of unsafe child: {child}")
    shutil.rmtree(resolved)


def _persist_evidence(state: dict[str, Any], session: pytest.Session) -> None:
    outcomes = getattr(session.config, "_stage46a_test_outcomes", [])
    failures = [item for item in outcomes if item["outcome"] != "passed"]
    run_status = "PASS" if not failures and session.exitstatus == 0 else "FAIL"
    outputs: dict[str, dict[str, Any]] = {
        "run-metadata.json": state["metadata"],
        "logical-dataset-manifest.json": state["dataset_manifest"],
        "snapshot-verification.json": state["snapshot_verification"],
        "restore-verification.json": state["restore_verification"],
        "failure-injection-results.json": state["failure_injections"],
        "cleanup-verification.json": state["cleanup"],
        "focused-test-results.json": {
            "stage": "Stage46A",
            "designation": "synthetic-only",
            "status": run_status,
            "command": state["command"],
            "working_directory": str(PROJECT_ROOT),
            "exit_code": int(session.exitstatus),
            "passed": sum(item["outcome"] == "passed" for item in outcomes),
            "failed": sum(item["outcome"] == "failed" for item in outcomes),
            "skipped": sum(item["outcome"] == "skipped" for item in outcomes),
            "duration_seconds": state.get("duration_seconds"),
            "tests": outcomes,
            "concurrent_snapshot_consistency": "NOT TESTED",
            "application_server_started": False,
            "application_database_opened": False,
            "browser_state_accessed": False,
        },
        "modified-files.json": {
            "stage": "Stage46A",
            "designation": "synthetic-only",
            "existing_files_modified": [],
            "files_added": [
                "backend/tests/stage46a/conftest.py",
                "backend/tests/stage46a/test_stage46a_sqlite_snapshot_restore.py",
                "research/STAGE46A_SQLITE_SNAPSHOT_RESTORE_REPORT.md",
                "research/stage46a_sqlite_snapshot_restore_evidence/README.md",
                "research/stage46a_sqlite_snapshot_restore_evidence/run-3ae75ead-b5f5-4eba-9b23-3853325b0557/cleanup-recovery.json",
                *[
                    f"research/stage46a_sqlite_snapshot_restore_evidence/{name}"
                    for name in EVIDENCE_FILES
                ],
            ],
            "application_source_modified": False,
            "dependency_manifests_modified": False,
            "database_schema_or_configuration_modified": False,
            "deployment_configuration_modified": False,
            "prior_reports_or_evidence_modified": False,
            "application_database_opened": False,
            "application_server_started": False,
            "browser_state_accessed": False,
            "git_commands_run": False,
        },
    }

    run_evidence = Path(state["evidence_directory"])
    for name in EVIDENCE_FILES:
        target = run_evidence / name
        if target.exists() or target.is_symlink():
            raise FileExistsError(f"Refusing to overwrite Stage46A evidence: {target}")
        payload = json.dumps(outputs[name], indent=2, sort_keys=True).encode("utf-8") + b"\n"
        _write_exclusive(target, payload)


@pytest.fixture(scope="session")
def stage46a_run(request: pytest.FixtureRequest):
    evidence = EVIDENCE_DIRECTORY.resolve(strict=True)
    if evidence != EVIDENCE_DIRECTORY or not evidence.is_dir() or _reparse_components(evidence):
        raise RuntimeError("Stage46A evidence directory is not a verified real directory")
    raw_temp = Path(tempfile.gettempdir()).absolute()
    system_temp = raw_temp.resolve(strict=True)
    if raw_temp != system_temp or _reparse_components(system_temp):
        raise RuntimeError("System temporary root is unresolved or traverses a reparse point")
    if _is_within(system_temp, PROJECT_ROOT) or _is_within(PROJECT_ROOT, system_temp):
        raise RuntimeError("System temporary root overlaps the project")

    run_id = str(uuid.uuid4())
    created_at = datetime.now(timezone.utc).isoformat()
    run_evidence = evidence / f"run-{run_id}"
    if run_evidence.exists() or run_evidence.is_symlink():
        raise FileExistsError(f"Refusing to reuse Stage46A evidence run directory: {run_evidence}")
    run_evidence.mkdir(mode=0o700, parents=False, exist_ok=False)
    if run_evidence.resolve(strict=True).parent != evidence or _reparse_components(run_evidence):
        raise RuntimeError("Stage46A evidence run directory is linked or outside its parent")
    root = system_temp / f"maternasense-stage46a-{run_id}"
    if root.exists() or root.is_symlink():
        raise FileExistsError(f"Refusing to reuse a Stage46A temporary path: {root}")
    root.mkdir(mode=0o700, parents=False, exist_ok=False)
    root = root.resolve(strict=True)
    if root.parent != system_temp or _reparse_components(root):
        raise RuntimeError("New Stage46A root failed resolved path or reparse-point checks")
    _write_exclusive(
        root / OWNERSHIP_MARKER,
        json.dumps(
            {
                "run_id": run_id,
                "created_at_utc": created_at,
                "designation": "synthetic-only",
            },
            sort_keys=True,
        ).encode("utf-8"),
    )
    if _owner(root).get("run_id") != run_id:
        raise RuntimeError("New Stage46A run ownership could not be verified")

    path_groups = {
        "source": root / "databases" / "source.sqlite3",
        "snapshot": root / "databases" / "snapshot.sqlite3",
        "restore": root / "databases" / "restored.sqlite3",
    }
    if len({str(path).casefold() for path in path_groups.values()}) != len(path_groups):
        raise RuntimeError("Stage46A source, snapshot and restore paths are not distinct")
    for path in path_groups.values():
        if not _is_within(path, root) or _is_within(path, PROJECT_ROOT):
            raise RuntimeError(f"Stage46A database path is not isolated: {path}")

    state: dict[str, Any] = {
        "run_id": run_id,
        "created_at_utc": created_at,
        "resolved_temporary_root": str(root),
        "evidence_directory": str(run_evidence.resolve(strict=True)),
        "database_paths": {key: str(value) for key, value in path_groups.items()},
        "upload_fixture_directory": None,
        "browser_context_profile_identifier": None,
        "designation": "synthetic-only",
        "setup_outcome": "PASS",
        "teardown_outcome": "pending",
        "application_database_opened": False,
        "application_server_started": False,
        "browser_state_accessed": False,
        "prior_stage_evidence_written": False,
        "metadata": {},
        "dataset_manifest": {},
        "snapshot_verification": {},
        "restore_verification": {},
        "failure_injections": {"cases": {}},
        "cleanup": {"status": "pending"},
        "command": (
            "Set-Location 'C:\\Users\\samik\\Downloads\\MaternaSense_AI_Research_Release\\MaternaSense_AI_Research_Release'; "
            "& '.\\.venv\\Scripts\\python.exe' -m pytest -q -c backend\\pytest.ini "
            "--confcutdir=backend\\tests\\stage46a "
            "backend\\tests\\stage46a\\test_stage46a_sqlite_snapshot_restore.py"
        ),
    }
    state["metadata"] = {key: value for key, value in state.items() if key != "metadata"}
    state["metadata"]["environment"] = {
        "python_version": sys.version,
        "sqlite_runtime_version": sqlite3.sqlite_version,
        "sqlite_module_version": getattr(sqlite3, "version", None),
        "system_temp": str(system_temp),
        "reparse_components": [],
    }
    request.config._stage46a_state = state
    yield state

    try:
        cleanup_owned_root(root, run_id)
        state["teardown_outcome"] = "PASS"
        state["cleanup"].update(
            {
                "status": "PASS",
                "run_root_removed": not root.exists(),
                "ownership_marker_matched": True,
                "resolved_root": str(root),
            }
        )
    except Exception as exc:
        state["teardown_outcome"] = "FAIL"
        state["cleanup"].update(
            {
                "status": "FAIL",
                "run_root_removed": not root.exists(),
                "resolved_root": str(root),
                "error": f"{type(exc).__name__}: {exc}",
            }
        )
        raise
    state["metadata"]["teardown_outcome"] = state["teardown_outcome"]
    state["metadata"]["temporary_root_removed"] = state["cleanup"]["run_root_removed"]
    state["metadata"]["cleanup_status"] = state["cleanup"]["status"]


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item: pytest.Item, call: pytest.CallInfo[Any]):
    outcome = yield
    report = outcome.get_result()
    if report.when == "call":
        results = getattr(item.config, "_stage46a_test_outcomes", [])
        results.append(
            {
                "test": item.nodeid,
                "outcome": report.outcome,
                "duration_seconds": round(float(report.duration), 6),
            }
        )
        item.config._stage46a_test_outcomes = results


def pytest_sessionfinish(session: pytest.Session, exitstatus: int) -> None:
    state = getattr(session.config, "_stage46a_state", None)
    if state is None:
        return
    started = getattr(session.config, "_stage46a_started_at", time.perf_counter())
    state["duration_seconds"] = round(time.perf_counter() - started, 6)
    state["metadata"]["setup_outcome"] = state["setup_outcome"]
    state["metadata"]["dataset_manifest"] = "logical-dataset-manifest.json"
    state["metadata"]["snapshot_verification"] = "snapshot-verification.json"
    state["metadata"]["restore_verification"] = "restore-verification.json"
    state["metadata"]["failure_injection_results"] = "failure-injection-results.json"
    state["metadata"]["cleanup_verification"] = "cleanup-verification.json"
    state["metadata"]["database_paths"] = state["database_paths"]
    state["metadata"]["teardown_outcome"] = state["teardown_outcome"]
    state["metadata"]["temporary_root_removed"] = state["cleanup"].get("run_root_removed")
    state["metadata"]["cleanup_status"] = state["cleanup"].get("status")
    state["metadata"]["cleanup"] = state["cleanup"]
    state["metadata"]["failure_injections"] = state["failure_injections"]
    state["metadata"]["snapshot_verification"] = "snapshot-verification.json"
    state["metadata"]["restore_verification"] = "restore-verification.json"
    _persist_evidence(state, session)


def pytest_sessionstart(session: pytest.Session) -> None:
    session.config._stage46a_started_at = time.perf_counter()
