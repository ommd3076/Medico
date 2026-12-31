"""Runtime configuration loaded from environment variables."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path


def _split_origins(raw: str) -> tuple[str, ...]:
    return tuple(item.strip() for item in raw.split(",") if item.strip())


def _parse_bool(raw: str | None, default: bool = False) -> bool:
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


@dataclass(frozen=True)
class Settings:
    env: str = field(default_factory=lambda: os.getenv("MEDICO_ENV", "development"))
    db_path: Path = field(
        default_factory=lambda: Path(os.getenv("MEDICO_DB_PATH", "./data/medico.db"))
    )
    secret_key: str = field(
        default_factory=lambda: os.getenv(
            "MEDICO_SECRET_KEY", "dev-only-change-me-to-a-strong-random-secret"
        )
    )
    token_ttl_minutes: int = field(
        default_factory=lambda: int(os.getenv("MEDICO_TOKEN_TTL_MINUTES", "480"))
    )
    cors_origins: tuple[str, ...] = field(
        default_factory=lambda: _split_origins(
            os.getenv(
                "MEDICO_CORS_ORIGINS",
                "http://localhost:5173,http://127.0.0.1:5173,http://localhost:3000",
            )
        )
    )
    seed_demo: bool = field(
        default_factory=lambda: _parse_bool(os.getenv("MEDICO_SEED_DEMO"), default=True)
    )


def get_settings() -> Settings:
    return Settings()
