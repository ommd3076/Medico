"""Authentication routes: register, login, current profile."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends

from app.audit import record_audit_event, utc_now_iso
from app.config import Settings
from app.database import Database
from app.deps import get_app_settings, get_current_user, get_db
from app.errors import ConflictError, UnauthorizedError
from app.schemas.auth import AuthResponse, LoginRequest, RegisterRequest, UserPublic
from app.security import create_access_token, hash_password, verify_password

router = APIRouter(prefix="/api/auth", tags=["auth"])


def _row_to_user(row) -> UserPublic:
    return UserPublic(
        id=row["id"],
        email=row["email"],
        full_name=row["full_name"],
        role=row["role"],
        department=row["department"],
        specialty=row["specialty"],
        is_active=bool(row["is_active"]),
        created_at=row["created_at"],
    )


@router.post("/register", response_model=AuthResponse, status_code=201)
def register(
    payload: RegisterRequest,
    db: Database = Depends(get_db),
    settings: Settings = Depends(get_app_settings),
) -> AuthResponse:
    # Self-registration defaults to patient role in production to avoid privilege escalation.
    assigned_role = "patient" if settings.env == "production" else payload.role
    user_id = f"usr_{uuid.uuid4().hex[:12]}"
    created_at = utc_now_iso()
    password_hash = hash_password(payload.password)

    with db.session() as conn:
        existing = conn.execute(
            "SELECT id FROM users WHERE email = ?", (payload.email.strip().lower(),)
        ).fetchone()
        if existing:
            raise ConflictError("An account with this email already exists.")
        conn.execute(
            """
            INSERT INTO users (id, email, full_name, role, department, specialty, password_hash, is_active, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, 1, ?)
            """,
            (
                user_id,
                payload.email.strip().lower(),
                payload.full_name.strip(),
                assigned_role,
                payload.department.strip(),
                payload.specialty.strip(),
                password_hash,
                created_at,
            ),
        )
        row = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
        user_public = _row_to_user(row)
        record_audit_event(
            conn,
            actor=user_public.model_dump(),
            action="auth.register",
            entity_type="user",
            entity_id=user_id,
            details={"role": assigned_role},
        )

    token = create_access_token(
        subject=user_public.id,
        role=user_public.role,
        email=user_public.email,
        secret_key=settings.secret_key,
        ttl_minutes=settings.token_ttl_minutes,
    )
    return AuthResponse(access_token=token, user=user_public)


@router.post("/login", response_model=AuthResponse)
def login(
    payload: LoginRequest,
    db: Database = Depends(get_db),
    settings: Settings = Depends(get_app_settings),
) -> AuthResponse:
    with db.session() as conn:
        row = conn.execute(
            "SELECT * FROM users WHERE email = ?", (payload.email.strip().lower(),)
        ).fetchone()
        if not row or not row["is_active"] or not verify_password(payload.password, row["password_hash"]):
            raise UnauthorizedError("Invalid email or password.")
        user_public = _row_to_user(row)
        record_audit_event(
            conn,
            actor=user_public.model_dump(),
            action="auth.login",
            entity_type="user",
            entity_id=user_public.id,
        )

    token = create_access_token(
        subject=user_public.id,
        role=user_public.role,
        email=user_public.email,
        secret_key=settings.secret_key,
        ttl_minutes=settings.token_ttl_minutes,
    )
    return AuthResponse(access_token=token, user=user_public)


@router.get("/me", response_model=UserPublic)
def get_me(user: dict = Depends(get_current_user)) -> UserPublic:
    return UserPublic(**user)
