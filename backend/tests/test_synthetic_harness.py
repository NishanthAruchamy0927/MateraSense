from __future__ import annotations

import hashlib
import json
import shutil
import tempfile
import uuid
from pathlib import Path

import pytest

import synthetic_harness as harness


def _new_run(**kwargs: object) -> harness.SyntheticRun:
    return harness.create_synthetic_run(
        evidence_directory=harness.EVIDENCE_DIRECTORY,
        **kwargs,
    )


def test_normal_disposable_database_creation_and_metadata() -> None:
    run = _new_run()
    root = run.root
    try:
        assert run.database_path.is_file()
        assert run.database_path.resolve().is_relative_to(root.resolve())
        assert run.upload_directory.is_dir()
        assert run.upload_directory.resolve().is_relative_to(root.resolve())
        assert run.connection.execute("PRAGMA journal_mode").fetchone()[0].lower() == "wal"
        row = run.connection.execute(
            "SELECT run_id, designation FROM synthetic_run_metadata"
        ).fetchone()
        assert row == (run.run_id, "synthetic-only")
        for sidecar in (Path(f"{run.database_path}-wal"), Path(f"{run.database_path}-shm")):
            if sidecar.exists():
                assert sidecar.resolve().is_relative_to(root.resolve())
        run.close()
        saved = json.loads((harness.EVIDENCE_DIRECTORY / f"run-{run.run_id}.json").read_text())
        assert saved["setup_outcome"] == "succeeded"
        assert saved["teardown_outcome"] == "succeeded"
        assert saved["browser_context_or_profile_id"] is None
        assert saved["browser_state_used"] is False
    finally:
        if run.root.exists():
            run.close()


def test_independent_runs_receive_unique_database_paths() -> None:
    first = _new_run()
    second = _new_run()
    try:
        assert first.run_id != second.run_id
        assert first.root != second.root
        assert first.database_path != second.database_path
    finally:
        first.close()
        second.close()


def test_protected_path_guard_rejects_overlap_before_access(tmp_path: Path) -> None:
    candidate = tmp_path / "synthetic.sqlite3"
    with pytest.raises(harness.IsolationError, match="protected path"):
        harness._assert_target_safe(
            candidate,
            tmp_path,
            "Database",
            (candidate,),
        )
    assert not candidate.exists()


def test_existing_application_database_path_is_rejected_without_opening_it() -> None:
    candidate = harness.BACKEND_ROOT / "data" / "demo" / "maternasense_demo.db"
    with pytest.raises(harness.HarnessSetupError) as raised:
        _new_run(database_path=candidate)
    run = raised.value.run
    try:
        assert run.setup_outcome.startswith("failed:")
        assert not run.database_path.exists()
        assert json.loads(
            (harness.EVIDENCE_DIRECTORY / f"run-{run.run_id}.json").read_text()
        )["setup_outcome"].startswith("failed:")
    finally:
        run.close()


def test_path_collision_fails_without_changing_existing_directory(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    collision_id = uuid.uuid4()
    collision = Path(tempfile.gettempdir()) / f"maternasense-stage43a-{collision_id}"
    collision.mkdir()
    sentinel = collision / "sentinel.txt"
    sentinel.write_text("pre-existing and not harness-owned", encoding="utf-8")
    before = hashlib.sha256(sentinel.read_bytes()).hexdigest()
    monkeypatch.setattr(harness.uuid, "uuid4", lambda: collision_id)
    try:
        with pytest.raises(FileExistsError):
            _new_run()
        assert hashlib.sha256(sentinel.read_bytes()).hexdigest() == before
    finally:
        shutil.rmtree(collision)


def test_permission_denied_during_root_creation_fails_closed(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    original_mkdir = Path.mkdir

    def deny_harness_root(path: Path, *args: object, **kwargs: object) -> None:
        if path.name.startswith("maternasense-stage43a-"):
            raise PermissionError("injected permission denial")
        original_mkdir(path, *args, **kwargs)

    monkeypatch.setattr(Path, "mkdir", deny_harness_root)
    with pytest.raises(PermissionError, match="injected permission denial"):
        _new_run()


def test_interrupted_setup_is_recorded_and_only_owned_root_can_be_removed() -> None:
    def interrupt(_root: Path) -> None:
        raise InterruptedError("injected interruption after ownership marker")

    with pytest.raises(harness.HarnessSetupError) as raised:
        _new_run(after_marker=interrupt)
    run = raised.value.run
    try:
        assert run.root.is_dir()
        assert run.setup_outcome.startswith("failed:")
        record = json.loads(
            (harness.EVIDENCE_DIRECTORY / f"run-{run.run_id}.json").read_text()
        )
        assert record["setup_outcome"].startswith("failed:")
        assert not run.database_path.exists()
    finally:
        run.close()


def test_fixture_write_failure_does_not_escape_run_root(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    run = _new_run()
    original_writer = harness._write_new_file

    def fail_fixture_write(path: Path, content: bytes) -> None:
        if path.suffix == ".bin":
            raise OSError("injected fixture write failure")
        original_writer(path, content)

    monkeypatch.setattr(harness, "_write_new_file", fail_fixture_write)
    try:
        with pytest.raises(OSError, match="injected fixture write failure"):
            run.create_upload_fixture("fixture-write-failure", b"SYNTHETIC-STAGE43A:fixture")
        assert list(run.upload_directory.iterdir()) == []
        assert run.upload_directory.resolve().is_relative_to(run.root.resolve())
    finally:
        run.close()


def test_synthetic_upload_identity_and_device_fixtures_are_labeled() -> None:
    run = _new_run()
    try:
        content = b"SYNTHETIC-STAGE43A:signal-fixture:v1"
        fixture_path, digest = run.create_upload_fixture("signal-fixture")
        assert fixture_path.read_bytes() == content
        assert digest == hashlib.sha256(content).hexdigest()
        assert fixture_path.resolve().is_relative_to(run.upload_directory.resolve())
        manifest = json.loads(
            (run.upload_directory / "fixtures.json").read_text(encoding="utf-8")
        )
        assert manifest["run_id"] == run.run_id
        assert manifest["designation"] == "synthetic-only"
        assert manifest["fixtures"][0]["sha256"] == digest
        principal = run.synthetic_principal()
        device = run.synthetic_device()
        assert principal["designation"] == "synthetic-only"
        assert principal["credential"] is None
        assert device["designation"] == "synthetic-only"
        assert "synthetic-" in str(principal["principal_id"])
        assert "synthetic-" in str(device["device_id"])
    finally:
        run.close()


def test_browser_state_is_not_used_or_recorded() -> None:
    run = _new_run()
    try:
        metadata = run.metadata()
        assert metadata["browser_state_used"] is False
        assert metadata["browser_context_or_profile_id"] is None
    finally:
        run.close()


def test_teardown_failure_is_reported_and_retry_is_scoped(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    run = _new_run()
    original_rmtree = harness.shutil.rmtree
    calls = 0

    def fail_once(path: Path, *args: object, **kwargs: object) -> None:
        nonlocal calls
        calls += 1
        if calls == 1:
            raise PermissionError("injected teardown denial")
        original_rmtree(path, *args, **kwargs)

    monkeypatch.setattr(harness.shutil, "rmtree", fail_once)
    with pytest.raises(harness.TeardownError, match="run directory retained"):
        run.close()
    assert run.root.is_dir()
    failed_record = json.loads(
        (harness.EVIDENCE_DIRECTORY / f"run-{run.run_id}.json").read_text()
    )
    assert failed_record["teardown_outcome"].startswith("failed:")
    run.close()
    final_record = json.loads(
        (harness.EVIDENCE_DIRECTORY / f"run-{run.run_id}.json").read_text()
    )
    assert not run.root.exists()
    assert final_record["teardown_outcome"] == "succeeded"
    assert final_record["teardown_attempts"] == [
        "failed: PermissionError",
        "succeeded",
    ]


def test_uncertain_path_refuses_cleanup_and_preserves_contents() -> None:
    uncertain = Path(tempfile.gettempdir()) / f"stage43a-unowned-{uuid.uuid4()}"
    uncertain.mkdir()
    sentinel = uncertain / "leave-alone.txt"
    sentinel.write_text("ownership is unknown", encoding="utf-8")
    before = hashlib.sha256(sentinel.read_bytes()).hexdigest()
    try:
        with pytest.raises(harness.TeardownError, match="ownership marker"):
            harness.cleanup_owned_run(uncertain, "not-the-owner")
        assert uncertain.is_dir()
        assert hashlib.sha256(sentinel.read_bytes()).hexdigest() == before
    finally:
        shutil.rmtree(uncertain)


def test_harness_targets_never_overlap_application_data_or_upload_paths() -> None:
    run = _new_run()
    try:
        protected = tuple(harness.KNOWN_PROTECTED_PATHS) + harness._active_test_paths()
        for target in (run.root, run.database_path, run.upload_directory):
            assert not any(harness._overlaps(target, path) for path in protected)
        fixture_path, _ = run.create_upload_fixture(
            "containment-check", b"SYNTHETIC-STAGE43A:contained"
        )
        assert fixture_path.resolve().is_relative_to(run.root.resolve())
    finally:
        run.close()
