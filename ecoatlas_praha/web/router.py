"""Combine page and partial web routers."""

from fastapi import APIRouter

from ecoatlas_praha.web.pages import router as pages_router
from ecoatlas_praha.web.partials import router as partials_router

web_router = APIRouter()
web_router.include_router(pages_router)
web_router.include_router(partials_router)
