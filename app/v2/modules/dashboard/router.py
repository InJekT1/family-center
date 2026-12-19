from datetime import date

from fastapi import APIRouter

router = APIRouter(prefix="/api/v2/dashboard", tags=["dashboard"])


@router.get("/snapshot")
def get_dashboard_snapshot():
    """Stable empty-state contract; real family data is added with authenticated services."""
    return {
        "date": date.today().isoformat(),
        "priority_items": [],
        "calendar_events": [],
        "tasks": {"open": 0, "completed": 0, "items": []},
        "finance": None,
        "shopping": {"active_count": 0, "items": []},
        "meals": [],
        "health_reminders": [],
        "empty_state": True,
    }
