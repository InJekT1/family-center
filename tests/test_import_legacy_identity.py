"""Tests for explicit, transactional legacy identity import."""
import sqlite3
import tempfile
import unittest
from pathlib import Path

from scripts.import_legacy_identity import run_import


class ImportLegacyIdentityTests(unittest.TestCase):
    def _source(self, path: Path):
        db = sqlite3.connect(path)
        db.executescript("""
            CREATE TABLE families (
                id INTEGER PRIMARY KEY, name TEXT, invite_code TEXT, budget_close_day INTEGER
            );
            CREATE TABLE users (
                id INTEGER PRIMARY KEY, username TEXT, display_name TEXT,
                hashed_password TEXT, family_id INTEGER, is_admin BOOLEAN
            );
            INSERT INTO families VALUES (7, 'Family', 'family-code', 9);
            INSERT INTO users VALUES (
                41, 'FamilyOwner', 'Owner',
                '$2b$12$abcdefghijklmnopqrstuvwxyz012345678901234567890123456789', 7, 1
            );
            INSERT INTO users VALUES (
                42, 'SoloLearner', 'Solo',
                '$pbkdf2-sha256$29000$c2FsdA$ZGlnaWVzdA', NULL, 0
            );
        """)
        db.commit()
        db.close()

    def _destination(self, path: Path, *, with_data: bool = False):
        db = sqlite3.connect(path)
        db.executescript("""
            CREATE TABLE alembic_version (version_num VARCHAR(32) NOT NULL);
            INSERT INTO alembic_version VALUES ('0043_workspace_owner_scope');
            CREATE TABLE families (
                id INTEGER PRIMARY KEY, name TEXT NOT NULL, invite_code TEXT NOT NULL UNIQUE,
                current_period TEXT NOT NULL, budget_close_day INTEGER NOT NULL,
                food_fund_budget REAL NOT NULL, food_fund_spent REAL NOT NULL,
                household_fund_budget REAL NOT NULL, household_fund_spent REAL NOT NULL
            );
            CREATE TABLE users (
                id INTEGER PRIMARY KEY, username TEXT NOT NULL UNIQUE, display_name TEXT NOT NULL,
                hashed_password TEXT NOT NULL, family_id INTEGER, is_admin BOOLEAN NOT NULL,
                role TEXT NOT NULL, birth_date TEXT NOT NULL, gender TEXT NOT NULL, theme TEXT NOT NULL,
                show_budget BOOLEAN NOT NULL, show_shopping BOOLEAN NOT NULL, show_tasks BOOLEAN NOT NULL,
                show_auto BOOLEAN NOT NULL, show_english BOOLEAN NOT NULL, show_chat BOOLEAN NOT NULL,
                show_health BOOLEAN NOT NULL, show_recipes BOOLEAN NOT NULL, show_bdays BOOLEAN NOT NULL,
                show_storage BOOLEAN NOT NULL, last_seen DATETIME, push_enabled BOOLEAN NOT NULL,
                mute_until DATETIME, show_statuses BOOLEAN NOT NULL, salary_day INTEGER,
                FOREIGN KEY(family_id) REFERENCES families(id)
            );
            CREATE TABLE tasks (id INTEGER PRIMARY KEY, title TEXT);
        """)
        if with_data:
            db.execute("INSERT INTO tasks VALUES (1, 'already populated')")
        db.commit()
        db.close()

    def test_dry_run_then_explicit_import_preserves_ids_and_password_hashes(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "legacy.db"
            destination = Path(directory) / "v2.db"
            self._source(source)
            self._destination(destination)

            dry_run = run_import(source, destination)
            self.assertEqual(dry_run["status"], "ready_with_warnings")
            self.assertFalse(dry_run["import_performed"])
            self.assertTrue(dry_run["destination_empty"])
            self.assertEqual(sqlite3.connect(destination).execute("SELECT COUNT(*) FROM users").fetchone()[0], 0)

            with self.assertRaisesRegex(ValueError, "backup was verified"):
                run_import(source, destination, apply=True)
            with self.assertRaisesRegex(ValueError, "accept-warnings"):
                run_import(source, destination, apply=True, backup_verified=True)

            imported = run_import(
                source, destination, apply=True, backup_verified=True, accept_warnings=True,
            )
            self.assertEqual(imported["status"], "imported")
            self.assertEqual(imported["imported_user_count"], 2)
            self.assertEqual(imported["imported_family_count"], 1)
            self.assertTrue(imported["password_hashes_copied"])
            target = sqlite3.connect(destination)
            try:
                family = target.execute(
                    "SELECT id, name, invite_code, budget_close_day FROM families"
                ).fetchone()
                self.assertEqual(family, (7, "Family", "FAMILY-CODE", 9))
                users = target.execute(
                    "SELECT id, username, family_id, hashed_password, theme FROM users ORDER BY id"
                ).fetchall()
                self.assertEqual(users[0][0:3], (41, "familyowner", 7))
                self.assertTrue(users[0][3].startswith("$2b$"))
                self.assertEqual(users[0][4], "dark")
                self.assertEqual(users[1][0:3], (42, "sololearner", None))
                self.assertTrue(users[1][3].startswith("$pbkdf2-sha256$"))
            finally:
                target.close()

            source_db = sqlite3.connect(f"file:{source}?mode=ro", uri=True)
            try:
                with self.assertRaises(sqlite3.OperationalError):
                    source_db.execute("DELETE FROM users")
            finally:
                source_db.close()

    def test_nonempty_destination_is_blocked_without_changes(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "legacy.db"
            destination = Path(directory) / "v2.db"
            self._source(source)
            self._destination(destination, with_data=True)
            result = run_import(source, destination, apply=True, backup_verified=True, accept_warnings=True)
            self.assertEqual(result["status"], "blocked")
            self.assertFalse(result["import_performed"])
            self.assertIn("destination V2 database is not empty", result["global_blockers"])
            target = sqlite3.connect(destination)
            try:
                self.assertEqual(target.execute("SELECT COUNT(*) FROM users").fetchone()[0], 0)
                self.assertEqual(target.execute("SELECT COUNT(*) FROM tasks").fetchone()[0], 1)
            finally:
                target.close()

    def test_source_and_destination_must_be_separate_files(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "same.db"
            self._source(source)
            with self.assertRaisesRegex(ValueError, "separate database files"):
                run_import(source, source)


if __name__ == "__main__":
    unittest.main()
