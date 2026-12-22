import secrets

from fastapi import HTTPException
from sqlalchemy.orm import Session

from ...core.permissions import belongs_to_family
from ..identity.models import User
from . import repository
from .models import Family


def get_family_overview(db: Session, user: User) -> dict | None:
    """Return family data without exposing credentials or private member settings."""
    family_id = getattr(user, "family_id", None)
    if not family_id or not belongs_to_family(user, family_id):
        return None
    family = repository.get_family(db, family_id)
    if family is None:
        return None
    members = repository.list_members(db, family_id)
    result = {
        "id": family.id,
        "name": family.name,
        "members": [
            {"id": member.id, "display_name": member.display_name, "role": member.role}
            for member in members
        ],
        "is_admin": bool(user.is_admin),
    }
    if user.is_admin:
        result["invite_code"] = family.invite_code
    return result


def create_family(db: Session, user: User, name: str) -> dict:
    if user.family_id:
        raise HTTPException(status_code=409, detail="Вы уже состоите в семье")
    family = Family(name=name.strip(), invite_code=secrets.token_hex(16).upper())
    db.add(family)
    db.flush()
    user.family_id = family.id
    user.is_admin = True
    db.commit()
    db.refresh(user)
    return get_family_overview(db, user)


def update_family_name(db: Session, user: User, name: str) -> dict:
    family = _require_admin_family(db, user)
    family.name = name.strip()
    db.commit()
    db.refresh(family)
    return get_family_overview(db, user)


def rotate_invite_code(db: Session, user: User) -> dict:
    family = _require_admin_family(db, user)
    family.invite_code = secrets.token_hex(16).upper()
    db.commit()
    db.refresh(family)
    return get_family_overview(db, user)


def join_family(db: Session, user: User, invite_code: str) -> dict:
    code = invite_code.strip()
    if not code:
        raise HTTPException(status_code=422, detail="Введите код приглашения")
    family = repository.get_family_by_invite_code(db, code)
    if family is None:
        raise HTTPException(status_code=404, detail="Семья с таким кодом не найдена")
    if user.family_id and user.family_id != family.id:
        raise HTTPException(
            status_code=409,
            detail="Вы уже состоите в другой семье. Сначала необходимо решить вопрос с текущим членством.",
        )
    if user.family_id == family.id:
        return get_family_overview(db, user)
    user.family_id = family.id
    user.is_admin = False
    db.commit()
    db.refresh(user)
    return get_family_overview(db, user)


def remove_member(db: Session, user: User, member_id: int) -> dict:
    """Allow a family administrator to remove a non-admin member."""
    family = _require_admin_family(db, user)
    if member_id == user.id:
        raise HTTPException(status_code=409, detail="Нельзя удалить себя из семьи")
    member = repository.get_member(db, family.id, member_id)
    if member is None:
        raise HTTPException(status_code=404, detail="Участник семьи не найден")
    if member.is_admin:
        raise HTTPException(status_code=409, detail="Нельзя удалить администратора семьи")
    member.family_id = None
    member.is_admin = False
    db.commit()
    db.refresh(user)
    return get_family_overview(db, user)


def _require_admin_family(db: Session, user: User):
    if not user.family_id or not belongs_to_family(user, user.family_id):
        raise HTTPException(status_code=409, detail="Вы пока не состоите в семье")
    if not user.is_admin:
        raise HTTPException(status_code=403, detail="Изменять настройки семьи может только администратор")
    family = repository.get_family(db, user.family_id)
    if family is None:
        raise HTTPException(status_code=404, detail="Семья не найдена")
    return family
