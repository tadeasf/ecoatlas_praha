"""Water quality API endpoints."""

from typing import Any

from fastapi import APIRouter, Query
from sqlmodel import select

from ecoatlas_praha.api.dependencies import PaginationDep, SessionDep
from ecoatlas_praha.models.water import WaterMeasurement, WaterStation
from ecoatlas_praha.services.water_service import get_water_stats

router = APIRouter(prefix="/water", tags=["water"])


@router.get("/stations")
def list_water_stations(session: SessionDep) -> list[dict[str, Any]]:
    """List all water quality monitoring stations."""
    stations = session.exec(
        select(WaterStation).where(WaterStation.is_active).order_by(WaterStation.name)
    ).all()
    return [
        {
            "id": s.id,
            "name": s.name,
            "river": s.river,
            "latitude": s.latitude,
            "longitude": s.longitude,
            "district": s.district,
        }
        for s in stations
    ]


@router.get("/measurements")
def list_water_measurements(
    session: SessionDep,
    pagination: PaginationDep,
    station_id: str | None = Query(None),
    parameter: str | None = Query(None),
) -> list[dict[str, Any]]:
    """List water measurements with optional filtering."""
    stmt = select(WaterMeasurement)
    if station_id:
        stmt = stmt.where(WaterMeasurement.station_id == station_id)
    if parameter:
        stmt = stmt.where(WaterMeasurement.parameter == parameter)
    stmt = (
        stmt.order_by(WaterMeasurement.measured_at.desc())
        .offset(pagination["offset"])
        .limit(pagination["limit"])
    )
    return [
        {
            "id": m.id,
            "station_id": m.station_id,
            "measured_at": m.measured_at.isoformat(),
            "parameter": m.parameter,
            "value": m.value,
            "unit": m.unit,
        }
        for m in session.exec(stmt).all()
    ]


@router.get("/stats")
def water_stats(
    session: SessionDep,
    station_id: str | None = Query(None),
) -> dict[str, Any]:
    """Get water measurement statistics."""
    return get_water_stats(session, station_id)
