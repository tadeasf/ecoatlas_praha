from fastapi.testclient import TestClient

from ecoatlas_praha.models.station import Station


def test_list_stations_empty(client: TestClient) -> None:
    resp = client.get("/api/v1/stations")
    assert resp.status_code == 200
    assert resp.json() == []


def test_list_stations_with_data(client: TestClient, sample_station: Station) -> None:
    resp = client.get("/api/v1/stations")
    assert resp.status_code == 200
    data = resp.json()
    assert len(data) == 1
    assert data[0]["id"] == "ALIB"
    assert data[0]["name"] == "Praha 4-Libuš"


def test_get_station(client: TestClient, sample_station: Station) -> None:
    resp = client.get("/api/v1/stations/ALIB")
    assert resp.status_code == 200
    assert resp.json()["id"] == "ALIB"


def test_get_station_not_found(client: TestClient) -> None:
    resp = client.get("/api/v1/stations/NONEXISTENT")
    assert resp.status_code == 404
