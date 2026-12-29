from collections.abc import Generator

from sqlalchemy import create_engine, event, inspect, text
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

    # Run additive schema updates against already-existing V2 tables.
    ensure_vehicle_schema(engine)
    return engine



_VEHICLE_SCHEMA_COLUMNS = {
    "vehicle_profiles_v2": {
        "workspace_owner_id": "INTEGER",
        "is_shared": "BOOLEAN NOT NULL DEFAULT 0",
        "tank_volume": "FLOAT NOT NULL DEFAULT 55.0",
        "avg_consumption": "FLOAT NOT NULL DEFAULT 0.0",
        "work_days_per_month": "INTEGER NOT NULL DEFAULT 15",
        "commute_one_way_km": "FLOAT NOT NULL DEFAULT 0.0",
        "weekend_km_per_month": "FLOAT NOT NULL DEFAULT 0.0",
        "oil_warn_km": "INTEGER NOT NULL DEFAULT 1000",
        "parts_note": "VARCHAR(2000) NOT NULL DEFAULT ''",
        "osago_expires_on": "VARCHAR(10)",
    },
    "vehicle_logs_v2": {
        "finance_transaction_id": "INTEGER",
        "is_budgeted": "BOOLEAN NOT NULL DEFAULT 0",
        "fund_source": "VARCHAR(16) NOT NULL DEFAULT 'general'",
        "workspace_owner_id": "INTEGER",
        "is_shared": "BOOLEAN NOT NULL DEFAULT 0",
        "liters": "FLOAT",
    },
}


def ensure_vehicle_schema(engine) -> None:
    """Safely add vehicle fields missing from an existing database schema."""
    inspector = inspect(engine)
    with engine.begin() as connection:
        for table_name, columns in _VEHICLE_SCHEMA_COLUMNS.items():
            if not inspector.has_table(table_name):
                continue
            existing = {column["name"] for column in inspector.get_columns(table_name)}
            for column_name, definition in columns.items():
                if column_name not in existing:
                    connection.execute(text(
                        f'ALTER TABLE "{table_name}" ADD COLUMN "{column_name}" {definition}'
                    ))
                    existing.add(column_name)

def build_session_factory(engine):
    return sessionmaker(bind=engine, autoflush=False, expire_on_commit=False, class_=Session)


def get_db(session_factory) -> Generator[Session, None, None]:
    """FastAPI dependency factory; transaction ownership remains with services."""
    db = session_factory()
    try:
        yield db
    finally:
        db.close()
