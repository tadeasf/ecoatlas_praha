"""Temperature data models."""

from datetime import datetime

from sqlmodel import Field, SQLModel


class TemperatureHourly(SQLModel, table=True):
    """Hourly temperature observation per district."""

    __tablename__ = "temperature_hourly"

    id: int | None = Field(default=None, primary_key=True)
    district: str = Field(index=True)
    timestamp: datetime = Field(index=True)
    temperature_c: float
    feels_like_c: float | None = None
    humidity_pct: float | None = None
    created_at: datetime = Field(default_factory=datetime.utcnow)


class TemperatureMonthlyNorm(SQLModel, table=True):
    """Monthly climate normal for Prague (ideal temperature ranges)."""

    __tablename__ = "temperature_monthly_norms"

    id: int | None = Field(default=None, primary_key=True)
    month: int = Field(ge=1, le=12, description="Month number 1-12")
    ideal_temp_low: float = Field(description="Lower bound of comfortable range (°C)")
    ideal_temp_high: float = Field(description="Upper bound of comfortable range (°C)")
