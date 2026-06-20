"""Tests for the /health endpoint."""


def test_health_check(client):
    """GET /health returns healthy status."""
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert "service" in data
    assert "database" in data


def test_health_check_service_name(client):
    """GET /health includes the service name."""
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert "Social Eagle" in data["service"] or data["service"] != ""
