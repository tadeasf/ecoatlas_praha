"""Map data API endpoints (GeoJSON)."""

from typing import Any

from fastapi import APIRouter
from sqlmodel import select

from ecoatlas_praha.api.dependencies import SessionDep
from ecoatlas_praha.models.aqi import AqiHourly
from ecoatlas_praha.models.station import Station
from ecoatlas_praha.services.geojson_builder import build_air_quality_geojson

router = APIRouter(prefix="/map", tags=["map"])


@router.get("/air")
def get_air_quality_map(session: SessionDep) -> dict[str, Any]:
    """Return GeoJSON FeatureCollection for air quality map layer."""
    from sqlalchemy import func

    stations = session.exec(select(Station).where(Station.is_active)).all()

    # Get latest AQI per station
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
