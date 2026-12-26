from fastapi.testclient import TestClient
from app.main import app


def test_health_and_factors():
    with TestClient(app) as client:
        r = client.get("/health")
        assert r.status_code == 200
        assert r.json()["status"] == "ok"

        f = client.get("/api/factors")
        assert f.status_code == 200
        assert len(f.json()) >= 9


def test_rbac_viewer_cannot_ingest():
    with TestClient(app) as client:
        r = client.post(
            "/api/activity/manual",
            headers={"X-Role": "viewer", "X-Actor": "bob"},
            json={
                "building": "HQ",
                "category": "electricity",
                "value": 100,
                "unit": "kWh",
                "period_start": "2025-01-01",
                "period_end": "2025-01-31",
            },
        )
        assert r.status_code == 403


def test_report_export_includes_assumptions():
    with TestClient(app) as client:
        r = client.get("/api/reports/export")
        assert r.status_code == 200
        data = r.json()
        assert "assumptions" in data
        assert "scope3_excluded" in data["assumptions"]
