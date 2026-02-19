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
from ecoatlas_praha.models.noise import NoiseZone
from ecoatlas_praha.models.station import Station
from ecoatlas_praha.models.temperature import TemperatureHourly, TemperatureMonthlyNorm
from ecoatlas_praha.models.water import WaterStation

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


@pytest.fixture
def sample_noise_zone(session: Session) -> NoiseZone:
    """Insert and return a sample noise zone for Praha 4."""
    zone = NoiseZone(
        zone_id="NZ-001",
        district="Praha 4",
        noise_source="road",
        indicator="Lden",
        db_low=55.0,
        db_high=65.0,
        geometry_geojson='{"type":"Polygon","coordinates":[[[14.4,50.0],[14.5,50.0],[14.5,50.1],[14.4,50.1],[14.4,50.0]]]}',
        year=2022,
    )
    session.add(zone)
    session.commit()
    session.refresh(zone)
    return zone


@pytest.fixture
def sample_noise_zone_night(session: Session) -> NoiseZone:
    """Insert and return a sample night noise zone (Ln indicator) for Praha 4."""
    zone = NoiseZone(
        zone_id="NZ-002",
        district="Praha 4",
        noise_source="road",
        indicator="Ln",
        db_low=45.0,
        db_high=55.0,
        geometry_geojson='{"type":"Polygon","coordinates":[[[14.4,50.0],[14.5,50.0],[14.5,50.1],[14.4,50.1],[14.4,50.0]]]}',
        year=2022,
    )
    session.add(zone)
    session.commit()
    session.refresh(zone)
    return zone


@pytest.fixture
def sample_water_station(session: Session) -> WaterStation:
    """Insert and return a sample water station."""
    ws = WaterStation(
        id="W001",
        name="Vltava - Braník",
        river="Vltava",
        latitude=50.04,
        longitude=14.41,
        district="Praha 4",
    )
    session.add(ws)
    session.commit()
    session.refresh(ws)
    return ws


@pytest.fixture
def sample_temperature(session: Session) -> TemperatureHourly:
    """Insert and return a sample temperature record."""
    temp = TemperatureHourly(
        district="Praha 1",
        timestamp=datetime(2026, 2, 18, 12, 0, 0),
        temperature_c=3.5,
        feels_like_c=1.2,
        humidity_pct=72.0,
    )
    session.add(temp)
    session.commit()
    session.refresh(temp)
    return temp


@pytest.fixture
def sample_temperature_norms(session: Session) -> list[TemperatureMonthlyNorm]:
    """Insert and return monthly temperature norms."""
    norms = []
    norm_data = [
        (-3.0, 2.0),
        (-2.0, 4.0),
        (1.0, 9.0),
        (5.0, 15.0),
        (9.0, 20.0),
        (13.0, 24.0),
        (15.0, 26.0),
        (14.0, 26.0),
        (10.0, 21.0),
        (5.0, 14.0),
        (1.0, 7.0),
        (-2.0, 3.0),
    ]
    for month, (low, high) in enumerate(norm_data, start=1):
        norm = TemperatureMonthlyNorm(
            month=month,
            ideal_temp_low=low,
            ideal_temp_high=high,
        )
        session.add(norm)
        norms.append(norm)
    session.commit()
    for n in norms:
        session.refresh(n)
    return norms
