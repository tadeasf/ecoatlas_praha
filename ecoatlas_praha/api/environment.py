"""Environment overview API endpoints."""

from datetime import datetime, timedelta
from typing import Any

from fastapi import APIRouter, Query
from sqlalchemy import func
from sqlmodel import select

from ecoatlas_praha.api.dependencies import SessionDep
from ecoatlas_praha.models.aqi import AqiHourly
from ecoatlas_praha.services.air_quality import (
    get_aqi_stats,
    get_limit_exceedances,
    get_station_trend,
)
from ecoatlas_praha.services.environment_score import compute_district_score
from ecoatlas_praha.services.noise_service import get_noise_stats

router = APIRouter(prefix="/environment", tags=["environment"])


@router.get("/score")
def get_environment_score(
    session: SessionDep,
    district: str | None = Query(None, description="District name"),
) -> dict[str, Any]:
    """Get composite environment score for a district or city-wide."""
    air_stats = get_aqi_stats(session)
    noise_stats = get_noise_stats(session, district)

    air_val = air_stats["avg_aqi"]
    noise_val = noise_stats["avg_db_high"]

    score = compute_district_score(air=air_val, noise=noise_val)
    return {
        "score": score,
        "district": district or "Praha (city-wide)",
        "components": {
            "air_quality": {"avg_aqi": air_val},
            "noise": {"avg_db_high": noise_val},
        },
    }


@router.get("/alerts")
def get_alerts(
    session: SessionDep,
    hours: int = Query(24, ge=1, le=168),
) -> list[dict[str, Any]]:
    """Get active limit exceedances / alerts."""
    return get_limit_exceedances(session, hours)


@router.get("/trends")
def get_trends(
    session: SessionDep,
    station_id: str = Query(..., description="Station ID"),
    pollutant: str = Query("PM10", description="Pollutant code"),
    hours: int = Query(24, ge=1, le=168),
) -> list[dict[str, Any]]:
    """Get hourly trend data for a station/pollutant."""
    return get_station_trend(session, station_id, pollutant, hours)


@router.get("/city-trend")
def get_city_trend(
    session: SessionDep,
    hours: int = Query(24, ge=1, le=8760),
) -> list[dict[str, Any]]:
    """Get hourly city-wide average AQI trend.

    Groups aqi_hourly by hour and averages across all stations.
    """
    cutoff = datetime.utcnow() - timedelta(hours=hours)

    stmt = (
        select(
            func.strftime("%Y-%m-%dT%H:00:00", AqiHourly.computed_at).label("hour"),
            func.avg(AqiHourly.aqi_value).label("avg_aqi"),
            func.count(AqiHourly.station_id).label("station_count"),
        )
        .where(AqiHourly.computed_at >= cutoff)
        .group_by(func.strftime("%Y-%m-%dT%H:00:00", AqiHourly.computed_at))
        .order_by(func.strftime("%Y-%m-%dT%H:00:00", AqiHourly.computed_at))
    )

    return [
        {
            "hour": row.hour,
            "avg_aqi": round(float(row.avg_aqi), 2) if row.avg_aqi else None,
            "station_count": row.station_count,
        }
        for row in session.exec(stmt).all()
    ]
