from datetime import datetime

from sqlalchemy.orm import Session

from ..calendar.recurrence import next_occurrence
from ..identity.models import User
from . import repository
from .models import Task
from .schemas import TaskBatchComplete, TaskCreate, TaskUpdate


def list_family_tasks(db: Session, user: User, include_completed: bool = True,
                      include_archived: bool = False) -> list[Task]:
    if not user.family_id:
        return []
    return repository.list_tasks(db, user.family_id, user.id, include_completed, include_archived)


def _validate_parent(db: Session, user: User, parent_task_id: int | None,
                     shared: bool, current_task_id: int | None = None) -> Task | None:
    if parent_task_id is None:
        return None
    if not user.family_id:
        raise ValueError("Пользователь не состоит в семье")
    if current_task_id == parent_task_id:
        raise ValueError("Задача не может быть родителем самой себя")
    parent = repository.get_task(db, user.family_id, parent_task_id)
    if parent is None:
        raise ValueError("Родительская задача не найдена в вашей семье")
    if parent.parent_task_id is not None:
        raise ValueError("Допустим только один уровень подзадач")
    if parent.is_shared != shared:
        raise ValueError("Подзадача должна иметь ту же видимость, что и родитель")
    if not (parent.created_by == user.id or parent.is_shared):
        raise ValueError("Нет доступа к родительской задаче")
    return parent


def _validate_recurrence(parent_task_id: int | None, due_at: datetime | None,
                         repeat_interval: str, custom_next_at: datetime | None) -> None:
    if repeat_interval != "once" and due_at is None:
        raise ValueError("Для повторяющейся задачи укажите срок")
    if parent_task_id is not None and repeat_interval != "once":
        raise ValueError("Повторение можно настроить только для родительской задачи")
    if repeat_interval == "custom":
        if custom_next_at is None:
            raise ValueError("Для произвольного повтора укажите следующую дату")
        try:
            if custom_next_at <= due_at:
                raise ValueError("Следующий срок должен быть позже текущего")
        except TypeError as exc:
            raise ValueError("Даты задачи должны использовать совместимые часовые пояса") from exc
    elif custom_next_at is not None:
        raise ValueError("Произвольная дата допустима только для своего интервала")


def create_task(db: Session, user: User, payload: TaskCreate) -> Task:
    if not user.family_id:
        raise ValueError("Пользователь не состоит в семье")
    _validate_recurrence(payload.parent_task_id, payload.due_at,
                         payload.repeat_interval, payload.custom_next_at)
    _validate_parent(db, user, payload.parent_task_id, payload.is_shared)
    task = Task(family_id=user.family_id, created_by=user.id, title=payload.title.strip(),
                notes=payload.notes.strip(), due_at=payload.due_at, is_shared=payload.is_shared,
                parent_task_id=payload.parent_task_id, repeat_interval=payload.repeat_interval,
                custom_next_at=payload.custom_next_at)
    return repository.save_task(db, task)


def can_mutate_task(user: User, task: Task) -> bool:
    if task.created_by == user.id:
        return True
    return bool(task.is_shared and user.is_admin)


def can_complete_task(user: User, task: Task) -> bool:
    return task.created_by == user.id or task.is_shared


def _next_task(task: Task) -> Task | None:
    if task.repeat_interval == "once" or task.due_at is None:
        return None
    following = next_occurrence(task.due_at, task.repeat_interval, task.custom_next_at)
    if following is None:
        return None
    interval = "once" if task.repeat_interval == "custom" else task.repeat_interval
    return Task(
        family_id=task.family_id, created_by=task.created_by, title=task.title, notes=task.notes,
        due_at=following, repeat_interval=interval, custom_next_at=None,
        is_shared=task.is_shared, parent_task_id=None, recurrence_root_id=task.recurrence_root_id or task.id,
        is_completed=False, is_archived=False,
    )


def update_task(db: Session, user: User, task_id: int, payload: TaskUpdate) -> Task | None:
    if not user.family_id:
        return None
    task = repository.get_task(db, user.family_id, task_id)
    if task is None or not can_mutate_task(user, task):
        return None
    values = payload.model_dump(exclude_unset=True)
    if "parent_task_id" in values:
        try:
            _validate_parent(db, user, values["parent_task_id"], values.get("is_shared", task.is_shared),
                            current_task_id=task.id)
        except ValueError:
            return None
    if "is_shared" in values and values["is_shared"] != task.is_shared:
        if task.parent_task_id is not None:
            parent = repository.get_task(db, user.family_id, task.parent_task_id)
            if parent is not None and parent.is_shared != values["is_shared"]:
                return None
        children = repository.get_children(db, user.family_id, task.id)
        if any(child.is_shared != values["is_shared"] for child in children):
            return None
    interval = values.get("repeat_interval", task.repeat_interval)
    due_at = values.get("due_at", task.due_at)
    custom_next_at = values.get("custom_next_at", task.custom_next_at)
    parent_id = values.get("parent_task_id", task.parent_task_id)
    try:
        _validate_recurrence(parent_id, due_at, interval, custom_next_at)
    except ValueError:
        return None
    was_completed = task.is_completed
    for field, value in values.items():
        if field in {"title", "notes"} and value is not None:
            value = value.strip()
        setattr(task, field, value)
    task.updated_at = datetime.utcnow()
    next_task = _next_task(task) if values.get("is_completed") is True and not was_completed else None
    if next_task is not None:
        repository.save_tasks(db, [task, next_task])
        db.refresh(task)
        return task
    return repository.save_task(db, task)


def complete_batch(db: Session, user: User, payload: TaskBatchComplete) -> int | None:
    if not user.family_id:
        return None
    tasks = repository.get_tasks_by_ids(db, user.family_id, payload.task_ids)
    if len(tasks) != len(payload.task_ids) or any(not can_complete_task(user, task) for task in tasks):
        return None
    now = datetime.utcnow()
    changed = list(tasks)
    if payload.completed:
        for task in tasks:
            if not task.is_completed:
                following = _next_task(task)
                if following is not None:
                    changed.append(following)
    for task in tasks:
        task.is_completed = payload.completed
        task.updated_at = now
    repository.save_tasks(db, changed)
    return len(tasks)


def remove_task(db: Session, user: User, task_id: int) -> bool:
    if not user.family_id:
        return False
    task = repository.get_task(db, user.family_id, task_id)
    if task is None or not can_mutate_task(user, task):
        return False
    repository.delete_task(db, task)
    return True


def serialize_task(task: Task) -> dict:
    return {
        "id": task.id, "title": task.title, "notes": task.notes,
        "due_at": task.due_at.isoformat() if task.due_at else None,
        "repeat_interval": task.repeat_interval,
        "custom_next_at": task.custom_next_at.isoformat() if task.custom_next_at else None,
        "recurrence_root_id": task.recurrence_root_id,
        "is_shared": task.is_shared, "is_completed": task.is_completed,
        "is_archived": task.is_archived, "parent_task_id": task.parent_task_id,
    }
