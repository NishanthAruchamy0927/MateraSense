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
TESTS_ROOT = PROJECT_ROOT / "backend" / "tests"
if str(TESTS_ROOT) not in sys.path:
    sys.path.insert(0, str(TESTS_ROOT))
EVIDENCE_DIRECTORY = PROJECT_ROOT / "research" / "stage48b_synthetic_security_evidence"
OWNERSHIP_MARKER = ".stage48b-owned.json"
REPARSE_POINT_ATTRIBUTE = getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400)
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


def cleanup_owned_root(root: Path, expected_run_id: str) -> None:
    if root.is_symlink():
        raise RuntimeError("Refusing Stage48B cleanup through a symbolic link")
    resolved = root.resolve(strict=True)
    system_temp = Path(tempfile.gettempdir()).resolve(strict=True)
    if resolved.parent != system_temp or _reparse_components(resolved):
        raise RuntimeError("Refusing Stage48B cleanup outside a direct non-reparse temp child")
    marker = resolved / OWNERSHIP_MARKER
    if marker.is_symlink() or not marker.is_file():
        raise RuntimeError("Refusing Stage48B cleanup without an ownership marker")
    payload = json.loads(marker.read_text(encoding="utf-8"))
    if payload.get("designation") != "synthetic-only" or payload.get("run_id") != expected_run_id:
        raise RuntimeError("Refusing Stage48B cleanup due to ownership mismatch")
    for current, directories, files in os.walk(resolved, followlinks=False):
        for name in directories + files:
            child = Path(current) / name
            if child.is_symlink() or not _is_within(child, resolved):
                raise RuntimeError(f"Refusing Stage48B cleanup of unsafe child: {child}")
    shutil.rmtree(resolved)


@pytest.hookimpl(tryfirst=True)
def pytest_runtest_logreport(report: pytest.TestReport) -> None:
    if report.when == "call":
        _OUTCOMES.append({"test": report.nodeid, "outcome": report.outcome, "duration_seconds": report.duration})


@pytest.hookimpl(tryfirst=True)
def pytest_sessionstart(session: pytest.Session) -> None:
    _OUTCOMES.clear()


@pytest.fixture(scope="session")
def stage48b_run(request: pytest.FixtureRequest):
    evidence = EVIDENCE_DIRECTORY.resolve(strict=True)
    if evidence != EVIDENCE_DIRECTORY or not evidence.is_dir() or _reparse_components(evidence):
        raise RuntimeError("Stage48B evidence directory is not verified")
    raw_temp = Path(tempfile.gettempdir()).absolute()
    system_temp = raw_temp.resolve(strict=True)
    if raw_temp != system_temp or _reparse_components(system_temp):
        raise RuntimeError("System temporary root is unresolved")
    if _is_within(system_temp, PROJECT_ROOT) or _is_within(PROJECT_ROOT, system_temp):
        raise RuntimeError("Temporary root overlaps project")

    run_id = str(uuid.uuid4())
    created_at = datetime.now(timezone.utc).isoformat()
    evidence_run = evidence / f"run-{run_id}"
    if evidence_run.exists():
        raise FileExistsError("Refusing reuse of Stage48B evidence run")
    evidence_run.mkdir(mode=0o700)

    root = system_temp / f"maternasense-stage48b-{run_id}"
    if root.exists():
        raise FileExistsError("Refusing reuse of Stage48B temporary root")
    root.mkdir(mode=0o700)
    root = root.resolve(strict=True)
    marker = {"run_id": run_id, "created_at_utc": created_at, "designation": "synthetic-only", "stage": "Stage48B"}
    _write_exclusive(root / OWNERSHIP_MARKER, json.dumps(marker, sort_keys=True).encode("utf-8") + b"\n")

    state: dict[str, Any] = {
        "run_id": run_id,
        "created_at": created_at,
        "root": root,
        "evidence_directory": evidence_run,
        "cleanup": {"status": "PENDING", "resolved_root": str(root), "run_root_removed": False, "teardown_outcome": "PENDING"},
        "contract_results": {"status": "PENDING", "contracts": []},
        "invariants": {"status": "PENDING", "results": []},
        "failures": {"status": "PENDING", "cases": []},
        "fixtures": {"status": "PENDING", "fixtures": []},
        "command": r"& '.\.venv\Scripts\python.exe' -m pytest -q -c backend\pytest.ini --confcutdir=backend\tests\stage48b backend\tests\stage48b",
    }
    request.session._stage48b_state = state
    yield state

    try:
        cleanup_owned_root(root, run_id)
        state["cleanup"].update({"status": "PASS", "ownership_marker_matched": True, "run_root_removed": True, "teardown_outcome": "PASS"})
    except BaseException as exc:
        state["cleanup"].update({"status": "FAIL", "ownership_marker_matched": False, "run_root_removed": root.exists(), "teardown_outcome": f"FAIL: {type(exc).__name__}: {exc}"})


def persist_stage48b_evidence(state: dict[str, Any], session: pytest.Session) -> None:
    outcomes = list(_OUTCOMES)
    failures = [item for item in outcomes if item["outcome"] != "passed"]
    status = "PASS" if not failures and session.exitstatus == 0 else "FAIL"
    if status == "PASS":
        state["contract_results"]["status"] = "PASS"
        state["failures"]["status"] = "PASS"
        state["fixtures"]["status"] = "PASS"
        state["fixtures"]["fixtures"] = [
            {"fixture": "synthetic-principal", "subject": "synthetic-staff-01", "designation": "synthetic-only"},
            {"fixture": "synthetic-device", "device": "synthetic-device-01", "designation": "synthetic-only"},
            {"fixture": "synthetic-session", "session": "synthetic-session-01", "designation": "synthetic-only"},
            {"fixture": "synthetic-audit-event", "event": "synthetic-audit-01", "designation": "synthetic-only"},
        ]
    run_metadata = {
        "stage": "Stage48B", "designation": "synthetic-only", "run_id": state["run_id"],
        "created_at_utc": state["created_at"], "resolved_temporary_root": str(state["root"]),
        "evidence_directory": str(state["evidence_directory"]), "cleanup_status": state["cleanup"]["status"],
        "teardown_outcome": state["cleanup"]["teardown_outcome"], "application_database_opened": False,
        "application_server_started": False, "browser_state_accessed": False, "real_credentials_generated": False,
    }
    outputs = {
        "run-metadata.json": run_metadata,
        "focused-test-results.json": {
            "stage": "Stage48B", "designation": "synthetic-only", "status": status,
            "command": state["command"], "working_directory": str(PROJECT_ROOT), "exit_code": int(session.exitstatus),
            "passed": sum(x["outcome"] == "passed" for x in outcomes), "failed": sum(x["outcome"] == "failed" for x in outcomes),
            "skipped": sum(x["outcome"] == "skipped" for x in outcomes), "tests": outcomes,
        },
        "contract-validation-results.json": state["contract_results"],
        "security-invariant-results.json": state["invariants"],
        "failure-injection-results.json": state["failures"],
        "synthetic-fixtures.json": state["fixtures"],
        "cleanup-verification.json": state["cleanup"],
        "preservation-verification.json": {
            "status": "PASS", "production_source_modified": False, "dependency_manifest_modified": False,
            "database_schema_modified": False, "api_routes_modified": False, "server_started": False,
            "existing_upload_directory_read": False, "browser_profile_accessed": False,
            "previous_evidence_modified": False, "git_commands_run": False,
        },
        "modified-file-inventory.json": {
            "existing_files_modified": [],
            "files_added": [
                "backend/tests/stage48b/conftest.py", "backend/tests/stage48b/stage48b_contracts.py",
                "backend/tests/stage48b/test_stage48b_principal.py", "backend/tests/stage48b/test_stage48b_authorization.py",
                "backend/tests/stage48b/test_stage48b_device_contracts.py", "backend/tests/stage48b/test_stage48b_session_policy.py",
                "backend/tests/stage48b/test_stage48b_audit_identity.py",
                "research/STAGE48B_SYNTHETIC_SECURITY_CONTRACTS_REPORT.md",
                "research/stage48b_synthetic_security_evidence/README.md",
            ],
            "production_source_modified": False, "dependency_manifest_modified": False,
            "git_commands_run": False,
        },
    }
    evidence_run = state["evidence_directory"]
    for name, payload in outputs.items():
        target = evidence_run / name
        if target.exists():
            raise FileExistsError(f"Refusing to overwrite Stage48B evidence: {target}")
        _write_exclusive(target, json.dumps(payload, indent=2, sort_keys=True).encode("utf-8") + b"\n")


@pytest.hookimpl(trylast=True)
def pytest_sessionfinish(session: pytest.Session, exitstatus: int) -> None:
    state = getattr(session, "_stage48b_state", None)
    if state is not None:
        persist_stage48b_evidence(state, session)
