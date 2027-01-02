from sqlalchemy import and_, or_, select
from sqlalchemy.orm import Session

from ..identity.models import User
from .models import Birthday


def _visible_scope(family_id: int | None, user_id: int, owner_id: int, guest: bool):
    personal_scope = and_(
        Birthday.family_id.is_(None),
        Birthday.workspace_owner_id == owner_id,
    )
    scope = personal_scope if family_id is None else or_(
        Birthday.family_id == family_id,
        personal_scope,
    )
    if guest:
        return and_(scope, Birthday.is_shared.is_(True))
    return and_(scope, or_(Birthday.is_shared.is_(True), Birthday.owner_id == user_id))


def list_visible(
    db: Session, family_id: int | None, user_id: int,
    workspace_owner_id: int, guest: bool = False,
) -> list[Birthday]:
    query = select(Birthday).where(
        _visible_scope(family_id, user_id, workspace_owner_id, guest)
    )
    return list(db.scalars(query.order_by(Birthday.person_name.asc(), Birthday.id.asc())).all())


def get_visible(
    db: Session, family_id: int | None, birthday_id: int, user_id: int,
    workspace_owner_id: int, guest: bool = False,
) -> Birthday | None:
    return db.scalar(select(Birthday).where(
        Birthday.id == birthday_id,
        _visible_scope(family_id, user_id, workspace_owner_id, guest),
    ))


def save(db: Session, item: Birthday) -> Birthday:
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


def delete(db: Session, item: Birthday) -> None:
    db.delete(item)
    db.commit()
