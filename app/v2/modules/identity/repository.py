from sqlalchemy import select
from sqlalchemy.orm import Session

from .models import User


def get_user_by_id(db: Session, user_id: int) -> User | None:
    return db.scalar(select(User).where(User.id == user_id))


def get_user_by_username(db: Session, username: str) -> User | None:
    normalized = (username or "").strip()
    if not normalized:
        return None
    return db.scalar(select(User).where(User.username == normalized))
