import sqlite3
import tempfile
import unittest
from pathlib import Path

from scripts.v2_sqlite_backup import backup, integrity_check, restore


class V2SQLiteBackupTests(unittest.TestCase):
    def _database(self, path: Path, value: str = "source") -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        with sqlite3.connect(path) as db:
            db.execute("CREATE TABLE sample (id INTEGER PRIMARY KEY, value TEXT NOT NULL)")
            db.execute("INSERT INTO sample (value) VALUES (?)", (value,))

    def test_backup_and_restore_preserve_data_and_verify_integrity(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "family.db"
            backup_path = root / "backups" / "family-backup.db"
            restored_path = root / "restore" / "family-restored.db"
            self._database(source, "family data")

            backup(source, backup_path)
            integrity_check(backup_path)
            restore(backup_path, restored_path)
            integrity_check(restored_path)

            for candidate in (backup_path, restored_path):
                with sqlite3.connect(candidate) as db:
                    self.assertEqual(
                        db.execute("SELECT value FROM sample WHERE id = 1").fetchone()[0],
                        "family data",
                    )

    def test_backup_refuses_existing_destination_without_changing_it(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "family.db"
            destination = root / "backup.db"
            self._database(source)
            destination.write_bytes(b"keep this exact file")

            with self.assertRaises(FileExistsError):
                backup(source, destination)

            self.assertEqual(destination.read_bytes(), b"keep this exact file")

    def test_restore_refuses_existing_destination_without_changing_it(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "family.db"
            backup_path = root / "backup.db"
            destination = root / "restored.db"
            self._database(source)
            backup(source, backup_path)
            destination.write_bytes(b"do not overwrite")

            with self.assertRaises(FileExistsError):
                restore(backup_path, destination)

            self.assertEqual(destination.read_bytes(), b"do not overwrite")

    def test_concurrent_backup_calls_cannot_claim_the_same_destination(self):
        from concurrent.futures import ThreadPoolExecutor
        from threading import Barrier

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "family.db"
            destination = root / "backup.db"
            self._database(source, "concurrent-safe")
            barrier = Barrier(2)

            def attempt():
                barrier.wait(timeout=5)
                try:
                    backup(source, destination)
                    return "created"
                except FileExistsError:
                    return "refused"

            with ThreadPoolExecutor(max_workers=2) as pool:
                outcomes = list(pool.map(lambda _: attempt(), range(2)))

            self.assertCountEqual(outcomes, ["created", "refused"])
            integrity_check(destination)
            with sqlite3.connect(destination) as db:
                self.assertEqual(
                    db.execute("SELECT value FROM sample").fetchone()[0],
                    "concurrent-safe",
                )

    def test_backup_and_restore_reject_source_as_destination(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "family.db"
            self._database(source)

            with self.assertRaises(ValueError):
                backup(source, source)
            with self.assertRaises(ValueError):
                restore(source, source)

    def test_invalid_source_does_not_leave_a_backup_file(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "not-a-database.db"
            destination = root / "backup.db"
            source.write_text("not sqlite", encoding="utf-8")

            with self.assertRaises((sqlite3.DatabaseError, RuntimeError)):
                backup(source, destination)

            self.assertFalse(destination.exists())


if __name__ == "__main__":
    unittest.main()
