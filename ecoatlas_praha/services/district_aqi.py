"""District AQI interpolation via nearest-station assignment.

Provides AQI estimates for all 57 Prague districts by finding the nearest
air quality station using haversine distance from district centroids.
"""

import math
from typing import Any

from sqlalchemy import func
from sqlmodel import Session, select

from ecoatlas_praha.models.aqi import AqiHourly
from ecoatlas_praha.models.station import Station
from ecoatlas_praha.services.spatial import get_district_centroids


def _haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Compute haversine distance between two points in km.

    Args:
        lat1: Latitude of point 1.
        lon1: Longitude of point 1.
        lat2: Latitude of point 2.
        lon2: Longitude of point 2.

    Returns:
        Distance in kilometers.
    """
    r = 6371.0
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = (
        math.sin(dlat / 2) ** 2
        + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(dlon / 2) ** 2
    )
    return r * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def _find_nearest_station(
    lat: float,
    lon: float,
    stations: list[dict[str, Any]],
) -> tuple[dict[str, Any] | None, float]:
    """Find the nearest station to a point.

    Args:
        lat: Target latitude.
        lon: Target longitude.
        stations: List of station dicts with latitude/longitude.

    Returns:
        Tuple of (nearest_station, distance_km).
    """
    best: dict[str, Any] | None = None
    best_dist = float("inf")
    for s in stations:
        d = _haversine_km(lat, lon, s["latitude"], s["longitude"])
        if d < best_dist:
            best_dist = d
            best = s
    return best, best_dist


def _get_stations_with_aqi(session: Session) -> list[dict[str, Any]]:
    """Fetch active stations with their latest AQI values.

    Args:
        session: DB session.

    Returns:
        List of station dicts with id, name, latitude, longitude, district, avg_aqi.
    """
    subq = (
        select(
            AqiHourly.station_id,
            func.max(AqiHourly.computed_at).label("latest"),
        )
        .group_by(AqiHourly.station_id)
        .subquery()
    )
    aqi_rows = session.exec(
        select(AqiHourly).join(
            subq,
            (AqiHourly.station_id == subq.c.station_id) & (AqiHourly.computed_at == subq.c.latest),
        )
    ).all()
    aqi_map = {a.station_id: a.aqi_value for a in aqi_rows}

    stations = session.exec(select(Station).where(Station.is_active)).all()
    return [
        {
            "id": s.id,
            "name": s.name,
            "latitude": s.latitude,
            "longitude": s.longitude,
            "district": s.district,
            "avg_aqi": aqi_map.get(s.id),
        }
        for s in stations
        if aqi_map.get(s.id) is not None
    ]


def get_district_aqi_map(session: Session) -> dict[str, dict[str, Any]]:
    """Compute AQI for every Prague district via nearest-station interpolation.

    Districts with a local station get direct data. Others are estimated
    from the nearest station with data.

    Args:
        session: DB session.

    Returns:
        Dict mapping district name to {avg_aqi, nearest_station_id,
        distance_km, is_interpolated}.
    """
    centroids = get_district_centroids()
    stations = _get_stations_with_aqi(session)

    if not stations:
        return {}

    result: dict[str, dict[str, Any]] = {}
    for district_name, (lat, lon) in centroids.items():
        nearest, dist_km = _find_nearest_station(lat, lon, stations)
        if nearest is None:
            continue

        is_interpolated = nearest.get("district") != district_name
        result[district_name] = {
            "avg_aqi": nearest["avg_aqi"],
            "nearest_station_id": nearest["id"],
            "nearest_station_name": nearest["name"],
            "distance_km": round(dist_km, 1),
            "is_interpolated": is_interpolated,
        }

    return result
