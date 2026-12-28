from datetime import date

from fastapi import HTTPException
from sqlalchemy.orm import Session

from ...core.workspaces import workspace_owner_id
from ..identity.models import User
from . import repository
from .models import Birthday
from .schemas import BirthdayCreate, BirthdayUpdate


def _next_occurrence(birth_date: str, today: date) -> date:
    born = date.fromisoformat(birth_date)
    month, day = born.month, born.day
    if month == 2 and day == 29 and not _is_leap(today.year):
        day = 28
    candidate = date(today.year, month, day)
    if candidate < today:
        year = today.year + 1
        if month == 2 and day == 29 and not _is_leap(year):
            day = 28
        candidate = date(year, month, day)
    return candidate


def _is_leap(year: int) -> bool:
    return year % 4 == 0 and (year % 100 != 0 or year % 400 == 0)


def list_birthdays(db: Session, user: User, today: date | None = None) -> list[dict]:
    reference = today or date.today()
    items = repository.list_visible(
        db, user.family_id, user.id, workspace_owner_id(user),
        guest=bool(getattr(user, "workspace_is_guest", False)),
    )
    result = []
    for item in items:
        next_date = _next_occurrence(item.birth_date, reference)
        row = serialize_birthday(item, next_date)
        row["is_owner"] = item.owner_id == user.id
        row["days_until"] = (next_date - reference).days
        result.append(row)
    return sorted(result, key=lambda row: (row["next_date"], row["person_name"].casefold(), row["id"]))


def create_birthday(db: Session, user: User, payload: BirthdayCreate) -> dict:
    if getattr(user, "workspace_is_guest", False) and not payload.is_shared:
        raise HTTPException(status_code=422, detail="В общем пространстве гостю доступны только общие дни рождения")
    item = Birthday(
        family_id=user.family_id,
        workspace_owner_id=workspace_owner_id(user) if user.family_id is None else None,
        owner_id=user.id, person_name=payload.person_name, birth_date=payload.birth_date,
        gift_ideas=payload.gift_ideas.strip(),
        is_shared=(payload.is_shared if user.family_id is not None or "is_shared" in payload.model_fields_set else False),
    )
    result = serialize_birthday(repository.save(db, item))
    result["is_owner"] = True
    return result


def update_birthday(db: Session, user: User, birthday_id: int, payload: BirthdayUpdate) -> dict:
    item = _get_editable(db, user, birthday_id)
    if getattr(user, "workspace_is_guest", False) and not payload.is_shared:
        raise HTTPException(status_code=422, detail="В общем пространстве гостю доступны только общие дни рождения")
    item.person_name = payload.person_name
    item.birth_date = payload.birth_date
    item.gift_ideas = payload.gift_ideas.strip()
    item.is_shared = payload.is_shared
    result = serialize_birthday(repository.save(db, item))
    result["is_owner"] = item.owner_id == user.id
    return result


def delete_birthday(db: Session, user: User, birthday_id: int) -> None:
    item = _get_editable(db, user, birthday_id)
    repository.delete(db, item)


def serialize_birthday(item: Birthday, next_date: date | None = None) -> dict:
    result = {
        "id": item.id,
        "person_name": item.person_name,
        "birth_date": item.birth_date,
        "gift_ideas": item.gift_ideas,
        "is_shared": item.is_shared,
        "is_owner": False,
    }
    if next_date is not None:
        result["next_date"] = next_date.isoformat()
    return result


def _get_editable(db: Session, user: User, birthday_id: int) -> Birthday:
    item = repository.get_visible(
        db, user.family_id, birthday_id, user.id, workspace_owner_id(user),
        guest=bool(getattr(user, "workspace_is_guest", False)),
    )
    if item is None:
        raise HTTPException(status_code=404, detail="День рождения не найден")
    if item.owner_id != user.id and not (
        getattr(user, "workspace_is_owner", False) or user.is_admin
    ):
        raise HTTPException(status_code=403, detail="Изменять эту запись может её автор или владелец пространства")
    return item
