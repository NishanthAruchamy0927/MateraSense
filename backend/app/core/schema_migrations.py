"""Additive, idempotent schema upgrades for existing application databases.

No tables or columns are dropped or renamed. Receipt links are backfilled only when an existing
successful observation receipt identifies an observation that is still present.
"""
from __future__ import annotations

import json
from typing import Dict, List

from sqlalchemy import inspect, text
from sqlalchemy.engine import Engine

AUDIT_V2_COLUMNS: Dict[str, str] = {
    "operation_id": "VARCHAR(64)",
    "source": "VARCHAR(24)",
    "actor_identity": "VARCHAR(24)",
    "before_values": "JSON",
    "after_values": "JSON",
    "schema_version": "INTEGER",
}


ADDITIVE_COLUMNS: Dict[str, Dict[str, str]] = {
    "audit_log": AUDIT_V2_COLUMNS,
    "alerts": {"config_version": "INTEGER", "rule_metadata": "JSON"},
    "observations": {"config_version": "INTEGER"},
    "handovers": {
        "confirmed_snapshot": "JSON",
        "received_by": "VARCHAR(64)",
        "received_at": "DATETIME",
    },
    "sync_receipts": {
        "payload_version": "INTEGER",
        "payload_hash": "VARCHAR(64)",
        "received_at": "DATETIME",
        "observation_id": "VARCHAR(36) REFERENCES observations(id) ON DELETE RESTRICT",
    },
}


def upgrade_schema(engine: Engine) -> Dict[str, List[str]]:
    """Add any missing additive columns. Returns {table: [columns added]} (empty dict if already current)."""
    insp = inspect(engine)
    tables = set(insp.get_table_names())
    added: Dict[str, List[str]] = {}
    with engine.begin() as conn:
        for table, cols in ADDITIVE_COLUMNS.items():
            if table not in tables:
                continue
            existing = {c["name"] for c in insp.get_columns(table)}
            for name, ddl in cols.items():
                if name not in existing:
                    conn.execute(text(f"ALTER TABLE {table} ADD COLUMN {name} {ddl}"))
                    added.setdefault(table, []).append(name)
        if "audit_log" in tables:
            conn.execute(text("CREATE INDEX IF NOT EXISTS ix_audit_log_operation_id ON audit_log (operation_id)"))
        if "sync_receipts" in tables:
            conn.execute(text("CREATE INDEX IF NOT EXISTS ix_sync_receipts_payload_hash ON sync_receipts (payload_hash)"))
            conn.execute(text("CREATE INDEX IF NOT EXISTS ix_sync_receipts_observation_id ON sync_receipts (observation_id)"))
            # The result JSON was the only association available before this additive column.
            rows = conn.execute(text(
                "SELECT client_op_id, result FROM sync_receipts "
                "WHERE op_type = 'observation.create' AND status = 'applied' "
                "AND observation_id IS NULL"
            )).fetchall()
            for client_op_id, raw_result in rows:
                try:
                    result = json.loads(raw_result) if isinstance(raw_result, str) else raw_result
                except (TypeError, ValueError):
                    continue
                observation_id = result.get("observation_id") if isinstance(result, dict) else None
                if observation_id and conn.execute(
                    text("SELECT 1 FROM observations WHERE id = :observation_id"),
                    {"observation_id": observation_id},
                ).first():
                    conn.execute(
                        text(
                            "UPDATE sync_receipts SET observation_id = :observation_id "
                            "WHERE client_op_id = :client_op_id AND observation_id IS NULL"
                        ),
                        {"observation_id": observation_id, "client_op_id": client_op_id},
                    )
            conn.execute(text("""
                CREATE TRIGGER IF NOT EXISTS trg_sync_receipt_observation_link_insert
                BEFORE INSERT ON sync_receipts
                WHEN NEW.op_type = 'observation.create' AND NEW.status = 'applied'
                     AND (NEW.observation_id IS NULL OR NOT EXISTS (
                         SELECT 1 FROM observations WHERE id = NEW.observation_id
                     ))
                BEGIN
                    SELECT RAISE(ABORT, 'applied observation receipt requires its observation');
                END
            """))
            conn.execute(text("""
                CREATE TRIGGER IF NOT EXISTS trg_sync_receipt_observation_link_update
                BEFORE UPDATE OF op_type, status, observation_id ON sync_receipts
                WHEN NEW.op_type = 'observation.create' AND NEW.status = 'applied'
                     AND (NEW.observation_id IS NULL OR NOT EXISTS (
                         SELECT 1 FROM observations WHERE id = NEW.observation_id
                     ))
                BEGIN
                    SELECT RAISE(ABORT, 'applied observation receipt requires its observation');
                END
            """))
            conn.execute(text("""
                CREATE TRIGGER IF NOT EXISTS trg_sync_receipt_correction_link_insert
                BEFORE INSERT ON sync_receipts
                WHEN NEW.op_type = 'observation.correct' AND NEW.status = 'applied'
                     AND (NEW.observation_id IS NULL OR NOT EXISTS (
                         SELECT 1 FROM observations WHERE id = NEW.observation_id
                     ))
                BEGIN
                    SELECT RAISE(ABORT, 'applied correction receipt requires its correction observation');
                END
            """))
            conn.execute(text("""
                CREATE TRIGGER IF NOT EXISTS trg_sync_receipt_correction_link_update
                BEFORE UPDATE OF op_type, status, observation_id ON sync_receipts
                WHEN NEW.op_type = 'observation.correct' AND NEW.status = 'applied'
                     AND (NEW.observation_id IS NULL OR NOT EXISTS (
                         SELECT 1 FROM observations WHERE id = NEW.observation_id
                     ))
                BEGIN
                    SELECT RAISE(ABORT, 'applied correction receipt requires its correction observation');
                END
            """))
    return added


def upgrade_audit_schema(engine: Engine) -> List[str]:
    """Audit-only view of ``upgrade_schema`` (kept for callers/tests that only care about audit_log)."""
    return upgrade_schema(engine).get("audit_log", [])
