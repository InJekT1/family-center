"""Compatibility request-context helpers for the legacy FastAPI application.

These functions are dependency-injected to keep the legacy entry point thin
without changing existing route URLs or authorization behavior.
"""
from fastapi import Request
from fastapi.responses import RedirectResponse


MODULE_PERMISSION_RULES = (
    (("/transaction", "/category", "/mandatory", "/piggy", "/budget"), "show_budget"),
    (("/shopping",), "show_shopping"),
    (("/recipe", "/mealplan"), "show_recipes"),
    (("/car",), "show_auto"),
    (("/english",), "show_english"),
    (("/health",), "show_health"),
    (("/storage",), "show_storage"),
    (("/bday",), "show_bdays"),
    (("/cal",), "show_tasks"),
    (("/status",), "show_statuses"),
    (("/chat", "/api/chat"), "show_chat"),
)


def register_module_permission_middleware(app, database, user_model, read_session_cookie):
    """Register the legacy module-visibility gate using injected app dependencies."""

    @app.middleware("http")
    async def enforce_module_permissions(request: Request, call_next):
        path = request.url.path
        required = next(
            (flag for prefixes, flag in MODULE_PERMISSION_RULES if path.startswith(prefixes)),
            None,
        )
        if required:
            user_id = read_session_cookie(request.cookies.get("user_id"))
            if user_id:
                with database.SessionLocal() as permission_db:
                    actor = permission_db.query(user_model).filter(
                        user_model.id == user_id
                    ).first()
                    if not actor or not getattr(actor, required, False):
                        return RedirectResponse(
                            url="/?tab=settings&err=Доступ%20к%20разделу%20ограничен",
                            status_code=303,
                        )
        return await call_next(request)


def resolve_current_user(request, db, user_model, read_session_cookie, now_msk):
    """Resolve the legacy signed-cookie user and preserve last-seen updates."""
    user_id = read_session_cookie(request.cookies.get("user_id"))
    if not user_id:
        return None
    user = db.query(user_model).filter(user_model.id == user_id).first()
    if user:
        now = now_msk()
        if not user.last_seen or (now - user.last_seen).total_seconds() >= 180:
            user.last_seen = now
            db.commit()
    return user
