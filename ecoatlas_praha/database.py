from collections.abc import Generator

from sqlalchemy import event
from sqlmodel import Session, SQLModel, create_engine

from ecoatlas_praha.config import DATA_DIR, get_settings


def _set_wal_mode(dbapi_conn, connection_record) -> None:  # noqa: ARG001
    """Enable WAL mode for SQLite connections."""
    cursor = dbapi_conn.cursor()
    cursor.execute("PRAGMA journal_mode=WAL")
    cursor.close()


def create_engine_instance():
    """Create and return a SQLAlchemy engine with WAL mode for SQLite."""
    settings = get_settings()
    DATA_DIR.mkdir(parents=True, exist_ok=True)

    engine = create_engine(
        settings.DATABASE_URL,
        echo=settings.DEBUG,
        connect_args={"check_same_thread": False},
    )
    event.listen(engine, "connect", _set_wal_mode)
    return engine


def create_tables(engine) -> None:
    """Create all SQLModel tables."""
    SQLModel.metadata.create_all(engine)


def get_session(engine) -> Generator[Session]:
    """Yield a database session."""
    with Session(engine) as session:
        yield session
