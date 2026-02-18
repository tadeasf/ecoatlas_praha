"""Golemio API client for Prague air quality data.

Uses the Golemio API (api.golemio.cz) with X-Access-Token header.
Provides a secondary data source alongside CHMU.
"""

from datetime import datetime

import httpx
from loguru import logger
from sqlmodel import Session, select

from ecoatlas_praha.config import get_settings
from ecoatlas_praha.models.ingestion_log import IngestionLog
from ecoatlas_praha.models.measurement import Measurement
from ecoatlas_praha.models.station import Station

GOLEMIO_AQ_URL = "https://api.golemio.cz/v2/airqualitystations"


async def fetch_golemio_stations(client: httpx.AsyncClient) -> list[dict]:
    """Fetch air quality station data from Golemio API.

    Args:
        client: HTTP client.

    Returns:
        List of station feature dicts from GeoJSON response.
    """
    settings = get_settings()
    if not settings.GOLEMIO_API_KEY:
        logger.warning("GOLEMIO_API_KEY not configured, skipping Golemio fetch")
        return []

    headers = {"X-Access-Token": settings.GOLEMIO_API_KEY}
    try:
        resp = await client.get(GOLEMIO_AQ_URL, headers=headers, timeout=20)
        resp.raise_for_status()
        data = resp.json()
    except (httpx.HTTPError, ValueError) as exc:
        logger.error("Golemio API error: {}", exc)
        return []

    return data.get("features", [])


def _upsert_golemio_station(session: Session, feature: dict) -> str | None:
    """Upsert a station from Golemio GeoJSON feature.

    Returns:
        Station ID or None if invalid.
    """
    props = feature.get("properties", {})
    geometry = feature.get("geometry", {})
    coords = geometry.get("coordinates", [])

    station_id = props.get("id")
    if not station_id or len(coords) < 2:
        return None

    existing = session.get(Station, station_id)
    if existing:
        existing.updated_at = datetime.utcnow()
        session.add(existing)
    else:
        session.add(
            Station(
                id=station_id,
                name=props.get("name", station_id),
                longitude=coords[0],
                latitude=coords[1],
                district=props.get("district"),
                station_type="golemio",
                is_active=True,
            )
        )
    return station_id


def _store_golemio_measurements(
    session: Session,
    feature: dict,
    station_id: str,
) -> tuple[int, int]:
    """Store measurements from a Golemio feature.

    Returns:
        Tuple of (inserted, skipped).
    """
    props = feature.get("properties", {})
    measurements = props.get("measurement", {})
    components = measurements.get("components", [])

    inserted = 0
    skipped = 0

    measured_at_str = measurements.get("updated_at")
    if not measured_at_str:
        return 0, 0

    try:
        measured_at = datetime.fromisoformat(measured_at_str.replace("Z", "+00:00"))
    except ValueError, AttributeError:
        return 0, 0

    for comp in components:
        pollutant = comp.get("type", "").upper().replace(".", "")
        value = comp.get("averaged_time", {}).get("value")
        if pollutant and value is not None:
            exists = session.exec(
                select(Measurement).where(
                    Measurement.station_id == station_id,
                    Measurement.measured_at == measured_at,
                    Measurement.pollutant == pollutant,
                    Measurement.value_type == "1h_avg",
                )
            ).first()
            if exists:
                skipped += 1
            else:
                session.add(
                    Measurement(
                        station_id=station_id,
                        measured_at=measured_at,
                        pollutant=pollutant,
                        value=float(value),
                        value_type="1h_avg",
                    )
                )
                inserted += 1

    return inserted, skipped


async def ingest_golemio(session: Session, client: httpx.AsyncClient) -> IngestionLog:
    """Run Golemio ingestion cycle.

    Args:
        session: DB session.
        client: HTTP client.

    Returns:
        IngestionLog record.
    """
    total_inserted = 0
    total_skipped = 0

    try:
        features = await fetch_golemio_stations(client)
        for feature in features:
            station_id = _upsert_golemio_station(session, feature)
            if station_id:
                ins, skip = _store_golemio_measurements(session, feature, station_id)
                total_inserted += ins
                total_skipped += skip
        session.commit()

        log = IngestionLog(
            source="golemio",
            records_inserted=total_inserted,
            records_skipped=total_skipped,
            status="success",
        )
    except Exception as exc:
        logger.error("Golemio ingestion failed: {}", exc)
        log = IngestionLog(
            source="golemio",
            records_inserted=total_inserted,
            records_skipped=total_skipped,
            status="error",
            error_message=str(exc),
        )

    session.add(log)
    session.commit()
    logger.info(
        "Golemio ingestion: {} inserted, {} skipped, status={}",
        log.records_inserted,
        log.records_skipped,
        log.status,
    )
    return log
