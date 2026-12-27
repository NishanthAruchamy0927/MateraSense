from __future__ import annotations

import json
import os
import shutil
import stat
import sys
import tempfile
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pytest


PROJECT_ROOT = Path(__file__).resolve().parents[3]
EVIDENCE_DIRECTORY = PROJECT_ROOT / "research" / "stage47a_upload_manifest_evidence"
OWNERSHIP_MARKER = ".stage47a-owned.json"
REPARSE_POINT_ATTRIBUTE = getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400)
EVIDENCE_FILES = (
    "run-metadata.json",
    "synthetic-fixture-manifest.json",
    "consistency-verification.json",
    "failure-injection-results.json",
    "cleanup-verification.json",
    "focused-test-results.json",
    "modified-file-inventory.json",
)
_OUTCOMES: list[dict[str, Any]] = []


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
        raise RuntimeError("Stage47A ownership marker is missing or unsafe")
    try:
        payload = json.loads(marker.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise RuntimeError("Stage47A ownership marker is unreadable") from exc
    if not isinstance(payload, dict) or payload.get("designation") != "synthetic-only":
        raise RuntimeError("Stage47A ownership marker is invalid")
    return payload


def cleanup_owned_root(root: Path, expected_run_id: str) -> None:
    if root.is_symlink():
        raise RuntimeError("Refusing Stage47A cleanup through a symbolic link")
    resolved = root.resolve(strict=True)
    system_temp = Path(tempfile.gettempdir()).resolve(strict=True)
    if resolved.parent != system_temp or _reparse_components(resolved):
        raise RuntimeError("Refusing Stage47A cleanup outside a direct non-reparse temp child")
    if _owner(resolved).get("run_id") != expected_run_id:
        raise RuntimeError("Refusing Stage47A cleanup because run ownership does not match")
    for current, directories, files in os.walk(resolved, followlinks=False):
        for name in directories + files:
            child = Path(current) / name
            if child.is_symlink() or not _is_within(child, resolved):
                raise RuntimeError(f"Refusing Stage47A cleanup of unsafe child: {child}")
    shutil.rmtree(resolved)


@pytest.hookimpl(tryfirst=True)
def pytest_runtest_logreport(report: pytest.TestReport) -> None:
    if report.when == "call":
        _OUTCOMES.append({
            "test": report.nodeid,
            "outcome": report.outcome,
            "duration_seconds": report.duration,
        })


@pytest.hookimpl(tryfirst=True)
def pytest_sessionstart(session: pytest.Session) -> None:
    _OUTCOMES.clear()


@pytest.fixture(scope="session")
def stage47a_run(request: pytest.FixtureRequest):
    evidence = EVIDENCE_DIRECTORY.resolve(strict=True)
    if evidence != EVIDENCE_DIRECTORY or not evidence.is_dir() or _reparse_components(evidence):
        raise RuntimeError("Stage47A evidence directory is not a verified real directory")
    raw_temp = Path(tempfile.gettempdir()).absolute()
    system_temp = raw_temp.resolve(strict=True)
    if raw_temp != system_temp or _reparse_components(system_temp):
        raise RuntimeError("System temporary root is unresolved or traverses a reparse point")
    if _is_within(system_temp, PROJECT_ROOT) or _is_within(PROJECT_ROOT, system_temp):
        raise RuntimeError("System temporary root overlaps the project")

    run_id = str(uuid.uuid4())
    created_at = datetime.now(timezone.utc).isoformat()
    evidence_run = evidence / f"run-{run_id}"
    if evidence_run.exists() or evidence_run.is_symlink():
        raise FileExistsError(f"Refusing to reuse Stage47A evidence run: {evidence_run}")
    evidence_run.mkdir(mode=0o700, parents=False, exist_ok=False)

    root = system_temp / f"maternasense-stage47a-{run_id}"
    if root.exists() or root.is_symlink():
        raise FileExistsError(f"Refusing to reuse Stage47A temporary root: {root}")
    root.mkdir(mode=0o700, parents=False, exist_ok=False)
    root = root.resolve(strict=True)
    if root.parent != system_temp or _reparse_components(root):
        raise RuntimeError("New Stage47A root failed resolved path isolation")

    marker = {
        "run_id": run_id,
        "created_at_utc": created_at,
        "designation": "synthetic-only",
        "stage": "Stage47A",
        "resolved_temporary_root": str(root),
    }
    _write_exclusive(root / OWNERSHIP_MARKER, json.dumps(marker, indent=2).encode("utf-8") + b"\n")

    state: dict[str, Any] = {
        "run_id": run_id,
        "root": root,
        "evidence_directory": evidence_run,
        "created_at": created_at,
        "fixture_manifest": {"status": "PENDING"},
        "consistency": {"status": "PENDING", "checks": []},
        "failure_injections": {"status": "PENDING", "cases": {}, "cleanup_cases": {}},
        "cleanup": {"status": "PENDING", "resolved_root": str(root), "run_root_removed": False, "teardown_outcome": "PENDING"},
        "command": r"& '.\.venv\Scripts\python.exe' -m pytest -q -c backend\pytest.ini --confcutdir=backend\tests\stage47a backend\tests\stage47a\test_stage47a_upload_manifest.py",
    }
    request.session._stage47a_state = state

    yield state

    try:
        cleanup_owned_root(root, run_id)
        state["cleanup"].update({
            "status": "PASS",
            "ownership_marker_matched": True,
            "run_root_removed": True,
            "teardown_outcome": "PASS",
        })
    except BaseException as exc:
        state["cleanup"].update({
            "status": "FAIL",
            "ownership_marker_matched": False,
            "run_root_removed": root.exists(),
            "teardown_outcome": f"FAIL: {type(exc).__name__}: {exc}",
        })


def persist_stage47a_evidence(state: dict[str, Any], session: pytest.Session) -> None:
    outcomes = list(_OUTCOMES)
    failures = [item for item in outcomes if item["outcome"] != "passed"]
    run_status = "PASS" if not failures and session.exitstatus == 0 else "FAIL"

    metadata = {
        "stage": "Stage47A",
        "designation": "synthetic-only",
        "run_id": state["run_id"],
        "created_at_utc": state["created_at"],
        "resolved_temporary_root": str(state["root"]),
        "evidence_directory": str(state["evidence_directory"]),
        "cleanup_status": state["cleanup"]["status"],
        "teardown_outcome": state["cleanup"]["teardown_outcome"],
        "application_database_opened": False,
        "application_server_started": False,
        "browser_state_accessed": False,
        "existing_upload_directory_read": False,
        "protected_data_hashed": False,
    }

    outputs = {
        "run-metadata.json": metadata,
        "synthetic-fixture-manifest.json": state["fixture_manifest"],
        "consistency-verification.json": state["consistency"],
        "failure-injection-results.json": state["failure_injections"],
        "cleanup-verification.json": state["cleanup"],
        "focused-test-results.json": {
            "stage": "Stage47A",
            "designation": "synthetic-only",
            "status": run_status,
            "command": state["command"],
            "working_directory": str(PROJECT_ROOT),
            "exit_code": int(session.exitstatus),
            "passed": sum(item["outcome"] == "passed" for item in outcomes),
            "failed": sum(item["outcome"] == "failed" for item in outcomes),
            "skipped": sum(item["outcome"] == "skipped" for item in outcomes),
            "tests": outcomes,
            "application_server_started": False,
            "application_database_opened": False,
            "browser_state_accessed": False,
        },
        "modified-file-inventory.json": {
            "stage": "Stage47A",
            "designation": "synthetic-only",
            "existing_files_modified": [],
            "files_added": [
                "backend/tests/stage47a/conftest.py",
                "backend/tests/stage47a/test_stage47a_upload_manifest.py",
                "research/STAGE47A_UPLOAD_MANIFEST_CONSISTENCY_REPORT.md",
                "research/stage47a_upload_manifest_evidence/README.md",
            ],
            "application_source_modified": False,
            "dependency_manifests_modified": False,
            "database_schema_or_configuration_modified": False,
            "deployment_configuration_modified": False,
            "prior_evidence_modified": False,
            "application_database_opened": False,
            "existing_upload_directory_read": False,
            "browser_state_accessed": False,
            "git_commands_run": False,
        },
    }

    evidence_run = state["evidence_directory"]
    for name in EVIDENCE_FILES:
        target = evidence_run / name
        if target.exists() or target.is_symlink():
            raise FileExistsError(f"Refusing to overwrite Stage47A evidence: {target}")
        payload = json.dumps(outputs[name], indent=2, sort_keys=True, ensure_ascii=False).encode("utf-8") + b"\n"
        _write_exclusive(target, payload)


@pytest.hookimpl(trylast=True)
def pytest_sessionfinish(session: pytest.Session, exitstatus: int) -> None:
    state = getattr(session, "_stage47a_state", None)
    if state is not None:
        persist_stage47a_evidence(state, session)
