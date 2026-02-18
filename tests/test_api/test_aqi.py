from fastapi.testclient import TestClient

from ecoatlas_praha.models.aqi import AqiHourly


def test_get_current_aqi_empty(client: TestClient) -> None:
    resp = client.get("/api/v1/aqi")
    assert resp.status_code == 200
    assert resp.json() == []


def test_get_current_aqi(client: TestClient, sample_aqi: AqiHourly) -> None:
    resp = client.get("/api/v1/aqi")
    assert resp.status_code == 200
    data = resp.json()
    assert len(data) == 1
    assert data[0]["aqi_value"] == 2
    assert data[0]["station_id"] == "ALIB"


def test_get_aqi_history(client: TestClient, sample_aqi: AqiHourly) -> None:
    resp = client.get("/api/v1/aqi/history")
    assert resp.status_code == 200
    assert len(resp.json()) == 1


def test_get_aqi_filter_station(client: TestClient, sample_aqi: AqiHourly) -> None:
    resp = client.get("/api/v1/aqi?station_id=ALIB")
    assert resp.status_code == 200
    assert len(resp.json()) == 1

    resp = client.get("/api/v1/aqi?station_id=NONEXISTENT")
    assert resp.status_code == 200
    assert resp.json() == []
