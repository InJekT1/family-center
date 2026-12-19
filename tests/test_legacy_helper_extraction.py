import unittest
from datetime import date, datetime, timedelta
from unittest.mock import Mock

from app.legacy_helpers import (
    check_password_errors, format_date_ru, format_expiry_ru,
    is_safe_push_endpoint, safe_external_url,
)
from app.legacy_periods import _month_day, _period_dates, get_next_period_label
from app.legacy_request_context import MODULE_PERMISSION_RULES, resolve_current_user
from app.main import (
    check_password_errors as main_password_check,
    format_date_ru as main_date_format,
    make_session_cookie,
    read_session_cookie,
)


class ExtractedLegacyHelperTests(unittest.TestCase):
    def test_password_policy_and_compatibility_exports(self):
        self.assertEqual(check_password_errors("StrongPass1!"), "")
        self.assertTrue(check_password_errors("weak"))
        self.assertEqual(main_password_check("StrongPass1!"), "")

    def test_date_and_expiry_formatting(self):
        self.assertEqual(format_date_ru(date(2026, 12, 19)), "19.12.2026")
        self.assertEqual(main_date_format("2026-01-02"), "02.01.2026")
        self.assertEqual(format_expiry_ru("2027-03"), "март 2027")

    def test_external_url_and_push_endpoint_validation(self):
        self.assertEqual(safe_external_url("https://example.com/path"), "https://example.com/path")
        self.assertEqual(safe_external_url("javascript:alert(1)"), "")
        self.assertTrue(is_safe_push_endpoint("https://push.example.com/endpoint"))
        self.assertFalse(is_safe_push_endpoint("http://push.example.com/endpoint"))
        self.assertFalse(is_safe_push_endpoint("https://localhost/endpoint"))

    def test_budget_period_helpers(self):
        self.assertEqual(_month_day(2028, 2, 31), date(2028, 2, 29))
        self.assertEqual(
            _period_dates("10.11.2026 – 09.12.2026"),
            (date(2026, 11, 10), date(2026, 12, 9)),
        )
        self.assertEqual(
            get_next_period_label("10.11.2026 – 09.12.2026", 9),
            "10.12.2026 – 09.01.2027",
        )

    def test_current_user_resolution_preserves_last_seen_behavior(self):
        now = datetime(2026, 12, 19, 12, 0, 0)
        user = Mock(last_seen=now - timedelta(minutes=5))
        query = Mock()
        query.filter.return_value.first.return_value = user
        db = Mock()
        db.query.return_value = query
        request = Mock()
        request.cookies.get.return_value = "456"

        resolved = resolve_current_user(
            request, db, Mock(id=Mock()), lambda value: int(value), lambda: now
        )

        self.assertIs(resolved, user)
        self.assertEqual(user.last_seen, now)
        db.commit.assert_called_once()

    def test_current_user_resolution_rejects_missing_cookie(self):
        request = Mock()
        request.cookies.get.return_value = None
        db = Mock()

        resolved = resolve_current_user(request, db, Mock(), lambda value: None, datetime.now)

        self.assertIsNone(resolved)
        db.query.assert_not_called()

    def test_module_permission_rules_cover_legacy_domains(self):
        rules = {flag for _prefixes, flag in MODULE_PERMISSION_RULES}
        self.assertTrue({"show_budget", "show_shopping", "show_recipes",
                         "show_health", "show_chat", "show_english"} <= rules)

    def test_legacy_signed_cookie_exports_remain_available(self):
        cookie = make_session_cookie(456)
        self.assertEqual(read_session_cookie(cookie), 456)


if __name__ == "__main__":
    unittest.main()
