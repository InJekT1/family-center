from datetime import datetime

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from ...core.database import Base


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    username: Mapped[str] = mapped_column(String(120), nullable=False, unique=True, index=True)
    display_name: Mapped[str] = mapped_column(String(160), nullable=False, default="")
    # Keep the legacy column name and hash payload so accounts can be migrated without resets.
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    family_id: Mapped[int | None] = mapped_column(ForeignKey("families.id"), nullable=True, index=True)
    is_admin: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    role: Mapped[str] = mapped_column(String(32), nullable=False, default="close_circle")
    birth_date: Mapped[str] = mapped_column(String(10), nullable=False, default="")
    gender: Mapped[str] = mapped_column(String(1), nullable=False, default="M")
    theme: Mapped[str] = mapped_column(String(12), nullable=False, default="dark")

    show_budget: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    show_shopping: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    show_tasks: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    show_auto: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    show_english: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    show_chat: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    show_health: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    show_recipes: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    show_bdays: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    show_storage: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    last_seen: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    push_enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    mute_until: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    show_statuses: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    salary_day: Mapped[int | None] = mapped_column(Integer, nullable=True)

    weather_city: Mapped[str | None] = mapped_column(String(120), nullable=True, default="Москва")
    weather_lat: Mapped[float | None] = mapped_column(Float, nullable=True, default=55.7558)
    weather_lon: Mapped[float | None] = mapped_column(Float, nullable=True, default=37.6173)
    weather_alerts_enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    last_weather_alert_key: Mapped[str | None] = mapped_column(String(80), nullable=True)


class AuthSession(Base):
    __tablename__ = "auth_sessions"

    session_id: Mapped[str] = mapped_column(String(128), primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, index=True)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)


class LoginAttempt(Base):
    __tablename__ = "login_attempts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    key: Mapped[str] = mapped_column(String(64), nullable=False, unique=True, index=True)
    failed_attempts: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    window_started_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    blocked_until: Mapped[datetime | None] = mapped_column(DateTime, nullable=True, index=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
