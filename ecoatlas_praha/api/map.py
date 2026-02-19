"""Map data API endpoints (GeoJSON)."""

from typing import Any

from fastapi import APIRouter, Query
from sqlalchemy import func
from sqlmodel import select

from ecoatlas_praha.api.dependencies import SessionDep
from ecoatlas_praha.models.aqi import AqiHourly
from ecoatlas_praha.models.station import Station
from ecoatlas_praha.models.water import WaterStation
from ecoatlas_praha.services.district_aqi import get_district_aqi_map
from ecoatlas_praha.services.environment_score import (
    compute_district_score,
    compute_noise_sub_score,
)
from ecoatlas_praha.services.geojson_builder import build_air_quality_geojson
from ecoatlas_praha.services.noise_service import get_noise_stats_by_period

router = APIRouter(prefix="/map", tags=["map"])


def _get_latest_aqi_subquery():
    """Build subquery for latest AQI per station."""
    return (
        select(
            AqiHourly.station_id,
            func.max(AqiHourly.computed_at).label("latest"),
        )
        .group_by(AqiHourly.station_id)
        .subquery()
    )


@router.get("/air")
def get_air_quality_map(session: SessionDep) -> dict[str, Any]:
    """Return GeoJSON FeatureCollection for air quality map layer."""
    stations = session.exec(select(Station).where(Station.is_active)).all()

    subq = _get_latest_aqi_subquery()
    aqi_rows = session.exec(
        select(AqiHourly).join(
            subq,
            (AqiHourly.station_id == subq.c.station_id) & (AqiHourly.computed_at == subq.c.latest),
        )
    ).all()

    station_dicts = [
        {
            "id": s.id,
            "name": s.name,
            "latitude": s.latitude,
            "longitude": s.longitude,
        }
        for s in stations
    ]
    aqi_dicts = [
        {
            "station_id": a.station_id,
            "aqi_value": a.aqi_value,
            "dominant_pollutant": a.dominant_pollutant,
        }
        for a in aqi_rows
    ]

    return build_air_quality_geojson(station_dicts, aqi_dicts)


@router.get("/water")
def get_water_map(session: SessionDep) -> dict[str, Any]:
    """Return GeoJSON FeatureCollection for water station map layer."""
    stations = session.exec(select(WaterStation).where(WaterStation.is_active)).all()

    features = [
        {
            "type": "Feature",
            "geometry": {
                "type": "Point",
                "coordinates": [s.longitude, s.latitude],
            },
            "properties": {
                "station_id": s.id,
                "name": s.name,
                "river": s.river,
                "district": s.district,
            },
        }
        for s in stations
    ]
    return {"type": "FeatureCollection", "features": features}


@router.get("/districts")
def get_district_scores(session: SessionDep) -> list[dict[str, Any]]:
    """Return environment scores per district for choropleth layer.

    Uses nearest-station interpolation for full district coverage.
    """
    aqi_map = get_district_aqi_map(session)

    districts = []
    for district_name in sorted(aqi_map.keys()):
        aqi_info = aqi_map[district_name]
        avg_aqi = aqi_info["avg_aqi"]

        noise_periods = get_noise_stats_by_period(session, district_name)
        day_db = noise_periods["day"]["avg_db_high"] if noise_periods["day"] else None
        night_db = noise_periods["night"]["avg_db_high"] if noise_periods["night"] else None
        noise_sub = compute_noise_sub_score(day_db=day_db, night_db=night_db)

        score = compute_district_score(air=avg_aqi, noise=noise_sub)

        districts.append(
            {
                "district": district_name,
                "avg_aqi": avg_aqi,
                "noise_day_db": day_db,
                "noise_night_db": night_db,
                "score": score,
                "is_interpolated": aqi_info["is_interpolated"],
                "nearest_station_id": aqi_info["nearest_station_id"],
                "distance_km": aqi_info["distance_km"],
            }
        )

    return districts


@router.get("/air/history")
def get_air_quality_history(
    session: SessionDep,
    timestamp: str = Query(..., description="ISO timestamp to query"),
) -> dict[str, Any]:
    """Return GeoJSON of air quality at a historical point in time.

    Finds the closest AQI record per station within +/-30min of the
    requested timestamp.
    """
    from datetime import datetime, timedelta

    target = datetime.fromisoformat(timestamp)
    window_start = target - timedelta(minutes=30)
    window_end = target + timedelta(minutes=30)

    stations = session.exec(select(Station).where(Station.is_active)).all()

    # Find closest record per station within the window
    subq = (
        select(
            AqiHourly.station_id,
            func.max(AqiHourly.computed_at).label("closest"),
        )
        .where(
            AqiHourly.computed_at >= window_start,
            AqiHourly.computed_at <= window_end,
        )
        .group_by(AqiHourly.station_id)
        .subquery()
    )
    aqi_rows = session.exec(
        select(AqiHourly).join(
            subq,
            (AqiHourly.station_id == subq.c.station_id) & (AqiHourly.computed_at == subq.c.closest),
        )
    ).all()

    station_dicts = [
        {
            "id": s.id,
            "name": s.name,
            "latitude": s.latitude,
            "longitude": s.longitude,
        }
        for s in stations
    ]
    aqi_dicts = [
        {
            "station_id": a.station_id,
            "aqi_value": a.aqi_value,
            "dominant_pollutant": a.dominant_pollutant,
        }
        for a in aqi_rows
    ]

    return build_air_quality_geojson(station_dicts, aqi_dicts)
