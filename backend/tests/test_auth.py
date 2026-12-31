"""Integration tests for registration, login, /me, and RBAC enforcement."""

from tests.conftest import auth_headers


def test_health_probe(client):
    res = client.get("/health")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "ok"
    assert body["patients"] >= 6


def test_login_and_me(client):
    headers = auth_headers(client, "dr.sharma@medico.local")
    me = client.get("/api/auth/me", headers=headers)
    assert me.status_code == 200
    assert me.json()["role"] == "doctor"


def test_register_duplicate_rejected(client):
    payload = {
        "email": "new.patient@medico.local",
        "password": "password123",
        "full_name": "New Patient",
        "role": "patient",
    }
    first = client.post("/api/auth/register", json=payload)
    assert first.status_code == 201
    dup = client.post("/api/auth/register", json=payload)
    assert dup.status_code == 409


def test_rbac_blocks_patient_from_creating_patient_record(client):
    patient_headers = auth_headers(client, "patient@medico.local")
    res = client.post(
        "/api/patients",
        headers=patient_headers,
        json={"full_name": "Unauthorized Add", "date_of_birth": "1990-01-01", "sex": "other"},
    )
    assert res.status_code == 403
