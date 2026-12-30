import tempfile
import unittest
from pathlib import Path

from alembic import command
from alembic.config import Config
from alembic.script import ScriptDirectory
from sqlalchemy import create_engine, inspect, text


class V2MigrationTests(unittest.TestCase):
    def test_initial_migration_adds_only_v2_tables_and_can_downgrade(self):
        root = Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as directory:
            database_path = Path(directory) / "migration-test.sqlite"
            url = f"sqlite:///{database_path.as_posix()}"
            engine = create_engine(url)
            with engine.begin() as connection:
                connection.execute(text(
                    "CREATE TABLE families (id INTEGER NOT NULL PRIMARY KEY)"
                ))
                connection.execute(text(
                    "CREATE TABLE users (id INTEGER NOT NULL PRIMARY KEY)"
                ))
            config = Config(str(root / "alembic.ini"))
            config.set_main_option("script_location", str(root / "migrations"))
            config.set_main_option("sqlalchemy.url", url)
            self.assertEqual(ScriptDirectory.from_config(config).get_heads(), ["0055_finance_cycle_settings_and_close_snapshots"])
            command.upgrade(config, "head")
            created = set(inspect(engine).get_table_names())
            self.assertTrue({
                "families", "users", "auth_sessions", "login_attempts",
                "tasks", "calendar_events", "shopping_items_v2", "shopping_stores_v2", "recipes_v2",
                "weekly_meal_plans_v2", "dated_meal_plans_v2", "recipe_categories_v2", "finance_categories_v2",
                "finance_periods_v2", "finance_transactions_v2", "finance_accounts_v2",
                "finance_mandatory_payments_v2", "finance_income_schedules_v2", "finance_account_entries_v2",
                "finance_legacy_period_snapshots_v2",
                "finance_mandatory_payment_runs_v2", "finance_account_transfers_v2",
                "legacy_record_maps_v2", "workspace_access_v2", "birthdays_v2", "health_records_v2", "home_items_v2", "english_progress_v2", "vehicle_profiles_v2", "vehicle_logs_v2", "family_statuses_v2",
                "chat_rooms_v2", "chat_messages_v2", "notification_preferences_v2", "vehicle_maintenance_rules_v2",
                "medication_courses_v2", "medication_doses_v2", "child_measurements_v2",
                "finance_cycle_settings_v2", "finance_period_close_snapshots_v2", "alembic_version",
            }.issubset(created))
            account_columns = {column["name"] for column in inspect(engine).get_columns("finance_accounts_v2")}
            self.assertTrue({"sub_tag", "is_main", "months_to_goal", "allocation_percent", "is_manual_percent", "allowed_users"}.issubset(account_columns))
            workspace_columns = {
                column["name"] for column in inspect(engine).get_columns("workspace_access_v2")
            }
            self.assertTrue({
                "owner_id", "member_id", "can_shopping", "can_recipes", "can_finance",
                "can_tasks", "can_auto", "can_home", "can_health", "can_chat",
                "is_active", "invited_by", "created_at", "updated_at",
            } <= workspace_columns)
            workspace_unique = inspect(engine).get_unique_constraints("workspace_access_v2")
            self.assertIn(
                ("owner_id", "member_id"),
                {tuple(item["column_names"]) for item in workspace_unique},
            )
            english_columns = {column["name"] for column in inspect(engine).get_columns("english_progress_v2")}
            self.assertTrue({"user_id", "revision", "records_json", "updated_at"} <= english_columns)
            finance_transaction_columns = {column["name"] for column in inspect(engine).get_columns("finance_transactions_v2")}
            self.assertTrue({"author_name", "is_archived"} <= finance_transaction_columns)
            finance_period_columns = {column["name"] for column in inspect(engine).get_columns("finance_periods_v2")}
            self.assertIn("close_snapshot_json", finance_period_columns)
            cycle_settings_columns = {column["name"] for column in inspect(engine).get_columns("finance_cycle_settings_v2")}
            self.assertTrue({"family_id", "workspace_owner_id", "close_day", "cycle_mode"} <= cycle_settings_columns)
            close_snapshot_columns = {column["name"] for column in inspect(engine).get_columns("finance_period_close_snapshots_v2")}
            self.assertTrue({"period_id", "family_id", "workspace_owner_id", "closed_by", "allocation_json", "snapshot_json", "created_at"} <= close_snapshot_columns)
            home_columns = {column["name"] for column in inspect(engine).get_columns("home_items_v2")}
            self.assertTrue({"family_id", "owner_id", "item_name", "category", "room", "storage_location", "brand_model", "serial_number", "purchase_date", "warranty_until", "maintenance_date", "notes", "is_shared"} <= home_columns)
            home_family_column = next(column for column in inspect(engine).get_columns("home_items_v2") if column["name"] == "family_id")
            self.assertTrue(home_family_column["nullable"])
            expense_family_column = next(column for column in inspect(engine).get_columns("home_item_expenses_v2") if column["name"] == "family_id")
            self.assertTrue(expense_family_column["nullable"])
            growth_columns = {column["name"] for column in inspect(engine).get_columns("child_measurements_v2")}
            self.assertTrue({"family_id", "owner_id", "member_name", "measured_on",
                             "height_cm", "weight_kg", "notes", "is_shared"} <= growth_columns)
            health_columns = {column["name"] for column in inspect(engine).get_columns("health_records_v2")}
            self.assertTrue({"family_id", "owner_id", "member_name", "record_type", "title", "details", "event_date", "reminder_date", "status", "is_shared"} <= health_columns)
            health_family_column = next(column for column in inspect(engine).get_columns("health_records_v2") if column["name"] == "family_id")
            self.assertTrue(health_family_column["nullable"])
            measurement_family_column = next(column for column in inspect(engine).get_columns("child_measurements_v2") if column["name"] == "family_id")
            self.assertTrue(measurement_family_column["nullable"])
            for table in ("vehicle_profiles_v2", "vehicle_logs_v2", "vehicle_maintenance_rules_v2"):
                family_column = next(column for column in inspect(engine).get_columns(table) if column["name"] == "family_id")
                self.assertTrue(family_column["nullable"], table)
            for table in ("medication_courses_v2", "medication_doses_v2"):
                family_column = next(column for column in inspect(engine).get_columns(table) if column["name"] == "family_id")
                self.assertTrue(family_column["nullable"], table)
            provenance_columns = {
                column["name"] for column in inspect(engine).get_columns("legacy_record_maps_v2")
            }
            self.assertTrue({
                "source_system", "source_table", "source_id", "family_id",
                "destination_table", "destination_id", "source_fingerprint", "mapped_at",
            } <= provenance_columns)
            provenance_constraints = inspect(engine).get_unique_constraints("legacy_record_maps_v2")
            unique_columns = {tuple(item["column_names"]) for item in provenance_constraints}
            self.assertIn(("source_system", "source_table", "source_id"), unique_columns)
            self.assertIn(("destination_table", "destination_id"), unique_columns)
            receipt_columns = {column["name"]: column for column in inspect(engine).get_columns("shopping_receipts_v2")}
            self.assertIn("paid_by_user_id", receipt_columns)
            self.assertFalse(receipt_columns["paid_by_user_id"]["nullable"])
            shopping_columns = {
                column["name"] for column in inspect(engine).get_columns("shopping_items_v2")
            }
            self.assertTrue(
                {"family_id", "store_name", "is_purchased", "purchased_at"} <= shopping_columns
            )
            shopping_family_column = next(
                column for column in inspect(engine).get_columns("shopping_items_v2")
                if column["name"] == "family_id"
            )
            self.assertTrue(shopping_family_column["nullable"])
            receipt_family_column = next(
                column for column in inspect(engine).get_columns("shopping_receipts_v2")
                if column["name"] == "family_id"
            )
            self.assertTrue(receipt_family_column["nullable"])
            recipe_family_column = next(
                column for column in inspect(engine).get_columns("recipes_v2")
                if column["name"] == "family_id"
            )
            self.assertTrue(recipe_family_column["nullable"])
            store_columns = {
                column["name"] for column in inspect(engine).get_columns("shopping_stores_v2")
            }
            self.assertTrue({"family_id", "owner_id", "name"} <= store_columns)
            category_columns = {
                column["name"] for column in inspect(engine).get_columns("recipe_categories_v2")
            }
            self.assertTrue({"id", "family_id", "owner_id", "name", "created_at"} <= category_columns)
            category_indexes = {
                index["name"] for index in inspect(engine).get_indexes("recipe_categories_v2")
            }
            self.assertTrue({
                "ix_recipe_categories_v2_family_id", "ix_recipe_categories_v2_owner_id",
                "uq_recipe_categories_v2_family_name", "uq_recipe_categories_v2_personal_name",
            } <= category_indexes)
            recipe_columns = {
                column["name"] for column in inspect(engine).get_columns("recipes_v2")
            }
            weekly_columns = {
                column["name"] for column in inspect(engine).get_columns("weekly_meal_plans_v2")
            }
            dated_columns = {
                column["name"] for column in inspect(engine).get_columns("dated_meal_plans_v2")
            }
            self.assertTrue({"family_id", "owner_id", "ingredients", "is_shared"} <= recipe_columns)
            self.assertTrue({"family_id", "user_id", "day_index", "meal_type", "recipe_id"} <= weekly_columns)
            self.assertTrue({"family_id", "user_id", "plan_date", "meal_type", "recipe_id"} <= dated_columns)
            for table in ("weekly_meal_plans_v2", "dated_meal_plans_v2"):
                family_column = next(column for column in inspect(engine).get_columns(table) if column["name"] == "family_id")
                self.assertTrue(family_column["nullable"])
                self.assertIn("user_id", {column["name"] for column in inspect(engine).get_columns(table)})
                indexes = {index["name"] for index in inspect(engine).get_indexes(table)}
                self.assertIn("uq_" + ("weekly_meal_v2_personal_slot" if table.startswith("weekly") else "dated_meal_v2_personal_slot"), indexes)
            account_entry_columns = {
                column["name"] for column in inspect(engine).get_columns("finance_account_entries_v2")
            }
            self.assertTrue({"family_id", "account_id", "user_id", "action", "amount",
                             "balance_after", "comment", "transfer_id"} <= account_entry_columns)
            transfer_columns = {
                column["name"] for column in inspect(engine).get_columns("finance_account_transfers_v2")
            }
            self.assertTrue({"family_id", "source_account_id", "destination_account_id",
                             "user_id", "amount", "comment", "created_at"} <= transfer_columns)
            mandatory_run_columns = {
                column["name"] for column in inspect(engine).get_columns("finance_mandatory_payment_runs_v2")
            }
            self.assertTrue({"family_id", "mandatory_payment_id", "period_id", "transaction_id",
                             "paid_by", "paid_at"} <= mandatory_run_columns)
            income_schedule_columns = {
                column["name"] for column in inspect(engine).get_columns("finance_income_schedules_v2")
            }
            self.assertTrue({"family_id", "user_id", "day_of_month", "title"} <= income_schedule_columns)
            finance_columns = {
                column["name"] for column in inspect(engine).get_columns("finance_transactions_v2")
            }
            self.assertTrue({"family_id", "period_id", "user_id", "entry_type", "amount",
                             "is_personal", "is_shared", "is_salary_contribution"} <= finance_columns)
            finance_family_column = next(column for column in inspect(engine).get_columns("finance_transactions_v2") if column["name"] == "family_id")
            finance_period_column = next(column for column in inspect(engine).get_columns("finance_transactions_v2") if column["name"] == "period_id")
            self.assertTrue(finance_family_column["nullable"])
            self.assertTrue(finance_period_column["nullable"])
            birthday_columns = {
                column["name"] for column in inspect(engine).get_columns("birthdays_v2")
            }
            self.assertTrue({"family_id", "owner_id", "person_name", "birth_date",
                             "gift_ideas", "is_shared"} <= birthday_columns)
            calendar_columns = {column["name"] for column in inspect(engine).get_columns("calendar_events")}
            self.assertTrue({"repeat_interval", "custom_next_at", "is_shared", "allowed_users", "is_completed", "recurrence_root_id"} <= calendar_columns)
            calendar_family_column = next(column for column in inspect(engine).get_columns("calendar_events") if column["name"] == "family_id")
            self.assertTrue(calendar_family_column["nullable"])
            task_family_column = next(column for column in inspect(engine).get_columns("tasks") if column["name"] == "family_id")
            self.assertTrue(task_family_column["nullable"])
            for table in ("tasks", "calendar_events"):
                columns = {column["name"] for column in inspect(engine).get_columns(table)}
                self.assertIn("workspace_owner_id", columns)
                owner_column = next(column for column in inspect(engine).get_columns(table) if column["name"] == "workspace_owner_id")
                self.assertTrue(owner_column["nullable"])
                self.assertIn("ix_" + table + "_workspace_owner_id", {item["name"] for item in inspect(engine).get_indexes(table)})
            command.downgrade(config, "base")
            remaining = set(inspect(engine).get_table_names())
            self.assertEqual(remaining, {"families", "users", "alembic_version"})
            engine.dispose()


    def test_task_hierarchy_migration_tolerates_existing_parent_column(self):
        root = Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as directory:
            database_path = Path(directory) / "existing-parent-column.sqlite"
            url = f"sqlite:///{database_path.as_posix()}"
            engine = create_engine(url)
            with engine.begin() as connection:
                connection.execute(text(
                    "CREATE TABLE families (id INTEGER NOT NULL PRIMARY KEY)"
                ))
                connection.execute(text(
                    "CREATE TABLE users (id INTEGER NOT NULL PRIMARY KEY)"
                ))
            config = Config(str(root / "alembic.ini"))
            config.set_main_option("script_location", str(root / "migrations"))
            config.set_main_option("sqlalchemy.url", url)
            command.upgrade(config, "0010_v2_task_archive")
            # Reproduce a deployment where the column exists but Alembic has
            # not yet recorded revision 0011.
            with engine.begin() as connection:
                connection.execute(text(
                    "ALTER TABLE tasks ADD COLUMN parent_task_id INTEGER"
                ))
            command.upgrade(config, "head")
            inspector = inspect(engine)
            task_columns = {column["name"] for column in inspector.get_columns("tasks")}
            self.assertIn("parent_task_id", task_columns)
            task_indexes = {index["name"] for index in inspector.get_indexes("tasks")}
            self.assertIn("ix_tasks_parent_task_id", task_indexes)
            parent_foreign_keys = [
                fk for fk in inspector.get_foreign_keys("tasks")
                if fk.get("constrained_columns") == ["parent_task_id"]
                and fk.get("referred_table") == "tasks"
                and fk.get("referred_columns") == ["id"]
            ]
            self.assertTrue(parent_foreign_keys)
            engine.dispose()



    def test_initial_migration_bootstraps_completely_empty_database(self):
        root = Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as directory:
            database_path = Path(directory) / "empty-v2.sqlite"
            url = f"sqlite:///{database_path.as_posix()}"
            engine = create_engine(url)
            config = Config(str(root / "alembic.ini"))
            config.set_main_option("script_location", str(root / "migrations"))
            config.set_main_option("sqlalchemy.url", url)

            command.upgrade(config, "head")

            inspector = inspect(engine)
            tables = set(inspector.get_table_names())
            self.assertIn("families", tables)
            self.assertIn("users", tables)
            self.assertIn("tasks", tables)
            family_columns = {column["name"] for column in inspector.get_columns("families")}
            user_columns = {column["name"] for column in inspector.get_columns("users")}
            self.assertTrue({"id", "name", "invite_code", "food_fund_budget",
                             "household_fund_budget"} <= family_columns)
            self.assertTrue({"id", "username", "hashed_password", "family_id",
                             "theme", "salary_day"} <= user_columns)
            task_columns = {column["name"] for column in inspector.get_columns("tasks")}
            self.assertTrue({"parent_task_id", "recurrence_root_id"} <= task_columns)
            task_fks = inspector.get_foreign_keys("tasks")
            self.assertTrue(any(fk.get("referred_table") == "families" for fk in task_fks))
            self.assertTrue(any(fk.get("referred_table") == "users" for fk in task_fks))
            engine.dispose()

if __name__ == "__main__":
    unittest.main()
