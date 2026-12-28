import unittest

from sqlalchemy import text

from app.v2.modules.finance.models import FinanceAccount, FinanceAccountEntry, FinanceTransaction, FinanceLegacyPeriodSnapshot
from scripts.finance_migration_audit import audit_materialized_finance
from scripts.finance_migration_dry_run import build_report
from scripts.finance_migration_materializer import materialize_finance_report
from tests.test_finance_migration_materializer import source_fixture, staging_engine


class FinanceMigrationAuditTests(unittest.TestCase):
    def setUp(self):
        self.engine = staging_engine()
        self.report = build_report(source_fixture())
        materialize_finance_report(self.engine, self.report)

    def tearDown(self):
        self.engine.dispose()

    def test_audit_confirms_counts_totals_periods_accounts_and_provenance(self):
        result = audit_materialized_finance(self.engine, self.report)
        self.assertEqual(result["status"], "complete", result["issues"])
        self.assertEqual(result["provenance"]["status"], "complete")
        family = result["families"][0]
        self.assertEqual(family["counts"]["transactions"], {"expected": 1, "actual": 1})
        self.assertEqual(family["counts"]["period_close_snapshots"], {"expected": 1, "actual": 1})
        self.assertEqual(family["legacy_period_snapshots_preserved"], 1)
        self.assertEqual(family["transaction_totals"]["expense"]["amount_sum"], 12.5)
        self.assertEqual(family["period_count"], 1)
        self.assertEqual(family["account_balances"][0]["expected"], 40.0)
        self.assertEqual(family["account_balances"][0]["actual"], 40.0)
        self.assertEqual(family["opening_ledger_entries"], {"expected": 1, "actual": 1})
        with self.engine.connect() as connection:
            entry = connection.execute(FinanceAccountEntry.__table__.select()).mappings().one()
            self.assertIsNotNone(entry["created_at"])
        self.assertFalse(result["database_mutated"])
        with self.engine.connect() as connection:
            tx = connection.execute(FinanceTransaction.__table__.select()).mappings().one()
            self.assertEqual(tx["author_name"], "Legacy Author")
            self.assertTrue(tx["is_archived"])
            snapshot = connection.execute(FinanceLegacyPeriodSnapshot.__table__.select()).mappings().one()
            self.assertIn("food_fund_spent", snapshot["snapshot_json"])

    def test_audit_detects_changed_transaction_amount_and_account_balance(self):
        with self.engine.begin() as connection:
            connection.execute(FinanceTransaction.__table__.update().values(amount=99.0))
            connection.execute(FinanceAccount.__table__.update().values(balance=1.0))
            connection.execute(FinanceAccountEntry.__table__.update().values(amount=2.0))
        result = audit_materialized_finance(self.engine, self.report)
        self.assertEqual(result["status"], "blocked")
        self.assertTrue(any("transaction amount mismatch" in item for item in result["issues"]))
        self.assertTrue(any("account balance mismatch" in item for item in result["issues"]))
        self.assertTrue(any("opening ledger entry missing, changed or duplicated" in item for item in result["issues"]))

    def test_audit_rejects_non_staging_database(self):
        with self.engine.begin() as connection:
            connection.execute(text("UPDATE migration_rehearsal_guard SET environment='production'"))
        with self.assertRaisesRegex(RuntimeError, "not explicitly marked"):
            audit_materialized_finance(self.engine, self.report)


if __name__ == "__main__":
    unittest.main()
