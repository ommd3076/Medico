"""Health and readiness probe endpoint."""

from __future__ import annotations

from fastapi import APIRouter, Depends

from app import __version__
from app.database import Database
from app.deps import get_db

router = APIRouter(tags=["health"])


@router.get("/health")
def health_check(db: Database = Depends(get_db)) -> dict:
    with db.session() as conn:
        patient_count = conn.execute("SELECT COUNT(*) AS c FROM patients").fetchone()["c"]
    return {
        "status": "ok",
        "service": "medico-api",
        "version": __version__,
        "database": "connected",
        "patients": int(patient_count),
    }
