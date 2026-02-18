"""Measurement API endpoints."""

from fastapi import APIRouter, Query
from sqlmodel import select

from ecoatlas_praha.api.dependencies import PaginationDep, SessionDep
from ecoatlas_praha.models.measurement import Measurement, MeasurementRead

router = APIRouter(prefix="/measurements", tags=["measurements"])


@router.get("", response_model=list[MeasurementRead])
def list_measurements(
    session: SessionDep,
    pagination: PaginationDep,
    station_id: str | None = Query(None, description="Filter by station ID"),
    pollutant: str | None = Query(None, description="Filter by pollutant code"),
) -> list[Measurement]:
    """List measurements with optional filtering."""
    stmt = select(Measurement)
    if station_id:
        stmt = stmt.where(Measurement.station_id == station_id)
    if pollutant:
        stmt = stmt.where(Measurement.pollutant == pollutant.upper())
    stmt = (
        stmt.order_by(Measurement.measured_at.desc())
        .offset(pagination["offset"])
        .limit(pagination["limit"])
    )
    return list(session.exec(stmt).all())


@router.get("/current", response_model=list[MeasurementRead])
def get_current_measurements(
    session: SessionDep,
    station_id: str | None = Query(None, description="Filter by station ID"),
) -> list[Measurement]:
    """Get the most recent measurement for each station/pollutant combo."""
    # Subquery to get latest measurement per station+pollutant
    from sqlalchemy import func

    subq = select(
        Measurement.station_id,
        Measurement.pollutant,
        func.max(Measurement.measured_at).label("latest"),
    ).group_by(Measurement.station_id, Measurement.pollutant)
    if station_id:
        subq = subq.where(Measurement.station_id == station_id)
    subq = subq.subquery()

    stmt = select(Measurement).join(
        subq,
        (Measurement.station_id == subq.c.station_id)
        & (Measurement.pollutant == subq.c.pollutant)
        & (Measurement.measured_at == subq.c.latest),
    )
    return list(session.exec(stmt).all())
