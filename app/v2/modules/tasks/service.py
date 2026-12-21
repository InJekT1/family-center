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


def create_task(db: Session, user: User, payload: TaskCreate) -> Task:
    if not user.family_id:
        raise ValueError("Пользователь не состоит в семье")
    _validate_parent(db, user, payload.parent_task_id, payload.is_shared)
    task = Task(family_id=user.family_id, created_by=user.id, title=payload.title.strip(),
                notes=payload.notes.strip(), due_at=payload.due_at, is_shared=payload.is_shared,
                parent_task_id=payload.parent_task_id)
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
    for field, value in values.items():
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
        "is_archived": task.is_archived, "parent_task_id": task.parent_task_id,
    }
