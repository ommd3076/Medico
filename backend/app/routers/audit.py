"""Tamper-evident audit log viewer and hash-chain verification routes."""

from __future__ import annotations

import json

from fastapi import APIRouter, Depends, Query

from app.audit import verify_audit_chain
from app.database import Database
from app.deps import get_db, require_roles

router = APIRouter(prefix="/api/audit", tags=["audit"])


@router.get("")
def list_audit_events(
    action: str = Query(default="", max_length=64),
    limit: int = Query(default=100, ge=1, le=500),
    db: Database = Depends(get_db),
    _user: dict = Depends(require_roles("admin", "doctor")),
) -> list[dict]:
    where = "WHERE action LIKE ?" if action.strip() else ""
    params: list[object] = [f"%{action.strip()}%"] if action.strip() else []
    params.append(limit)
    sql = f"SELECT * FROM audit_logs {where} ORDER BY seq DESC LIMIT ?"
    with db.session() as conn:
        rows = conn.execute(sql, params).fetchall()
    result = []
    for row in rows:
        item = dict(row)
        item["details"] = json.loads(item.pop("details_json", "{}"))
        result.append(item)
    return result


@router.get("/verify")
def verify_integrity(
    db: Database = Depends(get_db),
    _user: dict = Depends(require_roles("admin", "doctor")),
) -> dict:
    with db.session() as conn:
        return verify_audit_chain(conn)
