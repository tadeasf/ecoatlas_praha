"""Station API endpoints."""

from fastapi import APIRouter, HTTPException
from sqlmodel import select

from ecoatlas_praha.api.dependencies import PaginationDep, SessionDep
from ecoatlas_praha.models.station import Station, StationRead

router = APIRouter(prefix="/stations", tags=["stations"])


@router.get("", response_model=list[StationRead])
def list_stations(session: SessionDep, pagination: PaginationDep) -> list[Station]:
    """List all air quality monitoring stations."""
    stmt = (
        select(Station)
        .offset(pagination["offset"])
        .limit(pagination["limit"])
        .order_by(Station.name)
    )
    return list(session.exec(stmt).all())


@router.get("/{station_id}", response_model=StationRead)
def get_station(station_id: str, session: SessionDep) -> Station:
    """Get a single station by ID."""
    station = session.get(Station, station_id)
    if not station:
        raise HTTPException(status_code=404, detail="Station not found")
    return station
