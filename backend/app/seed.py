"""Deterministic demo clinic seed data for local exploration and screenshots."""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timedelta, timezone

from app.audit import record_audit_event
from app.security import hash_password
from app.services.drug_interactions import check_prescription_safety
from app.services.triage_engine import evaluate_triage


def _ts(offset_hours: float) -> str:
    base = datetime.now(timezone.utc).replace(minute=0, second=0, microsecond=0)
    return (base + timedelta(hours=offset_hours)).isoformat()


def seed_database(conn: sqlite3.Connection) -> None:
    """Populate a fresh Medico database with realistic clinical records."""
    existing = conn.execute("SELECT COUNT(*) AS c FROM users").fetchone()["c"]
    if existing > 0:
        return

    demo_hash = hash_password("medico123")
    now = _ts(0)

    users = [
        ("usr_admin", "admin@medico.local", "Dr. Maya Nair", "admin", "Administration", "Clinical Director"),
        ("usr_doc_1", "dr.sharma@medico.local", "Dr. Arjun Sharma", "doctor", "Cardiology", "Interventional Cardiology"),
        ("usr_doc_2", "dr.patel@medico.local", "Dr. Kavya Patel", "doctor", "Emergency", "Emergency Medicine"),
        ("usr_doc_3", "dr.rao@medico.local", "Dr. Vikram Rao", "doctor", "General Medicine", "Internal Medicine"),
        ("usr_nurse_1", "nurse.meera@medico.local", "Meera Kulkarni", "nurse", "Emergency", "Triage Lead"),
        ("usr_patient_1", "patient@medico.local", "Rohan Verma", "patient", "General Medicine", ""),
    ]
    conn.executemany(
        """
        INSERT INTO users (id, email, full_name, role, department, specialty, password_hash, is_active, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, 1, ?)
        """,
        [(u[0], u[1], u[2], u[3], u[4], u[5], demo_hash, now) for u in users],
    )

    patients = [
        ("pat_1", "MED-2041", "Rohan Verma", "1986-04-14", "male", "O+", "+91-98450-11201", "patient@medico.local", "Ananya Verma (+91-98450-11202)", "usr_doc_1"),
        ("pat_2", "MED-2042", "Priya Menon", "1992-09-23", "female", "A+", "+91-98450-22310", "priya.m@example.org", "Dev Menon (+91-98450-22311)", "usr_doc_3"),
        ("pat_3", "MED-2043", "Siddharth Iyer", "1971-12-03", "male", "B-", "+91-98450-33420", "s.iyer@example.org", "Lakshmi Iyer (+91-98450-33421)", "usr_doc_1"),
        ("pat_4", "MED-2044", "Aisha Khan", "1998-06-18", "female", "AB+", "+91-98450-44530", "aisha.k@example.org", "Farhan Khan (+91-98450-44531)", "usr_doc_2"),
        ("pat_5", "MED-2045", "Karan Deshmukh", "1964-02-27", "male", "O-", "+91-98450-55640", "karan.d@example.org", "Sujata Deshmukh (+91-98450-55641)", "usr_doc_2"),
        ("pat_6", "MED-2046", "Neha Joshi", "1989-11-08", "female", "A-", "+91-98450-66750", "neha.j@example.org", "Ritesh Joshi (+91-98450-66751)", "usr_doc_3"),
    ]
    conn.executemany(
        """
        INSERT INTO patients (
            id, mrn, full_name, date_of_birth, sex, blood_type, phone, email,
            emergency_contact, primary_physician_id, status, created_at, updated_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'active', ?, ?)
        """,
        [(*p, now, now) for p in patients],
    )

    allergies = [
        ("alg_1", "pat_1", "Penicillin", "Urticaria and rash", "severe"),
        ("alg_2", "pat_3", "Sulfa drugs", "Mild skin eruption", "moderate"),
        ("alg_3", "pat_5", "Ibuprofen", "Bronchospasm", "severe"),
    ]
    conn.executemany(
        "INSERT INTO allergies (id, patient_id, substance, reaction, severity, recorded_at) VALUES (?, ?, ?, ?, ?, ?)",
        [(*a, now) for a in allergies],
    )

    conditions = [
        ("cnd_1", "pat_1", "Essential Hypertension", "I10", "chronic"),
        ("cnd_2", "pat_1", "Hyperlipidemia", "E78.5", "chronic"),
        ("cnd_3", "pat_2", "Seasonal Asthma", "J45.909", "active"),
        ("cnd_4", "pat_3", "Atrial Fibrillation", "I48.91", "chronic"),
        ("cnd_5", "pat_5", "Type 2 Diabetes Mellitus", "E11.9", "chronic"),
    ]
    conn.executemany(
        "INSERT INTO conditions (id, patient_id, name, icd_code, status, diagnosed_at) VALUES (?, ?, ?, ?, ?, ?)",
        [(*c, now) for c in conditions],
    )

    vitals_series = [
        ("vit_1a", "pat_1", 78, 134, 86, 36.7, 98, 15, _ts(-72)),
        ("vit_1b", "pat_1", 82, 138, 88, 36.8, 98, 16, _ts(-48)),
        ("vit_1c", "pat_1", 76, 131, 84, 36.6, 99, 15, _ts(-24)),
        ("vit_1d", "pat_1", 74, 128, 82, 36.7, 99, 14, _ts(-2)),
        ("vit_3a", "pat_3", 96, 146, 92, 36.9, 96, 18, _ts(-36)),
        ("vit_3b", "pat_3", 112, 152, 94, 37.0, 95, 20, _ts(-12)),
        ("vit_3c", "pat_3", 104, 142, 88, 36.8, 96, 18, _ts(-1)),
        ("vit_4a", "pat_4", 88, 118, 76, 38.6, 97, 20, _ts(-4)),
        ("vit_5a", "pat_5", 132, 92, 60, 37.1, 91, 26, _ts(-0.5)),
    ]
    conn.executemany(
        """
        INSERT INTO vitals (
            id, patient_id, heart_rate_bpm, systolic_bp, diastolic_bp,
            temperature_c, spo2_pct, respiratory_rate, recorded_by, recorded_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'usr_nurse_1', ?)
        """,
        vitals_series,
    )

    notes = [
        ("note_1", "pat_1", "usr_doc_1", "soap", "Blood pressure trending down", "Patient reports strong adherence to lisinopril 10 mg daily. Home readings averaging 126/80 mmHg. Continue low-sodium diet and review lipids in 8 weeks."),
        ("note_2", "pat_3", "usr_doc_1", "progress", "Anticoagulation monitoring", "INR checked at 2.4 (therapeutic window). Mild palpitations after exertion. Advised strict avoidance of NSAIDs and OTC aspirin."),
        ("note_3", "pat_4", "usr_doc_2", "triage", "Acute febrile presentation", "Fever since yesterday evening with dry cough and mild pleuritic discomfort. Rapid viral panel ordered."),
    ]
    conn.executemany(
        "INSERT INTO clinical_notes (id, patient_id, author_id, note_type, summary, content, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
        [(*n, _ts(-6)) for n in notes],
    )

    appointments = [
        ("apt_1", "pat_1", "usr_doc_1", "Cardiology", "Hypertension follow-up", _ts(1), 30, "Cardio 201", "checked_in", "Bring home BP log"),
        ("apt_2", "pat_2", "usr_doc_3", "General Medicine", "Asthma inhaler review", _ts(2), 30, "Med 104", "scheduled", "Annual spirometry check"),
        ("apt_3", "pat_3", "usr_doc_1", "Cardiology", "INR & rhythm evaluation", _ts(3), 45, "Cardio 201", "scheduled", "Review ECG strip"),
        ("apt_4", "pat_4", "usr_doc_2", "Emergency", "Febrile cough workup", _ts(-0.5), 30, "ED Bay 3", "in_progress", "Lab pending"),
        ("apt_5", "pat_6", "usr_doc_3", "General Medicine", "Preventive wellness exam", _ts(-3), 30, "Med 102", "completed", "Labs ordered"),
        ("apt_6", "pat_5", "usr_doc_2", "Emergency", "Shortness of breath reassessment", _ts(0.5), 30, "ED Bay 1", "checked_in", "Continuous SpO2"),
    ]
    conn.executemany(
        """
        INSERT INTO appointments (
            id, patient_id, provider_id, department, reason, scheduled_start,
            duration_minutes, room, status, notes, created_at, updated_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        [(*a, now, now) for a in appointments],
    )

    triage_inputs = [
        ("trg_1", "pat_5", "Acute dyspnea with diaphoresis", 132, 92, 60, 37.1, 91, 26, 7, ["severe_dyspnea"], "escalated"),
        ("trg_2", "pat_4", "High fever and persistent cough", 108, 118, 76, 38.6, 97, 22, 5, [], "in_care"),
        ("trg_3", "pat_3", "Intermittent palpitations at rest", 112, 152, 94, 37.0, 95, 20, 4, ["chest_pain"], "waiting"),
        ("trg_4", "pat_2", "Mild wheezing after morning walk", 84, 120, 78, 36.8, 97, 18, 2, [], "waiting"),
    ]
    for tid, pid, complaint, hr, sbp, dbp, temp, spo2, rr, pain, flags, status in triage_inputs:
        decision = evaluate_triage(
            heart_rate_bpm=hr,
            systolic_bp=sbp,
            diastolic_bp=dbp,
            temperature_c=temp,
            spo2_pct=spo2,
            respiratory_rate=rr,
            pain_score=pain,
            red_flags=flags,
        )
        conn.execute(
            """
            INSERT INTO triage_records (
                id, patient_id, assessed_by, chief_complaint, heart_rate_bpm,
                systolic_bp, diastolic_bp, temperature_c, spo2_pct, respiratory_rate,
                pain_score, red_flags_json, acuity_level, priority_label,
                rationale_json, recommended_wait_minutes, status, created_at, updated_at
            ) VALUES (?, ?, 'usr_nurse_1', ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                tid,
                pid,
                complaint,
                hr,
                sbp,
                dbp,
                temp,
                spo2,
                rr,
                pain,
                json.dumps(flags),
                decision.acuity_level,
                decision.priority_label,
                json.dumps(decision.rationale),
                decision.recommended_wait_minutes,
                status,
                now,
                now,
            ),
        )

    rx_seeds = [
        ("rx_1", "pat_1", "usr_doc_1", "Lisinopril", "10 mg", "Once daily", "oral", 3, "Take in the morning with water."),
        ("rx_2", "pat_1", "usr_doc_1", "Atorvastatin", "20 mg", "Once nightly", "oral", 2, "Avoid grapefruit juice."),
        ("rx_3", "pat_3", "usr_doc_1", "Warfarin", "5 mg", "Once daily", "oral", 1, "Monitor INR every 4 weeks."),
        ("rx_4", "pat_5", "usr_doc_3", "Metformin", "500 mg", "Twice daily", "oral", 4, "Take with meals."),
        ("rx_5", "pat_2", "usr_doc_3", "Albuterol Inhaler", "90 mcg", "PRN wheezing", "inhaled", 2, "Max 8 puffs per 24 hours."),
    ]
    for rx_id, pid, doc_id, med, dose, freq, route, refills, inst in rx_seeds:
        allergy_rows = [
            dict(r) for r in conn.execute("SELECT substance, reaction, severity FROM allergies WHERE patient_id = ?", (pid,))
        ]
        active_meds = [
            str(r["medication"]) for r in conn.execute("SELECT medication FROM prescriptions WHERE patient_id = ? AND status = 'active'", (pid,))
        ]
        warnings = check_prescription_safety(med, active_meds, allergy_rows)
        conn.execute(
            """
            INSERT INTO prescriptions (
                id, patient_id, prescriber_id, medication, dosage, frequency, route,
                refills_remaining, status, warnings_json, instructions, prescribed_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'active', ?, ?, ?, ?)
            """,
            (rx_id, pid, doc_id, med, dose, freq, route, refills, json.dumps(warnings), inst, now, now),
        )

    shifts = [
        ("sh_1", "usr_doc_1", "Mon", "08:00", "16:00", "Cardio 201", 12),
        ("sh_2", "usr_doc_1", "Wed", "08:00", "16:00", "Cardio 201", 12),
        ("sh_3", "usr_doc_2", "Thu", "07:00", "19:00", "ED Bay 1-4", 20),
        ("sh_4", "usr_doc_2", "Fri", "07:00", "19:00", "ED Bay 1-4", 20),
        ("sh_5", "usr_doc_3", "Tue", "09:00", "17:00", "Med 102", 14),
        ("sh_6", "usr_doc_3", "Thu", "09:00", "17:00", "Med 104", 14),
        ("sh_7", "usr_nurse_1", "Thu", "07:00", "15:00", "Triage Desk", 28),
    ]
    conn.executemany(
        "INSERT INTO staff_schedules (id, user_id, day_of_week, shift_start, shift_end, clinic_room, max_slots) VALUES (?, ?, ?, ?, ?, ?, ?)",
        shifts,
    )

    record_audit_event(
        conn,
        actor=None,
        action="system.seed",
        entity_type="database",
        entity_id="medico_demo",
        details={"patients": len(patients), "users": len(users)},
    )
