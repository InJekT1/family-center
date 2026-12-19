import os
import json
import base64
import tempfile
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives import serialization
from pywebpush import webpush, WebPushException
from sqlalchemy.orm import Session
from urllib.parse import urlsplit
from . import models, realtime

KEYS_PATH = "/data/vapid_keys_v2.json" if os.path.exists("/data") else "./vapid_keys_v2.json"

TRUSTED_PUSH_HOSTS = {
    "fcm.googleapis.com",
    "push.services.mozilla.com",
    "updates.push.services.mozilla.com",
    "web.push.apple.com",
}
TRUSTED_PUSH_SUFFIXES = (
    ".push.services.mozilla.com",
    ".push.apple.com",
    ".notify.windows.com",
)


def is_trusted_push_endpoint(value: str) -> bool:
    """Accept only HTTPS endpoints hosted by supported browser push providers."""
    if not isinstance(value, str) or not value or len(value) > 2048:
        return False
    try:
        parsed = urlsplit(value)
        host = (parsed.hostname or "").lower().rstrip(".")
        return (
            parsed.scheme.lower() == "https"
            and bool(host)
            and parsed.username is None
            and parsed.password is None
            and parsed.port in (None, 443)
            and (
                host in TRUSTED_PUSH_HOSTS
                or any(host.endswith(suffix) for suffix in TRUSTED_PUSH_SUFFIXES)
            )
        )
    except ValueError:
        return False


def _read_vapid_keys(path: str) -> dict:
    try:
        with open(path, "r", encoding="utf-8") as handle:
            keys = json.load(handle)
        if not isinstance(keys, dict):
            raise ValueError("VAPID key file must contain an object")
        private_raw = base64.urlsafe_b64decode(keys["private_key"] + "=" * (-len(keys["private_key"]) % 4))
        public_raw = base64.urlsafe_b64decode(keys["public_key"] + "=" * (-len(keys["public_key"]) % 4))
        if len(private_raw) != 32 or len(public_raw) != 65 or public_raw[0] != 4:
            raise ValueError("VAPID key material has an invalid length")
        private_key = ec.derive_private_key(int.from_bytes(private_raw, "big"), ec.SECP256R1())
        expected_public = private_key.public_key().public_bytes(
            encoding=serialization.Encoding.X962,
            format=serialization.PublicFormat.UncompressedPoint,
        )
        if public_raw != expected_public:
            raise ValueError("VAPID public and private keys do not match")
        return keys
    except Exception as exc:
        # Never silently rotate a broken key file: every existing browser subscription
        # would become unusable if a new public/private pair were generated.
        raise RuntimeError("VAPID key file is missing, invalid, or unreadable; restore it before enabling push delivery") from exc


def get_vapid_keys() -> dict:
    """Load the stable VAPID identity or create it once with owner-only permissions."""
    path = KEYS_PATH
    if os.path.exists(path):
        return _read_vapid_keys(path)

    directory = os.path.dirname(os.path.abspath(path))
    os.makedirs(directory, exist_ok=True)
    priv_key = ec.generate_private_key(ec.SECP256R1())
    priv_raw = priv_key.private_numbers().private_value.to_bytes(32, "big")
    pub_raw = priv_key.public_key().public_bytes(
        encoding=serialization.Encoding.X962,
        format=serialization.PublicFormat.UncompressedPoint,
    )
    keys = {
        "private_key": base64.urlsafe_b64encode(priv_raw).decode("utf-8").rstrip("="),
        "public_key": base64.urlsafe_b64encode(pub_raw).decode("utf-8").rstrip("="),
    }
    descriptor, temporary_path = tempfile.mkstemp(prefix=".vapid-keys-", dir=directory)
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
            json.dump(keys, handle)
            handle.flush()
            os.fsync(handle.fileno())
        try:
            # Publish the fully written file atomically without replacing a key
            # another worker may have created at the same time.
            os.link(temporary_path, path)
        except FileExistsError:
            pass
        return _read_vapid_keys(path)
    finally:
        try:
            os.unlink(temporary_path)
        except OSError:
            pass


def _deliver_to_subscriptions(subs: list, title: str, body: str, url: str, db: Session, category="general", tag=None):
    """Deliver to subscriptions and return user IDs with at least one successful endpoint."""
    delivered_user_ids = set()
    if not subs:
        return delivered_user_ids
    # Clean up legacy rows created before endpoint allowlisting was introduced.
    trusted_subscriptions = []
    for sub in subs:
        if is_trusted_push_endpoint(sub.endpoint):
            trusted_subscriptions.append(sub)
        else:
            db.delete(sub)
    if not trusted_subscriptions:
        db.commit()
        return delivered_user_ids
    keys = get_vapid_keys()
    now_dt = realtime.now_msk()
    payload = json.dumps({"title": title, "body": body, "url": url, "tag": tag or ""}, ensure_ascii=False)
    for sub in trusted_subscriptions:
        usr = db.query(models.User).filter(models.User.id == sub.user_id).first()
        if not usr or usr.push_enabled is False:
            continue
        category_fields = {
            "tasks": "tasks_enabled", "health": "health_enabled",
            "birthdays": "birthdays_enabled", "chat": "chat_enabled",
        }
        preference_field = category_fields.get(category)
        if preference_field:
            preference = db.query(models.UserNotificationPreference).filter_by(user_id=usr.id).first()
            if preference and not getattr(preference, preference_field, True):
                continue
        if usr.mute_until and usr.mute_until > now_dt:
            continue
        try:
            webpush(
                subscription_info={
                    "endpoint": sub.endpoint,
                    "keys": {"p256dh": sub.p256dh, "auth": sub.auth}
                },
                data=payload,
                vapid_private_key=keys["private_key"],
                vapid_claims={"sub": "mailto:admin@familycenter.local"},
                # Keep notifications queued while a mobile device is temporarily unreachable.
                # Medicine and other health reminders remain available for up to six hours.
                ttl=21600 if category == "health" else 3600,
                headers={"Urgency": "high" if category == "health" else "normal"},
            )
            delivered_user_ids.add(usr.id)
        except WebPushException as ex:
            if ex.response is not None and ex.response.status_code in (404, 410):
                db.delete(sub)
        except Exception:
            # Keep transient failures retryable in the persistent scheduled queue.
            continue
    db.commit()
    return delivered_user_ids


def send_push_to_family(family_id: int, exclude_user_id: int, title: str, body: str, url: str, db: Session, category="general", tag=None):
    q = db.query(models.PushSubscription).join(models.User).filter(models.User.family_id == family_id)
    if exclude_user_id:
        q = q.filter(models.PushSubscription.user_id != exclude_user_id)
    return _deliver_to_subscriptions(q.all(), title, body, url, db, category=category, tag=tag)


def send_push_to_users(user_ids: list, title: str, body: str, url: str, db: Session, category="general", tag=None):
    if not user_ids:
        return
    subs = db.query(models.PushSubscription).filter(models.PushSubscription.user_id.in_(user_ids)).all()
    return _deliver_to_subscriptions(subs, title, body, url, db, category=category, tag=tag)
