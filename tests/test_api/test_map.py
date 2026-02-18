"""Tests for map API endpoints."""

from fastapi.testclient import TestClient

from ecoatlas_praha.models.aqi import AqiHourly


def test_air_map_empty(client: TestClient) -> None:
    resp = client.get("/api/v1/map/air")
    assert resp.status_code == 200
    data = resp.json()
    assert data["type"] == "FeatureCollection"
    assert data["features"] == []


def test_air_map_with_data(client: TestClient, sample_aqi: AqiHourly) -> None:
    resp = client.get("/api/v1/map/air")
    assert resp.status_code == 200
    data = resp.json()
    assert len(data["features"]) == 1
    feature = data["features"][0]
    assert feature["properties"]["station_id"] == "ALIB"
    assert feature["properties"]["aqi_value"] == 2
