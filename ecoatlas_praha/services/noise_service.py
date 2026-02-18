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
