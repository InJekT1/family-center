"""Tests for the privacy-conscious, read-only legacy inventory."""
import sqlite3
import tempfile
import unittest
from pathlib import Path
from scripts.legacy_domain_inventory import build_report, open_read_only

class LegacyDomainInventoryTests(unittest.TestCase):
    def test_reports_schema_counts_and_orphans_without_exporting_values(self):
        with tempfile.TemporaryDirectory() as directory:
            database = Path(directory) / "legacy.sqlite3"
            connection = sqlite3.connect(database)
            connection.executescript("""
                PRAGMA foreign_keys = OFF;
                CREATE TABLE families (id INTEGER PRIMARY KEY, name TEXT NOT NULL);
                CREATE TABLE users (
                    id INTEGER PRIMARY KEY,
                    family_id INTEGER REFERENCES families(id),
                    username TEXT NOT NULL
                );
                INSERT INTO families VALUES (1, 'Private family name');
                INSERT INTO users VALUES (1, 1, 'private-user');
                INSERT INTO users VALUES (2, 99, 'orphan-user');
            """)
            connection.commit()
            connection.close()
            source = open_read_only(database)
            try:
                report = build_report(source)
                with self.assertRaises(sqlite3.OperationalError):
                    source.execute("DELETE FROM users")
            finally:
                source.close()
            self.assertEqual(report["table_count"], 2)
            self.assertEqual(report["total_rows"], 3)
            self.assertEqual(report["foreign_key_orphan_count"], 1)
            users = next(item for item in report["tables"] if item["name"] == "users")
            self.assertEqual(users["row_count"], 2)
            self.assertEqual(users["foreign_keys"][0]["orphan_count"], 1)
            serialized = str(report)
            self.assertNotIn("Private family name", serialized)
            self.assertNotIn("private-user", serialized)
            self.assertFalse(report["data_values_exported"])
            self.assertFalse(report["database_mutated"])

if __name__ == "__main__":
    unittest.main()
