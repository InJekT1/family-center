import sqlite3
import tempfile
import unittest
from datetime import datetime
from pathlib import Path

from sqlalchemy import Boolean, Column, DateTime, Float, Integer, MetaData, String, Table, create_engine, insert, select

from scripts.finance_migration_runner import create_sqlite_snapshot, run_rehearsal


def create_legacy_source(path: Path) -> None:
    engine = create_engine(f"sqlite:///{path.as_posix()}")
    metadata = MetaData()
    families = Table("families", metadata,
        Column("id", Integer, primary_key=True), Column("name", String(160)),
        Column("budget_close_day", Integer))
    users = Table("users", metadata,
        Column("id", Integer, primary_key=True), Column("family_id", Integer),
        Column("salary_day", Integer))
    categories = Table("categories", metadata,
        Column("id", Integer, primary_key=True), Column("family_id", Integer),
        Column("t_type", String(20)), Column("name", String(80)))
    transactions = Table("transactions", metadata,
        Column("id", Integer, primary_key=True), Column("family_id", Integer),
        Column("user_id", Integer), Column("type", String(20)),
        Column("category", String(80)), Column("amount", Float), Column("comment", String(500)),
        Column("is_personal", Boolean), Column("is_salary_contribution", Boolean),
        Column("is_archived", Boolean), Column("created_at", DateTime),
        Column("period_label", String(32)))
    piggy_banks = Table("piggy_banks", metadata,
        Column("id", Integer, primary_key=True), Column("family_id", Integer),
        Column("owner_id", Integer), Column("name", String(100)),
        Column("current_amount", Float), Column("target_amount", Float),
        Column("is_shared", Boolean), Column("sub_tag", String(80)),
        Column("is_main", Boolean), Column("months_to_goal", Integer),
        Column("allocation_percent", Float), Column("is_manual_percent", Boolean),
        Column("allowed_users", String(200)))
    mandatory = Table("mandatory_payments", metadata,
        Column("id", Integer, primary_key=True), Column("family_id", Integer),
        Column("owner_id", Integer), Column("title", String(120)),
        Column("default_amount", Float), Column("due_day", Integer),
        Column("remember_amount", Boolean), Column("is_shared", Boolean),
        Column("is_paid_this_month", Boolean))
    metadata.create_all(engine)
    with engine.begin() as connection:
        connection.execute(insert(families).values(id=1, name="Synthetic family", budget_close_day=9))
        connection.execute(insert(users).values(id=10, family_id=1, salary_day=25))
        connection.execute(insert(categories).values(id=2, family_id=1, t_type="expense", name="Food"))
        connection.execute(insert(transactions).values(
            id=3, family_id=1, user_id=10, type="expense", category="Food",
            amount=12.5, comment="synthetic", is_personal=False,
            is_salary_contribution=False, is_archived=False,
            created_at=datetime(2026, 1, 10, 12, 34, 56), period_label="2026-01",
        ))
        connection.execute(insert(piggy_banks).values(
            id=4, family_id=1, owner_id=10, name="Reserve", current_amount=40.0,
            target_amount=100.0, is_shared=True, sub_tag=None, is_main=False,
            months_to_goal=1, allocation_percent=0, is_manual_percent=False, allowed_users="",
        ))
        connection.execute(insert(mandatory).values(
            id=5, family_id=1, owner_id=10, title="Rent", default_amount=1000.0,
            due_day=10, remember_amount=False, is_shared=True, is_paid_this_month=False,
        ))
    engine.dispose()


class FinanceMigrationRunnerTests(unittest.TestCase):
    def test_snapshot_is_consistent_and_source_is_read_only(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source, snapshot = root / "source.sqlite3", root / "snapshot.sqlite3"
            connection = sqlite3.connect(source)
            connection.execute("CREATE TABLE sample (value TEXT)")
            connection.execute("INSERT INTO sample VALUES ('unchanged')")
            connection.commit()
            connection.close()
            create_sqlite_snapshot(source, snapshot)
            copied = sqlite3.connect(snapshot)
            self.assertEqual(copied.execute("PRAGMA integrity_check").fetchone()[0], "ok")
            self.assertEqual(copied.execute("SELECT value FROM sample").fetchone()[0], "unchanged")
            copied.close()
            original = sqlite3.connect(source)
            self.assertEqual(original.execute("SELECT value FROM sample").fetchone()[0], "unchanged")
            original.close()

    def test_runner_requires_explicit_staging_write_confirmation(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "source.sqlite3"
            create_legacy_source(source)
            work = root / "rehearsal"
            with self.assertRaisesRegex(PermissionError, "confirm-staging-write"):
                run_rehearsal(source, work, confirm_staging_write=False)
            self.assertFalse(work.exists())

    def test_full_rehearsal_uses_private_snapshot_and_audits_staging(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "legacy.sqlite3"
            work = root / "rehearsal"
            create_legacy_source(source)
            result = run_rehearsal(source, work, confirm_staging_write=True)
            self.assertEqual(result["status"], "complete", result.get("audit", {}).get("issues"))
            self.assertFalse(result["source_database_mutated"])
            self.assertFalse(result["production_database_mutated"])
            self.assertTrue(result["snapshot_integrity_checked"])
            self.assertEqual(result["audit"]["provenance"]["status"], "complete")
            self.assertEqual(result["audit"]["families"][0]["counts"]["transactions"]["actual"], 1)
            self.assertTrue((work / "legacy-snapshot.sqlite3").is_file())
            self.assertTrue((work / "v2-staging.sqlite3").is_file())
            self.assertTrue((work / "rehearsal-summary.json").is_file())


if __name__ == "__main__":
    unittest.main()
