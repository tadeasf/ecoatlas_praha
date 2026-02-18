from sqlmodel import Field, SQLModel


class NoiseZone(SQLModel, table=True):
    """Noise pollution zone from IPR Praha data."""

    __tablename__ = "noise_zones"

    id: int | None = Field(default=None, primary_key=True)
    zone_id: str = Field(index=True)
    district: str | None = None
    noise_source: str = Field(description="road, rail, air, industry")
    indicator: str = Field(description="Lden or Ln")
    db_low: float
    db_high: float
    geometry_geojson: str = Field(description="GeoJSON geometry as string")
    year: int
