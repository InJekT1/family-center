from datetime import datetime

from sqlalchemy.orm import Session

from ..identity.models import User
from . import repository
from .models import Task
from .schemas import TaskCreate, TaskUpdate


def list_family_tasks(db: Session, user: User, include_completed: bool = True) -> list[Task]:
    if not user.family_id:
        return []
    return repository.list_tasks(db, user.family_id, include_completed)


def create_task(db: Session, user: User, payload: TaskCreate) -> Task:
    if not user.family_id:
        raise ValueError("Пользователь не состоит в семье")
    task = Task(family_id=user.family_id, created_by=user.id, title=payload.title.strip(),
                notes=payload.notes.strip(), due_at=payload.due_at)
    return repository.save_task(db, task)


def update_task(db: Session, user: User, task_id: int, payload: TaskUpdate) -> Task | None:
    if not user.family_id:
        return None
    task = repository.get_task(db, user.family_id, task_id)
    if task is None:
        return None
    for field, value in payload.model_dump(exclude_unset=True).items():
        if field in {"title", "notes"} and value is not None:
            value = value.strip()
        setattr(task, field, value)
    task.updated_at = datetime.utcnow()
    return repository.save_task(db, task)


def remove_task(db: Session, user: User, task_id: int) -> bool:
    if not user.family_id:
        return False
    task = repository.get_task(db, user.family_id, task_id)
    if task is None:
        return False
    repository.delete_task(db, task)
    return True


def serialize_task(task: Task) -> dict:
    return {
        "id": task.id, "title": task.title, "notes": task.notes,
        "due_at": task.due_at.isoformat() if task.due_at else None,
        "is_completed": task.is_completed,
    }
