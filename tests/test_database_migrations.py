import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

from sqlalchemy import create_engine, inspect, event
from sqlalchemy.orm import sessionmaker

from app import models
from app.realtime import _backup_sqlite_database, create_daily_database_backup, restore_database_backup, run_auto_migrations


def run_backup(target_engine):
    return create_daily_database_backup(target_engine, retention=2)


class DatabaseMigrationSafetyTests(unittest.TestCase):
    def test_car_service_plan_columns_migrate_and_preserve_existing_vehicle_data(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            test_engine = create_engine(f"sqlite:///{Path(temp_dir) / 'car-service.db'}")
            try:
                models.Base.metadata.create_all(bind=test_engine)
                with test_engine.begin() as conn:
                    conn.exec_driver_sql("ALTER TABLE car_profiles DROP COLUMN next_service_title")
                    conn.exec_driver_sql("ALTER TABLE car_profiles DROP COLUMN next_service_mileage")
                    conn.exec_driver_sql("ALTER TABLE car_profiles DROP COLUMN next_service_date")
                    conn.exec_driver_sql("ALTER TABLE car_profiles DROP COLUMN next_service_items")
                    conn.exec_driver_sql(
                        "INSERT INTO car_profiles (family_id, car_name, current_mileage) VALUES (1, 'Legacy car', 42000)"
                    )
                run_auto_migrations(target_engine=test_engine, create_backup=False)
                run_auto_migrations(target_engine=test_engine, create_backup=False)
                columns = {item["name"] for item in inspect(test_engine).get_columns("car_profiles")}
                self.assertTrue({"next_service_title", "next_service_mileage", "next_service_date", "next_service_items"}.issubset(columns))
                with test_engine.connect() as conn:
                    row = conn.exec_driver_sql(
                        "SELECT car_name, current_mileage, next_service_title, next_service_mileage, next_service_date, next_service_items FROM car_profiles WHERE family_id = 1"
                    ).one()
                self.assertEqual(row, ("Legacy car", 42000, "", None, "", ""))
            finally:
                test_engine.dispose()

    def test_family_scoped_checkup_and_storage_indexes_are_migrated(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            database_path = Path(temp_dir) / "indexes.db"
            test_engine = create_engine(f"sqlite:///{database_path}")
            try:
                models.Base.metadata.create_all(bind=test_engine)
                with test_engine.begin() as conn:
                    conn.exec_driver_sql("DROP INDEX IF EXISTS ix_checkup_history_family_code")
                    conn.exec_driver_sql("DROP INDEX IF EXISTS ix_storage_items_family_id_id")

                run_auto_migrations(target_engine=test_engine, create_backup=False)
                inspector = inspect(test_engine)
                checkup_indexes = {item["name"] for item in inspector.get_indexes("checkup_history")}
                storage_indexes = {item["name"] for item in inspector.get_indexes("storage_items")}
                self.assertIn("ix_checkup_history_family_code", checkup_indexes)
                self.assertIn("ix_storage_items_family_id_id", storage_indexes)
            finally:
                test_engine.dispose()

    def test_frequently_used_family_lookup_indexes_are_migrated_idempotently(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            test_engine = create_engine(f"sqlite:///{Path(temp_dir) / 'family-lookup-indexes.db'}")
            expected = {
                "users": "ix_users_family_id",
                "categories": "ix_categories_family_id",
                "piggy_banks": "ix_piggy_banks_family_id",
                "mandatory_payments": "ix_mandatory_payments_family_id",
                "stores": "ix_stores_family_id",
                "recipes": "ix_recipes_family_id",
            }
            try:
                models.Base.metadata.create_all(bind=test_engine)
                with test_engine.begin() as conn:
                    for table_name, index_name in expected.items():
                        conn.exec_driver_sql(f"DROP INDEX IF EXISTS {index_name}")

                run_auto_migrations(target_engine=test_engine, create_backup=False)
                run_auto_migrations(target_engine=test_engine, create_backup=False)
                inspector = inspect(test_engine)
                for table_name, index_name in expected.items():
                    with self.subTest(table=table_name):
                        indexes = {item["name"] for item in inspector.get_indexes(table_name)}
                        self.assertIn(index_name, indexes)
            finally:
                test_engine.dispose()

    def test_health_record_author_columns_migrate_without_losing_legacy_rows(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            database_path = Path(temp_dir) / "health-migration.db"
            test_engine = create_engine(f"sqlite:///{database_path}")
            try:
                models.Base.metadata.create_all(bind=test_engine)
                # Recreate these two tables in their pre-ownership shape. SQLite cannot
                # DROP a column referenced by a foreign key, so model an old deployment
                # directly instead of mutating the new schema backwards.
                with test_engine.begin() as conn:
                    conn.exec_driver_sql("DROP TABLE active_treatments")
                    conn.exec_driver_sql("""
                        CREATE TABLE active_treatments (
                            id INTEGER PRIMARY KEY,
                            family_id INTEGER,
                            patient_name VARCHAR,
                            medicine_name VARCHAR,
                            dosage VARCHAR,
                            interval_hours FLOAT DEFAULT 6.0,
                            next_dose_at DATETIME,
                            last_temp VARCHAR DEFAULT '',
                            is_active BOOLEAN DEFAULT 1,
                            logs_json VARCHAR DEFAULT '[]'
                        )
                    """)
                    conn.exec_driver_sql("DROP TABLE doctor_appointments")
                    conn.exec_driver_sql("""
                        CREATE TABLE doctor_appointments (
                            id INTEGER PRIMARY KEY,
                            family_id INTEGER,
                            patient_name VARCHAR,
                            specialty VARCHAR,
                            clinic_place VARCHAR DEFAULT '',
                            visit_at VARCHAR,
                            notes VARCHAR DEFAULT '',
                            doctor_recommendations VARCHAR DEFAULT '',
                            is_completed BOOLEAN DEFAULT 0
                        )
                    """)
                    conn.exec_driver_sql(
                        "INSERT INTO active_treatments (id, family_id, patient_name, medicine_name, dosage) VALUES (1, 1, 'Legacy patient', 'Legacy medicine', '1')"
                    )
                    conn.exec_driver_sql(
                        "INSERT INTO doctor_appointments (id, family_id, patient_name, specialty, visit_at) VALUES (1, 1, 'Legacy patient', 'Legacy specialty', '2026-12-20T10:00')"
                    )

                run_auto_migrations(target_engine=test_engine, create_backup=False)
                inspector = inspect(test_engine)
                self.assertIn("created_by_user_id", {c["name"] for c in inspector.get_columns("active_treatments")})
                self.assertIn("created_by_user_id", {c["name"] for c in inspector.get_columns("doctor_appointments")})
                with test_engine.connect() as conn:
                    treatment = conn.exec_driver_sql(
                        "SELECT medicine_name, created_by_user_id FROM active_treatments WHERE id = 1"
                    ).one()
                    visit = conn.exec_driver_sql(
                        "SELECT specialty, created_by_user_id FROM doctor_appointments WHERE id = 1"
                    ).one()
                    self.assertEqual(treatment, ("Legacy medicine", None))
                    self.assertEqual(visit, ("Legacy specialty", None))
            finally:
                test_engine.dispose()

    def test_task_revision_timestamp_is_added_to_legacy_schema_without_losing_tasks(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            database_path = Path(temp_dir) / "task-revision.db"
            test_engine = create_engine(f"sqlite:///{database_path}")
            try:
                models.Base.metadata.create_all(bind=test_engine)
                with test_engine.begin() as conn:
                    conn.exec_driver_sql("ALTER TABLE tasks DROP COLUMN updated_at")
                    conn.exec_driver_sql(
                        "INSERT INTO tasks (family_id, owner_id, title, is_shared, is_done) "
                        "VALUES (1, 1, 'Legacy task', 1, 0)"
                    )

                run_auto_migrations(target_engine=test_engine, create_backup=False)
                columns = {column["name"] for column in inspect(test_engine).get_columns("tasks")}
                self.assertIn("updated_at", columns)
                with test_engine.connect() as conn:
                    row = conn.exec_driver_sql(
                        "SELECT title, is_done, updated_at FROM tasks WHERE title = 'Legacy task'"
                    ).one()
                    self.assertEqual(row, ("Legacy task", 0, None))
            finally:
                test_engine.dispose()

    def test_legacy_calendar_reminders_keep_original_recurrence_day(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            database_path = Path(temp_dir) / "reminder-migration.db"
            test_engine = create_engine(f"sqlite:///{database_path}")
            try:
                models.Base.metadata.create_all(bind=test_engine)
                with test_engine.begin() as conn:
                    conn.exec_driver_sql("ALTER TABLE calendar_reminders DROP COLUMN repeat_anchor_day")
                    conn.exec_driver_sql(
                        "INSERT INTO calendar_reminders "
                        "(family_id, owner_id, title, remind_at, repeat_interval) "
                        "VALUES (1, 1, 'Month end', '2027-01-31T09:00', 'monthly')"
                    )

                run_auto_migrations(target_engine=test_engine, create_backup=False)
                columns = {column["name"] for column in inspect(test_engine).get_columns("calendar_reminders")}
                self.assertIn("repeat_anchor_day", columns)
                with test_engine.connect() as conn:
                    self.assertEqual(
                        conn.exec_driver_sql(
                            "SELECT repeat_anchor_day FROM calendar_reminders WHERE title = 'Month end'"
                        ).scalar_one(),
                        31,
                    )
            finally:
                test_engine.dispose()

    def test_daily_backup_is_verified_and_retention_keeps_newest(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            database_path = Path(temp_dir) / "family.db"
            test_engine = create_engine(f"sqlite:///{database_path}")
            try:
                models.Base.metadata.create_all(bind=test_engine)
                with test_engine.begin() as conn:
                    conn.exec_driver_sql(
                        "INSERT INTO families (name, invite_code) VALUES ('Backup test', 'backup-test')"
                    )

                first = run_backup(test_engine)
                second = run_backup(test_engine)
                third = run_backup(test_engine)
                # A daily backup is idempotent: repeated calls reuse the same verified file.
                self.assertEqual(first, second)
                self.assertEqual(second, third)
                self.assertTrue(third.is_file())
                backups = sorted((database_path.parent / "backups").glob("family-*.sqlite3"))
                self.assertEqual(len(backups), 1)
                with sqlite3.connect(str(third)) as backup:
                    self.assertEqual(backup.execute("PRAGMA integrity_check").fetchone()[0], "ok")
                    self.assertEqual(
                        backup.execute("SELECT name FROM families").fetchone()[0],
                        "Backup test",
                    )
            finally:
                test_engine.dispose()

    def test_restore_creates_separate_verified_database_without_overwriting(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            database_path = Path(temp_dir) / "family.db"
            restored_path = Path(temp_dir) / "restored" / "family-restored.db"
            test_engine = create_engine(f"sqlite:///{database_path}")
            try:
                models.Base.metadata.create_all(bind=test_engine)
                with test_engine.begin() as conn:
                    conn.exec_driver_sql(
                        "INSERT INTO families (name, invite_code) VALUES ('Restore test', 'restore-test')"
                    )

                backup_path = run_backup(test_engine)
                restored = restore_database_backup(backup_path, restored_path)
                self.assertEqual(restored, restored_path.resolve())
                with sqlite3.connect(str(restored)) as db:
                    self.assertEqual(db.execute("PRAGMA integrity_check").fetchone()[0], "ok")
                    self.assertEqual(
                        db.execute("SELECT name FROM families").fetchone()[0],
                        "Restore test",
                    )
                with self.assertRaises(FileExistsError):
                    restore_database_backup(backup_path, restored_path)
            finally:
                test_engine.dispose()

    def test_migration_preserves_existing_rows_and_creates_one_backup(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            database_path = Path(temp_dir) / "family.db"
            test_engine = create_engine(f"sqlite:///{database_path}")

            try:
                models.Base.metadata.create_all(bind=test_engine)
                TestSession = sessionmaker(bind=test_engine)
                with TestSession() as db:
                    family = models.Family(name="Migration test", invite_code="migration-test")
                    db.add(family)
                    db.flush()
                    user = models.User(
                        username="migration-user",
                        display_name="Migration User",
                        hashed_password="not-a-real-password",
                        family_id=family.id,
                    )
                    db.add(user)
                    db.commit()
                    family_id = family.id
                    user_id = user.id

                # Simulate an older deployed schema missing a recently added field.
                with test_engine.begin() as conn:
                    conn.exec_driver_sql("ALTER TABLE users DROP COLUMN salary_day")

                self.assertNotIn(
                    "salary_day",
                    {column["name"] for column in inspect(test_engine).get_columns("users")},
                )

                run_auto_migrations(target_engine=test_engine)

                columns_after = {
                    column["name"] for column in inspect(test_engine).get_columns("users")
                }
                self.assertIn("salary_day", columns_after)

                with TestSession() as db:
                    saved_user = db.query(models.User).filter_by(id=user_id).one()
                    self.assertEqual(saved_user.username, "migration-user")
                    self.assertEqual(saved_user.family_id, family_id)
                    self.assertEqual(db.query(models.Family).count(), 1)

                backup_dir = database_path.parent / "backups"
                backups = list(backup_dir.glob("family-*.sqlite3"))
                self.assertEqual(len(backups), 1)

                # The backup is a consistent pre-migration copy containing the old data.
                with sqlite3.connect(backups[0]) as backup:
                    row = backup.execute(
                        "SELECT username, family_id FROM users WHERE id = ?",
                        (user_id,),
                    ).fetchone()
                    self.assertEqual(row, ("migration-user", family_id))
                    backup_columns = {
                        row[1] for row in backup.execute("PRAGMA table_info(users)")
                    }
                    self.assertNotIn("salary_day", backup_columns)

                # Re-running migrations is safe and does not create redundant backups.
                run_auto_migrations(target_engine=test_engine)
                self.assertEqual(len(list(backup_dir.glob("family-*.sqlite3"))), 1)
                with TestSession() as db:
                    self.assertEqual(db.query(models.User).count(), 1)
            finally:
                test_engine.dispose()


    def test_backup_skips_memory_missing_empty_and_non_sqlite_databases(self):
        from types import SimpleNamespace

        unsupported = SimpleNamespace(
            dialect=SimpleNamespace(name="postgresql"),
            url=SimpleNamespace(database="unused"),
        )
        self.assertIsNone(_backup_sqlite_database(unsupported))
        self.assertIsNone(create_daily_database_backup(unsupported))

        memory_engine = create_engine("sqlite:///:memory:")
        try:
            self.assertIsNone(_backup_sqlite_database(memory_engine))
            self.assertIsNone(create_daily_database_backup(memory_engine))
        finally:
            memory_engine.dispose()

        with tempfile.TemporaryDirectory() as temp_dir:
            missing_engine = create_engine(f"sqlite:///{Path(temp_dir) / 'missing.db'}")
            try:
                self.assertIsNone(_backup_sqlite_database(missing_engine))
                self.assertIsNone(create_daily_database_backup(missing_engine))
            finally:
                missing_engine.dispose()

            empty_path = Path(temp_dir) / "empty.db"
            empty_path.touch()
            empty_engine = create_engine(f"sqlite:///{empty_path}")
            try:
                self.assertIsNone(_backup_sqlite_database(empty_engine))
                self.assertIsNone(create_daily_database_backup(empty_engine))
            finally:
                empty_engine.dispose()

    def test_backup_destination_must_stay_inside_backup_directory(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            database_path = Path(temp_dir) / "family.db"
            outside_path = Path(temp_dir) / "outside.sqlite3"
            test_engine = create_engine(f"sqlite:///{database_path}")
            try:
                models.Base.metadata.create_all(bind=test_engine)
                with self.assertRaisesRegex(ValueError, "inside the database backup directory"):
                    _backup_sqlite_database(test_engine, backup_path=outside_path)
            finally:
                test_engine.dispose()

    def test_corrupt_daily_backup_is_replaced_and_old_backups_are_pruned(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            database_path = Path(temp_dir) / "family.db"
            test_engine = create_engine(f"sqlite:///{database_path}")
            try:
                models.Base.metadata.create_all(bind=test_engine)
                backup_dir = database_path.parent / "backups"
                backup_dir.mkdir()
                daily_path = backup_dir / f"family-{__import__('datetime').datetime.now(__import__('datetime').timezone.utc).strftime('%Y%m%d')}-daily.sqlite3"
                daily_path.write_bytes(b"not a sqlite database")
                for index in range(3):
                    (backup_dir / f"family-old-{index}.sqlite3").write_bytes(b"old backup")

                backup = create_daily_database_backup(test_engine, retention=2)

                self.assertTrue(backup.is_file())
                with sqlite3.connect(str(backup)) as check:
                    self.assertEqual(check.execute("PRAGMA integrity_check").fetchone()[0], "ok")
                self.assertEqual(len(list(backup_dir.glob("family-*.sqlite3"))), 2)
            finally:
                test_engine.dispose()

    def test_restore_rejects_corrupt_backup_and_removes_partial_destination(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            broken = Path(temp_dir) / "broken.sqlite3"
            destination = Path(temp_dir) / "restored" / "new.sqlite3"
            broken.write_bytes(b"not a sqlite database")

            with self.assertRaises(sqlite3.DatabaseError):
                restore_database_backup(broken, destination)

            self.assertFalse(destination.exists())

    def test_migrations_propagate_unexpected_alter_errors(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            test_engine = create_engine(f"sqlite:///{Path(temp_dir) / 'migration-error.db'}")
            try:
                models.Base.metadata.create_all(bind=test_engine)

                def reject_first_alter(conn, cursor, statement, parameters, context, executemany):
                    if statement.startswith("ALTER TABLE families ADD COLUMN food_fund_budget"):
                        raise RuntimeError("unexpected migration failure")

                event.listen(test_engine, "before_cursor_execute", reject_first_alter)
                try:
                    with self.assertRaisesRegex(RuntimeError, "unexpected migration failure"):
                        run_auto_migrations(target_engine=test_engine, create_backup=False)
                finally:
                    event.remove(test_engine, "before_cursor_execute", reject_first_alter)
            finally:
                test_engine.dispose()


    def test_backup_failure_removes_partial_file_and_preserves_original_exception(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            database_path = Path(temp_dir) / "family.db"
            test_engine = create_engine(f"sqlite:///{database_path}")
            try:
                models.Base.metadata.create_all(bind=test_engine)
                backup_path = database_path.parent / "backups" / "partial.sqlite3"
                backup_path.parent.mkdir()
                backup_path.write_bytes(b"partial")
                source, destination = MagicMock(), MagicMock()
                source.__enter__.return_value = source
                destination.__enter__.return_value = destination
                source.backup.side_effect = RuntimeError("online backup failed")
                with patch("app.realtime.sqlite3.connect", side_effect=[source, destination]):
                    with self.assertRaisesRegex(RuntimeError, "online backup failed"):
                        _backup_sqlite_database(test_engine, backup_path=backup_path)
                self.assertFalse(backup_path.exists())
            finally:
                test_engine.dispose()

    def test_backup_integrity_failure_removes_unverified_copy(self):
        class BadIntegrity:
            def __enter__(self):
                return self
            def __exit__(self, *args):
                return False
            def execute(self, statement):
                return self
            def fetchone(self):
                return ("corrupt",)

        with tempfile.TemporaryDirectory() as temp_dir:
            database_path = Path(temp_dir) / "family.db"
            test_engine = create_engine(f"sqlite:///{database_path}")
            try:
                models.Base.metadata.create_all(bind=test_engine)
                original_connect = sqlite3.connect
                calls = 0

                def connect_with_bad_verification(*args, **kwargs):
                    nonlocal calls
                    calls += 1
                    if calls == 3:
                        return BadIntegrity()
                    return original_connect(*args, **kwargs)

                with patch("app.realtime.sqlite3.connect", side_effect=connect_with_bad_verification):
                    with self.assertRaisesRegex(RuntimeError, "integrity check failed"):
                        _backup_sqlite_database(test_engine)
                backup_dir = database_path.parent / "backups"
                self.assertEqual(list(backup_dir.glob("*.sqlite3")), [])
            finally:
                test_engine.dispose()

    def test_daily_backup_returns_none_if_backup_creation_declines(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            database_path = Path(temp_dir) / "family.db"
            test_engine = create_engine(f"sqlite:///{database_path}")
            try:
                models.Base.metadata.create_all(bind=test_engine)
                with patch("app.realtime._backup_sqlite_database", return_value=None):
                    self.assertIsNone(create_daily_database_backup(test_engine))
            finally:
                test_engine.dispose()

    def test_retention_pruning_failure_keeps_verified_backup(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            database_path = Path(temp_dir) / "family.db"
            test_engine = create_engine(f"sqlite:///{database_path}")
            try:
                models.Base.metadata.create_all(bind=test_engine)
                backup_dir = database_path.parent / "backups"
                backup_dir.mkdir()
                old_backup = backup_dir / "family-old.sqlite3"
                old_backup.write_bytes(b"old")
                original_unlink = Path.unlink

                def refuse_old_backup(path, *args, **kwargs):
                    if path == old_backup:
                        raise OSError("old backup is locked")
                    return original_unlink(path, *args, **kwargs)

                with patch("app.realtime.Path.unlink", new=refuse_old_backup):
                    verified = create_daily_database_backup(test_engine, retention=1)

                self.assertTrue(verified.is_file())
                self.assertTrue(old_backup.is_file())
                with sqlite3.connect(str(verified)) as backup:
                    self.assertEqual(backup.execute("PRAGMA integrity_check").fetchone()[0], "ok")
            finally:
                test_engine.dispose()

    def test_restore_rejects_missing_backup_and_bad_integrity_result(self):
        class BadIntegrity:
            def __enter__(self):
                return self
            def __exit__(self, *args):
                return False
            def execute(self, statement):
                return self
            def fetchone(self):
                return ("corrupt",)

        with tempfile.TemporaryDirectory() as temp_dir:
            missing = Path(temp_dir) / "missing.sqlite3"
            destination = Path(temp_dir) / "restored" / "missing.sqlite3"
            with self.assertRaises(FileNotFoundError):
                restore_database_backup(missing, destination)

            source = Path(temp_dir) / "bad-integrity.sqlite3"
            source.write_bytes(b"placeholder")
            with patch("app.realtime.sqlite3.connect", return_value=BadIntegrity()):
                with self.assertRaisesRegex(RuntimeError, "Source backup integrity check failed"):
                    restore_database_backup(source, destination)
            self.assertFalse(destination.exists())

    def test_car_log_car_id_migrates_and_legacy_logs_are_attached_without_loss(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            database_path = Path(temp_dir) / "car-log-migration.db"
            test_engine = create_engine(f"sqlite:///{database_path}")
            try:
                models.Base.metadata.create_all(bind=test_engine)
                with test_engine.begin() as conn:
                    # Recreate the legacy schema where car logs belong only to a family.
                    conn.exec_driver_sql("DROP TABLE car_logs")
                    conn.exec_driver_sql(
                        "CREATE TABLE car_logs ("
                        "id INTEGER PRIMARY KEY, family_id INTEGER, log_type VARCHAR, "
                        "title VARCHAR, liters FLOAT DEFAULT 0.0, price_per_liter FLOAT DEFAULT 0.0, "
                        "amount FLOAT DEFAULT 0.0, mileage_at INTEGER DEFAULT 0, created_at DATETIME, "
                        "FOREIGN KEY(family_id) REFERENCES families(id))"
                    )
                    conn.exec_driver_sql(
                        "INSERT INTO families (name, invite_code) VALUES ('Car migration', 'car-migration')"
                    )
                    family_id = conn.exec_driver_sql(
                        "SELECT id FROM families WHERE invite_code = 'car-migration'"
                    ).scalar_one()
                    conn.exec_driver_sql(
                        "INSERT INTO car_profiles (family_id, car_name, current_mileage) "
                        "VALUES (?, 'Primary car', 42000)",
                        (family_id,),
                    )
                    conn.exec_driver_sql(
                        "INSERT INTO car_logs (family_id, log_type, title, mileage_at) "
                        "VALUES (?, 'fuel', 'Legacy refueling', 41900)",
                        (family_id,),
                    )

                run_auto_migrations(target_engine=test_engine, create_backup=False)
                columns = {column["name"] for column in inspect(test_engine).get_columns("car_logs")}
                self.assertIn("car_id", columns)
                indexes = {item["name"] for item in inspect(test_engine).get_indexes("car_logs")}
                self.assertIn("ix_car_logs_car_created", indexes)
                with test_engine.connect() as conn:
                    row = conn.exec_driver_sql(
                        "SELECT car_logs.title, car_logs.mileage_at, car_profiles.car_name "
                        "FROM car_logs JOIN car_profiles ON car_profiles.id = car_logs.car_id"
                    ).one()
                    self.assertEqual(row, ("Legacy refueling", 41900, "Primary car"))

                # A second migration run is safe and does not change the association.
                run_auto_migrations(target_engine=test_engine, create_backup=False)
                with test_engine.connect() as conn:
                    self.assertEqual(
                        conn.exec_driver_sql("SELECT COUNT(*) FROM car_logs").scalar_one(),
                        1,
                    )
                    self.assertEqual(
                        conn.exec_driver_sql("SELECT car_id FROM car_logs").scalar_one(),
                        conn.exec_driver_sql("SELECT id FROM car_profiles").scalar_one(),
                    )
            finally:
                test_engine.dispose()

if __name__ == "__main__":
    unittest.main()
