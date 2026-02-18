"""Environment overview API endpoints."""

from typing import Any

from fastapi import APIRouter, Query

from ecoatlas_praha.api.dependencies import SessionDep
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
