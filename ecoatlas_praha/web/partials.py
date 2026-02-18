"""HTMX partial/fragment routes."""

from fastapi import APIRouter, Query, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy import func
from sqlmodel import select

from ecoatlas_praha.api.dependencies import SessionDep
from ecoatlas_praha.config import PROJECT_ROOT
from ecoatlas_praha.models.aqi import AqiHourly
from ecoatlas_praha.models.measurement import Measurement
from ecoatlas_praha.models.station import Station
from ecoatlas_praha.services.air_quality import get_limit_exceedances
from ecoatlas_praha.services.environment_score import compute_district_score

templates = Jinja2Templates(directory=str(PROJECT_ROOT / "templates"))

router = APIRouter(prefix="/partials", tags=["htmx-partials"])


@router.get("/aqi-overview", response_class=HTMLResponse)
def aqi_overview(request: Request, session: SessionDep) -> HTMLResponse:
    """AQI overview cards for dashboard."""
    # Latest AQI per station
    subq = (
        select(
            AqiHourly.station_id,
            func.max(AqiHourly.computed_at).label("latest"),
        )
        .group_by(AqiHourly.station_id)
        .subquery()
    )
    rows = session.exec(
        select(AqiHourly).join(
            subq,
            (AqiHourly.station_id == subq.c.station_id) & (AqiHourly.computed_at == subq.c.latest),
        )
    ).all()

    # Attach station names
    snapshots = []
    for aqi in rows:
        station = session.get(Station, aqi.station_id)
        snapshots.append(
            {
                "station_id": aqi.station_id,
                "station_name": station.name if station else aqi.station_id,
                "aqi_value": aqi.aqi_value,
                "aqi_category": aqi.aqi_category,
                "dominant_pollutant": aqi.dominant_pollutant,
            }
        )

    return templates.TemplateResponse(
        "partials/aqi_overview.html",
        {
            "request": request,
            "snapshots": snapshots,
        },
    )


@router.get("/station-cards", response_class=HTMLResponse)
def station_cards(request: Request, session: SessionDep) -> HTMLResponse:
    """Station cards for dashboard."""
    stations = session.exec(select(Station).where(Station.is_active).order_by(Station.name)).all()

    # Get latest AQI per station
    subq = (
        select(
            AqiHourly.station_id,
            func.max(AqiHourly.computed_at).label("latest"),
        )
        .group_by(AqiHourly.station_id)
        .subquery()
    )
    aqi_rows = session.exec(
        select(AqiHourly).join(
            subq,
            (AqiHourly.station_id == subq.c.station_id) & (AqiHourly.computed_at == subq.c.latest),
        )
    ).all()
    aqi_map = {a.station_id: a for a in aqi_rows}

    cards_html = ""
    for station in stations:
        aqi = aqi_map.get(station.id)
        card = templates.TemplateResponse(
            "partials/station_card.html",
            {
                "request": request,
                "station": station,
                "aqi": aqi,
            },
        )
        cards_html += card.body.decode()

    return HTMLResponse(f'<div class="card-grid">{cards_html}</div>')


@router.get("/measurements-table", response_class=HTMLResponse)
def measurements_table(
    request: Request,
    session: SessionDep,
    station_id: str = Query(...),
) -> HTMLResponse:
    """Measurements table for station detail."""
    # Get latest measurements
    measurements = session.exec(
        select(Measurement)
        .where(Measurement.station_id == station_id)
        .order_by(Measurement.measured_at.desc())
        .limit(20)
    ).all()

    return templates.TemplateResponse(
        "partials/measurements_table.html",
        {
            "request": request,
            "measurements": measurements,
        },
    )


@router.get("/alerts-list", response_class=HTMLResponse)
def alerts_list(request: Request, session: SessionDep) -> HTMLResponse:
    """Alerts list partial."""
    alerts = get_limit_exceedances(session, hours=24)

    return templates.TemplateResponse(
        "partials/alerts_list.html",
        {
            "request": request,
            "alerts": alerts,
        },
    )


@router.get("/district-rows", response_class=HTMLResponse)
def district_rows(request: Request, session: SessionDep) -> HTMLResponse:
    """District comparison table rows."""
    # Group stations by district
    rows = session.exec(
        select(
            Station.district,
            func.count(Station.id).label("count"),
        )
        .where(Station.district.is_not(None))
        .group_by(Station.district)
        .order_by(Station.district)
    ).all()

    districts = []
    for row in rows:
        district_name = row.district
        station_count = row.count

        # Average AQI for district stations
        avg_aqi_row = session.exec(
            select(func.avg(AqiHourly.aqi_value)).where(
                AqiHourly.station_id.in_(
                    select(Station.id).where(Station.district == district_name)
                )
            )
        ).one()
        avg_aqi = round(float(avg_aqi_row), 1) if avg_aqi_row else None

        score = compute_district_score(air=avg_aqi) if avg_aqi else 0

        districts.append(
            {
                "district": district_name,
                "station_count": station_count,
                "avg_aqi": avg_aqi,
                "avg_noise": None,
                "score": score,
            }
        )

    return templates.TemplateResponse(
        "partials/district_row.html",
        {
            "request": request,
            "districts": districts,
        },
    )
