from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from .models import Task


def list_tasks(db: Session, family_id: int, user_id: int, include_completed: bool = True,
               include_archived: bool = False) -> list[Task]:
    query = select(Task).where(
        Task.family_id == family_id,
        or_(Task.is_shared.is_(True), Task.created_by == user_id),
    )
    if not include_completed:
        query = query.where(Task.is_completed.is_(False))
    if not include_archived:
        query = query.where(Task.is_archived.is_(False))
    return list(db.scalars(query.order_by(Task.parent_task_id.asc(), Task.is_archived.asc(),
                                          Task.is_completed.asc(), Task.due_at.asc(), Task.id.desc())).all())


def get_task(db: Session, family_id: int, task_id: int) -> Task | None:
    return db.scalar(select(Task).where(Task.id == task_id, Task.family_id == family_id))


def get_children(db: Session, family_id: int, parent_task_id: int) -> list[Task]:
    return list(db.scalars(select(Task).where(Task.family_id == family_id,
                                               Task.parent_task_id == parent_task_id)).all())


def get_tasks_by_ids(db: Session, family_id: int, task_ids: list[int]) -> list[Task]:
    return list(db.scalars(select(Task).where(Task.family_id == family_id, Task.id.in_(task_ids))).all())


def save_task(db: Session, task: Task) -> Task:
    db.add(task)
    db.commit()
    db.refresh(task)
    return task


def save_tasks(db: Session, tasks: list[Task]) -> None:
    db.add_all(tasks)
    db.commit()


def delete_task(db: Session, task: Task) -> None:
    db.delete(task)
    db.commit()
