import unittest

from sqlalchemy import MetaData, Table, create_engine, event, insert, select, text

from app.v2.core.database import Base
from app.v2.modules.family.models import Family
from app.v2.modules.identity.models import User
from app.v2.modules.finance.models import (
    FinanceCategory, FinancePeriod, FinanceTransaction, FinanceAccount,
    FinanceMandatoryPayment, FinanceAccountEntry, FinanceAccountTransfer,
    FinanceMandatoryPaymentRun, FinanceIncomeSchedule, LegacyRecordMap,
    FinanceLegacyPeriodSnapshot,
)
from scripts.finance_migration_dry_run import build_report
from scripts.finance_migration_materializer import materialize_finance_report


def source_fixture():
    return {
        "families": [{"id": 1, "name": "Synthetic staging family", "budget_close_day": 9}],
        "users": [
            {"id": 10, "family_id": 1, "salary_day": 25},
            {"id": 11, "family_id": 1, "salary_day": None},
        ],
        "categories": [{"id": 2, "family_id": 1, "t_type": "expense", "name": "Food"}],
        "transactions": [{
            "id": 3, "family_id": 1, "user_id": 10, "type": "expense",
            "category": "Food", "amount": 12.5, "comment": "Synthetic",
            "is_personal": False, "is_salary_contribution": False,
            "author_name": "Legacy Author", "is_archived": True,
            "created_at": "2026-01-10 12:34:56",
            "period_label": "2026-01",
        }],
        "piggy_banks": [{
            "id": 4, "family_id": 1, "owner_id": 10, "name": "Reserve",
            "current_amount": 40.0, "target_amount": 100.0, "is_shared": True,
            "sub_tag": "Emergency reserve", "is_main": True, "months_to_goal": 4,
            "allocation_percent": 12.5, "is_manual_percent": True, "allowed_users": "11",
        }],
        "mandatory_payments": [{
            "id": 5, "family_id": 1, "owner_id": 10, "title": "Rent",
            "default_amount": 1000.0, "due_day": 10, "remember_amount": False,
            "is_shared": True, "is_paid_this_month": False,
        }],
        "period_close_snapshots": [{
            "id": 8, "family_id": 1, "previous_period": "2026-01",
            "next_period": "2026-02", "snapshot_json": '{"family": {"food_fund_spent": 20}}',
            "is_active": False, "created_at": "2026-02-10 12:00:00",
        }],
    }


def staging_engine():
    engine = create_engine("sqlite://")
    @event.listens_for(engine, "connect")
    def enable_foreign_keys(dbapi_connection, _record):
        dbapi_connection.execute("PRAGMA foreign_keys=ON")
    # Importing the mapped classes above registers all finance and dependency tables.
    Base.metadata.create_all(engine)
    metadata = MetaData()
    guard = Table(
        "migration_rehearsal_guard", metadata,
        __import__("sqlalchemy").Column("id", __import__("sqlalchemy").Integer, primary_key=True),
        __import__("sqlalchemy").Column("environment", __import__("sqlalchemy").String(20), nullable=False),
    )
    metadata.create_all(engine)
    with engine.begin() as connection:
        connection.execute(insert(guard).values(id=1, environment="staging"))
        connection.execute(insert(Family.__table__).values(id=1, name="Synthetic staging family", invite_code="SYNTHETIC"))
        connection.execute(insert(User.__table__).values([
            {"id": 10, "username": "staging-user", "display_name": "Staging User",
             "hashed_password": "not-a-real-password-hash", "family_id": 1},
            {"id": 11, "username": "staging-spouse", "display_name": "Staging Spouse",
             "hashed_password": "not-a-real-password-hash", "family_id": 1},
        ]))
    return engine


class FinanceMigrationMaterializerTests(unittest.TestCase):
    def setUp(self):
        self.engine = staging_engine()
        self.report = build_report(source_fixture())

    def tearDown(self):
        self.engine.dispose()

    def test_materializes_all_supported_finance_rows_and_periods(self):
        result = materialize_finance_report(self.engine, self.report)
        self.assertEqual(result["status"], "complete")
        with self.engine.connect() as connection:
            tx = connection.execute(FinanceTransaction.__table__.select()).mappings().one()
            self.assertEqual(tx["author_name"], "Legacy Author")
            self.assertTrue(tx["is_shared"])
            self.assertTrue(tx["is_archived"])
        self.assertEqual(result["inserted_counts"], {
            "categories": 1, "transactions": 1, "piggy_banks": 1,
            "mandatory_payments": 1, "period_close_snapshots": 1,
        })
        self.assertEqual(result["new_period_count"], 1)
        # Only the member with an explicit legacy salary_day gets a salary schedule.
        self.assertEqual(result["income_schedules_created"], 1)
        self.assertEqual(result["opening_ledger_entries"], 1)
        with self.engine.connect() as connection:
            schedules = connection.execute(select(FinanceIncomeSchedule.__table__)).mappings().all()
            self.assertEqual({row["day_of_month"] for row in schedules}, {25})
            self.assertEqual({row["user_id"] for row in schedules}, {10})
        with self.engine.connect() as connection:
            tx = connection.execute(select(FinanceTransaction.__table__)).mappings().one()
            account = connection.execute(select(FinanceAccount.__table__)).mappings().one()
            entry = connection.execute(select(FinanceAccountEntry.__table__)).mappings().one()
            self.assertEqual(tx["occurred_at"].isoformat(sep=" "), "2026-01-10 12:34:56")
            self.assertEqual(account["balance"], 40.0)
            self.assertEqual(account["sub_tag"], "Emergency reserve")
            self.assertTrue(account["is_main"])
            self.assertEqual(account["months_to_goal"], 4)
            self.assertEqual(account["allocation_percent"], 12.5)
            self.assertTrue(account["is_manual_percent"])
            self.assertEqual(account["allowed_users"], "11")
            self.assertEqual(entry["balance_after"], 40.0)
            snapshot = connection.execute(select(FinanceLegacyPeriodSnapshot.__table__)).mappings().one()
            self.assertEqual(snapshot["snapshot_json"], '{"family": {"food_fund_spent": 20}}')
            self.assertFalse(snapshot["is_active"])
            self.assertEqual(connection.execute(select(LegacyRecordMap.__table__)).all().__len__(), 5)

    def test_second_run_is_idempotent(self):
        first = materialize_finance_report(self.engine, self.report)
        second = materialize_finance_report(self.engine, self.report)
        self.assertEqual(first["inserted_provenance_count"], 5)
        self.assertEqual(second["inserted_provenance_count"], 0)
        self.assertEqual(second["skipped_existing_count"], 5)
        self.assertEqual(second["new_period_count"], 0)

    def test_retry_rejects_modified_destination_content(self):
        materialize_finance_report(self.engine, self.report)
        with self.engine.begin() as connection:
            connection.execute(
                FinanceCategory.__table__.update()
                .where(FinanceCategory.__table__.c.id == 1)
                .values(name="Tampered")
            )
        with self.assertRaisesRegex(RuntimeError, "destination content mismatch"):
            materialize_finance_report(self.engine, self.report)

    def test_retry_rejects_transaction_period_drift(self):
        materialize_finance_report(self.engine, self.report)
        with self.engine.begin() as connection:
            period_id = connection.execute(select(FinancePeriod.__table__.c.id)).scalar_one()
            connection.execute(
                FinancePeriod.__table__.update()
                .where(FinancePeriod.__table__.c.id == period_id)
                .values(end_date=__import__("datetime").date(2026, 2, 8))
            )
        with self.assertRaisesRegex(RuntimeError, "period mismatch"):
            materialize_finance_report(self.engine, self.report)

    def test_retry_rejects_missing_piggy_bank_opening_ledger_entry(self):
        materialize_finance_report(self.engine, self.report)
        with self.engine.begin() as connection:
            connection.execute(
                FinanceAccountEntry.__table__.delete().where(
                    FinanceAccountEntry.__table__.c.account_id == 1
                )
            )
        with self.assertRaisesRegex(RuntimeError, "opening ledger entry missing or duplicated"):
            materialize_finance_report(self.engine, self.report)

    def test_failure_rolls_back_finance_rows_periods_ledger_and_provenance(self):
        with self.engine.begin() as connection:
            connection.execute(text("""
                CREATE TRIGGER reject_staging_transaction
                BEFORE INSERT ON finance_transactions_v2
                BEGIN SELECT RAISE(ABORT, 'simulated materializer failure'); END
            """))
        with self.assertRaises(Exception):
            materialize_finance_report(self.engine, self.report)
        with self.engine.connect() as connection:
            for table in (
                FinanceCategory.__table__, FinancePeriod.__table__,
                FinanceTransaction.__table__, FinanceAccount.__table__,
                FinanceAccountEntry.__table__, FinanceMandatoryPayment.__table__,
                FinanceLegacyPeriodSnapshot.__table__, LegacyRecordMap.__table__,
            ):
                self.assertEqual(connection.execute(select(table)).all(), [])

    def test_blocked_source_is_rejected_without_writes(self):
        self.report["families"][0]["status"] = "blocked"
        with self.assertRaisesRegex(ValueError, "blocked source families"):
            materialize_finance_report(self.engine, self.report)
        with self.engine.connect() as connection:
            self.assertEqual(connection.execute(select(FinanceCategory.__table__)).all(), [])

    def test_database_without_staging_guard_is_rejected(self):
        with self.engine.begin() as connection:
            connection.execute(text("UPDATE migration_rehearsal_guard SET environment='production'"))
        with self.assertRaisesRegex(RuntimeError, "not explicitly marked"):
            materialize_finance_report(self.engine, self.report)

    def test_existing_mapping_to_missing_destination_is_rejected(self):
        # A validly shaped but dangling mapping must never be treated as an idempotent retry.
        with self.engine.begin() as connection:
            connection.execute(insert(LegacyRecordMap.__table__).values(
                source_system="legacy_family_center", source_table="categories",
                source_id="2", family_id=1, destination_table="finance_categories_v2",
                destination_id=999, source_fingerprint=self.report["families"][0]["source_identity_manifest"][0]["source_fingerprint"],
                mapped_at=__import__("datetime").datetime.utcnow(),
            ))
        with self.assertRaisesRegex(Exception, "provenance destination is missing"):
            materialize_finance_report(self.engine, self.report)


if __name__ == "__main__":
    unittest.main()
