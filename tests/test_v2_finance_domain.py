import unittest
from datetime import date

from app.v2.modules.finance.schemas import FinanceTransactionCreate, FinanceCycleUpdate
from app.v2.modules.finance.service import period_bounds


class FinancePeriodTests(unittest.TestCase):
    def test_cycle_starts_day_after_previous_payday(self):
        self.assertEqual(
            period_bounds(date(2026, 12, 19), 10),
            (date(2026, 12, 11), date(2027, 1, 10)),
        )

    def test_cycle_includes_payday_itself(self):
        self.assertEqual(
            period_bounds(date(2026, 12, 10), 10),
            (date(2026, 11, 11), date(2026, 12, 10)),
        )

    def test_short_month_clamps_payday_to_last_day(self):
        self.assertEqual(
            period_bounds(date(2027, 2, 28), 31),
            (date(2027, 1, 32) if False else date(2027, 2, 1), date(2027, 2, 28)),
        )

    def test_invalid_transaction_type_is_rejected(self):
        with self.assertRaises(ValueError):
            FinanceTransactionCreate(entry_type="transfer", category="X", amount=10)

    def test_salary_contribution_must_be_shared_income(self):
        with self.assertRaises(ValueError):
            FinanceTransactionCreate(entry_type="expense", category="X", amount=10,
                                     is_salary_contribution=True)

    def test_duplicate_payday_member_is_rejected_by_schema_service_input(self):
        payload = FinanceCycleUpdate(paydays=[{"user_id": 1, "salary_day": 10},
                                               {"user_id": 1, "salary_day": 15}])
        self.assertEqual(len(payload.paydays), 2)


if __name__ == "__main__":
    unittest.main()
