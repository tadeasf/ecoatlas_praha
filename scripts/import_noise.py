"""Import noise data from IPR Praha API or local GeoJSON file."""

import asyncio
import sys
from pathlib import Path

from sqlmodel import Session

import ecoatlas_praha.models  # noqa: F401
from ecoatlas_praha.database import create_engine_instance, create_tables
from ecoatlas_praha.ingestion.noise_importer import fetch_noise_from_api, import_noise_geojson


async def _import_from_api() -> int:
    """Download and import noise data from IPR Praha ArcGIS API."""
    engine = create_engine_instance()
    create_tables(engine)

    with Session(engine) as session:
        log = await fetch_noise_from_api(session)

    engine.dispose()
    print(f"Noise import: {log.records_inserted} inserted, {log.records_skipped} skipped")
    return 0 if log.status == "success" else 1


def _import_from_file(path: Path) -> int:
    """Import noise data from a local GeoJSON file."""
    engine = create_engine_instance()
    create_tables(engine)

    with Session(engine) as session:
        log = import_noise_geojson(session, path)

    engine.dispose()
    print(f"Noise import: {log.records_inserted} inserted, {log.records_skipped} skipped")
    return 0 if log.status == "success" else 1


def main() -> int:
    """CLI entry point.

    Usage:
        python scripts/import_noise.py                  # Download from IPR Praha API
        python scripts/import_noise.py <file.geojson>   # Import from local file
    """
    if len(sys.argv) < 2:
        print("Downloading noise data from IPR Praha API...")
        return asyncio.run(_import_from_api())

    geojson_path = Path(sys.argv[1])
    if not geojson_path.exists():
        print(f"File not found: {geojson_path}")
        return 1

    return _import_from_file(geojson_path)


if __name__ == "__main__":
    sys.exit(main())
