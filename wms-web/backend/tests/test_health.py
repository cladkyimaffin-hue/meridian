from fastapi.testclient import TestClient

from app.main import create_app


def test_health_ok():
    client = TestClient(create_app())
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_health_db_hides_details_when_not_configured(monkeypatch):
    for name in ("MSSQL_HOST", "MSSQL_USER", "MSSQL_PASSWORD", "MSSQL_DB"):
        monkeypatch.delenv(name, raising=False)
    client = TestClient(create_app())
    response = client.get("/api/health/db")
    assert response.status_code == 503
    assert response.json() == {"detail": "database unavailable"}
