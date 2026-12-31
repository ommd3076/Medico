"""Integration tests for appointment conflict detection and state transitions."""

from tests.conftest import auth_headers


def test_appointment_overlap_conflict_returns_409(client):
    headers = auth_headers(client, "admin@medico.local")
    slot = "2027-01-10T10:00:00+00:00"
    first = client.post(
        "/api/appointments",
        headers=headers,
        json={
            "patient_id": "pat_1",
            "provider_id": "usr_doc_1",
            "department": "Cardiology",
            "reason": "Echo review",
            "scheduled_start": slot,
            "duration_minutes": 45,
            "room": "Cardio 201",
        },
    )
    assert first.status_code == 201

    conflict = client.post(
        "/api/appointments",
        headers=headers,
        json={
            "patient_id": "pat_2",
            "provider_id": "usr_doc_1",
            "department": "Cardiology",
            "reason": "Overlapping checkup",
            "scheduled_start": "2027-01-10T10:30:00+00:00",
            "duration_minutes": 30,
            "room": "Cardio 202",
        },
    )
    assert conflict.status_code == 409


def test_appointment_status_state_machine(client):
    headers = auth_headers(client, "dr.sharma@medico.local")
    created = client.post(
        "/api/appointments",
        headers=headers,
        json={
            "patient_id": "pat_2",
            "provider_id": "usr_doc_3",
            "department": "General Medicine",
            "reason": "Follow up",
            "scheduled_start": "2027-02-01T14:00:00+00:00",
            "duration_minutes": 30,
        },
    )
    aid = created.json()["id"]

    # Skipping directly from scheduled -> completed should fail.
    invalid = client.patch(f"/api/appointments/{aid}", headers=headers, json={"status": "completed"})
    assert invalid.status_code == 409

    assert client.patch(f"/api/appointments/{aid}", headers=headers, json={"status": "checked_in"}).status_code == 200
    assert client.patch(f"/api/appointments/{aid}", headers=headers, json={"status": "in_progress"}).status_code == 200
    assert client.patch(f"/api/appointments/{aid}", headers=headers, json={"status": "completed"}).status_code == 200


def test_reactivating_cancelled_appointment_checks_conflicts(client):
    headers = auth_headers(client, "admin@medico.local")
    slot = "2027-03-15T09:00:00+00:00"
    original = client.post(
        "/api/appointments",
        headers=headers,
        json={
            "patient_id": "pat_1",
            "provider_id": "usr_doc_2",
            "department": "Neurology",
            "reason": "Initial consult",
            "scheduled_start": slot,
            "duration_minutes": 30,
        },
    )
    assert original.status_code == 201
    original_id = original.json()["id"]

    assert client.patch(f"/api/appointments/{original_id}", headers=headers, json={"status": "cancelled"}).status_code == 200

    replacement = client.post(
        "/api/appointments",
        headers=headers,
        json={
            "patient_id": "pat_2",
            "provider_id": "usr_doc_2",
            "department": "Neurology",
            "reason": "Rebooked slot",
            "scheduled_start": slot,
            "duration_minutes": 30,
        },
    )
    assert replacement.status_code == 201

    reactivate = client.patch(f"/api/appointments/{original_id}", headers=headers, json={"status": "scheduled"})
    assert reactivate.status_code == 409

    # Nulling required fields must return 422 instead of a 500 error.
    null_status = client.patch(f"/api/appointments/{original_id}", headers=headers, json={"status": None})
    assert null_status.status_code == 422
