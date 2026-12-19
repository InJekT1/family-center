from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from .models import AuthSession, User


def get_user_by_id(db: Session, user_id: int) -> User | None:
    return db.scalar(select(User).where(User.id == user_id))


def get_user_by_username(db: Session, username: str) -> User | None:
    normalized = (username or "").strip()
    if not normalized:
        return None
    return db.scalar(select(User).where(User.username == normalized))


def add_auth_session(db: Session, session_id: str, user_id: int,
                     created_at: datetime, expires_at: datetime) -> AuthSession:
    record = AuthSession(session_id=session_id, user_id=user_id,
                         created_at=created_at, expires_at=expires_at)
    db.add(record)
    db.commit()
    return record


def get_active_auth_session(db: Session, session_id: str, user_id: int,
                             now: datetime | None = None) -> AuthSession | None:
    current = now or datetime.utcnow()
    return db.scalar(select(AuthSession).where(
        AuthSession.session_id == session_id,
        AuthSession.user_id == user_id,
        AuthSession.revoked_at.is_(None),
        AuthSession.expires_at > current,
    ))


def revoke_auth_session(db: Session, session_id: str,
                        now: datetime | None = None) -> bool:
    record = db.get(AuthSession, session_id)
    if record is None or record.revoked_at is not None:
        return False
    record.revoked_at = now or datetime.utcnow()
    db.commit()
    return True
