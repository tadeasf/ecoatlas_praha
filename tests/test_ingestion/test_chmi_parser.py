import json
from pathlib import Path
from unittest.mock import AsyncMock

import httpx
import pytest

from ecoatlas_praha.ingestion.chmi_fetcher import (
    _parse_dms_coord,
    fetch_station_graph,
)

SAMPLE_DIR = Path(__file__).resolve().parent.parent.parent / "data" / "samples"


class TestParseDmsCoord:
    """Tests for DMS coordinate parsing."""

    def test_longitude(self) -> None:
        result = _parse_dms_coord("14° 26´ 45.360 vd")
        assert result is not None
        assert abs(result - 14.446) < 0.001

    def test_latitude(self) -> None:
        result = _parse_dms_coord("50° 0´ 26.299 sš")
        assert result is not None
        assert abs(result - 50.007) < 0.001

    def test_invalid_string(self) -> None:
        assert _parse_dms_coord("invalid") is None


class TestFetchStationGraph:
    """Tests for graph data parsing."""

    @pytest.mark.asyncio
    async def test_parse_graph_response(self) -> None:
        sample = json.loads((SAMPLE_DIR / "chmu_graph_sample.json").read_text())

        mock_response = AsyncMock(spec=httpx.Response)
        mock_response.status_code = 200
        mock_response.json.return_value = sample
        mock_response.raise_for_status = lambda: None

        mock_client = AsyncMock(spec=httpx.AsyncClient)
        mock_client.get.return_value = mock_response

        records = await fetch_station_graph(mock_client, "ALIB")

        # 2 data points, each with 5 non-null pollutants in first + 6 in second = 11
        assert len(records) == 11
        assert all(r.station_id == "ALIB" for r in records)

        # Check specific record
        pm10_records = [r for r in records if r.pollutant == "PM10"]
        assert len(pm10_records) == 2
        assert pm10_records[0].value == 8.1

    @pytest.mark.asyncio
    async def test_handles_http_error(self) -> None:
        mock_client = AsyncMock(spec=httpx.AsyncClient)
        mock_client.get.side_effect = httpx.HTTPError("Connection failed")

        records = await fetch_station_graph(mock_client, "ALIB")
        assert records == []
