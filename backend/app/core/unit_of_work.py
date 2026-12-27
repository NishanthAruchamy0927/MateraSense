"""Single-transaction scope for clinical mutations and their audit records.

Inside ``with atomic(db):`` every service-level ``commit_or_flush(db)`` only flushes; one real COMMIT
happens when the outermost scope exits cleanly, and any exception (including an audit-write failure)
rolls the WHOLE scope back. Outside a scope ``commit_or_flush`` commits immediately, so existing
callers that do not use ``atomic`` keep their previous behaviour.

This is a single-database ACID transaction (SQLite). It is NOT a distributed transaction: the
browser's IndexedDB queue and the server are coordinated only by idempotent receipts (see sync_service).
"""
from __future__ import annotations

from contextlib import contextmanager
from typing import Iterator

from sqlalchemy.orm import Session

_DEPTH_KEY = "uow_depth"


def in_atomic(db: Session) -> bool:
    return db.info.get(_DEPTH_KEY, 0) > 0


def commit_or_flush(db: Session) -> None:
    if in_atomic(db):
        db.flush()
    else:
        db.commit()


@contextmanager
def atomic(db: Session) -> Iterator[Session]:
    depth = db.info.get(_DEPTH_KEY, 0)
    db.info[_DEPTH_KEY] = depth + 1
    try:
        yield db
        if depth == 0:
            db.info[_DEPTH_KEY] = 0  # allow the final commit to be a real commit
            db.commit()
    except BaseException:
        db.info[_DEPTH_KEY] = depth
        if depth == 0:
            db.rollback()
        raise
    finally:
        db.info[_DEPTH_KEY] = depth
