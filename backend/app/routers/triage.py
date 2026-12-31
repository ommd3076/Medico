"""Symptom triage assessment and acuity queue routes."""

from __future__ import annotations

import json
import uuid

from fastapi import APIRouter, Depends, Query

from app.audit import record_audit_event, utc_now_iso
from app.database import Database
from app.deps import get_current_user, get_db, require_roles
from app.errors import NotFoundError
from app.schemas.triage import TriageAssessmentCreate, TriagePreviewRequest, TriageStatusUpdate
from app.services.triage_engine import evaluate_triage

router = APIRouter(prefix="/api/triage", tags=["triage"])


def _serialize_row(row) -> dict:
    item = dict(row)
    item["red_flags"] = json.loads(item.pop("red_flags_json", "[]"))
    item["rationale"] = json.loads(item.pop("rationale_json", "[]"))
    return item


@router.get("")
def list_triage_queue(
    include_resolved: bool = Query(default=False),
    db: Database = Depends(get_db),
    _user: dict = Depends(get_current_user),
) -> list[dict]:
    where = "" if include_resolved else "WHERE t.status != 'resolved'"
    sql = f"""
        SELECT t.*, p.full_name AS patient_name, p.mrn AS patient_mrn,
               u.full_name AS assessed_by_name
        FROM triage_records t
        JOIN patients p ON p.id = t.patient_id
        LEFT JOIN users u ON u.id = t.assessed_by
        {where}
        ORDER BY
            CASE t.status WHEN 'escalated' THEN 0 WHEN 'waiting' THEN 1 WHEN 'in_care' THEN 2 ELSE 3 END,
            t.acuity_level ASC,
            t.created_at ASC
    """
    with db.session() as conn:
        return [_serialize_row(r) for r in conn.execute(sql).fetchall()]


@router.post("/preview")
def preview_triage_score(
    payload: TriagePreviewRequest,
    _user: dict = Depends(get_current_user),
) -> dict:
    decision = evaluate_triage(**payload.model_dump())
    return {
        "acuity_level": decision.acuity_level,
        "priority_label": decision.priority_label,
        "recommended_wait_minutes": decision.recommended_wait_minutes,
        "rationale": decision.rationale,
    }


@router.post("", status_code=201)
def create_triage_assessment(
    payload: TriageAssessmentCreate,
    db: Database = Depends(get_db),
    user: dict = Depends(require_roles("admin", "doctor", "nurse")),
) -> dict:
    decision = evaluate_triage(
        heart_rate_bpm=payload.heart_rate_bpm,
        systolic_bp=payload.systolic_bp,
        diastolic_bp=payload.diastolic_bp,
        temperature_c=payload.temperature_c,
        spo2_pct=payload.spo2_pct,
        respiratory_rate=payload.respiratory_rate,
        pain_score=payload.pain_score,
        red_flags=payload.red_flags,
    )
    tid = f"trg_{uuid.uuid4().hex[:10]}"
    now = utc_now_iso()
    initial_status = "escalated" if decision.acuity_level == 1 else "waiting"
    with db.session() as conn:
        if not conn.execute("SELECT id FROM patients WHERE id = ?", (payload.patient_id,)).fetchone():
            raise NotFoundError("Patient not found.")
        conn.execute(
            """
            INSERT INTO triage_records (
                id, patient_id, assessed_by, chief_complaint, heart_rate_bpm,
                systolic_bp, diastolic_bp, temperature_c, spo2_pct, respiratory_rate,
                pain_score, red_flags_json, acuity_level, priority_label,
                rationale_json, recommended_wait_minutes, status, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                tid,
                payload.patient_id,
                user["id"],
                payload.chief_complaint.strip(),
                payload.heart_rate_bpm,
                payload.systolic_bp,
                payload.diastolic_bp,
                payload.temperature_c,
                payload.spo2_pct,
                payload.respiratory_rate,
                payload.pain_score,
                json.dumps(payload.red_flags),
                decision.acuity_level,
                decision.priority_label,
                json.dumps(decision.rationale),
                decision.recommended_wait_minutes,
                initial_status,
                now,
                now,
            ),
        )
        record_audit_event(
            conn,
            actor=user,
            action="triage.create",
            entity_type="triage_record",
            entity_id=tid,
            details={"patient_id": payload.patient_id, "acuity_level": decision.acuity_level},
        )
        row = conn.execute(
            """
            SELECT t.*, p.full_name AS patient_name, p.mrn AS patient_mrn,
                   u.full_name AS assessed_by_name
            FROM triage_records t
            JOIN patients p ON p.id = t.patient_id
            LEFT JOIN users u ON u.id = t.assessed_by
            WHERE t.id = ?
            """,
            (tid,),
        ).fetchone()
        return _serialize_row(row)


@router.patch("/{triage_id}/status")
def update_triage_status(
    triage_id: str,
    payload: TriageStatusUpdate,
    db: Database = Depends(get_db),
    user: dict = Depends(require_roles("admin", "doctor", "nurse")),
) -> dict:
    now = utc_now_iso()
    with db.session() as conn:
        if not conn.execute("SELECT id FROM triage_records WHERE id = ?", (triage_id,)).fetchone():
            raise NotFoundError("Triage record not found.")
        conn.execute(
            "UPDATE triage_records SET status = ?, updated_at = ? WHERE id = ?",
            (payload.status, now, triage_id),
        )
        record_audit_event(
            conn,
            actor=user,
            action="triage.status_update",
            entity_type="triage_record",
            entity_id=triage_id,
            details={"status": payload.status},
        )
        row = conn.execute(
            """
            SELECT t.*, p.full_name AS patient_name, p.mrn AS patient_mrn,
                   u.full_name AS assessed_by_name
            FROM triage_records t
            JOIN patients p ON p.id = t.patient_id
            LEFT JOIN users u ON u.id = t.assessed_by
            WHERE t.id = ?
            """,
            (triage_id,),
        ).fetchone()
        return _serialize_row(row)
