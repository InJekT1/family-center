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

    # Run additive schema updates against already-existing tables.
    ensure_vehicle_schema(engine)
    ensure_user_weather_schema(engine)
    return engine



_VEHICLE_SCHEMA_COLUMNS = {
    # Keep these definitions aligned with VehicleProfile in modules/extended/models.py.
    # Include the original fields as well as later additions: production SQLite files
    # may have been created by several historical versions of the app.
    "vehicle_profiles_v2": {
        "family_id": "INTEGER",
        "workspace_owner_id": "INTEGER",
        "is_shared": "BOOLEAN NOT NULL DEFAULT 0",
        "owner_id": "INTEGER",
        "name": "VARCHAR(120) NOT NULL DEFAULT ''",
        "make_model": "VARCHAR(160) NOT NULL DEFAULT ''",
        "plate": "VARCHAR(24) NOT NULL DEFAULT ''",
        "current_mileage": "INTEGER NOT NULL DEFAULT 0",
        "oil_interval": "INTEGER NOT NULL DEFAULT 10000",
        "last_oil_mileage": "INTEGER NOT NULL DEFAULT 0",
        "tank_volume": "FLOAT NOT NULL DEFAULT 55.0",
        "avg_consumption": "FLOAT NOT NULL DEFAULT 9.5",
        "fuel_price": "FLOAT NOT NULL DEFAULT 60.0",
        "work_days_per_month": "INTEGER NOT NULL DEFAULT 15",
        "commute_one_way_km": "FLOAT NOT NULL DEFAULT 0.0",
        "weekend_km_per_month": "FLOAT NOT NULL DEFAULT 0.0",
        "oil_warn_km": "INTEGER NOT NULL DEFAULT 1000",
        "parts_note": "VARCHAR(2000) NOT NULL DEFAULT ''",
        "osago_expires_on": "VARCHAR(10)",
        "updated_at": "DATETIME",
    },
    # Keep these definitions aligned with VehicleLog in modules/extended/models.py.
    "vehicle_logs_v2": {
        "vehicle_id": "INTEGER",
        "finance_transaction_id": "INTEGER",
        "is_budgeted": "BOOLEAN NOT NULL DEFAULT 0",
        "fund_source": "VARCHAR(16) NOT NULL DEFAULT 'general'",
        "family_id": "INTEGER",
        "owner_id": "INTEGER",
        "workspace_owner_id": "INTEGER",
        "is_shared": "BOOLEAN NOT NULL DEFAULT 0",
        "log_type": "VARCHAR(24) NOT NULL DEFAULT 'other'",
        "title": "VARCHAR(180) NOT NULL DEFAULT ''",
        "mileage": "INTEGER NOT NULL DEFAULT 0",
        "amount": "FLOAT NOT NULL DEFAULT 0.0",
        "event_date": "VARCHAR(10) NOT NULL DEFAULT '1970-01-01'",
        "notes": "TEXT NOT NULL DEFAULT ''",
        "liters": "FLOAT",
    },
    # Maintenance rules are part of the same vehicle module and can also survive
    # across deployments with an older, incomplete SQLite schema.
    "vehicle_maintenance_rules_v2": {
        "family_id": "INTEGER",
        "vehicle_id": "INTEGER",
        "owner_id": "INTEGER",
        "workspace_owner_id": "INTEGER",
        "is_shared": "BOOLEAN NOT NULL DEFAULT 0",
        "item_name": "VARCHAR(160) NOT NULL DEFAULT ''",
        "interval_km": "INTEGER",
        "interval_months": "INTEGER",
        "last_service_mileage": "INTEGER",
        "last_service_date": "VARCHAR(10)",
        "notes": "VARCHAR(1000) NOT NULL DEFAULT ''",
        "is_active": "BOOLEAN NOT NULL DEFAULT 1",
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

    # Backfill in a separate transaction after all ALTER TABLE statements have
    # committed. This also repairs databases where the columns were added by an
    # earlier app version with incomplete defaults.
    if inspect(engine).has_table("vehicle_profiles_v2"):
        with engine.begin() as connection:
            connection.execute(text(
                'UPDATE "vehicle_profiles_v2" SET updated_at = CURRENT_TIMESTAMP '
                'WHERE updated_at IS NULL'
            ))
            # 0 was introduced as a temporary migration default in an earlier
            # release; valid vehicle payloads require consumption >= 1.
            connection.execute(text(
                'UPDATE "vehicle_profiles_v2" SET avg_consumption = 9.5 '
                'WHERE avg_consumption IS NULL OR avg_consumption <= 0'
            ))

def build_session_factory(engine):
    return sessionmaker(bind=engine, autoflush=False, expire_on_commit=False, class_=Session)


def get_db(session_factory) -> Generator[Session, None, None]:
    """FastAPI dependency factory; transaction ownership remains with services."""
    db = session_factory()
    try:
        yield db
    finally:
        db.close()


_USER_WEATHER_SCHEMA_COLUMNS = {
    "weather_city": "VARCHAR(120) DEFAULT 'Москва'",
    "weather_lat": "FLOAT DEFAULT 55.7558",
    "weather_lon": "FLOAT DEFAULT 37.6173",
    "weather_alerts_enabled": "BOOLEAN NOT NULL DEFAULT 1",
    "last_weather_alert_key": "VARCHAR(80)",
}


def ensure_user_weather_schema(engine) -> None:
    """Add weather preference columns to users table safely and idempotently on SQLite."""
    if not engine.url.drivername.startswith("sqlite"):
        return
    if not inspect(engine).has_table("users"):
        return
    with engine.begin() as connection:
        existing = {row[1] for row in connection.exec_driver_sql('PRAGMA table_info("users")').fetchall()}
        for column_name, definition in _USER_WEATHER_SCHEMA_COLUMNS.items():
            if column_name not in existing:
                connection.execute(text(f'ALTER TABLE "users" ADD COLUMN "{column_name}" {definition}'))
                existing.add(column_name)
