"""Temperature deviation service.

Computes temperature deviations from ideal monthly ranges based on
Prague climate normals from CHMU data.
"""

from datetime import datetime
from typing import Any

from sqlalchemy import func
from sqlmodel import Session, select

from ecoatlas_praha.models.temperature import TemperatureHourly, TemperatureMonthlyNorm

# Prague climate normals (°C) — based on CHMU 1991-2020 averages
# Each tuple: (ideal_low, ideal_high) for comfortable outdoor range
_PRAGUE_MONTHLY_NORMS: list[tuple[float, float]] = [
    (-3.0, 2.0),  # Jan
    (-2.0, 4.0),  # Feb
    (1.0, 9.0),  # Mar
    (5.0, 15.0),  # Apr
    (9.0, 20.0),  # May
    (13.0, 24.0),  # Jun
    (15.0, 26.0),  # Jul
    (14.0, 26.0),  # Aug
    (10.0, 21.0),  # Sep
    (5.0, 14.0),  # Oct
    (1.0, 7.0),  # Nov
    (-2.0, 3.0),  # Dec
]


def seed_monthly_norms(session: Session) -> int:
    """Populate TemperatureMonthlyNorm table with Prague climate normals.

    Args:
        session: DB session.

    Returns:
        Number of records inserted.
    """
    inserted = 0
    for month_idx, (low, high) in enumerate(_PRAGUE_MONTHLY_NORMS, start=1):
        existing = session.exec(
            select(TemperatureMonthlyNorm).where(TemperatureMonthlyNorm.month == month_idx)
        ).first()
        if existing:
            continue

        session.add(
            TemperatureMonthlyNorm(
                month=month_idx,
                ideal_temp_low=low,
                ideal_temp_high=high,
            )
        )
        inserted += 1

    if inserted:
        session.commit()
    return inserted


def _get_norm_for_month(session: Session, month: int) -> dict[str, float] | None:
    """Get the ideal temperature range for a given month.

    Args:
        session: DB session.
        month: Month number (1-12).

    Returns:
        Dict with ideal_low and ideal_high, or None.
    """
    norm = session.exec(
        select(TemperatureMonthlyNorm).where(TemperatureMonthlyNorm.month == month)
    ).first()
    if norm:
        return {"ideal_low": norm.ideal_temp_low, "ideal_high": norm.ideal_temp_high}

    # Fallback to hardcoded norms
    if 1 <= month <= 12:
        low, high = _PRAGUE_MONTHLY_NORMS[month - 1]
        return {"ideal_low": low, "ideal_high": high}
    return None


def _classify_deviation(temp: float, ideal_low: float, ideal_high: float) -> str:
    """Classify temperature relative to ideal range.

    Args:
        temp: Current temperature in °C.
        ideal_low: Lower bound of comfortable range.
        ideal_high: Upper bound of comfortable range.

    Returns:
        One of 'too_cold', 'comfortable', 'too_hot'.
    """
    if temp < ideal_low:
        return "too_cold"
    if temp > ideal_high:
        return "too_hot"
    return "comfortable"


def get_temperature_deviation(
    session: Session,
    district: str,
    month: int | None = None,
) -> dict[str, Any]:
    """Get current temperature deviation for a district.

    Args:
        session: DB session.
        district: District name.
        month: Month number (defaults to current month).

    Returns:
        Dict with current_avg, ideal_range, deviation, status.
    """
    if month is None:
        month = datetime.utcnow().month

    norm = _get_norm_for_month(session, month)
    if norm is None:
        return {"current_avg": None, "ideal_range": None, "deviation": None, "status": "unknown"}

    latest = session.exec(
        select(TemperatureHourly)
        .where(TemperatureHourly.district == district)
        .order_by(TemperatureHourly.timestamp.desc())
        .limit(1)
    ).first()

    current_temp = latest.temperature_c if latest else None

    if current_temp is None:
        return {
            "current_avg": None,
            "ideal_range": [norm["ideal_low"], norm["ideal_high"]],
            "deviation": None,
            "status": "no_data",
        }

    midpoint = (norm["ideal_low"] + norm["ideal_high"]) / 2
    deviation = round(current_temp - midpoint, 1)
    status = _classify_deviation(current_temp, norm["ideal_low"], norm["ideal_high"])

    return {
        "current_avg": round(current_temp, 1),
        "ideal_range": [norm["ideal_low"], norm["ideal_high"]],
        "deviation": deviation,
        "status": status,
    }


def get_city_temperature_overview(
    session: Session,
) -> list[dict[str, Any]]:
    """Get temperature overview for all districts with data.

    Args:
        session: DB session.

    Returns:
        List of dicts per district with temperature and deviation info.
    """
    month = datetime.utcnow().month
    norm = _get_norm_for_month(session, month)
    if norm is None:
        return []

    # Get latest temp per district
    subq = (
        select(
            TemperatureHourly.district,
            func.max(TemperatureHourly.timestamp).label("latest"),
        )
        .group_by(TemperatureHourly.district)
        .subquery()
    )
    rows = session.exec(
        select(TemperatureHourly).join(
            subq,
            (TemperatureHourly.district == subq.c.district)
            & (TemperatureHourly.timestamp == subq.c.latest),
        )
    ).all()

    midpoint = (norm["ideal_low"] + norm["ideal_high"]) / 2
    result = []
    for row in rows:
        deviation = round(row.temperature_c - midpoint, 1)
        status = _classify_deviation(row.temperature_c, norm["ideal_low"], norm["ideal_high"])
        result.append(
            {
                "district": row.district,
                "temperature_c": round(row.temperature_c, 1),
                "feels_like_c": round(row.feels_like_c, 1) if row.feels_like_c else None,
                "humidity_pct": round(row.humidity_pct, 1) if row.humidity_pct else None,
                "deviation": deviation,
                "status": status,
                "ideal_range": [norm["ideal_low"], norm["ideal_high"]],
                "timestamp": row.timestamp.isoformat(),
            }
        )

    return sorted(result, key=lambda x: x["district"])
