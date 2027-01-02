from logging.config import fileConfig
import os

from alembic import context
from sqlalchemy import engine_from_config, pool

from app.v2.core.database import Base
from app.v2.modules.family.models import Family, WorkspaceAccess
from app.v2.modules.identity.models import AuthSession, LoginAttempt, User
from app.v2.modules.push.models import PushSubscriptionV2
from app.v2.modules.tasks.models import Task
from app.v2.modules.calendar.models import CalendarEvent
from app.v2.modules.birthdays.models import Birthday
from app.v2.modules.health.module import HealthRecord
from app.v2.modules.home.module import HomeItem, HomeItemExpense
from app.v2.modules.extended.router import VehicleMaintenanceRule
from app.v2.modules.english_progress.model import EnglishProgress
from app.v2.modules.shopping.models import ShoppingItem, ShoppingReceipt, ShoppingReceiptLine, ShoppingStore
from app.v2.modules.recipes.models import Recipe, RecipeCategory
from app.v2.modules.meals.models import WeeklyMealPlan, DatedMealPlan
from app.v2.modules.finance.models import FinanceCategory, FinancePeriod, FinanceTransaction, FinanceAccount, FinanceMandatoryPayment, FinanceIncomeSchedule, FinanceAccountEntry, FinanceMandatoryPaymentRun, FinanceAccountTransfer, LegacyRecordMap

config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

database_url = os.getenv("FC_DATABASE_URL")
if database_url:
    config.set_main_option("sqlalchemy.url", database_url.replace("%", "%%"))

target_metadata = Base.metadata
MIGRATED_TABLES = {
    "auth_sessions", "login_attempts", "workspace_access_v2", "tasks", "home_item_expenses_v2", "vehicle_maintenance_rules_v2", "calendar_events", "birthdays_v2", "health_records_v2", "home_items_v2", "english_progress_v2",
    "shopping_items_v2", "shopping_receipts_v2", "shopping_receipt_lines_v2", "shopping_stores_v2", "recipes_v2", "recipe_categories_v2", "weekly_meal_plans_v2", "dated_meal_plans_v2",
    "finance_categories_v2", "finance_periods_v2", "finance_transactions_v2",
    "finance_accounts_v2", "finance_mandatory_payments_v2", "finance_income_schedules_v2",
    "finance_account_entries_v2", "finance_mandatory_payment_runs_v2",
    "finance_account_transfers_v2", "legacy_record_maps_v2", "push_subscriptions_v2",
}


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
