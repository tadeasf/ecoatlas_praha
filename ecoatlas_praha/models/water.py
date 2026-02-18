from datetime import datetime

from sqlmodel import Field, SQLModel


class WaterStation(SQLModel, table=True):
    """Water quality monitoring station."""

    __tablename__ = "water_stations"

    id: str = Field(primary_key=True)
    name: str
    river: str
    latitude: float
    longitude: float
    district: str | None = None
    is_active: bool = True


class WaterMeasurement(SQLModel, table=True):
    """Water quality measurement record."""

    __tablename__ = "water_measurements"

    id: int | None = Field(default=None, primary_key=True)
    station_id: str = Field(foreign_key="water_stations.id", index=True)
    measured_at: datetime
    parameter: str = Field(description="pH, dissolved_oxygen, temperature, etc.")
    value: float
    unit: str
