"""Temperature data fetcher using Open-Meteo API (free, no API key).

Open-Meteo provides hourly weather data including temperature, apparent
temperature, and humidity for any coordinates worldwide.
"""

import httpx
from loguru import logger
from sqlmodel import Session, select

from ecoatlas_praha.models.temperature import TemperatureHourly
from ecoatlas_praha.services.spatial import get_district_centroids

OPEN_METEO_FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
OPEN_METEO_ARCHIVE_URL = "https://archive-api.open-meteo.com/v1/archive"


def _parse_hourly_response(
    data: dict,
    district: str,
) -> list[TemperatureHourly]:
    """Parse Open-Meteo hourly response into model instances.

    Args:
        data: Open-Meteo JSON response.
        district: District name for these records.

    Returns:
        List of TemperatureHourly instances.
    """
    from datetime import datetime

    hourly = data.get("hourly", {})
    times = hourly.get("time", [])
    temps = hourly.get("temperature_2m", [])
    feels = hourly.get("apparent_temperature", [])
    humidity = hourly.get("relative_humidity_2m", [])

    records = []
    for i, time_str in enumerate(times):
        records.append(
            TemperatureHourly(
                district=district,
                timestamp=datetime.fromisoformat(time_str),
                temperature_c=temps[i] if i < len(temps) else 0.0,
                feels_like_c=feels[i] if i < len(feels) else None,
                humidity_pct=humidity[i] if i < len(humidity) else None,
            )
        )
    return records


async def fetch_current_temperature(
    client: httpx.AsyncClient,
    lat: float,
    lon: float,
) -> dict:
    """Fetch current forecast data from Open-Meteo.

    Args:
        client: HTTP client.
        lat: Latitude.
        lon: Longitude.

    Returns:
        Open-Meteo JSON response dict.
    """
    resp = await client.get(
        OPEN_METEO_FORECAST_URL,
        params={
            "latitude": lat,
            "longitude": lon,
            "hourly": "temperature_2m,apparent_temperature,relative_humidity_2m",
            "forecast_days": 1,
            "timezone": "Europe/Prague",
        },
        timeout=15,
    )
    resp.raise_for_status()
    return resp.json()


async def fetch_historical_temperature(
    client: httpx.AsyncClient,
    lat: float,
    lon: float,
    start_date: str,
    end_date: str,
) -> dict:
    """Fetch historical temperature data from Open-Meteo archive.

    Args:
        client: HTTP client.
        lat: Latitude.
        lon: Longitude.
        start_date: Start date (YYYY-MM-DD).
        end_date: End date (YYYY-MM-DD).

    Returns:
        Open-Meteo JSON response dict.
    """
    resp = await client.get(
        OPEN_METEO_ARCHIVE_URL,
        params={
            "latitude": lat,
            "longitude": lon,
            "hourly": "temperature_2m,apparent_temperature,relative_humidity_2m",
            "start_date": start_date,
            "end_date": end_date,
            "timezone": "Europe/Prague",
        },
        timeout=30,
    )
    resp.raise_for_status()
    return resp.json()


async def ingest_district_temperatures(session: Session) -> int:
    """Fetch current temperature for each district centroid and store.

    Uses a single Open-Meteo coordinate for Prague center to avoid
    excessive API calls (all districts are within ~15km).

    Args:
        session: DB session.

    Returns:
        Number of records inserted.
    """
    centroids = get_district_centroids()
    if not centroids:
        logger.warning("No district centroids available for temperature ingestion")
        return 0

    # Use Praha center as representative coordinate
    center_lat, center_lon = 50.0755, 14.4378
    total_inserted = 0

    try:
        async with httpx.AsyncClient() as client:
            data = await fetch_current_temperature(client, center_lat, center_lon)

        hourly = data.get("hourly", {})
        times = hourly.get("time", [])
        if not times:
            return 0

        from datetime import datetime

        # Get the most recent hour's data
        latest_idx = len(times) - 1
        latest_time = datetime.fromisoformat(times[latest_idx])
        latest_temp = hourly.get("temperature_2m", [None])[latest_idx]
        latest_feels = hourly.get("apparent_temperature", [None])[latest_idx]
        latest_humidity = hourly.get("relative_humidity_2m", [None])[latest_idx]

        if latest_temp is None:
            return 0

        for district_name in centroids:
            existing = session.exec(
                select(TemperatureHourly).where(
                    TemperatureHourly.district == district_name,
                    TemperatureHourly.timestamp == latest_time,
                )
            ).first()
            if existing:
                continue

            session.add(
                TemperatureHourly(
                    district=district_name,
                    timestamp=latest_time,
                    temperature_c=latest_temp,
                    feels_like_c=latest_feels,
                    humidity_pct=latest_humidity,
                )
            )
            total_inserted += 1

        if total_inserted:
            session.commit()

    except (httpx.HTTPError, ValueError, KeyError) as exc:
        logger.error("Temperature ingestion failed: {}", exc)

    logger.info("Temperature ingestion: {} records inserted", total_inserted)
    return total_inserted
