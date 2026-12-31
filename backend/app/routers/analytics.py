"""Clinical operations overview analytics route."""

from __future__ import annotations

from fastapi import APIRouter, Depends

from app.database import Database
from app.deps import get_current_user, get_db
from app.services.analytics import compute_overview_metrics

router = APIRouter(prefix="/api/analytics", tags=["analytics"])


@router.get("/overview")
def overview_metrics(
    db: Database = Depends(get_db),
    _user: dict = Depends(get_current_user),
) -> dict:
    with db.session() as conn:
        return compute_overview_metrics(conn)
