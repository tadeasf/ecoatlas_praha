"""Tests for temperature API endpoints."""

from fastapi.testclient import TestClient

from ecoatlas_praha.models.temperature import TemperatureHourly, TemperatureMonthlyNorm


def test_current_temperature_empty(client: TestClient) -> None:
    resp = client.get("/api/v1/temperature/current")
    assert resp.status_code == 200
    assert resp.json() == []


def test_current_temperature_with_data(
    client: TestClient,
    sample_temperature: TemperatureHourly,
    sample_temperature_norms: list[TemperatureMonthlyNorm],
) -> None:
    resp = client.get("/api/v1/temperature/current")
    assert resp.status_code == 200
    data = resp.json()
    assert len(data) >= 1
    record = data[0]
    assert "district" in record
    assert "temperature_c" in record
    assert "status" in record


def test_deviation_endpoint(
    client: TestClient,
    sample_temperature: TemperatureHourly,
    sample_temperature_norms: list[TemperatureMonthlyNorm],
) -> None:
    resp = client.get("/api/v1/temperature/deviation?district=Praha 1")
    assert resp.status_code == 200
    data = resp.json()
    assert "current_avg" in data
    assert "ideal_range" in data
    assert "deviation" in data
    assert "status" in data


def test_deviation_no_data(client: TestClient) -> None:
    resp = client.get("/api/v1/temperature/deviation?district=Praha 1")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] in ("no_data", "unknown")


def test_history_empty(client: TestClient) -> None:
    resp = client.get("/api/v1/temperature/history?district=Praha 1&days=7")
    assert resp.status_code == 200
    assert resp.json() == []


def test_history_with_data(
    client: TestClient,
    sample_temperature: TemperatureHourly,
) -> None:
    resp = client.get("/api/v1/temperature/history?district=Praha 1&days=7")
    assert resp.status_code == 200
    data = resp.json()
    assert len(data) >= 1
    assert "timestamp" in data[0]
    assert "temperature_c" in data[0]
