import unittest
from unittest.mock import Mock

from app.legacy_family_calendar_routes import (
    register_legacy_family_calendar_routes, shift_reminder_date,
)


class LegacyFamilyCalendarRouteTests(unittest.TestCase):
    def test_reminder_date_shifts_and_validates_inputs(self):
        self.assertEqual(shift_reminder_date("2026-12-31T09:00", "daily"), "2027-01-01T09:00")
        self.assertEqual(shift_reminder_date("2026-12-31T09:00", "weekly"), "2027-01-07T09:00")
        self.assertEqual(shift_reminder_date("2026-12-31T09:00", "monthly"), "2027-01-28T09:00")
        self.assertEqual(shift_reminder_date("bad", "daily"), "")
        self.assertEqual(shift_reminder_date("2026-12-31T09:00", "custom", "2027-02-01T10:30"), "2027-02-01T10:30")
        self.assertEqual(shift_reminder_date("2026-12-31T09:00", "unknown"), "")

    def test_registers_birthday_and_calendar_endpoints(self):
        routes = {}
        class App:
            def post(self, path):
                def register(handler):
                    routes[path] = handler
                    return handler
                return register
        class Database:
            @staticmethod
            def get_db():
                return None
        def dependency(value=None):
            return value
        exports = register_legacy_family_calendar_routes(
            App(), Database(), Mock(), Mock, Mock, dependency, dependency,
            Mock, Mock,
        )
        expected = {
            "/bday/add", "/bday/edit/{bday_id}", "/bday/delete/{bday_id}",
            "/bday/update_gifts/{bday_id}", "/cal/add", "/cal/edit/{rem_id}",
            "/cal/delete/{rem_id}", "/cal/done/{rem_id}",
        }
        self.assertEqual(set(routes), expected)
        self.assertIn("shift_reminder_date", exports)
        self.assertIs(exports["done_calendar_reminder"], routes["/cal/done/{rem_id}"])


if __name__ == "__main__":
    unittest.main()
