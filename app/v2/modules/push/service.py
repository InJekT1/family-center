"""V2 Web Push sender with VAPID and stale endpoint cleanup."""
import json
import logging
from datetime import datetime

from pywebpush import WebPushException, webpush
from sqlalchemy import select
from sqlalchemy.orm import Session

from ...identity.models import User
from ..extended.models import NotificationPreference
from .models import PushSubscriptionV2
from app.push_service import get_vapid_keys

logger = logging.getLogger(__name__)
VAPID_CLAIMS = {"sub": "mailto:support@familycenter.app"}
DEFAULT_CATEGORIES = {"tasks": True, "calendar": True, "birthdays": True, "shopping": True, "health": True, "chat": True, "finance": True}


def user_allows_category(db: Session, user: User, category: str | None) -> bool:
    if user.push_enabled is False:
        return False
    if user.mute_until and user.mute_until > datetime.utcnow():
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
                vapid_claims=VAPID_CLAIMS,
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
