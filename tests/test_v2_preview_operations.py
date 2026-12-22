import os
from pathlib import Path
import sqlite3
import tempfile
import unittest

from scripts.v2_preview_preflight import validate_environment
from scripts.v2_sqlite_backup import backup, integrity_check, restore


class V2PreviewPreflightTests(unittest.TestCase):
    def valid_environment(self, data_dir: Path) -> dict[str, str]:
        return {
            "FC_ENV": "staging",
            "FC_SESSION_SECRET": "preview-secret-that-is-long-enough-32-bytes",
            "FC_COOKIE_SECURE": "1",
            "FC_DATABASE_URL": "sqlite:////data/family-center-v2-preview.db",
            "FC_PREVIEW_DATA_DIR": str(data_dir),
        }

    def test_accepts_isolated_staging_configuration(self):
        with tempfile.TemporaryDirectory() as directory:
            self.assertEqual(validate_environment(self.valid_environment(Path(directory))), [])

    def test_rejects_production_or_local_database_configuration(self):
        with tempfile.TemporaryDirectory() as directory:
            env = self.valid_environment(Path(directory))
            env["FC_ENV"] = "production"
            env["FC_DATABASE_URL"] = "sqlite:///./family-center-v2.db"
            errors = validate_environment(env)
            self.assertTrue(any("FC_ENV" in error for error in errors))
            self.assertTrue(any("FC_DATABASE_URL" in error for error in errors))

    def test_rejects_weak_secret_and_insecure_cookie(self):
        with tempfile.TemporaryDirectory() as directory:
            env = self.valid_environment(Path(directory))
            env["FC_SESSION_SECRET"] = "weak"
            env["FC_COOKIE_SECURE"] = "0"
            errors = validate_environment(env)
            self.assertTrue(any("FC_SESSION_SECRET" in error for error in errors))
            self.assertTrue(any("FC_COOKIE_SECURE" in error for error in errors))


class V2SqliteBackupTests(unittest.TestCase):
    def test_backup_verify_and_restore_preserve_data(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source, backup_path, restored = root / "source.db", root / "backup.db", root / "restored.db"
            with sqlite3.connect(source) as db:
                db.execute("CREATE TABLE sample (id INTEGER PRIMARY KEY, value TEXT NOT NULL)")
                db.execute("INSERT INTO sample(value) VALUES ('preview-only')")
            backup(source, backup_path)
            integrity_check(backup_path)
            restore(backup_path, restored)
            with sqlite3.connect(restored) as db:
                self.assertEqual(db.execute("SELECT value FROM sample").fetchone()[0], "preview-only")

    def test_backup_and_restore_never_overwrite_existing_files(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source, target = root / "source.db", root / "target.db"
            with sqlite3.connect(source) as db:
                db.execute("CREATE TABLE sample (id INTEGER)")
            target.write_bytes(b"keep")
            with self.assertRaises(FileExistsError):
                backup(source, target)
            with self.assertRaises(FileExistsError):
                restore(source, target)
            self.assertEqual(target.read_bytes(), b"keep")


if __name__ == "__main__":
    unittest.main()
