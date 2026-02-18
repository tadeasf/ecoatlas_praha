"""IPR Praha noise data importer.

Imports noise zone GeoJSON from IPR Praha open data, either from a local file
or directly from the ArcGIS REST API at mp.iprpraha.cz.
"""

import json
from pathlib import Path

import httpx
from loguru import logger
from sqlmodel import Session, select

from ecoatlas_praha.models.ingestion_log import IngestionLog
from ecoatlas_praha.models.noise import NoiseZone

# Official IPR Praha ArcGIS Feature Service endpoints
IPR_NOISE_DAY_URL = (
    "https://mp.iprpraha.cz/arcgis/rest/services/Hosted/HM_CUR_HM_EKOLA_DEN_P/FeatureServer/0/query"
)
IPR_NOISE_NIGHT_URL = (
    "https://mp.iprpraha.cz/arcgis/rest/services/Hosted/HM_CUR_HM_EKOLA_NOC_P/FeatureServer/0/query"
)

# API query parameters to get all features as GeoJSON
_QUERY_PARAMS = {
    "where": "1=1",
    "outFields": "*",
    "f": "geojson",
    "resultRecordCount": 5000,
}


def _upsert_features(
    session: Session,
    features: list[dict],
    indicator: str,
    noise_source: str,
) -> tuple[int, int]:
    """Insert noise zone features, skipping duplicates.

    Args:
        session: DB session.
        features: GeoJSON features list.
        indicator: Noise indicator (Lden or Ln).
        noise_source: Source classification for these zones.

    Returns:
        Tuple of (inserted, skipped) counts.
    """
    inserted = 0
    skipped = 0

    for feature in features:
        props = feature.get("properties", {})
        geometry = feature.get("geometry", {})

        zone_id = str(props.get("objectid", props.get("OBJECTID", hash(json.dumps(geometry)))))

        existing = session.exec(
            select(NoiseZone).where(
                NoiseZone.zone_id == zone_id,
                NoiseZone.indicator == indicator,
            )
        ).first()
        if existing:
            skipped += 1
            continue

        session.add(
            NoiseZone(
                zone_id=zone_id,
                district=props.get("MC_NAZEV"),
                noise_source=noise_source,
                indicator=indicator,
                db_low=float(props.get("db_lo", props.get("DB_OD", 0))),
                db_high=float(props.get("db_hi", props.get("DB_DO", 0))),
                geometry_geojson=json.dumps(geometry),
                year=int(props.get("ROK", 2022)),
            )
        )
        inserted += 1

    return inserted, skipped


async def fetch_noise_from_api(session: Session) -> IngestionLog:
    """Download noise zones directly from IPR Praha ArcGIS API.

    Fetches both day (Lden) and night (Ln) noise maps.

    Args:
        session: DB session.

    Returns:
        IngestionLog record.
    """
    total_inserted = 0
    total_skipped = 0

    try:
        async with httpx.AsyncClient(timeout=60.0) as client:
            for url, indicator in [(IPR_NOISE_DAY_URL, "Lden"), (IPR_NOISE_NIGHT_URL, "Ln")]:
                logger.info("Fetching noise data: {} from IPR Praha API", indicator)
                resp = await client.get(url, params=_QUERY_PARAMS)
                resp.raise_for_status()
                data = resp.json()

                features = data.get("features", [])
                ins, skip = _upsert_features(session, features, indicator, "road")
                total_inserted += ins
                total_skipped += skip
                logger.info(
                    "Noise {}: {} features fetched, {} inserted, {} skipped",
                    indicator,
                    len(features),
                    ins,
                    skip,
                )

        session.commit()
        log = IngestionLog(
            source="ipr_noise",
            records_inserted=total_inserted,
            records_skipped=total_skipped,
            status="success",
        )

    except Exception as exc:
        logger.error("Noise API import failed: {}", exc)
        log = IngestionLog(
            source="ipr_noise",
            records_inserted=total_inserted,
            records_skipped=total_skipped,
            status="error",
            error_message=str(exc),
        )

    session.add(log)
    session.commit()
    logger.info(
        "Noise import: {} inserted, {} skipped, status={}",
        log.records_inserted,
        log.records_skipped,
        log.status,
    )
    return log


def import_noise_geojson(session: Session, geojson_path: Path) -> IngestionLog:
    """Import noise zones from a local GeoJSON file.

    Args:
        session: DB session.
        geojson_path: Path to the GeoJSON file.

    Returns:
        IngestionLog record.
    """
    inserted = 0
    skipped = 0

    try:
        with open(geojson_path, encoding="utf-8") as f:
            data = json.load(f)

        features = data.get("features", [])
        inserted, skipped = _upsert_features(
            session, features, indicator="Lden", noise_source="road"
        )

        session.commit()
        log = IngestionLog(
            source="ipr_noise",
            records_inserted=inserted,
            records_skipped=skipped,
            status="success",
        )

    except Exception as exc:
        logger.error("Noise import failed: {}", exc)
        log = IngestionLog(
            source="ipr_noise",
            records_inserted=inserted,
            records_skipped=skipped,
            status="error",
            error_message=str(exc),
        )

    session.add(log)
    session.commit()
    logger.info(
        "Noise import: {} inserted, {} skipped, status={}",
        log.records_inserted,
        log.records_skipped,
        log.status,
    )
    return log
