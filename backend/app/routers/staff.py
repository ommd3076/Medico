"""Clinical staff directory and shift scheduling routes."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends

from app.audit import record_audit_event
from app.database import Database
from app.deps import get_current_user, get_db, require_roles
from app.errors import NotFoundError
from app.schemas.staff import ShiftCreate

router = APIRouter(prefix="/api/staff", tags=["staff"])


@router.get("")
def list_staff(
    db: Database = Depends(get_db),
    _user: dict = Depends(get_current_user),
) -> list[dict]:
    with db.session() as conn:
        staff_rows = conn.execute(
            """
            SELECT id, email, full_name, role, department, specialty, is_active, created_at
            FROM users
            WHERE role IN ('admin', 'doctor', 'nurse')
            ORDER BY role ASC, full_name ASC
            """
        ).fetchall()
        result: list[dict] = []
        for row in staff_rows:
            item = dict(row)
            item["is_active"] = bool(item["is_active"])
            item["shifts"] = [
                dict(s)
                for s in conn.execute(
                    "SELECT * FROM staff_schedules WHERE user_id = ? ORDER BY day_of_week ASC",
                    (item["id"],),
                )
            ]
            item["upcoming_appointments"] = int(
                conn.execute(
                    """
                    SELECT COUNT(*) AS c FROM appointments
                    WHERE provider_id = ? AND status IN ('scheduled', 'checked_in', 'in_progress')
                    """,
                    (item["id"],),
                ).fetchone()["c"]
            )
            result.append(item)
        return result


@router.post("/{user_id}/shifts", status_code=201)
def assign_shift(
    user_id: str,
    payload: ShiftCreate,
    db: Database = Depends(get_db),
    actor: dict = Depends(require_roles("admin")),
) -> dict:
    sid = f"sh_{uuid.uuid4().hex[:10]}"
    with db.session() as conn:
        if not conn.execute("SELECT id FROM users WHERE id = ?", (user_id,)).fetchone():
            raise NotFoundError("Staff member not found.")
        conn.execute(
            """
            INSERT INTO staff_schedules (id, user_id, day_of_week, shift_start, shift_end, clinic_room, max_slots)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                sid,
                user_id,
                payload.day_of_week,
                payload.shift_start,
                payload.shift_end,
                payload.clinic_room.strip(),
                payload.max_slots,
            ),
        )
        record_audit_event(
            conn,
            actor=actor,
            action="staff.shift_assign",
            entity_type="staff_schedule",
            entity_id=sid,
            details={"user_id": user_id, "day": payload.day_of_week},
        )
        return dict(conn.execute("SELECT * FROM staff_schedules WHERE id = ?", (sid,)).fetchone())
