from ...core.workspaces import require_workspace_user
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from ..identity.auth import require_csrf
from ..identity.dependencies import build_current_user_dependency
from ..identity.models import User
from . import service
from .schemas import TaskBatchComplete, TaskBatchArchive, TaskBatchReschedule, TaskCreate, TaskUpdate


def build_tasks_router(session_dependency):
    router = APIRouter(prefix="/api/v2/tasks", tags=["tasks"])
    current_user = require_workspace_user("tasks", session_dependency)

    @router.get("")
    def get_tasks(include_completed: bool = Query(default=True),
                  include_archived: bool = Query(default=False),
                  due_from: datetime | None = Query(default=None),
                  due_to: datetime | None = Query(default=None),
                  assignee_id: int | None = Query(default=None, ge=1),
                  due_state: str = Query(default="all", pattern="^(all|overdue|upcoming|undated)$"),
                  q: str = Query(default="", max_length=120),
                  user: User = Depends(current_user), db: Session = Depends(session_dependency)):
        if due_from and due_to and due_to < due_from:
            raise HTTPException(status_code=422, detail="Некорректный диапазон сроков")
        tasks = service.list_family_tasks(
            db, user, include_completed=include_completed, include_archived=include_archived,
            due_from=due_from, due_to=due_to, assignee_id=assignee_id,
            due_state=due_state, now=datetime.utcnow(), q=q,
        )
        return {"items": service.serialize_tasks(tasks, db)}

    @router.get("/assignees")
    def get_assignees(user: User = Depends(current_user), db: Session = Depends(session_dependency)):
        return {"items": service.list_family_members(db, user)}

    @router.post("", status_code=status.HTTP_201_CREATED)
    def post_task(payload: TaskCreate, _csrf=Depends(require_csrf),
                  user: User = Depends(current_user), db: Session = Depends(session_dependency)):
        try:
            task = service.create_task(db, user, payload)
        except ValueError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc
        return service.serialize_task(task, db)

    @router.post("/complete-batch")
    def post_complete_batch(payload: TaskBatchComplete, _csrf=Depends(require_csrf),
                            user: User = Depends(current_user), db: Session = Depends(session_dependency)):
        count = service.complete_batch(db, user, payload)
        if count is None:
            raise HTTPException(status_code=404, detail="Одна или несколько задач не найдены")
        return {"updated_count": count, "completed": payload.completed}


    @router.post("/reschedule-batch")
    def post_reschedule_batch(payload: TaskBatchReschedule, _csrf=Depends(require_csrf),
                              user: User = Depends(current_user), db: Session = Depends(session_dependency)):
        try:
            count = service.reschedule_batch(db, user, payload)
        except ValueError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc
        if count is None:
            raise HTTPException(status_code=404, detail="Одна или несколько задач не найдены, завершены или недоступны")
        return {"updated_count": count, "due_at": payload.due_at.isoformat()}

    @router.post("/archive-batch")
    def post_archive_batch(payload: TaskBatchArchive, _csrf=Depends(require_csrf),
                           user: User = Depends(current_user), db: Session = Depends(session_dependency)):
        count = service.archive_batch(db, user, payload)
        if count is None:
            raise HTTPException(status_code=404, detail="Одна или несколько задач не найдены или недоступны")
        return {"archived_count": count}

    @router.get("/{task_id}/series")
    def get_series(task_id: int, user: User = Depends(current_user), db: Session = Depends(session_dependency)):
        items = service.get_task_series(db, user, task_id)
        if items is None:
            raise HTTPException(status_code=404, detail="Серия задач не найдена")
        return {"items": items}

    @router.post("/{task_id}/series/archive")
    def post_archive_series(task_id: int, _csrf=Depends(require_csrf),
                            user: User = Depends(current_user), db: Session = Depends(session_dependency)):
        count = service.archive_open_series(db, user, task_id)
        if count is None:
            raise HTTPException(status_code=404, detail="Серия задач не найдена")
        return {"archived_count": count}

    @router.post("/{task_id}/duplicate", status_code=status.HTTP_201_CREATED)
    def post_duplicate_task(task_id: int, _csrf=Depends(require_csrf),
                            user: User = Depends(current_user), db: Session = Depends(session_dependency)):
        task = service.duplicate_task(db, user, task_id)
        if task is None:
            raise HTTPException(status_code=404, detail="Задача не найдена")
        return service.serialize_task(task, db)

    @router.patch("/{task_id}")
    def patch_task(task_id: int, payload: TaskUpdate, _csrf=Depends(require_csrf),
                   user: User = Depends(current_user), db: Session = Depends(session_dependency)):
        try:
            task = service.update_task(db, user, task_id, payload)
        except PermissionError as exc:
            raise HTTPException(status_code=403, detail=str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        if task is None:
            raise HTTPException(status_code=404, detail="Задача не найдена")
        return service.serialize_task(task, db)

    @router.delete("/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
    def delete_task(task_id: int, _csrf=Depends(require_csrf),
                    user: User = Depends(current_user), db: Session = Depends(session_dependency)):
        if not service.remove_task(db, user, task_id):
            raise HTTPException(status_code=404, detail="Задача не найдена")
        return None

    return router
