from datetime import datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..calendar.recurrence import next_occurrence
from ..identity.models import User
from . import repository
from .models import Task
from .schemas import TaskBatchComplete, TaskBatchArchive, TaskBatchReschedule, TaskCreate, TaskUpdate

def _workspace_owner_id(user: User) -> int | None:
    """Return the data-space owner for personal rows; family rows stay family-scoped."""
    return getattr(user, "workspace_owner_id", user.id) if user.family_id is None else None


def _repository_scope_user_id(user: User) -> int:
    """Use the selected workspace owner for both legacy personal and family rows."""
    return int(getattr(user, "workspace_owner_id", user.id) or user.id)


def _include_private_tasks(user: User) -> bool:
    """Only workspace owners may see their own private rows in a shared family."""
    return not bool(getattr(user, "workspace_is_guest", False))


def _can_manage_shared_tasks(user: User) -> bool:
    if getattr(user, "workspace_is_guest", False):
        return False
    return bool(getattr(user, "workspace_is_owner", False) or user.is_admin)



def list_family_tasks(db: Session, user: User, include_completed: bool = True,
                      include_archived: bool = False, due_from: datetime | None = None,
                      due_to: datetime | None = None, assignee_id: int | None = None,
                      due_state: str = "all", now: datetime | None = None, q: str = "") -> list[Task]:
    return repository.list_tasks(
        db, user.family_id, _repository_scope_user_id(user), include_completed, include_archived, due_from, due_to,
        assignee_id, due_state, now, q, _include_private_tasks(user),
    )


def list_family_members(db: Session, user: User) -> list[dict]:
    if user.family_id is None or getattr(user, "workspace_is_guest", False):
        from ..family.models import WorkspaceAccess
        owner_id = int(getattr(user, "workspace_owner_id", user.id) or user.id)
        member_ids = set(db.scalars(select(WorkspaceAccess.member_id).where(
            WorkspaceAccess.owner_id == owner_id,
            WorkspaceAccess.is_active.is_(True),
        )).all())
        member_ids.add(owner_id)
        members = db.query(User).filter(User.id.in_(member_ids)).order_by(User.display_name).all()
    elif user.family_id:
        members = repository.get_family_users(db, user.family_id)
    else:
        members = []
    return [{"id": member.id, "display_name": member.display_name, "role": member.role}
            for member in members]


def _validate_assignees(db: Session, user: User, is_shared: bool, user_ids: list[int]) -> None:
    if not user_ids:
        return
    if not is_shared and any(user_id != user.id for user_id in user_ids):
        raise ValueError("Личную задачу можно назначить только себе")
    if user.family_id is None:
        if any(user_id != user.id for user_id in user_ids):
            from ..family.models import WorkspaceAccess
            owner_id = int(getattr(user, "workspace_owner_id", user.id) or user.id)
            allowed = {owner_id}
            allowed.update(db.scalars(select(WorkspaceAccess.member_id).where(
                WorkspaceAccess.owner_id == owner_id,
                WorkspaceAccess.is_active.is_(True),
            )).all())
            if not set(user_ids).issubset(allowed):
                raise ValueError("Исполнители должны быть участниками этого пространства")
        return
    members = repository.get_family_users(db, user.family_id)
    valid_ids = {member.id for member in members}
    if any(user_id not in valid_ids for user_id in user_ids):
        raise ValueError("Исполнители должны состоять в вашей семье")


def _validate_parent(db: Session, user: User, parent_task_id: int | None,
                     shared: bool, current_task_id: int | None = None) -> Task | None:
    if parent_task_id is None:
        return None
    if current_task_id == parent_task_id:
        raise ValueError("Задача не может быть родителем самой себя")
    parent = repository.get_task(db, user.family_id, parent_task_id, _repository_scope_user_id(user), _include_private_tasks(user))
    if parent is None:
        raise ValueError("Родительская задача не найдена в вашей семье")
    if parent.parent_task_id is not None:
        raise ValueError("Допустим только один уровень подзадач")
    if current_task_id is not None and repository.get_children(
        db, user.family_id, current_task_id, _repository_scope_user_id(user), _include_private_tasks(user)
    ):
        raise ValueError("Задачу с подзадачами нельзя переместить внутрь другой задачи")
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
    if not _include_private_tasks(user) and not payload.is_shared:
        raise ValueError("В общем пространстве гостю можно создавать только общие задачи")
    _validate_recurrence(payload.parent_task_id, payload.due_at,
                         payload.repeat_interval, payload.custom_next_at)
    _validate_parent(db, user, payload.parent_task_id, payload.is_shared)
    _validate_assignees(db, user, payload.is_shared, payload.assigned_user_ids)
    task = Task(family_id=user.family_id, workspace_owner_id=_workspace_owner_id(user),
                created_by=user.id, title=payload.title.strip(),
                notes=payload.notes.strip(), due_at=payload.due_at, is_shared=payload.is_shared,
                parent_task_id=payload.parent_task_id, repeat_interval=payload.repeat_interval,
                custom_next_at=payload.custom_next_at)
    db.add(task)
    db.flush()
    repository.replace_assignees(db, task.id, payload.assigned_user_ids)
    db.commit()
    db.refresh(task)
    return task


def duplicate_task(db: Session, user: User, task_id: int) -> Task | None:
    source = repository.get_task(db, user.family_id, task_id, _repository_scope_user_id(user), _include_private_tasks(user))
    if source is None or not can_mutate_task(user, source):
        return None
    assigned = repository.get_assignee_ids(db, source.id)
    duplicate = Task(
        family_id=source.family_id,
        workspace_owner_id=source.workspace_owner_id,
        created_by=user.id, title=source.title, notes=source.notes,
        due_at=source.due_at, repeat_interval="once", custom_next_at=None,
        is_shared=source.is_shared, parent_task_id=None,
    )
    db.add(duplicate)
    db.flush()
    repository.replace_assignees(db, duplicate.id, assigned)
    db.commit()
    db.refresh(duplicate)
    return duplicate


def can_mutate_task(user: User, task: Task) -> bool:
    if task.created_by == user.id:
        return True
    return bool(task.is_shared and _can_manage_shared_tasks(user))


def can_complete_task(user: User, task: Task) -> bool:
    return task.created_by == user.id or task.is_shared


def _next_task_bundle(db: Session, task: Task) -> tuple[Task | None, list[Task]]:
    if task.repeat_interval == "once" or task.due_at is None:
        return None, []
    following = next_occurrence(task.due_at, task.repeat_interval, task.custom_next_at)
    if following is None:
        return None, []
    interval = "once" if task.repeat_interval == "custom" else task.repeat_interval
    next_root = Task(family_id=task.family_id, workspace_owner_id=task.workspace_owner_id,
        created_by=task.created_by, title=task.title, notes=task.notes,
        due_at=following, repeat_interval=interval, custom_next_at=None, is_shared=task.is_shared,
        parent_task_id=None, recurrence_root_id=task.recurrence_root_id or task.id,
        is_completed=False, is_archived=False)
    # A recurring task is a reusable checklist: carry forward active subtasks,
    # reset their completion state, and preserve their offset from the parent date.
    offset = following - task.due_at
    next_children = []
    for child in repository.get_children(db, task.family_id, task.id, task.workspace_owner_id or task.created_by, True):
        if child.is_archived:
            continue
        child_due = child.due_at + offset if child.due_at is not None else None
        next_children.append(Task(
            family_id=child.family_id, workspace_owner_id=child.workspace_owner_id,
            created_by=child.created_by, title=child.title,
            notes=child.notes, due_at=child_due, repeat_interval="once",
            custom_next_at=None, is_shared=child.is_shared, parent_task_id=next_root.id,
            recurrence_root_id=None, is_completed=False, is_archived=False,
        ))
    return next_root, next_children


def update_task(db: Session, user: User, task_id: int, payload: TaskUpdate) -> Task | None:
    task = repository.get_task(db, user.family_id, task_id, _repository_scope_user_id(user), _include_private_tasks(user))
    if task is None or not can_mutate_task(user, task):
        return None
    values = payload.model_dump(exclude_unset=True)
    if not _include_private_tasks(user) and values.get("is_shared") is False:
        return None
    if "parent_task_id" in values:
        try:
            _validate_parent(db, user, values["parent_task_id"], values.get("is_shared", task.is_shared),
                             current_task_id=task.id)
        except ValueError:
            return None
    if "is_shared" in values and values["is_shared"] != task.is_shared:
        try:
            effective_assignees = values.get(
                "assigned_user_ids", repository.get_assignee_ids(db, task.id)
            )
            _validate_assignees(db, user, values["is_shared"], effective_assignees)
        except ValueError:
            return None
        if task.parent_task_id is not None:
            parent = repository.get_task(db, user.family_id, task.parent_task_id, _repository_scope_user_id(user), _include_private_tasks(user))
            if parent is not None and parent.is_shared != values["is_shared"]:
                return None
        children = repository.get_children(db, user.family_id, task.id, _repository_scope_user_id(user), _include_private_tasks(user))
        if any(child.is_shared != values["is_shared"] for child in children):
            return None
    interval = values.get("repeat_interval", task.repeat_interval)
    due_at = values.get("due_at", task.due_at)
    # Leaving a custom recurrence must also clear its one-off next date.
    # Otherwise switching to "once" or a fixed interval is rejected by
    # _validate_recurrence because the stale custom_next_at is still present.
    if "repeat_interval" in values and interval != "custom" and "custom_next_at" not in values:
        values["custom_next_at"] = None
    custom_next_at = values.get("custom_next_at", task.custom_next_at)
    parent_id = values.get("parent_task_id", task.parent_task_id)
    shared = values.get("is_shared", task.is_shared)
    try:
        _validate_recurrence(parent_id, due_at, interval, custom_next_at)
        if "assigned_user_ids" in values:
            _validate_assignees(db, user, shared, values["assigned_user_ids"])
    except ValueError:
        return None
    was_completed = task.is_completed
    assignee_ids = values.pop("assigned_user_ids", None)
    for field, value in values.items():
        if field in {"title", "notes"} and value is not None:
            value = value.strip()
        setattr(task, field, value)
    task.updated_at = datetime.utcnow()
    archived_children = []
    if values.get("is_archived") is True and task.parent_task_id is None:
        archived_children = [
            child for child in repository.get_children(db, user.family_id, task.id, _repository_scope_user_id(user), _include_private_tasks(user))
            if not child.is_archived
        ]
        for child in archived_children:
            child.is_archived = True
            child.updated_at = task.updated_at
    next_task, next_children = ( _next_task_bundle(db, task)
        if values.get("is_completed") is True and not was_completed else (None, []))
    db.add(task)
    db.add_all(archived_children)
    if next_task is not None:
        # Persist the recurring parent first so its generated ID can be
        # assigned to the carried-forward subtasks before they are inserted.
        db.add(next_task)
        db.flush()
        for child in next_children:
            child.parent_task_id = next_task.id
        db.add_all(next_children)
        db.flush()
        inherited_assignees = assignee_ids if assignee_ids is not None else repository.get_assignee_ids(db, task.id)
        repository.replace_assignees(db, next_task.id, inherited_assignees)
        for original_child, next_child in zip(
            [child for child in repository.get_children(db, user.family_id, task.id, _repository_scope_user_id(user), _include_private_tasks(user)) if not child.is_archived],
            next_children,
        ):
            repository.replace_assignees(db, next_child.id, repository.get_assignee_ids(db, original_child.id))
    if assignee_ids is not None:
        repository.replace_assignees(db, task.id, assignee_ids)
    db.commit()
    db.refresh(task)
    return task


def complete_batch(db: Session, user: User, payload: TaskBatchComplete) -> int | None:
    tasks = repository.get_tasks_by_ids(db, user.family_id, payload.task_ids, _repository_scope_user_id(user), _include_private_tasks(user))
    if len(tasks) != len(payload.task_ids) or any(not can_complete_task(user, task) for task in tasks):
        return None
    now = datetime.utcnow()
    changed = list(tasks)
    new_bundles = []
    if payload.completed:
        for task in tasks:
            if not task.is_completed:
                following, children = _next_task_bundle(db, task)
                if following is not None:
                    changed.extend([following, *children])
                    new_bundles.append((task, following, children))
    for task in tasks:
        task.is_completed = payload.completed
        task.updated_at = now
    db.add_all(changed)
    db.flush()
    # The next parent IDs are generated by the first flush. Link children
    # only afterwards; otherwise they are silently saved as top-level tasks.
    for _original, following, children in new_bundles:
        for child in children:
            child.parent_task_id = following.id
    db.add_all([child for _original, _following, children in new_bundles for child in children])
    db.flush()
    for original, following, children in new_bundles:
        repository.replace_assignees(db, following.id, repository.get_assignee_ids(db, original.id))
        original_children = [
            child for child in repository.get_children(db, user.family_id, original.id, _repository_scope_user_id(user), _include_private_tasks(user))
            if not child.is_archived
        ]
        for original_child, next_child in zip(original_children, children):
            repository.replace_assignees(
                db, next_child.id, repository.get_assignee_ids(db, original_child.id)
            )
    db.commit()
    return len(tasks)


def reschedule_batch(db: Session, user: User, payload: TaskBatchReschedule) -> int | None:
    tasks = repository.get_tasks_by_ids(db, user.family_id, payload.task_ids, _repository_scope_user_id(user), _include_private_tasks(user))
    if len(tasks) != len(payload.task_ids) or any(
        not can_mutate_task(user, task) or task.is_completed or task.is_archived
        for task in tasks
    ):
        return None
    for task in tasks:
        if task.repeat_interval == "custom" and task.custom_next_at is not None:
            try:
                if task.custom_next_at <= payload.due_at:
                    raise ValueError("Новый срок должен быть раньше следующей даты произвольного повтора")
            except TypeError as exc:
                raise ValueError("Даты задач должны использовать совместимые часовые пояса") from exc
    now = datetime.utcnow()
    for task in tasks:
        task.due_at = payload.due_at
        task.updated_at = now
    db.add_all(tasks)
    db.commit()
    return len(tasks)


def archive_batch(db: Session, user: User, payload: TaskBatchArchive) -> int | None:
    tasks = repository.get_tasks_by_ids(db, user.family_id, payload.task_ids, _repository_scope_user_id(user), _include_private_tasks(user))
    if len(tasks) != len(payload.task_ids) or any(not can_mutate_task(user, task) for task in tasks):
        return None
    selected = {task.id: task for task in tasks}
    for task in tasks:
        if task.parent_task_id is None:
            for child in repository.get_children(db, user.family_id, task.id, _repository_scope_user_id(user), _include_private_tasks(user)):
                selected[child.id] = child
    now = datetime.utcnow()
    changed = 0
    for task in selected.values():
        if not task.is_archived:
            task.is_archived = True
            task.updated_at = now
            changed += 1
    db.add_all(selected.values())
    db.commit()
    return changed


def get_task_series(db: Session, user: User, task_id: int) -> list[dict] | None:
    task = repository.get_task(db, user.family_id, task_id, _repository_scope_user_id(user), _include_private_tasks(user))
    if task is None or not (task.is_shared or task.created_by == user.id):
        return None
    root_id = task.recurrence_root_id or task.id
    series = repository.list_series(db, user.family_id, root_id, _repository_scope_user_id(user), _include_private_tasks(user))
    return serialize_tasks(series, db)


def archive_open_series(db: Session, user: User, task_id: int) -> int | None:
    task = repository.get_task(db, user.family_id, task_id, _repository_scope_user_id(user), _include_private_tasks(user))
    if task is None or not can_mutate_task(user, task):
        return None
    root_id = task.recurrence_root_id or task.id
    series = repository.list_series(db, user.family_id, root_id, _repository_scope_user_id(user), _include_private_tasks(user))
    open_tasks = [item for item in series if not item.is_completed and not item.is_archived]
    now = datetime.utcnow()
    children_to_archive = []
    for item in open_tasks:
        if item.parent_task_id is None:
            children_to_archive.extend(
                child for child in repository.get_children(db, user.family_id, item.id, _repository_scope_user_id(user), _include_private_tasks(user))
                if not child.is_archived
            )
        item.is_archived = True
        item.updated_at = now
    for child in children_to_archive:
        child.is_archived = True
        child.updated_at = now
    db.add_all(open_tasks + children_to_archive)
    db.commit()
    return len(open_tasks) + len(children_to_archive)


def remove_task(db: Session, user: User, task_id: int) -> bool:
    task = repository.get_task(db, user.family_id, task_id, _repository_scope_user_id(user), _include_private_tasks(user))
    if task is None or not can_mutate_task(user, task):
        return False
    repository.delete_task(db, task)
    return True


def serialize_tasks(tasks: list[Task], db: Session) -> list[dict]:
    assignees = repository.get_assignees_by_task_ids(db, [task.id for task in tasks])
    return [serialize_task(task, db, assigned_user_ids=assignees.get(task.id, [])) for task in tasks]


def serialize_task(task: Task, db: Session | None = None,
                   assigned_user_ids: list[int] | None = None) -> dict:
    resolved_assignees = assigned_user_ids
    if resolved_assignees is None:
        resolved_assignees = repository.get_assignee_ids(db, task.id) if db is not None else []
    author = db.get(User, task.created_by) if db is not None and task.family_id is not None else None
    return {
        "id": task.id, "title": task.title, "notes": task.notes,
        "due_at": task.due_at.isoformat() if task.due_at else None,
        "repeat_interval": task.repeat_interval,
        "custom_next_at": task.custom_next_at.isoformat() if task.custom_next_at else None,
        "recurrence_root_id": task.recurrence_root_id,
        "is_shared": task.is_shared, "is_completed": task.is_completed,
        "is_archived": task.is_archived, "created_by": task.created_by,
        "created_by_name": author.display_name if author is not None else None,
        "parent_task_id": task.parent_task_id,
        "assigned_user_ids": resolved_assignees,
    }
