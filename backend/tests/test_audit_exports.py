"""Tests for analytics KPIs, CSV injection neutralization, and audit chain integrity."""

from app.audit import verify_audit_chain
from app.services.exports import render_csv
from tests.conftest import auth_headers


def test_csv_neutralizes_formula_injection():
    output = render_csv(["Name", "Note"], [["=CMD|' /C calc'!A0", "+123"]])
    assert "'=CMD" in output
    assert "'+123" in output


def test_audit_chain_detects_tampering(client):
    headers = auth_headers(client, "admin@medico.local")
    verified = client.get("/api/audit/verify", headers=headers)
    assert verified.status_code == 200
    assert verified.json()["valid"] is True

    # Simulate direct database tampering against the first audit row.
    db = client.app.state.db
    with db.session() as conn:
        conn.execute("UPDATE audit_logs SET action = 'tampered.action' WHERE seq = 1")
        result = verify_audit_chain(conn)
    assert result["valid"] is False
    assert result["broken_at_seq"] == 1


def test_analytics_and_exports_endpoints(client):
    headers = auth_headers(client, "admin@medico.local")
    overview = client.get("/api/analytics/overview", headers=headers)
    assert overview.status_code == 200
    assert overview.json()["kpis"]["active_patients"] >= 6

    csv_resp = client.get("/api/exports/patients.csv", headers=headers)
    assert csv_resp.status_code == 200
    assert "MED-2041" in csv_resp.text
