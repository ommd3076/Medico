"""Tamper-evident hash-chained audit logging for clinical actions."""

from __future__ import annotations

import hashlib
import json
import sqlite3
import uuid
from datetime import datetime, timezone
from typing import Any

GENESIS_HASH = "0" * 64


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def _compute_entry_hash(
    prev_hash: str,
    entry_id: str,
    actor_email: str,
    action: str,
    entity_type: str,
    entity_id: str,
    details_json: str,
    created_at: str,
) -> str:
    material = "|".join(
        [
            prev_hash,
            entry_id,
            actor_email,
            action,
            entity_type,
            entity_id,
            details_json,
            created_at,
        ]
    )
    return hashlib.sha256(material.encode("utf-8")).hexdigest()


def record_audit_event(
    conn: sqlite3.Connection,
    *,
    actor: dict[str, Any] | None,
    action: str,
    entity_type: str,
    entity_id: str = "",
    details: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Append a hash-chained audit row inside the caller's transaction."""
    prev_row = conn.execute(
        "SELECT entry_hash FROM audit_logs ORDER BY seq DESC LIMIT 1"
    ).fetchone()
    prev_hash = str(prev_row["entry_hash"]) if prev_row else GENESIS_HASH
    entry_id = f"aud_{uuid.uuid4().hex[:12]}"
    actor_id = actor["id"] if actor else None
    actor_email = actor["email"] if actor else "system"
    actor_role = actor["role"] if actor else "system"
    created_at = utc_now_iso()
    details_json = json.dumps(details or {}, sort_keys=True, separators=(",", ":"))
    entry_hash = _compute_entry_hash(
        prev_hash,
        entry_id,
        actor_email,
        action,
        entity_type,
        entity_id,
        details_json,
        created_at,
    )
    conn.execute(
        """
        INSERT INTO audit_logs (
            id, actor_id, actor_email, actor_role, action,
            entity_type, entity_id, details_json, prev_hash, entry_hash, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            entry_id,
            actor_id,
            actor_email,
            actor_role,
            action,
            entity_type,
            entity_id,
            details_json,
            prev_hash,
            entry_hash,
            created_at,
        ),
    )
    return {
        "id": entry_id,
        "prev_hash": prev_hash,
        "entry_hash": entry_hash,
        "created_at": created_at,
    }


def verify_audit_chain(conn: sqlite3.Connection) -> dict[str, Any]:
    """Recompute every SHA-256 chain link and report the first broken record if any."""
    rows = conn.execute("SELECT * FROM audit_logs ORDER BY seq ASC").fetchall()
    expected_prev = GENESIS_HASH
    for row in rows:
        if row["prev_hash"] != expected_prev:
            return {
                "valid": False,
                "checked": int(row["seq"]) - 1,
                "total": len(rows),
                "broken_at_seq": int(row["seq"]),
                "broken_entry_id": row["id"],
                "reason": "prev_hash mismatch",
            }
        recomputed = _compute_entry_hash(
            row["prev_hash"],
            row["id"],
            row["actor_email"],
            row["action"],
            row["entity_type"],
            row["entity_id"],
            row["details_json"],
            row["created_at"],
        )
        if recomputed != row["entry_hash"]:
            return {
                "valid": False,
                "checked": int(row["seq"]) - 1,
                "total": len(rows),
                "broken_at_seq": int(row["seq"]),
                "broken_entry_id": row["id"],
                "reason": "entry_hash mismatch",
            }
        expected_prev = recomputed
    return {
        "valid": True,
        "checked": len(rows),
        "total": len(rows),
        "head_hash": expected_prev,
        "broken_at_seq": None,
        "broken_entry_id": None,
        "reason": None,
    }
