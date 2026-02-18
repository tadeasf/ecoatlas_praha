"""Air Quality Index API endpoints."""

from fastapi import APIRouter, Query
from sqlmodel import select

from ecoatlas_praha.api.dependencies import PaginationDep, SessionDep
from ecoatlas_praha.models.aqi import AqiHourly, AqiRead

router = APIRouter(prefix="/aqi", tags=["aqi"])


@router.get("", response_model=list[AqiRead])
def get_current_aqi(
    session: SessionDep,
    station_id: str | None = Query(None, description="Filter by station ID"),
) -> list[AqiHourly]:
    """Get latest AQI values for all stations (or a specific one)."""
    from sqlalchemy import func

    subq = select(
        AqiHourly.station_id,
        func.max(AqiHourly.computed_at).label("latest"),
    ).group_by(AqiHourly.station_id)
    if station_id:
        subq = subq.where(AqiHourly.station_id == station_id)
    subq = subq.subquery()

    stmt = select(AqiHourly).join(
        subq,
        (AqiHourly.station_id == subq.c.station_id) & (AqiHourly.computed_at == subq.c.latest),
    )
    return list(session.exec(stmt).all())


@router.get("/history", response_model=list[AqiRead])
def get_aqi_history(
    session: SessionDep,
    pagination: PaginationDep,
    station_id: str | None = Query(None, description="Filter by station ID"),
) -> list[AqiHourly]:
    """Get AQI history with pagination."""
    stmt = select(AqiHourly)
    if station_id:
        stmt = stmt.where(AqiHourly.station_id == station_id)
    stmt = (
        stmt.order_by(AqiHourly.computed_at.desc())
        .offset(pagination["offset"])
        .limit(pagination["limit"])
    )
    return list(session.exec(stmt).all())
