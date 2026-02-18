"""Historical data backfill CLI.

Uses CHMU's ovzdusi.chmi.cz chart data endpoint to fetch historical
air quality measurements for Prague stations.
"""

import sys
from datetime import date, timedelta

import httpx
from loguru import logger
from sqlmodel import Session

from ecoatlas_praha.database import create_engine_instance
from ecoatlas_praha.ingestion.chmi_fetcher import PRAGUE_STATION_CODES
from ecoatlas_praha.models.measurement import Measurement

CHART_URL = "https://ovzdusi.chmi.cz/AIMgrafy/chartData.php"
POLLUTANTS = ["PM10", "PM2_5", "NO2", "O3", "SO2"]

# Map from CHMU chart endpoint pollutant names to our codes
POLLUTANT_CODE_MAP = {
    "PM10": "PM10",
    "PM2_5": "PM2.5",
    "NO2": "NO2",
    "O3": "O3",
    "SO2": "SO2",
}


async def _fetch_chart_data(
    client: httpx.AsyncClient,
    pollutant: str,
    start_date: date,
    days: int = 7,
) -> dict:
    """Fetch historical chart data from CHMU.

    Args:
        client: HTTP client.
        pollutant: CHMU pollutant code.
        start_date: Start date.
        days: Number of days to fetch.

    Returns:
        Chart data dict.
    """
    try:
        resp = await client.post(
            CHART_URL,
            data={
                "pollutant": pollutant,
                "region": "Praha",
                "interval": "1h",
                "startDate": start_date.isoformat(),
                "daysCount": str(days),
            },
            timeout=30,
        )
        resp.raise_for_status()
        return resp.json()
    except (httpx.HTTPError, ValueError) as exc:
        logger.warning("Chart data fetch failed for {} on {}: {}", pollutant, start_date, exc)
        return {}


async def backfill(start_date: date, end_date: date) -> None:
    """Backfill historical data for Prague stations.

    Args:
        start_date: First date to fetch.
        end_date: Last date to fetch.
    """
    from datetime import datetime

    engine = create_engine_instance()

    async with httpx.AsyncClient() as client:
        current = start_date
        while current <= end_date:
            days = min(7, (end_date - current).days + 1)
            for poll_key in POLLUTANTS:
                data = await _fetch_chart_data(client, poll_key, current, days)
                our_code = POLLUTANT_CODE_MAP[poll_key]

                for dataset in data.get("datasets", []):
                    label = dataset.get("label", "")
                    # Find matching station
                    station_id = None
                    for code in PRAGUE_STATION_CODES:
                        if code.lower() in label.lower() or label in code:
                            station_id = code
                            break
                    if not station_id:
                        continue

                    with Session(engine) as session:
                        for point in dataset.get("data", []):
                            ts_ms = point.get("x")
                            value = point.get("y")
                            if ts_ms is None or value is None:
                                continue
                            measured_at = datetime.utcfromtimestamp(ts_ms / 1000)
                            session.add(
                                Measurement(
                                    station_id=station_id,
                                    measured_at=measured_at,
                                    pollutant=our_code,
                                    value=float(value),
                                    value_type="1h_avg",
                                )
                            )
                        session.commit()

                logger.info("Backfilled {} from {} ({} days)", poll_key, current, days)
            current += timedelta(days=days)

    engine.dispose()
    logger.info("Backfill complete: {} to {}", start_date, end_date)


def main() -> int:
    """CLI entry point for backfill."""
    import asyncio

    if len(sys.argv) < 3:
        print("Usage: python -m ecoatlas_praha.ingestion.backfill START_DATE END_DATE")
        print("Dates in YYYY-MM-DD format")
        return 1

    start = date.fromisoformat(sys.argv[1])
    end = date.fromisoformat(sys.argv[2])
    asyncio.run(backfill(start, end))
    return 0


if __name__ == "__main__":
    sys.exit(main())
