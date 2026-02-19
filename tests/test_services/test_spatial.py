"""Tests for spatial utility module."""

from ecoatlas_praha.services.spatial import (
    find_district_for_point,
    find_district_for_polygon,
    get_district_centroids,
    load_district_boundaries,
)


def test_load_district_boundaries() -> None:
    boundaries = load_district_boundaries()
    assert len(boundaries) > 0
    assert all("name" in b and "polygon" in b for b in boundaries)


def test_find_district_wenceslas_square() -> None:
    """Wenceslas Square (Václavské náměstí) is in Praha 1."""
    boundaries = load_district_boundaries()
    district = find_district_for_point(50.0810, 14.4280, boundaries)
    assert district == "Praha 1"


def test_find_district_andel() -> None:
    """Anděl area is in Praha 5."""
    boundaries = load_district_boundaries()
    district = find_district_for_point(50.0710, 14.4030, boundaries)
    assert district == "Praha 5"


def test_find_district_outside_prague() -> None:
    """Point outside Prague should return None."""
    boundaries = load_district_boundaries()
    district = find_district_for_point(49.0, 15.0, boundaries)
    assert district is None


def test_find_district_for_polygon() -> None:
    """Polygon centered in Praha 1 should resolve to Praha 1."""
    boundaries = load_district_boundaries()
    geojson = {
        "type": "Polygon",
        "coordinates": [
            [
                [14.425, 50.080],
                [14.430, 50.080],
                [14.430, 50.082],
                [14.425, 50.082],
                [14.425, 50.080],
            ]
        ],
    }
    district = find_district_for_polygon(geojson, boundaries)
    assert district == "Praha 1"


def test_find_district_for_polygon_string() -> None:
    """Should also accept GeoJSON as JSON string."""
    import json

    boundaries = load_district_boundaries()
    geojson_str = json.dumps(
        {
            "type": "Polygon",
            "coordinates": [
                [
                    [14.425, 50.080],
                    [14.430, 50.080],
                    [14.430, 50.082],
                    [14.425, 50.082],
                    [14.425, 50.080],
                ]
            ],
        }
    )
    district = find_district_for_polygon(geojson_str, boundaries)
    assert district == "Praha 1"


def test_get_district_centroids() -> None:
    centroids = get_district_centroids()
    assert len(centroids) > 0
    for name, (lat, lon) in centroids.items():
        assert isinstance(name, str)
        assert 49.9 < lat < 50.2
        assert 14.2 < lon < 14.7
