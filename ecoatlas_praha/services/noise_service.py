"""Noise data query helpers."""

from sqlalchemy import func
from sqlmodel import Session, select

from ecoatlas_praha.models.noise import NoiseZone


def get_noise_stats(session: Session, district: str | None = None) -> dict:
    """Get noise zone statistics.

    Args:
        session: DB session.
        district: Optional district filter.

    Returns:
        Stats dict with zone counts and average dB levels.
    """
    stmt = select(
        func.count(NoiseZone.id).label("count"),
        func.avg(NoiseZone.db_low).label("avg_db_low"),
        func.avg(NoiseZone.db_high).label("avg_db_high"),
    )
    if district:
        stmt = stmt.where(NoiseZone.district == district)

    row = session.exec(stmt).one()
    return {
        "zone_count": row.count,
        "avg_db_low": round(float(row.avg_db_low), 1) if row.avg_db_low else None,
        "avg_db_high": round(float(row.avg_db_high), 1) if row.avg_db_high else None,
    }


def get_noise_stats_by_period(
    session: Session, district: str | None = None
) -> dict[str, dict | None]:
    """Get noise statistics split by day (Lden) and night (Ln) periods.

    Args:
        session: DB session.
        district: Optional district filter.

    Returns:
        Dict with "day" and "night" keys, each mapping to
        {zone_count, avg_db_low, avg_db_high} or None if no data.
    """
    result: dict[str, dict | None] = {"day": None, "night": None}

    for period, indicator in (("day", "Lden"), ("night", "Ln")):
        stmt = select(
            func.count(NoiseZone.id).label("count"),
            func.avg(NoiseZone.db_low).label("avg_db_low"),
            func.avg(NoiseZone.db_high).label("avg_db_high"),
        ).where(NoiseZone.indicator == indicator)
        if district:
            stmt = stmt.where(NoiseZone.district == district)

        row = session.exec(stmt).one()
        if row.count > 0:
            result[period] = {
                "zone_count": row.count,
                "avg_db_low": round(float(row.avg_db_low), 1) if row.avg_db_low else None,
                "avg_db_high": round(float(row.avg_db_high), 1) if row.avg_db_high else None,
            }

    return result


def get_noise_by_source(session: Session) -> list[dict]:
    """Get noise zone counts grouped by source type.

    Args:
        session: DB session.

    Returns:
        List of {noise_source, count, avg_db_high} dicts.
    """
    stmt = (
        select(
            NoiseZone.noise_source,
            func.count(NoiseZone.id).label("count"),
            func.avg(NoiseZone.db_high).label("avg_db_high"),
        )
        .group_by(NoiseZone.noise_source)
        .order_by(func.count(NoiseZone.id).desc())
    )
    return [
        {
            "noise_source": row.noise_source,
            "count": row.count,
            "avg_db_high": round(float(row.avg_db_high), 1) if row.avg_db_high else None,
        }
        for row in session.exec(stmt).all()
    ]
