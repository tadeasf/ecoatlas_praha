"""Water quality data query helpers."""

from sqlalchemy import func
from sqlmodel import Session, select

from ecoatlas_praha.models.water import WaterMeasurement, WaterStation


def get_water_stations(session: Session) -> list[WaterStation]:
    """Get all active water stations.

    Args:
        session: DB session.

    Returns:
        List of WaterStation objects.
    """
    return list(
        session.exec(
            select(WaterStation).where(WaterStation.is_active).order_by(WaterStation.name)
        ).all()
    )


def get_water_stats(session: Session, station_id: str | None = None) -> dict:
    """Get water measurement statistics.

    Args:
        session: DB session.
        station_id: Optional station filter.

    Returns:
        Stats dict.
    """
    stmt = select(func.count(WaterMeasurement.id))
    if station_id:
        stmt = stmt.where(WaterMeasurement.station_id == station_id)

    count = session.exec(stmt).one()
    return {"measurement_count": count}
