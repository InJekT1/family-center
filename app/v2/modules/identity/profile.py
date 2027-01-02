from datetime import datetime, timedelta
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session

from ...core.passwords import hash_password, verify_password_and_update
from .dependencies import build_current_user_dependency
from .models import User

MODULE_FLAGS = (
    "show_budget", "show_shopping", "show_tasks", "show_auto",
    "show_english", "show_chat", "show_health", "show_recipes",
    "show_bdays", "show_storage", "show_statuses",
)


class ProfilePatch(BaseModel):
    model_config = ConfigDict(extra="forbid")

    display_name: str | None = Field(default=None, min_length=1, max_length=60)
    birth_date: str | None = Field(default=None, max_length=10)
    gender: str | None = Field(default=None, pattern="^(M|F)$")
    theme: str | None = Field(default=None, pattern="^(dark|light)$")
    weather_city: str | None = Field(default=None, max_length=120)
    weather_lat: float | None = Field(default=None, ge=-90, le=90)
    weather_lon: float | None = Field(default=None, ge=-180, le=180)
    weather_alerts_enabled: bool | None = None
    show_budget: bool | None = None
    show_shopping: bool | None = None
    show_tasks: bool | None = None
    show_auto: bool | None = None
    show_english: bool | None = None
    show_chat: bool | None = None
    show_health: bool | None = None
    show_recipes: bool | None = None
    show_bdays: bool | None = None
    show_storage: bool | None = None
    show_statuses: bool | None = None


class NotificationPatch(BaseModel):
    model_config = ConfigDict(extra="forbid")

    push_enabled: bool | None = None
    mute_minutes: int | None = Field(default=None, ge=0, le=1440)


class PasswordChange(BaseModel):
    model_config = ConfigDict(extra="forbid")

    current_password: str = Field(min_length=1, max_length=1024)
    new_password: str = Field(min_length=12, max_length=1024)


def serialize_profile(user: User) -> dict:
    return {
        "id": user.id,
        "username": user.username,
        "display_name": user.display_name,
        "birth_date": user.birth_date or "",
        "gender": user.gender or "M",
        "theme": user.theme if user.theme in {"dark", "light"} else "dark",
        "weather_city": user.weather_city or "Москва",
        "weather_lat": user.weather_lat,
        "weather_lon": user.weather_lon,
        "weather_alerts_enabled": bool(user.weather_alerts_enabled),
        "module_visibility": {flag: bool(getattr(user, flag, True)) for flag in MODULE_FLAGS},
        "notifications": {
            "push_enabled": bool(user.push_enabled),
            "mute_until": user.mute_until.isoformat() if user.mute_until else None,
        },
    }


def build_profile_router(session_dependency):
    router = APIRouter(prefix="/api/v2/profile", tags=["profile"])
    current_user = build_current_user_dependency(session_dependency)

    from .auth import require_csrf

    @router.get("")
    def get_profile(user: User = Depends(current_user)):
        return serialize_profile(user)

    @router.patch("")
    def patch_profile(
        payload: ProfilePatch,
        _csrf: Annotated[None, Depends(require_csrf)],
        user: User = Depends(current_user),
        db: Session = Depends(session_dependency),
    ):
        changes = payload.model_dump(exclude_unset=True)
        if "birth_date" in changes:
            value = (changes["birth_date"] or "").strip()
            if value:
                try:
                    datetime.strptime(value, "%Y-%m-%d")
                except ValueError as exc:
                    raise HTTPException(status_code=422, detail="Некорректная дата рождения") from exc
            changes["birth_date"] = value
        if "display_name" in changes:
            changes["display_name"] = changes["display_name"].strip()
            if not changes["display_name"]:
                raise HTTPException(status_code=422, detail="Имя не может быть пустым")
        for field, value in changes.items():
            if value is None and field not in {"birth_date", "weather_city", "weather_lat", "weather_lon"}:
                raise HTTPException(status_code=422, detail=f"Поле {field} не может быть пустым")
            setattr(user, field, value)
        db.commit()
        db.refresh(user)
        return serialize_profile(user)

    @router.patch("/notifications")
    def patch_notifications(
        payload: NotificationPatch,
        _csrf: Annotated[None, Depends(require_csrf)],
        user: User = Depends(current_user),
        db: Session = Depends(session_dependency),
    ):
        changes = payload.model_dump(exclude_unset=True)
        if any(value is None for value in changes.values()):
            raise HTTPException(status_code=422, detail="Параметры уведомлений не могут быть пустыми")
        if "push_enabled" in changes:
            user.push_enabled = changes["push_enabled"]
        if "mute_minutes" in changes:
            minutes = changes["mute_minutes"]
            user.mute_until = datetime.utcnow() + timedelta(minutes=minutes) if minutes else None
        db.commit()
        db.refresh(user)
        return serialize_profile(user)["notifications"]

    @router.post("/password")
    def change_password(
        payload: PasswordChange,
        request: Request,
        _csrf: Annotated[None, Depends(require_csrf)],
        user: User = Depends(current_user),
        db: Session = Depends(session_dependency),
    ):
        valid, _replacement = verify_password_and_update(payload.current_password, user.hashed_password)
        if not valid:
            raise HTTPException(status_code=400, detail="Текущий пароль указан неверно")
        if payload.current_password == payload.new_password:
            raise HTTPException(status_code=422, detail="Новый пароль должен отличаться от текущего")
        from .models import AuthSession
        user.hashed_password = hash_password(payload.new_password)
        now = datetime.utcnow()
        current_token = request.cookies.get(request.app.state.settings.session_cookie_name, "")
        current_session_id = current_token.split(".")[4] if current_token.count(".") >= 4 else ""
        db.query(AuthSession).filter(
            AuthSession.user_id == user.id,
            AuthSession.revoked_at.is_(None),
            AuthSession.session_id != current_session_id,
        ).update({AuthSession.revoked_at: now}, synchronize_session=False)
        db.commit()
        return {"password_changed": True, "other_sessions_revoked": True}

    return router
