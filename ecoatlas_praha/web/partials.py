"""HTMX partial/fragment routes."""

from fastapi import APIRouter, Query, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy import func
from sqlmodel import Session, select

from ecoatlas_praha.api.dependencies import SessionDep
from ecoatlas_praha.config import PROJECT_ROOT
from ecoatlas_praha.models.aqi import AqiHourly
from ecoatlas_praha.models.measurement import Measurement
from ecoatlas_praha.models.noise import NoiseZone
from ecoatlas_praha.models.station import Station
from ecoatlas_praha.services.air_quality import get_limit_exceedances
from ecoatlas_praha.services.aqi_calculator import IKO_BREAKPOINTS, calculate_pollutant_index
from ecoatlas_praha.services.district_aqi import get_district_aqi_map
from ecoatlas_praha.services.environment_score import (
    compute_district_score,
    compute_noise_sub_score,
)
from ecoatlas_praha.services.noise_service import (
    get_noise_by_source,
    get_noise_stats,
    get_noise_stats_by_period,
)
from ecoatlas_praha.services.temperature_service import get_city_temperature_overview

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


def _enrich_measurements_with_iko(measurements: list) -> list[dict]:
    """Add IKO band info to each measurement.

    Args:
        measurements: List of Measurement model instances.

    Returns:
        List of dicts with measurement and iko_band keys.
    """
    enriched = []
    for m in measurements:
        iko_band = None
        if m.pollutant.upper() in IKO_BREAKPOINTS and m.value >= 0:
            iko_band = calculate_pollutant_index(m.pollutant, m.value)
        enriched.append({"measurement": m, "iko_band": iko_band})
    return enriched


@router.get("/measurements-table", response_class=HTMLResponse)
def measurements_table(
    request: Request,
    session: SessionDep,
    station_id: str = Query(...),
) -> HTMLResponse:
    """Measurements table for station detail with IKO color coding."""
    measurements = session.exec(
        select(Measurement)
        .where(Measurement.station_id == station_id)
        .order_by(Measurement.measured_at.desc())
        .limit(20)
    ).all()

    enriched = _enrich_measurements_with_iko(measurements)

    return templates.TemplateResponse(
        "partials/measurements_table.html",
        {
            "request": request,
            "enriched_measurements": enriched,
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


def _count_stations_by_district(session: Session) -> dict[str, int]:
    """Count active stations per district.

    Args:
        session: DB session.

    Returns:
        Dict mapping district name to station count.
    """
    rows = session.exec(
        select(
            Station.district,
            func.count(Station.id).label("count"),
        )
        .where(Station.district.is_not(None))
        .group_by(Station.district)
    ).all()
    return {row.district: row.count for row in rows}


@router.get("/district-rows", response_class=HTMLResponse)
def district_rows(request: Request, session: SessionDep) -> HTMLResponse:
    """District comparison table rows with nearest-station interpolation."""
    aqi_map = get_district_aqi_map(session)
    station_counts = _count_stations_by_district(session)

    districts = []
    for district_name in sorted(aqi_map.keys()):
        aqi_info = aqi_map[district_name]
        avg_aqi = aqi_info["avg_aqi"]

        noise_periods = get_noise_stats_by_period(session, district_name)
        day_db = noise_periods["day"]["avg_db_high"] if noise_periods["day"] else None
        night_db = noise_periods["night"]["avg_db_high"] if noise_periods["night"] else None
        noise_sub = compute_noise_sub_score(day_db=day_db, night_db=night_db)

        score = compute_district_score(air=avg_aqi, noise=noise_sub)

        districts.append(
            {
                "district": district_name,
                "station_count": station_counts.get(district_name, 0),
                "avg_aqi": avg_aqi,
                "noise_day_db": day_db,
                "noise_night_db": night_db,
                "score": score,
                "is_interpolated": aqi_info["is_interpolated"],
                "nearest_station_name": aqi_info.get("nearest_station_name"),
                "distance_km": aqi_info.get("distance_km"),
            }
        )

    return templates.TemplateResponse(
        "partials/district_row.html",
        {
            "request": request,
            "districts": districts,
        },
    )


@router.get("/noise-summary", response_class=HTMLResponse)
def noise_summary(request: Request, session: SessionDep) -> HTMLResponse:
    """Noise overview stat cards for dashboard."""
    sources = get_noise_by_source(session)
    overall = get_noise_stats(session)
    return templates.TemplateResponse(
        "partials/noise_summary.html",
        {
            "request": request,
            "sources": sources,
            "overall": overall,
        },
    )


@router.get("/district-detail", response_class=HTMLResponse)
def district_detail(
    request: Request,
    session: SessionDep,
    district: str = Query(...),
) -> HTMLResponse:
    """Expandable district detail partial."""
    # Stations in this district
    stations = session.exec(
        select(Station).where(Station.district == district).order_by(Station.name)
    ).all()

    # Noise breakdown by period
    noise_periods = get_noise_stats_by_period(session, district)
    day_db = noise_periods["day"]["avg_db_high"] if noise_periods["day"] else None
    night_db = noise_periods["night"]["avg_db_high"] if noise_periods["night"] else None
    noise_sub = compute_noise_sub_score(day_db=day_db, night_db=night_db)

    # Get per-source for this district
    noise_stmt = (
        select(
            NoiseZone.noise_source,
            func.count(NoiseZone.id).label("count"),
            func.avg(NoiseZone.db_high).label("avg_db"),
        )
        .where(NoiseZone.district == district)
        .group_by(NoiseZone.noise_source)
    )
    noise_by_source = [
        {
            "noise_source": r.noise_source,
            "count": r.count,
            "avg_db": round(float(r.avg_db), 1) if r.avg_db else None,
        }
        for r in session.exec(noise_stmt).all()
    ]

    # AQI for district
    avg_aqi_row = session.exec(
        select(func.avg(AqiHourly.aqi_value)).where(
            AqiHourly.station_id.in_(select(Station.id).where(Station.district == district))
        )
    ).one()
    avg_aqi = round(float(avg_aqi_row), 1) if avg_aqi_row else None
    score = compute_district_score(air=avg_aqi, noise=noise_sub)

    return templates.TemplateResponse(
        "partials/district_detail.html",
        {
            "request": request,
            "district": district,
            "stations": stations,
            "noise_by_source": noise_by_source,
            "avg_aqi": avg_aqi,
            "noise_day_db": day_db,
            "noise_night_db": night_db,
            "score": score,
        },
    )


@router.get("/temperature-overview", response_class=HTMLResponse)
def temperature_overview(request: Request, session: SessionDep) -> HTMLResponse:
    """Temperature overview cards for dashboard."""
    temperatures = get_city_temperature_overview(session)
    return templates.TemplateResponse(
        "partials/temperature_overview.html",
        {
            "request": request,
            "temperatures": temperatures,
        },
    )
