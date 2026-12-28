from datetime import datetime

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from ..identity.models import User
from .models import Task, TaskAssignee


def list_tasks(db: Session, family_id: int, user_id: int, include_completed: bool = True,
               include_archived: bool = False, due_from: datetime | None = None,
               due_to: datetime | None = None, assignee_id: int | None = None,
               due_state: str = "all", now: datetime | None = None, q: str = "",
               include_private: bool = True) -> list[Task]:
    if family_id is None:
        query = select(Task).where(Task.family_id.is_(None), func.coalesce(Task.workspace_owner_id, Task.created_by) == user_id)
        if not include_private:
            query = query.where(Task.is_shared.is_(True))
    else:
        query = select(Task).where(Task.family_id == family_id)
        if include_private:
            query = query.where(or_(Task.is_shared.is_(True), Task.created_by == user_id))
        else:
            query = query.where(Task.is_shared.is_(True))
    if not include_completed:
        query = query.where(Task.is_completed.is_(False))
    if not include_archived:
        query = query.where(Task.is_archived.is_(False))
    if due_from is not None:
        query = query.where(Task.due_at >= due_from)
    if due_to is not None:
        query = query.where(Task.due_at <= due_to)
    if assignee_id is not None:
        query = query.where(Task.id.in_(select(TaskAssignee.task_id).where(TaskAssignee.user_id == assignee_id)))
    search = q.strip().casefold()
    if due_state != "all":
        if due_state == "undated":
            query = query.where(Task.due_at.is_(None), Task.is_completed.is_(False))
        else:
            reference = now or datetime.utcnow()
            query = query.where(Task.due_at.is_not(None), Task.is_completed.is_(False))
            query = query.where(Task.due_at < reference if due_state == "overdue" else Task.due_at >= reference)
    rows = list(db.scalars(query.order_by(Task.parent_task_id.asc(), Task.is_archived.asc(),
                                          Task.is_completed.asc(), Task.due_at.asc(), Task.id.desc())).all())
    if search:
        rows = [task for task in rows if search in task.title.casefold() or search in task.notes.casefold()]
    return rows


def list_calendar_tasks(db: Session, family_id: int, user_id: int,
                        from_at: datetime | None = None, to_at: datetime | None = None,
                        include_completed: bool = True, include_undated: bool = False,
                        include_private: bool = True) -> list[Task]:
    if family_id is None:
        query = select(Task).where(
            Task.family_id.is_(None),
            func.coalesce(Task.workspace_owner_id, Task.created_by) == user_id,
            Task.is_archived.is_(False),
        )
        if not include_private:
            query = query.where(Task.is_shared.is_(True))
    else:
        query = select(Task).where(Task.family_id == family_id, Task.is_archived.is_(False))
        if include_private:
            query = query.where(or_(Task.is_shared.is_(True), Task.created_by == user_id))
        else:
            query = query.where(Task.is_shared.is_(True))
    if not include_undated:
        query = query.where(Task.due_at.is_not(None))
    if from_at is not None:
        query = query.where(or_(Task.due_at >= from_at, Task.due_at.is_(None)) if include_undated else Task.due_at >= from_at)
    if to_at is not None:
        query = query.where(or_(Task.due_at <= to_at, Task.due_at.is_(None)) if include_undated else Task.due_at <= to_at)
    if not include_completed:
        query = query.where(Task.is_completed.is_(False))
    return list(db.scalars(query.order_by(Task.due_at.asc(), Task.id.asc())).all())


def get_task(db: Session, family_id: int | None, task_id: int, owner_id: int | None = None,
             include_private: bool = True) -> Task | None:
    query = select(Task).where(Task.id == task_id, Task.family_id == family_id)
    if family_id is None:
        query = query.where(func.coalesce(Task.workspace_owner_id, Task.created_by) == owner_id)
        if not include_private:
            query = query.where(Task.is_shared.is_(True))
    elif include_private:
        query = query.where(or_(Task.is_shared.is_(True), Task.created_by == owner_id))
    else:
        query = query.where(Task.is_shared.is_(True))
    return db.scalar(query)


def get_children(db: Session, family_id: int | None, parent_task_id: int,
                 owner_id: int | None = None, include_private: bool = True) -> list[Task]:
    query = select(Task).where(Task.family_id == family_id, Task.parent_task_id == parent_task_id)
    if family_id is None:
        query = query.where(func.coalesce(Task.workspace_owner_id, Task.created_by) == owner_id)
        if not include_private:
            query = query.where(Task.is_shared.is_(True))
    elif include_private:
        query = query.where(or_(Task.is_shared.is_(True), Task.created_by == owner_id))
    else:
        query = query.where(Task.is_shared.is_(True))
    return list(db.scalars(query.order_by(Task.id.asc())).all())


def get_subtask_progress(db: Session, family_id: int, user_id: int,
                         parent_ids: list[int], include_private: bool = True) -> dict[int, tuple[int, int]]:
    if not parent_ids:
        return {}
    query = select(Task.parent_task_id, Task.is_completed).where(
        Task.parent_task_id.in_(parent_ids), Task.is_archived.is_(False)
    )
    if family_id is None:
        query = query.where(
            Task.family_id.is_(None),
            func.coalesce(Task.workspace_owner_id, Task.created_by) == user_id,
        )
        if not include_private:
            query = query.where(Task.is_shared.is_(True))
    else:
        query = query.where(Task.family_id == family_id)
        if include_private:
            query = query.where(or_(Task.is_shared.is_(True), Task.created_by == user_id))
        else:
            query = query.where(Task.is_shared.is_(True))
    rows = db.execute(query).all()
    progress: dict[int, list[int]] = {}
    for parent_id, completed in rows:
        counts = progress.setdefault(parent_id, [0, 0])
        counts[0] += 1
        counts[1] += int(completed)
    return {parent_id: (counts[0], counts[1]) for parent_id, counts in progress.items()}


def get_tasks_by_ids(db: Session, family_id: int | None, task_ids: list[int],
                     owner_id: int | None = None, include_private: bool = True) -> list[Task]:
    query = select(Task).where(Task.family_id == family_id, Task.id.in_(task_ids))
    if family_id is None:
        query = query.where(func.coalesce(Task.workspace_owner_id, Task.created_by) == owner_id)
        if not include_private:
            query = query.where(Task.is_shared.is_(True))
    elif include_private:
        query = query.where(or_(Task.is_shared.is_(True), Task.created_by == owner_id))
    else:
        query = query.where(Task.is_shared.is_(True))
    return list(db.scalars(query).all())


def list_series(db: Session, family_id: int | None, root_id: int,
                owner_id: int | None = None, include_private: bool = True) -> list[Task]:
    query = select(Task).where(
        Task.family_id == family_id,
        or_(Task.id == root_id, Task.recurrence_root_id == root_id),
    )
    if family_id is None:
        query = query.where(func.coalesce(Task.workspace_owner_id, Task.created_by) == owner_id)
        if not include_private:
            query = query.where(Task.is_shared.is_(True))
    elif include_private:
        query = query.where(or_(Task.is_shared.is_(True), Task.created_by == owner_id))
    else:
        query = query.where(Task.is_shared.is_(True))
    return list(db.scalars(query.order_by(Task.due_at.asc(), Task.id.asc())).all())


def get_family_users(db: Session, family_id: int) -> list[User]:
    return list(db.scalars(select(User).where(User.family_id == family_id).order_by(User.id.asc())).all())


def get_assignee_ids(db: Session, task_id: int) -> list[int]:
    return list(db.scalars(select(TaskAssignee.user_id).where(TaskAssignee.task_id == task_id)
                           .order_by(TaskAssignee.user_id.asc())).all())


def get_assignees_by_task_ids(db: Session, task_ids: list[int]) -> dict[int, list[int]]:
    if not task_ids:
        return {}
    rows = db.execute(select(TaskAssignee.task_id, TaskAssignee.user_id).where(
        TaskAssignee.task_id.in_(task_ids)
    ).order_by(TaskAssignee.task_id.asc(), TaskAssignee.user_id.asc())).all()
    result: dict[int, list[int]] = {}
    for task_id, user_id in rows:
        result.setdefault(task_id, []).append(user_id)
    return result


def replace_assignees(db: Session, task_id: int, user_ids: list[int]) -> None:
    db.query(TaskAssignee).filter(TaskAssignee.task_id == task_id).delete(synchronize_session=False)
    db.add_all([TaskAssignee(task_id=task_id, user_id=user_id) for user_id in sorted(set(user_ids))])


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
