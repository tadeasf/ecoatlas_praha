"""Compose all API sub-routers under /api/v1."""

from fastapi import APIRouter

from ecoatlas_praha.api.aqi import router as aqi_router
from ecoatlas_praha.api.environment import router as environment_router
from ecoatlas_praha.api.health import router as health_router
from ecoatlas_praha.api.map import router as map_router
from ecoatlas_praha.api.measurements import router as measurements_router
from ecoatlas_praha.api.noise import router as noise_router
from ecoatlas_praha.api.stations import router as stations_router
from ecoatlas_praha.api.temperature import router as temperature_router
from ecoatlas_praha.api.water import router as water_router

api_router = APIRouter(prefix="/api/v1")
api_router.include_router(health_router)
api_router.include_router(stations_router)
api_router.include_router(measurements_router)
api_router.include_router(aqi_router)
api_router.include_router(map_router)
api_router.include_router(noise_router)
api_router.include_router(water_router)
api_router.include_router(environment_router)
api_router.include_router(temperature_router)
