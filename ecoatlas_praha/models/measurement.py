from datetime import datetime

from sqlmodel import Field, SQLModel


class MeasurementBase(SQLModel):
    """Shared fields for pollutant measurements."""

    station_id: str = Field(foreign_key="stations.id", index=True)
    measured_at: datetime
    pollutant: str = Field(index=True)
    value: float
    value_type: str = Field(default="1h_avg", description="1h_avg, 8h_avg, 24h_avg")
    is_valid: bool = True


class Measurement(MeasurementBase, table=True):
    """Individual pollutant measurement record."""

    __tablename__ = "measurements"
    __table_args__ = (
        {"comment": "Unique constraint on (station_id, pollutant, measured_at, value_type)"},
    )

    id: int | None = Field(default=None, primary_key=True)


class MeasurementRead(MeasurementBase):
    """Measurement response schema."""

    id: int


class MeasurementCreate(MeasurementBase):
    """Measurement creation schema."""
