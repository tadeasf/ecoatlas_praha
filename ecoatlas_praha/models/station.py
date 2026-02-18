from datetime import datetime

from sqlmodel import Field, SQLModel


class StationBase(SQLModel):
    """Shared fields for air quality monitoring stations."""

    name: str
    latitude: float
    longitude: float
    district: str | None = None
    station_type: str | None = None
    is_active: bool = True


class Station(StationBase, table=True):
    """Air quality monitoring station (CHMU code as primary key)."""

    __tablename__ = "stations"

    id: str = Field(primary_key=True, description="CHMU station code")
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)


class StationRead(StationBase):
    """Station response schema."""

    id: str
    created_at: datetime
    updated_at: datetime


class StationCreate(StationBase):
    """Station creation schema."""

    id: str
