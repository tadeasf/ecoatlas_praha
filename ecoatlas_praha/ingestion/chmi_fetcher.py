"""CHMU (Cesky hydrometeorologicky ustav) air quality data fetcher.

Uses the data-provider.chmi.cz JSON API (not legacy CSV).
"""

import re
from dataclasses import dataclass
from datetime import datetime

import httpx
from loguru import logger
from sqlmodel import Session, select

from ecoatlas_praha.models.aqi import AqiHourly
from ecoatlas_praha.models.ingestion_log import IngestionLog
from ecoatlas_praha.models.measurement import Measurement
from ecoatlas_praha.models.station import Station
from ecoatlas_praha.services.aqi_calculator import calculate_iko

CHMU_API_BASE = "https://data-provider.chmi.cz/api"
GRAPH_URL = f"{CHMU_API_BASE}/graphs/graf.ovzdusi-kvalita"
STATION_META_URL = f"{CHMU_API_BASE}/stations/data/ovzdusi"
TABLE_URL = f"{CHMU_API_BASE}/data/tab/ovzdusi.stanice.kvalita.grouped"

# Known Prague station codes
PRAGUE_STATION_CODES = [
    "ABRE",
    "AHOL",
    "ACHO",
    "AKAL",
    "AKOB",
    "ALEG",
    "ALER",
    "ALIB",
    "APRU",
    "AREP",
    "ARER",
    "ARIE",
    "ASRO",
    "ASTO",
    "ASUC",
    "AVRS",
    "AVYN",
]

# Mapping from CHMU graph key to our pollutant code
POLLUTANT_MAP = {
    "SO2_1H": "SO2",
    "NO2_1H": "NO2",
    "CO_1H": "CO",
    "PM10_1H": "PM10",
    "PM2_5_1H": "PM2.5",
    "O3_1H": "O3",
}


@dataclass
class ChmuRecord:
    """Parsed CHMU measurement record."""

    station_id: str
    measured_at: datetime
    pollutant: str
    value: float
    value_type: str = "1h_avg"


def _parse_dms_coord(dms_str: str) -> float | None:
    """Parse DMS coordinate string like '14° 26´ 45.360 vd' to decimal degrees.

    Args:
        dms_str: DMS string from CHMU API.

    Returns:
        Decimal degrees or None if parsing fails.
    """
    match = re.search(r"(\d+)°\s*(\d+)[´']\s*([\d.]+)", dms_str)
    if not match:
        return None
    degrees = int(match.group(1))
    minutes = int(match.group(2))
    seconds = float(match.group(3))
    return degrees + minutes / 60 + seconds / 3600


async def fetch_station_metadata(
    client: httpx.AsyncClient,
    station_code: str,
) -> dict | None:
    """Fetch metadata for a single station.

    Args:
        client: HTTP client.
        station_code: CHMU station code (e.g. 'ALIB').

    Returns:
        Dict with station fields or None on failure.
    """
    try:
        resp = await client.get(f"{STATION_META_URL}/{station_code}", timeout=15)
        resp.raise_for_status()
        data = resp.json()
    except httpx.HTTPError, ValueError:
        logger.warning("Failed to fetch metadata for {}", station_code)
        return None

    add_info = data.get("addInfo", {})
    longitude = _parse_dms_coord(data.get("x", ""))
    latitude = _parse_dms_coord(data.get("y", ""))

    if longitude is None or latitude is None:
        logger.warning("Could not parse coordinates for {}", station_code)
        return None

    return {
        "id": station_code,
        "name": add_info.get("location", station_code),
        "latitude": latitude,
        "longitude": longitude,
        "district": add_info.get("districtName"),
        "station_type": add_info.get("eoiStationType"),
        "is_active": True,
    }


async def sync_stations(session: Session, client: httpx.AsyncClient) -> int:
    """Sync Prague station metadata from CHMU API.

    Args:
        session: DB session.
        client: HTTP client.

    Returns:
        Number of stations upserted.
    """
    count = 0
    for code in PRAGUE_STATION_CODES:
        meta = await fetch_station_metadata(client, code)
        if meta is None:
            continue

        existing = session.get(Station, code)
        if existing:
            for key, val in meta.items():
                if key != "id":
                    setattr(existing, key, val)
            existing.updated_at = datetime.utcnow()
            session.add(existing)
        else:
            session.add(Station(**meta))
        count += 1

    session.commit()
    logger.info("Synced {} Prague stations", count)
    return count


async def fetch_station_graph(
    client: httpx.AsyncClient,
    station_code: str,
) -> list[ChmuRecord]:
    """Fetch hourly time-series data for a station from the graph API.

    Args:
        client: HTTP client.
        station_code: CHMU station code.

    Returns:
        List of parsed ChmuRecord objects.
    """
    try:
        resp = await client.get(f"{GRAPH_URL}/{station_code}", timeout=15)
        resp.raise_for_status()
        data = resp.json()
    except httpx.HTTPError, ValueError:
        logger.warning("Failed to fetch graph data for {}", station_code)
        return []

    records = []
    for point in data.get("dataPoints", []):
        timestamp_str = point.get("timestamp")
        if not timestamp_str:
            continue
        measured_at = datetime.fromisoformat(timestamp_str.replace("Z", "+00:00"))

        values = point.get("values", {})
        for chmu_key, pollutant in POLLUTANT_MAP.items():
            raw = values.get(chmu_key)
            if raw is None:
                continue
            try:
                value = float(raw)
            except ValueError, TypeError:
                continue
            records.append(
                ChmuRecord(
                    station_id=station_code,
                    measured_at=measured_at,
                    pollutant=pollutant,
                    value=value,
                )
            )

    return records


def _measurement_exists(session: Session, record: ChmuRecord) -> bool:
    """Check if a measurement already exists in the DB."""
    stmt = select(Measurement).where(
        Measurement.station_id == record.station_id,
        Measurement.measured_at == record.measured_at,
        Measurement.pollutant == record.pollutant,
        Measurement.value_type == record.value_type,
    )
    return session.exec(stmt).first() is not None


def _store_records(session: Session, records: list[ChmuRecord]) -> tuple[int, int]:
    """Store records in DB, skipping duplicates.

    Returns:
        Tuple of (inserted, skipped).
    """
    inserted = 0
    skipped = 0
    for record in records:
        if _measurement_exists(session, record):
            skipped += 1
            continue
        session.add(
            Measurement(
                station_id=record.station_id,
                measured_at=record.measured_at,
                pollutant=record.pollutant,
                value=record.value,
                value_type=record.value_type,
            )
        )
        inserted += 1

    session.commit()
    return inserted, skipped


def _compute_and_store_aqi(session: Session, station_id: str) -> None:
    """Compute AQI from latest measurements and store in DB."""
    latest_by_pollutant: dict[str, float] = {}
    latest_time: datetime | None = None

    for pollutant in ["PM10", "PM2.5", "NO2", "O3", "SO2"]:
        stmt = (
            select(Measurement)
            .where(
                Measurement.station_id == station_id,
                Measurement.pollutant == pollutant,
                Measurement.value_type == "1h_avg",
            )
            .order_by(Measurement.measured_at.desc())
            .limit(1)
        )
        m = session.exec(stmt).first()
        if m:
            latest_by_pollutant[pollutant] = m.value
            if latest_time is None or m.measured_at > latest_time:
                latest_time = m.measured_at

    if not latest_by_pollutant or latest_time is None:
        return

    try:
        result = calculate_iko(latest_by_pollutant)
    except ValueError:
        return

    session.add(
        AqiHourly(
            station_id=station_id,
            computed_at=latest_time,
            aqi_value=result.overall_index,
            aqi_category=result.category_en,
            dominant_pollutant=result.dominant_pollutant,
        )
    )
    session.commit()


async def ingest_chmu_hourly(session: Session, client: httpx.AsyncClient) -> IngestionLog:
    """Run a full CHMU ingestion cycle: fetch, store, compute AQI.

    Args:
        session: DB session.
        client: HTTP client.

    Returns:
        IngestionLog record.
    """
    total_inserted = 0
    total_skipped = 0

    try:
        for code in PRAGUE_STATION_CODES:
            records = await fetch_station_graph(client, code)
            inserted, skipped = _store_records(session, records)
            total_inserted += inserted
            total_skipped += skipped
            _compute_and_store_aqi(session, code)

        log = IngestionLog(
            source="chmu",
            records_inserted=total_inserted,
            records_skipped=total_skipped,
            status="success",
        )
    except Exception as exc:
        logger.error("CHMU ingestion failed: {}", exc)
        log = IngestionLog(
            source="chmu",
            records_inserted=total_inserted,
            records_skipped=total_skipped,
            status="error",
            error_message=str(exc),
        )

    session.add(log)
    session.commit()
    logger.info(
        "CHMU ingestion: {} inserted, {} skipped, status={}",
        log.records_inserted,
        log.records_skipped,
        log.status,
    )
    return log
