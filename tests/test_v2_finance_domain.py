import unittest
from datetime import date

from app.v2.modules.finance.schemas import (FinanceTransactionCreate, FinanceCycleUpdate, FinanceAccountAdjust, FinanceAccountCreate, FinanceMandatoryCreate)
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.v2.core.database import Base
from app.v2.modules.family.models import Family
from app.v2.modules.identity.models import User
from app.v2.modules.finance.models import FinanceIncomeSchedule, FinanceCycleSettings
from app.v2.modules.finance.service import period_bounds, configured_close_day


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

    def test_multiple_income_dates_for_one_member_are_supported(self):
        payload = FinanceCycleUpdate(income_dates=[
            {"user_id": 1, "day_of_month": 10, "title": "Основная зарплата"},
            {"user_id": 1, "day_of_month": 15, "title": "Доплата"},
            {"user_id": 1, "day_of_month": 25, "title": "Премия"},
            {"user_id": 2, "day_of_month": 5, "title": "Зарплата супруги"},
        ])
        self.assertEqual(len(payload.income_dates), 4)

    def test_cycle_close_day_is_configured_independently_of_income_schedule(self):
        engine = create_engine("sqlite:///:memory:")
        Family.__table__.create(engine)
        User.__table__.create(engine)
        FinanceIncomeSchedule.__table__.create(engine)
        FinanceCycleSettings.__table__.create(engine)
        with Session(engine) as db:
            db.add(Family(id=1, name="Test", invite_code="test-family"))
            db.flush()
            db.add_all([
                User(id=1, username="one", display_name="One", hashed_password="x", family_id=1),
                User(id=2, username="two", display_name="Two", hashed_password="x", family_id=1),
            ])
            db.flush()
            db.add_all([
                FinanceIncomeSchedule(family_id=1, user_id=1, day_of_month=10, title="Salary"),
                FinanceIncomeSchedule(family_id=1, user_id=1, day_of_month=25, title="Bonus"),
                FinanceIncomeSchedule(family_id=1, user_id=2, day_of_month=5, title="Salary"),
                FinanceCycleSettings(family_id=1, workspace_owner_id=None, close_day=25, cycle_mode="salary_overlap"),
            ])
            db.commit()
            self.assertEqual(configured_close_day(db, 1), 25)
        engine.dispose()

    def test_finance_money_values_must_have_at_most_two_decimal_places(self):
        with self.assertRaises(ValueError):
            FinanceTransactionCreate(entry_type="expense", category="Food", amount=0.001)
        with self.assertRaises(ValueError):
            FinanceAccountAdjust(action="add", amount=10.001)
        with self.assertRaises(ValueError):
            FinanceAccountCreate(name="Reserve", target_amount=100.005)
        with self.assertRaises(ValueError):
            FinanceMandatoryCreate(title="Rent", expected_amount=0.009)

    def test_finance_money_values_accept_whole_and_kopeck_amounts(self):
        self.assertEqual(
            FinanceTransactionCreate(entry_type="expense", category="Food", amount=10).amount,
            10,
        )
        self.assertEqual(
            FinanceAccountAdjust(action="add", amount=10.25).amount,
            10.25,
        )
        self.assertEqual(
            FinanceAccountCreate(name="Reserve", target_amount=100.5).target_amount,
            100.5,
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
