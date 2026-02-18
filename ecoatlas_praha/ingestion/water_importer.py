"""CHMU hydrology / water quality data importer.

Imports water station metadata and measurements from CHMU's hydrology data.
This module is designed to be pluggable — water data availability may vary.
"""

from datetime import datetime

import httpx
from loguru import logger
from sqlmodel import Session, select

from ecoatlas_praha.models.ingestion_log import IngestionLog
from ecoatlas_praha.models.water import WaterMeasurement, WaterStation

CHMU_HYDRO_API = "https://data-provider.chmi.cz/api"


async def fetch_water_stations(client: httpx.AsyncClient) -> list[dict]:
    """Fetch water quality station metadata from CHMU.

    Args:
        client: HTTP client.

    Returns:
        List of station dicts.
    """
    try:
        resp = await client.get(
            f"{CHMU_HYDRO_API}/data/tab/hydro.stanice.kvalita",
            timeout=20,
        )
        resp.raise_for_status()
        data = resp.json()
        return data.get("data", [])
    except (httpx.HTTPError, ValueError) as exc:
        logger.warning("Failed to fetch water stations: {}", exc)
        return []


def _upsert_water_station(session: Session, station_data: dict) -> str | None:
    """Upsert a water station from CHMU data.

    Returns:
        Station ID or None.
    """
    station_id = station_data.get("station_code")
    if not station_id:
        return None

    existing = session.get(WaterStation, station_id)
    if existing:
        existing.is_active = True
        session.add(existing)
    else:
        session.add(
            WaterStation(
                id=station_id,
                name=station_data.get("station_name", station_id),
                river=station_data.get("river", "unknown"),
                latitude=float(station_data.get("latitude", 0)),
                longitude=float(station_data.get("longitude", 0)),
                district=station_data.get("district"),
            )
        )
    return station_id


def _store_water_measurement(
    session: Session,
    station_id: str,
    parameter: str,
    value: float,
    unit: str,
    measured_at: datetime,
) -> bool:
    """Store a water measurement, returning True if inserted."""
    exists = session.exec(
        select(WaterMeasurement).where(
            WaterMeasurement.station_id == station_id,
            WaterMeasurement.measured_at == measured_at,
            WaterMeasurement.parameter == parameter,
        )
    ).first()
    if exists:
        return False

    session.add(
        WaterMeasurement(
            station_id=station_id,
            measured_at=measured_at,
            parameter=parameter,
            value=value,
            unit=unit,
        )
    )
    return True


async def ingest_water_data(session: Session, client: httpx.AsyncClient) -> IngestionLog:
    """Run water data ingestion cycle.

    Args:
        session: DB session.
        client: HTTP client.

    Returns:
        IngestionLog record.
    """
    total_inserted = 0
    total_skipped = 0

    try:
        stations = await fetch_water_stations(client)
        for station_data in stations:
            _upsert_water_station(session, station_data)
        session.commit()

        log = IngestionLog(
            source="chmu_water",
            records_inserted=total_inserted,
            records_skipped=total_skipped,
            status="success",
        )

    except Exception as exc:
        logger.error("Water ingestion failed: {}", exc)
        log = IngestionLog(
            source="chmu_water",
            records_inserted=total_inserted,
            records_skipped=total_skipped,
            status="error",
            error_message=str(exc),
        )

    session.add(log)
    session.commit()
    return log
