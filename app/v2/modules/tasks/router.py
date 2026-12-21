from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from ..identity.auth import require_csrf
from ..identity.dependencies import build_current_user_dependency
from ..identity.models import User
from . import service
from .schemas import TaskBatchComplete, TaskCreate, TaskUpdate


def build_tasks_router(session_dependency):
    router = APIRouter(prefix="/api/v2/tasks", tags=["tasks"])
    current_user = build_current_user_dependency(session_dependency)

    @router.get("")
    def get_tasks(
        include_completed: bool = Query(default=True),
        include_archived: bool = Query(default=False),
        user: User = Depends(current_user),
        db: Session = Depends(session_dependency),
    ):
        tasks = service.list_family_tasks(db, user, include_completed=include_completed,
                                          include_archived=include_archived)
        return {"items": [service.serialize_task(task) for task in tasks]}

    @router.post("", status_code=status.HTTP_201_CREATED)
    def post_task(payload: TaskCreate, _csrf=Depends(require_csrf),
                  user: User = Depends(current_user), db: Session = Depends(session_dependency)):
        try:
            task = service.create_task(db, user, payload)
        except ValueError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc
        return service.serialize_task(task)

    @router.post("/complete-batch")
    def post_complete_batch(payload: TaskBatchComplete, _csrf=Depends(require_csrf),
                            user: User = Depends(current_user), db: Session = Depends(session_dependency)):
        count = service.complete_batch(db, user, payload)
        if count is None:
            raise HTTPException(status_code=404, detail="Одна или несколько задач не найдены")
        return {"updated_count": count, "completed": payload.completed}

    @router.patch("/{task_id}")
    def patch_task(task_id: int, payload: TaskUpdate, _csrf=Depends(require_csrf),
                   user: User = Depends(current_user), db: Session = Depends(session_dependency)):
        task = service.update_task(db, user, task_id, payload)
        if task is None:
            raise HTTPException(status_code=404, detail="Задача не найдена")
        return service.serialize_task(task)

    @router.delete("/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
    def delete_task(task_id: int, _csrf=Depends(require_csrf),
                    user: User = Depends(current_user), db: Session = Depends(session_dependency)):
        if not service.remove_task(db, user, task_id):
            raise HTTPException(status_code=404, detail="Задача не найдена")
        return None

    return router
