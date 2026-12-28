"""Tests for the read-only identity migration readiness audit."""
import json
import sqlite3
import tempfile
import unittest
from pathlib import Path

from scripts.identity_migration_dry_run import build_report, open_read_only


class IdentityMigrationDryRunTests(unittest.TestCase):
    def _database(self, path: Path):
        connection = sqlite3.connect(path)
        connection.executescript("""
            CREATE TABLE families (
                id INTEGER PRIMARY KEY, name TEXT, invite_code TEXT,
                budget_close_day INTEGER
            );
            CREATE TABLE users (
                id INTEGER PRIMARY KEY, username TEXT, display_name TEXT,
                hashed_password TEXT, family_id INTEGER, is_admin BOOLEAN,
                salary_day INTEGER,
                FOREIGN KEY(family_id) REFERENCES families(id)
            );
            INSERT INTO families VALUES (1, 'Private family name', 'SECRET-CODE', 9);
            INSERT INTO families VALUES (2, 'Orphan family', 'OTHER-CODE', 9);
            INSERT INTO users VALUES (10, 'OwnerUser', 'Private display name',
                '$2b$12$abcdefghijklmnopqrstuvwxyz012345678901234567890123456789', 1, 1, 15);
            INSERT INTO users VALUES (11, 'owneruser', 'Guest',
                'unstructured-private-hash-value', 1, 0, 0);
            INSERT INTO users VALUES (12, 'solo', 'Solo', '$pbkdf2-sha256$29000$c2FsdA$ZGlnaWVzdA', NULL, 0, NULL);
        """)
        connection.commit()
        connection.close()

    def test_reports_identity_blockers_without_exporting_private_values(self):
        with tempfile.TemporaryDirectory() as directory:
            database = Path(directory) / "legacy.sqlite3"
            self._database(database)
            source = open_read_only(database)
            try:
                report = build_report(source)
                with self.assertRaises(sqlite3.OperationalError):
                    source.execute("DELETE FROM users")
            finally:
                source.close()

            self.assertEqual(report["user_count"], 3)
            self.assertEqual(report["family_count"], 2)
            self.assertEqual(report["familyless_user_count"], 1)
            self.assertEqual(report["duplicate_normalized_username_groups"], 1)
            self.assertEqual(report["status"], "blocked")
            self.assertTrue(report["global_blockers"])
            serialized = json.dumps(report, ensure_ascii=False)
            for private_value in (
                "Private family name", "SECRET-CODE", "Private display name",
                "OwnerUser", "owneruser", "unstructured-private-hash-value",
            ):
                self.assertNotIn(private_value, serialized)
            self.assertFalse(report["sensitive_values_exported"])
            self.assertEqual(report["unsupported_password_hash_schemes"], {"unsupported": 1})
            self.assertFalse(report["database_mutated"])

    def test_missing_identity_tables_are_reported_as_blockers(self):
        connection = sqlite3.connect(":memory:")
        connection.execute("CREATE TABLE users (id INTEGER PRIMARY KEY)")
        report = build_report(connection)
        connection.close()
        self.assertEqual(report["status"], "blocked")
        self.assertIn("families", report["missing_tables"])

    def test_missing_optional_profile_columns_are_explicit_warnings(self):
        connection = sqlite3.connect(":memory:")
        connection.executescript("""
            CREATE TABLE families (id INTEGER PRIMARY KEY, name TEXT, invite_code TEXT);
            CREATE TABLE users (
                id INTEGER PRIMARY KEY, username TEXT, display_name TEXT,
                hashed_password TEXT, family_id INTEGER, is_admin BOOLEAN
            );
            INSERT INTO families VALUES (1, 'Family', 'CODE');
            INSERT INTO users VALUES (1, 'owner', 'Owner', '$2b$12$hash', 1, 1);
        """)
        report = build_report(connection)
        connection.close()
        self.assertIn("salary_day", report["missing_optional_columns"]["users"])
        self.assertIn("optional profile columns are absent", report["global_warnings"][0])


if __name__ == "__main__":
    unittest.main()
