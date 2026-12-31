"""Unit and API tests for drug interactions, allergy cross-reactivity, and refills."""

from app.services.drug_interactions import check_prescription_safety
from tests.conftest import auth_headers


def test_detects_penicillin_class_cross_reactivity():
    warnings = check_prescription_safety(
        "Amoxicillin 500mg",
        active_medications=[],
        allergies=[{"substance": "Penicillin", "reaction": "Urticaria", "severity": "severe"}],
    )
    assert len(warnings) == 1
    assert warnings[0]["type"] == "allergy"
    assert warnings[0]["severity"] == "contraindicated"


def test_detects_warfarin_aspirin_interaction():
    warnings = check_prescription_safety(
        "Aspirin 81mg",
        active_medications=["Warfarin"],
        allergies=[],
    )
    assert any(w["type"] == "drug_interaction" and w["severity"] == "high" for w in warnings)


def test_prescription_api_flags_warnings_and_decrements_refills(client):
    headers = auth_headers(client, "dr.sharma@medico.local")
    check = client.post(
        "/api/prescriptions/check-interactions",
        headers=headers,
        json={"patient_id": "pat_3", "medication": "Ibuprofen"},
    )
    assert check.status_code == 200
    assert check.json()["has_warnings"] is True

    refill = client.post("/api/prescriptions/rx_3/refill", headers=headers)
    assert refill.status_code == 200
    assert refill.json()["refills_remaining"] == 0

    exhausted = client.post("/api/prescriptions/rx_3/refill", headers=headers)
    assert exhausted.status_code == 409
