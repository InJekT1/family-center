import unittest
from datetime import datetime, timedelta
from unittest.mock import patch

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.v2.core.config import Settings
from app.v2.core.database import Base, build_engine, build_session_factory
from app.v2.core.passwords import hash_password
from app.v2.main import create_app
from app.v2.modules.family.models import Family
from app.v2.modules.identity.models import User
from app.v2.modules.extended.models import NotificationPreference
from app.v2.modules.push.models import PushSubscriptionV2
from app.v2.modules.push.service import send_push_to_user
from app.v2.modules.push.scheduler import run_push_scheduler_tick
from app.v2.modules.tasks.models import Task
from app.v2.modules.calendar.models import CalendarEvent
from app.v2.modules.birthdays.models import Birthday
from app.v2.modules.finance.models import FinanceMandatoryPayment
from app.v2.modules.push.service import get_vapid_claims
from zoneinfo import ZoneInfo


class V2PushNotificationTests(unittest.TestCase):
    def setUp(self):
        self.engine = build_engine("sqlite://")
        Base.metadata.create_all(self.engine)
        self.factory = build_session_factory(self.engine)
        with Session(self.engine) as db:
            family = Family(name="Push test", invite_code="push-test-family")
            db.add(family)
            db.flush()
            self.user = User(
                username="push-test-user", display_name="Push User",
                hashed_password=hash_password("push test password"), family_id=family.id,
            )
            db.add(self.user)
            db.commit()
            self.user_id = self.user.id
            self.family_id = family.id
        settings = Settings(environment="test", database_url="sqlite://",
                            session_secret="push-test-secret-at-least-thirty-two-bytes",
                            cookie_secure=False)
        self.client = TestClient(create_app(settings, session_factory=self.factory))

    def tearDown(self):
        self.client.close()
        self.engine.dispose()

    def login(self):
        token = self.client.get("/api/v2/auth/csrf").json()["csrf_token"]
        response = self.client.post("/api/v2/auth/login",
            json={"username": "push-test-user", "password": "push test password"},
            headers={"x-csrf-token": token})
        self.assertEqual(response.status_code, 200, response.text)
        return self.client.cookies.get("fc_v2_csrf")

    def test_pwa_worker_manifest_and_icon_routes(self):
        worker = self.client.get("/sw.js")
        self.assertEqual(worker.status_code, 200)
        self.assertEqual(worker.headers.get("service-worker-allowed"), "/")
        self.assertEqual(worker.headers.get("cache-control"), "no-cache")
        manifest = self.client.get("/manifest.json")
        self.assertEqual(manifest.status_code, 200)
        self.assertEqual(manifest.headers.get("cache-control"), "no-cache")
        self.assertEqual(manifest.json()["display"], "standalone")
        self.assertEqual(manifest.json()["icons"][0]["src"], "/assets/v2/icon-192.png")
        self.assertEqual(self.client.get("/assets/v2/icon-192.png").status_code, 200)
        self.assertEqual(self.client.get("/assets/v2/icon-512.png").status_code, 200)

    def test_vapid_key_is_publicly_available(self):
        with patch("app.v2.modules.push.router.get_vapid_keys", return_value={"public_key": "test-key", "private_key": "private"}):
            response = self.client.get("/api/v2/push/vapid-key")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"public_key": "test-key"})

    def test_subscribe_and_test_push_endpoints_are_authenticated_and_csrf_protected(self):
        csrf = self.login()
        payload = {"subscription": {
            "endpoint": "https://push.example.test/subscription/unique",
            "keys": {"p256dh": "p256dh-test", "auth": "auth-test"},
        }}
        missing_csrf = self.client.post("/api/v2/push/subscribe", json=payload)
        self.assertEqual(missing_csrf.status_code, 403)
        subscribed = self.client.post("/api/v2/push/subscribe", json=payload,
                                      headers={"x-csrf-token": csrf})
        self.assertEqual(subscribed.status_code, 201, subscribed.text)
        with Session(self.engine) as db:
            row = db.query(PushSubscriptionV2).filter_by(user_id=self.user_id).one()
            self.assertEqual(row.p256dh, "p256dh-test")
            self.assertTrue(db.get(User, self.user_id).push_enabled)
        with patch("app.v2.modules.push.router.send_push_to_user", return_value=1) as send:
            test_response = self.client.post("/api/v2/push/test", headers={"x-csrf-token": csrf})
        self.assertEqual(test_response.status_code, 200, test_response.text)
        self.assertEqual(test_response.json()["sent"], True)
        send.assert_called_once()

    def test_sender_uses_high_urgency_ttl_and_support_mailto_vapid_claims(self):
        with Session(self.engine) as db:
            db.add(PushSubscriptionV2(user_id=self.user_id,
                endpoint="https://push.example.test/subscription/sender",
                p256dh="p256dh", auth="auth"))
            db.commit()
            with patch("app.v2.modules.push.service.get_vapid_keys",
                       return_value={"private_key": "private", "public_key": "public"}), \
                 patch("app.v2.modules.push.service.webpush") as webpush_call:
                sent = send_push_to_user(db, self.user_id, "Title", "Body", "/", "tasks")
        self.assertEqual(sent, 1)
        kwargs = webpush_call.call_args.kwargs
        self.assertEqual(kwargs["ttl"], 86400)
        self.assertEqual(kwargs["headers"], {"Urgency": "high"})
        self.assertEqual(kwargs["vapid_claims"], {"sub": "mailto:support@familycenter.app"})

    def test_scheduler_dispatches_due_task_and_calendar_event_once_per_minute(self):
        minute = datetime.now(ZoneInfo("Europe/Moscow")).replace(tzinfo=None, second=0, microsecond=0)
        with Session(self.engine) as db:
            db.add(Task(family_id=self.family_id, created_by=self.user_id,
                title="Due task", due_at=minute, is_shared=True))
            db.add(CalendarEvent(family_id=self.family_id, created_by=self.user_id,
                title="Starting event", starts_at=minute, is_shared=True))
            db.commit()
        with patch("app.v2.modules.push.scheduler.send_push_to_user") as sender:
            run_push_scheduler_tick(self.factory, "Europe/Moscow")
            first_count = sender.call_count
            run_push_scheduler_tick(self.factory, "Europe/Moscow")
            self.assertEqual(sender.call_count, first_count)
        categories = {call.args[5] for call in sender.call_args_list}
        self.assertIn("tasks", categories)
        self.assertIn("calendar", categories)

    def test_scheduler_dispatches_birthday_and_mandatory_payment_at_nine(self):
        class FixedDateTime(datetime):
            @classmethod
            def now(cls, tz=None):
                return cls(2027, 1, 1, 9, 0, tzinfo=tz)

        with Session(self.engine) as db:
            db.add(Birthday(family_id=self.family_id, owner_id=self.user_id,
                person_name="Тестовый именинник", birth_date="2027-01-01", is_shared=True))
            db.add(FinanceMandatoryPayment(family_id=self.family_id, owner_id=self.user_id,
                title="Аренда", due_day=1, is_shared=True, is_active=True))
            db.commit()
        with patch("app.v2.modules.push.scheduler.datetime", FixedDateTime), \
             patch("app.v2.modules.push.scheduler._sent_keys", set()), \
             patch("app.v2.modules.push.scheduler.send_push_to_user") as sender:
            run_push_scheduler_tick(self.factory, "Europe/Moscow")
        categories = {call.args[5] for call in sender.call_args_list}
        self.assertIn("birthdays", categories)
        self.assertIn("finance", categories)

    def test_vapid_subject_rejects_invalid_scheme(self):
        with patch.dict("os.environ", {"VAPID_SUBJECT": "not-a-valid-subject"}):
            with self.assertRaises(RuntimeError):
                get_vapid_claims()

    def test_sender_honors_notification_category_and_mute(self):
        with Session(self.engine) as db:
            db.add(PushSubscriptionV2(user_id=self.user_id,
                endpoint="https://push.example.test/subscription/prefs",
                p256dh="p256dh", auth="auth"))
            db.add(NotificationPreference(user_id=self.user_id,
                preferences_json='{"tasks": false}', updated_at=datetime.utcnow()))
            db.commit()
            with patch("app.v2.modules.push.service.webpush") as webpush_call:
                self.assertEqual(send_push_to_user(db, self.user_id, "Title", "Body", "/", "tasks"), 0)
                user = db.get(User, self.user_id)
                user.mute_until = datetime.utcnow() + timedelta(hours=1)
                db.commit()
                self.assertEqual(send_push_to_user(db, self.user_id, "Title", "Body", "/", "calendar"), 0)
            webpush_call.assert_not_called()


if __name__ == "__main__":
    unittest.main()
