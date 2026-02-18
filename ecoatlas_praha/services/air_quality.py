"""Air quality query helpers and trend analysis."""

from datetime import datetime, timedelta

from sqlalchemy import func
from sqlmodel import Session, select

from ecoatlas_praha.models.aqi import AqiHourly
from ecoatlas_praha.models.measurement import Measurement


def get_station_trend(
    session: Session,
    station_id: str,
    pollutant: str,
    hours: int = 24,
) -> list[dict]:
    """Get hourly trend data for a station/pollutant.

    Args:
        session: DB session.
        station_id: Station ID.
        pollutant: Pollutant code.
        hours: Number of hours to look back.

    Returns:
        List of {measured_at, value} dicts.
    """
    cutoff = datetime.utcnow() - timedelta(hours=hours)
    stmt = (
        select(Measurement)
        .where(
            Measurement.station_id == station_id,
            Measurement.pollutant == pollutant.upper(),
            Measurement.measured_at >= cutoff,
        )
        .order_by(Measurement.measured_at)
    )
    return [
        {"measured_at": m.measured_at.isoformat(), "value": m.value}
        for m in session.exec(stmt).all()
    ]


def get_aqi_stats(session: Session, station_id: str | None = None) -> dict:
    """Get AQI statistics.

    Args:
        session: DB session.
        station_id: Optional station filter.

    Returns:
        Dict with avg, min, max AQI values.
    """
    stmt = select(
        func.avg(AqiHourly.aqi_value).label("avg"),
        func.min(AqiHourly.aqi_value).label("min"),
        func.max(AqiHourly.aqi_value).label("max"),
        func.count(AqiHourly.id).label("count"),
    )
    if station_id:
        stmt = stmt.where(AqiHourly.station_id == station_id)

    row = session.exec(stmt).one()
    return {
        "avg_aqi": round(float(row.avg), 2) if row.avg else None,
        "min_aqi": row.min,
        "max_aqi": row.max,
        "record_count": row.count,
    }


def get_limit_exceedances(session: Session, hours: int = 24) -> list[dict]:
    """Find recent measurements exceeding EU limit values.

    EU hourly limits (ug/m3): PM10=50(24h), NO2=200, O3=180, SO2=350.

    Args:
        session: DB session.
        hours: Hours to look back.

    Returns:
        List of exceedance dicts.
    """
    limits = {"PM10": 90, "NO2": 200, "O3": 180, "SO2": 350, "PM2.5": 50}
    cutoff = datetime.utcnow() - timedelta(hours=hours)
    exceedances = []

    for pollutant, limit in limits.items():
        stmt = (
            select(Measurement)
            .where(
                Measurement.pollutant == pollutant,
                Measurement.value > limit,
                Measurement.measured_at >= cutoff,
            )
            .order_by(Measurement.measured_at.desc())
        )
        for m in session.exec(stmt).all():
            exceedances.append(
                {
                    "station_id": m.station_id,
                    "pollutant": m.pollutant,
                    "value": m.value,
                    "limit": limit,
                    "measured_at": m.measured_at.isoformat(),
                    "exceedance_pct": round((m.value / limit - 1) * 100, 1),
                }
            )

    return exceedances
