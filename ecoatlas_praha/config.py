from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "data"


class Settings(BaseSettings):
    """Application settings loaded from environment variables and .env file."""

    DATABASE_URL: str = f"sqlite:///{DATA_DIR / 'ecoatlas.db'}"
    GOLEMIO_API_KEY: str = ""
    CHMU_BASE_URL: str = "https://www.chmi.cz/files/portal/docs/uoco/web_generator"
    LOG_LEVEL: str = "INFO"
    DEBUG: bool = False
    APP_TITLE: str = "EcoAtlas Praha"
    APP_VERSION: str = "0.1.0"

    model_config = {"env_file": str(PROJECT_ROOT / ".env"), "env_file_encoding": "utf-8"}


@lru_cache
def get_settings() -> Settings:
    """Return cached application settings."""
    return Settings()
