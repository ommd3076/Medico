"""Pytest fixtures providing isolated temporary Medico API clients."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app


@pytest.fixture()
def client(tmp_path: Path):
    settings = Settings(
        env="test",
        db_path=tmp_path / "test_medico.db",
        secret_key="test-secret-key-for-pytest-only-do-not-use-in-prod",
        token_ttl_minutes=60,
        cors_origins=("http://localhost:5173",),
        seed_demo=True,
    )
    app = create_app(settings)
    with TestClient(app) as tc:
        yield tc


def auth_headers(client: TestClient, email: str, password: str = "medico123") -> dict[str, str]:
    resp = client.post("/api/auth/login", json={"email": email, "password": password})
    assert resp.status_code == 200, resp.text
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}
