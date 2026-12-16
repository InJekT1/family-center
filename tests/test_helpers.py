import os
import unittest
from datetime import date
from types import SimpleNamespace

os.environ.setdefault("SESSION_SECRET", "unit-test-session-secret")
os.environ.setdefault("VOICE_UPLOAD_DIR", "/tmp/family-center-test-voice")

from app.health_ai import get_recommended_checkups  # noqa: E402
from app.main import (  # noqa: E402
    can_access_task,
    can_user_see,
    format_age_ru,
    format_money,
    make_session_cookie,
    normalize_expiry_date,
    read_session_cookie,
    shift_reminder_date,
)


class HealthRecommendationTests(unittest.TestCase):
    def test_fgds_is_not_recommended_before_age_45(self):
        member = SimpleNamespace(id=1, display_name="Test", birth_date="1981-12-15", gender="M")
        recommendations = get_recommended_checkups([member], set(), date(2026, 12, 14))
        self.assertFalse(any("fgds" in item["code"] for item in recommendations))

    def test_fgds_is_recommended_from_age_45(self):
        member = SimpleNamespace(id=1, display_name="Test", birth_date="1981-12-14", gender="M")
        recommendations = get_recommended_checkups([member], set(), date(2026, 12, 14))
        fgds = [item for item in recommendations if "fgds" in item["code"]]
        self.assertEqual(len(fgds), 1)
        self.assertIn("45", fgds[0]["title"])


class ReminderRecurrenceTests(unittest.TestCase):
    def test_monthly_reminder_restores_original_day_after_short_month(self):
        february = shift_reminder_date("2027-01-31T09:00", "monthly", anchor_day=31)
        march = shift_reminder_date(february, "monthly", anchor_day=31)
        self.assertEqual(february, "2027-02-28T09:00")
        self.assertEqual(march, "2027-03-31T09:00")

    def test_quarterly_reminder_keeps_anchor_day_across_year_boundary(self):
        next_date = shift_reminder_date("2026-11-30T12:15", "3months", anchor_day=30)
        self.assertEqual(next_date, "2027-02-28T12:15")
        following = shift_reminder_date(next_date, "3months", anchor_day=30)
        self.assertEqual(following, "2027-05-30T12:15")

    def test_yearly_february_29_reminder_recovers_in_leap_year(self):
        non_leap = shift_reminder_date("2028-02-29T08:00", "yearly", anchor_day=29)
        leap_recovery = shift_reminder_date(non_leap, "yearly", anchor_day=29)
        self.assertEqual(non_leap, "2029-02-28T08:00")
        self.assertEqual(leap_recovery, "2030-02-28T08:00")


class SessionCookieTests(unittest.TestCase):
    def test_signed_cookie_round_trip(self):
        cookie = make_session_cookie(123)
        self.assertEqual(read_session_cookie(cookie), 123)

    def test_tampered_cookie_is_rejected(self):
        cookie = make_session_cookie(123)
        self.assertIsNone(read_session_cookie(cookie[:-1] + ("0" if cookie[-1] != "0" else "1")))

    def test_legacy_and_malformed_cookies_are_rejected(self):
        for value in (None, "", "123", "abc.signature", "123.short"):
            with self.subTest(value=value):
                self.assertIsNone(read_session_cookie(value))


class PermissionHelperTests(unittest.TestCase):
    def test_owner_can_see_private_object(self):
        obj = SimpleNamespace(owner_id=7, allowed_users="", is_shared=False)
        self.assertTrue(can_user_see(obj, 7))
        self.assertFalse(can_user_see(obj, 8))

    def test_allowed_users_are_respected(self):
        obj = SimpleNamespace(owner_id=1, allowed_users="2, 3", is_shared=False)
        self.assertTrue(can_user_see(obj, 3))
        self.assertFalse(can_user_see(obj, 4))

    def test_shared_object_is_visible_without_owner(self):
        obj = SimpleNamespace(owner_id=1, allowed_users="", is_shared=True)
        self.assertTrue(can_user_see(obj, 9))

    def test_task_visibility_when_tasks_module_is_enabled(self):
        user = SimpleNamespace(id=7, show_tasks=True)
        own_task = SimpleNamespace(owner_id=7, allowed_users="", is_shared=False)
        private_other_task = SimpleNamespace(owner_id=8, allowed_users="", is_shared=False)
        self.assertTrue(can_access_task(own_task, user))
        self.assertFalse(can_access_task(private_other_task, user))

    def test_shared_or_assigned_task_when_tasks_module_is_disabled(self):
        user = SimpleNamespace(id=7, show_tasks=False)
        shared = SimpleNamespace(owner_id=8, allowed_users="", is_shared=True)
        assigned = SimpleNamespace(owner_id=8, allowed_users="7,9", is_shared=False)
        private = SimpleNamespace(owner_id=8, allowed_users="", is_shared=False)
        self.assertTrue(can_access_task(shared, user))
        self.assertTrue(can_access_task(assigned, user))
        self.assertFalse(can_access_task(private, user))


class FormattingAndExpiryTests(unittest.TestCase):
    def test_expiry_date_normalization(self):
        self.assertEqual(normalize_expiry_date("01.2027"), "2027-01")
        self.assertEqual(normalize_expiry_date("12/2026"), "2026-12")
        self.assertEqual(normalize_expiry_date("2027-03"), "2027-03")
        self.assertEqual(normalize_expiry_date("13.2027"), "")
        self.assertEqual(normalize_expiry_date("00.2027"), "")
        self.assertEqual(normalize_expiry_date(""), "")

    def test_russian_age_pluralization(self):
        self.assertEqual(format_age_ru(1), "1 год")
        self.assertEqual(format_age_ru(3), "3 года")
        self.assertEqual(format_age_ru(5), "5 лет")
        self.assertEqual(format_age_ru(12), "12 лет")
        self.assertEqual(format_age_ru(21), "21 год")

    def test_money_formatting(self):
        self.assertEqual(format_money(12000), "12 000")
        self.assertEqual(format_money(1250.5), "1 250.50")
        self.assertEqual(format_money(None), "0")


if __name__ == "__main__":
    unittest.main()
