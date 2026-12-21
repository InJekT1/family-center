from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from .models import Task


def list_tasks(db: Session, family_id: int, user_id: int, include_completed: bool = True) -> list[Task]:
    query = select(Task).where(
        Task.family_id == family_id,
        or_(Task.is_shared.is_(True), Task.created_by == user_id),
    )
    if not include_completed:
        query = query.where(Task.is_completed.is_(False))
    return list(db.scalars(query.order_by(Task.is_completed.asc(), Task.due_at.asc(), Task.id.desc())).all())


def get_task(db: Session, family_id: int, task_id: int) -> Task | None:
    return db.scalar(select(Task).where(Task.id == task_id, Task.family_id == family_id))


def save_task(db: Session, task: Task) -> Task:
    db.add(task)
    db.commit()
    db.refresh(task)
    return task


def delete_task(db: Session, task: Task) -> None:
    db.delete(task)
    db.commit()
