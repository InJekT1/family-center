from datetime import datetime
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Request

router = APIRouter(prefix="/api/v2/dashboard", tags=["dashboard"])


@router.get("/snapshot")
def get_dashboard_snapshot(request: Request):
    """Stable empty-state contract; real family data is added with authenticated services."""
    timezone_name = request.app.state.settings.timezone_name
    try:
        today = datetime.now(ZoneInfo(timezone_name)).date()
    except Exception:
        today = datetime.now(ZoneInfo("UTC")).date()
    return {
        "date": today.isoformat(),
        "priority_items": [],
        "calendar_events": [],
        "tasks": {"open": 0, "completed": 0, "items": []},
        "finance": None,
        "shopping": {"active_count": 0, "items": []},
        "meals": [],
        "health_reminders": [],
        "empty_state": True,
    }
