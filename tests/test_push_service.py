import json
import os
import stat
import tempfile
import unittest
from unittest.mock import patch

from app import push_service


class VapidKeyPersistenceTests(unittest.TestCase):
    def test_vapid_key_pair_is_stable_across_loads_and_owner_only(self):
        with tempfile.TemporaryDirectory() as directory:
            path = os.path.join(directory, "vapid_keys.json")
            with patch.object(push_service, "KEYS_PATH", path):
                first = push_service.get_vapid_keys()
                second = push_service.get_vapid_keys()

            self.assertEqual(first, second)
            self.assertEqual(set(first), {"private_key", "public_key"})
            if os.name == "posix":
                self.assertEqual(stat.S_IMODE(os.stat(path).st_mode), 0o600)

    def test_invalid_existing_vapid_file_fails_closed_instead_of_rotating_keys(self):
        with tempfile.TemporaryDirectory() as directory:
            path = os.path.join(directory, "vapid_keys.json")
            with open(path, "w", encoding="utf-8") as handle:
                json.dump({"private_key": "broken", "public_key": "broken"}, handle)
            with patch.object(push_service, "KEYS_PATH", path):
                with self.assertRaisesRegex(RuntimeError, "VAPID key file"):
                    push_service.get_vapid_keys()
            with open(path, "r", encoding="utf-8") as handle:
                self.assertEqual(json.load(handle), {"private_key": "broken", "public_key": "broken"})


    def test_push_category_preference_filters_only_the_selected_category(self):
        from sqlalchemy import create_engine
        from sqlalchemy.orm import sessionmaker
        from sqlalchemy.pool import StaticPool
        from app import models

        engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
        models.Base.metadata.create_all(bind=engine)
        Session = sessionmaker(bind=engine)
        with Session() as db:
            family = models.Family(name="Push preference test")
            db.add(family)
            db.flush()
            user = models.User(username="push-pref-user", family_id=family.id, push_enabled=True)
            db.add(user)
            db.flush()
            db.add(models.UserNotificationPreference(
                user_id=user.id, tasks_enabled=False, health_enabled=True,
                birthdays_enabled=True, chat_enabled=True,
            ))
            db.add(models.PushSubscription(
                user_id=user.id, endpoint="https://fcm.googleapis.com/fcm/send/test",
                p256dh="abcdefghijklmnop", auth="abcdefghijklmnop",
            ))
            db.commit()
            with patch.object(push_service, "get_vapid_keys", return_value={"private_key":"private", "public_key":"public"}), patch.object(push_service, "webpush") as send:
                tasks = push_service.send_push_to_users([user.id], "Task", "Body", "/", db, category="tasks")
                health = push_service.send_push_to_users([user.id], "Health", "Body", "/", db, category="health")
            self.assertEqual(tasks, set())
            self.assertEqual(health, {user.id})
            self.assertEqual(send.call_count, 1)
            self.assertEqual(send.call_args.kwargs["ttl"], 21600)
            self.assertEqual(send.call_args.kwargs["headers"], {"Urgency": "high"})
        engine.dispose()

    def test_expired_push_endpoints_are_removed_on_404_and_410(self):
        from types import SimpleNamespace
        from pywebpush import WebPushException
        from sqlalchemy import create_engine
        from sqlalchemy.orm import sessionmaker
        from sqlalchemy.pool import StaticPool
        from app import models

        engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
        models.Base.metadata.create_all(bind=engine)
        Session = sessionmaker(bind=engine)
        try:
            with Session() as db:
                family = models.Family(name="Expired endpoint test")
                db.add(family)
                db.flush()
                user = models.User(username="expired-push-user", family_id=family.id, push_enabled=True)
                db.add(user)
                db.flush()
                subscriptions = [
                    models.PushSubscription(user_id=user.id, endpoint=f"https://fcm.googleapis.com/subscription/{status}", p256dh="abcdefghijklmnop", auth="abcdefghijklmnop")
                    for status in (404, 410)
                ]
                db.add_all(subscriptions)
                db.commit()
                with patch.object(push_service, "get_vapid_keys", return_value={"private_key":"private", "public_key":"public"}), patch.object(
                    push_service, "webpush",
                    side_effect=[
                        WebPushException("gone", response=SimpleNamespace(status_code=404)),
                        WebPushException("gone", response=SimpleNamespace(status_code=410)),
                    ],
                ):
                    delivered = push_service.send_push_to_users([user.id], "Reminder", "Body", "/", db)
                self.assertEqual(delivered, set())
                self.assertEqual(db.query(models.PushSubscription).count(), 0)
        finally:
            engine.dispose()

    def test_transient_push_failure_keeps_subscription_for_retry(self):
        from sqlalchemy import create_engine
        from sqlalchemy.orm import sessionmaker
        from sqlalchemy.pool import StaticPool
        from app import models

        engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
        models.Base.metadata.create_all(bind=engine)
        Session = sessionmaker(bind=engine)
        try:
            with Session() as db:
                family = models.Family(name="Transient endpoint test")
                db.add(family)
                db.flush()
                user = models.User(username="transient-push-user", family_id=family.id, push_enabled=True)
                db.add(user)
                db.flush()
                subscription = models.PushSubscription(
                    user_id=user.id, endpoint="https://fcm.googleapis.com/subscription/transient",
                    p256dh="abcdefghijklmnop", auth="abcdefghijklmnop",
                )
                db.add(subscription)
                db.commit()
                with patch.object(push_service, "get_vapid_keys", return_value={"private_key":"private", "public_key":"public"}), patch.object(
                    push_service, "webpush", side_effect=RuntimeError("temporary network error")
                ):
                    delivered = push_service.send_push_to_users([user.id], "Reminder", "Body", "/", db)
                self.assertEqual(delivered, set())
                self.assertEqual(db.query(models.PushSubscription).count(), 1)
        finally:
            engine.dispose()

    def test_one_user_can_keep_multiple_device_subscriptions(self):
        from sqlalchemy import create_engine
        from sqlalchemy.orm import sessionmaker
        from sqlalchemy.pool import StaticPool
        from app import models

        engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
        models.Base.metadata.create_all(bind=engine)
        Session = sessionmaker(bind=engine)
        try:
            with Session() as db:
                family = models.Family(name="Multi device test")
                db.add(family)
                db.flush()
                user = models.User(username="multi-device-user", family_id=family.id, push_enabled=True)
                db.add(user)
                db.flush()
                db.add_all([
                    models.PushSubscription(user_id=user.id, endpoint=f"https://fcm.googleapis.com/subscription/device-{n}", p256dh="abcdefghijklmnop", auth="abcdefghijklmnop")
                    for n in (1, 2, 3)
                ])
                db.commit()
                with patch.object(push_service, "get_vapid_keys", return_value={"private_key":"private", "public_key":"public"}), patch.object(push_service, "webpush") as send:
                    delivered = push_service.send_push_to_users([user.id], "Reminder", "Body", "/", db)
                self.assertEqual(delivered, {user.id})
                self.assertEqual(send.call_count, 3)
                self.assertEqual(db.query(models.PushSubscription).filter_by(user_id=user.id).count(), 3)
        finally:
            engine.dispose()

    def test_push_endpoint_allowlist_rejects_lookalike_hosts_and_plain_http(self):
        self.assertTrue(push_service.is_trusted_push_endpoint(
            "https://web.push.apple.com/device/token"
        ))
        self.assertTrue(push_service.is_trusted_push_endpoint(
            "https://fcm.googleapis.com/fcm/send/token"
        ))
        self.assertFalse(push_service.is_trusted_push_endpoint(
            "https://web.push.apple.com.attacker.example/device/token"
        ))
        self.assertFalse(push_service.is_trusted_push_endpoint(
            "http://fcm.googleapis.com/fcm/send/token"
        ))
        self.assertFalse(push_service.is_trusted_push_endpoint(
            "https://user:pass@fcm.googleapis.com/fcm/send/token"
        ))


    def test_endpoint_allowlist_rejects_invalid_values_and_malformed_ports(self):
        self.assertFalse(push_service.is_trusted_push_endpoint(None))
        self.assertFalse(push_service.is_trusted_push_endpoint(""))
        self.assertFalse(push_service.is_trusted_push_endpoint("https://fcm.googleapis.com/" + "x" * 2050))
        self.assertFalse(push_service.is_trusted_push_endpoint("https://fcm.googleapis.com:invalid/send"))

    def test_vapid_reader_rejects_non_object_and_mismatched_key_pairs(self):
        from cryptography.hazmat.primitives.asymmetric import ec
        from cryptography.hazmat.primitives import serialization

        with tempfile.TemporaryDirectory() as directory:
            path = os.path.join(directory, "vapid.json")
            with open(path, "w", encoding="utf-8") as handle:
                json.dump([], handle)
            with self.assertRaisesRegex(RuntimeError, "VAPID key file"):
                push_service._read_vapid_keys(path)
            os.unlink(path)

            with patch.object(push_service, "KEYS_PATH", path):
                valid = push_service.get_vapid_keys()
            other = ec.generate_private_key(ec.SECP256R1())
            other_public = other.public_key().public_bytes(
                encoding=serialization.Encoding.X962,
                format=serialization.PublicFormat.UncompressedPoint,
            )
            valid["public_key"] = __import__("base64").urlsafe_b64encode(other_public).decode().rstrip("=")
            with open(path, "w", encoding="utf-8") as handle:
                json.dump(valid, handle)
            with self.assertRaisesRegex(RuntimeError, "VAPID key file"):
                push_service._read_vapid_keys(path)

    def test_vapid_creation_race_keeps_the_winning_file_and_ignores_temp_cleanup_error(self):
        with tempfile.TemporaryDirectory() as directory:
            path = os.path.join(directory, "vapid.json")
            original_link = os.link

            def publish_then_report_race(source, destination):
                original_link(source, destination)
                raise FileExistsError(destination)

            with (
                patch.object(push_service, "KEYS_PATH", path),
                patch.object(push_service.os, "link", side_effect=publish_then_report_race),
                patch.object(push_service.os, "unlink", side_effect=OSError("cleanup race")),
            ):
                keys = push_service.get_vapid_keys()

            self.assertEqual(push_service._read_vapid_keys(path), keys)

    def test_send_push_to_users_returns_without_query_for_empty_recipient_list(self):
        self.assertIsNone(push_service.send_push_to_users([], "Title", "Body", "/", None))

    def test_untrusted_legacy_subscriptions_are_deleted_without_loading_vapid_keys(self):
        from sqlalchemy import create_engine
        from sqlalchemy.orm import sessionmaker
        from sqlalchemy.pool import StaticPool
        from app import models

        engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
        models.Base.metadata.create_all(bind=engine)
        Session = sessionmaker(bind=engine)
        try:
            with Session() as db:
                family = models.Family(name="Untrusted endpoint test")
                db.add(family)
                db.flush()
                user = models.User(username="untrusted-push-user", family_id=family.id, push_enabled=True)
                db.add(user)
                db.flush()
                sub = models.PushSubscription(
                    user_id=user.id, endpoint="https://attacker.example/push",
                    p256dh="abcdefghijklmnop", auth="abcdefghijklmnop",
                )
                db.add(sub)
                db.commit()
                with patch.object(push_service, "get_vapid_keys", side_effect=AssertionError("must not load keys")):
                    delivered = push_service.send_push_to_users([user.id], "Title", "Body", "/", db)
                self.assertEqual(delivered, set())
                self.assertEqual(db.query(models.PushSubscription).count(), 0)
        finally:
            engine.dispose()

    def test_disabled_and_muted_users_are_skipped(self):
        from datetime import timedelta
        from sqlalchemy import create_engine
        from sqlalchemy.orm import sessionmaker
        from sqlalchemy.pool import StaticPool
        from app import models

        engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
        models.Base.metadata.create_all(bind=engine)
        Session = sessionmaker(bind=engine)
        try:
            with Session() as db:
                family = models.Family(name="Muted push test")
                db.add(family)
                db.flush()
                disabled = models.User(username="push-disabled", family_id=family.id, push_enabled=False)
                muted = models.User(username="push-muted", family_id=family.id, push_enabled=True, mute_until=push_service.realtime.now_msk()+timedelta(days=1))
                db.add_all([disabled, muted])
                db.flush()
                db.add_all([
                    models.PushSubscription(user_id=user.id, endpoint=f"https://fcm.googleapis.com/subscription/{user.username}", p256dh="abcdefghijklmnop", auth="abcdefghijklmnop")
                    for user in (disabled, muted)
                ])
                db.commit()
                with patch.object(push_service, "get_vapid_keys", return_value={"private_key":"private", "public_key":"public"}), patch.object(push_service, "webpush") as send:
                    delivered = push_service.send_push_to_users([disabled.id, muted.id], "Title", "Body", "/", db)
                self.assertEqual(delivered, set())
                send.assert_not_called()
        finally:
            engine.dispose()

    def test_send_push_to_family_excludes_the_requesting_user(self):
        from sqlalchemy import create_engine
        from sqlalchemy.orm import sessionmaker
        from sqlalchemy.pool import StaticPool
        from app import models

        engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
        models.Base.metadata.create_all(bind=engine)
        Session = sessionmaker(bind=engine)
        try:
            with Session() as db:
                family = models.Family(name="Family push test")
                db.add(family)
                db.flush()
                first = models.User(username="family-push-first", family_id=family.id, push_enabled=True)
                second = models.User(username="family-push-second", family_id=family.id, push_enabled=True)
                db.add_all([first, second])
                db.flush()
                db.add_all([
                    models.PushSubscription(user_id=user.id, endpoint=f"https://fcm.googleapis.com/subscription/{user.username}", p256dh="abcdefghijklmnop", auth="abcdefghijklmnop")
                    for user in (first, second)
                ])
                db.commit()
                with patch.object(push_service, "get_vapid_keys", return_value={"private_key":"private", "public_key":"public"}), patch.object(push_service, "webpush") as send:
                    delivered = push_service.send_push_to_family(family.id, first.id, "Title", "Body", "/", db)
                self.assertEqual(delivered, {second.id})
                self.assertEqual(send.call_count, 1)
                self.assertIn(second.username, send.call_args.kwargs["subscription_info"]["endpoint"])
        finally:
            engine.dispose()

if __name__ == "__main__":
    unittest.main()
