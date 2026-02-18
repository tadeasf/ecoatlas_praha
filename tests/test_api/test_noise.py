"""Tests for noise API endpoints."""

from fastapi.testclient import TestClient


def test_list_noise_zones_empty(client: TestClient) -> None:
    resp = client.get("/api/v1/noise/zones")
    assert resp.status_code == 200
    assert resp.json() == []


def test_noise_stats(client: TestClient) -> None:
    resp = client.get("/api/v1/noise/stats")
    assert resp.status_code == 200
    data = resp.json()
    assert "zone_count" in data
    assert data["zone_count"] == 0


def test_noise_by_source(client: TestClient) -> None:
    resp = client.get("/api/v1/noise/by-source")
    assert resp.status_code == 200
    assert isinstance(resp.json(), list)


def test_noise_map_empty(client: TestClient) -> None:
    resp = client.get("/api/v1/noise/map")
    assert resp.status_code == 200
    data = resp.json()
    assert data["type"] == "FeatureCollection"
    assert data["features"] == []
