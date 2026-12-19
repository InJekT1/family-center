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
            (date(2027, 2, 1), date(2027, 2, 28)),
        )

    def test_invalid_transaction_type_is_rejected(self):
        with self.assertRaises(ValueError):
            FinanceTransactionCreate(entry_type="transfer", category="X", amount=10)

    def test_salary_contribution_must_be_shared_income(self):
        with self.assertRaises(ValueError):
            FinanceTransactionCreate(entry_type="expense", category="X", amount=10,
                                     is_salary_contribution=True)

    def test_duplicate_income_date_for_member_is_rejected(self):
        with self.assertRaises(ValueError):
            FinanceCycleUpdate(income_dates=[{"user_id": 1, "day_of_month": 10},
                                               {"user_id": 1, "day_of_month": 10}])


if __name__ == "__main__":
    unittest.main()
