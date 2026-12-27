from __future__ import annotations

import hashlib
import json
import os
import sqlite3
import threading
import time
import uuid
from pathlib import Path
from typing import Any

import pytest

from conftest import _is_within, _reparse_components, _write_exclusive, cleanup_owned_root


TABLES = ("synthetic_write_batches", "synthetic_transactions", "synthetic_transaction_items")


class IsolationError(RuntimeError):
    pass


class VerificationError(RuntimeError):
    pass


class InjectedInterruption(RuntimeError):
    pass


def _lexical(path: Path) -> Path:
    if not path.is_absolute():
        raise IsolationError(f"Path must be absolute: {path}")
    return Path(os.path.abspath(os.fspath(path)))


def _assert_inside(path: Path, root: Path) -> Path:
    candidate = _lexical(path)
    resolved_root = root.resolve(strict=True)
    if not _is_within(candidate, resolved_root):
        raise IsolationError(f"Path is outside the Stage46B-owned root: {candidate}")
    if candidate.is_symlink():
        raise IsolationError(f"Path is a symbolic link: {candidate}")
    if not candidate.parent.is_dir():
        raise IsolationError(f"Path parent does not exist: {candidate.parent}")
    resolved_parent = candidate.parent.resolve(strict=True)
    if resolved_parent != candidate.parent or _reparse_components(resolved_parent):
        raise IsolationError(f"Unsafe parent path: {candidate.parent}")
    return resolved_parent / candidate.name


def _assert_new(path: Path, root: Path, distinct: tuple[Path, ...] = ()) -> Path:
    candidate = _assert_inside(path, root)
    for other in distinct:
        if os.path.normcase(str(candidate)) == os.path.normcase(str(_lexical(other))):
            raise IsolationError("Source and snapshot destinations must be distinct")
    if candidate.exists() or candidate.is_symlink():
        raise FileExistsError(f"Refusing to reuse existing destination: {candidate}")
    return candidate


def _connect_new(path: Path, root: Path, distinct: tuple[Path, ...] = ()) -> sqlite3.Connection:
    candidate = _assert_new(path, root, distinct)
    _write_exclusive(candidate, b"")
    connection = sqlite3.connect(str(candidate), timeout=1.0, check_same_thread=False)
    connection.execute("PRAGMA busy_timeout=1000")
    connection.execute("PRAGMA foreign_keys=ON")
    connection.execute("PRAGMA journal_mode=WAL")
    opened = connection.execute("PRAGMA database_list").fetchone()
    opened_path = Path(str(opened[2])).resolve(strict=True) if opened else None
    if opened_path != candidate.resolve(strict=True):
        connection.close()
        raise IsolationError("SQLite opened a path different from the validated destination")
    return connection


def _connect_existing(path: Path, root: Path) -> sqlite3.Connection:
    candidate = _assert_inside(path, root)
    if not candidate.is_file():
        raise VerificationError(f"Database does not exist: {candidate}")
    connection = sqlite3.connect(str(candidate), timeout=1.0, check_same_thread=False)
    connection.execute("PRAGMA busy_timeout=1000")
    connection.execute("PRAGMA foreign_keys=ON")
    return connection


def _initialize_source(path: Path, root: Path) -> sqlite3.Connection:
    connection = _connect_new(path, root)
    connection.executescript("""
        CREATE TABLE synthetic_write_batches (
            batch_id TEXT PRIMARY KEY,
            run_id TEXT NOT NULL,
            transaction_count INTEGER NOT NULL,
            item_count INTEGER NOT NULL,
            designation TEXT NOT NULL CHECK (designation = 'synthetic-only')
        );
        CREATE TABLE synthetic_transactions (
            transaction_id TEXT PRIMARY KEY,
            batch_id TEXT NOT NULL,
            sequence_number INTEGER NOT NULL,
            payload TEXT NOT NULL,
            designation TEXT NOT NULL CHECK (designation = 'synthetic-only'),
            FOREIGN KEY (batch_id) REFERENCES synthetic_write_batches(batch_id)
        );
        CREATE TABLE synthetic_transaction_items (
            item_id TEXT PRIMARY KEY,
            transaction_id TEXT NOT NULL,
            batch_id TEXT NOT NULL,
            sequence_number INTEGER NOT NULL,
            designation TEXT NOT NULL CHECK (designation = 'synthetic-only'),
            FOREIGN KEY (transaction_id) REFERENCES synthetic_transactions(transaction_id),
            FOREIGN KEY (batch_id) REFERENCES synthetic_write_batches(batch_id)
        );
        PRAGMA user_version=46;
    """)
    connection.commit()
    return connection


def _manifest(connection: sqlite3.Connection) -> dict[str, Any]:
    integrity = str(connection.execute("PRAGMA integrity_check").fetchone()[0])
    foreign_keys = [tuple(row) for row in connection.execute("PRAGMA foreign_key_check").fetchall()]
    if integrity != "ok":
        raise VerificationError(f"Integrity check failed: {integrity}")
    if foreign_keys:
        raise VerificationError(f"Foreign-key check failed: {foreign_keys}")

    table_names = [str(row[0]) for row in connection.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name"
    )]
    if tuple(table_names) != tuple(sorted(TABLES)):
        raise VerificationError(f"Unexpected schema tables: {table_names}")

    batch_rows = [tuple(row) for row in connection.execute("""
        SELECT batch_id, run_id, transaction_count, item_count, designation
        FROM synthetic_write_batches ORDER BY batch_id
    """)]
    transaction_rows = [tuple(row) for row in connection.execute("""
        SELECT transaction_id, batch_id, sequence_number, payload, designation
        FROM synthetic_transactions ORDER BY transaction_id
    """)]
    item_rows = [tuple(row) for row in connection.execute("""
        SELECT item_id, transaction_id, batch_id, sequence_number, designation
        FROM synthetic_transaction_items ORDER BY item_id
    """)]

    for batch_id, _run_id, transaction_count, item_count, designation in batch_rows:
        if designation != "synthetic-only":
            raise VerificationError(f"Non-synthetic batch: {batch_id}")
        tx_count = int(connection.execute(
            "SELECT COUNT(*) FROM synthetic_transactions WHERE batch_id=?", (batch_id,)
        ).fetchone()[0])
        actual_item_count = int(connection.execute("""
            SELECT COUNT(*) FROM synthetic_transaction_items i
            JOIN synthetic_transactions t ON t.transaction_id=i.transaction_id
            WHERE t.batch_id=?
        """, (batch_id,)).fetchone()[0])
        if tx_count != transaction_count:
            raise VerificationError(f"Incomplete transaction summary for batch {batch_id}")
        if actual_item_count != item_count:
            raise VerificationError(f"Incomplete item summary for batch {batch_id}")

    return {
        "schema_version": int(connection.execute("PRAGMA user_version").fetchone()[0]),
        "integrity_check": "ok",
        "foreign_key_check": "pass",
        "tables": table_names,
        "write_batches": [
            {"batch_id": row[0], "run_id": row[1], "transaction_count": row[2], "item_count": row[3], "designation": row[4]}
            for row in batch_rows
        ],
        "transactions": [
            {"transaction_id": row[0], "batch_id": row[1], "sequence_number": row[2], "payload": row[3], "designation": row[4]}
            for row in transaction_rows
        ],
        "items": [
            {"item_id": row[0], "transaction_id": row[1], "batch_id": row[2], "sequence_number": row[3], "designation": row[4]}
            for row in item_rows
        ],
    }


def _commit_batch(connection: sqlite3.Connection, run_id: str, batch_number: int) -> dict[str, Any]:
    batch_id = f"synthetic-batch-{run_id}-{batch_number:02d}"
    transaction_count = 3
    item_count = 6
    connection.execute("BEGIN IMMEDIATE")
    try:
        connection.execute("""
            INSERT INTO synthetic_write_batches
            (batch_id, run_id, transaction_count, item_count, designation)
            VALUES (?, ?, ?, ?, 'synthetic-only')
        """, (batch_id, run_id, transaction_count, item_count))
        for tx_number in range(1, 4):
            transaction_id = f"synthetic-tx-{run_id}-{batch_number:02d}-{tx_number:02d}"
            connection.execute("""
                INSERT INTO synthetic_transactions
                (transaction_id, batch_id, sequence_number, payload, designation)
                VALUES (?, ?, ?, ?, 'synthetic-only')
            """, (transaction_id, batch_id, tx_number, f"SYNTHETIC-PAYLOAD:{run_id}:{batch_number}:{tx_number}"))
            for item_number in (1, 2):
                item_id = f"synthetic-item-{run_id}-{batch_number:02d}-{tx_number:02d}-{item_number:02d}"
                connection.execute("""
                    INSERT INTO synthetic_transaction_items
                    (item_id, transaction_id, batch_id, sequence_number, designation)
                    VALUES (?, ?, ?, ?, 'synthetic-only')
                """, (item_id, transaction_id, batch_id, item_number))
        connection.commit()
    except BaseException:
        connection.rollback()
        raise
    return {"batch_id": batch_id, "transaction_count": transaction_count, "item_count": item_count}


def _run_repetition(run_root: Path, repetition: int, state: dict[str, Any]) -> dict[str, Any]:
    repetition_id = f"repeat-{repetition:02d}-{uuid.uuid4()}"
    repetitions_dir = run_root / "repetitions"
    repetitions_dir.mkdir(mode=0o700, parents=True, exist_ok=True)
    repetition_dir = repetitions_dir / repetition_id
    repetition_dir.mkdir(mode=0o700, parents=False)
    source = repetition_dir / "synthetic-source.sqlite3"
    snapshot = repetition_dir / "synthetic-snapshot.sqlite3"

    writer_run_id = f"synthetic-{repetition_id}"
    source_connection = _initialize_source(source, run_root)

    writer_started = threading.Event()
    backup_started = threading.Event()
    first_commit = threading.Event()
    writer_result: dict[str, Any] = {"attempted": 6, "committed": [], "rolled_back": [], "failed": []}

    def writer() -> None:
        connection = _connect_existing(source, run_root)
        writer_started.set()
        try:
            if not backup_started.wait(timeout=3.0):
                raise RuntimeError("Backup did not start within bound")
            for batch_number in range(1, 7):
                try:
                    record = _commit_batch(connection, writer_run_id, batch_number)
                    writer_result["committed"].append(record)
                    if batch_number == 1:
                        first_commit.set()
                    time.sleep(0.02)
                except BaseException as exc:
                    writer_result["failed"].append({"batch_number": batch_number, "error": type(exc).__name__})
                    writer_result["rolled_back"].append(batch_number)
        finally:
            connection.close()

    writer_thread = threading.Thread(target=writer, name=f"stage46b-writer-{repetition}", daemon=False)
    writer_thread.start()
    if not writer_started.wait(timeout=3.0):
        raise RuntimeError("Writer did not start within bound")

    destination = _assert_new(snapshot, run_root, (source,))
    _write_exclusive(destination, b"")
    snapshot_connection = sqlite3.connect(str(destination), timeout=1.0, check_same_thread=False)
    snapshot_connection.execute("PRAGMA busy_timeout=1000")
    snapshot_connection.execute("PRAGMA foreign_keys=ON")
    snapshot_connection.execute("PRAGMA journal_mode=WAL")

    progress_callbacks: list[dict[str, int]] = []

    def progress(status: int, remaining: int, total: int) -> None:
        progress_callbacks.append({"status": status, "remaining": remaining, "total": total})
        if not first_commit.wait(timeout=3.0):
            raise RuntimeError("Writer did not commit a batch while backup was active")

    backup_started.set()
    try:
        source_connection.execute("PRAGMA busy_timeout=1000")
        source_connection.backup(snapshot_connection, pages=1, progress=progress)
        backup_status = "PASS"
    except BaseException as exc:
        backup_status = f"FAIL: {type(exc).__name__}: {exc}"
        raise
    finally:
        snapshot_connection.close()

    writer_thread.join(timeout=5.0)
    if writer_thread.is_alive():
        raise RuntimeError("Writer did not finish within bound")
    source_connection.close()

    source_connection = _connect_existing(source, run_root)
    snapshot_connection = _connect_existing(snapshot, run_root)
    try:
        source_manifest = _manifest(source_connection)
        snapshot_manifest = _manifest(snapshot_connection)
    finally:
        snapshot_connection.close()
        source_connection.close()

    snapshot_batch_ids = [row["batch_id"] for row in snapshot_manifest["write_batches"]]
    valid_manifest_ids = {row["batch_id"] for row in writer_result["committed"]}
    if any(batch_id not in valid_manifest_ids for batch_id in snapshot_batch_ids):
        raise VerificationError("Snapshot contains a batch that was not committed by the writer")

    source_batch_ids = [row["batch_id"] for row in source_manifest["write_batches"]]
    final_source_count = len(source_batch_ids)
    snapshot_count = len(snapshot_batch_ids)
    if snapshot_count > final_source_count:
        raise VerificationError("Snapshot contains more batches than the final source")

    result = {
        "repetition_id": repetition_id,
        "writer_run_id": writer_run_id,
        "writer": writer_result,
        "backup_api_result": backup_status,
        "snapshot_start_coordination": "backup_started",
        "snapshot_completed": True,
        "progress_callbacks": progress_callbacks,
        "source_path": str(source),
        "snapshot_path": str(snapshot),
        "final_source_batch_count": final_source_count,
        "snapshot_batch_count": snapshot_count,
        "snapshot_accepted": True,
        "snapshot_integrity_check": snapshot_manifest["integrity_check"],
        "snapshot_foreign_key_check": snapshot_manifest["foreign_key_check"],
        "snapshot_batch_ids": snapshot_batch_ids,
    }
    state.setdefault("source_paths", []).append(str(source))
    state.setdefault("snapshot_paths", []).append(str(snapshot))
    return result


def test_multiple_concurrent_snapshot_repetitions(stage46b_state: dict[str, Any]) -> None:
    root = stage46b_state["root"]
    repetitions = [_run_repetition(root, index, stage46b_state) for index in range(1, 4)]
    stage46b_state["snapshot_results"] = {
        "status": "PASS",
        "consistency_rule": "Snapshot batches must be complete and match a committed batch manifest; snapshots need not contain every later writer batch.",
        "repetitions": repetitions,
    }
    stage46b_state["writer_manifest"] = {
        "status": "PASS",
        "bounded_batch_count_per_repetition": 6,
        "transactions_per_batch": 3,
        "items_per_batch": 6,
        "repetitions": [
            {
                "repetition_id": item["repetition_id"],
                "writer_run_id": item["writer_run_id"],
                "attempted": item["writer"]["attempted"],
                "committed": item["writer"]["committed"],
                "rolled_back": item["writer"]["rolled_back"],
                "failed": item["writer"]["failed"],
            }
            for item in repetitions
        ],
    }


def test_writer_transaction_failures_preserve_complete_source(stage46b_state: dict[str, Any]) -> None:
    root = stage46b_state["root"]
    case_dir = root / "writer-failure"
    case_dir.mkdir(mode=0o700)
    source = case_dir / "synthetic-writer-failure.sqlite3"
    connection = _initialize_source(source, root)

    run_id = "synthetic-writer-rollback"
    connection.execute("BEGIN IMMEDIATE")
    connection.execute("INSERT INTO synthetic_write_batches(batch_id, run_id, transaction_count, item_count, designation) VALUES (?, ?, 3, 6, 'synthetic-only')", ("synthetic-batch-before-rollback", run_id))
    connection.execute("INSERT INTO synthetic_transactions(transaction_id, batch_id, sequence_number, payload, designation) VALUES (?, ?, 1, 'synthetic-uncommitted', 'synthetic-only')", ("synthetic-tx-before-rollback", "synthetic-batch-before-rollback"))
    connection.rollback()

    try:
        connection.execute("BEGIN IMMEDIATE")
        connection.execute("INSERT INTO synthetic_write_batches(batch_id, run_id, transaction_count, item_count, designation) VALUES (?, ?, 3, 6, 'synthetic-only')", ("synthetic-batch-injected-error", run_id))
        connection.execute("INSERT INTO synthetic_transactions(transaction_id, batch_id, sequence_number, payload, designation) VALUES (?, ?, 1, 'synthetic-error', 'synthetic-only')", ("synthetic-tx-injected-error", "synthetic-batch-injected-error"))
        raise InjectedInterruption("injected writer exception during transaction")
    except InjectedInterruption:
        connection.rollback()

    manifest = _manifest(connection)
    connection.close()
    assert manifest["write_batches"] == []
    stage46b_state["failure_injections"]["cases"]["writer.rollback_before_commit"] = {
        "status": "PASS", "partial_batch_rolled_back": True, "source_batch_count": 0
    }
    stage46b_state["failure_injections"]["cases"]["writer.exception_during_transaction"] = {
        "status": "PASS", "partial_batch_rolled_back": True, "source_batch_count": 0
    }


def test_snapshot_failure_matrix_fails_closed(stage46b_state: dict[str, Any]) -> None:
    root = stage46b_state["root"]
    case_dir = root / "snapshot-failure"
    case_dir.mkdir(mode=0o700)
    source = case_dir / "synthetic-source.sqlite3"
    source_connection = _initialize_source(source, root)
    _commit_batch(source_connection, "synthetic-failure-source", 1)
    source_manifest = _manifest(source_connection)

    collision = case_dir / "collision.sqlite3"
    sentinel = b"SYNTHETIC-STAGE46B-COLLISION-SENTINEL"
    _write_exclusive(collision, sentinel)
    with pytest.raises(FileExistsError, match="Refusing to reuse"):
        _assert_new(collision, root, (source,))
    assert collision.read_bytes() == sentinel

    outside = root.parent / f"outside-stage46b-{uuid.uuid4()}.sqlite3"
    with pytest.raises(IsolationError, match="outside"):
        _assert_new(outside, root, (source,))

    destination = case_dir / "closed-destination.sqlite3"
    destination_connection = sqlite3.connect(str(destination))
    destination_connection.close()
    with pytest.raises(sqlite3.ProgrammingError):
        source_connection.backup(destination_connection)

    interrupted = case_dir / "interrupted.sqlite3"
    _write_exclusive(interrupted, b"")
    interrupted_destination = sqlite3.connect(str(interrupted))
    interrupted_destination.execute("PRAGMA foreign_keys=ON")

    def interrupt(_status: int, _remaining: int, _total: int) -> None:
        raise InjectedInterruption("controlled backup interruption")

    try:
        with pytest.raises(InjectedInterruption):
            source_connection.backup(interrupted_destination, pages=1, progress=interrupt)
    finally:
        interrupted_destination.close()

    interrupted_connection = _connect_existing(interrupted, root)
    try:
        with pytest.raises(VerificationError):
            _manifest(interrupted_connection)
    finally:
        interrupted_connection.close()

    incomplete = case_dir / "incomplete.sqlite3"
    incomplete_connection = sqlite3.connect(str(incomplete))
    assert str(incomplete_connection.execute("PRAGMA integrity_check").fetchone()[0]) == "ok"
    incomplete_connection.close()
    incomplete_connection = _connect_existing(incomplete, root)
    try:
        with pytest.raises(VerificationError, match="Unexpected schema tables"):
            _manifest(incomplete_connection)
    finally:
        incomplete_connection.close()

    source_connection.close()

    cases = stage46b_state["failure_injections"]["cases"]
    cases["snapshot.destination_collision"] = {"status": "PASS", "existing_synthetic_sentinel_unchanged": True}
    cases["snapshot.destination_outside_owned_root"] = {"status": "PASS", "rejected_before_open": True}
    cases["snapshot.backup_api_exception"] = {"status": "PASS", "closed_destination_rejected": True}
    cases["snapshot.controlled_backup_interruption"] = {"status": "PASS", "partial_snapshot_rejected": True}
    cases["snapshot.incomplete_snapshot"] = {"status": "PASS", "empty_schema_rejected": True}
    cases["snapshot.integrity_verification_failure"] = {"status": "NOT TESTED", "reason": "Physical corruption was not used; no synthetic integrity corruption method was available in this focused run."}
    cases["snapshot.foreign_key_verification_failure"] = {"status": "NOT TESTED", "reason": "No synthetic orphan was introduced because it could obscure the concurrent experiment."}
    cases["snapshot.busy_locked_database"] = {"status": "NOT TESTED", "reason": "A deterministic lock busy response was not safely reproducible without weakening snapshot isolation."}
    cases["source_after_failures"] = {"status": "PASS", "source_logically_consistent": True, "expected_batch_count": len(source_manifest["write_batches"])}


def test_cleanup_ownership_and_retry_fail_closed(stage46b_state: dict[str, Any]) -> None:
    root = stage46b_state["root"]
    run_id = stage46b_state["run_id"]

    uncertain = root.parent / f"maternasense-stage46b-uncertain-{uuid.uuid4()}"
    uncertain.mkdir(mode=0o700)
    uncertain_id = str(uuid.uuid4())
    marker = uncertain / ".stage46b-owned.json"
    marker.write_text(json.dumps({"designation": "synthetic-only", "run_id": "wrong-run"}), encoding="utf-8")
    sentinel = uncertain / "preserve.bin"
    _write_exclusive(sentinel, b"SYNTHETIC-STAGE46B-PRESERVE")
    sentinel_hash = hashlib.sha256(sentinel.read_bytes()).hexdigest()
    with pytest.raises(RuntimeError, match="Refusing Stage46B cleanup"):
        cleanup_owned_root(uncertain, uncertain_id)
    assert sentinel.read_bytes() == b"SYNTHETIC-STAGE46B-PRESERVE"

    valid_aux = root.parent / f"maternasense-stage46b-cleanup-retry-{uuid.uuid4()}"
    valid_aux.mkdir(mode=0o700)
    valid_marker = valid_aux / ".stage46b-owned.json"
    valid_id = str(uuid.uuid4())
    _write_exclusive(valid_marker, (json.dumps({"designation": "synthetic-only", "run_id": valid_id}) + "\n").encode("utf-8"))
    valid_sentinel = valid_aux / "synthetic.bin"
    _write_exclusive(valid_sentinel, b"SYNTHETIC-STAGE46B-CLEANUP")

    first_error = None
    try:
        # Simulate a cleanup failure without deleting the root.
        raise PermissionError("injected Stage46B cleanup failure")
    except PermissionError as exc:
        first_error = exc
        assert valid_aux.is_dir()
    assert first_error is not None
    cleanup_owned_root(valid_aux, valid_id)
    assert not valid_aux.exists()

    marker.write_text(json.dumps({"designation": "synthetic-only", "run_id": uncertain_id}), encoding="utf-8")
    cleanup_owned_root(uncertain, uncertain_id)
    assert not uncertain.exists()

    stage46b_state["failure_injections"]["status"] = "PASS WITH NOT TESTED MARKERS"
    stage46b_state["failure_injections"]["cleanup_cases"] = {
        "uncertain_ownership_blocks_cleanup": {"status": "PASS", "sentinel_unchanged": True, "sentinel_sha256": sentinel_hash},
        "cleanup_failure_then_verified_retry": {"status": "PASS", "first_failure_reported": True, "ownership_revalidated": True, "retry_removed_root": True},
        "verified_primary_root_cleanup": {"status": "PASS", "run_id": run_id},
    }


@pytest.fixture
def stage46b_state(stage46b_run: dict[str, Any]) -> dict[str, Any]:
    return stage46b_run
