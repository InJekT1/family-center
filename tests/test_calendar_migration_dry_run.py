import tempfile
import unittest
from pathlib import Path

from sqlalchemy import create_engine, text
from sqlalchemy.exc import OperationalError

from scripts.calendar_migration_dry_run import (
    build_read_only_engine, build_report, extract, human_summary,
)


def fixture():
    return {
        "families": [{"id": 1}],
        "users": [{"id": 10, "family_id": 1}, {"id": 11, "family_id": 1}],
        "calendar_reminders": [{
            "id": 5, "family_id": 1, "owner_id": 10, "title": "private text must not leak",
            "remind_at": "2026-01-15T10:00:00", "repeat_interval": "monthly",
            "custom_next_date": None, "is_shared": True, "allowed_users": "11",
        }],
    }


class CalendarMigrationDryRunTests(unittest.TestCase):
    def test_clean_fixture_is_ready_and_report_omits_titles(self):
        report = build_report(fixture())
        family = report["families"][0]
        self.assertEqual(family["status"], "ready")
        self.assertEqual(family["reminder_count"], 1)
        self.assertEqual(family["repeat_counts"], {"monthly": 1})
        self.assertNotIn("private text must not leak", str(report))
        self.assertFalse(report["migration_performed"])
        self.assertFalse(report["database_mutated"])

    def test_invalid_recurrence_blocks_family(self):
        data = fixture()
        data["calendar_reminders"][0]["repeat_interval"] = "every_two_weeks"
        report = build_report(data)
        self.assertEqual(report["families"][0]["status"], "blocked")
        self.assertTrue(any("unsupported recurrence" in reason
                            for reason in report["families"][0]["blocking_reasons"]))

    def test_custom_date_missing_or_not_future_blocks(self):
        data = fixture()
        row = data["calendar_reminders"][0]
        row["repeat_interval"] = "custom"
        row["custom_next_date"] = "2026-01-15T10:00:00"
        report = build_report(data)
        self.assertTrue(any("not after" in reason for reason in report["families"][0]["blocking_reasons"]))
        row["custom_next_date"] = None
        report = build_report(data)
        self.assertTrue(any("lacks a valid next date" in reason
                            for reason in report["families"][0]["blocking_reasons"]))

    def test_outsider_allow_list_blocks(self):
        data = fixture()
        data["calendar_reminders"][0]["allowed_users"] = "404"
        report = build_report(data)
        self.assertTrue(any("non-family member" in reason
                            for reason in report["families"][0]["blocking_reasons"]))

    def test_bad_owner_and_malformed_allow_list_block(self):
        data = fixture()
        row = data["calendar_reminders"][0]
        row["owner_id"] = 404
        row["allowed_users"] = "11,abc"
        report = build_report(data)
        reasons = report["families"][0]["blocking_reasons"]
        self.assertTrue(any("owner missing" in reason for reason in reasons))
        self.assertTrue(any("malformed allowed_users" in reason for reason in reasons))

    def test_private_with_allow_list_warns_for_semantic_review(self):
        data = fixture()
        row = data["calendar_reminders"][0]
        row["is_shared"] = False
        report = build_report(data)
        self.assertTrue(any("precedence needs semantic review" in warning
                            for warning in report["families"][0]["warnings"]))

    def test_orphan_reminder_is_global_exception(self):
        data = fixture()
        data["calendar_reminders"][0]["family_id"] = 404
        report = build_report(data)
        self.assertEqual(report["global_exceptions"][0]["reason"], "missing family")

    def test_read_only_extraction_rejects_writes(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "legacy.db"
            engine = create_engine(f"sqlite:///{path}")
            with engine.begin() as connection:
                connection.execute(text("CREATE TABLE families (id INTEGER PRIMARY KEY)"))
                connection.execute(text("CREATE TABLE users (id INTEGER, family_id INTEGER)"))
                connection.execute(text("CREATE TABLE calendar_reminders (id INTEGER, family_id INTEGER, owner_id INTEGER, title TEXT, remind_at TEXT, repeat_interval TEXT, custom_next_date TEXT, is_shared BOOLEAN, allowed_users TEXT)"))
                connection.execute(text("INSERT INTO families VALUES (1)"))
                connection.execute(text("INSERT INTO users VALUES (10, 1)"))
                connection.execute(text("INSERT INTO calendar_reminders VALUES (5, 1, 10, 'title', '2026-01-01', 'once', NULL, 1, '')"))
            engine.dispose()
            readonly = build_read_only_engine(path)
            try:
                self.assertEqual(extract(readonly)["families"][0]["status"], "ready")
                with self.assertRaises(OperationalError):
                    with readonly.begin() as connection:
                        connection.execute(text("INSERT INTO families VALUES (2)"))
            finally:
                readonly.dispose()

    def test_human_summary_marks_read_only(self):
        self.assertIn("READ ONLY", human_summary(build_report(fixture())))


if __name__ == "__main__":
    unittest.main()
