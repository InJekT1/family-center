import sqlite3
import tempfile
import unittest
from pathlib import Path

from sqlalchemy import create_engine, inspect
from sqlalchemy.orm import sessionmaker

from app import models
from app.realtime import create_daily_database_backup, restore_database_backup, run_auto_migrations


def run_backup(target_engine):
    return create_daily_database_backup(target_engine, retention=2)


class DatabaseMigrationSafetyTests(unittest.TestCase):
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


if __name__ == "__main__":
    unittest.main()
