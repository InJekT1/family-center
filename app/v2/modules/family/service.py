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
        "has_family": True,
        "id": family.id,
        "name": family.name,
        "members": [
            {"id": member.id, "display_name": member.display_name, "role": member.role,
             "is_admin": bool(member.is_admin)}
            for member in members
        ],
        "is_admin": bool(user.is_admin),
        "current_user_id": user.id,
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
    from ..finance.account_service import ensure_shopping_funds
    ensure_shopping_funds(db, user)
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
    # Invite codes are generated uppercase; normalize user input for case-insensitive entry.
    code = invite_code.strip().upper()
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
    from ..finance.account_service import ensure_shopping_funds
    ensure_shopping_funds(db, user)
    return get_family_overview(db, user)


def transfer_admin(db: Session, user: User, member_id: int) -> dict:
    _require_admin_family(db, user)
    if member_id == user.id:
        raise HTTPException(status_code=422, detail="Вы уже являетесь администратором")
    target = repository.get_member(db, user.family_id, member_id)
    if target is None:
        raise HTTPException(status_code=404, detail="Участник семьи не найден")
    if target.is_admin:
        raise HTTPException(status_code=409, detail="Этот участник уже администратор")
    target.is_admin = True
    user.is_admin = False
    db.commit()
    db.refresh(user)
    return get_family_overview(db, user)


def grant_admin(db: Session, user: User, member_id: int) -> dict:
    _require_admin_family(db, user)
    if member_id == user.id:
        raise HTTPException(status_code=422, detail="Вы уже являетесь администратором")
    target = repository.get_member(db, user.family_id, member_id)
    if target is None:
        raise HTTPException(status_code=404, detail="Участник семьи не найден")
    if target.is_admin:
        raise HTTPException(status_code=409, detail="Этот участник уже администратор")
    target.is_admin = True
    db.commit()
    return get_family_overview(db, user)


def revoke_admin(db: Session, user: User, member_id: int) -> dict:
    _require_admin_family(db, user)
    if member_id == user.id:
        raise HTTPException(status_code=409, detail="Нельзя снять собственные права этим способом")
    target = repository.get_member(db, user.family_id, member_id)
    if target is None:
        raise HTTPException(status_code=404, detail="Участник семьи не найден")
    if not target.is_admin:
        raise HTTPException(status_code=409, detail="Участник не является администратором")
    target.is_admin = False
    db.commit()
    return get_family_overview(db, user)


def remove_member(db: Session, user: User, member_id: int) -> dict:
    _require_admin_family(db, user)
    if member_id == user.id:
        raise HTTPException(status_code=409, detail="Нельзя исключить самого себя")
    target = repository.get_member(db, user.family_id, member_id)
    if target is None:
        raise HTTPException(status_code=404, detail="Участник семьи не найден")
    if target.is_admin:
        raise HTTPException(status_code=409, detail="Сначала передайте права администратора")
    from ..finance.models import FinanceIncomeSchedule
    db.query(FinanceIncomeSchedule).filter(
        FinanceIncomeSchedule.family_id == user.family_id,
        FinanceIncomeSchedule.user_id == target.id,
    ).delete(synchronize_session=False)
    target.family_id = None
    target.salary_day = None
    target.is_admin = False
    db.commit()
    return {"removed": True, "member_id": member_id}


def _require_admin_family(db: Session, user: User):
    if not user.family_id or not belongs_to_family(user, user.family_id):
        raise HTTPException(status_code=409, detail="Вы пока не состоите в семье")
    if not user.is_admin:
        raise HTTPException(status_code=403, detail="Изменять настройки семьи может только администратор")
    family = repository.get_family(db, user.family_id)
    if family is None:
        raise HTTPException(status_code=404, detail="Семья не найдена")
    return family


def leave_family(db: Session, user: User) -> dict:
    """Allow a regular member to leave; admins must transfer ownership first."""
    if not user.family_id:
        raise HTTPException(status_code=409, detail="Вы не состоите в семье")
    if user.is_admin:
        raise HTTPException(
            status_code=409,
            detail="Перед выходом передайте права администратора другому участнику",
        )
    family_id = user.family_id
    from ..finance.models import FinanceIncomeSchedule
    db.query(FinanceIncomeSchedule).filter(
        FinanceIncomeSchedule.family_id == family_id,
        FinanceIncomeSchedule.user_id == user.id,
    ).delete(synchronize_session=False)
    user.family_id = None
    user.salary_day = None
    db.commit()
    return {"left": True, "family_id": family_id}

