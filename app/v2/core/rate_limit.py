"""Database-backed throttling for authentication endpoints."""
from __future__ import annotations

import hashlib
import hmac
from datetime import datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..modules.identity.models import LoginAttempt

MAX_FAILED_ATTEMPTS = 5
WINDOW_SECONDS = 15 * 60
LOCK_SECONDS = 15 * 60


def login_key(username: str, client_host: str | None, secret: str) -> str:
    """Create a non-reversible key; raw usernames and IPs are never stored."""
    normalized = (username or "").strip().casefold()
    raw = f"{normalized}\0{client_host or 'unknown'}".encode("utf-8")
    return hmac.new(secret.encode("utf-8"), raw, hashlib.sha256).hexdigest()


def blocked_until(db: Session, key: str, now: datetime | None = None) -> datetime | None:
    current = now or datetime.utcnow()
    record = db.scalar(select(LoginAttempt).where(LoginAttempt.key == key))
    if record is None:
        return None
    if record.blocked_until and record.blocked_until > current:
        return record.blocked_until
    if current - record.window_started_at >= timedelta(seconds=WINDOW_SECONDS):
        db.delete(record)
        db.commit()
    return None


def record_failure(db: Session, key: str, now: datetime | None = None) -> datetime | None:
    current = now or datetime.utcnow()
    record = db.scalar(select(LoginAttempt).where(LoginAttempt.key == key))
    if record is None:
        record = LoginAttempt(
            key=key, failed_attempts=1, window_started_at=current,
            blocked_until=None, updated_at=current,
        )
        db.add(record)
    elif current - record.window_started_at >= timedelta(seconds=WINDOW_SECONDS):
        record.failed_attempts = 1
        record.window_started_at = current
        record.blocked_until = None
    else:
        record.failed_attempts += 1
    if record.failed_attempts >= MAX_FAILED_ATTEMPTS:
        record.blocked_until = current + timedelta(seconds=LOCK_SECONDS)
    record.updated_at = current
    db.commit()
    return record.blocked_until


def clear_failures(db: Session, key: str) -> None:
    record = db.scalar(select(LoginAttempt).where(LoginAttempt.key == key))
    if record is not None:
        db.delete(record)
        db.commit()
