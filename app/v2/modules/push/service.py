"""V2 Web Push sender with VAPID and stale endpoint cleanup."""
import base64
import json
import logging
import os
from datetime import datetime

from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives import serialization
from pywebpush import WebPushException, webpush
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..identity.models import User
from ..extended.models import NotificationPreference
from .models import PushSubscriptionV2

logger = logging.getLogger(__name__)
KEYS_PATH = os.getenv("FC_VAPID_KEYS_PATH", "/data/vapid_keys_v2.json" if os.path.isdir("/data") else "./vapid_keys_v2.json")


def _validate_vapid_pair(keys: dict) -> dict:
    public_key = str(keys.get("public_key", "")).strip()
    private_key = str(keys.get("private_key", "")).strip()
    try:
        private_raw = base64.urlsafe_b64decode(private_key + "=" * (-len(private_key) % 4))
        public_raw = base64.urlsafe_b64decode(public_key + "=" * (-len(public_key) % 4))
        if len(private_raw) != 32 or len(public_raw) != 65 or public_raw[0] != 4:
            raise ValueError("invalid P-256 key length")
        private = ec.derive_private_key(int.from_bytes(private_raw, "big"), ec.SECP256R1())
        expected_public = private.public_key().public_bytes(
            encoding=serialization.Encoding.X962,
            format=serialization.PublicFormat.UncompressedPoint,
        )
        if expected_public != public_raw:
            raise ValueError("VAPID public/private keys do not match")
    except (ValueError, TypeError, OverflowError) as exc:
        raise RuntimeError("Некорректная пара VAPID_PUBLIC_KEY/VAPID_PRIVATE_KEY") from exc
    return {"public_key": public_key, "private_key": private_key}


def get_vapid_claims() -> dict:
    subject = os.getenv("VAPID_SUBJECT", "mailto:support@familycenter.app").strip()
    if not (subject.startswith("mailto:") or subject.startswith("https://")):
        raise RuntimeError("VAPID_SUBJECT должен быть адресом mailto: или HTTPS URL")
    return {"sub": subject}


def get_vapid_keys() -> dict:
    env_public = os.getenv("VAPID_PUBLIC_KEY", "").strip()
    env_private = os.getenv("VAPID_PRIVATE_KEY", "").strip()
    if bool(env_public) != bool(env_private):
        raise RuntimeError("VAPID_PUBLIC_KEY и VAPID_PRIVATE_KEY должны быть заданы вместе")
    if env_public and env_private:
        return _validate_vapid_pair({"public_key": env_public, "private_key": env_private})
    if os.path.isfile(KEYS_PATH):
        try:
            with open(KEYS_PATH, "r", encoding="utf-8") as file:
                existing = json.load(file)
            if existing.get("private_key") and existing.get("public_key"):
                return _validate_vapid_pair(existing)
        except (OSError, ValueError, TypeError, RuntimeError):
            logger.exception("Could not read or validate persisted V2 VAPID keys")
    private = ec.generate_private_key(ec.SECP256R1())
    private_raw = private.private_numbers().private_value.to_bytes(32, "big")
    public_raw = private.public_key().public_bytes(
        encoding=serialization.Encoding.X962,
        format=serialization.PublicFormat.UncompressedPoint,
    )
    keys = {
        "private_key": base64.urlsafe_b64encode(private_raw).decode("ascii").rstrip("="),
        "public_key": base64.urlsafe_b64encode(public_raw).decode("ascii").rstrip("="),
    }
    directory = os.path.dirname(os.path.abspath(KEYS_PATH))
    os.makedirs(directory, exist_ok=True)
    with open(KEYS_PATH, "w", encoding="utf-8") as file:
        json.dump(keys, file)
    return keys

VAPID_CLAIMS = {"sub": os.getenv("VAPID_SUBJECT", "mailto:support@familycenter.app").strip()}
DEFAULT_CATEGORIES = {"tasks": True, "calendar": True, "birthdays": True, "shopping": True, "health": True, "chat": True, "finance": True}


def is_user_muted(user: User, now: datetime | None = None) -> bool:
    """mute_until is persisted as a naive UTC datetime by the profile endpoint."""
    current_utc = now or datetime.utcnow()
    return bool(user.mute_until and user.mute_until > current_utc)


def user_allows_category(db: Session, user: User, category: str | None) -> bool:
    if user.push_enabled is False:
        return False
    if is_user_muted(user):
        return False
    if category is None:
        return True
    pref = db.get(NotificationPreference, user.id)
    values = dict(DEFAULT_CATEGORIES)
    if pref:
        try:
            values.update(json.loads(pref.preferences_json or "{}"))
        except (TypeError, ValueError):
            logger.warning("Malformed V2 notification preferences for user_id=%s", user.id)
    return bool(values.get(category, True))


def send_push_to_user(db: Session, user_id: int, title: str, body: str, url: str, category: str | None) -> int:
    user = db.get(User, user_id)
    if user is None or not user_allows_category(db, user, category):
        return 0
    subscriptions = db.scalars(select(PushSubscriptionV2).where(PushSubscriptionV2.user_id == user_id)).all()
    if not subscriptions:
        return 0
    keys = get_vapid_keys()
    payload = json.dumps({"title": title, "body": body, "url": url}, ensure_ascii=False)
    sent = 0
    for sub in subscriptions:
        try:
            webpush(
                subscription_info={"endpoint": sub.endpoint, "keys": {"p256dh": sub.p256dh, "auth": sub.auth}},
                data=payload,
                vapid_private_key=keys["private_key"],
                vapid_claims=get_vapid_claims(),
                ttl=86400,
                headers={"Urgency": "high"},
            )
            sent += 1
        except WebPushException as exc:
            status_code = exc.response.status_code if exc.response is not None else None
            if status_code in (404, 410):
                db.delete(sub)
                logger.info("Removed expired V2 push endpoint user_id=%s status=%s", user_id, status_code)
            else:
                logger.warning("V2 push delivery failed user_id=%s status=%s", user_id, status_code)
        except Exception:
            logger.exception("Unexpected V2 push failure user_id=%s", user_id)
    db.commit()
    return sent
