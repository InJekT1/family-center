"""Authenticated V2 Web Push subscription endpoints."""
import json
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..identity.auth import require_csrf
from ..identity.dependencies import build_current_user_dependency
from ..identity.models import User
from ..extended.models import NotificationPreference
from .models import PushSubscriptionV2
from .service import get_vapid_keys, is_user_muted, send_push_to_user


class PushKeysPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    endpoint: str = Field(min_length=1, max_length=2048)
    keys: dict[str, str]


class PushSubscriptionPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    subscription: PushKeysPayload


def build_push_router(session_dependency):
    router = APIRouter(tags=["push-v2"])
    current_user = build_current_user_dependency(session_dependency)

    @router.get("/api/v2/push/vapid-key")
    def vapid_key():
        return {"public_key": get_vapid_keys()["public_key"]}

    @router.post("/api/v2/push/subscribe", status_code=201)
    def subscribe(payload: PushSubscriptionPayload,
                  _csrf: Annotated[None, Depends(require_csrf)],
                  user: User = Depends(current_user), db: Session = Depends(session_dependency)):
        endpoint = payload.subscription.endpoint
        keys = payload.subscription.keys
        if not keys.get("p256dh") or not keys.get("auth"):
            raise HTTPException(status_code=422, detail="Подписка не содержит p256dh/auth ключи")
        item = db.scalar(select(PushSubscriptionV2).where(
            PushSubscriptionV2.user_id == user.id,
            PushSubscriptionV2.endpoint == endpoint,
        ))
        if item is None:
            item = PushSubscriptionV2(user_id=user.id, endpoint=endpoint,
                                      p256dh=keys["p256dh"], auth=keys["auth"])
            db.add(item)
        else:
            item.p256dh = keys["p256dh"]
            item.auth = keys["auth"]
        user.push_enabled = True
        db.commit()
        return {"subscribed": True, "subscription_id": item.id}

    @router.post("/api/v2/push/test")
    def test_push(_csrf: Annotated[None, Depends(require_csrf)],
                  user: User = Depends(current_user), db: Session = Depends(session_dependency)):
        subscriptions = db.scalars(select(PushSubscriptionV2).where(
            PushSubscriptionV2.user_id == user.id
        )).all()
        if not subscriptions:
            raise HTTPException(status_code=409, detail="На этом устройстве нет push-подписки. Сначала включите уведомления.")
        prefs = db.get(NotificationPreference, user.id)
        categories = json.loads(prefs.preferences_json or "{}") if prefs else {}
        if user.push_enabled is False:
            raise HTTPException(status_code=409, detail="Уведомления отключены в настройках профиля")
        if is_user_muted(user):
            raise HTTPException(status_code=409, detail="Уведомления приостановлены режимом «Не беспокоить»")
        sent = send_push_to_user(db, user.id, "Family Center · Тест", "Push-уведомления на этом устройстве работают.", "/", category=None)
        if not sent:
            raise HTTPException(status_code=503, detail="Подписка найдена, но отправить push не удалось. Проверьте VAPID-ключи и разрешения устройства.")
        return {"sent": True, "sent_count": sent, "subscription_count": len(subscriptions)}

    return router
