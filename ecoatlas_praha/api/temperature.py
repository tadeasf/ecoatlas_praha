"""Temperature data API endpoints."""

from datetime import datetime, timedelta
from typing import Any

from fastapi import APIRouter, Query
from sqlmodel import select

from ecoatlas_praha.api.dependencies import SessionDep
from ecoatlas_praha.models.temperature import TemperatureHourly
from ecoatlas_praha.services.temperature_service import (
    get_city_temperature_overview,
    get_temperature_deviation,
)

router = APIRouter(prefix="/temperature", tags=["temperature"])


@router.get("/current")
def get_current_temperature(session: SessionDep) -> list[dict[str, Any]]:
    """Get current temperature per district."""
    return get_city_temperature_overview(session)


@router.get("/deviation")
def get_deviation(
    session: SessionDep,
    district: str = Query(..., description="District name"),
) -> dict[str, Any]:
    """Get temperature deviation from ideal for a district."""
    return get_temperature_deviation(session, district)


@router.get("/history")
def get_temperature_history(
    session: SessionDep,
    district: str = Query(..., description="District name"),
    days: int = Query(7, ge=1, le=365),
) -> list[dict[str, Any]]:
    """Get historical temperature trend for a district.

    Args:
        session: DB session.
        district: District name.
        days: Number of days of history.

    Returns:
        List of hourly temperature records.
    """
    cutoff = datetime.utcnow() - timedelta(days=days)

    rows = session.exec(
        select(TemperatureHourly)
        .where(
            TemperatureHourly.district == district,
            TemperatureHourly.timestamp >= cutoff,
        )
        .order_by(TemperatureHourly.timestamp)
    ).all()

    return [
        {
            "timestamp": r.timestamp.isoformat(),
            "temperature_c": r.temperature_c,
            "feels_like_c": r.feels_like_c,
            "humidity_pct": r.humidity_pct,
        }
        for r in rows
    ]
