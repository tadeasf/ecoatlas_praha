"""GeoJSON builder for map data layers."""

from typing import Any

from ecoatlas_praha.services.aqi_calculator import get_iko_color, get_iko_label


def build_air_quality_geojson(
    stations: list[dict[str, Any]],
    aqi_snapshots: list[dict[str, Any]],
) -> dict[str, Any]:
    """Build GeoJSON FeatureCollection for air quality map layer.

    Args:
        stations: List of station dicts with id, name, latitude, longitude.
        aqi_snapshots: List of AQI dicts with station_id, aqi_value, dominant_pollutant.

    Returns:
        GeoJSON FeatureCollection dict.
    """
    aqi_by_station = {s["station_id"]: s for s in aqi_snapshots}

    features = []
    for station in stations:
        aqi = aqi_by_station.get(station["id"])
        aqi_value = aqi["aqi_value"] if aqi else None
        dominant = aqi["dominant_pollutant"] if aqi else None

        cz_label, en_label = get_iko_label(aqi_value) if aqi_value else ("N/A", "N/A")
        color = get_iko_color(aqi_value) if aqi_value else "#888888"

        features.append(
            {
                "type": "Feature",
                "geometry": {
                    "type": "Point",
                    "coordinates": [station["longitude"], station["latitude"]],
                },
                "properties": {
                    "station_id": station["id"],
                    "name": station["name"],
                    "aqi_value": aqi_value,
                    "aqi_category_cz": cz_label,
                    "aqi_category_en": en_label,
                    "dominant_pollutant": dominant,
                    "color": color,
                },
            }
        )

    return {"type": "FeatureCollection", "features": features}


def build_noise_geojson(zones: list[dict[str, Any]]) -> dict[str, Any]:
    """Build GeoJSON FeatureCollection for noise map layer.

    Args:
        zones: List of noise zone dicts with geometry_geojson and properties.

    Returns:
        GeoJSON FeatureCollection dict.
    """
    import json

    features = []
    for zone in zones:
        geometry = zone.get("geometry_geojson", "{}")
        if isinstance(geometry, str):
            geometry = json.loads(geometry)

        features.append(
            {
                "type": "Feature",
                "geometry": geometry,
                "properties": {
                    "zone_id": zone.get("zone_id"),
                    "district": zone.get("district"),
                    "noise_source": zone.get("noise_source"),
                    "indicator": zone.get("indicator"),
                    "db_low": zone.get("db_low"),
                    "db_high": zone.get("db_high"),
                    "year": zone.get("year"),
                },
            }
        )

    return {"type": "FeatureCollection", "features": features}
