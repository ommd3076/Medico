"""Patient EHR CRUD, allergies, conditions, vitals, and clinical notes routes."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, Query

from app.audit import record_audit_event, utc_now_iso
from app.database import Database
from app.deps import get_current_user, get_db, require_roles
from app.errors import NotFoundError
from app.schemas.patients import (
    AllergyCreate,
    ClinicalNoteCreate,
    ConditionCreate,
    PatientCreate,
    PatientUpdate,
    VitalCreate,
)

router = APIRouter(prefix="/api/patients", tags=["patients"])


def _fetch_patient_or_404(conn, patient_id: str) -> dict:
    row = conn.execute(
        """
        SELECT p.*, u.full_name AS primary_physician_name
        FROM patients p
        LEFT JOIN users u ON u.id = p.primary_physician_id
        WHERE p.id = ?
        """,
        (patient_id,),
    ).fetchone()
    if not row:
        raise NotFoundError(f"Patient '{patient_id}' not found.")
    return dict(row)


@router.get("")
def list_patients(
    q: str = Query(default="", max_length=120),
    status: str = Query(default="", max_length=24),
    db: Database = Depends(get_db),
    _user: dict = Depends(get_current_user),
) -> list[dict]:
    clauses = ["1=1"]
    params: list[object] = []
    if q.strip():
        like = f"%{q.strip()}%"
        clauses.append("(p.full_name LIKE ? OR p.mrn LIKE ? OR p.email LIKE ?)")
        params.extend([like, like, like])
    if status.strip():
        clauses.append("p.status = ?")
        params.append(status.strip())
    sql = f"""
        SELECT p.*, u.full_name AS primary_physician_name,
               (SELECT COUNT(*) FROM allergies a WHERE a.patient_id = p.id) AS allergy_count,
               (SELECT COUNT(*) FROM prescriptions rx WHERE rx.patient_id = p.id AND rx.status = 'active') AS active_rx_count
        FROM patients p
        LEFT JOIN users u ON u.id = p.primary_physician_id
        WHERE {' AND '.join(clauses)}
        ORDER BY p.updated_at DESC
    """
    with db.session() as conn:
        rows = conn.execute(sql, params).fetchall()
    return [dict(r) for r in rows]


@router.post("", status_code=201)
def create_patient(
    payload: PatientCreate,
    db: Database = Depends(get_db),
    user: dict = Depends(require_roles("admin", "doctor", "nurse")),
) -> dict:
    patient_id = f"pat_{uuid.uuid4().hex[:10]}"
    now = utc_now_iso()
    mrn = f"MED-{uuid.uuid4().int % 9000 + 1000}"
    with db.session() as conn:
        conn.execute(
            """
            INSERT INTO patients (
                id, mrn, full_name, date_of_birth, sex, blood_type, phone,
                email, emergency_contact, primary_physician_id, status, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'active', ?, ?)
            """,
            (
                patient_id,
                mrn,
                payload.full_name.strip(),
                payload.date_of_birth,
                payload.sex,
                payload.blood_type.strip(),
                payload.phone.strip(),
                payload.email.strip(),
                payload.emergency_contact.strip(),
                payload.primary_physician_id,
                now,
                now,
            ),
        )
        record_audit_event(
            conn,
            actor=user,
            action="patient.create",
            entity_type="patient",
            entity_id=patient_id,
            details={"mrn": mrn},
        )
        return _fetch_patient_or_404(conn, patient_id)


@router.get("/{patient_id}")
def get_patient_chart(
    patient_id: str,
    db: Database = Depends(get_db),
    _user: dict = Depends(get_current_user),
) -> dict:
    with db.session() as conn:
        patient = _fetch_patient_or_404(conn, patient_id)
        allergies = [
            dict(r)
            for r in conn.execute(
                "SELECT * FROM allergies WHERE patient_id = ? ORDER BY recorded_at DESC",
                (patient_id,),
            )
        ]
        conditions = [
            dict(r)
            for r in conn.execute(
                "SELECT * FROM conditions WHERE patient_id = ? ORDER BY diagnosed_at DESC",
                (patient_id,),
            )
        ]
        vitals = [
            dict(r)
            for r in conn.execute(
                "SELECT * FROM vitals WHERE patient_id = ? ORDER BY recorded_at ASC",
                (patient_id,),
            )
        ]
        notes = [
            dict(r)
            for r in conn.execute(
                """
                SELECT n.*, u.full_name AS author_name
                FROM clinical_notes n
                LEFT JOIN users u ON u.id = n.author_id
                WHERE n.patient_id = ?
                ORDER BY n.created_at DESC
                """,
                (patient_id,),
            )
        ]
        prescriptions = [
            dict(r)
            for r in conn.execute(
                """
                SELECT rx.*, u.full_name AS prescriber_name
                FROM prescriptions rx
                LEFT JOIN users u ON u.id = rx.prescriber_id
                WHERE rx.patient_id = ?
                ORDER BY rx.prescribed_at DESC
                """,
                (patient_id,),
            )
        ]
        appointments = [
            dict(r)
            for r in conn.execute(
                """
                SELECT a.*, u.full_name AS provider_name
                FROM appointments a
                LEFT JOIN users u ON u.id = a.provider_id
                WHERE a.patient_id = ?
                ORDER BY a.scheduled_start DESC
                """,
                (patient_id,),
            )
        ]
    patient["allergies"] = allergies
    patient["conditions"] = conditions
    patient["vitals"] = vitals
    patient["notes"] = notes
    patient["prescriptions"] = prescriptions
    patient["appointments"] = appointments
    return patient


@router.patch("/{patient_id}")
def update_patient(
    patient_id: str,
    payload: PatientUpdate,
    db: Database = Depends(get_db),
    user: dict = Depends(require_roles("admin", "doctor", "nurse")),
) -> dict:
    updates = {k: v for k, v in payload.model_dump(exclude_unset=True).items()}
    with db.session() as conn:
        _fetch_patient_or_404(conn, patient_id)
        if updates:
            updates["updated_at"] = utc_now_iso()
            assignments = ", ".join(f"{col} = ?" for col in updates)
            conn.execute(
                f"UPDATE patients SET {assignments} WHERE id = ?",
                [*updates.values(), patient_id],
            )
            record_audit_event(
                conn,
                actor=user,
                action="patient.update",
                entity_type="patient",
                entity_id=patient_id,
                details={"fields": sorted(k for k in updates if k != "updated_at")},
            )
        return _fetch_patient_or_404(conn, patient_id)


@router.post("/{patient_id}/allergies", status_code=201)
def add_allergy(
    patient_id: str,
    payload: AllergyCreate,
    db: Database = Depends(get_db),
    user: dict = Depends(require_roles("admin", "doctor", "nurse")),
) -> dict:
    aid = f"alg_{uuid.uuid4().hex[:10]}"
    now = utc_now_iso()
    with db.session() as conn:
        _fetch_patient_or_404(conn, patient_id)
        conn.execute(
            "INSERT INTO allergies (id, patient_id, substance, reaction, severity, recorded_at) VALUES (?, ?, ?, ?, ?, ?)",
            (aid, patient_id, payload.substance.strip(), payload.reaction.strip(), payload.severity, now),
        )
        record_audit_event(
            conn,
            actor=user,
            action="patient.allergy_add",
            entity_type="allergy",
            entity_id=aid,
            details={"patient_id": patient_id, "substance": payload.substance},
        )
        return dict(conn.execute("SELECT * FROM allergies WHERE id = ?", (aid,)).fetchone())


@router.post("/{patient_id}/conditions", status_code=201)
def add_condition(
    patient_id: str,
    payload: ConditionCreate,
    db: Database = Depends(get_db),
    user: dict = Depends(require_roles("admin", "doctor")),
) -> dict:
    cid = f"cnd_{uuid.uuid4().hex[:10]}"
    now = utc_now_iso()
    with db.session() as conn:
        _fetch_patient_or_404(conn, patient_id)
        conn.execute(
            "INSERT INTO conditions (id, patient_id, name, icd_code, status, diagnosed_at) VALUES (?, ?, ?, ?, ?, ?)",
            (cid, patient_id, payload.name.strip(), payload.icd_code.strip(), payload.status, now),
        )
        record_audit_event(
            conn,
            actor=user,
            action="patient.condition_add",
            entity_type="condition",
            entity_id=cid,
            details={"patient_id": patient_id, "name": payload.name},
        )
        return dict(conn.execute("SELECT * FROM conditions WHERE id = ?", (cid,)).fetchone())


@router.post("/{patient_id}/vitals", status_code=201)
def record_vitals(
    patient_id: str,
    payload: VitalCreate,
    db: Database = Depends(get_db),
    user: dict = Depends(require_roles("admin", "doctor", "nurse")),
) -> dict:
    vid = f"vit_{uuid.uuid4().hex[:10]}"
    now = utc_now_iso()
    with db.session() as conn:
        _fetch_patient_or_404(conn, patient_id)
        conn.execute(
            """
            INSERT INTO vitals (
                id, patient_id, heart_rate_bpm, systolic_bp, diastolic_bp,
                temperature_c, spo2_pct, respiratory_rate, recorded_by, recorded_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                vid,
                patient_id,
                payload.heart_rate_bpm,
                payload.systolic_bp,
                payload.diastolic_bp,
                payload.temperature_c,
                payload.spo2_pct,
                payload.respiratory_rate,
                user["id"],
                now,
            ),
        )
        conn.execute("UPDATE patients SET updated_at = ? WHERE id = ?", (now, patient_id))
        record_audit_event(
            conn,
            actor=user,
            action="patient.vitals_record",
            entity_type="vitals",
            entity_id=vid,
            details={"patient_id": patient_id, "spo2": payload.spo2_pct},
        )
        return dict(conn.execute("SELECT * FROM vitals WHERE id = ?", (vid,)).fetchone())


@router.post("/{patient_id}/notes", status_code=201)
def add_clinical_note(
    patient_id: str,
    payload: ClinicalNoteCreate,
    db: Database = Depends(get_db),
    user: dict = Depends(require_roles("admin", "doctor", "nurse")),
) -> dict:
    nid = f"note_{uuid.uuid4().hex[:10]}"
    now = utc_now_iso()
    with db.session() as conn:
        _fetch_patient_or_404(conn, patient_id)
        conn.execute(
            """
            INSERT INTO clinical_notes (id, patient_id, author_id, note_type, summary, content, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (nid, patient_id, user["id"], payload.note_type, payload.summary.strip(), payload.content.strip(), now),
        )
        record_audit_event(
            conn,
            actor=user,
            action="patient.note_add",
            entity_type="clinical_note",
            entity_id=nid,
            details={"patient_id": patient_id, "type": payload.note_type},
        )
        row = conn.execute(
            """
            SELECT n.*, u.full_name AS author_name
            FROM clinical_notes n LEFT JOIN users u ON u.id = n.author_id
            WHERE n.id = ?
            """,
            (nid,),
        ).fetchone()
        return dict(row)
