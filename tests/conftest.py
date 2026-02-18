"""Shared test fixtures."""

from collections.abc import AsyncGenerator, Generator
from contextlib import asynccontextmanager
from datetime import datetime
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.testclient import TestClient
from sqlalchemy.pool import StaticPool
from sqlmodel import Session, SQLModel, create_engine

import ecoatlas_praha.models  # noqa: F401
from ecoatlas_praha.models.aqi import AqiHourly
from ecoatlas_praha.models.measurement import Measurement
from ecoatlas_praha.models.station import Station

STATIC_DIR = Path(__file__).resolve().parent.parent / "static"


@pytest.fixture
def engine():
    """Create an in-memory SQLite engine with shared connection pool."""
    eng = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    SQLModel.metadata.create_all(eng)
    return eng


@pytest.fixture
def session(engine) -> Generator[Session]:
    """Yield a database session backed by in-memory SQLite."""
    with Session(engine) as session:
        yield session


@pytest.fixture
def client(engine) -> Generator[TestClient]:
    """Create a FastAPI test client with in-memory DB and all routes."""

    @asynccontextmanager
    async def _test_lifespan(app: FastAPI) -> AsyncGenerator[None]:
        app.state.engine = engine
        yield

    from ecoatlas_praha.api.router import api_router
    from ecoatlas_praha.config import get_settings
    from ecoatlas_praha.web.router import web_router

    settings = get_settings()
    app = FastAPI(
        title=settings.APP_TITLE,
        version=settings.APP_VERSION,
        lifespan=_test_lifespan,
    )
    if STATIC_DIR.exists():
        app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")
    app.include_router(api_router)
    app.include_router(web_router)

    with TestClient(app, raise_server_exceptions=False) as tc:
        yield tc


@pytest.fixture
def sample_station(session: Session) -> Station:
    """Insert and return a sample station."""
    station = Station(
        id="ALIB",
        name="Praha 4-Libuš",
        latitude=50.007,
        longitude=14.446,
        district="Praha 4",
        station_type="pozaďová",
    )
    session.add(station)
    session.commit()
    session.refresh(station)
    return station


@pytest.fixture
def sample_measurements(session: Session, sample_station: Station) -> list[Measurement]:
    """Insert and return sample measurements."""
    now = datetime(2026, 2, 18, 17, 0, 0)
    measurements = [
        Measurement(
            station_id=sample_station.id,
            measured_at=now,
            pollutant="PM10",
            value=8.1,
        ),
        Measurement(
            station_id=sample_station.id,
            measured_at=now,
            pollutant="NO2",
            value=19.3,
        ),
        Measurement(
            station_id=sample_station.id,
            measured_at=now,
            pollutant="O3",
            value=48.3,
        ),
    ]
    for m in measurements:
        session.add(m)
    session.commit()
    for m in measurements:
        session.refresh(m)
    return measurements


@pytest.fixture
def sample_aqi(session: Session, sample_station: Station) -> AqiHourly:
    """Insert and return a sample AQI record."""
    aqi = AqiHourly(
        station_id=sample_station.id,
        computed_at=datetime(2026, 2, 18, 17, 0, 0),
        aqi_value=2,
        aqi_category="Good",
        dominant_pollutant="O3",
    )
    session.add(aqi)
    session.commit()
    session.refresh(aqi)
    return aqi
