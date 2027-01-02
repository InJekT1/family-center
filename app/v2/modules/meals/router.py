from ...core.workspaces import require_workspace_user
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response, status
from sqlalchemy.orm import Session

from ..identity.auth import require_csrf
from ..identity.dependencies import build_current_user_dependency
from ..identity.models import User
from . import service
from .schemas import DatedMealShoppingRequest, DATED_MEAL_TYPES, MEAL_TYPES, MealSlotUpdate, WeeklyMealApplyRequest, WeeklyMealShoppingRequest


def build_meals_router(session_dependency):
    router = APIRouter(prefix="/api/v2/meals", tags=["meals"])
    current_user = require_workspace_user("meals", session_dependency)

    @router.get("/week")
    def get_week(user: User = Depends(current_user), db: Session = Depends(session_dependency)):
        return {"items": service.list_week(db, user), "ingredients": service.weekly_ingredients(db, user)}

    @router.put("/week/{day_index}/{meal_type}")
    def put_week_slot(day_index: int, meal_type: str, payload: MealSlotUpdate,
                      _csrf=Depends(require_csrf), user: User = Depends(current_user),
                      db: Session = Depends(session_dependency)):
        try:
            item = service.set_weekly_slot(db, user, day_index, meal_type, payload)
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        return item



    @router.delete("/week/{day_index}/{meal_type}", status_code=status.HTTP_204_NO_CONTENT)
    def remove_week_slot(day_index: int, meal_type: str, _csrf=Depends(require_csrf),
                         user: User = Depends(current_user), db: Session = Depends(session_dependency)):
        if day_index not in range(7) or meal_type not in MEAL_TYPES:
            raise HTTPException(status_code=422, detail="Некорректный день или приём пищи")
        if not service.delete_weekly_slot(db, user, day_index, meal_type):
            raise HTTPException(status_code=404, detail="Блюдо не найдено")
        return Response(status_code=status.HTTP_204_NO_CONTENT)

    @router.post("/week/copy-to-dated")
    def copy_week_to_dated(
        payload: WeeklyMealApplyRequest,
        _csrf=Depends(require_csrf),
        user: User = Depends(current_user),
        db: Session = Depends(session_dependency),
    ):
        try:
            return service.apply_weekly_template(
                db, user, payload.from_date, payload.days, payload.replace_existing
            )
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc

    @router.post("/week/add-to-shopping")
    def add_weekly_ingredients(
        payload: WeeklyMealShoppingRequest,
        _csrf=Depends(require_csrf),
        user: User = Depends(current_user),
        db: Session = Depends(session_dependency),
    ):
        try:
            return service.add_weekly_ingredients_to_shopping(
                db, user, payload.store_name, payload.selected_ingredients
            )
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc

    @router.get("/dated")
    def get_dated(request: Request, from_date: date | None = None,
                  to_date: date | None = None, user: User = Depends(current_user),
                  db: Session = Depends(session_dependency)):
        timezone_name = request.app.state.settings.timezone_name
        start = from_date or datetime.now(ZoneInfo(timezone_name)).date()
        end = to_date or (start + timedelta(days=30))
        if end < start or (end - start).days > 366:
            raise HTTPException(status_code=422, detail="Некорректный диапазон дат")
        return {"items": service.list_dated_slots(db, user, start, end)}

    @router.get("/dated/ingredients")
    def get_dated_ingredients(
        from_date: date = Query(...), to_date: date = Query(...),
        user: User = Depends(current_user), db: Session = Depends(session_dependency),
    ):
        if to_date < from_date or (to_date - from_date).days > 366:
            raise HTTPException(status_code=422, detail="Некорректный диапазон дат")
        return {"items": service.dated_ingredients(db, user, from_date, to_date)}

    @router.post("/dated/add-to-shopping")
    def add_dated_ingredients(
        payload: DatedMealShoppingRequest,
        _csrf=Depends(require_csrf),
        user: User = Depends(current_user),
        db: Session = Depends(session_dependency),
    ):
        try:
            return service.add_dated_ingredients_to_shopping(
                db, user, payload.from_date, payload.to_date, payload.store_name,
                payload.selected_ingredients,
            )
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc

    @router.put("/dated/{plan_date}/{meal_type}")
    def put_dated_slot(plan_date: date, meal_type: str, payload: MealSlotUpdate,
                       _csrf=Depends(require_csrf), user: User = Depends(current_user),
                       db: Session = Depends(session_dependency)):
        try:
            return service.set_dated_slot(db, user, plan_date, meal_type, payload)
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc

    @router.delete("/dated/{plan_date}/{meal_type}", status_code=status.HTTP_204_NO_CONTENT)
    def remove_dated_slot(plan_date: date, meal_type: str, _csrf=Depends(require_csrf),
                          user: User = Depends(current_user), db: Session = Depends(session_dependency)):
        if meal_type not in DATED_MEAL_TYPES:
            raise HTTPException(status_code=422, detail="Некорректный приём пищи")
        if not service.delete_dated_slot(db, user, plan_date, meal_type):
            raise HTTPException(status_code=404, detail="Блюдо не найдено")
        return Response(status_code=status.HTTP_204_NO_CONTENT)

    return router
