"""Prescription management routes with live interaction and allergy checks."""

from __future__ import annotations

import json
import uuid

from fastapi import APIRouter, Depends, Query

from app.audit import record_audit_event, utc_now_iso
from app.database import Database
from app.deps import get_current_user, get_db, require_roles
from app.errors import ConflictError, NotFoundError
from app.schemas.prescriptions import (
    InteractionCheckRequest,
    PrescriptionCreate,
    PrescriptionStatusUpdate,
)
from app.services.drug_interactions import check_prescription_safety

router = APIRouter(prefix="/api/prescriptions", tags=["prescriptions"])


def _serialize_rx(row) -> dict:
    item = dict(row)
    item["warnings"] = json.loads(item.pop("warnings_json", "[]"))
    return item


def _safety_for_patient(conn, patient_id: str, medication: str) -> list[dict[str, str]]:
    if not conn.execute("SELECT id FROM patients WHERE id = ?", (patient_id,)).fetchone():
        raise NotFoundError("Patient not found.")
    allergies = [
        dict(r)
        for r in conn.execute(
            "SELECT substance, reaction, severity FROM allergies WHERE patient_id = ?",
            (patient_id,),
        )
    ]
    active_meds = [
        str(r["medication"])
        for r in conn.execute(
            "SELECT medication FROM prescriptions WHERE patient_id = ? AND status = 'active'",
            (patient_id,),
        )
    ]
    return check_prescription_safety(medication, active_meds, allergies)


@router.get("")
def list_prescriptions(
    status: str = Query(default="", max_length=24),
    db: Database = Depends(get_db),
    _user: dict = Depends(get_current_user),
) -> list[dict]:
    where = "WHERE rx.status = ?" if status.strip() else ""
    params = [status.strip()] if status.strip() else []
    sql = f"""
        SELECT rx.*, p.full_name AS patient_name, p.mrn AS patient_mrn,
               u.full_name AS prescriber_name
        FROM prescriptions rx
        JOIN patients p ON p.id = rx.patient_id
        LEFT JOIN users u ON u.id = rx.prescriber_id
        {where}
        ORDER BY rx.prescribed_at DESC
    """
    with db.session() as conn:
        return [_serialize_rx(r) for r in conn.execute(sql, params).fetchall()]


@router.post("/check-interactions")
def preview_interactions(
    payload: InteractionCheckRequest,
    db: Database = Depends(get_db),
    _user: dict = Depends(get_current_user),
) -> dict:
    with db.session() as conn:
        warnings = _safety_for_patient(conn, payload.patient_id, payload.medication)
    return {"medication": payload.medication, "warnings": warnings, "has_warnings": bool(warnings)}


@router.post("", status_code=201)
def create_prescription(
    payload: PrescriptionCreate,
    db: Database = Depends(get_db),
    user: dict = Depends(require_roles("admin", "doctor")),
) -> dict:
    rx_id = f"rx_{uuid.uuid4().hex[:10]}"
    now = utc_now_iso()
    with db.session() as conn:
        warnings = _safety_for_patient(conn, payload.patient_id, payload.medication)
        conn.execute(
            """
            INSERT INTO prescriptions (
                id, patient_id, prescriber_id, medication, dosage, frequency, route,
                refills_remaining, status, warnings_json, instructions, prescribed_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'active', ?, ?, ?, ?)
            """,
            (
                rx_id,
                payload.patient_id,
                user["id"],
                payload.medication.strip(),
                payload.dosage.strip(),
                payload.frequency.strip(),
                payload.route.strip(),
                payload.refills_remaining,
                json.dumps(warnings),
                payload.instructions.strip(),
                now,
                now,
            ),
        )
        record_audit_event(
            conn,
            actor=user,
            action="prescription.create",
            entity_type="prescription",
            entity_id=rx_id,
            details={
                "patient_id": payload.patient_id,
                "medication": payload.medication,
                "warning_count": len(warnings),
            },
        )
        row = conn.execute(
            """
            SELECT rx.*, p.full_name AS patient_name, p.mrn AS patient_mrn,
                   u.full_name AS prescriber_name
            FROM prescriptions rx
            JOIN patients p ON p.id = rx.patient_id
            LEFT JOIN users u ON u.id = rx.prescriber_id
            WHERE rx.id = ?
            """,
            (rx_id,),
        ).fetchone()
        return _serialize_rx(row)


@router.post("/{rx_id}/refill")
def process_refill(
    rx_id: str,
    db: Database = Depends(get_db),
    user: dict = Depends(require_roles("admin", "doctor", "nurse")),
) -> dict:
    now = utc_now_iso()
    with db.session() as conn:
        row = conn.execute("SELECT * FROM prescriptions WHERE id = ?", (rx_id,)).fetchone()
        if not row:
            raise NotFoundError("Prescription not found.")
        if row["status"] != "active":
            raise ConflictError("Only active prescriptions can be refilled.")
        if int(row["refills_remaining"]) <= 0:
            raise ConflictError("No refills remaining for this prescription.")
        conn.execute(
            "UPDATE prescriptions SET refills_remaining = refills_remaining - 1, updated_at = ? WHERE id = ?",
            (now, rx_id),
        )
        record_audit_event(
            conn,
            actor=user,
            action="prescription.refill",
            entity_type="prescription",
            entity_id=rx_id,
        )
        updated = conn.execute(
            """
            SELECT rx.*, p.full_name AS patient_name, p.mrn AS patient_mrn,
                   u.full_name AS prescriber_name
            FROM prescriptions rx
            JOIN patients p ON p.id = rx.patient_id
            LEFT JOIN users u ON u.id = rx.prescriber_id
            WHERE rx.id = ?
            """,
            (rx_id,),
        ).fetchone()
        return _serialize_rx(updated)


@router.patch("/{rx_id}/status")
def update_prescription_status(
    rx_id: str,
    payload: PrescriptionStatusUpdate,
    db: Database = Depends(get_db),
    user: dict = Depends(require_roles("admin", "doctor")),
) -> dict:
    now = utc_now_iso()
    with db.session() as conn:
        if not conn.execute("SELECT id FROM prescriptions WHERE id = ?", (rx_id,)).fetchone():
            raise NotFoundError("Prescription not found.")
        conn.execute(
            "UPDATE prescriptions SET status = ?, updated_at = ? WHERE id = ?",
            (payload.status, now, rx_id),
        )
        record_audit_event(
            conn,
            actor=user,
            action="prescription.status_update",
            entity_type="prescription",
            entity_id=rx_id,
            details={"status": payload.status},
        )
        updated = conn.execute(
            """
            SELECT rx.*, p.full_name AS patient_name, p.mrn AS patient_mrn,
                   u.full_name AS prescriber_name
            FROM prescriptions rx
            JOIN patients p ON p.id = rx.patient_id
            LEFT JOIN users u ON u.id = rx.prescriber_id
            WHERE rx.id = ?
            """,
            (rx_id,),
        ).fetchone()
        return _serialize_rx(updated)
