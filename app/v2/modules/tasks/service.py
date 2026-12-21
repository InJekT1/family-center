from datetime import datetime

from sqlalchemy.orm import Session

from ..identity.models import User
from . import repository
from .models import Task
from .schemas import TaskBatchComplete, TaskCreate, TaskUpdate


def list_family_tasks(db: Session, user: User, include_completed: bool = True,
                      include_archived: bool = False) -> list[Task]:
    if not user.family_id:
        return []
    return repository.list_tasks(db, user.family_id, user.id, include_completed, include_archived)


def create_task(db: Session, user: User, payload: TaskCreate) -> Task:
    if not user.family_id:
        raise ValueError("Пользователь не состоит в семье")
    task = Task(family_id=user.family_id, created_by=user.id, title=payload.title.strip(),
                notes=payload.notes.strip(), due_at=payload.due_at, is_shared=payload.is_shared)
    return repository.save_task(db, task)


def can_mutate_task(user: User, task: Task) -> bool:
    if task.created_by == user.id:
        return True
    return bool(task.is_shared and user.is_admin)


def can_complete_task(user: User, task: Task) -> bool:
    # Any member may complete a shared household task; private tasks remain owner-only.
    return task.created_by == user.id or task.is_shared


def update_task(db: Session, user: User, task_id: int, payload: TaskUpdate) -> Task | None:
    if not user.family_id:
        return None
    task = repository.get_task(db, user.family_id, task_id)
    if task is None or not can_mutate_task(user, task):
        return None
    for field, value in payload.model_dump(exclude_unset=True).items():
        if field in {"title", "notes"} and value is not None:
            value = value.strip()
        setattr(task, field, value)
    task.updated_at = datetime.utcnow()
    return repository.save_task(db, task)


def complete_batch(db: Session, user: User, payload: TaskBatchComplete) -> int | None:
    if not user.family_id:
        return None
    tasks = repository.get_tasks_by_ids(db, user.family_id, payload.task_ids)
    if len(tasks) != len(payload.task_ids) or any(not can_complete_task(user, task) for task in tasks):
        return None
    now = datetime.utcnow()
    for task in tasks:
        task.is_completed = payload.completed
        task.updated_at = now
    repository.save_tasks(db, tasks)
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
        "is_shared": task.is_shared, "is_completed": task.is_completed,
        "is_archived": task.is_archived,
    }
