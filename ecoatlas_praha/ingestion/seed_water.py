"""Seed known Prague water monitoring stations.

Prague's rivers (Vltava, Berounka, Botič, Rokytka) have water quality
monitoring points operated by Povodí Vltavy and CHMU. Since the CHMU hydro API
may not return Prague-specific stations reliably, we seed known locations.
"""

from loguru import logger
from sqlmodel import Session

from ecoatlas_praha.models.water import WaterStation

# Known Prague water monitoring stations with approximate coordinates
_PRAGUE_WATER_STATIONS: list[dict] = [
    {
        "id": "VLT-BRANIK",
        "name": "Vltava — Braník",
        "river": "Vltava",
        "latitude": 50.0396,
        "longitude": 14.4135,
        "district": "Praha 4",
    },
    {
        "id": "VLT-PODOLI",
        "name": "Vltava — Podolí",
        "river": "Vltava",
        "latitude": 50.0568,
        "longitude": 14.4207,
        "district": "Praha 4",
    },
    {
        "id": "VLT-HELMOVKA",
        "name": "Vltava — Helmovský jez",
        "river": "Vltava",
        "latitude": 50.0838,
        "longitude": 14.4126,
        "district": "Praha 1",
    },
    {
        "id": "VLT-TROJA",
        "name": "Vltava — Troja",
        "river": "Vltava",
        "latitude": 50.1163,
        "longitude": 14.4145,
        "district": "Praha 7",
    },
    {
        "id": "VLT-PODHORIN",
        "name": "Vltava — Podhořany",
        "river": "Vltava",
        "latitude": 50.1360,
        "longitude": 14.3986,
        "district": "Praha 8",
    },
    {
        "id": "BER-LAHOVICE",
        "name": "Berounka — Lahovice",
        "river": "Berounka",
        "latitude": 49.9940,
        "longitude": 14.3670,
        "district": "Praha 16",
    },
    {
        "id": "BOT-NUSLE",
        "name": "Botič — Nusle",
        "river": "Botič",
        "latitude": 50.0630,
        "longitude": 14.4380,
        "district": "Praha 4",
    },
    {
        "id": "ROK-LIBEN",
        "name": "Rokytka — Libeň",
        "river": "Rokytka",
        "latitude": 50.1050,
        "longitude": 14.4800,
        "district": "Praha 9",
    },
]


def seed_water_stations(session: Session) -> int:
    """Insert known Prague water stations if they don't exist.

    Args:
        session: DB session.

    Returns:
        Number of stations inserted.
    """
    inserted = 0
    for data in _PRAGUE_WATER_STATIONS:
        existing = session.get(WaterStation, data["id"])
        if existing:
            continue
        session.add(WaterStation(**data))
        inserted += 1

    if inserted:
        session.commit()

    logger.info("Water station seed: {} new stations inserted", inserted)
    return inserted
