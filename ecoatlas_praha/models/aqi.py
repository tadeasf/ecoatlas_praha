from datetime import datetime

from sqlmodel import Field, SQLModel


class AqiBase(SQLModel):
    """Shared fields for air quality index records."""

    station_id: str = Field(foreign_key="stations.id", index=True)
    computed_at: datetime
    aqi_value: int = Field(ge=1, le=6, description="IKO index 1-6")
    aqi_category: str
    dominant_pollutant: str | None = None


class AqiHourly(AqiBase, table=True):
    """Hourly computed air quality index (Czech IKO, 1-6)."""

    __tablename__ = "aqi_hourly"

    id: int | None = Field(default=None, primary_key=True)


class AqiRead(AqiBase):
    """AQI response schema."""

    id: int
