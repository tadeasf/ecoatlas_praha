"""Tests for environment API endpoints."""

from fastapi.testclient import TestClient

from ecoatlas_praha.models.aqi import AqiHourly


def test_environment_score(client: TestClient) -> None:
    resp = client.get("/api/v1/environment/score")
    assert resp.status_code == 200
    data = resp.json()
    assert "score" in data
    assert "components" in data


def test_alerts_empty(client: TestClient) -> None:
    resp = client.get("/api/v1/environment/alerts")
    assert resp.status_code == 200
    assert resp.json() == []


def test_trends(client: TestClient, sample_aqi: AqiHourly) -> None:
    resp = client.get("/api/v1/environment/trends?station_id=ALIB&pollutant=PM10")
    assert resp.status_code == 200
    assert isinstance(resp.json(), list)
