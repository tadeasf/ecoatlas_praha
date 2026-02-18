from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from scalar_fastapi import get_scalar_api_reference

from ecoatlas_praha.api.router import api_router
from ecoatlas_praha.config import get_settings
from ecoatlas_praha.lifespan import lifespan
from ecoatlas_praha.web.router import web_router

STATIC_DIR = Path(__file__).resolve().parent.parent / "static"


def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""
    settings = get_settings()

    app = FastAPI(
        title=settings.APP_TITLE,
        version=settings.APP_VERSION,
        debug=settings.DEBUG,
        lifespan=lifespan,
        docs_url=None,
        redoc_url=None,
    )

    # Static files
    if STATIC_DIR.exists():
        app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

    # API routes
    app.include_router(api_router)

    # Web routes (pages + HTMX partials)
    app.include_router(web_router)

    # Scalar docs
    @app.get("/docs", include_in_schema=False)
    async def scalar_docs():
        return get_scalar_api_reference(
            openapi_url=app.openapi_url,
            title=settings.APP_TITLE,
        )

    return app
