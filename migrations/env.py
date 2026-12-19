from logging.config import fileConfig
import os

from alembic import context
from sqlalchemy import engine_from_config, pool

from app.v2.core.database import Base
from app.v2.modules.family.models import Family
from app.v2.modules.identity.models import AuthSession, LoginAttempt, User
from app.v2.modules.tasks.models import Task
from app.v2.modules.calendar.models import CalendarEvent

config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

database_url = os.getenv("FC_DATABASE_URL")
if database_url:
    config.set_main_option("sqlalchemy.url", database_url.replace("%", "%%"))

target_metadata = Base.metadata
MIGRATED_TABLES = {"auth_sessions", "login_attempts", "tasks", "calendar_events"}


def include_object(obj, name, type_, reflected, compare_to):
    if type_ == "table":
        return name in MIGRATED_TABLES
    table = getattr(obj, "table", None)
    if table is not None:
        return table.name in MIGRATED_TABLES
    return True


def run_migrations_offline():
    context.configure(
        url=config.get_main_option("sqlalchemy.url"),
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        include_object=include_object,
        compare_type=True,
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online():
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )
    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            include_object=include_object,
            compare_type=True,
        )
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
