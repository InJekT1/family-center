from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from ..identity.models import User
from .models import Birthday


def list_visible(db: Session, family_id: int, user_id: int) -> list[Birthday]:
    query = select(Birthday).where(
        Birthday.family_id == family_id,
        or_(Birthday.is_shared.is_(True), Birthday.owner_id == user_id),
    )
    return list(db.scalars(query.order_by(Birthday.person_name.asc(), Birthday.id.asc())).all())


def get_for_family(db: Session, family_id: int, birthday_id: int) -> Birthday | None:
    return db.scalar(select(Birthday).where(
        Birthday.id == birthday_id, Birthday.family_id == family_id
    ))


def save(db: Session, item: Birthday) -> Birthday:
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


def delete(db: Session, item: Birthday) -> None:
    db.delete(item)
    db.commit()
