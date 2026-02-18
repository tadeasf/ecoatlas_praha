"""Seed Prague station metadata from CHMU API."""

import asyncio
import sys

import httpx
from sqlmodel import Session

import ecoatlas_praha.models  # noqa: F401
from ecoatlas_praha.database import create_engine_instance, create_tables
from ecoatlas_praha.ingestion.chmi_fetcher import sync_stations


async def seed() -> int:
    """Fetch and store station metadata."""
    engine = create_engine_instance()
    create_tables(engine)

    async with httpx.AsyncClient() as client:
        with Session(engine) as session:
            count = await sync_stations(session, client)

    engine.dispose()
    print(f"Seeded {count} Prague stations.")
    return 0


def main() -> int:
    """CLI entry point."""
    return asyncio.run(seed())


if __name__ == "__main__":
    sys.exit(main())
