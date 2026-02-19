"""Spatial utilities for point-in-polygon lookups against Prague district boundaries."""

import json
from pathlib import Path
from typing import Any

from shapely.geometry import MultiPolygon, Point, Polygon, shape

from ecoatlas_praha.config import PROJECT_ROOT

DISTRICTS_GEOJSON_PATH = PROJECT_ROOT / "static" / "data" / "prague-districts.geojson"


def load_district_boundaries(
    geojson_path: Path | None = None,
) -> list[dict[str, Any]]:
    """Load Prague district boundaries from GeoJSON.

    Args:
        geojson_path: Path to the GeoJSON file. Defaults to bundled file.

    Returns:
        List of dicts with 'name' (str) and 'polygon' (shapely geometry).
    """
    path = geojson_path or DISTRICTS_GEOJSON_PATH
    with open(path, encoding="utf-8") as f:
        data = json.load(f)

    districts: list[dict[str, Any]] = []
    for feature in data.get("features", []):
        name = feature.get("properties", {}).get("district")
        geometry = shape(feature.get("geometry", {}))
        if name and isinstance(geometry, (Polygon, MultiPolygon)):
            districts.append({"name": name, "polygon": geometry})

    return districts


def find_district_for_point(
    lat: float,
    lon: float,
    boundaries: list[dict[str, Any]],
) -> str | None:
    """Find which Prague district contains the given point.

    Args:
        lat: Latitude (WGS84).
        lon: Longitude (WGS84).
        boundaries: District boundaries from load_district_boundaries().

    Returns:
        District name or None if no match.
    """
    point = Point(lon, lat)
    for district in boundaries:
        if district["polygon"].contains(point):
            return district["name"]
    return None


def find_district_for_polygon(
    geojson_geometry: dict[str, Any] | str,
    boundaries: list[dict[str, Any]],
) -> str | None:
    """Find the district for a GeoJSON polygon using its centroid.

    Args:
        geojson_geometry: GeoJSON geometry dict or JSON string.
        boundaries: District boundaries from load_district_boundaries().

    Returns:
        District name or None.
    """
    if isinstance(geojson_geometry, str):
        geojson_geometry = json.loads(geojson_geometry)

    geom = shape(geojson_geometry)
    centroid = geom.centroid
    return find_district_for_point(centroid.y, centroid.x, boundaries)


def get_district_centroids(
    boundaries: list[dict[str, Any]] | None = None,
) -> dict[str, tuple[float, float]]:
    """Compute centroids for all Prague districts.

    Args:
        boundaries: District boundaries. Loaded from default path if None.

    Returns:
        Dict mapping district name to (latitude, longitude) tuple.
    """
    if boundaries is None:
        boundaries = load_district_boundaries()

    centroids: dict[str, tuple[float, float]] = {}
    for district in boundaries:
        centroid = district["polygon"].centroid
        centroids[district["name"]] = (centroid.y, centroid.x)
    return centroids
