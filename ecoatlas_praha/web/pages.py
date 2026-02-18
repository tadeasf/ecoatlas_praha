"""Full page routes (Jinja2 templates)."""

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy import func
from sqlmodel import select

from ecoatlas_praha.api.dependencies import SessionDep
from ecoatlas_praha.config import PROJECT_ROOT
from ecoatlas_praha.models.aqi import AqiHourly
from ecoatlas_praha.models.station import Station

templates = Jinja2Templates(directory=str(PROJECT_ROOT / "templates"))

router = APIRouter(tags=["pages"])


@router.get("/", response_class=HTMLResponse)
def index(request: Request) -> HTMLResponse:
    """Landing page with live AQI overview."""
    return templates.TemplateResponse(
        "index.html",
        {
            "request": request,
            "active_page": "home",
        },
    )


@router.get("/map", response_class=HTMLResponse)
def map_page(request: Request) -> HTMLResponse:
    """Interactive map page."""
    return templates.TemplateResponse(
        "map.html",
        {
            "request": request,
            "active_page": "map",
        },
    )


@router.get("/station/{station_id}", response_class=HTMLResponse)
def station_detail(request: Request, station_id: str, session: SessionDep) -> HTMLResponse:
    """Station detail page with charts."""
    station = session.get(Station, station_id)
    if not station:
        raise HTTPException(status_code=404, detail="Station not found")

    # Get latest AQI for this station
    subq = (
        select(func.max(AqiHourly.computed_at).label("latest"))
        .where(AqiHourly.station_id == station_id)
        .subquery()
    )
    aqi = session.exec(
        select(AqiHourly).where(
            AqiHourly.station_id == station_id,
            AqiHourly.computed_at == subq.c.latest,
        )
    ).first()

    return templates.TemplateResponse(
        "station.html",
        {
            "request": request,
            "station": station,
            "aqi": aqi,
        },
    )


@router.get("/districts", response_class=HTMLResponse)
def districts_page(request: Request) -> HTMLResponse:
    """District comparison page."""
    return templates.TemplateResponse(
        "districts.html",
        {
            "request": request,
            "active_page": "districts",
        },
    )


@router.get("/alerts", response_class=HTMLResponse)
def alerts_page(request: Request) -> HTMLResponse:
    """Alerts page."""
    return templates.TemplateResponse(
        "alerts.html",
        {
            "request": request,
            "active_page": "alerts",
        },
    )


@router.get("/about", response_class=HTMLResponse)
def about_page(request: Request) -> HTMLResponse:
    """About page."""
    return templates.TemplateResponse(
        "about.html",
        {
            "request": request,
            "active_page": "about",
        },
    )
