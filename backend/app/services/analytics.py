"""Clinical operations KPI and utilization aggregations."""

from __future__ import annotations

import sqlite3
from typing import Any


def compute_overview_metrics(conn: sqlite3.Connection) -> dict[str, Any]:
    active_patients = conn.execute(
        "SELECT COUNT(*) AS c FROM patients WHERE status = 'active'"
    ).fetchone()["c"]
    open_appointments = conn.execute(
        "SELECT COUNT(*) AS c FROM appointments WHERE status IN ('scheduled', 'checked_in', 'in_progress')"
    ).fetchone()["c"]
    waiting_triage = conn.execute(
        "SELECT COUNT(*) AS c FROM triage_records WHERE status IN ('waiting', 'escalated')"
    ).fetchone()["c"]
    critical_triage = conn.execute(
        "SELECT COUNT(*) AS c FROM triage_records WHERE status IN ('waiting', 'escalated') AND acuity_level <= 2"
    ).fetchone()["c"]
    active_rx = conn.execute(
        "SELECT COUNT(*) AS c FROM prescriptions WHERE status = 'active'"
    ).fetchone()["c"]
    staff_count = conn.execute(
        "SELECT COUNT(*) AS c FROM users WHERE role IN ('doctor', 'nurse') AND is_active = 1"
    ).fetchone()["c"]

    acuity_rows = conn.execute(
        """
        SELECT acuity_level, COUNT(*) AS count
        FROM triage_records
        WHERE status IN ('waiting', 'in_care', 'escalated')
        GROUP BY acuity_level
        ORDER BY acuity_level ASC
        """
    ).fetchall()
    acuity_map = {lvl: 0 for lvl in range(1, 6)}
    for row in acuity_rows:
        acuity_map[int(row["acuity_level"])] = int(row["count"])

    dept_rows = conn.execute(
        """
        SELECT department, COUNT(*) AS total,
               SUM(CASE WHEN status IN ('scheduled', 'checked_in', 'in_progress') THEN 1 ELSE 0 END) AS active
        FROM appointments
        GROUP BY department
        ORDER BY total DESC
        """
    ).fetchall()

    status_rows = conn.execute(
        "SELECT status, COUNT(*) AS count FROM appointments GROUP BY status"
    ).fetchall()

    return {
        "kpis": {
            "active_patients": int(active_patients),
            "open_appointments": int(open_appointments),
            "waiting_triage": int(waiting_triage),
            "critical_triage": int(critical_triage),
            "active_prescriptions": int(active_rx),
            "clinical_staff": int(staff_count),
        },
        "triage_by_acuity": [
            {"level": lvl, "count": acuity_map[lvl]} for lvl in range(1, 6)
        ],
        "department_load": [
            {
                "department": row["department"],
                "total": int(row["total"]),
                "active": int(row["active"] or 0),
            }
            for row in dept_rows
        ],
        "appointments_by_status": {
            row["status"]: int(row["count"]) for row in status_rows
        },
    }
