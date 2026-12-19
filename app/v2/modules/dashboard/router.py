from datetime import datetime
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session

from ...modules.family.service import get_family_overview
from ...modules.identity import repository


def build_dashboard_router(session_dependency):
    router = APIRouter(prefix="/api/v2/dashboard", tags=["dashboard"])

    @router.get("/snapshot")
    def get_dashboard_snapshot(request: Request, db: Session = Depends(session_dependency)):
        settings = request.app.state.settings
        token = request.cookies.get(settings.session_cookie_name)
        from ...core.security import verify_session_token
        user_id = verify_session_token(token, settings.session_secret)
        if user_id is None:
            raise HTTPException(status_code=401, detail="Требуется вход")
        session_id = token.split(".")[4]
        if repository.get_active_auth_session(db, session_id, user_id) is None:
            raise HTTPException(status_code=401, detail="Требуется вход")
        user = repository.get_user_by_id(db, user_id)
        if user is None:
            raise HTTPException(status_code=401, detail="Требуется вход")
        try:
            today = datetime.now(ZoneInfo(settings.timezone_name)).date()
        except Exception:
            today = datetime.now(ZoneInfo("UTC")).date()
        family = get_family_overview(db, user)
        return {
            "date": today.isoformat(),
            "priority_items": [],
            "calendar_events": [],
            "tasks": {"open": 0, "completed": 0, "items": []},
            "finance": None,
            "shopping": {"active_count": 0, "items": []},
            "meals": [],
            "health_reminders": [],
            "family": family,
            "empty_state": True,
        }

    return router
