import tempfile
import unittest
from pathlib import Path

from sqlalchemy import create_engine, inspect, text

from app.v2.core.database import build_engine, ensure_vehicle_schema


class V2VehicleSchemaMigrationTests(unittest.TestCase):
    def test_adds_missing_vehicle_columns_and_is_idempotent(self):
        engine = create_engine("sqlite://")
        try:
            with engine.begin() as connection:
                connection.exec_driver_sql(
                    'CREATE TABLE "vehicle_profiles_v2" (id INTEGER PRIMARY KEY, name VARCHAR(120) NOT NULL)'
                )
                connection.exec_driver_sql(
                    'CREATE TABLE "vehicle_logs_v2" (id INTEGER PRIMARY KEY)'
                )

            ensure_vehicle_schema(engine)
            ensure_vehicle_schema(engine)

            inspector = inspect(engine)
            profile_columns = {column["name"] for column in inspector.get_columns("vehicle_profiles_v2")}
            log_columns = {column["name"] for column in inspector.get_columns("vehicle_logs_v2")}
            self.assertTrue({
                "workspace_owner_id",
                "is_shared",
                "tank_volume",
                "avg_consumption",
                "work_days_per_month",
                "commute_one_way_km",
                "weekend_km_per_month",
                "oil_warn_km",
                "parts_note",
                "osago_expires_on",
            }.issubset(profile_columns))
            self.assertTrue({"finance_transaction_id", "is_budgeted", "fund_source", "workspace_owner_id", "is_shared", "liters"}.issubset(log_columns))

            with engine.begin() as connection:
                connection.execute(
                    text('INSERT INTO "vehicle_profiles_v2" (id, name) VALUES (1, :name)'),
                    {"name": "Test vehicle"},
                )
                row = connection.execute(
                    text(
                        'SELECT tank_volume, avg_consumption, is_shared, work_days_per_month, commute_one_way_km, weekend_km_per_month, '
                        'oil_warn_km, parts_note, osago_expires_on, avg_consumption '
                        'FROM "vehicle_profiles_v2" WHERE id = 1'
                    )
                ).mappings().one()
            self.assertEqual(row["tank_volume"], 55.0)
            self.assertEqual(row["avg_consumption"], 0.0)
            self.assertEqual(row["is_shared"], 0)
            self.assertEqual(row["work_days_per_month"], 15)
            self.assertEqual(row["commute_one_way_km"], 0.0)
            self.assertEqual(row["weekend_km_per_month"], 0.0)
            self.assertEqual(row["oil_warn_km"], 1000)
            self.assertEqual(row["parts_note"], "")
            self.assertIsNone(row["osago_expires_on"])
        finally:
            engine.dispose()

    def test_build_engine_applies_vehicle_schema_to_an_existing_database(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            database_path = Path(temp_dir) / "old-vehicle-schema.db"
            old_engine = create_engine(f"sqlite:///{database_path}")
            try:
                with old_engine.begin() as connection:
                    connection.exec_driver_sql(
                        'CREATE TABLE "vehicle_profiles_v2" (id INTEGER PRIMARY KEY, name VARCHAR(120) NOT NULL)'
                    )
                    connection.exec_driver_sql(
                        'CREATE TABLE "vehicle_logs_v2" (id INTEGER PRIMARY KEY)'
                    )
            finally:
                old_engine.dispose()

            migrated_engine = build_engine(f"sqlite:///{database_path}")
            try:
                profile_columns = {
                    column["name"] for column in inspect(migrated_engine).get_columns("vehicle_profiles_v2")
                }
                log_columns = {
                    column["name"] for column in inspect(migrated_engine).get_columns("vehicle_logs_v2")
                }
                self.assertIn("tank_volume", profile_columns)
                self.assertIn("avg_consumption", profile_columns)
                self.assertIn("osago_expires_on", profile_columns)
                self.assertIn("fund_source", log_columns)
                self.assertIn("liters", log_columns)
            finally:
                migrated_engine.dispose()

    def test_skips_vehicle_tables_that_do_not_exist_yet(self):
        engine = create_engine("sqlite://")
        try:
            ensure_vehicle_schema(engine)
            self.assertEqual(inspect(engine).get_table_names(), [])
        finally:
            engine.dispose()


if __name__ == "__main__":
    unittest.main()
