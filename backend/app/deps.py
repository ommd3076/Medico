"""FastAPI dependencies for database access, authentication, and RBAC."""

from __future__ import annotations

from typing import Callable

from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.config import Settings
from app.database import Database
from app.errors import ForbiddenError, UnauthorizedError
from app.security import decode_access_token

bearer_scheme = HTTPBearer(auto_error=False)


def get_db(request: Request) -> Database:
    return request.app.state.db


def get_app_settings(request: Request) -> Settings:
    return request.app.state.settings


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Database = Depends(get_db),
    settings: Settings = Depends(get_app_settings),
) -> dict:
    if credentials is None or not credentials.credentials:
        raise UnauthorizedError("Authentication token required.")
    try:
        payload = decode_access_token(credentials.credentials, settings.secret_key)
    except ValueError as exc:
        raise UnauthorizedError(str(exc)) from exc

    user_id = payload.get("sub")
    with db.session() as conn:
        row = conn.execute(
            """
            SELECT id, email, full_name, role, department, specialty, is_active, created_at
            FROM users WHERE id = ?
            """,
            (user_id,),
        ).fetchone()
    if not row or not row["is_active"]:
        raise UnauthorizedError("Account not found or inactive.")
    return {
        "id": row["id"],
        "email": row["email"],
        "full_name": row["full_name"],
        "role": row["role"],
        "department": row["department"],
        "specialty": row["specialty"],
        "is_active": bool(row["is_active"]),
        "created_at": row["created_at"],
    }


def require_roles(*allowed_roles: str) -> Callable:
    def _checker(user: dict = Depends(get_current_user)) -> dict:
        if user["role"] not in allowed_roles:
            raise ForbiddenError(
                f"Role '{user['role']}' is not permitted to perform this action."
            )
        return user

    return _checker
