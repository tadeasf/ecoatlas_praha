from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from fastapi import FastAPI
from loguru import logger

import ecoatlas_praha.models  # noqa: F401 — ensure all models register with SQLModel metadata
from ecoatlas_praha.config import get_settings
from ecoatlas_praha.database import create_engine_instance, create_tables
from ecoatlas_praha.ingestion.scheduler import register_jobs
from ecoatlas_praha.utils.logging import setup_logging


async def _initial_sync_if_empty(engine) -> None:
    """Run initial data sync if the database has no stations.

    On first startup (or after a DB wipe), immediately fetches station
    metadata and current measurements instead of waiting for the next
    cron trigger.
    """
    import httpx
    from sqlmodel import Session, select

    from ecoatlas_praha.ingestion.chmi_fetcher import ingest_chmu_hourly, sync_stations
    from ecoatlas_praha.ingestion.noise_importer import fetch_noise_from_api
    from ecoatlas_praha.models.station import Station

    with Session(engine) as session:
        station_count = session.exec(select(Station)).first()

    if station_count is not None:
        logger.info("Database already has data, skipping initial sync")
        return

    logger.info("Empty database detected — running initial data sync")

    async with httpx.AsyncClient(timeout=60.0) as client:
        with Session(engine) as session:
            try:
                count = await sync_stations(session, client)
                logger.info("Initial sync: seeded {} stations", count)
            except Exception as exc:
                logger.error("Initial station sync failed: {}", exc)

        with Session(engine) as session:
            try:
                log = await ingest_chmu_hourly(session, client)
                logger.info(
                    "Initial sync: CHMU ingestion — {} inserted",
                    log.records_inserted,
                )
            except Exception as exc:
                logger.error("Initial CHMU ingestion failed: {}", exc)

    with Session(engine) as session:
        try:
            log = await fetch_noise_from_api(session)
            logger.info(
                "Initial sync: noise import — {} inserted",
                log.records_inserted,
            )
        except Exception as exc:
            logger.error("Initial noise import failed: {}", exc)

    logger.info("Initial data sync complete")


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None]:
    """Manage application startup and shutdown."""
    settings = get_settings()

    # Startup
    setup_logging(settings.LOG_LEVEL)
    logger.info("Starting {} v{}", settings.APP_TITLE, settings.APP_VERSION)

    engine = create_engine_instance()
    create_tables(engine)
    app.state.engine = engine
    logger.info("Database initialized")

    # Initial data sync if DB is empty
    await _initial_sync_if_empty(engine)

    # Scheduler
    scheduler = AsyncIOScheduler()
    register_jobs(scheduler, engine)
    scheduler.start()
    app.state.scheduler = scheduler
    logger.info("Scheduler started")

    yield

    # Shutdown
    scheduler.shutdown(wait=False)
    engine.dispose()
    logger.info("Shutdown complete")
