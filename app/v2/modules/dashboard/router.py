from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from ...modules.family.service import get_family_overview
from ...modules.identity.dependencies import build_current_user_dependency
from ...modules.identity.models import User
from ...modules.tasks.service import list_family_tasks, serialize_task
from ...modules.calendar.service import list_family_events, serialize_event
from ...modules.shopping.service import list_items, serialize_item
from ...modules.meals.service import list_week, list_dated_slots
from ...modules.recipes.service import list_recipes, serialize_recipe
from ...modules.birthdays.service import list_birthdays


def build_dashboard_router(session_dependency):
    router = APIRouter(prefix="/api/v2/dashboard", tags=["dashboard"])
    current_user = build_current_user_dependency(session_dependency)

    @router.get("/snapshot")
    def get_dashboard_snapshot(
        request: Request,
        user: User = Depends(current_user),
        db: Session = Depends(session_dependency),
    ):
        settings = request.app.state.settings
        try:
            today = datetime.now(ZoneInfo(settings.timezone_name)).date()
        except Exception:
            today = datetime.now(ZoneInfo("UTC")).date()

        tasks = list_family_tasks(db, user, include_completed=True)
        events = list_family_events(
            db, user,
            from_at=datetime.combine(today, time.min),
            to_at=datetime.combine(today + timedelta(days=30), time.max),
        )
        open_tasks = [task for task in tasks if not task.is_completed]
        completed_tasks = [task for task in tasks if task.is_completed]
        shopping_items = list_items(db, user, include_purchased=False)
        weekly_meals = list_week(db, user)
        dated_meals = list_dated_slots(db, user, today, today + timedelta(days=30))
        recipes = list_recipes(db, user)
        family = get_family_overview(db, user)
        return {
            "date": today.isoformat(),
            "current_user_id": user.id,
            "priority_items": [],
            "calendar_events": [serialize_event(event) for event in events],
            "tasks": {
                "open": len(open_tasks),
                "completed": len(completed_tasks),
                "items": [serialize_task(task) for task in open_tasks[:8]],
            },
            "finance": None,
            "shopping": {
                "active_count": len(shopping_items),
                "items": [serialize_item(item) for item in shopping_items[:8]],
            },
            "meals": {
                "week": weekly_meals,
                "today": [item for item in weekly_meals if item["day_index"] == today.weekday()],
                "dated": dated_meals,
                "recipes": [serialize_recipe(recipe) for recipe in recipes[:100]],
            },
            "birthdays": {"items": list_birthdays(db, user, today)[:8]},
            "health_reminders": [],
            "family": family,
            "empty_state": not bool(open_tasks or events or family),
        }

    return router
