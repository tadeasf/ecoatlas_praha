from fastapi.testclient import TestClient

from ecoatlas_praha.models.measurement import Measurement


def test_list_measurements_empty(client: TestClient) -> None:
    resp = client.get("/api/v1/measurements")
    assert resp.status_code == 200
    assert resp.json() == []


def test_list_measurements(client: TestClient, sample_measurements: list[Measurement]) -> None:
    resp = client.get("/api/v1/measurements")
    assert resp.status_code == 200
    data = resp.json()
    assert len(data) == 3


def test_filter_by_station(client: TestClient, sample_measurements: list[Measurement]) -> None:
    resp = client.get("/api/v1/measurements?station_id=ALIB")
    assert resp.status_code == 200
    assert len(resp.json()) == 3


def test_filter_by_pollutant(client: TestClient, sample_measurements: list[Measurement]) -> None:
    resp = client.get("/api/v1/measurements?pollutant=PM10")
    assert resp.status_code == 200
    data = resp.json()
    assert len(data) == 1
    assert data[0]["pollutant"] == "PM10"


def test_current_measurements(client: TestClient, sample_measurements: list[Measurement]) -> None:
    resp = client.get("/api/v1/measurements/current")
    assert resp.status_code == 200
    assert len(resp.json()) == 3
