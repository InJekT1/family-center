import os
import re
import json
import secrets
import hmac
import hashlib
import math
import ipaddress
from urllib.parse import quote, urlsplit
from datetime import datetime, date, timedelta
from fastapi import FastAPI, Depends, Request, Form, UploadFile, File, WebSocket, WebSocketDisconnect
from fastapi.responses import HTMLResponse, RedirectResponse, JSONResponse, Response, FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from passlib.context import CryptContext

from . import models, database, english_data, realtime, health_ai
from .legacy_helpers import (
    check_password_errors, format_money, format_date_ru, format_age_ru,
    MONTHS_RU_NOM, safe_external_url, is_safe_push_endpoint,
    normalize_expiry_date, format_expiry_ru,
)
from .legacy_permissions import (
    can_user_see, can_access_task, can_access_task_item,
    can_access_chat_room, chat_room_recipient_ids,
)
from .legacy_periods import (
    _month_day, _period_dates, get_current_period_label, get_next_period_label,
)
from .legacy_security import make_session_cookie, read_session_cookie
from .legacy_chat_helpers import ensure_default_chat_rooms
from .legacy_dashboard_helpers import (
    group_shopping_by_store, group_visible_recipes,
    serialize_purchase_receipts, build_weekly_meal_data,
    build_dated_meal_plans, build_birthday_list,
)
from .legacy_request_context import (
    register_module_permission_middleware,
    resolve_current_user,
)
try:
    from . import push_service
except Exception:
    push_service = None

models.Base.metadata.create_all(bind=database.engine)
realtime.run_auto_migrations()

VOICE_UPLOAD_DIR = os.getenv("VOICE_UPLOAD_DIR", "/data/voice" if os.path.isdir("/data") else "uploads/voice")
os.makedirs(VOICE_UPLOAD_DIR, exist_ok=True)

app = FastAPI(title="Семейный Центр")

@app.get("/static/voice/{filename}")
def deny_public_voice_files(filename: str):
    # Старые голосовые файлы больше не должны быть доступны напрямую через static.
    return Response(status_code=404)


@app.get("/sw.js", include_in_schema=False)
def serve_service_worker():
    # Allow the worker to control the whole app, not only the /static/ directory.
    return FileResponse(
        "static/sw.js",
        media_type="application/javascript",
        headers={"Service-Worker-Allowed": "/", "Cache-Control": "no-cache"},
    )


app.mount("/static", StaticFiles(directory="static"), name="static")


register_module_permission_middleware(app, database, models.User, read_session_cookie)


templates = Jinja2Templates(directory="templates")
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

with database.SessionLocal() as db_init:
    english_data.seed_english_words(db_init)




templates.env.filters["money"] = format_money
templates.env.filters["date_ru"] = format_date_ru


templates.env.filters["age_ru"] = format_age_ru
templates.env.filters["expiry_ru"] = format_expiry_ru



def get_salary_cycle_status(db: Session, family_id: int, period_label: str):
    """Configured contributors must explicitly mark their salary/advance in the shared budget."""
    participants = db.query(models.User).filter(
        models.User.family_id == family_id,
        models.User.salary_day != None
    ).order_by(models.User.display_name).all()
    if not participants:
        return {"configured": [], "missing": [], "close_day": 9, "end_date": _period_dates(period_label)[1]}

    marked_user_ids = {
        row[0] for row in db.query(models.Transaction.user_id).filter(
            models.Transaction.family_id == family_id,
            models.Transaction.period_label == period_label,
            models.Transaction.is_archived == False,
            models.Transaction.is_personal == False,
            models.Transaction.type == "income",
            models.Transaction.is_salary_contribution == True,
        ).distinct().all()
    }
    missing = [person for person in participants if person.id not in marked_user_ids]
    return {
        "configured": participants,
        "missing": missing,
        "close_day": max(int(person.salary_day) for person in participants),
        "end_date": _period_dates(period_label)[1],
    }



def get_current_user(request: Request, db: Session = Depends(database.get_db)):
    return resolve_current_user(
        request, db, models.User, read_session_cookie, realtime.now_msk
    )

from .legacy_account_routes import register_legacy_account_routes

globals().update(register_legacy_account_routes(
    app, database, models, Request, Session, Depends, Form, RedirectResponse,
    get_current_user, realtime, templates, pwd_context, check_password_errors,
    make_session_cookie, get_current_period_label, _period_dates, _month_day,
    datetime, timedelta, quote, re, secrets,
))


@app.websocket("/ws/{family_id}/{user_id}")
async def websocket_endpoint(websocket: WebSocket, family_id: int, user_id: int):
    authenticated_id = read_session_cookie(websocket.cookies.get("user_id"))
    if authenticated_id is None or authenticated_id != user_id:
        await websocket.close(code=1008)
        return
    db = database.SessionLocal()
    try:
        member = db.query(models.User).filter(
            models.User.id == authenticated_id,
            models.User.family_id == family_id
        ).first()
        if not member:
            await websocket.close(code=1008)
            return
        await realtime.manager.connect(family_id, authenticated_id, websocket)
        try:
            while True:
                await websocket.receive_text()
        except WebSocketDisconnect:
            realtime.manager.disconnect(family_id, websocket)
    finally:
        db.close()
from .legacy_dashboard_routes import register_legacy_dashboard_routes

globals().update(register_legacy_dashboard_routes(
    app,
    database,
    models,
    Request,
    Session,
    Depends,
    HTMLResponse,
    get_current_user,
    templates,
    realtime,
    _period_dates,
    get_current_period_label,
    get_next_period_label,
    get_salary_cycle_status,
    ensure_default_chat_rooms,
    can_user_see,
    group_shopping_by_store,
    group_visible_recipes,
    serialize_purchase_receipts,
    build_weekly_meal_data,
    build_dated_meal_plans,
    build_birthday_list,
    can_access_task,
    can_access_task_item,
    health_ai,
    english_data,
    datetime,
    timedelta,
    json,
))
from .legacy_finance_routes import register_legacy_finance_routes

globals().update(register_legacy_finance_routes(
    app, database, models, Request, Session, Depends, Form, RedirectResponse,
    get_current_user, realtime, can_user_see, get_current_period_label,
))
from .legacy_shopping_routes import register_legacy_shopping_routes

globals().update(register_legacy_shopping_routes(
    app, database, models, Request, Session, Depends, Form, RedirectResponse,
    get_current_user, realtime, get_current_period_label, safe_external_url,
))
from .legacy_task_routes import register_legacy_task_routes
from .legacy_family_calendar_routes import register_legacy_family_calendar_routes

globals().update(register_legacy_task_routes(
    app, database, models, Request, Session, Depends, Form, RedirectResponse,
    get_current_user, realtime, can_access_task, can_access_task_item,
))
globals().update(register_legacy_family_calendar_routes(
    app, database, models, Request, Session, Depends, Form, RedirectResponse,
    get_current_user, can_user_see,
))
from .legacy_recipe_routes import register_legacy_recipe_routes

globals().update(register_legacy_recipe_routes(
    app, database, models, Request, Session, Depends, Form, RedirectResponse,
    get_current_user, can_user_see,
))
from .legacy_chat_routes import register_legacy_chat_routes

globals().update(register_legacy_chat_routes(
    app, database, models, Request, Session, Depends, Form, UploadFile, File,
    RedirectResponse, Response, FileResponse, get_current_user, realtime,
    health_ai, chat_room_recipient_ids, lambda: push_service, lambda: VOICE_UPLOAD_DIR,
))
from .legacy_mealplan_routes import register_legacy_mealplan_routes

globals().update(register_legacy_mealplan_routes(
    app, database, models, Request, Session, Depends, Form, RedirectResponse,
    get_current_user, can_user_see,
))
# --- ДЕЛА: ЗАДАЧИ С ТАЙМИНГОМ, КАЛЕНДАРЬ И РЕДАКТИРОВАНИЕ ДР ---
# --- МЕССЕНДЖЕР (ЧАТЫ, REAL-TIME СООБЩЕНИЯ, РЕДАКТИРОВАНИЕ, ГОЛОСОВЫЕ) ---
# --- МОДУЛЬ 3: АВТО И ЕЖЕНЕДЕЛЬНЫЙ ПРОБЕГ ---
from .legacy_car_routes import register_legacy_car_routes

globals().update(register_legacy_car_routes(
    app, database, models, Request, Session, Depends, Form, RedirectResponse,
    get_current_user, realtime, get_current_period_label,
))

from .legacy_english_routes import register_legacy_english_routes

globals().update(register_legacy_english_routes(
    app, database, models, Request, Session, Depends, Form, UploadFile, File,
    JSONResponse, RedirectResponse, get_current_user, realtime, english_data,
))
from .legacy_family_controls_routes import register_legacy_family_controls_routes

globals().update(register_legacy_family_controls_routes(
    app, database, models, Request, Session, Depends, Form, RedirectResponse,
    get_current_user, realtime, can_user_see, get_current_period_label,
    lambda: push_service,
))

from .legacy_finance_routes import register_legacy_finance_period_routes

globals().update(register_legacy_finance_period_routes(
    app, database, models, Request, Session, Depends, Form, RedirectResponse,
    get_current_user, realtime, can_user_see, get_current_period_label,
    get_next_period_label,
))
from .legacy_health_storage_routes import register_legacy_health_storage_routes

globals().update(register_legacy_health_storage_routes(
    app, database, models, Request, Session, Depends, Form, RedirectResponse,
    get_current_user, realtime, normalize_expiry_date,
))

from .legacy_integration_routes import register_legacy_integration_routes

globals().update(register_legacy_integration_routes(
    app, database, models, Request, Session, Depends, Form, RedirectResponse,
    get_current_user, realtime, can_access_chat_room, is_safe_push_endpoint,
    lambda: push_service, re,
))

from .legacy_background import register_legacy_background_jobs

_scheduled_push_tick = register_legacy_background_jobs(
    app, database, models, realtime, push_service, can_user_see
)


def _run_scheduled_push_tick():
    return _scheduled_push_tick(push_service_override=push_service)
