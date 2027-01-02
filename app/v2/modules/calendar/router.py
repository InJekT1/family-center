from ...core.workspaces import require_workspace_user
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from ..identity.auth import require_csrf
from ..identity.dependencies import build_current_user_dependency
from ..identity.models import User
from . import service
from .schemas import EventCreate, EventUpdate, EventBatchComplete, EventBatchDelete


def build_calendar_router(session_dependency):
    router = APIRouter(prefix="/api/v2/calendar/events", tags=["calendar"])
    current_user = require_workspace_user("calendar", session_dependency)

    @router.get("")
    def get_events(
        from_at: datetime | None = Query(default=None),
        to_at: datetime | None = Query(default=None),
        user: User = Depends(current_user), db: Session = Depends(session_dependency),
    ):
        if from_at and to_at and to_at < from_at:
            raise HTTPException(status_code=422, detail="Некорректный диапазон дат")
        events = service.list_family_events(db, user, from_at, to_at)
        return {"items": [service.serialize_event(event) for event in events]}

    @router.get("/agenda")
    def get_agenda(
        from_at: datetime | None = Query(default=None),
        to_at: datetime | None = Query(default=None),
        include_completed: bool = Query(default=True),
        item_type: str = Query(default="all", pattern="^(all|events|tasks)$"),
        include_undated: bool = Query(default=False),
        user: User = Depends(current_user), db: Session = Depends(session_dependency),
    ):
        if from_at and to_at and to_at < from_at:
            raise HTTPException(status_code=422, detail="Некорректный диапазон дат")
        return service.list_agenda(
            db, user, from_at, to_at, include_completed, item_type, include_undated
        )

    @router.post("", status_code=status.HTTP_201_CREATED)
    def post_event(payload: EventCreate, _csrf=Depends(require_csrf),
                   user: User = Depends(current_user), db: Session = Depends(session_dependency)):
        try:
            event = service.create_event(db, user, payload)
        except ValueError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc
        return service.serialize_event(event)

    @router.post("/{event_id}/duplicate", status_code=status.HTTP_201_CREATED)
    def post_duplicate_event(event_id: int, _csrf=Depends(require_csrf),
                             user: User = Depends(current_user), db: Session = Depends(session_dependency)):
        try:
            event = service.duplicate_event(db, user, event_id)
        except PermissionError as exc:
            raise HTTPException(status_code=403, detail=str(exc)) from exc
        if event is None:
            raise HTTPException(status_code=404, detail="Событие не найдено")
        return service.serialize_event(event)

    @router.get("/{event_id}/series")
    def get_event_series(event_id: int, user: User = Depends(current_user), db: Session = Depends(session_dependency)):
        items = service.get_event_series(db, user, event_id)
        if items is None:
            raise HTTPException(status_code=404, detail="Серия событий не найдена")
        return {"items": items}

    @router.patch("/{event_id}")
    def patch_event(event_id: int, payload: EventUpdate, scope: str = Query(default="all", pattern="^(single|following|all)$"), _csrf=Depends(require_csrf),
                    user: User = Depends(current_user), db: Session = Depends(session_dependency)):
        try:
            event = service.update_event(db, user, event_id, payload, scope)
        except PermissionError as exc:
            raise HTTPException(status_code=403, detail=str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        if event is None:
            raise HTTPException(status_code=404, detail="Событие не найдено")
        return service.serialize_event(event)


    @router.post("/complete-batch")
    def post_complete_batch(payload: EventBatchComplete, _csrf=Depends(require_csrf),
                            user: User = Depends(current_user), db: Session = Depends(session_dependency)):
        items = service.complete_events_batch(db, user, payload.event_ids)
        if items is None:
            raise HTTPException(status_code=404, detail="Одно или несколько событий не найдены или недоступны")
        return {"updated_count": len(items), "items": items}

    @router.post("/delete-batch")
    def post_delete_batch(payload: EventBatchDelete, _csrf=Depends(require_csrf),
                          user: User = Depends(current_user), db: Session = Depends(session_dependency)):
        try:
            deleted = service.delete_events_batch(db, user, payload.event_ids)
        except PermissionError as exc:
            raise HTTPException(status_code=403, detail=str(exc)) from exc
        if deleted is None:
            raise HTTPException(status_code=404, detail="Одно или несколько событий не найдены или недоступны")
        return {"deleted_count": deleted}

    @router.post("/{event_id}/complete")
    def post_complete(event_id: int, _csrf=Depends(require_csrf),
                      user: User = Depends(current_user), db: Session = Depends(session_dependency)):
        event = service.complete_event(db, user, event_id)
        if event is None:
            raise HTTPException(status_code=404, detail="Событие не найдено")
        return service.serialize_event(event)

    @router.delete("/{event_id}", status_code=status.HTTP_204_NO_CONTENT)
    def delete_event(event_id: int, scope: str = Query(default="single", pattern="^(single|following|all)$"), _csrf=Depends(require_csrf),
                     user: User = Depends(current_user), db: Session = Depends(session_dependency)):
        try:
            removed = service.remove_event(db, user, event_id, scope)
        except PermissionError as exc:
            raise HTTPException(status_code=403, detail=str(exc)) from exc
        if not removed:
            raise HTTPException(status_code=404, detail="Событие не найдено")
        return None

    return router
