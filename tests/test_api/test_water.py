"""Tests for water API endpoints."""

from fastapi.testclient import TestClient


def test_list_water_stations_empty(client: TestClient) -> None:
    resp = client.get("/api/v1/water/stations")
    assert resp.status_code == 200
    assert resp.json() == []


def test_water_measurements_empty(client: TestClient) -> None:
    resp = client.get("/api/v1/water/measurements")
    assert resp.status_code == 200
    assert resp.json() == []


def test_water_stats(client: TestClient) -> None:
    resp = client.get("/api/v1/water/stats")
    assert resp.status_code == 200
    data = resp.json()
    assert "measurement_count" in data
    assert data["measurement_count"] == 0
