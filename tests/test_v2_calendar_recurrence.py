import unittest
from datetime import datetime

from app.v2.modules.calendar.recurrence import add_months, next_occurrence


class CalendarRecurrenceTests(unittest.TestCase):
    def test_monthly_repeat_clamps_month_end(self):
        self.assertEqual(add_months(datetime(2026, 1, 31, 9), 1), datetime(2026, 2, 28, 9))

    def test_leap_year_month_end(self):
        self.assertEqual(add_months(datetime(2024, 1, 31, 9), 1), datetime(2024, 2, 29, 9))

    def test_three_and_six_month_intervals(self):
        start = datetime(2026, 1, 31, 10)
        self.assertEqual(next_occurrence(start, "3months"), datetime(2026, 4, 30, 10))
        self.assertEqual(next_occurrence(start, "6months"), datetime(2026, 7, 31, 10))

    def test_yearly_leap_day_clamps_to_february_28(self):
        self.assertEqual(add_months(datetime(2024, 2, 29, 8), 12), datetime(2025, 2, 28, 8))

    def test_once_has_no_next_occurrence(self):
        self.assertIsNone(next_occurrence(datetime(2026, 1, 1), "once"))


if __name__ == "__main__":
    unittest.main()
