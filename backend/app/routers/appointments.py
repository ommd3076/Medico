"""Appointment scheduling routes with conflict detection and state transitions."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, Query

from app.audit import record_audit_event, utc_now_iso
from app.database import Database
from app.deps import get_current_user, get_db, require_roles
from app.errors import ConflictError, NotFoundError, ValidationDomainError
from app.schemas.appointments import AppointmentCreate, AppointmentUpdate
from app.services.scheduling import can_transition_status, intervals_overlap

router = APIRouter(prefix="/api/appointments", tags=["appointments"])


def _fetch_enriched(conn, apt_id: str) -> dict:
    row = conn.execute(
        """
        SELECT a.*, p.full_name AS patient_name, p.mrn AS patient_mrn,
               u.full_name AS provider_name
        FROM appointments a
        JOIN patients p ON p.id = a.patient_id
        JOIN users u ON u.id = a.provider_id
        WHERE a.id = ?
        """,
        (apt_id,),
    ).fetchone()
    if not row:
        raise NotFoundError(f"Appointment '{apt_id}' not found.")
    return dict(row)


def _check_provider_conflict(
    conn,
    provider_id: str,
    scheduled_start: str,
    duration_minutes: int,
    exclude_id: str | None = None,
) -> None:
    rows = conn.execute(
        """
        SELECT id, scheduled_start, duration_minutes, room
        FROM appointments
        WHERE provider_id = ? AND status != 'cancelled'
        """,
        (provider_id,),
    ).fetchall()
    for row in rows:
        if exclude_id and row["id"] == exclude_id:
            continue
        if intervals_overlap(
            scheduled_start,
            duration_minutes,
            row["scheduled_start"],
            int(row["duration_minutes"]),
        ):
            raise ConflictError(
                "Provider already has an overlapping appointment in this time window.",
                details={"conflicting_appointment_id": row["id"], "room": row["room"]},
            )


@router.get("")
def list_appointments(
    status: str = Query(default="", max_length=24),
    department: str = Query(default="", max_length=80),
    db: Database = Depends(get_db),
    _user: dict = Depends(get_current_user),
) -> list[dict]:
    clauses = ["1=1"]
    params: list[object] = []
    if status.strip():
        clauses.append("a.status = ?")
        params.append(status.strip())
    if department.strip():
        clauses.append("a.department = ?")
        params.append(department.strip())
    sql = f"""
        SELECT a.*, p.full_name AS patient_name, p.mrn AS patient_mrn,
               u.full_name AS provider_name
        FROM appointments a
        JOIN patients p ON p.id = a.patient_id
        JOIN users u ON u.id = a.provider_id
        WHERE {' AND '.join(clauses)}
        ORDER BY a.scheduled_start ASC
    """
    with db.session() as conn:
        return [dict(r) for r in conn.execute(sql, params).fetchall()]


@router.post("", status_code=201)
def create_appointment(
    payload: AppointmentCreate,
    db: Database = Depends(get_db),
    user: dict = Depends(require_roles("admin", "doctor", "nurse")),
) -> dict:
    apt_id = f"apt_{uuid.uuid4().hex[:10]}"
    now = utc_now_iso()
    with db.session() as conn:
        if not conn.execute("SELECT id FROM patients WHERE id = ?", (payload.patient_id,)).fetchone():
            raise NotFoundError("Selected patient does not exist.")
        if not conn.execute("SELECT id FROM users WHERE id = ?", (payload.provider_id,)).fetchone():
            raise NotFoundError("Selected provider does not exist.")
        try:
            _check_provider_conflict(
                conn, payload.provider_id, payload.scheduled_start, payload.duration_minutes
            )
        except ValueError as exc:
            raise ValidationDomainError(f"Invalid scheduled_start timestamp: {exc}") from exc

        conn.execute(
            """
            INSERT INTO appointments (
                id, patient_id, provider_id, department, reason, scheduled_start,
                duration_minutes, room, status, notes, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'scheduled', ?, ?, ?)
            """,
            (
                apt_id,
                payload.patient_id,
                payload.provider_id,
                payload.department.strip(),
                payload.reason.strip(),
                payload.scheduled_start.strip(),
                payload.duration_minutes,
                payload.room.strip(),
                payload.notes.strip(),
                now,
                now,
            ),
        )
        record_audit_event(
            conn,
            actor=user,
            action="appointment.create",
            entity_type="appointment",
            entity_id=apt_id,
            details={"patient_id": payload.patient_id, "provider_id": payload.provider_id},
        )
        return _fetch_enriched(conn, apt_id)


@router.patch("/{appointment_id}")
def update_appointment(
    appointment_id: str,
    payload: AppointmentUpdate,
    db: Database = Depends(get_db),
    user: dict = Depends(require_roles("admin", "doctor", "nurse")),
) -> dict:
    updates = payload.model_dump(exclude_unset=True)
    with db.session() as conn:
        existing = conn.execute(
            "SELECT * FROM appointments WHERE id = ?", (appointment_id,)
        ).fetchone()
        if not existing:
            raise NotFoundError(f"Appointment '{appointment_id}' not found.")

        if "status" in updates and updates["status"] is None:
            raise ValidationDomainError("Appointment status cannot be null.")
        if "scheduled_start" in updates and updates["scheduled_start"] is None:
            raise ValidationDomainError("scheduled_start cannot be null.")
        if "duration_minutes" in updates and updates["duration_minutes"] is None:
            raise ValidationDomainError("duration_minutes cannot be null.")

        if "status" in updates and not can_transition_status(existing["status"], updates["status"]):
            raise ConflictError(
                f"Cannot transition appointment from '{existing['status']}' to '{updates['status']}'."
            )

        if "scheduled_start" in updates:
            updates["scheduled_start"] = updates["scheduled_start"].strip()

        new_status = updates.get("status", existing["status"])
        new_start = updates.get("scheduled_start", existing["scheduled_start"])
        new_dur = int(updates.get("duration_minutes", existing["duration_minutes"]))
        reactivating = existing["status"] == "cancelled" and new_status != "cancelled"
        slot_changed = "scheduled_start" in updates or "duration_minutes" in updates
        if new_status != "cancelled" and (reactivating or slot_changed):
            try:
                _check_provider_conflict(
                    conn, existing["provider_id"], new_start, new_dur, exclude_id=appointment_id
                )
            except ValueError as exc:
                raise ValidationDomainError(f"Invalid timestamp: {exc}") from exc

        if updates:
            updates["updated_at"] = utc_now_iso()
            assignments = ", ".join(f"{col} = ?" for col in updates)
            conn.execute(
                f"UPDATE appointments SET {assignments} WHERE id = ?",
                [*updates.values(), appointment_id],
            )
            record_audit_event(
                conn,
                actor=user,
                action="appointment.update",
                entity_type="appointment",
                entity_id=appointment_id,
                details={k: v for k, v in updates.items() if k != "updated_at"},
            )
        return _fetch_enriched(conn, appointment_id)
