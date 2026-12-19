from sqlalchemy import select
from sqlalchemy.orm import Session

from .models import Family
from ..identity.models import User


def get_family(db: Session, family_id: int) -> Family | None:
    return db.scalar(select(Family).where(Family.id == family_id))


def get_member(db: Session, family_id: int, user_id: int) -> User | None:
    return db.scalar(
        select(User).where(User.id == user_id, User.family_id == family_id)
    )


def list_members(db: Session, family_id: int) -> list[User]:
    return list(
        db.scalars(
            select(User)
            .where(User.family_id == family_id)
            .order_by(User.id.asc())
        ).all()
    )
