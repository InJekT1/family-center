from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..identity.models import User
from ..family.models import WorkspaceAccess
from ..tasks import repository as task_repository
from ..tasks.service import serialize_tasks
from . import repository
from .models import CalendarEvent
from .recurrence import next_occurrence
from .schemas import EventCreate, EventUpdate

def _workspace_owner_id(user: User) -> int | None:
    """Return the data-space owner for personal rows; family rows stay family-scoped."""
    return getattr(user, "workspace_owner_id", user.id) if user.family_id is None else None


def _repository_scope_user_id(user: User) -> int:
    """Use the selected workspace owner for family and legacy personal rows."""
    return int(getattr(user, "workspace_owner_id", user.id) or user.id)


def _include_private_events(user: User) -> bool:
    return not bool(getattr(user, "workspace_is_guest", False))


def _can_manage_event(user: User, event: CalendarEvent) -> bool:
    if event.created_by == user.id:
        return True
    if getattr(user, "workspace_is_guest", False):
        return False
    return bool(getattr(user, "workspace_is_owner", False) or user.is_admin)



def _allowed_ids(event: CalendarEvent) -> set[int]:
    return {int(value) for value in (event.allowed_users or "").split(",") if value.strip().isdigit()}


def can_view_event(event: CalendarEvent, user: User) -> bool:
    selected_owner_id = int(getattr(user, "workspace_owner_id", user.id) or user.id)
    if event.family_id is None:
        if event.workspace_owner_id != selected_owner_id:
            return False
        if getattr(user, "workspace_is_guest", False):
            return bool(event.is_shared and (not _allowed_ids(event) or user.id in _allowed_ids(event)))
        return bool(event.created_by == user.id or event.is_shared)
    if user.family_id is None:
        return False
    if getattr(user, "workspace_is_guest", False):
        allowed = _allowed_ids(event)
        return bool(
            event.family_id == user.family_id and event.is_shared
            and (
                event.created_by == user.id
                or not allowed
                or user.id in allowed
            )
        )
    return bool(user.family_id == event.family_id and (
        event.created_by == user.id or user.is_admin
        or getattr(user, "workspace_is_owner", False)
        or (user.id in _allowed_ids(event) if _allowed_ids(event) else event.is_shared)
    ))


def _validate_members(db: Session, user: User, user_ids: list[int]) -> None:
    if not user_ids:
        return
    owner_id = int(getattr(user, "workspace_owner_id", user.id) or user.id)
    allowed_ids = {owner_id}
    if user.family_id is not None and not getattr(user, "workspace_is_guest", False):
        allowed_ids.update(repository.family_member_ids(db, user.family_id, user_ids))
    allowed_ids.update(db.scalars(select(WorkspaceAccess.member_id).where(
        WorkspaceAccess.owner_id == owner_id,
        WorkspaceAccess.is_active.is_(True),
        WorkspaceAccess.member_id.in_(user_ids),
    )).all())
    if not set(user_ids).issubset(allowed_ids):
        raise ValueError("В списке доступа есть пользователь не из этого пространства")


def list_family_events(db: Session, user: User, from_at: datetime | None = None,
                       to_at: datetime | None = None) -> list[CalendarEvent]:
    return [
        event for event in repository.list_events(db, user.family_id, from_at, to_at, _repository_scope_user_id(user), _include_private_events(user))
        if can_view_event(event, user)
    ]


def _agenda_sort_key(item: dict) -> tuple[datetime, str, int]:
    raw_value = item.get("starts_at")
    if not raw_value:
        return (datetime.max.replace(tzinfo=timezone.utc), item["item_type"], item["source_id"])
    try:
        value = datetime.fromisoformat(raw_value.replace("Z", "+00:00"))
        # API timestamps without an offset are treated as UTC for deterministic
        # ordering when mixed with explicitly offset timestamps.
        if value.tzinfo is None:
            value = value.replace(tzinfo=timezone.utc)
        else:
            value = value.astimezone(timezone.utc)
    except (TypeError, ValueError):
        value = datetime.max.replace(tzinfo=timezone.utc)
    return (value, item["item_type"], item["source_id"])


def list_agenda(db: Session, user: User, from_at: datetime | None = None,
                to_at: datetime | None = None, include_completed: bool = True,
                item_type: str = "all", include_undated: bool = False) -> dict:
    events = [serialize_event(event) for event in list_family_events(db, user, from_at, to_at)]
    if not include_completed:
        events = [event for event in events if not event["is_completed"]]
    tasks = serialize_tasks(
        task_repository.list_calendar_tasks(
            db, user.family_id, _repository_scope_user_id(user), from_at, to_at, include_completed, include_undated,
            not bool(getattr(user, "workspace_is_guest", False)),
        ), db
    )
    progress = task_repository.get_subtask_progress(
        db, user.family_id, _repository_scope_user_id(user),
        [task["id"] for task in tasks if task["parent_task_id"] is None],
        not bool(getattr(user, "workspace_is_guest", False)),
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
    items = sorted(event_items + task_items, key=_agenda_sort_key)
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
    if getattr(user, "workspace_is_guest", False) and not payload.is_shared:
        raise ValueError("В общем пространстве гостю можно создавать только общие события")
    _validate_members(db, user, payload.allowed_user_ids)
    event = CalendarEvent(
        family_id=user.family_id, workspace_owner_id=_workspace_owner_id(user),
        created_by=user.id, title=payload.title.strip(),
        notes=payload.notes.strip(), starts_at=payload.starts_at, ends_at=payload.ends_at,
        all_day=payload.all_day, repeat_interval=payload.repeat_interval,
        custom_next_at=payload.custom_next_at, is_shared=payload.is_shared,
        allowed_users=",".join(str(uid) for uid in payload.allowed_user_ids),
    )
    return repository.save_event(db, event)


def duplicate_event(db: Session, user: User, event_id: int) -> CalendarEvent | None:
    source = repository.get_event(db, user.family_id, event_id, _repository_scope_user_id(user), _include_private_events(user))
    if source is None or not can_view_event(source, user):
        return None
    if not _can_manage_event(user, source):
        raise PermissionError("Дублировать событие может его автор или администратор семьи")
    duplicate = CalendarEvent(
        family_id=source.family_id, workspace_owner_id=source.workspace_owner_id,
        created_by=user.id, title=source.title,
        notes=source.notes, starts_at=source.starts_at, ends_at=source.ends_at,
        all_day=source.all_day, repeat_interval="once",
        custom_next_at=None, is_shared=source.is_shared,
        allowed_users=source.allowed_users, is_completed=False,
    )
    return repository.save_event(db, duplicate)


def update_event(db: Session, user: User, event_id: int, payload: EventUpdate,
                scope: str = "all") -> CalendarEvent | None:
    if scope not in {"single", "following", "all"}:
        raise ValueError("Недопустимая область изменения серии")
    event = repository.get_event(db, user.family_id, event_id, _workspace_owner_id(user), _include_private_events(user))
    if event is None or not can_view_event(event, user):
        return None
    if not _can_manage_event(user, event):
        raise PermissionError("Изменять событие может его автор или администратор семьи")
    root_id = event.recurrence_root_id or event.id
    series = repository.list_series(db, user.family_id, root_id, _repository_scope_user_id(user), _include_private_events(user))
    changes = payload.model_dump(exclude_unset=True)
    if "allowed_user_ids" in changes:
        _validate_members(db, user, changes["allowed_user_ids"])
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
    if scope == "single":
        if event.repeat_interval != "once" and not event.is_completed:
            later = [item for item in series if item.id != event.id and item.starts_at > event.starts_at]
            if not later:
                _create_next_event(db, event)
        targets = [event]
        changes["repeat_interval"] = "once"
        changes["custom_next_at"] = None
    elif scope == "following":
        targets = [item for item in series if item.starts_at >= event.starts_at]
    else:
        targets = series
    new_start = changes.get("starts_at")
    start_delta = new_start - event.starts_at if new_start is not None else None
    new_end = changes.get("ends_at")
    end_delta = None
    if "ends_at" in changes and new_end is not None and event.ends_at is not None:
        try:
            end_delta = new_end - event.ends_at
        except TypeError as exc:
            raise ValueError("Даты события должны использовать совместимые часовые пояса") from exc
    for target in targets:
        if start_delta is not None:
            target.starts_at = target.starts_at + start_delta
            if target.ends_at is not None:
                target.ends_at = target.ends_at + start_delta
            if target.custom_next_at is not None and "custom_next_at" not in changes:
                target.custom_next_at = target.custom_next_at + start_delta
        if "ends_at" in changes:
            if target.id == event.id:
                target.ends_at = new_end
            elif new_end is None:
                target.ends_at = None
            elif end_delta is not None and target.ends_at is not None and start_delta is None:
                target.ends_at = target.ends_at + end_delta
        for field, value in changes.items():
            if field in {"starts_at", "ends_at"}:
                continue
            if field in {"title", "notes"} and value is not None:
                value = value.strip()
            setattr(target, field, value)
        target.updated_at = datetime.utcnow()
        db.add(target)
    db.commit()
    db.refresh(event)
    return event


def _create_next_event(db: Session, event: CalendarEvent) -> CalendarEvent | None:
    following = next_occurrence(event.starts_at, event.repeat_interval, event.custom_next_at)
    if following is None:
        return None
    duration = event.ends_at - event.starts_at if event.ends_at else None
    root_id = event.recurrence_root_id or event.id
    next_event = CalendarEvent(
        family_id=event.family_id, workspace_owner_id=event.workspace_owner_id,
        created_by=event.created_by,
        title=event.title, notes=event.notes, starts_at=following,
        ends_at=following + duration if duration else None,
        all_day=event.all_day,
        repeat_interval="once" if event.repeat_interval == "custom" else event.repeat_interval,
        custom_next_at=None, is_shared=event.is_shared,
        allowed_users=event.allowed_users, is_completed=False,
        recurrence_root_id=root_id,
    )
    db.add(next_event)
    return next_event



def _apply_event_completion(db: Session, event: CalendarEvent) -> None:
    """Complete one occurrence and queue the next one without committing."""
    if event.is_completed:
        return
    if event.repeat_interval == "once":
        event.is_completed = True
    else:
        event.is_completed = True
        _create_next_event(db, event)
    event.updated_at = datetime.utcnow()


def complete_event(db: Session, user: User, event_id: int) -> CalendarEvent | None:
    event = repository.get_event(db, user.family_id, event_id, _workspace_owner_id(user), _include_private_events(user))
    if event is None or not can_view_event(event, user):
        return None
    _apply_event_completion(db, event)
    return repository.save_event(db, event)


def complete_events_batch(db: Session, user: User, event_ids: list[int]) -> list[dict] | None:
    events = [repository.get_event(db, user.family_id, event_id, _workspace_owner_id(user), _include_private_events(user)) for event_id in event_ids]
    if any(event is None or not can_view_event(event, user) for event in events):
        return None
    try:
        for event in events:
            _apply_event_completion(db, event)
            db.add(event)
        db.commit()
        for event in events:
            db.refresh(event)
    except Exception:
        db.rollback()
        raise
    return [serialize_event(event) for event in events]


def delete_events_batch(db: Session, user: User, event_ids: list[int]) -> int | None:
    events = [repository.get_event(db, user.family_id, event_id, _workspace_owner_id(user), _include_private_events(user)) for event_id in event_ids]
    if any(event is None or not can_view_event(event, user) for event in events):
        return None
    if any(not _can_manage_event(user, event) for event in events):
        raise PermissionError("Удалить все выбранные события может только их автор или администратор семьи")
    try:
        for event in events:
            db.delete(event)
        db.commit()
    except Exception:
        db.rollback()
        raise
    return len(events)


def get_event_series(db: Session, user: User, event_id: int) -> list[dict] | None:
    event = repository.get_event(db, user.family_id, event_id, _workspace_owner_id(user), _include_private_events(user))
    if event is None or not can_view_event(event, user):
        return None
    root_id = event.recurrence_root_id or event.id
    series = repository.list_series(db, user.family_id, root_id, _workspace_owner_id(user), _include_private_events(user))
    return [serialize_event(item) for item in series if can_view_event(item, user)]


def remove_event(db: Session, user: User, event_id: int, scope: str = "single") -> bool:
    if scope not in {"single", "following", "all"}:
        raise ValueError("Недопустимая область удаления серии")
    event = repository.get_event(db, user.family_id, event_id, _workspace_owner_id(user), _include_private_events(user))
    if event is None or not can_view_event(event, user):
        return False
    if not _can_manage_event(user, event):
        raise PermissionError("Удалить событие может его автор или владелец пространства")
    root_id = event.recurrence_root_id or event.id
    series = repository.list_series(db, user.family_id, root_id, _workspace_owner_id(user), _include_private_events(user))
    if scope == "single":
        targets = [event]
        # Removing an uncompleted recurring occurrence means "skip this one",
        # not "silently terminate the series". Materialize its successor first.
        if event.repeat_interval != "once" and not event.is_completed:
            later_occurrences = [
                item for item in series
                if item.id != event.id and item.starts_at > event.starts_at
            ]
            if not later_occurrences:
                next_event = _create_next_event(db, event)
                # If the deleted occurrence is the root, promote its successor
                # to a new root so the self-reference never points at a deleted row.
                if next_event is not None and event.id == root_id:
                    next_event.recurrence_root_id = None
                if next_event is not None:
                    db.add(next_event)
    elif scope == "following":
        targets = [item for item in series if item.starts_at >= event.starts_at]
    else:
        targets = series
    if any(not _can_manage_event(user, item) for item in targets):
        raise PermissionError("Удалить выбранную часть серии может только её автор или администратор семьи")
    remaining = [item for item in series if item not in targets]
    if remaining and any(item.id == root_id for item in targets):
        new_root = min(remaining, key=lambda item: (item.starts_at, item.id))
        new_root.recurrence_root_id = None
        for item in remaining:
            if item.id != new_root.id:
                item.recurrence_root_id = new_root.id
            db.add(item)
    try:
        for item in targets:
            db.delete(item)
        db.commit()
    except Exception:
        # Recurrence edits can touch several rows and may also materialize a
        # successor. On failure, roll the entire series operation back so the
        # request-scoped session is safe to reuse and no partial delete leaks.
        db.rollback()
        raise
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
        "recurrence_root_id": event.recurrence_root_id,
    }
