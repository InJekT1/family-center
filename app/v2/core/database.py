from collections.abc import Generator

from sqlalchemy import create_engine, event
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker
from sqlalchemy.pool import StaticPool


class Base(DeclarativeBase):
    """Metadata for v2 tables. Schema changes must be delivered by migrations."""


def build_engine(database_url: str):
    is_sqlite = database_url.startswith("sqlite")
    is_memory = database_url in {"sqlite://", "sqlite:///:memory:"}
    connect_args = {"check_same_thread": False, "timeout": 30} if is_sqlite else {}
    engine_options = {"connect_args": connect_args, "pool_pre_ping": True}
    if is_memory:
        # A single in-memory SQLite database must be shared across TestClient worker threads.
        engine_options["poolclass"] = StaticPool
    engine = create_engine(database_url, **engine_options)

    if database_url.startswith("sqlite"):
        @event.listens_for(engine, "connect")
        def _configure_sqlite(dbapi_connection, _connection_record):
            cursor = dbapi_connection.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.execute("PRAGMA busy_timeout=30000")
            cursor.execute("PRAGMA journal_mode=WAL")
            cursor.close()

    return engine


def build_session_factory(engine):
    return sessionmaker(bind=engine, autoflush=False, expire_on_commit=False, class_=Session)


def get_db(session_factory) -> Generator[Session, None, None]:
    """FastAPI dependency factory; transaction ownership remains with services."""
    db = session_factory()
    try:
        yield db
    finally:
        db.close()
