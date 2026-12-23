from datetime import datetime, timedelta

from sqlalchemy.orm import Session

from ..identity.models import User
from ..tasks import repository as task_repository
from ..tasks.service import serialize_tasks
from . import repository
from .models import CalendarEvent
from .recurrence import next_occurrence
from .schemas import EventCreate, EventUpdate


def _allowed_ids(event: CalendarEvent) -> set[int]:
    return {int(value) for value in (event.allowed_users or "").split(",") if value.strip().isdigit()}


def can_view_event(event: CalendarEvent, user: User) -> bool:
    return bool(user.family_id == event.family_id and (
        event.created_by == user.id or user.is_admin or (user.id in _allowed_ids(event) if _allowed_ids(event) else event.is_shared)
    ))


def _validate_members(db: Session, family_id: int, user_ids: list[int]) -> None:
    if repository.family_member_ids(db, family_id, user_ids) != set(user_ids):
        raise ValueError("В списке доступа есть участник не из вашей семьи")


def list_family_events(db: Session, user: User, from_at: datetime | None = None,
                       to_at: datetime | None = None) -> list[CalendarEvent]:
    if not user.family_id:
        return []
    return [
        event for event in repository.list_events(db, user.family_id, from_at, to_at)
        if can_view_event(event, user)
    ]


def list_agenda(db: Session, user: User, from_at: datetime | None = None,
                to_at: datetime | None = None, include_completed: bool = True,
                item_type: str = "all", include_undated: bool = False) -> dict:
    if not user.family_id:
        return {"events": [], "tasks": [], "items": []}
    events = [serialize_event(event) for event in list_family_events(db, user, from_at, to_at)]
    if not include_completed:
        events = [event for event in events if not event["is_completed"]]
    tasks = serialize_tasks(
        task_repository.list_calendar_tasks(
            db, user.family_id, user.id, from_at, to_at, include_completed, include_undated
        ), db
    )
    progress = task_repository.get_subtask_progress(
        db, user.family_id, user.id, [task["id"] for task in tasks if task["parent_task_id"] is None]
    )
    for task in tasks:
        if task["parent_task_id"] is None:
            total, completed = progress.get(task["id"], (0, 0))
            task["subtask_count"] = total
            task["completed_subtask_count"] = completed
    event_items = [{
        **event, "item_type": "event", "source_id": event["id"],
        "starts_at": event["starts_at"],
    } for event in events]
    task_items = [{
        **task, "item_type": "task", "source_id": task["id"],
        "starts_at": task["due_at"], "ends_at": None, "all_day": False,
    } for task in tasks]
    items = sorted(event_items + task_items, key=lambda item: (
        item["starts_at"] or "9999-12-31T23:59:59", item["item_type"], item["source_id"]
    ))
    if item_type == "events":
        events, tasks, items = events, [], event_items
    elif item_type == "tasks":
        events, tasks, items = [], tasks, task_items
    now = datetime.now()
    overdue_tasks = undated_tasks = 0
    for task in tasks:
        raw_due = task.get("due_at")
        if not raw_due:
            undated_tasks += 1
            continue
        try:
            due = datetime.fromisoformat(raw_due.replace("Z", "+00:00"))
            reference_now = datetime.now(due.tzinfo) if due.tzinfo else now
            overdue_tasks += int(not task.get("is_completed") and due < reference_now)
        except (TypeError, ValueError):
            continue
    task_open = sum(not bool(item.get("is_completed")) for item in tasks)
    event_open = sum(not bool(item.get("is_completed")) for item in events)
    overdue_events = upcoming_events = 0
    for event in events:
        if event.get("is_completed"):
            continue
        raw_start = event.get("starts_at")
        raw_end = event.get("ends_at") or raw_start
        try:
            start_value = datetime.fromisoformat(raw_start.replace("Z", "+00:00")) if raw_start else None
            end_value = datetime.fromisoformat(raw_end.replace("Z", "+00:00")) if raw_end else None
            if start_value is None or end_value is None:
                continue
            reference = datetime.now(start_value.tzinfo) if start_value.tzinfo else datetime.now()
            end_reference = datetime.now(end_value.tzinfo) if end_value.tzinfo else datetime.now()
            overdue_events += int(end_value < end_reference)
            upcoming_events += int(reference <= start_value <= reference + timedelta(days=7))
        except (TypeError, ValueError):
            continue
    stats = {
        "tasks_total": len(tasks), "tasks_open": task_open,
        "tasks_completed": len(tasks) - task_open, "tasks_overdue": overdue_tasks,
        "tasks_undated": undated_tasks, "events_total": len(events),
        "events_open": event_open, "events_completed": len(events) - event_open,
        "events_overdue": overdue_events, "events_upcoming_7d": upcoming_events,
        "items_total": len(items),
    }
    return {"events": events, "tasks": tasks, "items": items, "stats": stats}


def create_event(db: Session, user: User, payload: EventCreate) -> CalendarEvent:
    if not user.family_id:
        raise ValueError("Пользователь не состоит в семье")
    _validate_members(db, user.family_id, payload.allowed_user_ids)
    event = CalendarEvent(
        family_id=user.family_id, created_by=user.id, title=payload.title.strip(),
        notes=payload.notes.strip(), starts_at=payload.starts_at, ends_at=payload.ends_at,
        all_day=payload.all_day, repeat_interval=payload.repeat_interval,
        custom_next_at=payload.custom_next_at, is_shared=payload.is_shared,
        allowed_users=",".join(str(uid) for uid in payload.allowed_user_ids),
    )
    return repository.save_event(db, event)


def duplicate_event(db: Session, user: User, event_id: int) -> CalendarEvent | None:
    if not user.family_id:
        return None
    source = repository.get_event(db, user.family_id, event_id)
    if source is None or not can_view_event(source, user):
        return None
    if source.created_by != user.id and not user.is_admin:
        raise PermissionError("Дублировать событие может его автор или администратор семьи")
    duplicate = CalendarEvent(
        family_id=user.family_id, created_by=user.id, title=source.title,
        notes=source.notes, starts_at=source.starts_at, ends_at=source.ends_at,
        all_day=source.all_day, repeat_interval=source.repeat_interval,
        custom_next_at=source.custom_next_at, is_shared=source.is_shared,
        allowed_users=source.allowed_users, is_completed=False,
    )
    return repository.save_event(db, duplicate)


def update_event(db: Session, user: User, event_id: int, payload: EventUpdate) -> CalendarEvent | None:
    if not user.family_id:
        return None
    event = repository.get_event(db, user.family_id, event_id)
    if event is None or not can_view_event(event, user):
        return None
    if event.created_by != user.id and not user.is_admin:
        raise PermissionError("Изменять событие может его автор или администратор семьи")
    changes = payload.model_dump(exclude_unset=True)
    if "allowed_user_ids" in changes:
        _validate_members(db, user.family_id, changes["allowed_user_ids"])
        changes["allowed_users"] = ",".join(str(uid) for uid in changes.pop("allowed_user_ids"))
    start = changes.get("starts_at", event.starts_at)
    end = changes.get("ends_at", event.ends_at)
    if start is not None and end is not None:
        try:
            if end < start:
                raise ValueError("Окончание события не может быть раньше начала")
        except TypeError as exc:
            raise ValueError("Даты события должны использовать совместимые часовые пояса") from exc
    interval = changes.get("repeat_interval", event.repeat_interval)
    custom = changes.get("custom_next_at", event.custom_next_at)
    if interval == "custom" and custom is None:
        raise ValueError("Для произвольного повтора укажите следующую дату")
    if interval != "custom" and custom is not None:
        changes.setdefault("custom_next_at", None)
    if custom is not None:
        try:
            if custom <= start:
                raise ValueError("Следующее напоминание должно быть позже текущего")
        except TypeError as exc:
            raise ValueError("Даты события должны использовать совместимые часовые пояса") from exc
    for field, value in changes.items():
        if field in {"title", "notes"} and value is not None:
            value = value.strip()
        setattr(event, field, value)
    event.updated_at = datetime.utcnow()
    return repository.save_event(db, event)


def _apply_event_completion(event: CalendarEvent) -> None:
    """Apply one completion without committing; callers own the transaction."""
    if event.repeat_interval == "once":
        event.is_completed = True
    else:
        following = next_occurrence(event.starts_at, event.repeat_interval, event.custom_next_at)
        if following is None:
            event.is_completed = True
        else:
            duration = event.ends_at - event.starts_at if event.ends_at else None
            event.starts_at = following
            event.ends_at = following + duration if duration else None
            event.is_completed = False
            if event.repeat_interval == "custom":
                event.repeat_interval = "once"
                event.custom_next_at = None
    event.updated_at = datetime.utcnow()


def complete_event(db: Session, user: User, event_id: int) -> CalendarEvent | None:
    if not user.family_id:
        return None
    event = repository.get_event(db, user.family_id, event_id)
    if event is None or not can_view_event(event, user):
        return None
    _apply_event_completion(event)
    return repository.save_event(db, event)


def complete_events_batch(db: Session, user: User, event_ids: list[int]) -> list[dict] | None:
    if not user.family_id:
        return None
    events = [repository.get_event(db, user.family_id, event_id) for event_id in event_ids]
    if any(event is None or not can_view_event(event, user) for event in events):
        return None
    try:
        for event in events:
            _apply_event_completion(event)
            db.add(event)
        db.commit()
        for event in events:
            db.refresh(event)
    except Exception:
        db.rollback()
        raise
    return [serialize_event(event) for event in events]


def delete_events_batch(db: Session, user: User, event_ids: list[int]) -> int | None:
    if not user.family_id:
        return None
    events = [repository.get_event(db, user.family_id, event_id) for event_id in event_ids]
    if any(event is None or not can_view_event(event, user) for event in events):
        return None
    if any(event.created_by != user.id and not user.is_admin for event in events):
        raise PermissionError("Удалить все выбранные события может только их автор или администратор семьи")
    try:
        for event in events:
            db.delete(event)
        db.commit()
    except Exception:
        db.rollback()
        raise
    return len(events)


def remove_event(db: Session, user: User, event_id: int) -> bool:
    if not user.family_id:
        return False
    event = repository.get_event(db, user.family_id, event_id)
    if event is None or not can_view_event(event, user):
        return False
    if event.created_by != user.id and not user.is_admin:
        raise PermissionError("Удалить событие может его автор или администратор семьи")
    repository.delete_event(db, event)
    return True


def serialize_event(event: CalendarEvent) -> dict:
    return {
        "id": event.id, "title": event.title, "notes": event.notes,
        "starts_at": event.starts_at.isoformat(),
        "ends_at": event.ends_at.isoformat() if event.ends_at else None,
        "all_day": event.all_day, "repeat_interval": event.repeat_interval,
        "is_shared": event.is_shared,
        "custom_next_at": event.custom_next_at.isoformat() if event.custom_next_at else None,
        "allowed_user_ids": sorted(_allowed_ids(event)),
        "is_completed": event.is_completed, "created_by": event.created_by,
    }
