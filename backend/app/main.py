"""FastAPI application factory for the Medico Clinical Care & Triage API."""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware

from app import __version__
from app.config import Settings, get_settings
from app.database import Database
from app.errors import register_exception_handlers
from app.routers import (
    analytics,
    appointments,
    audit,
    auth,
    exports,
    health,
    patients,
    prescriptions,
    staff,
    triage,
)
from app.seed import seed_database


def create_app(settings: Settings | None = None) -> FastAPI:
    cfg = settings or get_settings()
    db = Database(cfg.db_path)

    @asynccontextmanager
    async def lifespan(_app: FastAPI):
        db.init_schema()
        if cfg.seed_demo:
            with db.session() as conn:
                seed_database(conn)
        yield

    app = FastAPI(
        title="Medico Clinical API",
        description="End-to-end clinical care, EHR, appointment scheduling, prescription safety, and ESI triage API.",
        version=__version__,
        lifespan=lifespan,
    )
    app.state.settings = cfg
    app.state.db = db

    app.add_middleware(
        CORSMiddleware,
        allow_origins=list(cfg.cors_origins),
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type"],
    )

    @app.middleware("http")
    async def security_headers(request: Request, call_next) -> Response:
        response: Response = await call_next(request)
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "no-referrer")
        response.headers.setdefault("Cache-Control", "no-store")
        return response

    register_exception_handlers(app)

    for router in (
        health.router,
        auth.router,
        patients.router,
        appointments.router,
        triage.router,
        prescriptions.router,
        staff.router,
        analytics.router,
        audit.router,
        exports.router,
    ):
        app.include_router(router)

    return app


app = create_app()
