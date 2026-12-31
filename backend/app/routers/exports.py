"""Safe CSV export routes for patients, appointments, and audit logs."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from fastapi.responses import Response

from app.database import Database
from app.deps import get_current_user, get_db, require_roles
from app.services.exports import render_csv

router = APIRouter(prefix="/api/exports", tags=["exports"])


def _csv_response(filename: str, body: str) -> Response:
    return Response(
        content=body,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get("/patients.csv")
def export_patients(
    db: Database = Depends(get_db),
    _user: dict = Depends(get_current_user),
) -> Response:
    with db.session() as conn:
        rows = conn.execute(
            "SELECT mrn, full_name, date_of_birth, sex, blood_type, phone, email, status FROM patients ORDER BY mrn ASC"
        ).fetchall()
    body = render_csv(
        ["MRN", "Full Name", "DOB", "Sex", "Blood Type", "Phone", "Email", "Status"],
        [[r[k] for k in r.keys()] for r in rows],
    )
    return _csv_response("medico-patients.csv", body)


@router.get("/appointments.csv")
def export_appointments(
    db: Database = Depends(get_db),
    _user: dict = Depends(get_current_user),
) -> Response:
    with db.session() as conn:
        rows = conn.execute(
            """
            SELECT a.id, p.mrn, p.full_name, u.full_name, a.department, a.scheduled_start, a.duration_minutes, a.room, a.status
            FROM appointments a
            JOIN patients p ON p.id = a.patient_id
            JOIN users u ON u.id = a.provider_id
            ORDER BY a.scheduled_start ASC
            """
        ).fetchall()
    body = render_csv(
        ["ID", "MRN", "Patient", "Provider", "Department", "Start", "Duration (min)", "Room", "Status"],
        [list(r) for r in rows],
    )
    return _csv_response("medico-appointments.csv", body)


@router.get("/audit.csv")
def export_audit(
    db: Database = Depends(get_db),
    _user: dict = Depends(require_roles("admin", "doctor")),
) -> Response:
    with db.session() as conn:
        rows = conn.execute(
            "SELECT seq, id, actor_email, actor_role, action, entity_type, entity_id, entry_hash, created_at FROM audit_logs ORDER BY seq ASC"
        ).fetchall()
    body = render_csv(
        ["Seq", "Event ID", "Actor Email", "Role", "Action", "Entity Type", "Entity ID", "Hash", "Timestamp"],
        [list(r) for r in rows],
    )
    return _csv_response("medico-audit.csv", body)
