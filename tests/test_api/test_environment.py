"""Tests for environment API endpoints."""

from fastapi.testclient import TestClient

from ecoatlas_praha.models.aqi import AqiHourly


def test_environment_score(client: TestClient) -> None:
    """Score with no data returns null (insufficient data)."""
    resp = client.get("/api/v1/environment/score")
    assert resp.status_code == 200
    data = resp.json()
    assert "score" in data
    assert data["score"] is None  # No air or noise data → null
    assert "components" in data
    assert "noise" in data["components"]
    assert "day_db" in data["components"]["noise"]
    assert "night_db" in data["components"]["noise"]


def test_alerts_empty(client: TestClient) -> None:
    resp = client.get("/api/v1/environment/alerts")
    assert resp.status_code == 200
    assert resp.json() == []


def test_trends(client: TestClient, sample_aqi: AqiHourly) -> None:
    resp = client.get("/api/v1/environment/trends?station_id=ALIB&pollutant=PM10")
    assert resp.status_code == 200
    assert isinstance(resp.json(), list)


def test_city_trend_empty(client: TestClient) -> None:
    resp = client.get("/api/v1/environment/city-trend?hours=24")
    assert resp.status_code == 200
    assert resp.json() == []


def test_city_trend_with_data(client: TestClient, sample_aqi: AqiHourly) -> None:
    resp = client.get("/api/v1/environment/city-trend?hours=8760")
    assert resp.status_code == 200  # hours max raised to 8760


def test_city_trend_returns_list(client: TestClient, sample_aqi: AqiHourly) -> None:
    resp = client.get("/api/v1/environment/city-trend?hours=168")
    assert resp.status_code == 200
    data = resp.json()
    assert isinstance(data, list)
