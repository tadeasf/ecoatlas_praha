"""Tests for HTML page routes."""

import pytest
from fastapi.testclient import TestClient

from ecoatlas_praha.models.noise import NoiseZone
from ecoatlas_praha.models.station import Station


class TestPageRoutes:
    """Test that all pages return 200 and contain expected content."""

    def test_index(self, client: TestClient) -> None:
        resp = client.get("/")
        assert resp.status_code == 200
        assert "EcoAtlas" in resp.text

    def test_map(self, client: TestClient) -> None:
        resp = client.get("/map")
        assert resp.status_code == 200
        assert "map" in resp.text.lower()

    def test_districts(self, client: TestClient) -> None:
        resp = client.get("/districts")
        assert resp.status_code == 200
        assert "District" in resp.text

    def test_alerts(self, client: TestClient) -> None:
        resp = client.get("/alerts")
        assert resp.status_code == 200
        assert "Alerts" in resp.text

    def test_about(self, client: TestClient) -> None:
        resp = client.get("/about")
        assert resp.status_code == 200
        assert "CHMU" in resp.text

    def test_station_detail(self, client: TestClient, sample_station: Station) -> None:
        resp = client.get(f"/station/{sample_station.id}")
        assert resp.status_code == 200
        assert sample_station.name in resp.text

    def test_station_not_found(self, client: TestClient) -> None:
        resp = client.get("/station/NONEXISTENT")
        assert resp.status_code == 404


class TestPartials:
    """Test HTMX partial routes."""

    def test_aqi_overview_empty(self, client: TestClient) -> None:
        resp = client.get("/partials/aqi-overview")
        assert resp.status_code == 200

    def test_station_cards_empty(self, client: TestClient) -> None:
        resp = client.get("/partials/station-cards")
        assert resp.status_code == 200

    def test_alerts_list(self, client: TestClient) -> None:
        resp = client.get("/partials/alerts-list")
        assert resp.status_code == 200

    def test_district_rows(self, client: TestClient) -> None:
        resp = client.get("/partials/district-rows")
        assert resp.status_code == 200

    @pytest.mark.parametrize("station_id", ["ALIB"])
    def test_measurements_table(
        self, client: TestClient, sample_station: Station, station_id: str
    ) -> None:
        resp = client.get(f"/partials/measurements-table?station_id={station_id}")
        assert resp.status_code == 200

    def test_measurements_table_with_iko(
        self, client: TestClient, sample_measurements: list
    ) -> None:
        resp = client.get("/partials/measurements-table?station_id=ALIB")
        assert resp.status_code == 200
        assert "iko-band" in resp.text

    def test_district_rows_with_noise(
        self,
        client: TestClient,
        sample_station: Station,
        sample_aqi,
        sample_noise_zone: NoiseZone,
    ) -> None:
        resp = client.get("/partials/district-rows")
        assert resp.status_code == 200
        assert "dB" in resp.text

    def test_noise_summary(self, client: TestClient) -> None:
        resp = client.get("/partials/noise-summary")
        assert resp.status_code == 200

    def test_noise_summary_with_data(
        self, client: TestClient, sample_noise_zone: NoiseZone
    ) -> None:
        resp = client.get("/partials/noise-summary")
        assert resp.status_code == 200
        assert "road" in resp.text.lower() or "Road" in resp.text

    def test_district_detail(
        self,
        client: TestClient,
        sample_station: Station,
        sample_aqi,
        sample_noise_zone: NoiseZone,
    ) -> None:
        resp = client.get("/partials/district-detail?district=Praha+4")
        assert resp.status_code == 200
        assert "Praha 4" in resp.text or "score" in resp.text.lower()


class TestMethodology:
    """Test that methodology sections appear on pages."""

    def test_map_has_methodology(self, client: TestClient) -> None:
        resp = client.get("/map")
        assert resp.status_code == 200
        assert "Methodology" in resp.text

    def test_districts_has_methodology(self, client: TestClient) -> None:
        resp = client.get("/districts")
        assert resp.status_code == 200
        assert "Methodology" in resp.text

    def test_index_has_methodology(self, client: TestClient) -> None:
        resp = client.get("/")
        assert resp.status_code == 200
        assert "Methodology" in resp.text
