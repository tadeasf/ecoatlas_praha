"""Noise data API endpoints."""

from typing import Any

from fastapi import APIRouter, Query
from sqlmodel import select

from ecoatlas_praha.api.dependencies import PaginationDep, SessionDep
from ecoatlas_praha.models.noise import NoiseZone
from ecoatlas_praha.services.geojson_builder import build_noise_geojson
from ecoatlas_praha.services.noise_service import get_noise_by_source, get_noise_stats

router = APIRouter(prefix="/noise", tags=["noise"])


@router.get("/zones")
def list_noise_zones(
    session: SessionDep,
    pagination: PaginationDep,
    district: str | None = Query(None, description="Filter by district"),
    noise_source: str | None = Query(None, description="Filter by source type"),
) -> list[dict[str, Any]]:
    """List noise zones with optional filtering."""
    stmt = select(NoiseZone)
    if district:
        stmt = stmt.where(NoiseZone.district == district)
    if noise_source:
        stmt = stmt.where(NoiseZone.noise_source == noise_source)
    stmt = stmt.offset(pagination["offset"]).limit(pagination["limit"])

    zones = session.exec(stmt).all()
    return [
        {
            "id": z.id,
            "zone_id": z.zone_id,
            "district": z.district,
            "noise_source": z.noise_source,
            "indicator": z.indicator,
            "db_low": z.db_low,
            "db_high": z.db_high,
            "year": z.year,
        }
        for z in zones
    ]


@router.get("/map")
def get_noise_map(
    session: SessionDep,
    noise_source: str | None = Query(None),
) -> dict[str, Any]:
    """Return GeoJSON FeatureCollection for noise map layer."""
    stmt = select(NoiseZone)
    if noise_source:
        stmt = stmt.where(NoiseZone.noise_source == noise_source)

    zones = session.exec(stmt).all()
    zone_dicts = [
        {
            "zone_id": z.zone_id,
            "district": z.district,
            "noise_source": z.noise_source,
            "indicator": z.indicator,
            "db_low": z.db_low,
            "db_high": z.db_high,
            "geometry_geojson": z.geometry_geojson,
            "year": z.year,
        }
        for z in zones
    ]
    return build_noise_geojson(zone_dicts)


@router.get("/stats")
def get_stats(
    session: SessionDep,
    district: str | None = Query(None),
) -> dict[str, Any]:
    """Get noise statistics."""
    return get_noise_stats(session, district)


@router.get("/by-source")
def get_by_source(session: SessionDep) -> list[dict[str, Any]]:
    """Get noise zone counts grouped by source type."""
    return get_noise_by_source(session)
