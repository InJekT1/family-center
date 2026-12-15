import os
import json
import base64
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


def get_vapid_keys() -> dict:
    if os.path.exists(KEYS_PATH):
        try:
            with open(KEYS_PATH, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass

    priv_key = ec.generate_private_key(ec.SECP256R1())
    priv_raw = priv_key.private_numbers().private_value.to_bytes(32, "big")
    pub_raw = priv_key.public_key().public_bytes(
        encoding=serialization.Encoding.X962,
        format=serialization.PublicFormat.UncompressedPoint
    )
    keys = {
        "private_key": base64.urlsafe_b64encode(priv_raw).decode("utf-8").rstrip("="),
        "public_key": base64.urlsafe_b64encode(pub_raw).decode("utf-8").rstrip("=")
    }
    with open(KEYS_PATH, "w", encoding="utf-8") as f:
        json.dump(keys, f)
    return keys

def _deliver_to_subscriptions(subs: list, title: str, body: str, url: str, db: Session):
    """Deliver to subscriptions and return user IDs with at least one successful endpoint."""
    delivered_user_ids = set()
    if not subs:
        return delivered_user_ids
    # Clean up legacy rows created before endpoint allowlisting was introduced.
    trusted_subscriptions = []
    for sub in trusted_subscriptions:
        if is_trusted_push_endpoint(sub.endpoint):
            trusted_subscriptions.append(sub)
        else:
            db.delete(sub)
    if not trusted_subscriptions:
        db.commit()
        return delivered_user_ids
    keys = get_vapid_keys()
    now_dt = realtime.now_msk()
    payload = json.dumps({"title": title, "body": body, "url": url}, ensure_ascii=False)
    for sub in subs:
        usr = db.query(models.User).filter(models.User.id == sub.user_id).first()
        if not usr or usr.push_enabled is False:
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
                vapid_claims={"sub": "mailto:admin@familycenter.local"}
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

def send_push_to_family(family_id: int, exclude_user_id: int, title: str, body: str, url: str, db: Session):
    q = db.query(models.PushSubscription).join(models.User).filter(models.User.family_id == family_id)
    if exclude_user_id:
        q = q.filter(models.PushSubscription.user_id != exclude_user_id)
    return _deliver_to_subscriptions(q.all(), title, body, url, db)

def send_push_to_users(user_ids: list, title: str, body: str, url: str, db: Session):
    if not user_ids:
        return
    subs = db.query(models.PushSubscription).filter(models.PushSubscription.user_id.in_(user_ids)).all()
    return _deliver_to_subscriptions(subs, title, body, url, db)
