from datetime import datetime

from sqlalchemy.orm import Session

from ..identity.models import User
from . import repository
from .models import CalendarEvent
from .schemas import EventCreate, EventUpdate


def list_family_events(db: Session, user: User, from_at: datetime | None = None,
                       to_at: datetime | None = None) -> list[CalendarEvent]:
    if not user.family_id:
        return []
    return repository.list_events(db, user.family_id, from_at, to_at)


def create_event(db: Session, user: User, payload: EventCreate) -> CalendarEvent:
    if not user.family_id:
        raise ValueError("Пользователь не состоит в семье")
    event = CalendarEvent(
        family_id=user.family_id, created_by=user.id, title=payload.title.strip(),
        notes=payload.notes.strip(), starts_at=payload.starts_at, ends_at=payload.ends_at,
        all_day=payload.all_day,
    )
    return repository.save_event(db, event)


def update_event(db: Session, user: User, event_id: int, payload: EventUpdate) -> CalendarEvent | None:
    if not user.family_id:
        return None
    event = repository.get_event(db, user.family_id, event_id)
    if event is None:
        return None
    changes = payload.model_dump(exclude_unset=True)
    start = changes.get("starts_at", event.starts_at)
    end = changes.get("ends_at", event.ends_at)
    if start is not None and end is not None:
        try:
            invalid_range = end < start
        except TypeError as exc:
            raise ValueError("Даты события должны использовать совместимые часовые пояса") from exc
        if invalid_range:
            raise ValueError("Окончание события не может быть раньше начала")
    for field, value in changes.items():
        if field in {"title", "notes"} and value is not None:
            value = value.strip()
        setattr(event, field, value)
    event.updated_at = datetime.utcnow()
    return repository.save_event(db, event)


def remove_event(db: Session, user: User, event_id: int) -> bool:
    if not user.family_id:
        return False
    event = repository.get_event(db, user.family_id, event_id)
    if event is None:
        return False
    repository.delete_event(db, event)
    return True


def serialize_event(event: CalendarEvent) -> dict:
    return {
        "id": event.id, "title": event.title, "notes": event.notes,
        "starts_at": event.starts_at.isoformat(),
        "ends_at": event.ends_at.isoformat() if event.ends_at else None,
        "all_day": event.all_day,
    }
