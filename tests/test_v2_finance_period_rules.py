"""Edge-case tests for salary-cycle date rules (pure, deterministic cases)."""
import unittest
from datetime import date, timedelta

from app.v2.modules.finance.period_rules import month_day, period_bounds


class FinancePeriodRuleEdgeTests(unittest.TestCase):
    def test_leap_year_clamps_day_31_to_february_29(self):
        self.assertEqual(month_day(2028, 2, 31), date(2028, 2, 29))

    def test_non_leap_year_clamps_day_31_to_february_28(self):
        self.assertEqual(month_day(2027, 2, 31), date(2027, 2, 28))

    def test_cycle_boundary_day_belongs_to_ending_period(self):
        self.assertEqual(
            period_bounds(date(2026, 12, 31), 31),
            (date(2026, 12, 1), date(2026, 12, 31)),
        )

    def test_day_after_boundary_belongs_to_next_cycle(self):
        self.assertEqual(
            period_bounds(date(2027, 1, 1), 31),
            (date(2027, 1, 1), date(2027, 1, 31)),
        )

    def test_january_boundary_crosses_year_correctly(self):
        self.assertEqual(
            period_bounds(date(2027, 1, 10), 10),
            (date(2026, 12, 11), date(2027, 1, 10)),
        )

    def test_close_day_one_has_contiguous_daily_period(self):
        self.assertEqual(
            period_bounds(date(2026, 5, 1), 1),
            (date(2026, 4, 2), date(2026, 5, 1)),
        )
        self.assertEqual(
            period_bounds(date(2026, 5, 2), 1),
            (date(2026, 5, 2), date(2026, 6, 1)),
        )

    def test_periods_are_contiguous_across_every_month_boundary(self):
        for close_day in range(1, 32):
            for year, month in ((2027, 2), (2028, 2), (2026, 4), (2026, 12)):
                last_day = month_day(year, month, 31).day
                for day in range(1, last_day + 1):
                    current = date(year, month, day)
                    start, end = period_bounds(current, close_day)
                    self.assertLessEqual(start, current)
                    self.assertLessEqual(current, end)
                    _, previous_end = period_bounds(start - timedelta(days=1), close_day)
                    self.assertEqual(previous_end + timedelta(days=1), start)

    def test_invalid_close_days_are_rejected(self):
        for day in (0, -1, 32, 99):
            with self.subTest(day=day):
                with self.assertRaises(ValueError):
                    period_bounds(date(2026, 5, 15), day)


if __name__ == "__main__":
    unittest.main()
