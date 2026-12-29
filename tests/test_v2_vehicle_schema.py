import tempfile
import unittest
from pathlib import Path

from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import Session

from app.v2.core.database import build_engine, ensure_vehicle_schema
from app.v2.modules.extended.models import VehicleLog, VehicleMaintenanceRule, VehicleProfile


class V2VehicleSchemaMigrationTests(unittest.TestCase):
    def test_migration_covers_every_mapped_vehicle_column_and_is_idempotent(self):
        engine = create_engine("sqlite://")
        try:
            with engine.begin() as connection:
                # Simulate the oldest deployed tables, before later vehicle fields
                # were introduced. Existing data must survive additive migration.
                connection.exec_driver_sql(
                    'CREATE TABLE "vehicle_profiles_v2" (id INTEGER PRIMARY KEY, name VARCHAR(120) NOT NULL)'
                )
                connection.exec_driver_sql(
                    'INSERT INTO "vehicle_profiles_v2" (id, name) VALUES (1, \'Legacy car\')'
                )
                connection.exec_driver_sql(
                    'CREATE TABLE "vehicle_logs_v2" (id INTEGER PRIMARY KEY)'
                )
                connection.exec_driver_sql(
                    'CREATE TABLE "vehicle_maintenance_rules_v2" (id INTEGER PRIMARY KEY)'
                )

            ensure_vehicle_schema(engine)
            ensure_vehicle_schema(engine)

            inspector = inspect(engine)
            expected = {
                "vehicle_profiles_v2": set(VehicleProfile.__table__.columns.keys()) - {"id"},
                "vehicle_logs_v2": set(VehicleLog.__table__.columns.keys()) - {"id"},
                "vehicle_maintenance_rules_v2": set(VehicleMaintenanceRule.__table__.columns.keys()) - {"id"},
            }
            for table_name, mapped_columns in expected.items():
                actual = {column["name"] for column in inspector.get_columns(table_name)}
                self.assertTrue(
                    mapped_columns.issubset(actual),
                    f"{table_name} is missing mapped columns: {sorted(mapped_columns - actual)}",
                )

            with engine.begin() as connection:
                row = connection.execute(text(
                    'SELECT tank_volume, avg_consumption, is_shared, work_days_per_month, '
                    'commute_one_way_km, weekend_km_per_month, oil_warn_km, parts_note, '
                    'osago_expires_on, updated_at FROM "vehicle_profiles_v2" WHERE id = 1'
                )).mappings().one()
            self.assertEqual(row["tank_volume"], 55.0)
            self.assertEqual(row["avg_consumption"], 9.5)
            self.assertEqual(row["is_shared"], 0)
            self.assertEqual(row["work_days_per_month"], 15)
            self.assertEqual(row["commute_one_way_km"], 0.0)
            self.assertEqual(row["weekend_km_per_month"], 0.0)
            self.assertEqual(row["oil_warn_km"], 1000)
            self.assertEqual(row["parts_note"], "")
            self.assertIsNone(row["osago_expires_on"])
            self.assertIsNotNone(row["updated_at"])

            # ORM SELECTs must work against the migrated legacy schema, not just
            # raw SQL column checks.
            with Session(engine) as db:
                car = db.get(VehicleProfile, 1)
                self.assertEqual(car.name, "Legacy car")
                self.assertEqual(car.avg_consumption, 9.5)

                # Exercise the actual ORM INSERT paths used by vehicle creation
                # and the fuel/service journal after the additive migration.
                new_car = VehicleProfile(
                    owner_id=1, name="New car", make_model="Test model",
                    current_mileage=200000, last_oil_mileage=199000,
                )
                db.add(new_car)
                db.commit()
                db.refresh(new_car)
                self.assertEqual(new_car.tank_volume, 55.0)
                self.assertEqual(new_car.avg_consumption, 9.5)

                log = VehicleLog(
                    vehicle_id=new_car.id, owner_id=1, log_type="fuel",
                    title="Заправка", mileage=200100, amount=2500.0,
                    event_date="2026-12-29", liters=40.0,
                    is_budgeted=True, fund_source="fuel",
                )
                db.add(log)
                db.commit()
                db.refresh(log)
                self.assertEqual(log.liters, 40.0)
                self.assertTrue(log.is_budgeted)
                self.assertEqual(log.fund_source, "fuel")
        finally:
            engine.dispose()

    def test_migration_repairs_zero_consumption_from_previous_bad_default(self):
        engine = create_engine("sqlite://")
        try:
            with engine.begin() as connection:
                connection.exec_driver_sql(
                    'CREATE TABLE "vehicle_profiles_v2" ('
                    'id INTEGER PRIMARY KEY, name VARCHAR(120) NOT NULL, '
                    'tank_volume FLOAT NOT NULL DEFAULT 55.0, '
                    'avg_consumption FLOAT NOT NULL DEFAULT 0.0)'
                )
                connection.exec_driver_sql(
                    'INSERT INTO "vehicle_profiles_v2" (id, name) VALUES (1, \'Old default\')'
                )
            ensure_vehicle_schema(engine)
            with engine.connect() as connection:
                value = connection.execute(text(
                    'SELECT avg_consumption FROM "vehicle_profiles_v2" WHERE id = 1'
                )).scalar_one()
            self.assertEqual(value, 9.5)
        finally:
            engine.dispose()

    def test_build_engine_applies_vehicle_schema_to_existing_database(self):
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
                    connection.exec_driver_sql(
                        'CREATE TABLE "vehicle_maintenance_rules_v2" (id INTEGER PRIMARY KEY)'
                    )
            finally:
                old_engine.dispose()

            migrated_engine = build_engine(f"sqlite:///{database_path}")
            try:
                inspector = inspect(migrated_engine)
                self.assertTrue(
                    (set(VehicleProfile.__table__.columns.keys()) - {"id"}).issubset(
                        {column["name"] for column in inspector.get_columns("vehicle_profiles_v2")}
                    )
                )
                self.assertTrue(
                    (set(VehicleLog.__table__.columns.keys()) - {"id"}).issubset(
                        {column["name"] for column in inspector.get_columns("vehicle_logs_v2")}
                    )
                )
                self.assertTrue(
                    (set(VehicleMaintenanceRule.__table__.columns.keys()) - {"id"}).issubset(
                        {column["name"] for column in inspector.get_columns("vehicle_maintenance_rules_v2")}
                    )
                )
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
