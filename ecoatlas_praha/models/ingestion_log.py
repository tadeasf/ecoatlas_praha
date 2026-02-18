from datetime import datetime

from sqlmodel import Field, SQLModel


class IngestionLog(SQLModel, table=True):
    """Log of data ingestion runs."""

    __tablename__ = "ingestion_logs"

    id: int | None = Field(default=None, primary_key=True)
    source: str = Field(index=True, description="chmu, golemio, ipr_noise, chmu_water")
    fetched_at: datetime = Field(default_factory=datetime.utcnow)
    records_inserted: int = 0
    records_skipped: int = 0
    status: str = Field(default="success", description="success, error, partial")
    error_message: str | None = None
