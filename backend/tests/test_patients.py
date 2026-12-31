"""Integration tests for patient EHR CRUD, vitals, allergies, and clinical notes."""

from tests.conftest import auth_headers


def test_patient_lifecycle_and_chart_details(client):
    headers = auth_headers(client, "dr.sharma@medico.local")
    created = client.post(
        "/api/patients",
        headers=headers,
        json={
            "full_name": "Tanvi Rao",
            "date_of_birth": "1994-05-12",
            "sex": "female",
            "blood_type": "O+",
            "phone": "+91-90000-00001",
            "email": "tanvi@example.org",
        },
    )
    assert created.status_code == 201
    pid = created.json()["id"]

    allergy = client.post(
        f"/api/patients/{pid}/allergies",
        headers=headers,
        json={"substance": "Penicillin", "reaction": "Hives", "severity": "severe"},
    )
    assert allergy.status_code == 201

    vitals = client.post(
        f"/api/patients/{pid}/vitals",
        headers=headers,
        json={
            "heart_rate_bpm": 76,
            "systolic_bp": 118,
            "diastolic_bp": 76,
            "temperature_c": 36.7,
            "spo2_pct": 99,
            "respiratory_rate": 14,
        },
    )
    assert vitals.status_code == 201

    note = client.post(
        f"/api/patients/{pid}/notes",
        headers=headers,
        json={"note_type": "soap", "summary": "Initial visit", "content": "Stable vitals and no acute distress."},
    )
    assert note.status_code == 201

    chart = client.get(f"/api/patients/{pid}", headers=headers)
    assert chart.status_code == 200
    body = chart.json()
    assert len(body["allergies"]) == 1
    assert len(body["vitals"]) == 1
    assert len(body["notes"]) == 1


def test_patient_search_filters_correctly(client):
    headers = auth_headers(client, "nurse.meera@medico.local")
    res = client.get("/api/patients?q=MED-2041", headers=headers)
    assert res.status_code == 200
    items = res.json()
    assert len(items) == 1
    assert items[0]["full_name"] == "Rohan Verma"
