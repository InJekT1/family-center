import secrets
from datetime import datetime, timedelta
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from pydantic import BaseModel, ConfigDict, Field, field_validator
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ...core.passwords import hash_password, verify_password_and_update
from ...core.rate_limit import blocked_until, clear_failures, login_key, record_failure
from ...core.security import create_session_token, verify_session_token
from . import repository

router = APIRouter(prefix="/api/v2/auth", tags=["authentication"])


class LoginPayload(BaseModel):
    username: str = Field(min_length=1, max_length=120)
    password: str = Field(min_length=1, max_length=1024)

    @field_validator("username")
    @classmethod
    def normalize_username(cls, value: str) -> str:
        return value.strip().lower()


class RegistrationPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    username: str = Field(min_length=3, max_length=32, pattern=r"^[A-Za-z0-9][A-Za-z0-9_.-]{2,31}$")
    display_name: str = Field(min_length=1, max_length=60)
    password: str = Field(min_length=12, max_length=1024)

    @field_validator("username")
    @classmethod
    def normalize_username(cls, value: str) -> str:
        return value.strip().lower()

    @field_validator("display_name")
    @classmethod
    def validate_display_name(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Укажите имя")
        return value


def _csrf_valid(request: Request) -> bool:
    cookie = request.cookies.get("fc_v2_csrf", "")
    supplied = request.headers.get("x-csrf-token", "")
    return bool(cookie and supplied and secrets.compare_digest(cookie, supplied))


def require_csrf(request: Request) -> None:
    if not _csrf_valid(request):
        raise HTTPException(status_code=403, detail="CSRF validation failed")


def _session_identity(request: Request, db: Session):
    settings = request.app.state.settings
    token = request.cookies.get(settings.session_cookie_name)
    user_id = verify_session_token(token, settings.session_secret)
    if user_id is None:
        return None, None
    parts = token.split(".")
    session_id = parts[4]
    active = repository.get_active_auth_session(db, session_id, user_id)
    if active is None:
        return None, None
    return user_id, session_id


def build_auth_router(session_dependency):
    scoped = APIRouter(prefix="/api/v2/auth", tags=["authentication"])

    @scoped.get("/csrf")
    def issue_csrf(response: Response, request: Request):
        token = request.cookies.get("fc_v2_csrf") or secrets.token_urlsafe(32)
        response.set_cookie(
            "fc_v2_csrf", token, httponly=False, secure=request.app.state.settings.cookie_secure,
            samesite="lax", path="/", max_age=60 * 60 * 24 * 90,
        )
        return {"csrf_token": token}

    @scoped.post("/login")
    def login(payload: LoginPayload, request: Request, response: Response,
              _csrf: Annotated[None, Depends(require_csrf)],
              db: Session = Depends(session_dependency)):
        settings = request.app.state.settings
        if len(settings.session_secret.encode("utf-8")) < 32:
            raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                                detail="Сервис авторизации не настроен")
        client_host = request.client.host if request.client else None
        throttle_key = login_key(payload.username, client_host, settings.session_secret)
        if blocked_until(db, throttle_key) is not None:
            raise HTTPException(status_code=429, detail="Слишком много попыток. Попробуйте позже.",
                                headers={"Retry-After": "900"})
        user = repository.get_user_by_username(db, payload.username)
        valid = False
        replacement = None
        if user is not None:
            valid, replacement = verify_password_and_update(payload.password, user.hashed_password)
        if not valid:
            locked_until = record_failure(db, throttle_key)
            if locked_until is not None:
                raise HTTPException(status_code=429, detail="Слишком много попыток. Попробуйте позже.",
                                    headers={"Retry-After": "900"})
            raise HTTPException(status_code=401, detail="Неверный логин или пароль")
        clear_failures(db, throttle_key)
        if replacement:
            user.hashed_password = replacement
            db.commit()
        now = datetime.utcnow()
        token = create_session_token(user.id, settings.session_secret, settings.session_ttl_seconds,
                                     now=int(now.timestamp()))
        session_id = token.split(".")[4]
        repository.add_auth_session(
            db, session_id, user.id, now,
            now + timedelta(seconds=settings.session_ttl_seconds),
        )
        response.set_cookie(
            settings.session_cookie_name, token, httponly=True,
            secure=settings.cookie_secure, samesite="lax", path="/",
            max_age=settings.session_ttl_seconds,
        )
        return {"authenticated": True, "user": {"id": user.id, "username": user.username,
                "display_name": user.display_name, "family_id": user.family_id}}

    @scoped.post("/register", status_code=status.HTTP_201_CREATED)
    def register(payload: RegistrationPayload, request: Request, response: Response,
                 _csrf: Annotated[None, Depends(require_csrf)],
                 db: Session = Depends(session_dependency)):
        settings = request.app.state.settings
        if len(settings.session_secret.encode("utf-8")) < 32:
            raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                                detail="Сервис авторизации не настроен")
        from .models import User
        existing = db.scalar(select(User).where(func.lower(User.username) == payload.username))
        if existing is not None:
            raise HTTPException(status_code=409, detail="Такой логин уже занят")
        user = User(
            username=payload.username,
            display_name=payload.display_name,
            hashed_password=hash_password(payload.password),
            family_id=None,
            is_admin=False,
        )
        db.add(user)
        try:
            db.flush()
            now = datetime.utcnow()
            token = create_session_token(user.id, settings.session_secret, settings.session_ttl_seconds,
                                         now=int(now.timestamp()))
            session_id = token.split(".")[4]
            from .models import AuthSession
            db.add(AuthSession(
                session_id=session_id, user_id=user.id, created_at=now,
                expires_at=now + timedelta(seconds=settings.session_ttl_seconds),
            ))
            db.commit()
        except IntegrityError as exc:
            db.rollback()
            raise HTTPException(status_code=409, detail="Такой логин уже занят") from exc
        db.refresh(user)
        from ..finance.account_service import ensure_shopping_funds
        ensure_shopping_funds(db, user, settings.timezone_name)
        response.set_cookie(
            settings.session_cookie_name, token, httponly=True,
            secure=settings.cookie_secure, samesite="lax", path="/",
            max_age=settings.session_ttl_seconds,
        )
        return {"authenticated": True, "user": {"id": user.id, "username": user.username,
                "display_name": user.display_name, "family_id": user.family_id}}

    @scoped.get("/me")
    def me(request: Request, db: Session = Depends(session_dependency)):
        user_id, _session_id = _session_identity(request, db)
        if user_id is None:
            raise HTTPException(status_code=401, detail="Требуется вход")
        user = repository.get_user_by_id(db, user_id)
        if user is None:
            raise HTTPException(status_code=401, detail="Требуется вход")
        return {"authenticated": True, "user": {"id": user.id, "username": user.username,
                "display_name": user.display_name, "family_id": user.family_id}}

    @scoped.get("/sessions")
    def sessions(request: Request, db: Session = Depends(session_dependency)):
        user_id, current_session_id = _session_identity(request, db)
        if user_id is None:
            raise HTTPException(status_code=401, detail="Требуется вход")
        return {"items": [
            {"is_current": item.session_id == current_session_id,
             "created_at": item.created_at.isoformat(),
             "expires_at": item.expires_at.isoformat()}
            for item in repository.list_user_sessions(db, user_id)
        ]}

    @scoped.post("/sessions/revoke-others")
    def revoke_other_sessions(request: Request, _csrf: Annotated[None, Depends(require_csrf)],
                              db: Session = Depends(session_dependency)):
        user_id, current_session_id = _session_identity(request, db)
        if user_id is None:
            raise HTTPException(status_code=401, detail="Требуется вход")
        revoked = repository.revoke_other_sessions(db, user_id, current_session_id)
        return {"revoked": revoked, "current_session_preserved": True}

    @scoped.post("/logout")
    def logout(request: Request, response: Response,
               _csrf: Annotated[None, Depends(require_csrf)],
               db: Session = Depends(session_dependency)):
        _user_id, session_id = _session_identity(request, db)
        if session_id:
            repository.revoke_auth_session(db, session_id)
        settings = request.app.state.settings
        response.delete_cookie(settings.session_cookie_name, path="/", secure=settings.cookie_secure,
                               httponly=True, samesite="lax")
        return {"authenticated": False}

    return scoped
