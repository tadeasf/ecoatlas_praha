"""APScheduler job registration for periodic data ingestion."""

import httpx
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from loguru import logger
from sqlmodel import Session

from ecoatlas_praha.ingestion.chmi_fetcher import ingest_chmu_hourly, sync_stations
from ecoatlas_praha.ingestion.golemio_fetcher import ingest_golemio
from ecoatlas_praha.ingestion.temperature_fetcher import ingest_district_temperatures
from ecoatlas_praha.ingestion.water_importer import ingest_water_data


async def _run_chmu_ingestion(engine) -> None:
    """Job wrapper: run CHMU hourly ingestion."""
    logger.info("Scheduler: starting CHMU ingestion")
    async with httpx.AsyncClient() as client:
        with Session(engine) as session:
            await ingest_chmu_hourly(session, client)


async def _run_station_sync(engine) -> None:
    """Job wrapper: sync station metadata."""
    logger.info("Scheduler: syncing station metadata")
    async with httpx.AsyncClient() as client:
        with Session(engine) as session:
            await sync_stations(session, client)


async def _run_golemio_ingestion(engine) -> None:
    """Job wrapper: run Golemio ingestion."""
    logger.info("Scheduler: starting Golemio ingestion")
    async with httpx.AsyncClient() as client:
        with Session(engine) as session:
            await ingest_golemio(session, client)


async def _run_water_ingestion(engine) -> None:
    """Job wrapper: run water quality ingestion."""
    logger.info("Scheduler: starting water ingestion")
    async with httpx.AsyncClient() as client:
        with Session(engine) as session:
            await ingest_water_data(session, client)


async def _run_temperature_ingestion(engine) -> None:
    """Job wrapper: run temperature ingestion."""
    logger.info("Scheduler: starting temperature ingestion")
    with Session(engine) as session:
        await ingest_district_temperatures(session)


def register_jobs(scheduler: AsyncIOScheduler, engine) -> None:
    """Register recurring ingestion jobs.

    Args:
        scheduler: APScheduler instance.
        engine: SQLAlchemy engine.
    """
    # CHMU hourly data at 5 minutes past each hour
    scheduler.add_job(
        _run_chmu_ingestion,
        "cron",
        minute=5,
        args=[engine],
        id="chmu_hourly",
        replace_existing=True,
    )

    # Golemio every 30 minutes
    scheduler.add_job(
        _run_golemio_ingestion,
        "cron",
        minute="0,30",
        args=[engine],
        id="golemio_30min",
        replace_existing=True,
    )

    # Station metadata sync once daily at 03:00
    scheduler.add_job(
        _run_station_sync,
        "cron",
        hour=3,
        minute=0,
        args=[engine],
        id="station_sync",
        replace_existing=True,
    )

    # Water quality daily at 06:00
    scheduler.add_job(
        _run_water_ingestion,
        "cron",
        hour=6,
        minute=0,
        args=[engine],
        id="water_daily",
        replace_existing=True,
    )

    # Temperature hourly at 15 minutes past each hour
    scheduler.add_job(
        _run_temperature_ingestion,
        "cron",
        minute=15,
        args=[engine],
        id="temperature_hourly",
        replace_existing=True,
    )

    logger.info(
        "Registered scheduler jobs: chmu_hourly, golemio_30min, "
        "station_sync, water_daily, temperature_hourly"
    )
