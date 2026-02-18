import json

from ecoatlas_praha.services.geojson_builder import (
    build_air_quality_geojson,
    build_noise_geojson,
)


class TestBuildAirQualityGeojson:
    """Tests for air quality GeoJSON builder."""

    def test_basic_structure(self) -> None:
        stations = [
            {"id": "AALGA", "name": "Praha-Libuš", "latitude": 50.0, "longitude": 14.4},
        ]
        aqi = [{"station_id": "AALGA", "aqi_value": 2, "dominant_pollutant": "PM10"}]

        result = build_air_quality_geojson(stations, aqi)

        assert result["type"] == "FeatureCollection"
        assert len(result["features"]) == 1

        feature = result["features"][0]
        assert feature["type"] == "Feature"
        assert feature["geometry"]["type"] == "Point"
        assert feature["geometry"]["coordinates"] == [14.4, 50.0]
        assert feature["properties"]["station_id"] == "AALGA"
        assert feature["properties"]["aqi_value"] == 2

    def test_station_without_aqi(self) -> None:
        stations = [
            {"id": "AALGA", "name": "Test", "latitude": 50.0, "longitude": 14.0},
        ]

        result = build_air_quality_geojson(stations, [])

        feature = result["features"][0]
        assert feature["properties"]["aqi_value"] is None
        assert feature["properties"]["color"] == "#888888"

    def test_empty_inputs(self) -> None:
        result = build_air_quality_geojson([], [])
        assert result["type"] == "FeatureCollection"
        assert result["features"] == []


class TestBuildNoiseGeojson:
    """Tests for noise GeoJSON builder."""

    def test_basic_structure(self) -> None:
        zones = [
            {
                "zone_id": "Z1",
                "district": "Praha 1",
                "noise_source": "road",
                "indicator": "Lden",
                "db_low": 55.0,
                "db_high": 60.0,
                "geometry_geojson": json.dumps(
                    {
                        "type": "Polygon",
                        "coordinates": [[[14.4, 50.0], [14.5, 50.0], [14.5, 50.1], [14.4, 50.0]]],
                    }
                ),
                "year": 2022,
            },
        ]

        result = build_noise_geojson(zones)

        assert result["type"] == "FeatureCollection"
        assert len(result["features"]) == 1
        feature = result["features"][0]
        assert feature["geometry"]["type"] == "Polygon"
        assert feature["properties"]["noise_source"] == "road"

    def test_empty_zones(self) -> None:
        result = build_noise_geojson([])
        assert result["features"] == []
