"""Tests for map API endpoints."""

from fastapi.testclient import TestClient

from ecoatlas_praha.models.aqi import AqiHourly
from ecoatlas_praha.models.noise import NoiseZone
from ecoatlas_praha.models.water import WaterStation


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


def test_water_map_empty(client: TestClient) -> None:
    resp = client.get("/api/v1/map/water")
    assert resp.status_code == 200
    data = resp.json()
    assert data["type"] == "FeatureCollection"
    assert data["features"] == []


def test_water_map_with_data(client: TestClient, sample_water_station: WaterStation) -> None:
    resp = client.get("/api/v1/map/water")
    assert resp.status_code == 200
    data = resp.json()
    assert len(data["features"]) == 1
    props = data["features"][0]["properties"]
    assert props["name"] == "Vltava - Braník"
    assert props["river"] == "Vltava"


def test_district_scores_empty(client: TestClient) -> None:
    resp = client.get("/api/v1/map/districts")
    assert resp.status_code == 200
    assert resp.json() == []


def test_district_scores_with_data(
    client: TestClient, sample_aqi: AqiHourly, sample_noise_zone: NoiseZone
) -> None:
    resp = client.get("/api/v1/map/districts")
    assert resp.status_code == 200
    data = resp.json()
    assert len(data) >= 1
    district = data[0]
    assert "district" in district
    assert "score" in district
    assert "avg_aqi" in district
    assert "noise_day_db" in district
    assert "noise_night_db" in district


def test_air_history(client: TestClient, sample_aqi: AqiHourly) -> None:
    resp = client.get("/api/v1/map/air/history?timestamp=2026-02-18T17:00:00")
    assert resp.status_code == 200
    data = resp.json()
    assert data["type"] == "FeatureCollection"
    assert len(data["features"]) == 1


def test_air_history_no_data(client: TestClient, sample_aqi: AqiHourly) -> None:
    resp = client.get("/api/v1/map/air/history?timestamp=2020-01-01T00:00:00")
    assert resp.status_code == 200
    data = resp.json()
    # Station exists but no AQI in that window
    features_with_aqi = [f for f in data["features"] if f["properties"]["aqi_value"] is not None]
    assert len(features_with_aqi) == 0
