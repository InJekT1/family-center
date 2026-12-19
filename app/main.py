import os
import logging
import re
import json
import secrets
import hmac
import hashlib
import math
import calendar
from email.utils import parsedate_to_datetime
from zoneinfo import ZoneInfo
from urllib.parse import quote, urlsplit
from datetime import datetime, date, timedelta
from fastapi import FastAPI, Depends, Request, Form, UploadFile, File, WebSocket, WebSocketDisconnect
from fastapi.responses import HTMLResponse, RedirectResponse, JSONResponse, Response, FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from sqlalchemy import and_, case, func, or_
from sqlalchemy.orm import Session, load_only
from sqlalchemy.exc import IntegrityError
import httpx
from passlib.context import CryptContext

from . import models, database, english_data, realtime, health_ai
push_service = None


def _get_push_service():
    """Import push/crypto dependencies only when a push operation is actually used."""
    global push_service
    if push_service is None:
        from . import push_service as push_module
        push_service = push_module
    return push_service

def _send_push_to_users_safely(*args, **kwargs):
    """Keep chat/status mutations available when optional push delivery is unavailable."""
    try:
        return _get_push_service().send_push_to_users(*args, **kwargs)
    except Exception:
        logging.getLogger(__name__).exception("Push notification delivery failed")
        return set()

_RECIPE_UNITS = {
    "г": ("mass", 1.0, "г"), "гр": ("mass", 1.0, "г"),
    "грамм": ("mass", 1.0, "г"), "кг": ("mass", 1000.0, "кг"),
    "мл": ("volume", 1.0, "мл"), "л": ("volume", 1000.0, "л"),
    "шт": ("count", 1.0, "шт."),
}
_RECIPE_AMOUNT_PREFIX = re.compile(
    r"^\s*(\d+(?:[.,]\d+)?)\s*(кг|грамм|гр|г|л|мл|шт\.?)\s+(.+?)\s*$", re.I
)
_RECIPE_AMOUNT_SUFFIX = re.compile(
    r"^\s*(.+?)\s*[-–—:]?\s+(\d+(?:[.,]\d+)?)\s*(кг|грамм|гр|г|л|мл|шт\.?)\s*$", re.I
)


def _parse_recipe_ingredient(value):
    """Split an ingredient into product name and an optional normalized quantity."""
    clean = " ".join((value or "").split()).strip(" ,;")
    match = _RECIPE_AMOUNT_PREFIX.match(clean)
    if match:
        amount_text, unit_text, product = match.groups()
    else:
        match = _RECIPE_AMOUNT_SUFFIX.match(clean)
        if not match:
            return clean, "", None, None
        product, amount_text, unit_text = match.groups()
    unit = _RECIPE_UNITS.get(unit_text.casefold().rstrip("."))
    try:
        amount = float(amount_text.replace(",", "."))
    except ValueError:
        return clean, "", None, None
    if not product.strip() or not unit or not math.isfinite(amount) or amount <= 0:
        return clean, "", None, None
    dimension, factor, display_unit = unit
    base_amount = amount * factor
    quantity = f"{amount:g}".replace(".", ",") + " " + display_unit
    return " ".join(product.split()), quantity, dimension, base_amount


def _parse_shopping_weight(value):
    """Parse a cart weight field such as '250 г' into a comparable base quantity."""
    match = re.match(
        r"^\s*(\d+(?:[.,]\d+)?)\s*(кг|грамм|гр|г|л|мл|шт\.?)\s*$",
        value or "", flags=re.I
    )
    if not match:
        return None, None
    amount_text, unit_text = match.groups()
    unit = _RECIPE_UNITS.get(unit_text.casefold().rstrip("."))
    try:
        amount = float(amount_text.replace(",", "."))
    except ValueError:
        return None, None
    if not unit or not math.isfinite(amount) or amount < 0:
        return None, None
    return unit[0], amount * unit[1]


def _format_shopping_weight(dimension, base_amount):
    if dimension == "mass":
        amount, unit = (base_amount / 1000.0, "кг") if base_amount >= 1000 else (base_amount, "г")
    elif dimension == "volume":
        amount, unit = (base_amount / 1000.0, "л") if base_amount >= 1000 else (base_amount, "мл")
    else:
        amount, unit = base_amount, "шт."
    return f"{amount:g}".replace(".", ",") + " " + unit


def _recipe_ingredient_identity(value):
    """Return a quantity-free, case-insensitive product key."""
    name, _, _, _ = _parse_recipe_ingredient(value)
    return " ".join(name.split()).casefold()


def _aggregate_recipe_ingredients(recipe_ingredients):
    """Deduplicate recipe ingredients and add quantities only for recognized units."""
    unit_defs = {
        "г": ("mass", 1.0, "г"), "гр": ("mass", 1.0, "г"), "грамм": ("mass", 1.0, "г"),
        "кг": ("mass", 1000.0, "кг"),
        "мл": ("volume", 1.0, "мл"), "л": ("volume", 1000.0, "л"),
        "шт": ("count", 1.0, "шт."),
    }
    prefix = re.compile(r"^\s*(\d+(?:[.,]\d+)?)\s*(кг|грамм|гр|г|л|мл|шт\.?)\s+(.+?)\s*$", re.I)
    suffix = re.compile(r"^\s*(.+?)\s*[-–—:]?\s+(\d+(?:[.,]\d+)?)\s*(кг|грамм|гр|г|л|мл|шт\.?)\s*$", re.I)

    entries = []
    positions = {}
    totals = {}

    def add(raw):
        clean = " ".join((raw or "").split()).strip(" ,;")
        if not clean:
            return
        match = prefix.match(clean)
        if match:
            amount_text, unit_text, product = match.groups()
        else:
            match = suffix.match(clean)
            if not match:
                key = clean.casefold()
                if key not in positions:
                    positions[key] = len(entries)
                    entries.append(clean)
                return
            product, amount_text, unit_text = match.groups()

        product = " ".join(product.strip(" -–—:").split())
        unit_key = unit_text.casefold().rstrip(".")
        unit_def = unit_defs.get(unit_key)
        try:
            amount = float(amount_text.replace(",", "."))
        except ValueError:
            unit_def = None
        if not product or not unit_def or not math.isfinite(amount) or amount <= 0:
            key = clean.casefold()
            if key not in positions:
                positions[key] = len(entries)
                entries.append(clean)
            return

        dimension, factor, _ = unit_def
        key = (dimension, product.casefold())
        if key not in positions:
            positions[key] = len(entries)
            entries.append(None)
            totals[key] = {"amount": 0.0, "product": product, "dimension": dimension}
        totals[key]["amount"] += amount * factor

    for raw_recipe in recipe_ingredients or []:
        for part in re.split(r",(?!\d)|[;\n]+", raw_recipe or ""):
            add(part)

    for key, index in positions.items():
        if isinstance(key, tuple):
            total = totals[key]["amount"]
            dimension = key[0]
            if dimension == "mass":
                amount, unit = (total / 1000.0, "кг") if total >= 1000 else (total, "г")
            elif dimension == "volume":
                amount, unit = (total / 1000.0, "л") if total >= 1000 else (total, "мл")
            else:
                amount, unit = total, "шт."
            amount_text = f"{amount:g}".replace(".", ",")
            entries[index] = f"{amount_text} {unit} {totals[key]['product']}"
    return entries


def _estimate_recipe_ingredient_costs(ingredients, shopping_history):
    """Estimate recipe costs from the latest known price per package and package size.

    max_price is deliberately ignored: it is a spending limit, not a purchase price.
    """
    latest_prices = {}
    latest_order = {}
    # A single pass avoids sorting the full shopping history on every menu render.
    # Preserve the original ordering rule: newest bought_at, then greatest item id.
    for item in shopping_history or []:
        product_key = _recipe_ingredient_identity(item.name or "")
        price_basis_weight = getattr(item, "price_weight", "") or item.weight or ""
        dimension, package_amount = _parse_shopping_weight(price_basis_weight)
        price = item.last_price if (item.last_price or 0) > 0 else (item.actual_price or 0)
        if not product_key or not dimension or not package_amount or package_amount <= 0:
            continue
        if not math.isfinite(price) or price <= 0:
            continue
        order_key = (str(item.bought_at or ""), int(item.id or 0))
        if order_key < latest_order.get(product_key, ("", -1)):
            continue
        latest_order[product_key] = order_key
        latest_prices[product_key] = {
            "dimension": dimension,
            "package_amount": package_amount,
            "package_weight": price_basis_weight,
            "package_price": float(price),
        }

    details = []
    total = 0.0
    priced_count = 0
    for ingredient in ingredients or []:
        product, quantity, dimension, amount = _parse_recipe_ingredient(ingredient)
        product_key = _recipe_ingredient_identity(product)
        price_data = latest_prices.get(product_key)
        estimated = None
        if (
            price_data and dimension and amount is not None
            and price_data["dimension"] == dimension
        ):
            estimated = round(
                price_data["package_price"] * amount / price_data["package_amount"], 2
            )
            total += estimated
            priced_count += 1
        details.append({
            "name": product or ingredient,
            "quantity": quantity,
            "priced": estimated is not None,
            "estimated_cost": estimated,
            "package_weight": price_data["package_weight"] if price_data else "",
            "package_price": price_data["package_price"] if price_data else None,
        })
    return {
        "items": details,
        "total": round(total, 2),
        "priced_count": priced_count,
        "unpriced_count": max(0, len(details) - priced_count),
        "item_count": len(details),
    }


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


@app.middleware("http")
async def enforce_module_permissions(request: Request, call_next):
    # SameSite cookies are the primary CSRF mitigation; validate an explicit
    # browser Origin as defense in depth for every state-changing HTTP request.
    if request.method.upper() in {"POST", "PUT", "PATCH", "DELETE"}:
        origin = request.headers.get("origin")
        origin_scheme = urlsplit(origin).scheme.lower() if origin else ""
        external_scheme = _external_origin_scheme(
            request.scope.get("scheme"),
            request.headers.get("x-forwarded-proto"),
        )
        if origin and (
            origin_scheme != external_scheme
            or not _is_same_origin_websocket(origin, request.headers.get("host"))
        ):
            return JSONResponse(
                {"error": "cross_origin_request_rejected"},
                status_code=403,
                headers={"Cache-Control": "no-store"},
            )
    path = request.url.path
    module_rules = [
        (("/transaction", "/category", "/mandatory", "/piggy", "/budget"), "show_budget"),
        (("/shopping", "/store"), "show_shopping"),
        (("/recipe", "/mealplan"), "show_recipes"),
        (("/car",), "show_auto"),
        (("/english",), "show_english"),
        (("/health",), "show_health"),
        (("/storage",), "show_storage"),
        (("/bday",), "show_bdays"),
        (("/cal",), "show_tasks"),
        (("/status",), "show_statuses"),
        (("/chat", "/api/chat"), "show_chat"),
    ]
    required = next((flag for prefixes, flag in module_rules if path.startswith(prefixes)), None)
    if required:
        claims = read_session_claims(request.cookies.get("user_id"))
        if claims:
            user_id, session_version = claims
            with database.SessionLocal() as permission_db:
                actor = permission_db.query(models.User).filter(models.User.id == user_id).first()
                if not actor or int(actor.session_version or 1) != session_version:
                    return RedirectResponse(url="/", status_code=303)
                if not getattr(actor, required, False):
                    return RedirectResponse(url="/?tab=settings&err=module_access_disabled", status_code=303)
    return await call_next(request)


templates = Jinja2Templates(directory="templates")
templates.env.globals["_recipe_ingredient_identity"] = _recipe_ingredient_identity
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

with database.SessionLocal() as db_init:
    english_data.seed_english_words(db_init)

def check_password_errors(pw: str) -> str:
    missing = []
    if len(pw) < 8:
        missing.append("минимум 8 символов")
    if not re.search(r"[A-ZА-Я]", pw):
        missing.append("заглавная буква (A-Z)")
    if not re.search(r"[a-zа-я]", pw):
        missing.append("строчная буква (a-z)")
    if not re.search(r"\d", pw):
        missing.append("цифра (0-9)")
    if not re.search(r"[!@#$%^&*()_+\-=\[\]{};':\"\\|,.<>\/?]", pw):
        missing.append("спецсимвол (!@#$% и т.д.)")
    if missing:
        return "Вы ввели неподходящий пароль, попробуйте снова. Отсутствует: " + ", ".join(missing) + "."
    return ""

def can_user_see(obj, user_id: int) -> bool:
    if getattr(obj, "owner_id", None) == user_id:
        return True
    allowed = getattr(obj, "allowed_users", "") or ""
    if allowed.strip():
        ids = [int(x) for x in allowed.split(",") if x.strip().isdigit()]
        return user_id in ids
    return bool(getattr(obj, "is_shared", True))

def can_access_task(obj, user) -> bool:
    """При выключенном модуле оставляет доступ только к явно общим или назначенным задачам."""
    if user.show_tasks:
        return can_user_see(obj, user.id)
    allowed = getattr(obj, "allowed_users", "") or ""
    allowed_ids = {int(x) for x in allowed.split(",") if x.strip().isdigit()}
    return bool(getattr(obj, "is_shared", False)) or user.id in allowed_ids


def can_access_task_item(item, user, db: Session) -> bool:
    """Задачи внутри списка наследуют доступность самого списка."""
    if item.list_id is not None:
        task_list = db.query(models.TaskList).filter(
            models.TaskList.id == item.list_id,
            models.TaskList.family_id == user.family_id
        ).first()
        return bool(task_list and can_access_task(task_list, user))
    return can_access_task(item, user)


def resolve_health_patient_id(db: Session, family_id: int, patient_name: str):
    """Resolve a patient only when the family has exactly one matching display name."""
    normalized = (patient_name or "").strip().casefold()
    if not normalized:
        return None
    matches = [
        member.id for member in db.query(models.User).filter(
            models.User.family_id == family_id
        ).all()
        if (member.display_name or "").strip().casefold() == normalized
    ]
    return matches[0] if len(matches) == 1 else None


def can_access_health_record(record, user) -> bool:
    """Legacy family records stay shared; new records are visible only to author and explicitly linked patient."""
    if not record or not user or record.family_id != user.family_id:
        return False
    creator_id = getattr(record, "created_by_user_id", None)
    if creator_id is None:
        return True
    return creator_id == user.id or getattr(record, "patient_user_id", None) == user.id


def can_manage_health_record(record, user) -> bool:
    """Only the author (or any family member for legacy shared records) may change a health record."""
    if not record or not user or record.family_id != user.family_id:
        return False
    creator_id = getattr(record, "created_by_user_id", None)
    return creator_id is None or creator_id == user.id


def can_access_chat_room(room, user) -> bool:
    if not room or room.family_id != user.family_id:
        return False
    if room.chat_type == "assistant":
        return room.owner_id == user.id
    if room.chat_type == "direct" or (room.chat_type == "group" and room.member_ids):
        member_ids = {
            int(x) for x in (room.member_ids or "").split(",")
            if x.strip().isdigit()
        }
        return user.id in member_ids
    return room.chat_type == "group"


def chat_room_recipient_ids(room, user, db: Session) -> set[int]:
    if room.chat_type == "assistant":
        candidate_ids = {room.owner_id}
    elif room.chat_type in ("direct", "group") and room.member_ids:
        candidate_ids = {
            int(x) for x in room.member_ids.split(",") if x.strip().isdigit()
        }
    elif room.chat_type == "group":
        candidate_ids = None
    else:
        candidate_ids = {user.id}
    query = db.query(models.User.id).filter(
        models.User.family_id == user.family_id,
        models.User.show_chat == True
    )
    if candidate_ids is not None:
        query = query.filter(models.User.id.in_(candidate_ids))
    return {uid for (uid,) in query.all()}


def format_money(value):
    try:
        val = float(value or 0)
        if val.is_integer():
            return f"{int(val):,}".replace(",", " ")
        return f"{val:,.2f}".replace(",", " ")
    except Exception:
        return str(value)

def format_date_ru(value):
    if not value:
        return ""
    if isinstance(value, (datetime, date)):
        return value.strftime("%d.%m.%Y")
    try:
        dt = datetime.strptime(str(value)[:10], "%Y-%m-%d")
        return dt.strftime("%d.%m.%Y")
    except Exception:
        return str(value)

templates.env.filters["money"] = format_money
templates.env.filters["date_ru"] = format_date_ru

def format_age_ru(value):
    try:
        n = abs(int(value))
    except Exception:
        return f"{value} лет"
    if 11 <= (n % 100) <= 14:
        word = "лет"
    elif n % 10 == 1:
        word = "год"
    elif n % 10 in (2, 3, 4):
        word = "года"
    else:
        word = "лет"
    return f"{n} {word}"

MONTHS_RU_NOM = {
    "01": "январь", "02": "февраль", "03": "март", "04": "апрель",
    "05": "май", "06": "июнь", "07": "июль", "08": "август",
    "09": "сентябрь", "10": "октябрь", "11": "ноябрь", "12": "декабрь"
}

def safe_external_url(value: str) -> str:
    raw = str(value or "").strip()
    if not raw or len(raw) > 2048 or any(ord(char) < 32 or char.isspace() for char in raw):
        return ""
    try:
        parsed = urlsplit(raw)
        # Product links must be ordinary web URLs, never script/data URLs or
        # credential-bearing URLs that could leak embedded secrets.
        if (
            parsed.scheme.lower() in ("http", "https")
            and parsed.hostname
            and not parsed.username
            and not parsed.password
        ):
            _ = parsed.port
            return raw
    except ValueError:
        pass
    return ""


def is_safe_push_endpoint(value: str) -> bool:
    return bool(_get_push_service().is_trusted_push_endpoint(value))

def normalize_expiry_date(value):
    raw = str(value or "").strip()
    if not raw:
        return ""
    if re.fullmatch(r"(0[1-9]|1[0-2])[./](19|20)\d{2}", raw):
        month, year = re.split(r"[./]", raw)
        return f"{year}-{month}"
    if re.fullmatch(r"(19|20)\d{2}-(0[1-9]|1[0-2])", raw):
        return raw
    return ""


def format_expiry_ru(value):
    s = str(value or "").strip()
    if len(s) >= 7 and s[4] == "-":
        yr, mo = s[:4], s[5:7]
        return f"{MONTHS_RU_NOM.get(mo, mo)} {yr}"
    if len(s) >= 7 and s[2] == ".":
        mo, yr = s[:2], s[3:7]
        return f"{MONTHS_RU_NOM.get(mo, mo)} {yr}"
    return s

templates.env.filters["age_ru"] = format_age_ru
templates.env.filters["expiry_ru"] = format_expiry_ru


def _month_day(year: int, month: int, requested_day: int) -> date:
    """Return a date clamped to the last calendar day of the requested month."""
    first_next = date(year + (1 if month == 12 else 0), 1 if month == 12 else month + 1, 1)
    last_day = (first_next - timedelta(days=1)).day
    return date(year, month, min(max(int(requested_day), 1), last_day))


def _period_dates(period_label: str):
    try:
        start_raw, end_raw = [part.strip() for part in period_label.split("–", 1)]
        return (
            datetime.strptime(start_raw, "%d.%m.%Y").date(),
            datetime.strptime(end_raw, "%d.%m.%Y").date(),
        )
    except (ValueError, TypeError):
        return None, None


def get_current_period_label(close_day: int = 9):
    """Default cycle remains 10th–9th; configured close days are supported."""
    today = realtime.now_msk().date()
    close_day = min(max(int(close_day or 9), 1), 31)
    this_close = _month_day(today.year, today.month, close_day)
    if today > this_close:
        start = this_close + timedelta(days=1)
        next_month = 1 if today.month == 12 else today.month + 1
        next_year = today.year + (1 if today.month == 12 else 0)
        end = _month_day(next_year, next_month, close_day)
    else:
        prev_month = 12 if today.month == 1 else today.month - 1
        prev_year = today.year - (1 if today.month == 1 else 0)
        start = _month_day(prev_year, prev_month, close_day) + timedelta(days=1)
        end = this_close
    return f"{start.strftime('%d.%m.%Y')} – {end.strftime('%d.%m.%Y')}"


def get_next_period_label(period_label: str, close_day: int = 9) -> str:
    """Start the next cycle the day after the previous close; end on the next configured payday."""
    try:
        _, end_date = _period_dates(period_label)
        if not end_date:
            return get_current_period_label(close_day)
        start = end_date + timedelta(days=1)
        close_day = min(max(int(close_day or 9), 1), 31)
        if start.day <= close_day:
            end = _month_day(start.year, start.month, close_day)
        else:
            next_month = 1 if start.month == 12 else start.month + 1
            next_year = start.year + (1 if start.month == 12 else 0)
            end = _month_day(next_year, next_month, close_day)
        return f"{start.strftime('%d.%m.%Y')} – {end.strftime('%d.%m.%Y')}"
    except (ValueError, TypeError):
        return get_current_period_label(close_day)


def _lock_family_budget(db: Session, family_id: int) -> bool:
    """Serialize shared-ledger mutations with free-balance calculations."""
    changed = db.query(models.Family).filter(
        models.Family.id == family_id,
    ).update({
        models.Family.current_period: models.Family.current_period,
    }, synchronize_session=False)
    return changed == 1


def _claim_budget_operation(db: Session, family_id: int, user_id: int, operation_key: str, operation_type: str) -> bool:
    """Atomically claim a one-use key so a repeated form submission cannot move money twice."""
    key = (operation_key or "").strip()
    if not key:
        # Keep compatibility with older clients; current app forms always send a key.
        return True
    if len(key) > 128:
        return False
    db.add(models.BudgetOperation(
        family_id=family_id,
        user_id=user_id,
        operation_key=key,
        operation_type=operation_type,
        created_at=realtime.now_msk(),
    ))
    try:
        db.flush()
        return True
    except IntegrityError:
        db.rollback()
        return False


def _record_piggy_operation(
    db: Session, bank, user, operation_type: str, amount: float,
    comment: str = "",
):
    """Persist a savings movement with a balance snapshot for later auditing."""
    db.add(models.PiggyBankOperation(
        family_id=bank.family_id,
        bank_id=bank.id,
        bank_name=bank.name or "Копилка",
        user_id=user.id if user else None,
        author_name=user.display_name if user else "Система",
        operation_type=operation_type,
        amount=round(float(amount), 2),
        balance_after=round(float(bank.current_amount or 0.0), 2),
        comment=(comment or "")[:500],
        created_at=realtime.now_msk(),
    ))


def _budget_close_state(db: Session, family):
    """Financial state fingerprint used to prevent destructive undo after new activity."""
    cars = db.query(models.CarProfile).filter(
        models.CarProfile.family_id == family.id
    ).order_by(models.CarProfile.id.asc()).all()
    car = cars[0] if cars else None
    banks = db.query(models.PiggyBank).filter(
        models.PiggyBank.family_id == family.id,
        models.PiggyBank.is_shared == True,
    ).order_by(models.PiggyBank.id).all()
    mandatory = db.query(models.MandatoryPayment).filter(
        models.MandatoryPayment.family_id == family.id,
        models.MandatoryPayment.is_shared == True,
    ).order_by(models.MandatoryPayment.id).all()
    income_confirmations = db.query(models.BudgetIncomeConfirmation).filter(
        models.BudgetIncomeConfirmation.family_id == family.id,
    ).order_by(models.BudgetIncomeConfirmation.id).all()
    transactions = db.query(models.Transaction).filter(
        models.Transaction.family_id == family.id,
        models.Transaction.is_personal == False,
    ).order_by(models.Transaction.id).all()
    return {
        "family": {
            "current_period": family.current_period,
            "food_fund_budget": family.food_fund_budget,
            "food_fund_spent": family.food_fund_spent,
            "household_fund_budget": family.household_fund_budget,
            "household_fund_spent": family.household_fund_spent,
        },
        "car": ({
            "id": car.id,
            "maintenance_fund": car.maintenance_fund,
            "fuel_spent_month": car.fuel_spent_month,
        } if car else None),
        "cars": [
            {
                "id": item.id,
                "maintenance_fund": item.maintenance_fund,
                "fuel_spent_month": item.fuel_spent_month,
            }
            for item in cars
        ],
        "banks": [
            {"id": bank.id, "current_amount": bank.current_amount}
            for bank in banks
        ],
        "mandatory": [
            {
                "id": payment.id,
                "is_paid_this_month": bool(payment.is_paid_this_month),
                "default_amount": payment.default_amount,
            }
            for payment in mandatory
        ],
        # Confirmations for the newly opened period are also financial-cycle
        # state. A later reopen must not silently retain them for a future retry.
        "income_confirmations": [
            {
                "id": item.id,
                "user_id": item.user_id,
                "period_label": item.period_label,
                "status": item.status,
                "confirmed_at": item.confirmed_at.isoformat() if item.confirmed_at else None,
            }
            for item in income_confirmations
        ],
        "transactions": [
            {
                "id": transaction.id,
                "user_id": transaction.user_id,
                "type": transaction.type,
                "category": transaction.category,
                "comment": transaction.comment,
                "amount": transaction.amount,
                "is_personal": bool(transaction.is_personal),
                "is_salary_contribution": bool(transaction.is_salary_contribution),
                "period_label": transaction.period_label,
                "is_archived": bool(transaction.is_archived),
            }
            for transaction in transactions
        ],
    }


def _invalidate_budget_income_confirmation(db: Session, family_id: int, user_id: int, period_label: str):
    if not period_label:
        return
    db.query(models.BudgetIncomeConfirmation).filter(
        models.BudgetIncomeConfirmation.family_id == family_id,
        models.BudgetIncomeConfirmation.user_id == user_id,
        models.BudgetIncomeConfirmation.period_label == period_label,
    ).delete(synchronize_session=False)

def get_salary_cycle_status(db: Session, family_id: int, period_label: str):
    """Every configured member confirms all shared income is entered, or none is expected."""
    participants = db.query(models.User).filter(
        models.User.family_id == family_id,
        models.User.salary_day != None
    ).order_by(models.User.display_name).all()
    if not participants:
        return {"configured": [], "missing": [], "status_by_user": {}, "close_day": 9, "end_date": _period_dates(period_label)[1]}

    confirmations = db.query(models.BudgetIncomeConfirmation).filter(
        models.BudgetIncomeConfirmation.family_id == family_id,
        models.BudgetIncomeConfirmation.period_label == period_label,
    ).all()
    status_by_user = {row.user_id: row.status for row in confirmations}
    missing = [person for person in participants if person.id not in status_by_user]
    return {
        "configured": participants,
        "missing": missing,
        "status_by_user": status_by_user,
        "close_day": max(int(person.salary_day) for person in participants),
        "end_date": _period_dates(period_label)[1],
    }


def _session_secret() -> bytes:
    configured = os.getenv("SESSION_SECRET")
    if configured:
        return configured.encode("utf-8")
    secret_path = "/data/.family_session_secret" if os.path.isdir("/data") else ".family_session_secret"
    try:
        if os.path.exists(secret_path):
            with open(secret_path, "rb") as handle:
                value = handle.read().strip()
                if value:
                    return value
        value = secrets.token_bytes(48)
        fd = os.open(secret_path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "wb") as handle:
            handle.write(value)
        return value
    except FileExistsError:
        with open(secret_path, "rb") as handle:
            return handle.read().strip()
    except OSError as exc:
        raise RuntimeError("Set SESSION_SECRET to a stable secret in the deployment environment") from exc


def make_session_cookie(user_id: int, session_version: int = 1) -> str:
    raw = f"{int(user_id)}.{max(1, int(session_version))}"
    signature = hmac.new(_session_secret(), raw.encode("ascii"), hashlib.sha256).hexdigest()
    return raw + "." + signature


def read_session_claims(value: str | None) -> tuple[int, int] | None:
    if not value:
        return None
    parts = value.split(".")
    # Keep existing signed cookies valid as version 1 during the schema rollout.
    # A logout or password change increments the DB version and revokes them.
    if len(parts) == 2:
        raw_user_id, supplied = parts
        raw_version = "1"
        signed = raw_user_id
    elif len(parts) == 3:
        raw_user_id, raw_version, supplied = parts
        signed = f"{raw_user_id}.{raw_version}"
    else:
        return None
    if not raw_user_id.isdigit() or not raw_version.isdigit() or len(supplied) != 64:
        return None
    expected = hmac.new(_session_secret(), signed.encode("ascii"), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(supplied, expected):
        return None
    user_id, version = int(raw_user_id), int(raw_version)
    if user_id <= 0 or version <= 0:
        return None
    return user_id, version


def read_session_cookie(value: str | None) -> int | None:
    claims = read_session_claims(value)
    return claims[0] if claims else None


def get_current_user(request: Request, db: Session = Depends(database.get_db)):
    claims = read_session_claims(request.cookies.get("user_id"))
    if not claims:
        return None
    user_id, session_version = claims
    u = db.query(models.User).filter(models.User.id == user_id).first()
    if not u or int(u.session_version or 1) != session_version:
        return None
    now = realtime.now_msk()
    if not u.last_seen or (now - u.last_seen).total_seconds() >= 180:
        u.last_seen = now
        db.commit()
    return u

def ensure_default_chat_rooms(family_id: int, user_id: int, db: Session):
    """Создает строго приватный 'Мой личный помощник', 'Общий чат семьи' и быстрые статусы"""
    assistant = db.query(models.ChatRoom).filter(
        models.ChatRoom.family_id == family_id,
        models.ChatRoom.chat_type == "assistant",
        models.ChatRoom.owner_id == user_id
    ).first()
    if not assistant:
        db.add(models.ChatRoom(family_id=family_id, owner_id=user_id, title="Мой личный помощник", chat_type="assistant", updated_at=realtime.now_msk()))

    group = db.query(models.ChatRoom).filter(
        models.ChatRoom.family_id == family_id,
        models.ChatRoom.chat_type == "group"
    ).first()
    if not group:
        db.add(models.ChatRoom(family_id=family_id, title="Общий чат семьи", chat_type="group", updated_at=realtime.now_msk()))

    if db.query(models.QuickStatusButton).filter(models.QuickStatusButton.family_id == family_id).count() == 0:
        for em, lbl in [("🚗", "Выехал домой"), ("🛒", "Я в магазине"), ("📦", "Заберу посылки"), ("😴", "Сплю / занят")]:
            db.add(models.QuickStatusButton(family_id=family_id, emoji=em, label=lbl))

    cleanup_now = realtime.now_msk()
    two_hours_ago = cleanup_now - timedelta(hours=2)
    private_assistant_room_ids = db.query(models.ChatRoom.id).filter(
        models.ChatRoom.family_id == family_id,
        models.ChatRoom.owner_id == user_id,
        models.ChatRoom.chat_type == "assistant",
    ).subquery()
    db.query(models.ChatMessage).filter(
        models.ChatMessage.room_id.in_(private_assistant_room_ids),
        models.ChatMessage.family_id == family_id,
        models.ChatMessage.created_at < two_hours_ago,
        models.ChatMessage.deleted_at == None
    ).update(
        {models.ChatMessage.deleted_at: cleanup_now},
        synchronize_session=False,
    )

    today_start = cleanup_now.replace(hour=0, minute=0, second=0, microsecond=0)
    db.query(models.TaskItem).filter(
        models.TaskItem.family_id == family_id,
        models.TaskItem.is_done == True,
        models.TaskItem.is_archived == False,
        models.TaskItem.completed_at < today_start
    ).update(
        {
            models.TaskItem.is_archived: True,
            models.TaskItem.updated_at: cleanup_now,
        },
        synchronize_session=False,
    )

    db.commit()

def _external_origin_scheme(scope_scheme: str | None, forwarded_proto: str | None = None) -> str:
    """Resolve the browser-facing scheme when TLS terminates at the platform proxy.

    The Origin host is still checked independently against the request Host.
    Only standard HTTP schemes are accepted; comma-separated proxy chains use
    the first (client-facing) forwarded-proto value.
    """
    forwarded = (forwarded_proto or "").split(",", 1)[0].strip().lower()
    if forwarded in ("http", "https"):
        return forwarded
    scheme = (scope_scheme or "").strip().lower()
    if scheme in ("https", "wss"):
        return "https"
    if scheme in ("http", "ws"):
        return "http"
    return ""


def _is_same_origin_websocket(origin: str | None, host: str | None) -> bool:
    """Reject browser WebSocket handshakes initiated by another origin."""
    if not origin or not host:
        return False
    try:
        parsed = urlsplit(origin)
    except ValueError:
        return False
    return (
        parsed.scheme.lower() in ("http", "https")
        and bool(parsed.netloc)
        and parsed.path in ("", "/")
        and not parsed.query
        and not parsed.fragment
        and parsed.username is None
        and parsed.password is None
        and parsed.netloc.casefold() == host.casefold()
    )


@app.websocket("/ws/{family_id}/{user_id}")
async def websocket_endpoint(websocket: WebSocket, family_id: int, user_id: int):
    origin = websocket.headers.get("origin")
    expected_origin_scheme = _external_origin_scheme(
        websocket.scope.get("scheme"),
        websocket.headers.get("x-forwarded-proto"),
    )
    if (
        not origin
        or urlsplit(origin).scheme.lower() != expected_origin_scheme
        or not _is_same_origin_websocket(origin, websocket.headers.get("host"))
    ):
        await websocket.close(code=1008)
        return
    session_claims = read_session_claims(websocket.cookies.get("user_id"))
    authenticated_id = session_claims[0] if session_claims else None
    session_version = session_claims[1] if session_claims else None
    if authenticated_id is None or authenticated_id != user_id:
        await websocket.close(code=1008)
        return
    db = database.SessionLocal()
    try:
        member = db.query(models.User).filter(
            models.User.id == authenticated_id,
            models.User.family_id == family_id
        ).first()
        if not member or int(member.session_version or 1) != session_version:
            await websocket.close(code=1008)
            return
        await realtime.manager.connect(family_id, authenticated_id, websocket)
        try:
            while True:
                await websocket.receive_text()
        except WebSocketDisconnect:
            pass
    finally:
        # Cleanup must run for normal closes and unexpected transport/runtime errors.
        realtime.manager.disconnect(family_id, websocket)
        db.close()

_WEATHER_CACHE = {}
_WEATHER_SUGGEST_CACHE = {}
_WEATHER_USER_AGENT = "FamilyCenter/1.0 (https://github.com/InJekT1/family-center)"
_WEATHER_SYMBOLS = {
    "clearsky": "Ясно", "fair": "Преимущественно ясно",
    "partlycloudy": "Переменная облачность", "cloudy": "Пасмурно",
    "fog": "Туман", "lightrain": "Небольшой дождь", "rain": "Дождь",
    "heavyrain": "Сильный дождь", "lightsnow": "Небольшой снег",
    "snow": "Снег", "heavysnow": "Сильный снег",
    "sleet": "Мокрый снег", "lightrainshowers": "Небольшой дождь",
    "rainshowers": "Ливень", "heavyrainshowers": "Сильный ливень",
    "lightsnowshowers": "Небольшой снегопад", "snowshowers": "Снегопад",
    "heavysnowshowers": "Сильный снегопад", "thunderstorm": "Гроза",
    "rainandthunder": "Дождь с грозой", "heavyrainandthunder": "Сильный дождь с грозой",
}


def _select_weather_place(places, city):
    """Select a geocoded place only when the user's location is unambiguous."""
    if not places:
        return None, "Город не найден. Проверьте название в настройках."
    location_hints = [part.strip().casefold() for part in city.split(",")[1:] if part.strip()]
    if location_hints:
        matched_places = [
            item for item in places
            if all(
                any(hint in str(item.get(field) or '').casefold() for field in ('country', 'admin1', 'admin2'))
                for hint in location_hints
            )
        ]
        if not matched_places:
            return None, 'Не удалось сопоставить город с указанным регионом или страной. Проверьте название в настройках.'
        places = matched_places
    else:
        regions = {
            (str(item.get('country') or '').casefold(), str(item.get('admin1') or '').casefold())
            for item in places
        }
        if len(regions) > 1:
            return None, 'Найдено несколько одноимённых населённых пунктов. Укажите регион или страну в настройках.'

    districts = {str(item.get('admin2') or '').strip().casefold() for item in places if str(item.get('admin2') or '').strip()}
    district_is_selected = any(hint in str(item.get('admin2') or '').casefold() for hint in location_hints for item in places)
    if len(districts) > 1 and not district_is_selected:
        return None, 'В этом регионе есть несколько одноимённых населённых пунктов. Уточните район или округ в настройках.'
    return max(places, key=lambda item: item.get('population') or 0), ''


def _photon_places(features):
    """Normalize Photon/OpenStreetMap search results for weather location selection."""
    places = []
    for feature in features or []:
        properties = feature.get("properties") or {}
        coordinates = (feature.get("geometry") or {}).get("coordinates") or []
        if len(coordinates) < 2 or not properties.get("name"):
            continue
        places.append({
            "name": properties.get("name"),
            "country": properties.get("country"),
            "admin1": properties.get("state") or properties.get("city"),
            "admin2": properties.get("county") or properties.get("district"),
            "country_code": str(properties.get("countrycode") or "").upper(),
            "latitude": coordinates[1],
            "longitude": coordinates[0],
            "population": properties.get("population") or 0,
        })
    return places


def _weather_place_label(place):
    parts = [str(place.get("name") or "").strip()]
    for field in ("admin1", "admin2", "country"):
        value = str(place.get(field) or "").strip()
        if value and value.casefold() not in " ".join(parts).casefold():
            parts.append(value)
    return ", ".join(part for part in parts if part)


def _met_symbol_description(symbol):
    code = str(symbol or "").split("_", 1)[0].casefold()
    return _WEATHER_SYMBOLS.get(code, "Погодные условия уточняются")


def _met_time(value):
    try:
        return datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return None



@app.get("/api/weather/suggest")
async def suggest_weather_city(request: Request, q: str = "", db: Session = Depends(database.get_db)):
    user = get_current_user(request, db)
    if not user:
        return JSONResponse({"error": "Необходим вход в приложение"}, status_code=401)
    query = " ".join((q or "").split())
    if not query:
        return {"suggestions": []}
    if len(query) > 80:
        return {"suggestions": [], "message": "Слишком длинный запрос. Введите название до 80 символов."}
    cache_key = query.casefold()
    now_ts = datetime.now(ZoneInfo("UTC")).timestamp()
    cached = _WEATHER_SUGGEST_CACHE.get(cache_key)
    if cached and now_ts - cached[0] < 300:
        return {"suggestions": cached[1]}
    try:
        async with httpx.AsyncClient(
            timeout=6.0,
            follow_redirects=True,
            headers={"User-Agent": _WEATHER_USER_AGENT, "Accept": "application/geo+json"},
        ) as client:
            response = await client.get(
                "https://photon.komoot.io/api/",
                params=[
                    ("q", query), ("limit", 8), ("lang", "ru"),
                    ("layer", "city"), ("layer", "locality"),
                ],
            )
            response.raise_for_status()
            features = (response.json() or {}).get("features") or []
        suggestions, seen = [], set()
        for feature in features:
            place = feature.get("properties") or {}
            parts = []
            for value in (
                place.get("name"), place.get("state"),
                place.get("county") or place.get("district"), place.get("country")
            ):
                value = str(value or "").strip()
                if value and value.casefold() not in {part.casefold() for part in parts}:
                    parts.append(value)
            label = ", ".join(parts)
            if label and label.casefold() not in seen:
                seen.add(label.casefold())
                suggestions.append({"value": label, "name": place.get("name"), "country": place.get("country")})
        _WEATHER_SUGGEST_CACHE[cache_key] = (now_ts, suggestions)
        return {"suggestions": suggestions}
    except (httpx.HTTPError, ValueError, TypeError) as exc:
        logging.getLogger(__name__).warning("Weather city suggestions failed: %s", exc)
        return {"suggestions": [], "message": "Не удалось загрузить список городов. Можно указать город вручную."}


@app.get("/api/weather")
async def get_weather(request: Request, timezone: str = "", db: Session = Depends(database.get_db)):
    user = get_current_user(request, db)
    if not user:
        return JSONResponse({"error": "Необходим вход в приложение"}, status_code=401)
    city = (getattr(user, "weather_city", "") or "").strip()
    if not city:
        return {"configured": False, "message": "Укажите город в настройках, чтобы показывать погоду и предупреждения."}

    try:
        local_tz = ZoneInfo(timezone) if timezone else ZoneInfo("UTC")
    except (KeyError, ValueError):
        local_tz = ZoneInfo("UTC")
    cache_key = city.casefold() + "|" + local_tz.key
    now_ts = datetime.now(ZoneInfo("UTC")).timestamp()
    cached = _WEATHER_CACHE.get(cache_key)
    if cached and now_ts - cached[0] < cached[1]:
        return cached[2]
    previous_last_modified = cached[3] if cached and len(cached) > 3 else None
    request_headers = {"User-Agent": _WEATHER_USER_AGENT, "Accept": "application/json"}
    conditional_headers = {"If-Modified-Since": previous_last_modified} if previous_last_modified else None

    try:
        async with httpx.AsyncClient(
            timeout=8.0,
            follow_redirects=True,
            headers=request_headers,
        ) as client:
            geo_response = await client.get(
                "https://photon.komoot.io/api/",
                params=[
                    ("q", city.split(",")[0].strip()), ("limit", 20), ("lang", "ru"),
                    ("layer", "city"), ("layer", "locality"),
                ],
            )
            geo_response.raise_for_status()
            places = _photon_places((geo_response.json() or {}).get("features") or [])
            place, selection_error = _select_weather_place(places, city)
            if selection_error:
                return {"configured": True, "available": False, "message": selection_error}
            latitude = round(float(place["latitude"]), 4)
            longitude = round(float(place["longitude"]), 4)
            forecast_response = await client.get(
                "https://api.met.no/weatherapi/locationforecast/2.0/compact",
                params={"lat": latitude, "lon": longitude},
                headers=conditional_headers,
            )
            expires_header = forecast_response.headers.get("Expires")
            response_last_modified = forecast_response.headers.get("Last-Modified")
            if forecast_response.status_code == 304 and cached:
                result = cached[2]
                minimum_ttl = 1800 if str(place.get("country_code") or "").upper() in {"FI", "NO", "SE", "DK", "IS"} else 10800
                ttl = minimum_ttl
                if expires_header:
                    try:
                        ttl = max(ttl, int(parsedate_to_datetime(expires_header).timestamp() - now_ts))
                    except (TypeError, ValueError, OverflowError):
                        pass
                _WEATHER_CACHE[cache_key] = (now_ts, ttl, result, response_last_modified or previous_last_modified)
                return result
            forecast_response.raise_for_status()
            forecast = forecast_response.json()

        properties = forecast.get("properties") or {}
        series = properties.get("timeseries") or []
        if not series:
            raise ValueError("MET Norway returned an empty forecast")
        now_utc = datetime.now(ZoneInfo("UTC"))
        upcoming, current = [], None
        for item in series:
            item_time = _met_time(item.get("time"))
            if not item_time or item_time < now_utc or len(upcoming) >= 12:
                continue
            data = item.get("data") or {}
            instant = (data.get("instant") or {}).get("details") or {}
            period = data.get("next_1_hours") or data.get("next_6_hours") or data.get("next_12_hours") or {}
            summary = period.get("summary") or {}
            details = period.get("details") or {}
            symbol = str(summary.get("symbol_code") or "").split("_", 1)[0].casefold()
            upcoming.append({
                "time": item_time.astimezone(local_tz).strftime("%H:%M"),
                "symbol": symbol,
                "precipitation": float(details.get("precipitation_amount") or 0),
            })
            if current is None:
                current = instant
        if current is None:
            data = series[0].get("data") or {}
            current = (data.get("instant") or {}).get("details") or {}
        if not current or "air_temperature" not in current:
            raise ValueError("MET Norway forecast has no current temperature")

        alerts = []
        snow_hour = next((h for h in upcoming if "snow" in h["symbol"] and h["precipitation"] > 0.1), None)
        rain_hour = next((h for h in upcoming if ("rain" in h["symbol"] or "sleet" in h["symbol"]) and h["precipitation"] > 0.1), None)
        if snow_hour:
            alerts.append({"kind": "snow", "time": snow_hour["time"], "text": "В ближайшие часы ожидается снег."})
        if rain_hour:
            alerts.append({"kind": "rain", "time": rain_hour["time"], "text": "В ближайшие часы ожидается дождь."})

        temperature = float(current["air_temperature"])
        feels_like = float(current.get("apparent_air_temperature", temperature))
        wind_ms = float(current.get("wind_speed", 0))
        result = {
            "configured": True, "available": True, "city": _weather_place_label(place) or city,
            "temperature": round(temperature), "feels_like": round(feels_like),
            "description": _met_symbol_description(upcoming[0]["symbol"] if upcoming else ""),
            "wind": round(wind_ms * 3.6), "alerts": alerts,
            "message": "В ближайшие часы существенных осадков не ожидается." if not alerts else "",
            "source": "MET Norway",
        }
        # MET Norway refreshes Nordic forecasts hourly and other regions every six hours.
        minimum_ttl = 1800 if str(place.get("country_code") or "").upper() in {"FI", "NO", "SE", "DK", "IS"} else 10800
        ttl = minimum_ttl
        if expires_header:
            try:
                ttl = max(ttl, int(parsedate_to_datetime(expires_header).timestamp() - now_ts))
            except (TypeError, ValueError, OverflowError):
                pass
        _WEATHER_CACHE[cache_key] = (now_ts, ttl, result, response_last_modified)
        return result
    except (httpx.HTTPError, ValueError, KeyError, TypeError) as exc:
        logging.getLogger(__name__).warning("Weather forecast request failed for configured city: %s", exc)
        return {"configured": True, "available": False, "message": "Не удалось загрузить прогноз. Проверьте подключение к погодному сервису и попробуйте позже."}


@app.get("/", response_class=HTMLResponse)
def home(
    request: Request,
    tab: str = "today",
    b_mode: str = "shared",
    edit_period: str = "",
    room_id: int = 0,
    meal_week: str = "",
    err: str = "",
    ok_msg: str = "",
    fund_error: str = "",
    fuel_error: str = "",
    mileage_error: str = "",
    piggy_error: str = "",
    db: Session = Depends(database.get_db)
):
    user = get_current_user(request, db)
    if not user:
        return templates.TemplateResponse(request=request, name="index.html", context={"user": None, "err": err})

    # Never render an empty shell for an unknown/stale tab URL. This is especially
    # important for old bookmarks and service-worker-restored URLs after navigation changes.
    allowed_tabs = {
        "today", "shopping", "budget", "tasks", "chat",
        "auto", "english", "health", "storage", "family", "family_growth", "profile", "settings",
    }
    if tab not in allowed_tabs:
        tab = "today"

    tab_permissions = {
        "budget": "show_budget", "shopping": "show_shopping",
        "auto": "show_auto", "english": "show_english",
        "health": "show_health", "storage": "show_storage", "chat": "show_chat"
    }
    required_tab_flag = tab_permissions.get(tab)
    if required_tab_flag and not getattr(user, required_tab_flag, False):
        tab = "today"

    # The family hub needs only a child count; the growth page needs the
    # profiles and measurements. Avoid hydrating ORM rows on the hub and avoid
    # loading the Family object when neither lightweight page uses it.
    if tab in {"family", "family_growth"}:
        family_members = []
        child_profiles_count = 0
        if tab == "family":
            child_profiles_count = db.query(func.count(models.ChildProfile.id)).filter(
                models.ChildProfile.family_id == user.family_id
            ).scalar() or 0
            child_profiles = []
        else:
            child_profiles = db.query(models.ChildProfile).filter(
                models.ChildProfile.family_id == user.family_id
            ).order_by(models.ChildProfile.id.asc()).all()
        child_growth_by_child = {}
        if tab == "family_growth" and child_profiles:
            child_ids = [child.id for child in child_profiles]
            growth_rows = db.query(models.ChildGrowthRecord).filter(
                models.ChildGrowthRecord.family_id == user.family_id,
                models.ChildGrowthRecord.child_id.in_(child_ids),
            ).order_by(
                models.ChildGrowthRecord.child_id.asc(),
                models.ChildGrowthRecord.measured_at.desc(),
                models.ChildGrowthRecord.id.desc(),
            ).all()
            for row in growth_rows:
                child_growth_by_child.setdefault(row.child_id, []).append(row)

        return templates.TemplateResponse(
            request=request,
            name="index.html",
            context={
                "user": user, "family": None, "members": family_members,
                "active_tab": tab, "child_profiles_count": child_profiles_count,
                "b_mode": b_mode, "err": err, "ok_msg": ok_msg,
                "fund_error": fund_error, "fuel_error": fuel_error,
                "mileage_error": mileage_error, "piggy_error": piggy_error,
                "notification_preferences": None,
                "categories": [], "catalog": [], "shopping_active": [],
                "recipes_by_cat": {}, "task_lists_data": [], "cal_reminders": [],
                "bdays": [], "banks": [], "push_reminders": [],
                "active_room": None, "active_room_grouped": [],
                "all_words": [], "user_prog": {}, "eng_lvl": None,
                "level_order": english_data.LEVEL_ORDER,
                "child_profiles": child_profiles,
                "child_growth_by_child": child_growth_by_child,
                "now_msk_str": realtime.now_msk().strftime("%Y-%m-%dT%H:%M"),
                "has_assigned_tasks": False, "total_unread_chat": 0,
            },
        )
    family = db.query(models.Family).filter(models.Family.id == user.family_id).first()
    today_for_budget = realtime.now_msk().date()
    active_close = db.query(models.PeriodCloseSnapshot).filter(
        models.PeriodCloseSnapshot.family_id == family.id,
        models.PeriodCloseSnapshot.is_active == True
    ).order_by(models.PeriodCloseSnapshot.id.desc()).first()

    # A manually closed period remains reversible until its next period actually begins.
    if active_close:
        next_start, _ = _period_dates(active_close.next_period)
        if next_start and today_for_budget >= next_start:
            active_close.is_active = False
            db.commit()
            active_close = None

    if not family.current_period:
        family.current_period = get_current_period_label(family.budget_close_day or 9)
        db.commit()
    else:
        _, active_period_end = _period_dates(family.current_period)
        if active_period_end and today_for_budget > active_period_end and not active_close:
            # Serialize automatic rollover with shared income/expense writes.
            # Re-read the period and active close after acquiring the family row
            # lock so a concurrent transaction cannot be omitted from the archive.
            _lock_family_budget(db, family.id)
            db.refresh(family)
            active_close = db.query(models.PeriodCloseSnapshot).filter(
                models.PeriodCloseSnapshot.family_id == family.id,
                models.PeriodCloseSnapshot.is_active == True
            ).order_by(models.PeriodCloseSnapshot.id.desc()).first()
            _, active_period_end = _period_dates(family.current_period)
            if active_period_end and today_for_budget > active_period_end and not active_close:
                salary_status_before_close = get_salary_cycle_status(db, family.id, family.current_period)
                # If salary days are configured, wait until every participating member
                # explicitly records their salary/advance in this shared period.
                if not salary_status_before_close["missing"]:
                    previous_period = family.current_period
                    next_period = get_next_period_label(
                        previous_period, family.budget_close_day or 9
                    )
                    family.food_fund_budget = max(
                        family.food_fund_budget - family.food_fund_spent, 0.0
                    )
                    family.food_fund_spent = 0.0
                    family.household_fund_budget = max(
                        family.household_fund_budget - family.household_fund_spent, 0.0
                    )
                    family.household_fund_spent = 0.0
                    # Rollover touches every shared record in the family. Use
                    # set-based UPDATEs instead of loading each row into Python.
                    db.query(models.Transaction).filter(
                        models.Transaction.family_id == family.id,
                        models.Transaction.is_archived == False,
                        models.Transaction.is_personal == False,
                    ).update({
                        models.Transaction.is_archived: True,
                        models.Transaction.period_label: case(
                            (
                                or_(
                                    models.Transaction.period_label.is_(None),
                                    models.Transaction.period_label == "",
                                ),
                                previous_period,
                            ),
                            else_=models.Transaction.period_label,
                        ),
                    }, synchronize_session=False)
                    db.query(models.MandatoryPayment).filter(
                        models.MandatoryPayment.family_id == family.id,
                        models.MandatoryPayment.is_shared == True,
                    ).update(
                        {models.MandatoryPayment.is_paid_this_month: False},
                        synchronize_session=False,
                    )
                    db.query(models.CarProfile).filter(
                        models.CarProfile.family_id == family.id
                    ).update(
                        {models.CarProfile.fuel_spent_month: 0.0},
                        synchronize_session=False,
                    )
                    family.current_period = next_period
                    db.commit()

    if tab == "chat":
        ensure_default_chat_rooms(family.id, user.id, db)

    # Member collections are used for budget contribution labels, health
    # recommendations and chat-room display; other tabs need only the current user.
    family_members = (
        db.query(models.User).filter(models.User.family_id == family.id).all()
        if tab in {"budget", "health", "chat"} else []
    )
    # Savings accounts and their operation history are used only by Budget.
    all_banks = []
    visible_banks = []
    budget_banks = []
    shared_banks = []
    visible_bank_ids = set()
    piggy_operations = []
    piggy_history_by_bank = {}
    if tab == "budget":
        all_banks = db.query(models.PiggyBank).filter(models.PiggyBank.family_id == family.id).all()
        # Keep all accessible banks available to shared fund/period-close forms.
        visible_banks = [bank for bank in all_banks if can_user_see(bank, user.id)]
        # Budget cards and savings analytics must follow the selected personal/shared mode.
        budget_banks = [
            bank for bank in visible_banks
            if bool(bank.is_shared) == (b_mode != "personal")
        ]
        shared_banks = [bank for bank in visible_banks if bool(bank.is_shared)]
        visible_bank_ids = {b.id for b in budget_banks}
        piggy_operations = db.query(models.PiggyBankOperation).filter(
            models.PiggyBankOperation.family_id == family.id,
            models.PiggyBankOperation.bank_id.in_(visible_bank_ids or {-1}),
        ).order_by(models.PiggyBankOperation.created_at.desc(),
                   models.PiggyBankOperation.id.desc()).limit(300).all()
        for operation in piggy_operations:
            history = piggy_history_by_bank.setdefault(operation.bank_id, [])
            if len(history) < 10:
                history.append(operation)
    # The payment checklist is rendered only inside Budget.
    all_mandatory = (
        db.query(models.MandatoryPayment).filter(
            models.MandatoryPayment.family_id == family.id
        ).all() if tab == "budget" else []
    )
    # Keep the payment checklist aligned with the selected budget mode.
    mandatory = [
        mp for mp in all_mandatory
        if can_user_see(mp, user.id)
        and bool(mp.is_shared) == (b_mode != "personal")
    ]
    categories = (
        db.query(models.Category).filter(models.Category.family_id == family.id).all()
        if tab in {"today", "budget"} else []
    )

    if edit_period and edit_period != family.current_period:
        active_period_label = edit_period
        is_editing_archive = True
    else:
        active_period_label = family.current_period
        is_editing_archive = False

    # Only Budget needs individual transaction rows and per-member breakdowns.
    # Today displays a single balance, so calculate it in SQL without loading
    # and serializing the entire current-period ledger into Python.
    transactions = []
    member_contributions = {}
    last_tx = None
    total_income = 0.0
    total_expense = 0.0
    if tab == "budget":
        transaction_query = db.query(models.Transaction).filter(
            models.Transaction.family_id == family.id
        )
        if is_editing_archive:
            transaction_query = transaction_query.filter(
                models.Transaction.period_label == edit_period
            )
        else:
            transaction_query = transaction_query.filter(
                models.Transaction.is_archived == False
            )
        if b_mode == "personal":
            transaction_query = transaction_query.filter(
                models.Transaction.user_id == user.id,
                models.Transaction.is_personal == True,
            )
        else:
            transaction_query = transaction_query.filter(
                models.Transaction.is_personal == False
            )
        transactions = transaction_query.order_by(
            models.Transaction.created_at.desc()
        ).all()

        member_contribution_totals = {}
        for transaction in transactions:
            totals = member_contribution_totals.setdefault(
                transaction.user_id, {"income": 0.0, "expense": 0.0}
            )
            if transaction.type == "income":
                totals["income"] += float(transaction.amount or 0)
            elif transaction.type == "expense":
                totals["expense"] += float(transaction.amount or 0)

        member_name_counts = {}
        for member in family_members:
            base_name = (member.display_name or member.username or "Участник").strip()
            member_name_counts[base_name] = member_name_counts.get(base_name, 0) + 1
        used_member_labels = set()
        for member in family_members:
            totals = member_contribution_totals.get(member.id, {})
            base_name = (member.display_name or member.username or "Участник").strip()
            label = f"{base_name} ({member.username})" if member_name_counts.get(base_name, 0) > 1 else base_name
            if label in used_member_labels:
                label = f"{label} · ID {member.id}"
            used_member_labels.add(label)
            member_contributions[label] = {
                "income": totals.get("income", 0.0),
                "expense": totals.get("expense", 0.0),
            }
        last_tx = transactions[0] if transactions else None
        total_income = sum(float(tx.amount or 0) for tx in transactions if tx.type == "income")
        total_expense = sum(float(tx.amount or 0) for tx in transactions if tx.type == "expense")
    elif tab == "today":
        balance_query = db.query(
            func.coalesce(
                func.sum(case(
                    (models.Transaction.type == "income", models.Transaction.amount),
                    else_=0,
                )), 0
            ),
            func.coalesce(
                func.sum(case(
                    (models.Transaction.type == "expense", models.Transaction.amount),
                    else_=0,
                )), 0
            ),
        ).filter(models.Transaction.family_id == family.id)
        if is_editing_archive:
            balance_query = balance_query.filter(
                models.Transaction.period_label == edit_period
            )
        else:
            balance_query = balance_query.filter(
                models.Transaction.is_archived == False
            )
        if b_mode == "personal":
            balance_query = balance_query.filter(
                models.Transaction.user_id == user.id,
                models.Transaction.is_personal == True,
            )
        else:
            balance_query = balance_query.filter(
                models.Transaction.is_personal == False
            )
        total_income, total_expense = balance_query.one()
        total_income = float(total_income or 0)
        total_expense = float(total_expense or 0)
    free_balance = total_income - total_expense

    # Archived transactions are needed only by the budget screen. The Today
    # dashboard uses the current-period balance and should not load the ledger.
    budget_archive = {}
    if tab == "budget":
        archived_query = db.query(models.Transaction).filter(
            models.Transaction.family_id == family.id,
            models.Transaction.is_archived == True,
        )
        if b_mode == "personal":
            archived_query = archived_query.filter(
                models.Transaction.user_id == user.id,
                models.Transaction.is_personal == True,
            )
        else:
            archived_query = archived_query.filter(models.Transaction.is_personal == False)
        archived_txs = archived_query.order_by(models.Transaction.created_at.desc()).all()
        for t in archived_txs:
            p = t.period_label or "Прошлый период"
            budget_archive.setdefault(p, {"income": 0.0, "expense": 0.0, "items": []})
            if t.type == "income":
                budget_archive[p]["income"] += t.amount
            else:
                budget_archive[p]["expense"] += t.amount
            budget_archive[p]["items"].append(t)

    # Budget rows are already loaded above. On Today, preserve the SQL
    # aggregate calculated earlier instead of summing an intentionally empty list.
    if tab == "budget":
        total_income = sum(float(t.amount or 0) for t in transactions if t.type == "income")
        total_expense = sum(float(t.amount or 0) for t in transactions if t.type == "expense")
    free_balance = total_income - total_expense

    # Detailed budget analytics (including the six-month savings ledger) are
    # calculated only when the user opens Budget. Today needs only free_balance.
    analytics_savings_total = 0
    analytics_savings_target = 0
    analytics_goals = []
    analytics_period_rows = []
    analytics_max_period_value = 0
    analytics_savings_by_month = []
    analytics_max_savings_change = 0
    if tab == "budget":
        analytics_savings_total = round(sum(float(bank.current_amount or 0) for bank in budget_banks), 2)
        analytics_savings_target = round(sum(float(bank.target_amount or 0) for bank in budget_banks), 2)
        analytics_goals = [
            {
                "name": bank.name or "Цель",
                "current": round(float(bank.current_amount or 0), 2),
                "target": round(float(bank.target_amount or 0), 2),
                "percent": min(100, round(float(bank.current_amount or 0) / float(bank.target_amount or 1) * 100))
                    if float(bank.target_amount or 0) > 0 else 0,
                "remaining": max(0, round(float(bank.target_amount or 0) - float(bank.current_amount or 0), 2)),
            }
            for bank in budget_banks if float(bank.target_amount or 0) > 0
        ]
    
        # Доходы и расходы по последним шести периодам — независимо от открытого архива.
        analytics_period_rows = []
        # On the current-period view, transactions already contains exactly the
        # same family/mode-filtered rows. Reuse it instead of loading the full
        # current-period transaction set a second time. Archive editing still
        # needs a separate current-period query for the comparison chart.
        if is_editing_archive:
            analytics_current_txs = db.query(models.Transaction).filter(
                models.Transaction.family_id == family.id,
                models.Transaction.is_archived == False,
            ).all()
            if b_mode == "personal":
                analytics_current_txs = [
                    tx for tx in analytics_current_txs
                    if tx.user_id == user.id and tx.is_personal
                ]
            else:
                analytics_current_txs = [
                    tx for tx in analytics_current_txs if not tx.is_personal
                ]
        else:
            analytics_current_txs = transactions
        current_income = round(sum(float(tx.amount or 0) for tx in analytics_current_txs if tx.type == "income"), 2)
        current_expense = round(sum(float(tx.amount or 0) for tx in analytics_current_txs if tx.type == "expense"), 2)
        analytics_period_rows.append({
            "label": family.current_period or "Текущий период",
            "income": current_income,
            "expense": current_expense,
            "current": True,
        })
        for period, stats in budget_archive.items():
            analytics_period_rows.append({
                "label": period,
                "income": round(float(stats["income"] or 0), 2),
                "expense": round(float(stats["expense"] or 0), 2),
                "current": False,
            })
        def _analytics_period_start(item):
            try:
                return datetime.strptime(item["label"].split(" – ")[0], "%d.%m.%Y")
            except (ValueError, IndexError):
                return datetime.min
        analytics_period_rows.sort(key=_analytics_period_start)
        analytics_period_rows = analytics_period_rows[-6:]
        analytics_max_period_value = max(
            [max(item["income"], item["expense"]) for item in analytics_period_rows] or [0]
        )
    
        # Динамика накоплений по журналу движений за последние шесть календарных месяцев.
        analytics_now = realtime.now_msk()
        analytics_month_starts = []
        month_cursor = analytics_now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        for _ in range(6):
            analytics_month_starts.append(month_cursor)
            previous_day = month_cursor - timedelta(days=1)
            month_cursor = previous_day.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        analytics_month_starts.reverse()
        analytics_savings_by_month = []
        analytics_month_labels = ["янв", "фев", "мар", "апр", "май", "июн", "июл", "авг", "сен", "окт", "ноя", "дек"]
        analytics_ledger = db.query(models.PiggyBankOperation).filter(
            models.PiggyBankOperation.family_id == family.id,
            models.PiggyBankOperation.bank_id.in_(visible_bank_ids or {-1}),
            models.PiggyBankOperation.created_at >= analytics_month_starts[0],
        ).all()
        # Group ledger changes once instead of filtering the same rows six times.
        analytics_net_by_month = {
            (month_start.year, month_start.month): 0.0 for month_start in analytics_month_starts
        }
        for operation in analytics_ledger:
            if not operation.created_at:
                continue
            operation_month = (operation.created_at.year, operation.created_at.month)
            if operation_month in analytics_net_by_month:
                direction = -1 if operation.operation_type == "withdrawal" else 1
                analytics_net_by_month[operation_month] += direction * float(operation.amount or 0)
        for month_start in analytics_month_starts:
            analytics_savings_by_month.append({
                "label": f"{analytics_month_labels[month_start.month - 1]} {month_start.year}",
                "net": round(analytics_net_by_month[(month_start.year, month_start.month)], 2),
            })
        analytics_max_savings_change = max(
            [abs(item["net"]) for item in analytics_savings_by_month] or [0]
        )
    
    
    stores = (
        db.query(models.Store).filter(models.Store.family_id == family.id).all()
        if tab == "shopping" and user.show_shopping else []
    )
    catalog = (
        db.query(models.ProductCatalog).filter(models.ProductCatalog.family_id == family.id).all()
        if tab == "shopping" and user.show_shopping else []
    )
    cutoff_30m = realtime.now_msk() - timedelta(minutes=30)
    shop_query = db.query(models.ShoppingItem).filter(
        models.ShoppingItem.family_id == family.id,
        models.ShoppingItem.is_base_basket == False,
    )
    if tab == "today":
        # The Today screen needs only the live list, not the full purchase history.
        shop_query = shop_query.filter(
            (models.ShoppingItem.is_bought == False)
            | (models.ShoppingItem.bought_at >= cutoff_30m)
            | (models.ShoppingItem.bought_at == None)
        )
    raw_shop = (
        shop_query.order_by(models.ShoppingItem.is_bought).all()
        if tab in ("today", "shopping") and user.show_shopping else []
    )
    shopping_active = []
    shopping_archive = []
    for it in raw_shop:
        if it.is_bought and it.bought_at and it.bought_at < cutoff_30m:
            shopping_archive.append(it)
        else:
            shopping_active.append(it)
    shopping_base = (
        db.query(models.ShoppingItem).filter(
            models.ShoppingItem.family_id == family.id,
            models.ShoppingItem.is_base_basket == True,
        ).all()
        if tab == "shopping" and user.show_shopping else []
    )

    
    shopping_by_store = {}
    for item in shopping_active:
        st_key = item.store_name or "Любой"
        shopping_by_store.setdefault(st_key, []).append(item)

    shopping_sections_by_store = {}
    for store_title, items in shopping_by_store.items():
        aisle_map = {}
        for item in items:
            aisle_order, aisle_title = _shopping_aisle(item.name)
            aisle_map.setdefault((aisle_order, aisle_title), []).append(item)
        shopping_sections_by_store[store_title] = [
            {"title": aisle_title, "items": sorted(aisle_items, key=lambda product: (product.name or "").casefold())}
            for (aisle_order, aisle_title), aisle_items in sorted(aisle_map.items())
        ]

    # Only hydrate recipes already referenced by meal plans on the initial page.
    # The full cookbook is fetched from /api/recipes/catalog when the user opens it.
    referenced_recipe_ids = db.query(models.WeeklyMealPlan.recipe_id).filter(
        models.WeeklyMealPlan.family_id == family.id,
        models.WeeklyMealPlan.recipe_id.isnot(None),
    ).union(
        db.query(models.DatedMealPlan.recipe_id).filter(
            models.DatedMealPlan.family_id == family.id,
            models.DatedMealPlan.recipe_id.isnot(None),
        )
    )
    all_recipes = (
        db.query(models.Recipe).options(load_only(
            models.Recipe.id,
            models.Recipe.family_id,
            models.Recipe.owner_id,
            models.Recipe.category,
            models.Recipe.title,
            models.Recipe.ingredients,
            models.Recipe.is_shared,
        )).filter(
            models.Recipe.family_id == family.id,
            models.Recipe.id.in_(referenced_recipe_ids),
            or_(
                models.Recipe.owner_id == user.id,
                models.Recipe.is_shared == True,
            ),
        ).order_by(models.Recipe.title.asc()).all()
        if tab == "shopping" and user.show_recipes else []
    )
    recipes_by_cat = {}

    # Пользовательские фонды покупок. Системные «Продукты» и «Быт / Дети»
    # остаются в полях Family для обратной совместимости со старой историей.
    # One family-scoped read supplies both the active list and historical fund names.
    if tab == "shopping":
        all_shopping_funds = db.query(models.ShoppingFund).filter(
            models.ShoppingFund.family_id == family.id
        ).order_by(models.ShoppingFund.created_at.asc(), models.ShoppingFund.id.asc()).all()
        shopping_funds = [item for item in all_shopping_funds if item.is_active]
        shopping_fund_names = {item.id: item.name for item in all_shopping_funds}
    elif tab == "today" and user.show_shopping:
        # The Today quick panel displays only active fund balances; inactive
        # fund names are needed solely to label historical receipts.
        shopping_funds = db.query(models.ShoppingFund).filter(
            models.ShoppingFund.family_id == family.id,
            models.ShoppingFund.is_active == True,
        ).order_by(models.ShoppingFund.created_at.asc(), models.ShoppingFund.id.asc()).all()
        shopping_fund_names = {}
    else:
        shopping_funds = []
        shopping_fund_names = {}

    # Закрытые чеки покупок (День -> Магазин -> Товары)
    raw_receipts = (
        db.query(models.PurchaseReceipt).filter(
            models.PurchaseReceipt.family_id == family.id,
            models.PurchaseReceipt.is_archived == False,
        ).order_by(models.PurchaseReceipt.created_at.desc()).all()
        if tab == "shopping" and user.show_shopping else []
    )
    purchase_receipts = []
    for rc in raw_receipts:
        try:
            items_list = json.loads(rc.items_json or "[]")
        except Exception:
            items_list = []
        grouped = {}
        for pi in items_list:
            grouped.setdefault(pi.get("store", "Любой"), []).append(pi)
        fund_label = ("🍏 Продукты" if rc.fund_type == "food" else "🧸 Быт / Дети" if rc.fund_type == "household" else shopping_fund_names.get(int(rc.fund_type.split(":")[1]), "Удалённый фонд") if str(rc.fund_type).startswith("custom:") and str(rc.fund_type).split(":")[1].isdigit() else "Фонд")
        purchase_receipts.append({"created_at": rc.created_at, "total_amount": rc.total_amount, "fund_type": rc.fund_type, "fund_label": fund_label, "grouped_items": grouped})

    # Меню на неделю (Пн–Вс) и сводные ингредиенты.
    meal_today = realtime.now_msk().date()
    current_week_start = meal_today - timedelta(days=meal_today.weekday())
    max_week_start = current_week_start + timedelta(days=364)
    try:
        requested_week_start = datetime.strptime(meal_week, "%Y-%m-%d").date()
        requested_week_start -= timedelta(days=requested_week_start.weekday())
    except (TypeError, ValueError):
        requested_week_start = current_week_start
    selected_week_start = min(max(requested_week_start, current_week_start), max_week_start)
    weekly_day_dates = [selected_week_start + timedelta(days=day_index) for day_index in range(7)]
    is_current_meal_week = selected_week_start == current_week_start
    meal_week_label = (
        f"{weekly_day_dates[0].strftime('%d.%m')} – {weekly_day_dates[6].strftime('%d.%m.%Y')}"
    )
    previous_meal_week = max(current_week_start, selected_week_start - timedelta(days=7))
    next_meal_week = min(max_week_start, selected_week_start + timedelta(days=7))
    has_previous_meal_week = selected_week_start > current_week_start
    has_next_meal_week = selected_week_start < max_week_start

    meal_rows = (
        db.query(models.WeeklyMealPlan).filter(
            models.WeeklyMealPlan.family_id == family.id
        ).all()
        if tab == "shopping" and user.show_recipes else []
    )
    weekly_plan_map = {}
    recipe_ingredient_sources = []
    rec_map = {r.id: r for r in all_recipes if can_user_see(r, user.id)}
    for mr in meal_rows:
        if mr.recipe_id and mr.recipe_id in rec_map:
            weekly_plan_map[(mr.day_index, mr.meal_type)] = rec_map[mr.recipe_id].title
        elif mr.custom_title:
            weekly_plan_map[(mr.day_index, mr.meal_type)] = mr.custom_title

    # Загружаем планы отдельными небольшими выборками: выбранная неделя
    # нужна для меню и корзины, текущий месяц — для календаря, а список
    # будущих дат ограничен ближайшими 100 записями.
    plans_until = max_week_start + timedelta(days=6)
    calendar_first = meal_today.replace(day=1)
    calendar_start = calendar_first - timedelta(days=calendar_first.weekday())
    calendar_until = calendar_start + timedelta(days=41)
    meal_data_enabled = tab == "shopping" and user.show_recipes
    dated_week_rows = (
        db.query(models.DatedMealPlan).filter(
            models.DatedMealPlan.family_id == family.id,
            models.DatedMealPlan.plan_date >= selected_week_start.strftime("%Y-%m-%d"),
            models.DatedMealPlan.plan_date <= (selected_week_start + timedelta(days=6)).strftime("%Y-%m-%d"),
        ).order_by(models.DatedMealPlan.plan_date, models.DatedMealPlan.meal_type).all()
        if meal_data_enabled else []
    )
    calendar_dated_rows = (
        db.query(models.DatedMealPlan).filter(
            models.DatedMealPlan.family_id == family.id,
            models.DatedMealPlan.plan_date >= calendar_start.strftime("%Y-%m-%d"),
            models.DatedMealPlan.plan_date <= calendar_until.strftime("%Y-%m-%d"),
        ).all()
        if meal_data_enabled else []
    )
    dated_meal_plans_count = (
        db.query(func.count(models.DatedMealPlan.id)).filter(
            models.DatedMealPlan.family_id == family.id,
            models.DatedMealPlan.plan_date >= current_week_start.strftime("%Y-%m-%d"),
            models.DatedMealPlan.plan_date <= plans_until.strftime("%Y-%m-%d"),
        ).scalar() or 0
        if meal_data_enabled else 0
    )
    dated_meal_list_rows = (
        db.query(models.DatedMealPlan).filter(
            models.DatedMealPlan.family_id == family.id,
            models.DatedMealPlan.plan_date >= current_week_start.strftime("%Y-%m-%d"),
            models.DatedMealPlan.plan_date <= plans_until.strftime("%Y-%m-%d"),
        ).order_by(models.DatedMealPlan.plan_date, models.DatedMealPlan.meal_type)
        .limit(100).all()
        if meal_data_enabled else []
    )
    dated_meal_plans = [
        {
            "obj": plan,
            "title": (
                rec_map[plan.recipe_id].title
                if plan.recipe_id and plan.recipe_id in rec_map
                else (plan.custom_title or "Блюдо не указано")
            ),
        }
        for plan in dated_meal_list_rows
    ]
    dated_week_map = {}
    for plan in dated_week_rows:
        recipe = rec_map.get(plan.recipe_id) if plan.recipe_id else None
        title = recipe.title if recipe else (plan.custom_title or "Блюдо не указано")
        try:
            plan_day = datetime.strptime(plan.plan_date, "%Y-%m-%d").date()
        except (TypeError, ValueError):
            continue
        day_index = (plan_day - selected_week_start).days
        dated_week_map[(day_index, plan.meal_type)] = {
            "obj": plan, "title": title, "recipe": recipe
        }

    # Данные для выбранной недели. Недельный шаблон показываем только
    # в текущей неделе; будущие недели состоят из планов на конкретные даты.
    selected_week_plan_map = {}
    for day_index in range(7):
        for meal_type in ("breakfast", "lunch", "dinner"):
            dated_entry = dated_week_map.get((day_index, meal_type))
            if dated_entry:
                selected_week_plan_map[(day_index, meal_type)] = dated_entry["title"]
            elif is_current_meal_week:
                selected_week_plan_map[(day_index, meal_type)] = weekly_plan_map.get((day_index, meal_type), "")

    # Состав корзины рассчитывается только для выбранной недели.
    # План на конкретную дату заменяет недельный шаблон в том же слоте.
    overridden_week_slots = set(dated_week_map) if is_current_meal_week else set()
    if is_current_meal_week:
        for mr in meal_rows:
            slot = (mr.day_index, mr.meal_type)
            if (
                slot not in overridden_week_slots
                and mr.recipe_id and mr.recipe_id in rec_map
            ):
                recipe_ingredient_sources.append(rec_map[mr.recipe_id].ingredients or "")
    for entry in dated_week_map.values():
        if entry["recipe"]:
            recipe_ingredient_sources.append(entry["recipe"].ingredients or "")

    # Календарь остаётся обзором текущего месяца и не зависит от выбранной недели.
    current_week_day_dates = [
        current_week_start + timedelta(days=day_index) for day_index in range(7)
    ]
    calendar_slots = {}
    meal_order = ("breakfast", "lunch", "dinner")
    for day_index, plan_date in enumerate(current_week_day_dates):
        calendar_slots[plan_date] = {
            meal_type for meal_type in meal_order
            if weekly_plan_map.get((day_index, meal_type))
        }
    for plan in calendar_dated_rows:
        try:
            plan_day = datetime.strptime(plan.plan_date, "%Y-%m-%d").date()
        except (TypeError, ValueError):
            continue
        calendar_slots.setdefault(plan_day, set()).add(plan.meal_type)

    meal_calendar_weeks = []
    for week_index in range(6):
        week = []
        for day_offset in range(7):
            calendar_day = calendar_start + timedelta(days=week_index * 7 + day_offset)
            slots = calendar_slots.get(calendar_day, set())
            week.append({
                "date": calendar_day,
                "iso": calendar_day.strftime("%Y-%m-%d"),
                "day": calendar_day.day,
                "in_month": calendar_day.month == meal_today.month,
                "is_today": calendar_day == meal_today,
                "meal_count": len(slots),
                "meals": [meal_type for meal_type in meal_order if meal_type in slots],
            })
        meal_calendar_weeks.append(week)
    meal_calendar_month_label = (
        f"{MONTHS_RU_NOM[meal_today.strftime('%m')]} {meal_today.year}"
    )

    weekly_ing_set = _aggregate_recipe_ingredients(recipe_ingredient_sources)
    weekly_cost_estimate = _estimate_recipe_ingredient_costs(weekly_ing_set, raw_shop)
    weekly_ingredients_in_cart = set()
    for item in shopping_active:
        product_key = _recipe_ingredient_identity(item.name) if item.name else ""
        if product_key:
            weekly_ingredients_in_cart.add(product_key)
    weekly_meals_filled = sum(1 for value in selected_week_plan_map.values() if value)
    weekly_ingredients_already_count = sum(
        1 for ingredient in weekly_ing_set
        if _recipe_ingredient_identity(ingredient) in weekly_ingredients_in_cart
    )
    weekly_ingredients_to_buy_count = max(
        0, len(weekly_ing_set) - weekly_ingredients_already_count
    )

    # The Today dashboard needs only live tasks and nearby birthdays. Task archive
    # and calendar reminder management are loaded only in the full Tasks section.
    task_data_needed = tab in ("today", "tasks")
    all_single_tasks = (
        db.query(models.TaskItem).filter(
            models.TaskItem.family_id == family.id,
            models.TaskItem.list_id == None,
            models.TaskItem.is_archived == False,
        ).all() if task_data_needed else []
    )
    single_tasks = [task for task in all_single_tasks if can_access_task(task, user)]
    archived_tasks = []
    if tab == "tasks":
        archived_task_rows = db.query(models.TaskItem).filter(
            models.TaskItem.family_id == family.id, models.TaskItem.is_archived == True
        ).order_by(models.TaskItem.completed_at.desc()).limit(100).all()
        archived_parent_ids = {task.list_id for task in archived_task_rows if task.list_id is not None}
        archived_parent_map = {
            item.id: item for item in db.query(models.TaskList).filter(
                models.TaskList.family_id == family.id,
                models.TaskList.id.in_(archived_parent_ids)
            ).all()
        } if archived_parent_ids else {}
        archived_tasks = [
            task for task in archived_task_rows
            if (
                can_access_task(task, user) if task.list_id is None
                else bool(archived_parent_map.get(task.list_id) and can_access_task(archived_parent_map[task.list_id], user))
            )
        ]

    all_lists = (
        db.query(models.TaskList).filter(
            models.TaskList.family_id == family.id, models.TaskList.is_archived == False
        ).all() if task_data_needed else []
    )
    visible_lists = [item for item in all_lists if can_access_task(item, user)]
    task_lists_data = []
    has_assigned_tasks = bool(single_tasks or visible_lists)
    if tab == "tasks" and not user.show_tasks and not has_assigned_tasks:
        tab = "today"
    all_reminders_for_push = []
    visible_list_ids = [item.id for item in visible_lists]
    list_items_by_id = {}
    if visible_list_ids:
        list_items = db.query(models.TaskItem).filter(
            models.TaskItem.family_id == family.id,
            models.TaskItem.list_id.in_(visible_list_ids),
            models.TaskItem.is_archived == False
        ).all()
        for item in list_items:
            list_items_by_id.setdefault(item.list_id, []).append(item)

    for task_list in visible_lists:
        # Items were fetched once for visible parent lists; access is inherited.
        items = list_items_by_id.get(task_list.id, [])
        try:
            reminders = json.loads(task_list.reminders_json or "[]")
        except Exception:
            reminders = []
        if any(not item.is_done for item in items):
            for reminder_at in reminders:
                all_reminders_for_push.append({"title": task_list.title, "dt": reminder_at})
        task_lists_data.append({"list": task_list, "items": items, "reminders": reminders})

    cal_reminders = []
    if tab == "tasks" and user.show_tasks:
        all_cal = db.query(models.CalendarReminder).filter(
            models.CalendarReminder.family_id == family.id
        ).order_by(models.CalendarReminder.remind_at).all()
        cal_reminders = [item for item in all_cal if can_user_see(item, user.id)]
        for reminder in cal_reminders:
            all_reminders_for_push.append({"title": reminder.title, "dt": reminder.remind_at})

    all_bdays = (
        db.query(models.Birthday).filter(models.Birthday.family_id == family.id).all()
        if task_data_needed and user.show_bdays else []
    )
    bdays_list = []
    today = realtime.now_msk().date()
    today_iso = today.strftime("%Y-%m-%d")
    today_single_tasks = [
        task for task in single_tasks
        if (not task.due_date or task.due_date <= today_iso)
        and (not task.is_done or (task.completed_at and task.completed_at.date() == today))
    ]
    today_tasks = list(today_single_tasks)
    for task_entry in task_lists_data:
        today_tasks.extend([
            item for item in task_entry["items"]
            if not item.is_archived
            and (not item.due_date or item.due_date <= today_iso)
            and (not item.is_done or (item.completed_at and item.completed_at.date() == today))
        ])
    for birthday in all_bdays:
        if not can_user_see(birthday, user.id):
            continue
        try:
            birth_date = datetime.strptime(birthday.birth_date, "%Y-%m-%d").date()
            def birthday_in_year(year):
                try:
                    return birth_date.replace(year=year)
                except ValueError:
                    return date(year, 2, 28)
            next_birthday = birthday_in_year(today.year)
            if next_birthday < today:
                next_birthday = birthday_in_year(today.year + 1)
            days_left = (next_birthday - today).days
            turning_age = next_birthday.year - birth_date.year
        except Exception:
            days_left = 999
            turning_age = 0
        bdays_list.append({"obj": birthday, "days_left": days_left, "turning_age": turning_age})
    bdays_list.sort(key=lambda item: item["days_left"])
    # Быстрые статусы, Аптечка, Врачи, Чекапы Минздрава и Система хранения
    status_buttons = (
        db.query(models.QuickStatusButton).filter(
            models.QuickStatusButton.family_id == family.id
        ).all() if tab == "settings" or (tab == "today" and user.show_statuses) else []
    )
    family_statuses = (
        db.query(models.FamilyStatusLog)
        .filter(models.FamilyStatusLog.family_id == family.id)
        .order_by(models.FamilyStatusLog.updated_at.desc()).all()
        if tab == "today" else []
    )

    active_treatments = (
        db.query(models.ActiveTreatmentCourse).options(load_only(
            models.ActiveTreatmentCourse.id, models.ActiveTreatmentCourse.family_id,
            models.ActiveTreatmentCourse.created_by_user_id, models.ActiveTreatmentCourse.patient_user_id,
            models.ActiveTreatmentCourse.patient_name, models.ActiveTreatmentCourse.medicine_name,
            models.ActiveTreatmentCourse.dosage, models.ActiveTreatmentCourse.next_dose_at,
            models.ActiveTreatmentCourse.last_temp, models.ActiveTreatmentCourse.logs_json,
            models.ActiveTreatmentCourse.schedule_json, models.ActiveTreatmentCourse.duration_days,
            models.ActiveTreatmentCourse.doses_per_day, models.ActiveTreatmentCourse.pending_dose_at,
        )).filter(
            models.ActiveTreatmentCourse.family_id == family.id,
            models.ActiveTreatmentCourse.is_active == True,
            or_(
                models.ActiveTreatmentCourse.created_by_user_id.is_(None),
                models.ActiveTreatmentCourse.created_by_user_id == user.id,
                models.ActiveTreatmentCourse.patient_user_id == user.id,
            ),
        ).all() if tab in ("today", "health") else []
    )
    for treatment in active_treatments:
        try:
            treatment_schedule = json.loads(treatment.schedule_json or "[]")
        except (TypeError, ValueError):
            treatment_schedule = []
        try:
            treatment_history = json.loads(treatment.logs_json or "[]")
        except (TypeError, ValueError):
            treatment_history = []
        treatment.planned_dose_count = len(treatment_schedule)
        treatment.confirmed_dose_count = sum(1 for entry in treatment_history if isinstance(entry, dict) and entry.get("status") == "confirmed")
        treatment.dose_history = list(reversed([entry for entry in treatment_history if isinstance(entry, dict)][-10:]))
    raw_meds = (
        db.query(models.MedicineCabinetItem).options(load_only(
            models.MedicineCabinetItem.id, models.MedicineCabinetItem.family_id,
            models.MedicineCabinetItem.name, models.MedicineCabinetItem.category,
            models.MedicineCabinetItem.expiry_date, models.MedicineCabinetItem.quantity_note,
        )).filter(models.MedicineCabinetItem.family_id == family.id).all()
        if tab == "health" else []
    )
    medicine_items = []
    current_month_str = today.strftime("%Y-%m")
    next_month_str = (today.replace(day=1) + timedelta(days=32)).strftime("%Y-%m")
    for med in raw_meds:
        expiry = med.expiry_date or ""
        expired = bool(expiry and expiry < current_month_str)
        exp_soon = bool(expiry and current_month_str <= expiry <= next_month_str)
        medicine_items.append({"obj": med, "expired": expired, "expiring_soon": exp_soon})

    upcoming_visits = (
        db.query(models.DoctorAppointment).options(load_only(
            models.DoctorAppointment.id, models.DoctorAppointment.family_id,
            models.DoctorAppointment.created_by_user_id, models.DoctorAppointment.patient_user_id,
            models.DoctorAppointment.patient_name, models.DoctorAppointment.specialty,
            models.DoctorAppointment.clinic_place, models.DoctorAppointment.visit_at,
            models.DoctorAppointment.notes, models.DoctorAppointment.doctor_recommendations,
            models.DoctorAppointment.is_completed,
        )).filter(
            models.DoctorAppointment.family_id == family.id,
            models.DoctorAppointment.is_completed == False,
            or_(
                models.DoctorAppointment.created_by_user_id.is_(None),
                models.DoctorAppointment.created_by_user_id == user.id,
                models.DoctorAppointment.patient_user_id == user.id,
            ),
        ).order_by(models.DoctorAppointment.visit_at).all()
        if tab in ("today", "health") else []
    )
    completed_visits = (
        db.query(models.DoctorAppointment).options(load_only(
            models.DoctorAppointment.id, models.DoctorAppointment.family_id,
            models.DoctorAppointment.created_by_user_id, models.DoctorAppointment.patient_user_id,
            models.DoctorAppointment.patient_name, models.DoctorAppointment.specialty,
            models.DoctorAppointment.clinic_place, models.DoctorAppointment.visit_at,
            models.DoctorAppointment.notes, models.DoctorAppointment.doctor_recommendations,
            models.DoctorAppointment.is_completed,
        )).filter(
            models.DoctorAppointment.family_id == family.id,
            models.DoctorAppointment.is_completed == True,
            or_(
                models.DoctorAppointment.created_by_user_id.is_(None),
                models.DoctorAppointment.created_by_user_id == user.id,
                models.DoctorAppointment.patient_user_id == user.id,
            ),
        ).order_by(models.DoctorAppointment.visit_at.desc()).all()
        if tab == "health" else []
    )
    today_iso = today.strftime("%Y-%m-%d")
    tomorrow_iso = (today + timedelta(days=1)).strftime("%Y-%m-%d")
    upcoming_visits_today = [v for v in upcoming_visits if v.visit_at[:10] in (today_iso, tomorrow_iso)]

    done_chk = (
        {
            row[0] for row in db.query(models.CheckupHistory.checkup_code).filter(
                models.CheckupHistory.family_id == family.id
            ).all()
        } if tab == "health" else set()
    )
    recommended_checkups = (
        health_ai.get_recommended_checkups(family_members, done_chk, today)
        if tab == "health" else []
    )
    storage_items = (
        db.query(models.StorageItem).filter(models.StorageItem.family_id == family.id)
        .order_by(models.StorageItem.id.desc()).all()
        if tab == "storage" else []
    )
    # Child profiles are needed by health forms; growth history is loaded in the
    # dedicated family-growth route, where it is fetched for all children in one query.
    child_profiles = (
        db.query(models.ChildProfile).filter(
            models.ChildProfile.family_id == family.id
        ).order_by(models.ChildProfile.id.asc()).all()
        if tab == "health" else []
    )
    child_growth_by_child = {}

    cars = []
    car = None
    mileage_due = False
    # The dashboard shows the selected vehicle's quick summary; full vehicle
    # details are loaded only on Auto. Other tabs do not need CarProfile rows.
    if tab == "auto" or (tab == "today" and user.show_auto):
        cars = db.query(models.CarProfile).filter(
            models.CarProfile.family_id == family.id
        ).order_by(models.CarProfile.id.asc()).all()
        if not cars:
            car = models.CarProfile(family_id=family.id, last_mileage_check=realtime.now_msk())
            db.add(car)
            db.commit()
            db.refresh(car)
            cars = [car]
        requested_car_id = request.query_params.get("car_id", "")
        try:
            requested_car_id = int(requested_car_id)
        except (TypeError, ValueError):
            requested_car_id = 0
        car = next((item for item in cars if item.id == requested_car_id), cars[0])
        mileage_due = (
            not car.last_mileage_check
            or (realtime.now_msk() - car.last_mileage_check).days >= 7
        )
    # Detailed vehicle history and analytics are only needed on the Auto tab.
    car_logs = []
    car_service_logs = []
    car_supply_items = []
    car_supply_archive = []
    car_seasonal_tasks = []
    car_seasonal_archive = []
    car_documents = []
    documents_due_count = 0
    car_service_cost_total = 0
    car_service_cost_year = 0
    service_cost_months = []
    service_cost_month_max = 0
    analytics_distance_km = 0
    analytics_fuel_cost = 0
    analytics_maintenance_cost = 0
    analytics_total_cost = 0
    analytics_cost_per_km = None
    analytics_cost_per_1000_km = None
    car_operating_comparison = []
    service_date_days_left = None
    if tab == "auto":
        # Maintenance entries have their own compact history above; keep the general
        # vehicle journal focused on fuel, mileage and fund movements without duplicates.
        car_logs = db.query(models.CarLog).filter(
            models.CarLog.family_id == family.id,
            models.CarLog.car_id == car.id,
            ~models.CarLog.log_type.in_(("service_complete", "parts", "oil_change")),
        ).order_by(models.CarLog.created_at.desc(), models.CarLog.id.desc()).limit(20).all()
    
        # Эксплуатационная аналитика строится по реально внесённому диапазону одометра.
        # Не используем current_mileage как начальную точку: без истории это создало бы ложную точность.
        car_analytics_logs = db.query(models.CarLog).filter(
            models.CarLog.family_id == family.id,
            models.CarLog.car_id == car.id,
        ).all()
        mileage_points = sorted({
            int(row.mileage_at or 0) for row in car_analytics_logs
            if int(row.mileage_at or 0) > 0
        })
        analytics_distance_km = (
            mileage_points[-1] - mileage_points[0] if len(mileage_points) >= 2 else 0
        )
        analytics_cost_rows = [
            row for row in car_analytics_logs
            if row.log_type in ("fuel", "service_complete", "parts", "oil_change")
            and int(row.mileage_at or 0) > 0
            and len(mileage_points) >= 2
            and mileage_points[0] <= int(row.mileage_at) <= mileage_points[-1]
        ]
        analytics_fuel_cost = round(sum(
            float(row.amount or 0) for row in analytics_cost_rows if row.log_type == "fuel"
        ), 2)
        analytics_maintenance_cost = round(sum(
            float(row.amount or 0) for row in analytics_cost_rows
            if row.log_type in ("service_complete", "parts", "oil_change")
        ), 2)
        analytics_total_cost = round(analytics_fuel_cost + analytics_maintenance_cost, 2)
        analytics_cost_per_km = (
            round(analytics_total_cost / analytics_distance_km, 2)
            if analytics_distance_km > 0 else None
        )
        analytics_cost_per_1000_km = (
            round(analytics_total_cost * 1000 / analytics_distance_km, 2)
            if analytics_distance_km > 0 else None
        )
    
        # Сравнение автомобилей семьи: один общий запрос журнала и отдельные расчёты по car_id.
        family_car_logs = db.query(models.CarLog).filter(
            models.CarLog.family_id == family.id,
            models.CarLog.car_id.in_([item.id for item in cars]),
        ).all() if cars else []
        logs_by_car = {}
        for row in family_car_logs:
            logs_by_car.setdefault(row.car_id, []).append(row)
        car_operating_comparison = []
        for family_car in cars:
            rows = logs_by_car.get(family_car.id, [])
            points = sorted({
                int(row.mileage_at or 0) for row in rows
                if int(row.mileage_at or 0) > 0
            })
            distance = points[-1] - points[0] if len(points) >= 2 else 0
            cost_rows = [
                row for row in rows
                if row.log_type in ("fuel", "service_complete", "parts", "oil_change")
                and int(row.mileage_at or 0) > 0
                and distance > 0
                and points[0] <= int(row.mileage_at) <= points[-1]
            ]
            fuel_cost = round(sum(
                float(row.amount or 0) for row in cost_rows if row.log_type == "fuel"
            ), 2)
            maintenance_cost = round(sum(
                float(row.amount or 0) for row in cost_rows
                if row.log_type in ("service_complete", "parts", "oil_change")
            ), 2)
            total_cost = round(fuel_cost + maintenance_cost, 2)
            car_operating_comparison.append({
                "id": family_car.id,
                "name": family_car.car_name or "Автомобиль",
                "distance_km": distance,
                "fuel_cost": fuel_cost,
                "maintenance_cost": maintenance_cost,
                "total_cost": total_cost,
                "cost_per_1000_km": round(total_cost * 1000 / distance, 2) if distance > 0 else None,
                "is_selected": family_car.id == car.id,
            })
    
        # Active and archived consumables are always isolated by family and selected vehicle.
        car_supply_items = db.query(models.CarSupplyItem).filter(
            models.CarSupplyItem.family_id == family.id,
            models.CarSupplyItem.car_id == car.id,
            models.CarSupplyItem.is_archived.is_(False),
        ).order_by(models.CarSupplyItem.is_bought.asc(), models.CarSupplyItem.created_at.asc()).all()
        car_supply_archive = db.query(models.CarSupplyItem).filter(
            models.CarSupplyItem.family_id == family.id,
            models.CarSupplyItem.car_id == car.id,
            models.CarSupplyItem.is_archived.is_(True),
        ).order_by(models.CarSupplyItem.bought_at.desc(), models.CarSupplyItem.id.desc()).limit(30).all()
    
        # Seasonal reminders are isolated by family and selected vehicle.
        car_seasonal_tasks = db.query(models.CarSeasonalTask).filter(
            models.CarSeasonalTask.family_id == family.id,
            models.CarSeasonalTask.car_id == car.id,
            models.CarSeasonalTask.is_active.is_(True),
        ).order_by(models.CarSeasonalTask.due_date.asc(), models.CarSeasonalTask.id.asc()).all()
        car_seasonal_archive = db.query(models.CarSeasonalTask).filter(
            models.CarSeasonalTask.family_id == family.id,
            models.CarSeasonalTask.car_id == car.id,
            models.CarSeasonalTask.is_active.is_(False),
        ).order_by(models.CarSeasonalTask.last_completed_at.desc(), models.CarSeasonalTask.id.desc()).limit(20).all()
    
        # Document reminders are scoped to the selected family vehicle.
        car_documents = db.query(models.CarDocument).filter(
            models.CarDocument.family_id == family.id,
            models.CarDocument.car_id == car.id,
            models.CarDocument.is_active.is_(True),
        ).order_by(models.CarDocument.expires_on.asc(), models.CarDocument.id.asc()).all()
        for document in car_documents:
            try:
                document.days_left = (date.fromisoformat(document.expires_on) - today).days
            except (TypeError, ValueError):
                document.days_left = None
        documents_due_count = sum(
            1 for document in car_documents
            if document.days_left is not None and document.days_left <= document.remind_days
        )
    
        # Unified maintenance history: completed services, parts/repairs and oil changes.
        # Keep it separate from fuel and reserve movements; those remain in the general car log.
        car_service_logs = db.query(models.CarLog).filter(
            models.CarLog.family_id == family.id,
            models.CarLog.car_id == car.id,
            models.CarLog.log_type.in_(("service_complete", "parts", "oil_change")),
        ).order_by(
            models.CarLog.created_at.desc(), models.CarLog.id.desc()
        ).limit(50).all()
    
        # Vehicle-only service costs: completed services and direct parts/oil expenses.
        # Fund deposits are deliberately excluded to avoid counting the same money twice.
        car_service_cost_rows = db.query(models.CarLog).filter(
            models.CarLog.family_id == family.id,
            models.CarLog.car_id == car.id,
            models.CarLog.log_type.in_(("service_complete", "parts", "oil_change")),
        ).all()
        car_service_cost_total = round(sum(float(row.amount or 0) for row in car_service_cost_rows), 2)
        car_service_cost_year = round(sum(
            float(row.amount or 0) for row in car_service_cost_rows
            if row.created_at and row.created_at.year == realtime.now_msk().year
        ), 2)
    
        # Last six calendar months, including zero-cost months, for the selected car only.
        month_names = ("янв", "фев", "мар", "апр", "май", "июн", "июл", "авг", "сен", "окт", "ноя", "дек")
        current_month = realtime.now_msk().date().replace(day=1)
        service_cost_months = []
        for offset in range(5, -1, -1):
            month_index = current_month.month - 1 - offset
            year = current_month.year + month_index // 12
            month = month_index % 12 + 1
            month_total = round(sum(
                float(row.amount or 0) for row in car_service_cost_rows
                if row.created_at and row.created_at.year == year and row.created_at.month == month
            ), 2)
            service_cost_months.append({
                "label": month_names[month - 1],
                "year": year,
                "amount": month_total,
            })
        service_cost_month_max = max((item["amount"] for item in service_cost_months), default=0)
        try:
            service_date_days_left = (
                (date.fromisoformat(car.next_service_date) - realtime.now_msk().date()).days
                if car.next_service_date else None
            )
        except (TypeError, ValueError):
            service_date_days_left = None
    
    
    # Load the vocabulary and per-user learning progress only on the English page.
    # Other tabs no longer query or serialize the complete dictionary into HTML.
    if tab == "english" and user.show_english:
        eng_lvl = db.query(models.UserEnglishLevel).filter(models.UserEnglishLevel.user_id == user.id).first()
        if not eng_lvl:
            eng_lvl = models.UserEnglishLevel(user_id=user.id, unlocked_level="A0", unlocked_block=1)
            db.add(eng_lvl)
            db.commit()
            db.refresh(eng_lvl)
        all_words = db.query(models.EnglishWord).all()
        user_prog = {
            p.word_id: p for p in db.query(models.UserEnglishProgress)
            .filter(models.UserEnglishProgress.user_id == user.id).all()
        }
        known_words_set = {
            w.word for w in all_words
            if w.id in user_prog and (user_prog[w.id].is_mastered or user_prog[w.id].correct_count >= 1)
        }
        available_stories = english_data.get_available_stories(known_words_set)
    else:
        eng_lvl = None
        all_words = []
        user_prog = {}
        available_stories = []

    all_rooms = (
        db.query(models.ChatRoom).filter(models.ChatRoom.family_id == family.id)
        .order_by(models.ChatRoom.updated_at.desc()).all()
        if user.show_chat else []
    )
    visible_room_objects = []
    for rm in all_rooms:
        if rm.chat_type == "assistant" and rm.owner_id != user.id:
            continue
        if rm.chat_type in ("direct", "group") and rm.member_ids:
            m_ids = [int(x) for x in rm.member_ids.split(",") if x.strip().isdigit()]
            if user.id not in m_ids:
                continue
        visible_room_objects.append(rm)

    visible_room_ids = [rm.id for rm in visible_room_objects]
    messages_by_room = {}
    visible_rooms = []
    total_unread_chat = 0

    if tab == "chat" and visible_room_ids:
        # Full message history is needed only while the user is actually in Chat.
        room_messages = db.query(models.ChatMessage).filter(
            models.ChatMessage.room_id.in_(visible_room_ids),
            models.ChatMessage.deleted_at == None
        ).order_by(models.ChatMessage.created_at.desc()).all()
        for message in room_messages:
            messages_by_room.setdefault(message.room_id, []).append(message)

        for rm in visible_room_objects:
            msgs = messages_by_room.get(rm.id, [])
            visible_msgs = [m for m in msgs if m.deleted_for_user_id != user.id]
            last_m = visible_msgs[0] if visible_msgs else None
            unread = sum(1 for m in visible_msgs if m.sender_id != user.id and m.status != "read")
            total_unread_chat += unread
            display_title = rm.title
            if rm.chat_type == "direct" and rm.member_ids:
                other_ids = [int(x) for x in rm.member_ids.split(",") if x.strip().isdigit() and int(x) != user.id]
                if other_ids:
                    other_u = next((u for u in family_members if u.id == other_ids[0]), None)
                    if other_u:
                        display_title = other_u.display_name
            visible_rooms.append({"room": rm, "title": display_title, "last_msg": last_m, "unread": unread})

        visible_rooms.sort(key=lambda x: 0 if x["room"].chat_type == "assistant" else (1 if x["room"].chat_type == "group" else 2))
    elif visible_room_ids:
        # Keep the navigation badge accurate without loading every message body.
        total_unread_chat = db.query(models.ChatMessage).filter(
            models.ChatMessage.room_id.in_(visible_room_ids),
            models.ChatMessage.deleted_at == None,
            models.ChatMessage.sender_id != user.id,
            (models.ChatMessage.status != "read") | models.ChatMessage.status.is_(None),
            (models.ChatMessage.deleted_for_user_id == None)
            | (models.ChatMessage.deleted_for_user_id != user.id),
        ).count()

    active_room = None
    active_room_grouped = []
    active_room_presence = "Семейный чат"
    if room_id > 0:
        active_room = next((x for x in visible_rooms if x["room"].id == room_id), None)
        if active_room:
            active_obj = active_room["room"]
            if active_obj.chat_type == "assistant":
                active_room_presence = "Личный чат · автоочистка через 2 часа"
            elif active_obj.chat_type == "direct":
                member_ids = [int(x) for x in (active_obj.member_ids or "").split(",") if x.strip().isdigit()]
                other = next((m for m in family_members if m.id in member_ids and m.id != user.id), None)
                if other and other.last_seen:
                    age_seconds = (realtime.now_msk() - other.last_seen).total_seconds()
                    active_room_presence = "В сети" if age_seconds <= 300 else f"Был(а): {other.last_seen.strftime('%d.%m %H:%M')}"
                else:
                    active_room_presence = "Не в сети"
            raw_msgs = sorted(
                messages_by_room.get(room_id, []),
                key=lambda message: message.created_at or datetime.min
            )
            grouped_dict = {}
            yesterday = today - timedelta(days=1)
            for m in raw_msgs:
                if m.deleted_for_user_id == user.id:
                    continue
                if m.sender_id != user.id and m.status != "read":
                    m.status = "read"
                    m.read_at = realtime.now_msk()
                m_date = m.created_at.date() if m.created_at else today
                d_label = "Сегодня" if m_date == today else ("Вчера" if m_date == yesterday else m_date.strftime("%d.%m.%Y"))
                grouped_dict.setdefault(d_label, []).append(m)
            active_room_grouped = list(grouped_dict.items())
            db.commit()

    unbought_count = sum(1 for it in shopping_active if not it.is_bought)
    ru_months = ["января", "февраля", "марта", "апреля", "мая", "июня", "июля", "августа", "сентября", "октября", "ноября", "декабря"]
    ru_weekdays = ["понедельник", "вторник", "среда", "четверг", "пятница", "суббота", "воскресенье"]
    today_label = f"Сегодня, {ru_weekdays[today.weekday()]}, {today.day} {ru_months[today.month - 1]} {today.year}"
    # Salary confirmations are displayed only in Budget; rollover checks above
    # still calculate them when a period actually needs to close.
    salary_cycle_status = (
        get_salary_cycle_status(db, family.id, family.current_period)
        if tab == "budget" else None
    )

    return templates.TemplateResponse(
        request=request, name="index.html",
        context={
            "user": user, "family": family, "members": family_members, "active_tab": tab,
            "notification_preferences": (
                db.query(models.UserNotificationPreference).filter_by(user_id=user.id).first()
                if tab == "settings" else None
            ),
            "b_mode": b_mode, "err": err, "ok_msg": ok_msg,
            "fund_error": fund_error, "fuel_error": fuel_error,
            "mileage_error": mileage_error,
            "piggy_error": piggy_error,
            "piggy_history_by_bank": piggy_history_by_bank if user.show_budget else {},
            "analytics_savings_total": analytics_savings_total if user.show_budget else 0,
            "analytics_savings_target": analytics_savings_target if user.show_budget else 0,
            "analytics_goals": analytics_goals if user.show_budget else [],
            "analytics_period_rows": analytics_period_rows if user.show_budget else [],
            "analytics_max_period_value": analytics_max_period_value if user.show_budget else 0,
            "analytics_savings_by_month": analytics_savings_by_month if user.show_budget else [],
            "analytics_max_savings_change": analytics_max_savings_change if user.show_budget else 0,
            "budget_operation_token": secrets.token_urlsafe(24),
            "banks": visible_banks if user.show_budget else [], "budget_banks": budget_banks if user.show_budget else [], "shared_banks": shared_banks if user.show_budget else [], "mandatory": mandatory if user.show_budget else [], "categories": categories if user.show_budget else [],
            "transactions": transactions if user.show_budget else [], "member_contributions": member_contributions if user.show_budget else {},
            "last_tx": last_tx if user.show_budget else None, "budget_archive": budget_archive if user.show_budget else {},
            "active_period_label": active_period_label, "is_editing_archive": is_editing_archive,
            "active_period_close": active_close,
            "salary_cycle_status": salary_cycle_status,
            "today_label": today_label, "now_msk_str": realtime.now_msk().strftime("%Y-%m-%dT%H:%M"), "total_income": total_income if user.show_budget else 0, "total_expense": total_expense if user.show_budget else 0, "free_balance": free_balance if user.show_budget else 0,
            "stores": stores if user.show_shopping else [], "catalog": catalog if user.show_shopping else [], "shopping_active": shopping_active if user.show_shopping else [],
            "shopping_by_store": shopping_by_store if user.show_shopping else {}, "shopping_sections_by_store": shopping_sections_by_store if user.show_shopping else {}, "shopping_base": shopping_base if user.show_shopping else [],
            "shopping_archive": shopping_archive if user.show_shopping else [], "unbought_count": unbought_count if user.show_shopping else 0,
            "purchase_receipts": purchase_receipts if user.show_shopping else [],
            "shopping_funds": shopping_funds if user.show_shopping else [],
            "recipes_by_cat": recipes_by_cat if user.show_recipes else {}, "weekly_plan_map": weekly_plan_map if user.show_recipes else {}, "selected_week_plan_map": selected_week_plan_map if user.show_recipes else {}, "dated_week_map": dated_week_map if user.show_recipes else {}, "weekly_day_dates": weekly_day_dates if user.show_recipes else [], "meal_today": meal_today if user.show_recipes else None, "meal_week_label": meal_week_label if user.show_recipes else "", "meal_min_date": current_week_start.strftime("%Y-%m-%d") if user.show_recipes else "", "meal_max_date": plans_until.strftime("%Y-%m-%d") if user.show_recipes else "", "selected_week_start": selected_week_start if user.show_recipes else None, "previous_meal_week": previous_meal_week if user.show_recipes else None, "next_meal_week": next_meal_week if user.show_recipes else None, "has_previous_meal_week": has_previous_meal_week if user.show_recipes else False, "has_next_meal_week": has_next_meal_week if user.show_recipes else False, "is_current_meal_week": is_current_meal_week if user.show_recipes else True, "weekly_ingredients": weekly_ing_set if user.show_recipes else [], "weekly_ingredients_in_cart": weekly_ingredients_in_cart if user.show_recipes else set(), "weekly_meals_filled": weekly_meals_filled if user.show_recipes else 0, "weekly_ingredients_already_count": weekly_ingredients_already_count if user.show_recipes else 0, "weekly_ingredients_to_buy_count": weekly_ingredients_to_buy_count if user.show_recipes else 0, "dated_meal_plans": dated_meal_plans if user.show_recipes else [], "dated_meal_plans_count": dated_meal_plans_count if user.show_recipes else 0, "meal_calendar_weeks": meal_calendar_weeks if user.show_recipes else [], "meal_calendar_month_label": meal_calendar_month_label if user.show_recipes else "", "weekly_cost_estimate": weekly_cost_estimate if user.show_recipes else {"items": [], "total": 0, "priced_count": 0, "unpriced_count": 0, "item_count": 0},
            "single_tasks": single_tasks, "today_single_tasks": today_single_tasks, "today_tasks": today_tasks, "archived_tasks": archived_tasks,
            "task_lists_data": task_lists_data, "cal_reminders": cal_reminders,
            "push_reminders": all_reminders_for_push, "bdays": bdays_list if user.show_bdays else [],
            "status_buttons": status_buttons if user.show_statuses else [], "family_statuses": family_statuses if user.show_statuses else [],
            "active_treatments": active_treatments if user.show_health else [], "medicine_items": medicine_items if user.show_health else [],
            "upcoming_visits": upcoming_visits if user.show_health else [], "completed_visits": completed_visits if user.show_health else [],
            "upcoming_visits_today": upcoming_visits_today if user.show_health else [], "recommended_checkups": recommended_checkups if user.show_health else [],
            "storage_items": storage_items if user.show_storage else [],
            "child_profiles": child_profiles,
            "child_growth_by_child": child_growth_by_child,
            "car": car if user.show_auto else None, "cars": cars if user.show_auto else [], "mileage_due": mileage_due if user.show_auto else False, "car_logs": car_logs if user.show_auto else [], "car_service_logs": car_service_logs if user.show_auto else [],
            "car_supply_items": car_supply_items if user.show_auto else [],
            "car_supply_archive": car_supply_archive if user.show_auto else [],
            "car_seasonal_tasks": car_seasonal_tasks if user.show_auto else [],
            "car_seasonal_archive": car_seasonal_archive if user.show_auto else [],
            "car_documents": car_documents if user.show_auto else [],
            "documents_due_count": documents_due_count if user.show_auto else 0,
            "seasonal_soon_date": (realtime.now_msk().date() + timedelta(days=30)).isoformat(),
            "car_service_cost_total": car_service_cost_total if user.show_auto else 0,
            "car_service_cost_year": car_service_cost_year if user.show_auto else 0,
            "service_cost_months": service_cost_months if user.show_auto else [],
            "service_cost_month_max": service_cost_month_max if user.show_auto else 0,
            "analytics_distance_km": analytics_distance_km if user.show_auto else 0,
            "analytics_fuel_cost": analytics_fuel_cost if user.show_auto else 0,
            "analytics_maintenance_cost": analytics_maintenance_cost if user.show_auto else 0,
            "analytics_total_cost": analytics_total_cost if user.show_auto else 0,
            "analytics_cost_per_km": analytics_cost_per_km if user.show_auto else None,
            "analytics_cost_per_1000_km": analytics_cost_per_1000_km if user.show_auto else None,
            "car_operating_comparison": car_operating_comparison if user.show_auto else [],
            "service_date_days_left": service_date_days_left if user.show_auto else None,
            "today_iso": realtime.now_msk().date().isoformat(),
            "service_soon_date": (realtime.now_msk().date() + timedelta(days=14)).isoformat(),
            "service_error": request.query_params.get("service_error", ""),
            "supply_error": request.query_params.get("supply_error", ""),
            "supply_imported": request.query_params.get("supply_imported", ""),
            "seasonal_error": request.query_params.get("seasonal_error", ""),
            "seasonal_added": request.query_params.get("seasonal_added", ""),
            "seasonal_skipped": request.query_params.get("seasonal_skipped", ""),
            "eng_lvl": eng_lvl if user.show_english else None, "all_words": all_words if user.show_english else [], "user_prog": user_prog if user.show_english else {},
            "available_stories": available_stories if user.show_english else [], "level_order": english_data.LEVEL_ORDER,
            "chat_rooms": visible_rooms if user.show_chat else [], "active_room": active_room if user.show_chat else None, "active_room_grouped": active_room_grouped if user.show_chat else [],
            "total_unread_chat": total_unread_chat if user.show_chat else 0, "has_assigned_tasks": has_assigned_tasks, "active_room_presence": active_room_presence
        }
    )


@app.post("/register")
def register(
    request: Request,
    username: str = Form(...),
    display_name: str = Form(...),
    password: str = Form(...),
    confirm_password: str = Form(""),
    invite_code: str = Form(None),
    db: Session = Depends(database.get_db)
):
    username_clean = username.strip().lower()
    display_name_clean = display_name.strip()
    invite_clean = (invite_code or "").strip().upper()

    def registration_error(message: str):
        # Keep non-secret fields in the rendered form; never echo a password.
        return templates.TemplateResponse(
            request=request,
            name="index.html",
            context={
                "user": None,
                "err": message,
                "reg_name": display_name_clean,
                "reg_username": username_clean,
                "reg_invite": invite_code or "",
            },
            status_code=400,
        )

    if not re.fullmatch(r"[a-z0-9_.-]{3,32}", username_clean) or not display_name_clean or len(display_name_clean) > 60:
        return registration_error("Проверьте данные: логин — 3–32 символа (латиница, цифры, точка, дефис или подчёркивание), имя — до 60 символов.")
    pw_err = check_password_errors(password)
    if pw_err:
        return registration_error(pw_err)
    if not confirm_password:
        return registration_error("Повторите пароль во втором поле для подтверждения.")
    if password != confirm_password:
        return registration_error("Пароли не совпадают. Проверьте оба поля и попробуйте ещё раз.")
    if db.query(models.User).filter(models.User.username == username_clean).first():
        return registration_error("Этот логин уже занят. Придумайте другой логин.")

    family = None
    is_admin = False
    try:
        if invite_clean:
            family = db.query(models.Family).filter(
                models.Family.invite_code == invite_clean
            ).first()
            if not family:
                return registration_error("Семья с таким кодом приглашения не найдена. Проверьте код или оставьте поле пустым, чтобы создать новую семью.")
        else:
            family = models.Family(
                name=f"Семья ({display_name_clean})",
                invite_code=secrets.token_hex(3).upper(),
                current_period=get_current_period_label()
            )
            db.add(family)
            db.flush()
            is_admin = True

        new_user = models.User(
            username=username_clean,
            display_name=display_name_clean,
            hashed_password=pwd_context.hash(password),
            family_id=family.id,
            is_admin=is_admin
        )
        db.add(new_user)
        db.flush()

        if is_admin:
            db.add_all([
                models.PiggyBank(family_id=family.id, owner_id=new_user.id, name="Основная кубышка", is_main=True, allocation_percent=70.0, is_shared=False),
                models.PiggyBank(family_id=family.id, owner_id=new_user.id, name="Подушка безопасности", target_amount=300000, months_to_goal=12, allocation_percent=30.0, is_shared=True),
            ])
            for t_type, name in [("income", "Зарплата"), ("income", "Аванс"), ("income", "Прочее"), ("expense", "Продукты"), ("expense", "Дети"), ("expense", "Бензин")]:
                db.add(models.Category(family_id=family.id, t_type=t_type, name=name))
            for store_name in ["Магнит", "Пятёрочка", "Ашан", "Ozon", "ВкусВилл"]:
                db.add(models.Store(family_id=family.id, name=store_name))
            for product_name in ["Молоко", "Мука", "Морковь", "Масло сливочное", "Макароны", "Хлеб", "Яйца", "Сыр", "Курица", "Картофель", "Сахар", "Чай"]:
                db.add(models.ProductCatalog(family_id=family.id, name=product_name))
            db.add(models.CarProfile(family_id=family.id, last_mileage_check=realtime.now_msk()))

        db.commit()
        db.refresh(new_user)
    except Exception:
        db.rollback()
        raise

    resp = RedirectResponse(url="/", status_code=303)
    resp.set_cookie(
        key="user_id",
        value=make_session_cookie(new_user.id, new_user.session_version or 1),
        max_age=2592000,
        httponly=True,
        secure=True,
        samesite="lax",
        path="/"
    )
    return resp

@app.post("/login")
def login(username: str = Form(...), password: str = Form(...), db: Session = Depends(database.get_db)):
    user = db.query(models.User).filter(models.User.username == username.strip().lower()).first()
    if not user or not pwd_context.verify(password, user.hashed_password):
        return RedirectResponse(url=f"/?err={quote('Неверный логин или пароль. Проверьте раскладку и повторите попытку.')}", status_code=303)
    resp = RedirectResponse(url="/", status_code=303)
    resp.set_cookie(key="user_id", value=make_session_cookie(user.id, user.session_version or 1), max_age=2592000, httponly=True, secure=True, samesite="lax", path="/")
    return resp

@app.post("/logout")
async def logout(request: Request, db: Session = Depends(database.get_db)):
    # Revoke all sessions for this account, not only the cookie in this browser.
    user = get_current_user(request, db)
    if user:
        user.session_version = int(user.session_version or 1) + 1
        db.commit()
        await realtime.manager.disconnect_user(user.id)
    resp = RedirectResponse(url="/", status_code=303)
    resp.delete_cookie("user_id", path="/")
    return resp

@app.post("/profile/update")
async def update_profile(
    request: Request,
    display_name: str = Form(""),
    birth_date: str = Form(""),
    gender: str = Form("M"),
    new_password: str = Form(""),
    theme: str = Form(None),
    salary_day: str = Form(""),
    weather_city: str = Form(None),
    db: Session = Depends(database.get_db)
):
    user = get_current_user(request, db)
    if user:
        allowed_themes = {"light", "tg_dark", "emerald", "royal", "sand", "lavender", "graphite", "peach", "light-air", "warm-sand", "soft-lavender", "nordic-sage", "oled-dark", "midnight-ocean"}
        if len(display_name.strip()) > 60:
            return RedirectResponse(url="/?tab=profile&err=Имя%20не%20должно%20превышать%2060%20символов", status_code=303)
        if weather_city is not None and len(weather_city.strip()) > 100:
            return RedirectResponse(url="/?tab=settings&err=Название%20города%20не%20должно%20превышать%20100%20символов", status_code=303)
        if birth_date.strip():
            try:
                datetime.strptime(birth_date, "%Y-%m-%d")
            except (TypeError, ValueError):
                return RedirectResponse(url="/?tab=profile&err=Некорректная%20дата%20рождения", status_code=303)
        salary_day_value = None
        if salary_day.strip():
            try:
                salary_day_value = int(salary_day)
            except (TypeError, ValueError):
                return RedirectResponse(url="/?tab=profile&err=Некорректный%20день%20зарплаты", status_code=303)
            if not 1 <= salary_day_value <= 31:
                return RedirectResponse(url="/?tab=profile&err=День%20зарплаты%20должен%20быть%20от%201%20до%2031", status_code=303)
        # Serialize profile payday changes with shared-ledger writes and period close.
        # The close-day and current-period update must be atomic relative to the budget cycle.
        _lock_family_budget(db, user.family_id)
        password_changed = False
        if new_password.strip():
            pw_err = check_password_errors(new_password.strip())
            if pw_err:
                return RedirectResponse(url=f"/?tab=profile&err={quote(pw_err)}", status_code=303)
            user.hashed_password = pwd_context.hash(new_password.strip())
            user.session_version = int(user.session_version or 1) + 1
            password_changed = True
        if display_name.strip():
            user.display_name = display_name.strip()
        user.birth_date = birth_date.strip()
        user.gender = gender if gender in ("M", "F") else "M"
        if theme is not None:
            user.theme = theme if theme in allowed_themes else "light"
        user.salary_day = salary_day_value
        if weather_city is not None:
            user.weather_city = weather_city.strip()

        family = db.query(models.Family).filter(models.Family.id == user.family_id).first()
        if family:
            configured_days = [
                int(member.salary_day) for member in db.query(models.User).filter(
                    models.User.family_id == family.id,
                    models.User.id != user.id,
                    models.User.salary_day != None
                ).all()
            ]
            if salary_day_value is not None:
                configured_days.append(salary_day_value)
            family.budget_close_day = max(configured_days) if configured_days else 9
            # Do not shorten a cycle already in progress. Extend it if a configured payday
            # falls after its current end date, so that the last salary is not pushed out.
            if family.current_period and configured_days:
                period_start, period_end = _period_dates(family.current_period)
                if period_end:
                    required_end = _month_day(period_end.year, period_end.month, family.budget_close_day)
                    if required_end > period_end:
                        family.current_period = f"{period_start.strftime('%d.%m.%Y')} – {required_end.strftime('%d.%m.%Y')}"
        db.commit()
        response = RedirectResponse(url=f"/?tab=profile&ok_msg={quote('Профиль сохранён!')}", status_code=303)
        if password_changed:
            await realtime.manager.disconnect_user(user.id)
            response.set_cookie(
                key="user_id",
                value=make_session_cookie(user.id, user.session_version),
                max_age=2592000,
                httponly=True,
                secure=True,
                samesite="lax",
                path="/",
            )
        return response
    return RedirectResponse(url="/", status_code=303)


@app.post("/settings/preferences")
def update_app_preferences(
    request: Request,
    theme: str = Form("light"),
    weather_city: str = Form(""),
    db: Session = Depends(database.get_db)
):
    user = get_current_user(request, db)
    if not user:
        return RedirectResponse(url="/", status_code=303)
    allowed_themes = {"light", "tg_dark", "emerald", "royal", "sand", "lavender", "graphite", "peach"}
    if len(weather_city.strip()) > 100:
        return RedirectResponse(url="/?tab=settings&err=Название%20города%20не%20должно%20превышать%20100%20символов", status_code=303)
    user.theme = theme if theme in allowed_themes else "light"
    user.weather_city = weather_city.strip()
    db.commit()
    return RedirectResponse(url=f"/?tab=settings&ok_msg={quote('Настройки приложения сохранены!')}", status_code=303)

@app.post("/profile/notifications")
def update_notifications(
    request: Request,
    push_enabled: str = Form(None),
    mute_minutes: int = Form(0),
    mute_time: str = Form(""),
    mute_hours: int = Form(0),
    mute_extra_minutes: int = Form(0),
    notify_tasks: str = Form(None),
    notify_health: str = Form(None),
    notify_birthdays: str = Form(None),
    notify_chat: str = Form(None),
    db: Session = Depends(database.get_db)
):
    user = get_current_user(request, db)
    if user:
        user.push_enabled = (push_enabled == "on")
        preferences = db.query(models.UserNotificationPreference).filter_by(user_id=user.id).first()
        if not preferences:
            preferences = models.UserNotificationPreference(user_id=user.id)
            db.add(preferences)
        preferences.tasks_enabled = (notify_tasks == "on")
        preferences.health_enabled = (notify_health == "on")
        preferences.birthdays_enabled = (notify_birthdays == "on")
        preferences.chat_enabled = (notify_chat == "on")
        now_dt = realtime.now_msk()
        if mute_minutes > 0:
            user.mute_until = now_dt + timedelta(minutes=min(mute_minutes, 1440))
        elif mute_hours > 0 or mute_extra_minutes > 0:
            duration_minutes = min(max(mute_hours, 0), 24) * 60 + min(max(mute_extra_minutes, 0), 59)
            if duration_minutes > 0:
                user.mute_until = now_dt + timedelta(minutes=duration_minutes)
        elif re.fullmatch(r"(?:[01]\\d|2[0-3]):[0-5]\\d", mute_time or ""):
            hh, mm = [int(x) for x in mute_time.split(":")]
            target_dt = now_dt.replace(hour=hh, minute=mm, second=0, microsecond=0)
            if target_dt <= now_dt:
                target_dt += timedelta(days=1)
            user.mute_until = target_dt
        elif mute_minutes == -1:
            user.mute_until = None
        db.commit()
    return RedirectResponse(url="/?tab=settings", status_code=303)

@app.post("/chat/room/clear_period/{room_id}")
def clear_chat_period(room_id: int, request: Request, date_from: str = Form(...), date_to: str = Form(...), db: Session = Depends(database.get_db)):
    user = get_current_user(request, db)
    if not user or not user.show_chat:
        return RedirectResponse(url="/", status_code=303)
    room = db.query(models.ChatRoom).filter(
        models.ChatRoom.id == room_id, models.ChatRoom.family_id == user.family_id
    ).first()
    if not room or (room.chat_type == "assistant" and room.owner_id != user.id):
        return RedirectResponse(url="/?tab=chat", status_code=303)
    if room.chat_type == "direct" or (room.chat_type == "group" and room.member_ids):
        member_ids = {int(x) for x in (room.member_ids or "").split(",") if x.strip().isdigit()}
        if user.id not in member_ids:
            return RedirectResponse(url="/?tab=chat", status_code=303)
    try:
        dt1 = datetime.strptime(date_from[:10], "%Y-%m-%d")
        dt2 = datetime.strptime(date_to[:10], "%Y-%m-%d") + timedelta(days=1)
    except (TypeError, ValueError):
        return RedirectResponse(url=f"/?tab=chat&room_id={room_id}", status_code=303)
    if dt2 <= dt1:
        return RedirectResponse(url=f"/?tab=chat&room_id={room_id}", status_code=303)
    for m in db.query(models.ChatMessage).filter(
        models.ChatMessage.room_id == room_id,
        models.ChatMessage.family_id == user.family_id,
        models.ChatMessage.created_at >= dt1,
        models.ChatMessage.created_at < dt2,
        models.ChatMessage.deleted_at == None
    ).all():
        m.deleted_at = realtime.now_msk()
    db.commit()
    return RedirectResponse(url=f"/?tab=chat&room_id={room_id}", status_code=303)

@app.post("/profile/join_family")
async def join_family(request: Request, invite_code: str = Form(...), db: Session = Depends(database.get_db)):
    user = get_current_user(request, db)
    if user and invite_code.strip():
        target_fam = db.query(models.Family).filter(models.Family.invite_code == invite_code.strip().upper()).first()
        if not target_fam:
            return RedirectResponse(url=f"/?tab=settings&err={quote('Семья с таким кодом не найдена.')}", status_code=303)
        # Re-entering the current family must not silently revoke its administrator.
        if target_fam.id != user.family_id:
            user.family_id = target_fam.id
            user.is_admin = False
            # Role and module grants belong to the previous family, not to the user.
            user.role = "close_circle"
            for flag in (
                "show_budget", "show_shopping", "show_tasks", "show_auto",
                "show_english", "show_chat", "show_health", "show_recipes",
                "show_bdays", "show_storage", "show_statuses",
            ):
                setattr(user, flag, True)
            db.commit()
            # A socket opened under the old family must not keep receiving its live data.
            await realtime.manager.disconnect_user(user.id)
    return RedirectResponse(url=f"/?tab=settings&ok_msg={quote('Вы успешно присоединились к семье!')}", status_code=303)
@app.post("/category/add")
def add_category(request: Request, t_type: str = Form(...), name: str = Form(...), db: Session = Depends(database.get_db)):
    user = get_current_user(request, db)
    if user and t_type in ("income", "expense") and name.strip():
        db.add(models.Category(family_id=user.family_id, t_type=t_type, name=name.strip()))
        db.commit()
    return RedirectResponse(url="/?tab=budget", status_code=303)

@app.post("/category/edit/{cat_id}")
def edit_category(cat_id: int, request: Request, name: str = Form(...), db: Session = Depends(database.get_db)):
    user = get_current_user(request, db)
    if not user:
        return RedirectResponse(url="/", status_code=303)
    cat = db.query(models.Category).filter(models.Category.id == cat_id, models.Category.family_id == user.family_id).first()
    if cat and name.strip():
        cat.name = name.strip()
        db.commit()
    return RedirectResponse(url="/?tab=budget", status_code=303)

@app.post("/category/delete/{cat_id}")
def delete_category(cat_id: int, request: Request, db: Session = Depends(database.get_db)):
    user = get_current_user(request, db)
    if not user:
        return RedirectResponse(url="/", status_code=303)
    cat = db.query(models.Category).filter(models.Category.id == cat_id, models.Category.family_id == user.family_id).first()
    if cat:
        db.delete(cat)
        db.commit()
    return RedirectResponse(url="/?tab=budget", status_code=303)

@app.post("/transaction/add")
async def add_transaction(
    request: Request,
    t_type: str = Form(...),
    category: str = Form(...),
    amount: float = Form(...),
    comment: str = Form(""),
    is_personal: str = Form(None),
    target_period: str = Form(""),
    operation_key: str = Form(""),
    db: Session = Depends(database.get_db)
):
    user = get_current_user(request, db)
    if user:
        category = category.strip()
        comment = comment.strip()
        if (
            t_type not in ("income", "expense") or not category or len(category) > 120
            or len(comment) > 500 or not math.isfinite(amount) or amount <= 0
        ):
            return RedirectResponse(url="/?tab=budget&err=invalid_transaction", status_code=303)
        pers_flag = (is_personal == "on")
        if not pers_flag:
            _lock_family_budget(db, user.family_id)
        family = db.query(models.Family).filter(models.Family.id == user.family_id).first()
        if not family:
            return RedirectResponse(url="/?tab=budget", status_code=303)
        if not _claim_budget_operation(
            db, user.family_id, user.id,
            f"{operation_key}-transaction-add" if operation_key else "",
            "transaction_add",
        ):
            return RedirectResponse(url="/?tab=budget&err=duplicate_transaction", status_code=303)
        cur_p = family.current_period or get_current_period_label()
        use_p = target_period.strip() if target_period.strip() else cur_p
        is_arch = (use_p != cur_p)
        if t_type == "income" and not pers_flag and not is_arch:
            # Every shared income (salary, advance, bonus, dividends, etc.)
            # invalidates completion, regardless of the legacy checkbox.
            _invalidate_budget_income_confirmation(db, user.family_id, user.id, use_p)

        db.add(models.Transaction(
            family_id=user.family_id, user_id=user.id, author_name=user.display_name,
            type=t_type, category=category, amount=amount, comment=comment,
            is_personal=pers_flag, is_salary_contribution=(t_type == "income" and not pers_flag),
            period_label=use_p, is_archived=is_arch,
            created_at=realtime.now_msk()
        ))
        db.commit()

        if not pers_flag:
            await realtime.manager.broadcast_to_family(user.family_id, {
                "type": "budget_updated",
                "author": user.display_name,
                "amount": amount,
                "t_type": t_type
            })

        mode_q = "personal" if pers_flag else "shared"
        if is_arch:
            return RedirectResponse(url=f"/?tab=budget&b_mode={mode_q}&edit_period={use_p}", status_code=303)
        return RedirectResponse(url=f"/?tab=budget&b_mode={mode_q}", status_code=303)
    return RedirectResponse(url="/?tab=budget", status_code=303)

@app.post("/transaction/edit/{tx_id}")
async def edit_transaction(
    tx_id: int,
    request: Request,
    category: str = Form(...),
    amount: float = Form(...),
    comment: str = Form(""),
    operation_key: str = Form(""),
    b_mode: str = Form("shared"),
    edit_period: str = Form(""),
    db: Session = Depends(database.get_db),
):
    user = get_current_user(request, db)
    if not user:
        return RedirectResponse(url="/", status_code=303)

    _lock_family_budget(db, user.family_id)
    tx = db.query(models.Transaction).filter(
        models.Transaction.id == tx_id,
        models.Transaction.family_id == user.family_id,
    ).first()
    if not tx or (tx.is_personal and tx.user_id != user.id):
        return RedirectResponse(url="/?tab=budget", status_code=303)

    category = category.strip()
    comment = comment.strip()
    if (
        not category or len(category) > 120 or len(comment) > 500
        or not math.isfinite(amount) or amount <= 0
    ):
        return RedirectResponse(url="/?tab=budget&err=invalid_transaction", status_code=303)

    if not _claim_budget_operation(
        db, user.family_id, user.id,
        f"{operation_key}-transaction-edit-{tx_id}" if operation_key else "",
        "transaction_edit",
    ):
        return RedirectResponse(url="/?tab=budget&err=duplicate_transaction_edit", status_code=303)

    if tx.type == "income" and not tx.is_personal and not tx.is_archived:
        _invalidate_budget_income_confirmation(db, tx.family_id, tx.user_id, tx.period_label)

    # Keep the original type, owner, personal/shared scope, salary marker,
    # period, archive state, author and timestamp. Only correct user-entered
    # descriptive/amount fields; historical attribution must remain intact.
    tx.category = category
    tx.amount = amount
    tx.comment = comment
    db.commit()

    if not tx.is_personal:
        await realtime.manager.broadcast_to_family(user.family_id, {"type": "budget_updated"})

    mode = b_mode if b_mode in ("shared", "personal") else ("personal" if tx.is_personal else "shared")
    url = f"/?tab=budget&b_mode={mode}"
    if edit_period:
        url += "&edit_period=" + quote(edit_period)
    return RedirectResponse(url=url, status_code=303)


@app.post("/transaction/delete/{tx_id}")
async def delete_transaction(tx_id: int, request: Request, edit_period: str = Form(""), b_mode: str = Form("shared"), db: Session = Depends(database.get_db)):
    user = get_current_user(request, db)
    if not user:
        return RedirectResponse(url="/", status_code=303)
    _lock_family_budget(db, user.family_id)
    tx = db.query(models.Transaction).filter(
        models.Transaction.id == tx_id,
        models.Transaction.family_id == user.family_id,
    ).first()
    if tx and (not tx.is_personal or tx.user_id == user.id):
        was_shared = not tx.is_personal
        if tx.type == "income" and was_shared and not tx.is_archived:
            _invalidate_budget_income_confirmation(db, tx.family_id, tx.user_id, tx.period_label)
        # Reopen only the exact current-period mandatory payment linked to this expense.
        if tx.mandatory_payment_id and not tx.is_archived:
            family = db.query(models.Family).filter(models.Family.id == tx.family_id).first()
            if family and tx.period_label == (family.current_period or get_current_period_label()):
                payment = db.query(models.MandatoryPayment).filter(
                    models.MandatoryPayment.id == tx.mandatory_payment_id,
                    models.MandatoryPayment.family_id == tx.family_id,
                ).first()
                if payment:
                    payment.is_paid_this_month = False
        db.delete(tx)
        db.commit()
        if was_shared:
            await realtime.manager.broadcast_to_family(user.family_id, {"type": "budget_updated"})
    mode = b_mode if b_mode in ("shared", "personal") else "shared"
    url = f"/?tab=budget&b_mode={mode}"
    if edit_period:
        url += "&edit_period=" + quote(edit_period)
    return RedirectResponse(url=url, status_code=303)

@app.post("/budget/income/confirm")
def confirm_budget_income(request: Request, confirmation: str = Form(...), db: Session = Depends(database.get_db)):
    user = get_current_user(request, db)
    if not user:
        return RedirectResponse(url="/", status_code=303)
    _lock_family_budget(db, user.family_id)
    family = db.query(models.Family).filter(models.Family.id == user.family_id).first()
    if not family or confirmation not in ("complete", "no_income") or user.salary_day is None:
        return RedirectResponse(url="/?tab=budget&income_error=invalid", status_code=303)
    db.refresh(family)
    period_label = family.current_period or get_current_period_label()
    record = db.query(models.BudgetIncomeConfirmation).filter(
        models.BudgetIncomeConfirmation.family_id == family.id,
        models.BudgetIncomeConfirmation.user_id == user.id,
        models.BudgetIncomeConfirmation.period_label == period_label,
    ).first()
    if record:
        record.status = confirmation
        record.confirmed_at = realtime.now_msk()
    else:
        db.add(models.BudgetIncomeConfirmation(
            family_id=family.id, user_id=user.id, period_label=period_label,
            status=confirmation, confirmed_at=realtime.now_msk(),
        ))
    db.commit()
    return RedirectResponse(url="/?tab=budget", status_code=303)

@app.post("/budget/close_month")
def close_month(request: Request, db: Session = Depends(database.get_db)):
    # Совместимость со старыми открытыми страницами: закрытие теперь всегда
    # начинается с окна распределения остатков, а не обнуляет их молча.
    user = get_current_user(request, db)
    if not user:
        return RedirectResponse(url="/", status_code=303)
    return RedirectResponse(url="/?tab=budget&close_month=1", status_code=303)

@app.post("/piggy/distribute_custom")
async def distribute_custom(request: Request, db: Session = Depends(database.get_db)):
    """Move available budget into visible savings banks and record the transfer as an expense."""
    user = get_current_user(request, db)
    if not user:
        return RedirectResponse(url="/", status_code=303)

    form = await request.form()
    family = db.query(models.Family).filter(
        models.Family.id == user.family_id
    ).first()
    if not family:
        return RedirectResponse(url="/?tab=budget", status_code=303)

    b_mode = form.get("b_mode", "shared")
    if b_mode not in ("shared", "personal"):
        return RedirectResponse(url="/?tab=budget", status_code=303)

    # Lock before reading the ledger so competing allocations serialize.
    _lock_family_budget(db, user.family_id)
    db.refresh(family)

    active_transactions = db.query(models.Transaction).filter(
        models.Transaction.family_id == user.family_id,
        models.Transaction.is_archived == False,
    ).all()
    if b_mode == "personal":
        active_transactions = [
            tx for tx in active_transactions
            if tx.user_id == user.id and tx.is_personal
        ]
    else:
        active_transactions = [tx for tx in active_transactions if not tx.is_personal]
    available_balance = (
        sum(tx.amount for tx in active_transactions if tx.type == "income")
        - sum(tx.amount for tx in active_transactions if tx.type == "expense")
    )

    banks = db.query(models.PiggyBank).filter(
        models.PiggyBank.family_id == user.family_id
    ).all()
    entries = []
    total_amount = 0.0
    for bank in banks:
        if not can_user_see(bank, user.id):
            continue
        # A personal allocation may only enter a private bank, and a shared
        # allocation may only enter a shared bank. Visibility alone is not
        # enough: owners can see their private banks from the shared screen.
        if bool(bank.is_shared) != (b_mode == "shared"):
            if (form.get(f"amt_{bank.id}", "") or "").strip():
                return RedirectResponse(url=f"/?tab=budget&b_mode={b_mode}&err=bank_scope_mismatch", status_code=303)
            continue
        raw_amount = (form.get(f"amt_{bank.id}", "") or "").strip()
        if not raw_amount:
            continue
        # A visible personal bank is not a destination for another member's
        # personal budget. Visibility grants access to view, not ownership.
        if b_mode == "personal" and bank.owner_id != user.id:
            return RedirectResponse(url=f"/?tab=budget&b_mode={b_mode}&err=bank_scope_mismatch", status_code=303)
        try:
            amount_value = float(raw_amount)
        except (TypeError, ValueError):
            return RedirectResponse(url="/?tab=budget", status_code=303)
        if not math.isfinite(amount_value) or amount_value < 0:
            return RedirectResponse(url="/?tab=budget", status_code=303)
        if amount_value > 0:
            entries.append((bank, amount_value))
            total_amount += amount_value

    # Never allocate more than the actual free balance, including when several
    # banks are selected in the same form.
    if not entries or total_amount <= 0 or total_amount > available_balance + 0.005:
        return RedirectResponse(url="/?tab=budget", status_code=303)

    operation_key = (form.get("operation_key", "") or "").strip()
    if not _claim_budget_operation(
        db, user.family_id, user.id,
        f"{operation_key}-{b_mode}" if operation_key else "",
        "piggy_distribution",
    ):
        return RedirectResponse(url="/?tab=budget", status_code=303)

    now_dt = realtime.now_msk()
    period_label = family.current_period or get_current_period_label()
    for bank, amount_value in entries:
        bank.current_amount += amount_value
        _record_piggy_operation(
            db, bank, user, "deposit", amount_value,
            "Пополнение из свободного остатка бюджета",
        )
        db.add(models.Transaction(
            family_id=user.family_id,
            user_id=user.id,
            author_name=user.display_name,
            type="expense",
            category="Накопления",
            comment=f"Пополнение копилки «{bank.name}»",
            amount=amount_value,
            is_personal=(b_mode == "personal"),
            period_label=period_label,
            is_archived=False,
            created_at=now_dt,
        ))
    db.commit()
    await realtime.manager.broadcast_to_family(user.family_id, {"type": "budget_updated"})
    return RedirectResponse(url=f"/?tab=budget&b_mode={b_mode}", status_code=303)

@app.post("/piggy/adjust/{bank_id}")
async def adjust_piggy(bank_id: int, request: Request, action: str = Form(...), amount: float = Form(...), operation_key: str = Form(""), b_mode: str = Form("shared"), db: Session = Depends(database.get_db)):
    user = get_current_user(request, db)
    if not user:
        return RedirectResponse(url="/", status_code=303)
    _lock_family_budget(db, user.family_id)
    bank = db.query(models.PiggyBank).filter(models.PiggyBank.id == bank_id, models.PiggyBank.family_id == user.family_id).first()
    if (
        bank and can_user_see(bank, user.id)
        and (bank.is_shared or bank.owner_id == user.id)
        and b_mode in ("shared", "personal")
        and bool(bank.is_shared) == (b_mode == "shared")
        and action in ("add", "sub")
        and math.isfinite(amount) and amount > 0
        and (action != "sub" or amount <= bank.current_amount + 0.005)
    ):
        if not _claim_budget_operation(
            db, user.family_id, user.id,
            f"{operation_key}-{bank_id}-{action}" if operation_key else "",
            "piggy_adjust",
        ):
            return RedirectResponse(url="/?tab=budget", status_code=303)
        if action == "add":
            changed = db.query(models.PiggyBank).filter(
                models.PiggyBank.id == bank_id,
                models.PiggyBank.family_id == user.family_id,
            ).update({
                models.PiggyBank.current_amount:
                    models.PiggyBank.current_amount + amount,
            }, synchronize_session=False)
            operation_type = "deposit"
            operation_comment = "Ручное пополнение"
        else:
            # The balance condition belongs in the UPDATE, not only in the
            # earlier Python check, so two withdrawals cannot spend one balance.
            changed = db.query(models.PiggyBank).filter(
                models.PiggyBank.id == bank_id,
                models.PiggyBank.family_id == user.family_id,
                models.PiggyBank.current_amount >= amount - 0.005,
            ).update({
                models.PiggyBank.current_amount:
                    models.PiggyBank.current_amount - amount,
            }, synchronize_session=False)
            operation_type = "withdrawal"
            operation_comment = "Ручное снятие"
        if changed != 1:
            db.rollback()
            return RedirectResponse(url=f"/?tab=budget&b_mode={b_mode}", status_code=303)
        db.refresh(bank)
        _record_piggy_operation(
            db, bank, user, operation_type, amount, operation_comment
        )
        db.commit()
        await realtime.manager.broadcast_to_family(user.family_id, {"type": "budget_updated"})
    mode = b_mode if b_mode in ("shared", "personal") else "shared"
    return RedirectResponse(url=f"/?tab=budget&b_mode={mode}", status_code=303)

@app.post("/mandatory/add")
def add_mandatory(request: Request, title: str = Form(...), amount: float = Form(0.0), remember_amount: str = Form(None), is_shared: str = Form(None), b_mode: str = Form("shared"), db: Session = Depends(database.get_db)):
    user = get_current_user(request, db)
    mode = b_mode if b_mode in ("shared", "personal") else "shared"
    if user:
        _lock_family_budget(db, user.family_id)
    if user and title.strip() and math.isfinite(amount) and amount >= 0:
        created_is_shared = (is_shared == "on")
        db.add(models.MandatoryPayment(family_id=user.family_id, owner_id=user.id, title=title.strip(), default_amount=amount, remember_amount=(remember_amount == "on"), is_shared=created_is_shared))
        db.commit()
        # Open the budget that will actually contain the newly created template.
        mode = "shared" if created_is_shared else "personal"
    return RedirectResponse(url=f"/?tab=budget&b_mode={mode}", status_code=303)

@app.post("/mandatory/pay/{mp_id}")
async def pay_mandatory(mp_id: int, request: Request, actual_amount: float = Form(...), b_mode: str = Form("shared"), db: Session = Depends(database.get_db)):
    user = get_current_user(request, db)
    if not user:
        return RedirectResponse(url="/", status_code=303)
    _lock_family_budget(db, user.family_id)
    mp = db.query(models.MandatoryPayment).filter(models.MandatoryPayment.id == mp_id, models.MandatoryPayment.family_id == user.family_id).first()
    expected_mode = "shared" if mp and mp.is_shared else "personal"
    if mp and b_mode != expected_mode:
        return RedirectResponse(url=f"/?tab=budget&b_mode={expected_mode}", status_code=303)
    if (mp and can_user_see(mp, user.id) and (mp.is_shared or mp.owner_id == user.id)
        and not mp.is_paid_this_month and math.isfinite(actual_amount) and actual_amount > 0):
        family = db.query(models.Family).filter(models.Family.id == user.family_id).first()
        if not family:
            return RedirectResponse(url="/?tab=budget", status_code=303)
        # Claim payment with a conditional UPDATE. Two concurrent requests may
        # both read the unpaid row, but only one can change it from unpaid to paid.
        claimed = db.query(models.MandatoryPayment).filter(
            models.MandatoryPayment.id == mp_id,
            models.MandatoryPayment.family_id == user.family_id,
            models.MandatoryPayment.is_paid_this_month == False,
        ).update(
            {models.MandatoryPayment.is_paid_this_month: True},
            synchronize_session=False,
        )
        if claimed == 1:
            if mp.remember_amount:
                mp.default_amount = actual_amount
            db.add(models.Transaction(
                family_id=user.family_id,
                user_id=user.id,
                author_name=user.display_name,
                type="expense",
                category="Обязательный платеж",
                comment=mp.title,
                amount=actual_amount,
                mandatory_payment_id=mp.id,
                is_personal=(not mp.is_shared),
                period_label=family.current_period or get_current_period_label(),
                created_at=realtime.now_msk(),
            ))
            db.commit()
            await realtime.manager.broadcast_to_family(user.family_id, {"type": "budget_updated"})
        else:
            db.rollback()
    mode = b_mode if b_mode in ("shared", "personal") else "shared"
    return RedirectResponse(url=f"/?tab=budget&b_mode={mode}", status_code=303)

@app.post("/piggy/add")
def add_piggy(request: Request, name: str = Form(...), sub_tag: str = Form(""), target_amount: float = Form(0.0), months_to_goal: int = Form(3), is_shared: str = Form(None), allowed_ids: list[str] = Form([]), db: Session = Depends(database.get_db)):
    user = get_current_user(request, db)
    if user:
        _lock_family_budget(db, user.family_id)
    if user and name.strip() and math.isfinite(target_amount) and target_amount >= 0 and months_to_goal > 0:
        valid_ids = {str(member.id) for member in db.query(models.User).filter(models.User.family_id == user.family_id).all()}
        allowed_ids = [member_id for member_id in allowed_ids if member_id in valid_ids]
        db.add(models.PiggyBank(family_id=user.family_id, owner_id=user.id, name=name.strip(), sub_tag=sub_tag.strip(), target_amount=target_amount, months_to_goal=max(months_to_goal, 1), is_shared=(is_shared == "on"), allowed_users=",".join(allowed_ids)))
        db.commit()
    return RedirectResponse(url="/?tab=budget", status_code=303)

@app.post("/piggy/edit/{bank_id}")
def edit_piggy(
    bank_id: int, request: Request,
    name: str = Form(...), sub_tag: str = Form(""),
    target_amount: float = Form(0.0), months_to_goal: int = Form(1),
    db: Session = Depends(database.get_db)
):
    user = get_current_user(request, db)
    if not user:
        return RedirectResponse(url="/", status_code=303)
    _lock_family_budget(db, user.family_id)
    bank = db.query(models.PiggyBank).filter(models.PiggyBank.id == bank_id, models.PiggyBank.family_id == user.family_id).first()
    if bank and bank.owner_id == user.id and can_user_see(bank, user.id) and name.strip() and math.isfinite(target_amount) and target_amount >= 0 and months_to_goal > 0:
        bank.name = name.strip()
        bank.sub_tag = sub_tag.strip()
        bank.target_amount = target_amount
        bank.months_to_goal = max(months_to_goal, 1)
        db.commit()
    return RedirectResponse(url="/?tab=budget", status_code=303)

@app.post("/piggy/delete/{bank_id}")
def delete_piggy(bank_id: int, request: Request, db: Session = Depends(database.get_db)):
    user = get_current_user(request, db)
    if not user:
        return RedirectResponse(url="/", status_code=303)
    _lock_family_budget(db, user.family_id)
    bank = db.query(models.PiggyBank).filter(models.PiggyBank.id == bank_id, models.PiggyBank.family_id == user.family_id).first()
    if bank and bank.owner_id == user.id and can_user_see(bank, user.id):
        if not math.isfinite(bank.current_amount) or bank.current_amount > 0.005:
            return RedirectResponse(
                url="/?tab=budget&piggy_error=nonzero_balance",
                status_code=303,
            )
        has_history = db.query(models.PiggyBankOperation.id).filter(
            models.PiggyBankOperation.family_id == user.family_id,
            models.PiggyBankOperation.bank_id == bank.id,
        ).first()
        if has_history:
            return RedirectResponse(
                url="/?tab=budget&piggy_error=has_history",
                status_code=303,
            )
        db.delete(bank)
        db.commit()
    return RedirectResponse(url="/?tab=budget", status_code=303)

@app.post("/piggy/toggle_share/{bank_id}")
def toggle_bank_share(bank_id: int, request: Request, db: Session = Depends(database.get_db)):
    user = get_current_user(request, db)
    if not user:
        return RedirectResponse(url="/", status_code=303)
    _lock_family_budget(db, user.family_id)
    bank = db.query(models.PiggyBank).filter(models.PiggyBank.id == bank_id, models.PiggyBank.owner_id == user.id).first()
    if bank:
        has_history = db.query(models.PiggyBankOperation.id).filter(
            models.PiggyBankOperation.family_id == user.family_id,
            models.PiggyBankOperation.bank_id == bank.id,
        ).first()
        # Changing visibility must never expose an existing private balance
        # or its operation history to the rest of the family (or hide shared
        # funds that were already included in the family budget).
        if abs(float(bank.current_amount or 0)) > 0.005 or has_history:
            return RedirectResponse(
                url="/?tab=budget&piggy_error=scope_locked",
                status_code=303,
            )
        bank.is_shared = not bank.is_shared
        db.commit()
    return RedirectResponse(url="/?tab=budget", status_code=303)

# --- МОДУЛЬ 2: ПОКУПКИ, РЕЦЕПТЫ И ИНТЕГРАЦИЯ С ПОМОЩНИКОМ ---
def _normalize_shopping_store(db: Session, family_id: int, store_name: str) -> str:
    """Accept only the default store or a store owned by the current family."""
    clean_name = " ".join((store_name or "Любой").split())
    if not clean_name or clean_name.casefold() == "любой":
        return "Любой"
    stores = db.query(models.Store).filter(
        models.Store.family_id == family_id,
    ).all()
    normalized = clean_name.casefold()
    store = next(
        (candidate for candidate in stores
         if " ".join((candidate.name or "").split()).casefold() == normalized),
        None,
    )
    return store.name if store else "Любой"


def _shopping_aisle(name: str) -> tuple[int, str]:
    """Approximate grocery aisle based on product name; editable item names remain untouched."""
    value = " ".join((name or "").casefold().split())
    groups = [
        ("🥬 Овощи и фрукты", ("овощ", "фрукт", "яблок", "банан", "апельсин", "лимон", "груш", "виноград", "ягод", "картоф", "морков", "огур", "помидор", "томат", "капуст", "лук", "чеснок", "перец", "зелень", "салат", "авокадо")),
        ("🥖 Хлеб и выпечка", ("хлеб", "батон", "булоч", "лаваш", "пита", "багет", "круассан", "пекар", "торт", "пирог", "печень", "сухар")),
        ("🥛 Молочное и яйца", ("молок", "кефир", "йогурт", "творог", "сыр", "сметан", "сливк", "масло слив", "яйц", "ряжен", "айран")),
        ("🥩 Мясо, птица и рыба", ("мяс", "говядин", "свинин", "куриц", "курин", "индейк", "фарш", "колбас", "сосиск", "ветчин", "рыб", "лосос", "форел", "тунец", "кревет", "морепродукт")),
        ("🧊 Заморозка", ("заморож", "морожен", "пельмен", "вареник", "замороз", "лед")),
        ("🥫 Бакалея и консервы", ("круп", "рис", "греч", "макарон", "мук", "сахар", "соль", "спец", "чай", "кофе", "консерв", "фасол", "горох", "масло подсол", "кетчуп", "майонез", "соус", "мед", "джем", "орех", "сухофрукт", "вода")),
        ("🧃 Напитки", ("сок", "газиров", "лимонад", "кола", "напит", "морс", "компот", "минерал")),
        ("🧼 Дом и бытовая химия", ("порош", "гель для стир", "кондиционер для белья", "моющ", "чистящ", "губк", "пакет", "бумаг туалет", "салфет", "мыло", "шампун", "зубн", "подгуз", "пелен", "бытов")),
    ]
    for index, (title, keywords) in enumerate(groups):
        if any(keyword in value for keyword in keywords):
            return index, title
    return len(groups), "🛒 Прочее"


def _shopping_identity(name: str, store_name: str = "Любой") -> tuple[str, str]:
    """Normalize product/store keys consistently for basket deduplication."""
    clean_name = " ".join((name or "").split()).casefold()
    clean_store = " ".join((store_name or "Любой").split()).casefold() or "любой"
    return clean_name, clean_store


def _ensure_product_catalog_entry(db: Session, family_id: int, product_name: str) -> None:
    """Keep one normalized product name per family; Python casefold handles Cyrillic."""
    normalized_name = " ".join((product_name or "").split()).casefold()
    if not normalized_name:
        return
    names = db.query(models.ProductCatalog.name).filter(
        models.ProductCatalog.family_id == family_id,
    ).all()
    exists = any(
        " ".join((catalog_name or "").split()).casefold() == normalized_name
        for (catalog_name,) in names
    )
    if not exists:
        db.add(models.ProductCatalog(family_id=family_id, name=" ".join(product_name.split())))


@app.post("/store/add")
def add_store(request: Request, name: str = Form(...), db: Session = Depends(database.get_db)):
    user = get_current_user(request, db)
    if not user or not user.show_shopping:
        return RedirectResponse(url="/?tab=settings&err=module_access_disabled", status_code=303)
    clean_name = " ".join((name or "").split())
    if clean_name and len(clean_name) <= 80:
        existing_stores = db.query(models.Store).filter(
            models.Store.family_id == user.family_id,
        ).all()
        normalized_name = clean_name.casefold()
        exists = any(
            " ".join((store.name or "").split()).casefold() == normalized_name
            for store in existing_stores
        )
        if not exists:
            db.add(models.Store(family_id=user.family_id, name=clean_name))
            db.commit()
    return RedirectResponse(url="/?tab=shopping", status_code=303)


@app.post("/store/update/{store_id}")
def update_store(store_id: int, request: Request, name: str = Form(...), db: Session = Depends(database.get_db)):
    user = get_current_user(request, db)
    if not user or not user.show_shopping:
        return RedirectResponse(url="/?tab=settings&err=module_access_disabled", status_code=303)
    store = db.query(models.Store).filter(
        models.Store.id == store_id,
        models.Store.family_id == user.family_id,
    ).first()
    clean_name = " ".join((name or "").split())
    if store and clean_name and len(clean_name) <= 80:
        existing_stores = db.query(models.Store).filter(
            models.Store.family_id == user.family_id,
            models.Store.id != store_id,
        ).all()
        normalized_name = clean_name.casefold()
        duplicate = any(
            " ".join((candidate.name or "").split()).casefold() == normalized_name
            for candidate in existing_stores
        )
        if not duplicate:
            old_name = " ".join((store.name or "").split()).casefold()
            store.name = clean_name
            for item in db.query(models.ShoppingItem).filter(
                models.ShoppingItem.family_id == user.family_id,
            ).all():
                if " ".join((item.store_name or "").split()).casefold() == old_name:
                    item.store_name = clean_name
            db.commit()
    return RedirectResponse(url="/?tab=shopping", status_code=303)


@app.post("/store/delete/{store_id}")
def delete_store(store_id: int, request: Request, db: Session = Depends(database.get_db)):
    user = get_current_user(request, db)
    if not user or not user.show_shopping:
        return RedirectResponse(url="/?tab=settings&err=module_access_disabled", status_code=303)
    st = db.query(models.Store).filter(
        models.Store.id == store_id, models.Store.family_id == user.family_id,
    ).first()
    if st:
        normalized_store = " ".join((st.name or "").split()).casefold()
        for item in db.query(models.ShoppingItem).filter(
            models.ShoppingItem.family_id == user.family_id,
        ).all():
            if " ".join((item.store_name or "").split()).casefold() == normalized_store:
                item.store_name = "Любой"
        db.delete(st)
        db.commit()
    return RedirectResponse(url="/?tab=shopping", status_code=303)


@app.post("/shopping/add")
def add_shopping(request: Request, name: str = Form(...), store_name: str = Form("Любой"), weight: str = Form(""), max_price: float = Form(0.0), product_url: str = Form(""), is_base: str = Form(None), db: Session = Depends(database.get_db)):
    user = get_current_user(request, db)
    if not user or not user.show_shopping:
        return RedirectResponse(url="/?tab=settings&err=module_access_disabled", status_code=303)
    clean_name = " ".join((name or "").split())
    clean_store = "Любой"
    if clean_name and len(clean_name) <= 200 and math.isfinite(max_price) and 0 <= max_price <= 10000000:
        clean_store = _normalize_shopping_store(db, user.family_id, store_name)
        _ensure_product_catalog_entry(db, user.family_id, clean_name)
        item = models.ShoppingItem(
            family_id=user.family_id, name=clean_name, store_name=clean_store,
            weight=(weight or "").strip()[:100], max_price=max_price,
            product_url=safe_external_url(product_url), is_base_basket=(is_base == "on"),
        )
        db.add(item)
        db.commit()
        if request.headers.get("x-requested-with") == "XMLHttpRequest":
            return JSONResponse({
                "id": item.id, "name": item.name, "store": item.store_name,
                "price": item.max_price, "actualPrice": item.actual_price,
                "weight": item.weight or "", "url": item.product_url or "",
                "isBought": bool(item.is_bought),
            })
    return RedirectResponse(url=f"/?tab=shopping&store={quote(clean_store, safe='')}", status_code=303)


@app.post("/shopping/update/{item_id}")
def update_shopping_item(item_id: int, request: Request, name: str = Form(...), store_name: str = Form("Любой"), weight: str = Form(""), max_price: float = Form(0.0), actual_price: float = Form(0.0), product_url: str = Form(""), db: Session = Depends(database.get_db)):
    user = get_current_user(request, db)
    if not user or not user.show_shopping:
        return RedirectResponse(url="/?tab=settings&err=module_access_disabled", status_code=303)
    item = db.query(models.ShoppingItem).filter(
        models.ShoppingItem.id == item_id, models.ShoppingItem.family_id == user.family_id,
    ).first()
    clean_name = " ".join((name or "").split())
    if item and clean_name and len(clean_name) <= 200 and math.isfinite(max_price) and 0 <= max_price <= 10000000 and math.isfinite(actual_price) and 0 <= actual_price <= 10000000:
        item.name = clean_name
        _ensure_product_catalog_entry(db, user.family_id, clean_name)
        item.store_name = _normalize_shopping_store(db, user.family_id, store_name)
        if actual_price > 0:
            # Editing a known paid price must update the reference price too;
            # keep the previous reference untouched when the field is cleared.
            item.last_price = actual_price
            item.price_weight = (weight or "").strip()[:100]
        elif not getattr(item, "price_weight", "") and (item.last_price or 0) > 0:
            item.price_weight = item.weight or "?"
        item.weight = (weight or "").strip()[:100]
        item.max_price = max_price
        item.actual_price = actual_price
        item.product_url = safe_external_url(product_url)
        db.commit()
    return RedirectResponse(url="/?tab=shopping", status_code=303)


@app.post("/shopping/toggle/{item_id}")
async def toggle_shopping(item_id: int, request: Request, actual_spent: float = Form(0.0), db: Session = Depends(database.get_db)):
    user = get_current_user(request, db)
    if not user or not user.show_shopping:
        return RedirectResponse(url="/?tab=settings&err=module_access_disabled", status_code=303)
    _lock_family_budget(db, user.family_id)
    item = db.query(models.ShoppingItem).filter(
        models.ShoppingItem.id == item_id,
        models.ShoppingItem.family_id == user.family_id,
        models.ShoppingItem.is_base_basket == False,
    ).first()
    # Purchase confirmation is one-way: retries cannot undo a purchase.
    if item and math.isfinite(actual_spent) and 0 <= actual_spent <= 10000000 and not item.is_bought:
        item.is_bought = True
        item.bought_at = realtime.now_msk()
        if actual_spent > 0:
            # Keep the item-level price for price history and receipt details.
            # The actual expense is accounted once, when the selected receipt
            # is closed against its food/household fund.
            item.actual_price = actual_spent
            item.last_price = actual_spent
            item.price_weight = item.weight or ""
        if item.batch_id:
            db.flush()
            remaining = db.query(models.ShoppingItem).filter(
                models.ShoppingItem.family_id == user.family_id,
                models.ShoppingItem.batch_id == item.batch_id,
                models.ShoppingItem.is_bought == False
            ).count()
            if remaining == 0:
                helper_msgs = db.query(models.ChatMessage).filter(
                    models.ChatMessage.family_id == user.family_id,
                    models.ChatMessage.shopping_batch_id == item.batch_id
                ).all()
                for hm in helper_msgs:
                    helper_room = db.query(models.ChatRoom).filter(
                        models.ChatRoom.id == hm.room_id,
                        models.ChatRoom.family_id == user.family_id,
                        models.ChatRoom.chat_type == "assistant",
                        models.ChatRoom.owner_id == user.id
                    ).first()
                    if not helper_room:
                        continue
                    hm.deleted_at = realtime.now_msk()
                    await realtime.manager.broadcast_to_users(user.family_id, {user.id}, {
                        "type": "delete_message", "id": hm.id, "room_id": hm.room_id, "scope": "all", "user_id": user.id
                    })
        db.commit()
    return RedirectResponse(url="/?tab=shopping", status_code=303)


@app.post("/shopping/restore/{item_id}")
def restore_shopping_item(item_id: int, request: Request, db: Session = Depends(database.get_db)):
    user = get_current_user(request, db)
    if not user or not user.show_shopping:
        return RedirectResponse(url="/?tab=settings&err=module_access_disabled", status_code=303)
    item = db.query(models.ShoppingItem).filter(
        models.ShoppingItem.id == item_id,
        models.ShoppingItem.family_id == user.family_id,
        models.ShoppingItem.is_base_basket == False,
        models.ShoppingItem.is_bought == True,
    ).first()
    if item:
        item.is_bought = False
        item.bought_at = None
        item.actual_price = 0.0
        db.commit()
    return RedirectResponse(url="/?tab=shopping", status_code=303)


@app.post("/shopping/delete_batch")
async def delete_shopping_batch(request: Request, db: Session = Depends(database.get_db)):
    user = get_current_user(request, db)
    if not user or not user.show_shopping:
        return RedirectResponse(url="/?tab=settings&err=module_access_disabled", status_code=303)
    form = await request.form()
    ids = list({int(x) for x in (form.get("selected_item_ids", "") or "").split(",") if x.strip().isdigit()})
    if ids:
        db.query(models.ShoppingItem).filter(
            models.ShoppingItem.family_id == user.family_id,
            models.ShoppingItem.is_base_basket == False,
            models.ShoppingItem.id.in_(ids)
        ).delete(synchronize_session=False)
        db.commit()
    return RedirectResponse(url="/?tab=shopping", status_code=303)


@app.post("/shopping/delete/{item_id}")
def delete_shopping(item_id: int, request: Request, db: Session = Depends(database.get_db)):
    user = get_current_user(request, db)
    if not user or not user.show_shopping:
        return RedirectResponse(url="/?tab=settings&err=module_access_disabled", status_code=303)
    item = db.query(models.ShoppingItem).filter(
        models.ShoppingItem.id == item_id, models.ShoppingItem.family_id == user.family_id,
    ).first()
    if item:
        db.delete(item)
        db.commit()
    return RedirectResponse(url="/?tab=shopping", status_code=303)


@app.post("/shopping/load_base")
def load_base_basket(request: Request, db: Session = Depends(database.get_db)):
    user = get_current_user(request, db)
    if not user or not user.show_shopping:
        return RedirectResponse(url="/?tab=settings&err=module_access_disabled", status_code=303)
    base_items = db.query(models.ShoppingItem).filter(
        models.ShoppingItem.family_id == user.family_id,
        models.ShoppingItem.is_base_basket == True,
    ).all()
    active_items = db.query(models.ShoppingItem).filter(
        models.ShoppingItem.family_id == user.family_id,
        models.ShoppingItem.is_base_basket == False,
        models.ShoppingItem.is_bought == False,
    ).all()
    active_keys = {
        _shopping_identity(item.name, item.store_name)
        for item in active_items
    }
    added = 0
    for base in base_items:
        key = _shopping_identity(base.name, base.store_name)
        if not key[0] or key in active_keys:
            continue
        db.add(models.ShoppingItem(
            family_id=user.family_id, name=base.name, store_name=base.store_name or "Любой",
            weight=base.weight or "", max_price=base.max_price or 0,
            product_url=base.product_url or "", is_base_basket=False,
        ))
        active_keys.add(key)
        added += 1
    if added:
        db.commit()
    return RedirectResponse(url="/?tab=shopping", status_code=303)


@app.post("/shopping/send_to")
async def send_shopping_list(request: Request, db: Session = Depends(database.get_db)):
    user = get_current_user(request, db)
    if not user or not user.show_shopping or not user.show_chat:
        return RedirectResponse(url="/?tab=settings&err=module_access_disabled", status_code=303)
    assistant_room = None
    if user:
        items = db.query(models.ShoppingItem).filter(models.ShoppingItem.family_id == user.family_id, models.ShoppingItem.is_base_basket == False, models.ShoppingItem.is_bought == False).all()
        if items:
            batch_code = secrets.token_hex(4)
            by_store = {}
            for it in items:
                it.batch_id = batch_code
                by_store.setdefault(it.store_name or "Любой", []).append(it.name)

            blocks = []
            for st_name, prod_list in by_store.items():
                block = f"🏪 {st_name}:\n" + "\n".join(f"• {p}" for p in prod_list)
                blocks.append(block)
            msg_text = "🛒 Список покупок:\n\n" + "\n\n".join(blocks)

            assistant_room = db.query(models.ChatRoom).filter(models.ChatRoom.family_id == user.family_id, models.ChatRoom.chat_type == "assistant", models.ChatRoom.owner_id == user.id).first()
            if assistant_room:
                db.add(models.ChatMessage(
                    room_id=assistant_room.id, family_id=user.family_id, sender_id=user.id,
                    sender_name="Помощник", text=msg_text, shopping_batch_id=batch_code,
                    status="read", read_at=realtime.now_msk(), created_at=realtime.now_msk()
                ))
                assistant_room.updated_at = realtime.now_msk()
            db.commit()
    return RedirectResponse(url=f"/?tab=chat&room_id={assistant_room.id if assistant_room else 0}", status_code=303)

RECIPE_CATEGORIES = {"Супы", "Салаты", "Вторые блюда", "Выпечка", "Торты"}

def _clean_recipe_fields(category: str, title: str, ingredients: str, instructions: str):
    category = (category or "").strip()
    title = (title or "").strip()
    ingredients = (ingredients or "").strip()
    instructions = (instructions or "").strip()
    if category not in RECIPE_CATEGORIES or not title or not ingredients:
        return None
    if len(title) > 120 or len(ingredients) > 5000 or len(instructions) > 12000:
        return None
    return category, title, ingredients, instructions

@app.get("/api/recipes/catalog")
def get_recipe_catalog(request: Request, db: Session = Depends(database.get_db)):
    """Return lightweight recipe data only when the cookbook or meal picker is opened."""
    user = get_current_user(request, db)
    if not user or not user.show_recipes:
        return JSONResponse({"error": "Доступ к рецептам отключён"}, status_code=403)
    recipes = db.query(models.Recipe).options(load_only(
        models.Recipe.id,
        models.Recipe.family_id,
        models.Recipe.owner_id,
        models.Recipe.category,
        models.Recipe.title,
        models.Recipe.ingredients,
        models.Recipe.is_shared,
    )).filter(
        models.Recipe.family_id == user.family_id,
        or_(
            models.Recipe.owner_id == user.id,
            models.Recipe.is_shared == True,
        ),
    ).order_by(models.Recipe.title.asc()).all()
    return [
        {
            "id": recipe.id,
            "category": recipe.category,
            "title": recipe.title,
            "ingredients": recipe.ingredients or "",
        }
        for recipe in recipes if can_user_see(recipe, user.id)
    ]


@app.get("/api/recipes/{recipe_id}")
def get_recipe_details(recipe_id: int, request: Request, db: Session = Depends(database.get_db)):
    user = get_current_user(request, db)
    if not user or not user.show_recipes:
        return JSONResponse({"error": "Доступ к рецептам отключён"}, status_code=403)
    recipe = db.query(models.Recipe).filter(
        models.Recipe.id == recipe_id,
        models.Recipe.family_id == user.family_id,
        or_(
            models.Recipe.owner_id == user.id,
            models.Recipe.is_shared == True,
        ),
    ).first()
    if not recipe or not can_user_see(recipe, user.id):
        return JSONResponse({"error": "Рецепт не найден"}, status_code=404)
    return {
        "id": recipe.id,
        "category": recipe.category,
        "title": recipe.title,
        "ingredients": recipe.ingredients,
        "instructions": recipe.instructions or "",
    }


@app.post("/recipe/add")
def add_recipe(request: Request, category: str = Form(""), title: str = Form(""), ingredients: str = Form(""), instructions: str = Form(""), is_shared: str = Form(None), db: Session = Depends(database.get_db)):
    user = get_current_user(request, db)
    if not user or not user.show_recipes:
        return RedirectResponse(url="/?tab=settings&err=module_access_disabled", status_code=303)
    fields = _clean_recipe_fields(category, title, ingredients, instructions)
    if user and fields:
        category, title, ingredients, instructions = fields
        db.add(models.Recipe(family_id=user.family_id, owner_id=user.id, category=category, title=title, ingredients=ingredients, instructions=instructions, is_shared=(is_shared == "on")))
        db.commit()
    return RedirectResponse(url="/?tab=shopping", status_code=303)

@app.post("/recipe/edit/{recipe_id}")
def edit_recipe(recipe_id: int, request: Request, category: str = Form(""), title: str = Form(""), ingredients: str = Form(""), instructions: str = Form(""), db: Session = Depends(database.get_db)):
    user = get_current_user(request, db)
    if not user or not user.show_recipes:
        return RedirectResponse(url="/?tab=settings&err=module_access_disabled", status_code=303)
    if not user:
        return RedirectResponse(url="/", status_code=303)
    rec = db.query(models.Recipe).filter(models.Recipe.id == recipe_id, models.Recipe.family_id == user.family_id).first()
    fields = _clean_recipe_fields(category, title, ingredients, instructions)
    if rec and can_user_see(rec, user.id) and fields:
        rec.category, rec.title, rec.ingredients, rec.instructions = fields
        db.commit()
    return RedirectResponse(url="/?tab=shopping", status_code=303)

@app.post("/recipe/to_cart_selected")
def recipe_to_cart_selected(request: Request, selected_items: list[str] = Form([]), db: Session = Depends(database.get_db)):
    user = get_current_user(request, db)
    if not user or not user.show_recipes or not user.show_shopping:
        return RedirectResponse(url="/?tab=settings&err=module_access_disabled", status_code=303)
    if user and selected_items:
        existing = db.query(models.ShoppingItem).options(load_only(
            models.ShoppingItem.id,
            models.ShoppingItem.name,
            models.ShoppingItem.weight,
            models.ShoppingItem.price_weight,
            models.ShoppingItem.last_price,
            models.ShoppingItem.actual_price,
        )).filter(
            models.ShoppingItem.family_id == user.family_id,
            models.ShoppingItem.is_bought == False,
        ).all()
        by_product = {}
        for item in existing:
            legacy_name, legacy_weight, legacy_dimension, _ = _parse_recipe_ingredient(item.name)
            if legacy_dimension:
                # Earlier versions stored the whole ingredient string in the name.
                item.name = legacy_name
                if not item.weight:
                    item.weight = legacy_weight
            key = _recipe_ingredient_identity(item.name)
            if key:
                by_product.setdefault(key, []).append(item)

        # Aggregate repeated products from this submission before touching the cart.
        pending = {}
        for raw in selected_items[:100]:
            product, weight, dimension, base_amount = _parse_recipe_ingredient(raw)
            product = " ".join((product or "").split())[:200]
            key = _recipe_ingredient_identity(product)
            if not product or not key:
                continue
            group_key = (key, dimension or "unitless")
            if group_key not in pending:
                pending[group_key] = {
                    "name": product, "dimension": dimension,
                    "amount": base_amount, "weight": weight,
                }
            elif dimension and base_amount is not None:
                pending[group_key]["amount"] += base_amount

        # Synchronize product suggestions in one read and add only missing names.
        catalog_names = db.query(models.ProductCatalog.name).filter(
            models.ProductCatalog.family_id == user.family_id,
        ).all()
        catalog_keys = {
            " ".join((name or "").split()).casefold()
            for (name,) in catalog_names
        }
        for entry in pending.values():
            normalized_name = " ".join(entry["name"].split())
            catalog_key = normalized_name.casefold()
            if catalog_key not in catalog_keys:
                db.add(models.ProductCatalog(family_id=user.family_id, name=normalized_name))
                catalog_keys.add(catalog_key)

        for entry in pending.values():
            product_key = _recipe_ingredient_identity(entry["name"])
            dimension = entry["dimension"]
            matching = None
            for item in by_product.get(product_key, []):
                if not dimension:
                    matching = item
                    break
                existing_dimension, existing_amount = _parse_shopping_weight(item.weight)
                if not item.weight or existing_dimension == dimension:
                    matching = item
                    if item.weight and existing_dimension == dimension:
                        if (
                            not getattr(item, "price_weight", "")
                            and ((item.last_price or 0) > 0 or (item.actual_price or 0) > 0)
                        ):
                            item.price_weight = item.weight or "?"
                        entry["amount"] += existing_amount
                    break

            if matching:
                if dimension:
                    if (
                        not matching.weight
                        and not getattr(matching, "price_weight", "")
                        and ((matching.last_price or 0) > 0 or (matching.actual_price or 0) > 0)
                    ):
                        matching.price_weight = "?"
                    matching.weight = _format_shopping_weight(dimension, entry["amount"])
                elif not matching.weight and entry["weight"]:
                    matching.weight = entry["weight"]
                continue

            new_item = models.ShoppingItem(
                family_id=user.family_id,
                name=entry["name"],
                weight=_format_shopping_weight(dimension, entry["amount"]) if dimension else entry["weight"],
                store_name="Любой",
                is_base_basket=False,
            )
            db.add(new_item)
            by_product.setdefault(product_key, []).append(new_item)

        db.commit()
    return RedirectResponse(url="/?tab=shopping", status_code=303)

# --- ДЕЛА: ЗАДАЧИ С ТАЙМИНГОМ, КАЛЕНДАРЬ И РЕДАКТИРОВАНИЕ ДР ---
@app.post("/task/create_smart")
def create_smart_task(
    request: Request,
    mode: str = Form("single"),
    title: str = Form(...),
    time_slot: str = Form(""),
    tasks_text: str = Form(""),
    rem1: str = Form(""),
    rem2: str = Form(""),
    is_shared: str = Form(None),
    allowed_ids: list[str] = Form([]),
    return_tab: str = Form("tasks"),
    db: Session = Depends(database.get_db)
):
    user = get_current_user(request, db)
    clean_title = (title or "").strip()
    safe_return_tab = "today" if return_tab == "today" else "tasks"
    return_url = f"/?tab={safe_return_tab}"
    if not user or not user.show_tasks:
        return RedirectResponse(url="/?tab=settings&err=module_access_disabled", status_code=303)
    if not clean_title or mode not in ("single", "list"):
        return RedirectResponse(url=return_url + "&err=invalid_task", status_code=303)

    try:
        family_user_ids = {
            str(uid) for (uid,) in db.query(models.User.id).filter(
                models.User.family_id == user.family_id
            ).all()
        }
        allowed_str = ",".join(uid for uid in allowed_ids if uid in family_user_ids)
        shared_flag = (is_shared == "on")
        if mode == "single":
            db.add(models.TaskItem(
                list_id=None, family_id=user.family_id, owner_id=user.id,
                title=clean_title, time_slot=(time_slot or "").strip(),
                is_shared=shared_flag, allowed_users=allowed_str
            ))
        else:
            rems = [r.strip() for r in (rem1, rem2) if r and r.strip()]
            task_list = models.TaskList(
                family_id=user.family_id, owner_id=user.id, title=clean_title,
                reminders_json=json.dumps(rems), is_shared=shared_flag, allowed_users=allowed_str
            )
            db.add(task_list)
            db.flush()
            # Create the list and its initial items in one transaction. A failure
            # must not leave an empty/partial list behind.
            for line in (tasks_text or "").splitlines():
                clean_line = line.strip()
                if clean_line:
                    db.add(models.TaskItem(
                        list_id=task_list.id, family_id=user.family_id,
                        owner_id=user.id, title=clean_line,
                        is_shared=shared_flag, allowed_users=allowed_str
                    ))
        db.commit()
    except Exception:
        db.rollback()
        logger.exception("Could not save task or task list for user_id=%s", user.id)
        return RedirectResponse(url=return_url + "&err=task_save_failed", status_code=303)
    return RedirectResponse(url=return_url, status_code=303)

@app.post("/tasklist/edit/{list_id}")
def edit_task_list(list_id: int, request: Request, title: str = Form(...), rem1: str = Form(""), rem2: str = Form(""), db: Session = Depends(database.get_db)):
    user = get_current_user(request, db)
    if not user or not user.show_tasks:
        return RedirectResponse(url="/?tab=settings&err=module_access_disabled", status_code=303)
    tl = db.query(models.TaskList).filter(models.TaskList.id == list_id, models.TaskList.family_id == user.family_id).first()
    if tl and can_access_task(tl, user) and title.strip():
        tl.title = title.strip()
        tl.reminders_json = json.dumps([r for r in [rem1, rem2] if r and r.strip()])
        db.commit()
    return RedirectResponse(url=return_url, status_code=303)

@app.post("/taskitem/add/{list_id}")
def add_task_item(list_id: int, request: Request, title: str = Form(...), time_slot: str = Form(""), db: Session = Depends(database.get_db)):
    user = get_current_user(request, db)
    if not user or not user.show_tasks:
        return RedirectResponse(url="/?tab=settings&err=module_access_disabled", status_code=303)
    if title.strip():
        task_list = db.query(models.TaskList).filter(
            models.TaskList.id == list_id, models.TaskList.family_id == user.family_id
        ).first()
        if task_list and can_access_task(task_list, user):
            db.add(models.TaskItem(
                list_id=list_id, family_id=user.family_id, owner_id=user.id,
                title=title.strip(), time_slot=time_slot.strip(),
                is_shared=task_list.is_shared, allowed_users=task_list.allowed_users
            ))
            db.commit()
    return RedirectResponse(url="/?tab=tasks", status_code=303)

@app.post("/taskitem/edit/{item_id}")
def edit_task_item(item_id: int, request: Request, title: str = Form(...), time_slot: str = Form(""), db: Session = Depends(database.get_db)):
    user = get_current_user(request, db)
    if not user or not user.show_tasks:
        return RedirectResponse(url="/?tab=settings&err=module_access_disabled", status_code=303)
    item = db.query(models.TaskItem).filter(models.TaskItem.id == item_id, models.TaskItem.family_id == user.family_id).first()
    if item and can_access_task_item(item, user, db) and title.strip():
        item.title = title.strip()
        item.time_slot = time_slot.strip()
        db.commit()
    return RedirectResponse(url="/?tab=tasks", status_code=303)

@app.post("/taskitem/delete/{item_id}")
def delete_task_item(item_id: int, request: Request, db: Session = Depends(database.get_db)):
    user = get_current_user(request, db)
    if not user or not user.show_tasks:
        return RedirectResponse(url="/?tab=settings&err=module_access_disabled", status_code=303)
    item = db.query(models.TaskItem).filter(
        models.TaskItem.id == item_id,
        models.TaskItem.family_id == user.family_id,
    ).first()
    if item and can_access_task_item(item, user, db):
        # Offline idempotency receipts reference the task via a foreign key.
        # Remove those receipts with the task to avoid dangling references and
        # allow normal deletion after one or more offline state synchronizations.
        db.query(models.OfflineTaskOperation).filter(
            models.OfflineTaskOperation.task_item_id == item.id
        ).delete(synchronize_session=False)
        db.delete(item)
        db.commit()
    return RedirectResponse(url="/?tab=tasks", status_code=303)


@app.get("/api/offline/tasks")
def offline_tasks_snapshot(request: Request, db: Session = Depends(database.get_db)):
    """Return only task records this authenticated member may see; never shared-cache this response."""
    user = get_current_user(request, db)
    headers = {"Cache-Control": "no-store, private", "Pragma": "no-cache"}
    if not user:
        return JSONResponse({"error": "authentication_required"}, status_code=401, headers=headers)
    if not user.family_id:
        return JSONResponse({"error": "family_required"}, status_code=403, headers=headers)
    items = db.query(models.TaskItem).filter(
        models.TaskItem.family_id == user.family_id,
        models.TaskItem.is_archived == False,
    ).order_by(models.TaskItem.id).limit(1000).all()
    visible = [item for item in items if can_access_task_item(item, user, db)]
    visible_list_ids = {item.list_id for item in visible if item.list_id is not None}
    visible_lists = {}
    if visible_list_ids:
        list_rows = db.query(models.TaskList).filter(
            models.TaskList.id.in_(visible_list_ids),
            models.TaskList.family_id == user.family_id,
        ).all()
        visible_lists = {row.id: row.title for row in list_rows if can_access_task(row, user)}
    reminders = []
    if user.show_tasks:
        reminder_rows = db.query(models.CalendarReminder).filter(
            models.CalendarReminder.family_id == user.family_id,
        ).order_by(models.CalendarReminder.remind_at).limit(500).all()
        reminders = [item for item in reminder_rows if can_user_see(item, user.id)]
    return JSONResponse({
        "user_id": user.id,
        "family_id": user.family_id,
        "generated_at": realtime.now_msk().isoformat(),
        "calendar_reminders": [{
            "id": item.id,
            "title": item.title or "",
            "remind_at": item.remind_at or "",
            "repeat_interval": item.repeat_interval or "once",
        } for item in reminders],
        "tasks": [{
            "id": item.id,
            "list_id": item.list_id,
            "list_title": visible_lists.get(item.list_id, "Отдельные задачи") if item.list_id is not None else "Отдельные задачи",
            "title": item.title or "",
            "time_slot": item.time_slot or "",
            "due_date": item.due_date or "",
            "is_done": bool(item.is_done),
            "completed_at": item.completed_at.isoformat() if item.completed_at else None,
            "updated_at": item.updated_at.isoformat() if item.updated_at else None,
        } for item in visible],
    }, headers=headers)


@app.get("/api/offline/shopping")
def offline_shopping_snapshot(request: Request, db: Session = Depends(database.get_db)):
    """Return a bounded, private shopping snapshot for the authenticated family."""
    user = get_current_user(request, db)
    headers = {"Cache-Control": "no-store, private", "Pragma": "no-cache"}
    if not user:
        return JSONResponse({"error": "authentication_required"}, status_code=401, headers=headers)
    if not user.family_id:
        return JSONResponse({"error": "family_required"}, status_code=403, headers=headers)
    if not user.show_shopping:
        return JSONResponse({"error": "shopping_forbidden"}, status_code=403, headers=headers)
    stores = db.query(models.Store).filter(
        models.Store.family_id == user.family_id,
    ).order_by(models.Store.name, models.Store.id).limit(200).all()
    items = db.query(models.ShoppingItem).filter(
        models.ShoppingItem.family_id == user.family_id,
    ).order_by(
        models.ShoppingItem.is_bought.asc(), models.ShoppingItem.store_name.asc(),
        models.ShoppingItem.name.asc(), models.ShoppingItem.id.asc(),
    ).limit(1000).all()
    return JSONResponse({
        "user_id": user.id, "family_id": user.family_id,
        "generated_at": realtime.now_msk().isoformat(),
        "stores": [{"id": item.id, "name": item.name or ""} for item in stores],
        "items": [{
            "id": item.id, "name": item.name or "",
            "store_name": item.store_name or "Любой",
            "weight": item.weight or "", "max_price": float(item.max_price or 0),
            "actual_price": float(item.actual_price or 0),
            "last_price": float(item.last_price or 0),
            "price_weight": item.price_weight or "",
            "product_url": safe_external_url(item.product_url),
            "is_bought": bool(item.is_bought),
            "is_base_basket": bool(item.is_base_basket),
            "bought_at": item.bought_at.isoformat() if item.bought_at else None,
        } for item in items],
    }, headers=headers)


@app.post("/api/offline/shopping/operation")
async def apply_offline_shopping_operation(request: Request, db: Session = Depends(database.get_db)):
    """Apply one offline shopping mutation with replay protection and optimistic state checks."""
    headers = {"Cache-Control": "no-store, private", "Pragma": "no-cache"}
    user = get_current_user(request, db)
    if not user:
        return JSONResponse({"error": "authentication_required"}, status_code=401, headers=headers)
    if not user.family_id:
        return JSONResponse({"error": "family_required"}, status_code=403, headers=headers)
    if not user.show_shopping:
        return JSONResponse({"error": "shopping_forbidden"}, status_code=403, headers=headers)
    try:
        payload = await request.json()
    except Exception:
        return JSONResponse({"error": "invalid_json"}, status_code=400, headers=headers)
    if not isinstance(payload, dict):
        return JSONResponse({"error": "invalid_payload"}, status_code=400, headers=headers)

    operation_key = str(payload.get("operation_key") or "").strip().lower()
    if not re.fullmatch(r"[0-9a-f]{8}-[0-9a-f]{4}-[1-8][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}", operation_key):
        return JSONResponse({"error": "invalid_operation_key"}, status_code=400, headers=headers)
    if payload.get("expected_user_id") != user.id or payload.get("expected_family_id") != user.family_id:
        return JSONResponse({"error": "identity_mismatch"}, status_code=409, headers=headers)

    operation_type = str(payload.get("type") or "").strip()
    if operation_type not in {"add", "update", "delete", "set_bought", "store_add", "store_rename", "store_delete", "load_base"}:
        return JSONResponse({"error": "unsupported_shopping_operation"}, status_code=400, headers=headers)
    canonical_payload = {key: value for key, value in payload.items() if key != "operation_key"}
    try:
        payload_hash = hashlib.sha256(
            json.dumps(canonical_payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")
        ).hexdigest()
    except (TypeError, ValueError):
        return JSONResponse({"error": "invalid_payload"}, status_code=400, headers=headers)

    # Authentication may already have opened a read transaction. End it before
    # taking SQLite's write reservation so concurrent device requests serialize
    # before reading the idempotency ledger or the mutable shopping state.
    db.commit()
    db.connection().exec_driver_sql("BEGIN IMMEDIATE")

    previous = db.query(models.OfflineShoppingOperation).filter(
        models.OfflineShoppingOperation.family_id == user.family_id,
        models.OfflineShoppingOperation.operation_key == operation_key,
    ).first()
    if previous:
        if previous.user_id != user.id or previous.payload_hash != payload_hash:
            return JSONResponse({"error": "operation_key_conflict"}, status_code=409, headers=headers)
        try:
            result = json.loads(previous.result_json or "{}")
        except Exception:
            result = {}
        return JSONResponse({"status": "already_applied", **result}, headers=headers)

    if operation_type == "add":
        name = " ".join(str(payload.get("name") or "").split())
        store_name = " ".join(str(payload.get("store_name") or "Любой").split()) or "Любой"
        weight = str(payload.get("weight") or "").strip()[:100]
        product_url = safe_external_url(payload.get("product_url"))
        try:
            max_price = float(payload.get("max_price") or 0)
        except (TypeError, ValueError):
            max_price = float("nan")
        if not name or len(name) > 200 or not math.isfinite(max_price) or not 0 <= max_price <= 10000000:
            return JSONResponse({"error": "invalid_shopping_item"}, status_code=400, headers=headers)
        store_name = _normalize_shopping_store(db, user.family_id, store_name)
        _ensure_product_catalog_entry(db, user.family_id, name)
        item = models.ShoppingItem(
            family_id=user.family_id, name=name, store_name=store_name,
            weight=weight, max_price=max_price, product_url=product_url,
            is_base_basket=False, is_bought=False,
        )
        db.add(item)
    elif operation_type == "store_add":
        store_name = " ".join(str(payload.get("name") or "").split())
        if not store_name or len(store_name) > 80:
            return JSONResponse({"error": "invalid_store_name"}, status_code=400, headers=headers)
        existing = db.query(models.Store).filter(models.Store.family_id == user.family_id).all()
        normalized = store_name.casefold()
        if any(" ".join((candidate.name or "").split()).casefold() == normalized for candidate in existing):
            return JSONResponse({"error": "store_name_exists"}, status_code=409, headers=headers)
        store = models.Store(family_id=user.family_id, name=store_name)
        db.add(store)
    elif operation_type in {"store_rename", "store_delete"}:
        try:
            store_id = int(payload.get("store_id"))
        except (TypeError, ValueError):
            return JSONResponse({"error": "invalid_store_id"}, status_code=400, headers=headers)
        store = db.query(models.Store).filter(
            models.Store.id == store_id, models.Store.family_id == user.family_id,
        ).first()
        if not store:
            return JSONResponse({"error": "shopping_store_not_found"}, status_code=404, headers=headers)
        base_state = payload.get("base_state")
        current_state = {"name": store.name or ""}
        if not isinstance(base_state, dict):
            return JSONResponse({"error": "missing_base_state"}, status_code=400, headers=headers)
        if base_state != current_state:
            return JSONResponse({
                "error": "shopping_store_conflict", "store_id": store.id,
                "current_state": current_state,
            }, status_code=409, headers=headers)
        if operation_type == "store_rename":
            store_name = " ".join(str(payload.get("name") or "").split())
            if not store_name or len(store_name) > 80:
                return JSONResponse({"error": "invalid_store_name"}, status_code=400, headers=headers)
            existing = db.query(models.Store).filter(
                models.Store.family_id == user.family_id, models.Store.id != store.id,
            ).all()
            normalized = store_name.casefold()
            if any(" ".join((candidate.name or "").split()).casefold() == normalized for candidate in existing):
                return JSONResponse({"error": "store_name_exists"}, status_code=409, headers=headers)
            old_name = " ".join((store.name or "").split()).casefold()
            store.name = store_name
            for linked_item in db.query(models.ShoppingItem).filter(
                models.ShoppingItem.family_id == user.family_id,
            ).all():
                if " ".join((linked_item.store_name or "").split()).casefold() == old_name:
                    linked_item.store_name = store_name
        else:
            old_name = " ".join((store.name or "").split()).casefold()
            for linked_item in db.query(models.ShoppingItem).filter(
                models.ShoppingItem.family_id == user.family_id,
            ).all():
                if " ".join((linked_item.store_name or "").split()).casefold() == old_name:
                    linked_item.store_name = "Любой"
            db.delete(store)
    elif operation_type == "load_base":
        base_items = db.query(models.ShoppingItem).filter(
            models.ShoppingItem.family_id == user.family_id,
            models.ShoppingItem.is_base_basket == True,
        ).all()
        active_items = db.query(models.ShoppingItem).filter(
            models.ShoppingItem.family_id == user.family_id,
            models.ShoppingItem.is_base_basket == False,
            models.ShoppingItem.is_bought == False,
        ).all()
        active_keys = {_shopping_identity(item.name, item.store_name) for item in active_items}
        added_items = []
        for base in base_items:
            key = _shopping_identity(base.name, base.store_name)
            if not key[0] or key in active_keys:
                continue
            new_item = models.ShoppingItem(
                family_id=user.family_id, name=base.name, store_name=base.store_name or "Любой",
                weight=base.weight or "", max_price=base.max_price or 0,
                product_url=safe_external_url(base.product_url), is_base_basket=False,
            )
            db.add(new_item)
            added_items.append(new_item)
            active_keys.add(key)
    else:
        try:
            item_id = int(payload.get("item_id"))
        except (TypeError, ValueError):
            return JSONResponse({"error": "invalid_item_id"}, status_code=400, headers=headers)
        item = db.query(models.ShoppingItem).filter(
            models.ShoppingItem.id == item_id,
            models.ShoppingItem.family_id == user.family_id,
        ).first()
        if not item:
            return JSONResponse({"error": "shopping_item_not_found"}, status_code=404, headers=headers)
        base_state = payload.get("base_state")
        if not isinstance(base_state, dict):
            return JSONResponse({"error": "missing_base_state"}, status_code=400, headers=headers)
        current_state = {
            "name": item.name or "", "store_name": item.store_name or "Любой",
            "weight": item.weight or "", "max_price": float(item.max_price or 0),
            "product_url": safe_external_url(item.product_url),
            "is_bought": bool(item.is_bought), "is_base_basket": bool(item.is_base_basket),
            "actual_price": float(item.actual_price or 0), "last_price": float(item.last_price or 0),
            "price_weight": item.price_weight or "",
        }
        if base_state != current_state:
            return JSONResponse({
                "error": "shopping_item_conflict", "item_id": item.id,
                "current_state": current_state,
            }, status_code=409, headers=headers)
        if operation_type == "update":
            changes = payload.get("changes")
            if not isinstance(changes, dict):
                return JSONResponse({"error": "invalid_changes"}, status_code=400, headers=headers)
            name = " ".join(str(changes.get("name", item.name) or "").split())
            try:
                max_price = float(changes.get("max_price", item.max_price) or 0)
                actual_price = float(changes.get("actual_price", item.actual_price) or 0)
            except (TypeError, ValueError):
                max_price = actual_price = float("nan")
            if not name or len(name) > 200 or not math.isfinite(max_price) or not 0 <= max_price <= 10000000 or not math.isfinite(actual_price) or not 0 <= actual_price <= 10000000:
                return JSONResponse({"error": "invalid_shopping_item"}, status_code=400, headers=headers)
            item.name = name
            _ensure_product_catalog_entry(db, user.family_id, name)
            item.store_name = _normalize_shopping_store(db, user.family_id, changes.get("store_name", item.store_name))
            item.weight = str(changes.get("weight", item.weight) or "").strip()[:100]
            item.max_price = max_price
            item.actual_price = actual_price
            item.product_url = safe_external_url(changes.get("product_url", item.product_url))
            if actual_price > 0:
                item.last_price = actual_price
                item.price_weight = item.weight or ""
            elif not item.price_weight and item.last_price > 0:
                item.price_weight = item.weight or "?"
        elif operation_type == "delete":
            db.delete(item)
        elif operation_type == "set_bought":
            desired = payload.get("is_bought")
            if not isinstance(desired, bool):
                return JSONResponse({"error": "invalid_bought_state"}, status_code=400, headers=headers)
            if desired and item.is_base_basket:
                return JSONResponse({"error": "base_basket_item_cannot_be_bought"}, status_code=409, headers=headers)
            if desired and not item.is_bought:
                item.is_bought = True
                item.bought_at = realtime.now_msk()
            elif not desired and item.is_bought:
                item.is_bought = False
                item.bought_at = None
                item.actual_price = 0.0
                # Preserve last_price and price_weight as historical reference data.

    if operation_type in {"add", "store_add", "load_base"}:
        db.flush()
    if operation_type in {"add", "update", "delete", "set_bought"}:
        result = {"item_id": item.id if operation_type != "delete" else int(payload["item_id"])}
    elif operation_type in {"store_add", "store_rename", "store_delete"}:
        result = {"store_id": store.id if operation_type != "store_delete" else int(payload["store_id"])}
    else:
        result = {"added_item_ids": [entry.id for entry in added_items], "added_count": len(added_items)}
    ledger = models.OfflineShoppingOperation(
        family_id=user.family_id, user_id=user.id, operation_key=operation_key,
        payload_hash=payload_hash, operation_type=operation_type,
        result_json=json.dumps(result, ensure_ascii=False, separators=(",", ":")),
        created_at=realtime.now_msk(),
    )
    db.add(ledger)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        previous = db.query(models.OfflineShoppingOperation).filter(
            models.OfflineShoppingOperation.family_id == user.family_id,
            models.OfflineShoppingOperation.operation_key == operation_key,
        ).first()
        if previous and previous.user_id == user.id and previous.payload_hash == payload_hash:
            try:
                replay_result = json.loads(previous.result_json or "{}")
            except Exception:
                replay_result = {}
            return JSONResponse({"status": "already_applied", **replay_result}, headers=headers)
        return JSONResponse({"error": "operation_key_conflict"}, status_code=409, headers=headers)
    return JSONResponse({"status": "applied", **result}, headers=headers)


@app.get("/api/offline/budget")
def offline_budget_snapshot(request: Request, db: Session = Depends(database.get_db)):
    """Return the active-period budget visible to this member for offline viewing."""
    user = get_current_user(request, db)
    headers = {"Cache-Control": "no-store, private", "Pragma": "no-cache"}
    if not user:
        return JSONResponse({"error": "authentication_required"}, status_code=401, headers=headers)
    if not user.family_id:
        return JSONResponse({"error": "family_required"}, status_code=403, headers=headers)
    if not user.show_budget:
        return JSONResponse({"error": "budget_forbidden"}, status_code=403, headers=headers)

    family = db.query(models.Family).filter(models.Family.id == user.family_id).first()
    if not family:
        return JSONResponse({"error": "family_required"}, status_code=403, headers=headers)
    period_label = family.current_period or get_current_period_label(family.budget_close_day or 9)
    budget_mode = request.query_params.get("b_mode", "shared")
    transaction_query = db.query(models.Transaction).filter(
        models.Transaction.family_id == user.family_id,
        models.Transaction.period_label == period_label,
        models.Transaction.is_archived == False,
    )
    if budget_mode == "personal":
        transaction_query = transaction_query.filter(
            models.Transaction.is_personal == True,
            models.Transaction.user_id == user.id,
        )
    else:
        transaction_query = transaction_query.filter(models.Transaction.is_personal == False)
    transactions = transaction_query.order_by(
        models.Transaction.created_at.desc(), models.Transaction.id.desc()
    ).limit(2000).all()
    categories = db.query(models.Category).filter(
        models.Category.family_id == user.family_id,
    ).order_by(models.Category.t_type, models.Category.name).all()
    mandatory = db.query(models.MandatoryPayment).filter(
        models.MandatoryPayment.family_id == user.family_id,
        (models.MandatoryPayment.is_shared == True) | (models.MandatoryPayment.owner_id == user.id),
    ).order_by(models.MandatoryPayment.id).all()
    total_income = sum(float(item.amount or 0) for item in transactions if item.type == "income")
    total_expense = sum(float(item.amount or 0) for item in transactions if item.type == "expense")
    return JSONResponse({
        "user_id": user.id,
        "family_id": user.family_id,
        "generated_at": realtime.now_msk().isoformat(),
        "period_label": period_label,
        "budget_mode": "personal" if budget_mode == "personal" else "shared",
        "transactions": [{
            "id": item.id, "user_id": item.user_id, "author_name": item.author_name or "",
            "type": item.type, "category": item.category or "", "comment": item.comment or "",
            "amount": float(item.amount or 0), "is_personal": bool(item.is_personal),
            "created_at": item.created_at.isoformat() if item.created_at else None,
        } for item in transactions],
        "categories": [{"id": item.id, "type": item.t_type, "name": item.name} for item in categories],
        "mandatory_payments": [{
            "id": item.id, "title": item.title or "", "amount": float(item.default_amount or 0),
            "is_paid": bool(item.is_paid_this_month), "is_shared": bool(item.is_shared),
        } for item in mandatory],
        "totals": {"income": round(total_income, 2), "expense": round(total_expense, 2),
                   "balance": round(total_income - total_expense, 2)},
    }, headers=headers)


@app.post("/api/offline/budget/transaction")
async def apply_offline_budget_transaction(request: Request, db: Session = Depends(database.get_db)):
    """Create one income/expense from the offline queue; operation_key makes retries safe."""
    user = get_current_user(request, db)
    headers = {"Cache-Control": "no-store, private", "Pragma": "no-cache"}
    if not user:
        return JSONResponse({"error": "authentication_required"}, status_code=401, headers=headers)
    if not user.family_id:
        return JSONResponse({"error": "family_required"}, status_code=403, headers=headers)
    if not user.show_budget:
        return JSONResponse({"error": "budget_forbidden"}, status_code=403, headers=headers)
    try:
        payload = await request.json()
    except Exception:
        return JSONResponse({"error": "invalid_json"}, status_code=400, headers=headers)
    if not isinstance(payload, dict):
        return JSONResponse({"error": "invalid_payload"}, status_code=400, headers=headers)

    expected_user_id = payload.get("expected_user_id")
    expected_family_id = payload.get("expected_family_id")
    if (isinstance(expected_user_id, bool) or not isinstance(expected_user_id, int)
            or isinstance(expected_family_id, bool) or not isinstance(expected_family_id, int)
            or expected_user_id != user.id or expected_family_id != user.family_id):
        return JSONResponse({"error": "identity_mismatch"}, status_code=409, headers=headers)

    operation_key = str(payload.get("operation_key", "")).strip()
    if not re.fullmatch(r"[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[1-8][0-9a-fA-F]{3}-[89abAB][0-9a-fA-F]{3}-[0-9a-fA-F]{12}", operation_key):
        return JSONResponse({"error": "invalid_operation_key"}, status_code=400, headers=headers)
    t_type = payload.get("type")
    category = str(payload.get("category", "")).strip()
    comment = str(payload.get("comment", "")).strip()
    amount = payload.get("amount")
    is_personal = payload.get("is_personal", False)
    if (t_type not in ("income", "expense") or not category or len(category) > 120
            or len(comment) > 500 or isinstance(amount, bool)
            or not isinstance(amount, (int, float)) or not math.isfinite(amount) or amount < 0.01
            or not isinstance(is_personal, bool)):
        return JSONResponse({"error": "invalid_payload"}, status_code=400, headers=headers)

    family = db.query(models.Family).filter(models.Family.id == user.family_id).first()
    if not family:
        return JSONResponse({"error": "family_required"}, status_code=403, headers=headers)

    # Serialize shared-ledger writes before reading the active period. A period
    # close may otherwise win the lock after this request has read a stale label,
    # causing an offline entry to be attached to the wrong budget period.
    if not is_personal:
        _lock_family_budget(db, user.family_id)
        db.refresh(family)
    period_label = family.current_period or get_current_period_label(family.budget_close_day or 9)
    existing = db.query(models.BudgetOperation).filter_by(
        family_id=user.family_id, operation_key=operation_key,
    ).first()
    if existing:
        if existing.user_id == user.id and existing.operation_type == "offline_transaction_add":
            return JSONResponse({"status": "already_applied", "operation_key": operation_key}, headers=headers)
        return JSONResponse({"error": "operation_key_conflict"}, status_code=409, headers=headers)

    # A queued expense belongs to the period visible when it was entered offline.
    # Never silently move it into a newer period after the family closes the budget.
    expected_period_label = payload.get("expected_period_label")
    if not isinstance(expected_period_label, str) or not expected_period_label or len(expected_period_label) > 120:
        return JSONResponse({"error": "invalid_period_label"}, status_code=400, headers=headers)
    if expected_period_label != period_label:
        return JSONResponse({
            "error": "budget_period_changed",
            "expected_period_label": expected_period_label,
            "current_period_label": period_label,
        }, status_code=409, headers=headers)

    category_exists = db.query(models.Category).filter(
        models.Category.family_id == user.family_id,
        models.Category.t_type == t_type,
        models.Category.name == category,
    ).first()
    if not category_exists:
        return JSONResponse({"error": "category_not_found"}, status_code=422, headers=headers)

    if not _claim_budget_operation(db, user.family_id, user.id, operation_key, "offline_transaction_add"):
        existing = db.query(models.BudgetOperation).filter_by(
            family_id=user.family_id, operation_key=operation_key,
        ).first()
        if existing and existing.user_id == user.id and existing.operation_type == "offline_transaction_add":
            return JSONResponse({"status": "already_applied", "operation_key": operation_key}, headers=headers)
        return JSONResponse({"error": "operation_key_conflict"}, status_code=409, headers=headers)

    if t_type == "income" and not is_personal:
        _invalidate_budget_income_confirmation(db, user.family_id, user.id, period_label)
    transaction = models.Transaction(
        family_id=user.family_id, user_id=user.id, author_name=user.display_name,
        type=t_type, category=category, amount=round(float(amount), 2), comment=comment,
        is_personal=is_personal, is_salary_contribution=(t_type == "income" and not is_personal),
        period_label=period_label, is_archived=False, created_at=realtime.now_msk(),
    )
    db.add(transaction)
    db.commit()
    if not is_personal:
        await realtime.manager.broadcast_to_family(user.family_id, {
            "type": "budget_updated", "author": user.display_name,
            "amount": float(transaction.amount), "t_type": transaction.type,
        })
    return JSONResponse({
        "status": "applied", "operation_key": operation_key,
        "transaction": {
            "id": transaction.id, "type": transaction.type, "category": transaction.category,
            "amount": float(transaction.amount), "comment": transaction.comment or "",
            "is_personal": bool(transaction.is_personal),
        },
    }, headers=headers)


@app.post("/api/offline/task-state")
async def apply_offline_task_state(request: Request, db: Session = Depends(database.get_db)):
    """Apply a desired task state once, using a client-generated UUID receipt."""
    user = get_current_user(request, db)
    headers = {"Cache-Control": "no-store, private", "Pragma": "no-cache"}
    if not user:
        return JSONResponse({"error": "authentication_required"}, status_code=401, headers=headers)
    if not user.family_id:
        return JSONResponse({"error": "family_required"}, status_code=403, headers=headers)
    try:
        payload = await request.json()
    except Exception:
        return JSONResponse({"error": "invalid_json"}, status_code=400, headers=headers)
    if not isinstance(payload, dict):
        return JSONResponse({"error": "invalid_payload"}, status_code=400, headers=headers)
    action_id = str(payload.get("action_id", "")).strip()
    task_id = payload.get("task_item_id")
    desired = payload.get("is_done") if isinstance(payload, dict) else None
    if not re.fullmatch(r"[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[1-8][0-9a-fA-F]{3}-[89abAB][0-9a-fA-F]{3}-[0-9a-fA-F]{12}", action_id):
        return JSONResponse({"error": "invalid_action_id"}, status_code=400, headers=headers)
    if isinstance(task_id, bool) or not isinstance(task_id, int) or task_id <= 0 or not isinstance(desired, bool):
        return JSONResponse({"error": "invalid_payload"}, status_code=400, headers=headers)
    base_is_done = payload.get("base_is_done")
    if base_is_done is not None and not isinstance(base_is_done, bool):
        return JSONResponse({"error": "invalid_payload"}, status_code=400, headers=headers)
    has_base_revision = "base_updated_at" in payload
    base_updated_at = payload.get("base_updated_at")
    if has_base_revision and base_updated_at is not None and (
        not isinstance(base_updated_at, str) or len(base_updated_at) > 80
    ):
        return JSONResponse({"error": "invalid_payload"}, status_code=400, headers=headers)
    expected_user_id = payload.get("expected_user_id")
    expected_family_id = payload.get("expected_family_id")
    if (isinstance(expected_user_id, bool) or not isinstance(expected_user_id, int)
            or isinstance(expected_family_id, bool) or not isinstance(expected_family_id, int)
            or expected_user_id != user.id or expected_family_id != user.family_id):
        return JSONResponse({"error": "identity_mismatch"}, status_code=409, headers=headers)
    existing = db.query(models.OfflineTaskOperation).filter_by(action_id=action_id).first()
    if existing:
        if existing.user_id != user.id or existing.family_id != user.family_id or existing.task_item_id != task_id or existing.desired_is_done != desired:
            return JSONResponse({"error": "action_id_conflict"}, status_code=409, headers=headers)
        return JSONResponse({"status": "already_applied", "action_id": action_id}, headers=headers)
    item = db.query(models.TaskItem).filter(
        models.TaskItem.id == task_id,
        models.TaskItem.family_id == user.family_id,
        models.TaskItem.is_archived == False,
    ).first()
    if not item or not can_access_task_item(item, user, db):
        return JSONResponse({"error": "task_not_found_or_forbidden"}, status_code=404, headers=headers)
    # Compare the task revision, not just its boolean state: another member may
    # have changed the task and changed it back while this device was offline.
    # Older queued actions without a revision remain supported.
    current_revision = item.updated_at.isoformat() if item.updated_at else None
    if has_base_revision and base_updated_at != current_revision:
        return JSONResponse({
            "error": "task_state_conflict",
            "current_is_done": bool(item.is_done),
            "current_updated_at": current_revision,
        }, status_code=409, headers=headers)
    now_dt = realtime.now_msk()
    item.is_done = desired
    item.updated_at = now_dt
    item.completed_at = now_dt if desired else None
    item.completed_by = user.display_name if desired else None
    db.add(models.OfflineTaskOperation(
        action_id=action_id, user_id=user.id, family_id=user.family_id,
        task_item_id=item.id, desired_is_done=desired, applied_at=now_dt,
    ))
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        existing = db.query(models.OfflineTaskOperation).filter_by(action_id=action_id).first()
        if existing and existing.user_id == user.id and existing.family_id == user.family_id and existing.task_item_id == task_id and existing.desired_is_done == desired:
            return JSONResponse({"status": "already_applied", "action_id": action_id}, headers=headers)
        return JSONResponse({"error": "action_id_conflict"}, status_code=409, headers=headers)
    return JSONResponse({"status": "applied", "action_id": action_id, "task_item_id": item.id, "is_done": bool(item.is_done)}, headers=headers)


@app.post("/taskitem/toggle/{item_id}")
def toggle_task_item(item_id: int, request: Request, return_tab: str = Form("tasks"), db: Session = Depends(database.get_db)):
    user = get_current_user(request, db)
    if not user:
        return RedirectResponse(url="/", status_code=303)
    item = db.query(models.TaskItem).filter(models.TaskItem.id == item_id, models.TaskItem.family_id == user.family_id).first()
    if user and item and can_access_task_item(item, user, db):
        if not item.is_done:
            item.is_done = True
            item.completed_at = realtime.now_msk()
            item.completed_by = user.display_name
        else:
            item.is_done = False
            item.completed_at = None
            item.completed_by = None
        db.commit()
    target_tab = return_tab if return_tab in {"today", "tasks"} else "tasks"
    return RedirectResponse(url=f"/?tab={target_tab}", status_code=303)

@app.post("/bday/add")
def add_bday(request: Request, person_name: str = Form(...), birth_date: str = Form(...), gift_ideas: str = Form(""), is_shared: str = Form(None), db: Session = Depends(database.get_db)):
    user = get_current_user(request, db)
    if not user or not user.show_bdays:
        return RedirectResponse(url="/?tab=settings&err=module_access_disabled", status_code=303)
    if user and person_name.strip():
        try:
            datetime.strptime(birth_date, "%Y-%m-%d")
        except (TypeError, ValueError):
            return RedirectResponse(url="/?tab=tasks", status_code=303)
        db.add(models.Birthday(family_id=user.family_id, owner_id=user.id, person_name=person_name.strip(), birth_date=birth_date, gift_ideas=gift_ideas, is_shared=(is_shared == "on")))
        db.commit()
    return RedirectResponse(url="/?tab=tasks", status_code=303)

@app.post("/bday/edit/{bday_id}")
def edit_bday(bday_id: int, request: Request, person_name: str = Form(...), birth_date: str = Form(...), gift_ideas: str = Form(""), is_shared: str = Form(None), db: Session = Depends(database.get_db)):
    user = get_current_user(request, db)
    if not user or not user.show_bdays:
        return RedirectResponse(url="/?tab=settings&err=module_access_disabled", status_code=303)
    if not user:
        return RedirectResponse(url="/", status_code=303)
    b = db.query(models.Birthday).filter(models.Birthday.id == bday_id, models.Birthday.family_id == user.family_id).first()
    if b and can_user_see(b, user.id) and person_name.strip():
        try:
            datetime.strptime(birth_date, "%Y-%m-%d")
        except (TypeError, ValueError):
            return RedirectResponse(url="/?tab=tasks", status_code=303)
        b.person_name = person_name.strip()
        b.birth_date = birth_date
        b.gift_ideas = gift_ideas
        b.is_shared = (is_shared == "on")
        db.commit()
    return RedirectResponse(url="/?tab=tasks", status_code=303)

@app.post("/bday/delete/{bday_id}")
def delete_bday(bday_id: int, request: Request, db: Session = Depends(database.get_db)):
    user = get_current_user(request, db)
    if not user or not user.show_bdays:
        return RedirectResponse(url="/?tab=settings&err=module_access_disabled", status_code=303)
    if not user:
        return RedirectResponse(url="/", status_code=303)
    b = db.query(models.Birthday).filter(models.Birthday.id == bday_id, models.Birthday.family_id == user.family_id).first()
    if b and can_user_see(b, user.id):
        db.delete(b)
        db.commit()
    return RedirectResponse(url="/?tab=tasks", status_code=303)

@app.post("/bday/update_gifts/{bday_id}")
def update_bday_gifts(bday_id: int, request: Request, gift_ideas: str = Form(""), db: Session = Depends(database.get_db)):
    user = get_current_user(request, db)
    if not user or not user.show_bdays:
        return RedirectResponse(url="/?tab=settings&err=module_access_disabled", status_code=303)
    if not user:
        return RedirectResponse(url="/", status_code=303)
    b = db.query(models.Birthday).filter(models.Birthday.id == bday_id, models.Birthday.family_id == user.family_id).first()
    if b and can_user_see(b, user.id):
        b.gift_ideas = gift_ideas
        db.commit()
    return RedirectResponse(url="/?tab=tasks", status_code=303)

def shift_reminder_date(dt_str: str, interval: str, custom_date: str = "", anchor_day: int | None = None) -> str:
    if interval == "custom" and custom_date:
        try:
            datetime.strptime(custom_date, "%Y-%m-%dT%H:%M")
            return custom_date
        except (TypeError, ValueError):
            return ""
    try:
        dt = datetime.strptime(dt_str, "%Y-%m-%dT%H:%M")
    except (TypeError, ValueError):
        return ""
    if interval == "daily":
        dt += timedelta(days=1)
    elif interval == "weekly":
        dt += timedelta(weeks=1)
    elif interval in {"monthly", "3months", "6months"}:
        months = {"monthly": 1, "3months": 3, "6months": 6}[interval]
        month_index = dt.year * 12 + (dt.month - 1) + months
        year, month_zero = divmod(month_index, 12)
        month = month_zero + 1
        day = min(anchor_day or dt.day, calendar.monthrange(year, month)[1])
        dt = dt.replace(year=year, month=month, day=day)
    elif interval == "yearly":
        year = dt.year + 1
        day = min(anchor_day or dt.day, calendar.monthrange(year, dt.month)[1])
        dt = dt.replace(year=year, day=day)
    else:
        return ""
    return dt.strftime("%Y-%m-%dT%H:%M")

@app.post("/cal/add")
def add_calendar_reminder(request: Request, title: str = Form(...), remind_at: str = Form(...), repeat_interval: str = Form("once"), custom_next_date: str = Form(""), is_shared: str = Form(None), allowed_ids: list[str] = Form([]), db: Session = Depends(database.get_db)):
    user = get_current_user(request, db)
    if not user or not user.show_tasks:
        return RedirectResponse(url="/?tab=settings&err=module_access_disabled", status_code=303)
    allowed_intervals = {"once", "daily", "weekly", "monthly", "3months", "6months", "yearly", "custom"}
    valid_reminder = bool(title.strip()) and repeat_interval in allowed_intervals
    try:
        datetime.strptime(remind_at, "%Y-%m-%dT%H:%M")
        if repeat_interval == "custom":
            datetime.strptime(custom_next_date, "%Y-%m-%dT%H:%M")
    except (TypeError, ValueError):
        valid_reminder = False
    if user and valid_reminder:
        family_user_ids = {
            str(uid) for (uid,) in db.query(models.User.id).filter(
                models.User.family_id == user.family_id
            ).all()
        }
        safe_allowed_ids = [uid for uid in allowed_ids if uid in family_user_ids]
        db.add(models.CalendarReminder(family_id=user.family_id, owner_id=user.id, title=title.strip(), remind_at=remind_at, repeat_interval=repeat_interval, custom_next_date=custom_next_date, repeat_anchor_day=datetime.strptime(remind_at, "%Y-%m-%dT%H:%M").day, is_shared=(is_shared == "on"), allowed_users=",".join(safe_allowed_ids)))
        db.commit()
    return RedirectResponse(url="/?tab=tasks", status_code=303)

@app.post("/cal/edit/{rem_id}")
def edit_calendar_reminder(rem_id: int, request: Request, title: str = Form(...), remind_at: str = Form(...), repeat_interval: str = Form("once"), custom_next_date: str = Form(""), is_shared: str = Form(None), allowed_ids: list[str] = Form([]), db: Session = Depends(database.get_db)):
    user = get_current_user(request, db)
    if not user or not user.show_tasks:
        return RedirectResponse(url="/?tab=settings&err=module_access_disabled", status_code=303)
    rem = db.query(models.CalendarReminder).filter(models.CalendarReminder.id == rem_id, models.CalendarReminder.family_id == user.family_id).first()
    if rem and can_user_see(rem, user.id) and title.strip():
        allowed_intervals = {"once", "daily", "weekly", "monthly", "3months", "6months", "yearly", "custom"}
        if repeat_interval not in allowed_intervals:
            return RedirectResponse(url="/?tab=tasks", status_code=303)
        try:
            datetime.strptime(remind_at, "%Y-%m-%dT%H:%M")
            if repeat_interval == "custom":
                datetime.strptime(custom_next_date, "%Y-%m-%dT%H:%M")
        except (TypeError, ValueError):
            return RedirectResponse(url="/?tab=tasks", status_code=303)
        rem.title = title.strip()
        rem.remind_at = remind_at
        rem.repeat_interval = repeat_interval
        rem.custom_next_date = custom_next_date
        rem.repeat_anchor_day = datetime.strptime(remind_at, "%Y-%m-%dT%H:%M").day
        rem.is_shared = (is_shared == "on")
        family_user_ids = {
            str(uid) for (uid,) in db.query(models.User.id).filter(
                models.User.family_id == user.family_id
            ).all()
        }
        rem.allowed_users = ",".join(uid for uid in allowed_ids if uid in family_user_ids)
        db.commit()
    return RedirectResponse(url="/?tab=tasks", status_code=303)

@app.post("/cal/delete/{rem_id}")
def delete_calendar_reminder(rem_id: int, request: Request, db: Session = Depends(database.get_db)):
    user = get_current_user(request, db)
    if not user or not user.show_tasks:
        return RedirectResponse(url="/?tab=settings&err=module_access_disabled", status_code=303)
    rem = db.query(models.CalendarReminder).filter(models.CalendarReminder.id == rem_id, models.CalendarReminder.family_id == user.family_id).first()
    if rem and can_user_see(rem, user.id):
        db.delete(rem)
        db.commit()
    return RedirectResponse(url="/?tab=tasks", status_code=303)

@app.post("/cal/done/{rem_id}")
def done_calendar_reminder(rem_id: int, request: Request, db: Session = Depends(database.get_db)):
    user = get_current_user(request, db)
    if not user or not user.show_tasks:
        return RedirectResponse(url="/?tab=settings&err=module_access_disabled", status_code=303)
    rem = db.query(models.CalendarReminder).filter(models.CalendarReminder.id == rem_id, models.CalendarReminder.family_id == user.family_id).first()
    if rem and can_user_see(rem, user.id):
        if rem.repeat_interval == "once":
            db.delete(rem)
        else:
            if rem.repeat_anchor_day is None:
                try:
                    rem.repeat_anchor_day = datetime.strptime(rem.remind_at, "%Y-%m-%dT%H:%M").day
                except (TypeError, ValueError):
                    rem.repeat_anchor_day = None
            next_dt = shift_reminder_date(rem.remind_at, rem.repeat_interval, rem.custom_next_date or "", rem.repeat_anchor_day)
            if next_dt:
                rem.remind_at = next_dt
                if rem.repeat_interval == "custom":
                    rem.repeat_interval = "once"
            else:
                db.delete(rem)
        db.commit()
    return RedirectResponse(url="/?tab=tasks", status_code=303)

# --- МЕССЕНДЖЕР (ЧАТЫ, REAL-TIME СООБЩЕНИЯ, РЕДАКТИРОВАНИЕ, ГОЛОСОВЫЕ) ---
@app.post("/chat/room/create")
def create_chat_room(request: Request, chat_type: str = Form("direct"), target_user_id: int = Form(0), group_title: str = Form(""), db: Session = Depends(database.get_db)):
    user = get_current_user(request, db)
    if not user or not user.show_chat:
        return RedirectResponse(url="/?tab=settings&err=module_access_disabled", status_code=303)
    if not user:
        return RedirectResponse(url="/", status_code=303)
    if chat_type == "direct" and target_user_id > 0:
        target_user = db.query(models.User).filter(
            models.User.id == target_user_id,
            models.User.family_id == user.family_id
        ).first()
        if not target_user or target_user.id == user.id:
            return RedirectResponse(url="/?tab=chat", status_code=303)
        pair_str = ",".join(str(x) for x in sorted([user.id, target_user.id]))
        existing = db.query(models.ChatRoom).filter(models.ChatRoom.family_id == user.family_id, models.ChatRoom.chat_type == "direct", models.ChatRoom.member_ids == pair_str).first()
        if existing:
            return RedirectResponse(url=f"/?tab=chat&room_id={existing.id}", status_code=303)
        rm = models.ChatRoom(family_id=user.family_id, title="Личный чат", chat_type="direct", member_ids=pair_str, updated_at=realtime.now_msk())
        db.add(rm)
        db.commit()
        db.refresh(rm)
        return RedirectResponse(url=f"/?tab=chat&room_id={rm.id}", status_code=303)
    elif group_title.strip():
        rm = models.ChatRoom(family_id=user.family_id, title=group_title.strip(), chat_type="group", updated_at=realtime.now_msk())
        db.add(rm)
        db.commit()
        db.refresh(rm)
        return RedirectResponse(url=f"/?tab=chat&room_id={rm.id}", status_code=303)
    return RedirectResponse(url="/?tab=chat", status_code=303)

@app.post("/chat/room/delete/{room_id}")
def delete_chat_room(room_id: int, request: Request, db: Session = Depends(database.get_db)):
    user = get_current_user(request, db)
    if not user or not user.show_chat:
        return RedirectResponse(url="/?tab=settings&err=module_access_disabled", status_code=303)
    if not user:
        return RedirectResponse(url="/", status_code=303)
    rm = db.query(models.ChatRoom).filter(models.ChatRoom.id == room_id, models.ChatRoom.family_id == user.family_id).first()
    if rm and rm.chat_type != "assistant":
        if rm.chat_type in ("direct", "group") and rm.member_ids:
            member_ids = {int(x) for x in rm.member_ids.split(",") if x.strip().isdigit()}
            if user.id not in member_ids:
                return RedirectResponse(url="/?tab=chat", status_code=303)
        db.query(models.ChatMessage).filter(models.ChatMessage.room_id == room_id).delete()
        db.delete(rm)
        db.commit()
    return RedirectResponse(url="/?tab=chat", status_code=303)
@app.post("/api/chat/send")
async def api_send_chat_message(request: Request, room_id: int = Form(...), text: str = Form(...), db: Session = Depends(database.get_db)):
    user = get_current_user(request, db)
    if not user or not user.show_chat:
        return {"status": "error", "message": "Чат отключён для этого пользователя"}
    if not text.strip() or len(text) > 10000:
        return {"status": "error", "message": "Сообщение пустое или слишком длинное"}
    rm = db.query(models.ChatRoom).filter(
        models.ChatRoom.id == room_id,
        models.ChatRoom.family_id == user.family_id
    ).first()
    if not rm or (rm.chat_type == "assistant" and rm.owner_id != user.id):
        return {"status": "error", "message": "Нет доступа к этой комнате"}
    if rm.chat_type == "direct" or (rm.chat_type == "group" and rm.member_ids):
        member_ids = {int(x) for x in (rm.member_ids or "").split(",") if x.strip().isdigit()}
        if user.id not in member_ids:
            return {"status": "error", "message": "Нет доступа к этой комнате"}
    now_dt = realtime.now_msk()
    msg = models.ChatMessage(
        room_id=room_id, family_id=user.family_id, sender_id=user.id,
        sender_name=user.display_name, text=text.strip(), status="delivered", created_at=now_dt
    )
    db.add(msg)
    rm.updated_at = now_dt
    db.commit()
    db.refresh(msg)
    payload = {
        "type": "new_message", "id": msg.id, "room_id": room_id,
        "sender_id": user.id, "sender": user.display_name,
        "text": msg.text, "time": now_dt.strftime("%H:%M"),
        "status": "delivered", "preview": msg.text[:40]
    }
    if rm and rm.chat_type == "assistant":
        ai_reply = await health_ai.ask_gigachat(text.strip())
        ai_dt = realtime.now_msk()
        ai_msg = models.ChatMessage(
            room_id=room_id, family_id=user.family_id, sender_id=user.id,
            sender_name="Помощник", text=ai_reply, status="read", read_at=ai_dt, created_at=ai_dt
        )
        db.add(ai_msg)
        rm.updated_at = ai_dt
        db.commit()
        db.refresh(ai_msg)
        return {"status": "ok", "message": payload, "ai_message": {
            "id": ai_msg.id, "sender_id": 0, "sender": "Помощник", "text": ai_msg.text, "time": ai_dt.strftime("%H:%M")
        }}
    recipient_ids = chat_room_recipient_ids(rm, user, db)
    await realtime.manager.broadcast_to_users(user.family_id, recipient_ids, payload)
    if rm.chat_type == "group" and not rm.member_ids:
        push_targets = [uid for uid in recipient_ids if uid != user.id]
        if push_targets:
            _send_push_to_users_safely(
                push_targets, f"💬 {user.display_name}", msg.text[:90],
                f"/?tab=chat&room_id={room_id}", db, category="chat"
            )
    return {"status": "ok", "message": payload}

@app.post("/api/chat/edit/{msg_id}")
async def api_edit_chat_message(msg_id: int, request: Request, text: str = Form(...), db: Session = Depends(database.get_db)):
    user = get_current_user(request, db)
    if not user:
        return RedirectResponse(url="/", status_code=303)
    if not user.show_chat:
        return {"status": "error", "message": "Чат отключён для этого пользователя"}
    msg = db.query(models.ChatMessage).filter(models.ChatMessage.id == msg_id, models.ChatMessage.sender_id == user.id, models.ChatMessage.family_id == user.family_id).first()
    if msg and text.strip() and len(text) <= 10000:
        room_check = db.query(models.ChatRoom).filter(models.ChatRoom.id == msg.room_id, models.ChatRoom.family_id == user.family_id).first()
        if not room_check or (room_check.chat_type == "assistant" and room_check.owner_id != user.id):
            return {"status": "error"}
        if room_check.chat_type == "direct" or (room_check.chat_type == "group" and room_check.member_ids):
            room_members = {int(x) for x in room_check.member_ids.split(",") if x.strip().isdigit()}
            if user.id not in room_members:
                return {"status": "error"}
        msg.text = text.strip()
        msg.edited_at = realtime.now_msk()
        db.commit()
        room = db.query(models.ChatRoom).filter(
            models.ChatRoom.id == msg.room_id,
            models.ChatRoom.family_id == user.family_id
        ).first()
        payload = {"type": "edit_message", "id": msg.id, "room_id": msg.room_id, "text": msg.text}
        if room:
            recipient_ids = chat_room_recipient_ids(room, user, db)
            await realtime.manager.broadcast_to_users(user.family_id, recipient_ids, payload)
        return {"status": "ok"}
    return {"status": "error"}

@app.post("/api/chat/delete/{msg_id}")
async def api_delete_chat_message(msg_id: int, request: Request, scope: str = Form("all"), db: Session = Depends(database.get_db)):
    user = get_current_user(request, db)
    if not user:
        return RedirectResponse(url="/", status_code=303)
    if not user.show_chat:
        return {"status": "error", "message": "Чат отключён для этого пользователя"}
    msg = db.query(models.ChatMessage).filter(models.ChatMessage.id == msg_id, models.ChatMessage.family_id == user.family_id).first()
    if msg:
        room_check = db.query(models.ChatRoom).filter(models.ChatRoom.id == msg.room_id, models.ChatRoom.family_id == user.family_id).first()
        if not room_check or (room_check.chat_type == "assistant" and room_check.owner_id != user.id):
            return {"status": "error"}
        if room_check.chat_type == "direct" or (room_check.chat_type == "group" and room_check.member_ids):
            room_members = {int(x) for x in room_check.member_ids.split(",") if x.strip().isdigit()}
            if user.id not in room_members:
                return {"status": "error"}
        if scope == "all" and msg.sender_id == user.id:
            msg.deleted_at = realtime.now_msk()
        else:
            msg.deleted_for_user_id = user.id
        db.commit()
        room = db.query(models.ChatRoom).filter(
            models.ChatRoom.id == msg.room_id,
            models.ChatRoom.family_id == user.family_id
        ).first()
        payload = {"type": "delete_message", "id": msg.id, "room_id": msg.room_id, "scope": scope, "user_id": user.id}
        if room:
            recipient_ids = chat_room_recipient_ids(room, user, db)
            await realtime.manager.broadcast_to_users(user.family_id, recipient_ids, payload)
        return {"status": "ok"}
    return {"status": "error"}
@app.get("/media/voice/{filename}")
def get_private_voice(filename: str, request: Request, db: Session = Depends(database.get_db)):
    user = get_current_user(request, db)
    if not user or not user.show_chat or not re.fullmatch(r"voice_\d+_[a-f0-9]{12}\.(webm|mp4)", filename):
        return Response(status_code=404)
    if not filename.startswith(f"voice_{user.family_id}_"):
        return Response(status_code=404)
    audio_url = f"/media/voice/{filename}"
    msg = db.query(models.ChatMessage).filter(
        models.ChatMessage.family_id == user.family_id,
        models.ChatMessage.audio_path.in_([audio_url, f"/static/voice/{filename}"])
    ).first()
    if not msg:
        return Response(status_code=404)
    room = db.query(models.ChatRoom).filter(
        models.ChatRoom.id == msg.room_id,
        models.ChatRoom.family_id == user.family_id
    ).first()
    if not room or (room.chat_type == "assistant" and room.owner_id != user.id):
        return Response(status_code=404)
    if room.chat_type == "direct" or (room.chat_type == "group" and room.member_ids):
        members = {int(x) for x in room.member_ids.split(",") if x.strip().isdigit()}
        if user.id not in members:
            return Response(status_code=404)
    path = os.path.join(VOICE_UPLOAD_DIR, filename)
    if not os.path.isfile(path):
        legacy_path = os.path.join("static", "voice", filename)
        path = legacy_path if os.path.isfile(legacy_path) else path
    if not os.path.isfile(path):
        return Response(status_code=404)
    return FileResponse(path, media_type="audio/webm" if filename.endswith(".webm") else "audio/mp4")


@app.post("/api/chat/voice")
async def api_send_chat_voice(request: Request, room_id: int = Form(...), duration: int = Form(0), waveform: str = Form("[]"), audio: UploadFile = File(...), db: Session = Depends(database.get_db)):
    user = get_current_user(request, db)
    if user and user.show_chat and audio and 0 <= duration <= 600 and len(waveform) <= 5000:
        rm = db.query(models.ChatRoom).filter(
            models.ChatRoom.id == room_id,
            models.ChatRoom.family_id == user.family_id
        ).first()
        if not rm or (rm.chat_type == "assistant" and rm.owner_id != user.id):
            return {"status": "error", "message": "Нет доступа к этой комнате"}
        if rm.chat_type == "direct" or (rm.chat_type == "group" and rm.member_ids):
            member_ids = {int(x) for x in (rm.member_ids or "").split(",") if x.strip().isdigit()}
            if user.id not in member_ids:
                return {"status": "error", "message": "Нет доступа к этой комнате"}
        content_type = (audio.content_type or "").lower()
        if not (content_type.startswith("audio/webm") or content_type.startswith("audio/mp4") or content_type.startswith("audio/m4a")):
            return {"status": "error", "message": "Поддерживаются голосовые файлы WebM или MP4"}
        ext = "webm" if content_type.startswith("audio/webm") else "mp4"
        fname = f"voice_{user.family_id}_{secrets.token_hex(6)}.{ext}"
        fpath = os.path.join(VOICE_UPLOAD_DIR, fname)
        content = await audio.read(15 * 1024 * 1024 + 1)
        if not content or len(content) > 15 * 1024 * 1024:
            return {"status": "error", "message": "Голосовое сообщение должно быть не больше 15 МБ"}
        with open(fpath, "wb") as f:
            f.write(content)
        now_dt = realtime.now_msk()
        msg = models.ChatMessage(
            room_id=room_id, family_id=user.family_id, sender_id=user.id,
            sender_name=user.display_name, text="🎤 Голосовое сообщение",
            audio_path=f"/media/voice/{fname}", voice_duration=duration,
            voice_waveform=waveform, status="delivered", created_at=now_dt
        )
        db.add(msg)
        rm.updated_at = now_dt
        db.commit()
        db.refresh(msg)
        payload = {
            "type": "new_message", "id": msg.id, "room_id": room_id,
            "sender_id": user.id, "sender": user.display_name,
            "audio_path": msg.audio_path, "duration": duration,
            "waveform": waveform, "time": now_dt.strftime("%H:%M"),
            "status": "delivered", "preview": "🎤 Голосовое сообщение"
        }
        recipient_ids = chat_room_recipient_ids(rm, user, db)
        await realtime.manager.broadcast_to_users(user.family_id, recipient_ids, payload)
        if rm.chat_type == "group" and not rm.member_ids:
            # One notification per voice message; avoid duplicate generic + voice pushes.
            push_targets = [uid for uid in recipient_ids if uid != user.id]
            if push_targets:
                _send_push_to_users_safely(
                    push_targets, f"🎤 {user.display_name}",
                    f"Голосовое сообщение ({duration} сек.)",
                    f"/?tab=chat&room_id={room_id}", db, category="chat"
                )
        return {"status": "ok", "message": payload}
    return {"status": "error"}

def _get_family_car(db: Session, family_id: int, car_id: int = 0):
    """Return only a vehicle owned by this family; never fall back from an invalid explicit ID."""
    query = db.query(models.CarProfile).filter(
        models.CarProfile.family_id == family_id
    )
    if car_id and car_id > 0:
        return query.filter(models.CarProfile.id == car_id).first()
    return query.order_by(models.CarProfile.id.asc()).first()


@app.post("/car/add")
def add_car_profile(
    request: Request,
    car_name: str = Form(...),
    current_mileage: int = Form(0),
    db: Session = Depends(database.get_db),
):
    user = get_current_user(request, db)
    if not user or not user.show_auto:
        return RedirectResponse(url="/?tab=settings&err=module_access_disabled", status_code=303)
    name = car_name.strip()
    if not name or len(name) > 60 or current_mileage < 0:
        return RedirectResponse(url="/?tab=auto&car_error=invalid_vehicle", status_code=303)
    car = models.CarProfile(
        family_id=user.family_id,
        car_name=name,
        current_mileage=current_mileage,
        last_oil_mileage=0,
        last_mileage_check=realtime.now_msk(),
    )
    db.add(car)
    db.commit()
    db.refresh(car)
    return RedirectResponse(url=f"/?tab=auto&car_id={car.id}", status_code=303)


# --- МОДУЛЬ 3: АВТО И ЕЖЕНЕДЕЛЬНЫЙ ПРОБЕГ ---
@app.post("/car/settings")
def update_car_settings(request: Request, car_name: str = Form(...), current_mileage: int = Form(...), last_oil_mileage: int = Form(...), oil_interval: int = Form(7500), work_days: int = Form(15), work_dist_roundtrip: float = Form(75.0), weekend_days: int = Form(15), weekend_dist_per_day: float = Form(20.0), avg_consumption: float = Form(10.5), planned_fuel_price: float = Form(75.0), buffer_percent: float = Form(10.0), car_id: int = Form(0), car_type: str = Form("sedan"), car_color: str = Form("#64748b"), db: Session = Depends(database.get_db)):
    user = get_current_user(request, db)
    if not user or not user.show_auto:
        return RedirectResponse(url="/?tab=settings&err=module_access_disabled", status_code=303)
    if not user:
        return RedirectResponse(url="/", status_code=303)
    car = _get_family_car(db, user.family_id, car_id)
    if car and current_mileage < car.current_mileage:
        return RedirectResponse(
            url=f"/?tab=auto&car_id={car.id}&mileage_error=lower_than_current", status_code=303
        )
    numeric_values = (work_dist_roundtrip, weekend_dist_per_day, avg_consumption, planned_fuel_price, buffer_percent)
    allowed_car_types = {"sedan", "hatchback", "suv", "wagon", "minivan", "pickup"}
    allowed_car_colors = {"#64748b", "#2563eb", "#16a34a", "#dc2626", "#9333ea", "#d97706", "#0f172a", "#e5e7eb"}
    valid_settings = (
        all(math.isfinite(value) for value in numeric_values)
        and bool(car_name.strip())
        and car_type in allowed_car_types
        and car_color in allowed_car_colors
        and current_mileage >= 0
        and 0 <= last_oil_mileage <= current_mileage
        and 1000 <= oil_interval <= 30000
        and 0 <= work_days <= 31
        and 0 <= weekend_days <= 31
        and 0 <= work_dist_roundtrip <= 5000
        and 0 <= weekend_dist_per_day <= 5000
        and 1 <= avg_consumption <= 100
        and 0 < planned_fuel_price <= 10000
        and 0 <= buffer_percent <= 100
    )
    if user and car and valid_settings:
        car.car_name = car_name.strip()
        car.car_type = car_type
        car.car_color = car_color
        car.current_mileage = current_mileage
        car.last_oil_mileage = last_oil_mileage
        car.oil_interval = oil_interval
        car.work_days = work_days
        car.work_dist_roundtrip = work_dist_roundtrip
        car.weekend_days = weekend_days
        car.weekend_dist_per_day = weekend_dist_per_day
        car.avg_consumption = avg_consumption
        car.planned_fuel_price = planned_fuel_price
        car.buffer_percent = buffer_percent
        car.last_mileage_check = realtime.now_msk()
        total_km = (work_days * work_dist_roundtrip) + (weekend_days * weekend_dist_per_day)
        liters_needed = (total_km / 100.0) * avg_consumption
        car.fuel_budget_month = round((liters_needed * planned_fuel_price) * (1 + buffer_percent / 100.0), 2)
        db.commit()
    return RedirectResponse(url=f"/?tab=auto&car_id={car.id}" if car else "/?tab=auto", status_code=303)

@app.post("/car/mileage")
def update_car_mileage(request: Request, new_mileage: int = Form(...), car_id: int = Form(0), db: Session = Depends(database.get_db)):
    user = get_current_user(request, db)
    if not user or not user.show_auto:
        return RedirectResponse(url="/?tab=settings&err=module_access_disabled", status_code=303)
    if not user:
        return RedirectResponse(url="/", status_code=303)
    car = _get_family_car(db, user.family_id, car_id)
    if user and car:
        if new_mileage <= 0 or new_mileage < car.current_mileage:
            return RedirectResponse(
                url=f"/?tab=auto&car_id={car.id}&mileage_error=lower_than_current", status_code=303
            )
        if new_mileage > 10_000_000:
            return RedirectResponse(
                url=f"/?tab=auto&car_id={car.id}&mileage_error=invalid_value", status_code=303
            )
        car.current_mileage = new_mileage
        car.last_mileage_check = realtime.now_msk()
        db.add(models.CarLog(
            family_id=user.family_id, car_id=car.id, log_type="mileage",
            title=f"Еженедельный пробег: {new_mileage} км",
            mileage_at=new_mileage, created_at=realtime.now_msk(),
        ))
        db.commit()
    return RedirectResponse(url=f"/?tab=auto&car_id={car.id}" if car else "/?tab=auto", status_code=303)

@app.post("/car/fuel")
def add_car_fuel(
    request: Request,
    price_per_liter: float = Form(...),
    amount: float = Form(...),
    new_mileage: int = Form(0),
    operation_key: str = Form(""),
    car_id: int = Form(0),
    db: Session = Depends(database.get_db),
):
    user = get_current_user(request, db)
    if not user or not user.show_auto:
        return RedirectResponse(url="/?tab=settings&err=module_access_disabled", status_code=303)
    if not user:
        return RedirectResponse(url="/", status_code=303)
    _lock_family_budget(db, user.family_id)
    car = _get_family_car(db, user.family_id, car_id)
    if (
        car
        and math.isfinite(amount)
        and math.isfinite(price_per_liter)
        and amount > 0
        and price_per_liter > 0
        and new_mileage >= 0
    ):
        if amount > car.maintenance_fund + 0.005:
            return RedirectResponse(
                url=f"/?tab=auto&car_id={car.id}&fuel_error=insufficient_auto_fund",
                status_code=303,
            )
        if not _claim_budget_operation(
            db, user.family_id, user.id, operation_key, "car_fuel"
        ):
            return RedirectResponse(url=f"/?tab=auto&car_id={car.id}", status_code=303)

        # Apply the reserve deduction and monthly spend in one conditional UPDATE.
        # If another family member has already used the balance, this update
        # affects zero rows instead of allowing two requests to spend the same reserve.
        changed = db.query(models.CarProfile).filter(
            models.CarProfile.id == car.id,
            models.CarProfile.maintenance_fund >= amount,
        ).update({
            models.CarProfile.maintenance_fund: models.CarProfile.maintenance_fund - amount,
            models.CarProfile.fuel_spent_month: models.CarProfile.fuel_spent_month + amount,
        }, synchronize_session=False)
        if changed != 1:
            db.rollback()
            return RedirectResponse(
                url=f"/?tab=auto&car_id={car.id}&fuel_error=insufficient_auto_fund",
                status_code=303,
            )
        db.refresh(car)
        liters = round(amount / price_per_liter, 2)
        if new_mileage > car.current_mileage:
            car.current_mileage = new_mileage
            car.last_mileage_check = realtime.now_msk()
        db.add(models.CarLog(
            family_id=user.family_id,
            car_id=car.id,
            log_type="fuel",
            title=f"Заправка ({liters} л по {price_per_liter} ₽)",
            liters=liters,
            price_per_liter=price_per_liter,
            amount=amount,
            mileage_at=car.current_mileage,
            created_at=realtime.now_msk(),
        ))
        db.commit()
    return RedirectResponse(url=f"/?tab=auto&car_id={car.id}" if car else "/?tab=auto", status_code=303)

@app.post("/car/transfer_remainder")
def transfer_fuel_remainder(request: Request, car_id: int = Form(0), db: Session = Depends(database.get_db)):
    user = get_current_user(request, db)
    if not user or not user.show_auto:
        return RedirectResponse(url="/?tab=settings&err=module_access_disabled", status_code=303)
    if not user:
        return RedirectResponse(url="/", status_code=303)
    _lock_family_budget(db, user.family_id)
    car = _get_family_car(db, user.family_id, car_id)
    if user and car:
        rem = car.fuel_budget_month - car.fuel_spent_month
        if rem > 0:
            # Atomically claim this month's fuel remainder; only one request can
            # move it into the maintenance reserve.
            changed = db.query(models.CarProfile).filter(
                models.CarProfile.id == car.id,
                models.CarProfile.fuel_spent_month < models.CarProfile.fuel_budget_month,
            ).update({
                models.CarProfile.maintenance_fund:
                    models.CarProfile.maintenance_fund
                    + (models.CarProfile.fuel_budget_month - models.CarProfile.fuel_spent_month),
                models.CarProfile.fuel_spent_month:
                    models.CarProfile.fuel_budget_month,
            }, synchronize_session=False)
            if changed == 1:
                db.refresh(car)
                db.add(models.CarLog(family_id=user.family_id, car_id=car.id, log_type="transfer", title="Перевод остатка бензина в фонд ТО", amount=rem, mileage_at=car.current_mileage, created_at=realtime.now_msk()))
                db.commit()
            else:
                db.rollback()
    return RedirectResponse(url=f"/?tab=auto&car_id={car.id}" if car else "/?tab=auto", status_code=303)

@app.post("/car/service-plan")
def save_car_service_plan(
    request: Request,
    next_service_title: str = Form(""),
    next_service_mileage: str = Form(""),
    next_service_date: str = Form(""),
    next_service_items: str = Form(""),
    car_id: int = Form(0),
    db: Session = Depends(database.get_db),
):
    user = get_current_user(request, db)
    if not user or not user.show_auto:
        return RedirectResponse(url="/?tab=settings&err=module_access_disabled", status_code=303)
    car = _get_family_car(db, user.family_id, car_id)
    if not car:
        return RedirectResponse(url="/?tab=auto&service_error=invalid_vehicle", status_code=303)

    title = " ".join((next_service_title or "").split())
    mileage_text = (next_service_mileage or "").strip()
    due_date = (next_service_date or "").strip()
    items = " ".join((next_service_items or "").split())
    try:
        due_mileage = int(mileage_text) if mileage_text else None
        parsed_date = date.fromisoformat(due_date) if due_date else None
    except (TypeError, ValueError):
        return RedirectResponse(
            url=f"/?tab=auto&car_id={car.id}&service_error=invalid_plan", status_code=303
        )
    has_due_condition = due_mileage is not None or parsed_date is not None
    valid = (
        len(title) <= 80
        and len(items) <= 500
        and (due_mileage is None or 0 <= due_mileage <= 10_000_000)
        and (not due_date or (parsed_date is not None and parsed_date.isoformat() == due_date))
        and ((not title and not has_due_condition) or (bool(title) and has_due_condition))
    )
    if not valid:
        return RedirectResponse(
            url=f"/?tab=auto&car_id={car.id}&service_error=invalid_plan", status_code=303
        )
    car.next_service_title = title
    car.next_service_mileage = due_mileage if title else None
    car.next_service_date = due_date if title else ""
    car.next_service_items = items if title else ""
    db.commit()
    return RedirectResponse(url=f"/?tab=auto&car_id={car.id}", status_code=303)


def _add_months_to_date(source_date: date, months: int) -> date:
    """Advance a date by calendar months, clamping to the target month's last day."""
    month_index = source_date.month - 1 + months
    year = source_date.year + month_index // 12
    month = month_index % 12 + 1
    day_value = min(source_date.day, calendar.monthrange(year, month)[1])
    return date(year, month, day_value)



@app.post("/car/documents/add")
def add_car_document(
    request: Request,
    title: str = Form(...),
    expires_on: str = Form(...),
    remind_days: int = Form(30),
    car_id: int = Form(0),
    db: Session = Depends(database.get_db),
):
    user = get_current_user(request, db)
    if not user or not user.show_auto:
        return RedirectResponse(url="/?tab=settings&err=module_access_disabled", status_code=303)
    car = _get_family_car(db, user.family_id, car_id)
    if not car:
        return RedirectResponse(url="/?tab=auto&service_error=invalid_vehicle", status_code=303)
    clean_title = " ".join((title or "").split())
    try:
        expiry = date.fromisoformat((expires_on or "").strip())
    except (TypeError, ValueError):
        expiry = None
    if (
        not clean_title or len(clean_title) > 60 or expiry is None
        or expiry.isoformat() != (expires_on or "").strip()
        or remind_days not in {7, 14, 30, 45, 60}
    ):
        return RedirectResponse(
            url=f"/?tab=auto&car_id={car.id}&document_error=invalid_document", status_code=303
        )
    db.add(models.CarDocument(
        family_id=user.family_id, car_id=car.id, title=clean_title,
        expires_on=expiry.isoformat(), remind_days=remind_days,
        is_active=True, created_at=realtime.now_msk(),
    ))
    db.commit()
    return RedirectResponse(url=f"/?tab=auto&car_id={car.id}", status_code=303)


@app.post("/car/documents/{document_id}/renew")
def renew_car_document(
    document_id: int,
    request: Request,
    expires_on: str = Form(...),
    car_id: int = Form(0),
    db: Session = Depends(database.get_db),
):
    user = get_current_user(request, db)
    if not user or not user.show_auto:
        return RedirectResponse(url="/?tab=settings&err=module_access_disabled", status_code=303)
    car = _get_family_car(db, user.family_id, car_id)
    if not car:
        return RedirectResponse(url="/?tab=auto&service_error=invalid_vehicle", status_code=303)
    document = db.query(models.CarDocument).filter(
        models.CarDocument.id == document_id,
        models.CarDocument.family_id == user.family_id,
        models.CarDocument.car_id == car.id,
        models.CarDocument.is_active.is_(True),
    ).first()
    if not document:
        return RedirectResponse(url=f"/?tab=auto&car_id={car.id}", status_code=303)
    try:
        expiry = date.fromisoformat((expires_on or "").strip())
    except (TypeError, ValueError):
        expiry = None
    if expiry is None or expiry.isoformat() != (expires_on or "").strip():
        return RedirectResponse(
            url=f"/?tab=auto&car_id={car.id}&document_error=invalid_document", status_code=303
        )
    old_expiry = document.expires_on
    document.expires_on = expiry.isoformat()
    document.updated_at = realtime.now_msk()
    db.add(models.CarLog(
        family_id=user.family_id, car_id=car.id, log_type="document_renewal",
        title=f"Обновлён документ: {document.title} (ранее до {old_expiry})",
        amount=0, mileage_at=car.current_mileage, created_at=realtime.now_msk(),
    ))
    db.commit()
    return RedirectResponse(url=f"/?tab=auto&car_id={car.id}", status_code=303)


@app.post("/car/documents/{document_id}/delete")
def delete_car_document(
    document_id: int,
    request: Request,
    car_id: int = Form(0),
    db: Session = Depends(database.get_db),
):
    user = get_current_user(request, db)
    if not user or not user.show_auto:
        return RedirectResponse(url="/?tab=settings&err=module_access_disabled", status_code=303)
    car = _get_family_car(db, user.family_id, car_id)
    if not car:
        return RedirectResponse(url="/?tab=auto&service_error=invalid_vehicle", status_code=303)
    document = db.query(models.CarDocument).filter(
        models.CarDocument.id == document_id,
        models.CarDocument.family_id == user.family_id,
        models.CarDocument.car_id == car.id,
        models.CarDocument.is_active.is_(True),
    ).first()
    if document:
        document.is_active = False
        db.commit()
    return RedirectResponse(url=f"/?tab=auto&car_id={car.id}", status_code=303)


@app.post("/car/seasonal/add")
def add_car_seasonal_task(
    request: Request,
    title: str = Form(...),
    category: str = Form("Прочее"),
    due_date: str = Form(...),
    repeat_months: int = Form(12),
    car_id: int = Form(0),
    db: Session = Depends(database.get_db),
):
    user = get_current_user(request, db)
    if not user or not user.show_auto:
        return RedirectResponse(url="/?tab=settings&err=module_access_disabled", status_code=303)
    car = _get_family_car(db, user.family_id, car_id)
    if not car:
        return RedirectResponse(url="/?tab=auto&service_error=invalid_vehicle", status_code=303)

    clean_title = " ".join((title or "").split())
    clean_category = " ".join((category or "").split())
    try:
        parsed_due_date = date.fromisoformat((due_date or "").strip())
    except (TypeError, ValueError):
        parsed_due_date = None
    allowed_categories = {"Шины", "Аккумулятор", "Жидкости", "Страховка", "Техосмотр", "Другое"}
    if (
        not clean_title or len(clean_title) > 80
        or clean_category not in allowed_categories
        or not parsed_due_date or parsed_due_date.isoformat() != (due_date or "").strip()
        or repeat_months not in {0, 3, 6, 12, 24}
    ):
        return RedirectResponse(
            url=f"/?tab=auto&car_id={car.id}&seasonal_error=invalid_task", status_code=303
        )
    db.add(models.CarSeasonalTask(
        family_id=user.family_id, car_id=car.id, title=clean_title,
        category=clean_category, due_date=parsed_due_date.isoformat(),
        repeat_months=repeat_months, is_active=True, created_at=realtime.now_msk(),
    ))
    db.commit()
    return RedirectResponse(url=f"/?tab=auto&car_id={car.id}", status_code=303)


_SEASONAL_TEMPLATES = {
    "winter": {
        "label": "Подготовка к зиме",
        "month": 10,
        "tasks": [
            ("Переобуть автомобиль на зимние шины", "Шины"),
            ("Проверить аккумулятор перед зимой", "Аккумулятор"),
            ("Залить зимнюю стеклоомывающую жидкость", "Жидкости"),
        ],
    },
    "summer": {
        "label": "Подготовка к лету",
        "month": 4,
        "tasks": [
            ("Переобуть автомобиль на летние шины", "Шины"),
            ("Проверить кондиционер", "Другое"),
            ("Проверить охлаждающую жидкость", "Жидкости"),
        ],
    },
}


def _next_seasonal_template_date(today: date, month: int) -> date:
    """Return the next annual preparation date, never a date in the past."""
    candidate = date(today.year, month, 1)
    if candidate < today:
        candidate = date(today.year + 1, month, 1)
    return candidate


@app.post("/car/seasonal/apply-template")
def apply_car_seasonal_template(
    request: Request,
    template_key: str = Form(...),
    car_id: int = Form(0),
    db: Session = Depends(database.get_db),
):
    user = get_current_user(request, db)
    if not user or not user.show_auto:
        return RedirectResponse(url="/?tab=settings&err=module_access_disabled", status_code=303)
    car = _get_family_car(db, user.family_id, car_id)
    if not car:
        return RedirectResponse(url="/?tab=auto&service_error=invalid_vehicle", status_code=303)
    template = _SEASONAL_TEMPLATES.get((template_key or "").strip())
    if not template:
        return RedirectResponse(
            url=f"/?tab=auto&car_id={car.id}&seasonal_error=invalid_template", status_code=303
        )

    today = realtime.now_msk().date()
    due_date = _next_seasonal_template_date(today, template["month"]).isoformat()
    existing_titles = {
        " ".join((task.title or "").split()).casefold()
        for task in db.query(models.CarSeasonalTask).filter(
            models.CarSeasonalTask.family_id == user.family_id,
            models.CarSeasonalTask.car_id == car.id,
            models.CarSeasonalTask.is_active.is_(True),
        ).all()
    }
    added = 0
    for title, category in template["tasks"]:
        if title.casefold() in existing_titles:
            continue
        db.add(models.CarSeasonalTask(
            family_id=user.family_id,
            car_id=car.id,
            title=title,
            category=category,
            due_date=due_date,
            repeat_months=12,
            is_active=True,
            created_at=realtime.now_msk(),
        ))
        existing_titles.add(title.casefold())
        added += 1
    db.commit()
    skipped = len(template["tasks"]) - added
    return RedirectResponse(
        url=f"/?tab=auto&car_id={car.id}&seasonal_added={added}&seasonal_skipped={skipped}",
        status_code=303,
    )


@app.post("/car/seasonal/{task_id}/complete")
def complete_car_seasonal_task(
    task_id: int,
    request: Request,
    cost: float = Form(0.0),
    operation_key: str = Form(""),
    car_id: int = Form(0),
    db: Session = Depends(database.get_db),
):
    user = get_current_user(request, db)
    if not user or not user.show_auto:
        return RedirectResponse(url="/?tab=settings&err=module_access_disabled", status_code=303)
    _lock_family_budget(db, user.family_id)
    car = _get_family_car(db, user.family_id, car_id)
    if not car:
        return RedirectResponse(url="/?tab=auto&service_error=invalid_vehicle", status_code=303)
    task = db.query(models.CarSeasonalTask).filter(
        models.CarSeasonalTask.id == task_id,
        models.CarSeasonalTask.family_id == user.family_id,
        models.CarSeasonalTask.car_id == car.id,
        models.CarSeasonalTask.is_active.is_(True),
    ).first()
    if not task:
        return RedirectResponse(url=f"/?tab=auto&car_id={car.id}", status_code=303)
    if not math.isfinite(cost) or cost < 0 or cost > 10_000_000:
        return RedirectResponse(
            url=f"/?tab=auto&car_id={car.id}&seasonal_error=invalid_cost", status_code=303
        )
    if cost > float(car.maintenance_fund or 0) + 0.005:
        return RedirectResponse(
            url=f"/?tab=auto&car_id={car.id}&fund_error=insufficient_auto_fund", status_code=303
        )
    if not _claim_budget_operation(
        db, user.family_id, user.id,
        f"{operation_key}-seasonal-{task.id}" if operation_key else "",
        "car_seasonal_complete",
    ):
        return RedirectResponse(url=f"/?tab=auto&car_id={car.id}", status_code=303)

    now = realtime.now_msk()
    if cost > 0:
        changed = db.query(models.CarProfile).filter(
            models.CarProfile.id == car.id,
            models.CarProfile.family_id == user.family_id,
            models.CarProfile.maintenance_fund >= cost - 0.005,
        ).update({
            models.CarProfile.maintenance_fund: models.CarProfile.maintenance_fund - cost,
        }, synchronize_session=False)
        if changed != 1:
            db.rollback()
            return RedirectResponse(
                url=f"/?tab=auto&car_id={car.id}&fund_error=insufficient_auto_fund", status_code=303
            )
        db.refresh(car)

    task.completed_count = int(task.completed_count or 0) + 1
    task.last_completed_at = now
    if task.repeat_months:
        task.due_date = _add_months_to_date(now.date(), task.repeat_months).isoformat()
    else:
        task.is_active = False
    db.add(models.CarLog(
        family_id=user.family_id, car_id=car.id, log_type="service_complete",
        title=f"Сезонное обслуживание: {task.title}",
        amount=round(cost, 2), mileage_at=car.current_mileage, created_at=now,
    ))
    db.commit()
    return RedirectResponse(url=f"/?tab=auto&car_id={car.id}", status_code=303)


@app.post("/car/seasonal/{task_id}/delete")
def delete_car_seasonal_task(
    task_id: int,
    request: Request,
    car_id: int = Form(0),
    db: Session = Depends(database.get_db),
):
    user = get_current_user(request, db)
    if not user or not user.show_auto:
        return RedirectResponse(url="/?tab=settings&err=module_access_disabled", status_code=303)
    car = _get_family_car(db, user.family_id, car_id)
    if not car:
        return RedirectResponse(url="/?tab=auto&service_error=invalid_vehicle", status_code=303)
    task = db.query(models.CarSeasonalTask).filter(
        models.CarSeasonalTask.id == task_id,
        models.CarSeasonalTask.family_id == user.family_id,
        models.CarSeasonalTask.car_id == car.id,
        models.CarSeasonalTask.is_active.is_(True),
    ).first()
    if task:
        db.delete(task)
        db.commit()
    return RedirectResponse(url=f"/?tab=auto&car_id={car.id}", status_code=303)


@app.post("/car/supplies/import-plan")
def import_car_service_plan_supplies(
    request: Request,
    car_id: int = Form(0),
    db: Session = Depends(database.get_db),
):
    user = get_current_user(request, db)
    if not user or not user.show_auto:
        return RedirectResponse(url="/?tab=settings&err=module_access_disabled", status_code=303)
    car = _get_family_car(db, user.family_id, car_id)
    if not car:
        return RedirectResponse(url="/?tab=auto&service_error=invalid_vehicle", status_code=303)

    # Plan text is intentionally simple: comma, semicolon or newline separated.
    # Normalize whitespace and compare case-insensitively to avoid active duplicates.
    raw_items = (car.next_service_items or "").replace(";", ",").replace("\\n", ",").replace("\n", ",")
    candidates = [" ".join(part.split()) for part in raw_items.split(",")]
    candidates = [part[:120] for part in candidates if part][:30]
    existing = db.query(models.CarSupplyItem).filter(
        models.CarSupplyItem.family_id == user.family_id,
        models.CarSupplyItem.car_id == car.id,
        models.CarSupplyItem.is_archived.is_(False),
    ).all()
    known = {item.name.casefold() for item in existing}
    added = 0
    now = realtime.now_msk()
    for name in candidates:
        key = name.casefold()
        if key in known:
            continue
        db.add(models.CarSupplyItem(
            family_id=user.family_id, car_id=car.id, name=name,
            quantity="", is_bought=False, is_archived=False, created_at=now,
        ))
        known.add(key)
        added += 1
    if added:
        db.commit()
    return RedirectResponse(
        url=f"/?tab=auto&car_id={car.id}&supply_imported={added}", status_code=303
    )


@app.post("/car/supplies/add")
def add_car_supply_item(
    request: Request,
    name: str = Form(...),
    quantity: str = Form(""),
    car_id: int = Form(0),
    db: Session = Depends(database.get_db),
):
    user = get_current_user(request, db)
    if not user or not user.show_auto:
        return RedirectResponse(url="/?tab=settings&err=module_access_disabled", status_code=303)
    car = _get_family_car(db, user.family_id, car_id)
    clean_name = " ".join((name or "").split())
    clean_quantity = " ".join((quantity or "").split())
    if not car:
        return RedirectResponse(url="/?tab=auto&service_error=invalid_vehicle", status_code=303)
    if not clean_name or len(clean_name) > 120 or len(clean_quantity) > 40:
        return RedirectResponse(url=f"/?tab=auto&car_id={car.id}&supply_error=invalid_item", status_code=303)
    db.add(models.CarSupplyItem(
        family_id=user.family_id, car_id=car.id, name=clean_name,
        quantity=clean_quantity, created_at=realtime.now_msk(),
    ))
    db.commit()
    return RedirectResponse(url=f"/?tab=auto&car_id={car.id}", status_code=303)


@app.post("/car/supplies/{item_id}/toggle")
def toggle_car_supply_item(
    item_id: int,
    request: Request,
    car_id: int = Form(0),
    db: Session = Depends(database.get_db),
):
    user = get_current_user(request, db)
    if not user or not user.show_auto:
        return RedirectResponse(url="/?tab=settings&err=module_access_disabled", status_code=303)
    car = _get_family_car(db, user.family_id, car_id)
    if not car:
        return RedirectResponse(url="/?tab=auto&service_error=invalid_vehicle", status_code=303)
    item = db.query(models.CarSupplyItem).filter(
        models.CarSupplyItem.id == item_id,
        models.CarSupplyItem.family_id == user.family_id,
        models.CarSupplyItem.car_id == car.id,
        models.CarSupplyItem.is_archived.is_(False),
    ).first()
    if item:
        item.is_bought = not item.is_bought
        item.bought_at = realtime.now_msk() if item.is_bought else None
        db.commit()
    return RedirectResponse(url=f"/?tab=auto&car_id={car.id}", status_code=303)


@app.post("/car/supplies/{item_id}/delete")
def delete_car_supply_item(
    item_id: int,
    request: Request,
    car_id: int = Form(0),
    db: Session = Depends(database.get_db),
):
    user = get_current_user(request, db)
    if not user or not user.show_auto:
        return RedirectResponse(url="/?tab=settings&err=module_access_disabled", status_code=303)
    car = _get_family_car(db, user.family_id, car_id)
    if not car:
        return RedirectResponse(url="/?tab=auto&service_error=invalid_vehicle", status_code=303)
    item = db.query(models.CarSupplyItem).filter(
        models.CarSupplyItem.id == item_id,
        models.CarSupplyItem.family_id == user.family_id,
        models.CarSupplyItem.car_id == car.id,
    ).first()
    if item:
        db.delete(item)
        db.commit()
    return RedirectResponse(url=f"/?tab=auto&car_id={car.id}", status_code=303)


@app.post("/car/service-complete")
def complete_car_service(
    request: Request,
    service_title: str = Form(...),
    service_cost: float = Form(0.0),
    service_mileage: int = Form(0),
    service_notes: str = Form(""),
    service_date: str = Form(""),
    next_service_title: str = Form(""),
    next_interval_km: str = Form(""),
    next_service_date: str = Form(""),
    next_service_items: str = Form(""),
    operation_key: str = Form(""),
    car_id: int = Form(0),
    db: Session = Depends(database.get_db),
):
    user = get_current_user(request, db)
    if not user or not user.show_auto:
        return RedirectResponse(url="/?tab=settings&err=module_access_disabled", status_code=303)
    _lock_family_budget(db, user.family_id)
    car = _get_family_car(db, user.family_id, car_id)
    if not car:
        return RedirectResponse(url="/?tab=auto&service_error=invalid_vehicle", status_code=303)

    title = " ".join((service_title or "").split())
    notes = " ".join((service_notes or "").split())
    next_title = " ".join((next_service_title or "").split())
    next_items = " ".join((next_service_items or "").split())
    interval_text = (next_interval_km or "").strip()
    due_date = (next_service_date or "").strip()
    service_now = realtime.now_msk()
    try:
        interval_km = int(interval_text) if interval_text else None
        parsed_date = date.fromisoformat(due_date) if due_date else None
        parsed_service_date = date.fromisoformat(service_date) if service_date else service_now.date()
    except (TypeError, ValueError):
        return RedirectResponse(
            url=f"/?tab=auto&car_id={car.id}&service_error=invalid_completion", status_code=303
        )

    valid = (
        0 < len(title) <= 80
        and len(notes) <= 500
        and len(next_title) <= 80
        and len(next_items) <= 500
        and math.isfinite(service_cost)
        and 0 <= service_cost <= 10_000_000
        and 0 <= service_mileage <= 10_000_000
        and service_mileage >= car.current_mileage
        and (interval_km is None or 1 <= interval_km <= 500_000)
        and (not due_date or (parsed_date is not None and parsed_date.isoformat() == due_date))
        and parsed_service_date <= service_now.date()
        and (interval_km is None or service_mileage + interval_km <= 10_000_000)
    )
    if not valid:
        return RedirectResponse(
            url=f"/?tab=auto&car_id={car.id}&service_error=invalid_completion", status_code=303
        )
    if service_cost > (car.maintenance_fund or 0.0) + 0.005:
        return RedirectResponse(
            url=f"/?tab=auto&car_id={car.id}&fund_error=insufficient_auto_fund", status_code=303
        )

    if not _claim_budget_operation(
        db, user.family_id, user.id,
        f"{operation_key}-service-complete-{car.id}" if operation_key else "",
        "car_service_completion",
    ):
        return RedirectResponse(url=f"/?tab=auto&car_id={car.id}", status_code=303)

    if service_cost > 0:
        changed = db.query(models.CarProfile).filter(
            models.CarProfile.id == car.id,
            models.CarProfile.family_id == user.family_id,
            models.CarProfile.maintenance_fund >= service_cost - 0.005,
        ).update({
            models.CarProfile.maintenance_fund:
                models.CarProfile.maintenance_fund - service_cost,
        }, synchronize_session=False)
        if changed != 1:
            db.rollback()
            return RedirectResponse(
                url=f"/?tab=auto&car_id={car.id}&fund_error=insufficient_auto_fund", status_code=303
            )

    db.query(models.CarSupplyItem).filter(
        models.CarSupplyItem.family_id == user.family_id,
        models.CarSupplyItem.car_id == car.id,
        models.CarSupplyItem.is_archived.is_(False),
        models.CarSupplyItem.is_bought.is_(True),
    ).update({models.CarSupplyItem.is_archived: True}, synchronize_session=False)

    car.current_mileage = service_mileage
    car.last_mileage_check = realtime.now_msk()
    log_title = f"ТО выполнено: {title}"
    if notes:
        log_title = f"{log_title} — {notes}"
    db.add(models.CarLog(
        family_id=user.family_id,
        car_id=car.id,
        log_type="service_complete",
        title=log_title[:700],
        amount=round(service_cost, 2),
        mileage_at=service_mileage,
        created_at=datetime.combine(parsed_service_date, service_now.timetz()),
    ))

    if interval_km is not None or parsed_date is not None:
        car.next_service_title = next_title or "Плановое ТО"
        car.next_service_mileage = service_mileage + interval_km if interval_km is not None else None
        car.next_service_date = due_date
        car.next_service_items = next_items
    else:
        car.next_service_title = ""
        car.next_service_mileage = None
        car.next_service_date = ""
        car.next_service_items = ""

    # Cost is deducted from the already-funded car reserve. Do not create a second
    # shared-budget expense: the reserve top-up was the budget transaction.
    db.commit()
    return RedirectResponse(url=f"/?tab=auto&car_id={car.id}", status_code=303)


@app.post("/car/maintenance")
async def add_car_maintenance(request: Request, action_type: str = Form(...), title: str = Form(...), amount: float = Form(0.0), new_mileage: int = Form(0), operation_key: str = Form(""), car_id: int = Form(0), db: Session = Depends(database.get_db)):
    user = get_current_user(request, db)
    if not user or not user.show_auto:
        return RedirectResponse(url="/?tab=settings&err=module_access_disabled", status_code=303)
    if not user:
        return RedirectResponse(url="/", status_code=303)
    _lock_family_budget(db, user.family_id)
    car = _get_family_car(db, user.family_id, car_id)
    allowed_actions = {"deposit", "parts", "oil_change"}
    if (
        user and car and action_type in allowed_actions
        and math.isfinite(amount) and amount > 0
        and (action_type == "deposit" or amount <= car.maintenance_fund + 0.005)
        and new_mileage >= 0 and title.strip()
    ):
        if not _claim_budget_operation(
            db, user.family_id, user.id,
            f"{operation_key}-{action_type}" if operation_key else "",
            "car_maintenance",
        ):
            return RedirectResponse(url=f"/?tab=auto&car_id={car.id}", status_code=303)
        if action_type == "deposit":
            active_shared = db.query(models.Transaction).filter(
                models.Transaction.family_id == user.family_id,
                models.Transaction.is_archived == False,
                models.Transaction.is_personal == False,
            ).all()
            available_budget = (
                sum(tx.amount for tx in active_shared if tx.type == "income")
                - sum(tx.amount for tx in active_shared if tx.type == "expense")
            )
            if amount > available_budget + 0.005:
                db.rollback()
                return RedirectResponse(
                    url=f"/?tab=auto&car_id={car.id}&fund_error=insufficient_budget", status_code=303
                )
            changed = db.query(models.CarProfile).filter(
                models.CarProfile.id == car.id,
            ).update({
                models.CarProfile.maintenance_fund:
                    models.CarProfile.maintenance_fund + amount,
            }, synchronize_session=False)
            log_title = f"Пополнение общего фонда Авто: {title}"
            # Автоматически списываем с главного экрана Бюджета в Операции!
            family = db.query(models.Family).filter(models.Family.id == user.family_id).first()
            db.add(models.Transaction(
                family_id=user.family_id, user_id=user.id, author_name=user.display_name,
                type="expense", category="Авто", comment=log_title,
                amount=amount, is_personal=False,
                period_label=family.current_period or get_current_period_label(),
                created_at=realtime.now_msk()
            ))
            await realtime.manager.broadcast_to_family(user.family_id, {"type": "budget_updated"})
        elif action_type in ("parts", "oil_change"):
            changed = db.query(models.CarProfile).filter(
                models.CarProfile.id == car.id,
                models.CarProfile.maintenance_fund >= amount - 0.005,
            ).update({
                models.CarProfile.maintenance_fund:
                    models.CarProfile.maintenance_fund - amount,
            }, synchronize_session=False)
            log_title = (
                f"Запчасти / Ремонт: {title}" if action_type == "parts"
                else f"Замена масла на {car.current_mileage} км"
            )
        if changed != 1:
            db.rollback()
            return RedirectResponse(url=f"/?tab=auto&car_id={car.id}&fund_error=insufficient_auto_fund", status_code=303)
        db.refresh(car)
        if new_mileage > car.current_mileage:
            car.current_mileage = new_mileage
            car.last_mileage_check = realtime.now_msk()
        if action_type == "oil_change":
            car.last_oil_mileage = car.current_mileage
        db.add(models.CarLog(family_id=user.family_id, car_id=car.id, log_type=action_type, title=log_title, amount=amount, mileage_at=car.current_mileage, created_at=realtime.now_msk()))
        db.commit()
    return RedirectResponse(url=f"/?tab=auto&car_id={car.id}" if car else "/?tab=auto", status_code=303)

# Полный прогресс нового интерактивного курса хранится отдельно для каждого аккаунта.
ENGLISH_COURSE_PROGRESS_KEYS = {
    "familyCenterEnglishA0_v1",
    "familyCenterEnglishReading_v1",
    "familyCenterEnglishVocab_v1",
    "familyCenterEnglishGrammarA1_v1",
    "familyCenterEnglishDialogsA1_v1",
    "familyCenterEnglishUnitsA1_v1",
    "familyCenterEnglishDailyPlan_v1",
    "familyCenterEnglishDailyHistory_v1",
    "familyCenterEnglishStats_v1",
    "familyCenterEnglishVocabularyRegistry_v1",
    "familyCenterEnglishVocabularyProgress_v1",
    "familyCenterEnglishSRS_v1",
    "familyCenterEnglishExams_v1",
    "familyCenterEnglishCertificateName_v1",
    "familyCenterEnglishListeningA0_v1",
    "familyCenterEnglishListeningA1_v1",
    "familyCenterEnglishGames_v1",
    "familyCenterEnglishFoundationsA0_v1",
    "familyCenterEnglishA2Branching_v1",
    "familyCenterEnglishA2Exam_v1",
    "familyCenterEnglishA2FreeRoleplay_v1",
    "familyCenterEnglishA2ListeningMistakes_v1",
    "familyCenterEnglishA2Mistakes_v1",
    "familyCenterEnglishA2OpenMistakes_v1",
    "familyCenterEnglishA2Pronunciation_v1",
    "familyCenterEnglishA2RoleplayMistakes_v1",
    "familyCenterEnglishA2SoundDiscrimination_v1",
    "familyCenterEnglishA2SoundMistakes_v1",
    "familyCenterEnglishA2WordReview_v1",
    "familyCenterEnglishA2WritingMistakes_v1",
    "familyCenterEnglishA2WritingPortfolio_v1",
    "familyCenterEnglishA2_v1",
    "familyCenterEnglishB1Drafts_v1",
    "familyCenterEnglishB1Exam_v1",
    "familyCenterEnglishB1Mistakes_v1",
    "familyCenterEnglishB1Words_v1",
    "familyCenterEnglishB1_v1",
    "familyCenterEnglishB2Drafts_v1",
    "familyCenterEnglishB2Exam_v1",
    "familyCenterEnglishB2Mistakes_v1",
    "familyCenterEnglishB2Words_v1",
    "familyCenterEnglishB2_v1",
    "familyCenterEnglishC1Drafts_v1",
    "familyCenterEnglishC1Exam_v1",
    "familyCenterEnglishC1Mistakes_v1",
    "familyCenterEnglishC1Words_v1",
    "familyCenterEnglishC1_v1",
    "familyCenterEnglishC2Drafts_v1",
    "familyCenterEnglishC2Exam_v1",
    "familyCenterEnglishC2Mistakes_v1",
    "familyCenterEnglishC2Words_v1",
    "familyCenterEnglishC2_v1",
    "familyCenterEnglishConnectors_v1",
    "familyCenterEnglishGrammarReview_v1",
    "familyCenterEnglishMicrotexts_v1",
    "familyCenterEnglishWordReview_v1",
    "familyCenterEnglishWriting_v1",
}


@app.get("/api/english/progress")
def get_english_course_progress(request: Request, db: Session = Depends(database.get_db)):
    headers = {"Cache-Control": "no-store, private", "Pragma": "no-cache"}
    user = get_current_user(request, db)
    if not user:
        return JSONResponse({"error": "authentication_required"}, status_code=401, headers=headers)
    if not user.show_english:
        return JSONResponse({"error": "english_access_disabled"}, status_code=403, headers=headers)
    row = db.query(models.EnglishCourseSnapshot).filter(
        models.EnglishCourseSnapshot.user_id == user.id
    ).first()
    payload = {}
    revision = 0
    updated_at = None
    if row:
        try:
            payload = json.loads(row.payload_json or "{}")
            if not isinstance(payload, dict):
                payload = {}
        except (TypeError, ValueError):
            payload = {}
        revision = int(row.revision or 1)
        updated_at = row.updated_at.isoformat() if row.updated_at else None
    return JSONResponse({
        "user_id": user.id,
        "family_id": user.family_id,
        "revision": revision,
        "updated_at": updated_at,
        "progress": payload,
    }, headers=headers)


@app.put("/api/english/progress")
async def put_english_course_progress(request: Request, db: Session = Depends(database.get_db)):
    user = get_current_user(request, db)
    if not user:
        return JSONResponse({"error": "authentication_required"}, status_code=401)
    if not user.show_english:
        return JSONResponse({"error": "english_access_disabled"}, status_code=403)
    raw = await request.body()
    if len(raw) > 512 * 1024:
        return JSONResponse({"error": "payload_too_large"}, status_code=413)
    try:
        body = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, ValueError):
        return JSONResponse({"error": "invalid_json"}, status_code=400)
    if not isinstance(body, dict) or not isinstance(body.get("progress"), dict):
        return JSONResponse({"error": "invalid_payload"}, status_code=400)
    expected_user_id = body.get("expected_user_id")
    expected_family_id = body.get("expected_family_id")
    if (
        isinstance(expected_user_id, bool) or not isinstance(expected_user_id, int)
        or isinstance(expected_family_id, bool) or not isinstance(expected_family_id, int)
        or expected_user_id != user.id or expected_family_id != user.family_id
    ):
        return JSONResponse(
            {"error": "identity_mismatch", "user_id": user.id, "family_id": user.family_id},
            status_code=409,
            headers={"Cache-Control": "no-store, private", "Pragma": "no-cache"},
        )
    try:
        expected_revision = int(body.get("revision", 0))
    except (TypeError, ValueError):
        return JSONResponse({"error": "invalid_revision"}, status_code=400)
    progress = body["progress"]
    if set(progress) - ENGLISH_COURSE_PROGRESS_KEYS:
        return JSONResponse({"error": "unknown_progress_key"}, status_code=400)
    try:
        encoded = json.dumps(progress, ensure_ascii=False, separators=(",", ":"))
    except (TypeError, ValueError):
        return JSONResponse({"error": "invalid_progress_data"}, status_code=400)
    if len(encoded.encode("utf-8")) > 500 * 1024:
        return JSONResponse({"error": "payload_too_large"}, status_code=413)

    row = db.query(models.EnglishCourseSnapshot).filter(
        models.EnglishCourseSnapshot.user_id == user.id
    ).first()
    if row:
        if int(row.revision or 1) != expected_revision:
            try:
                current = json.loads(row.payload_json or "{}")
            except (TypeError, ValueError):
                current = {}
            return JSONResponse({
                "error": "revision_conflict",
                "revision": int(row.revision or 1),
                "updated_at": row.updated_at.isoformat() if row.updated_at else None,
                "progress": current if isinstance(current, dict) else {},
            }, status_code=409)
        row.payload_json = encoded
        row.revision = int(row.revision or 1) + 1
        row.updated_at = realtime.now_msk()
    else:
        if expected_revision != 0:
            return JSONResponse({"error": "revision_conflict", "revision": 0, "progress": {}}, status_code=409)
        row = models.EnglishCourseSnapshot(
            user_id=user.id,
            payload_json=encoded,
            revision=1,
            updated_at=realtime.now_msk(),
        )
        db.add(row)
    db.commit()
    db.refresh(row)
    return {
        "status": "ok",
        "user_id": user.id,
        "family_id": user.family_id,
        "revision": int(row.revision),
        "updated_at": row.updated_at.isoformat() if row.updated_at else None,
    }


# --- МОДУЛЬ 4: АНГЛИЙСКИЙ ЯЗЫК И ПРОФИЛЬ ---
@app.post("/english/answer")
def english_answer(request: Request, word_id: int = Form(...), is_correct: int = Form(...), mode: str = Form("quiz"), db: Session = Depends(database.get_db)):
    user = get_current_user(request, db)
    if user and user.show_english:
        prog = db.query(models.UserEnglishProgress).filter(models.UserEnglishProgress.user_id == user.id, models.UserEnglishProgress.word_id == word_id).first()
        if not prog:
            prog = models.UserEnglishProgress(user_id=user.id, word_id=word_id, correct_count=0, error_count=0)
            db.add(prog)
        if mode == "card_master":
            prog.is_mastered = True
            prog.correct_count = max(prog.correct_count, 3)
        elif is_correct == 1:
            prog.correct_count += 1
            if mode == "mistakes":
                prog.error_count = max(prog.error_count - 1, 0)
            if prog.correct_count >= 4:
                prog.is_mastered = True
        else:
            prog.error_count += 1
            prog.correct_count = max(prog.correct_count - 1, 0)
            if prog.error_count >= 2:
                prog.is_mastered = False
        prog.last_practiced = realtime.now_msk()
        db.commit()
    return {"status": "ok"}

@app.post("/english/unlock_next")
def unlock_next_english(request: Request, next_level: str = Form(...), next_block: int = Form(1), db: Session = Depends(database.get_db)):
    user = get_current_user(request, db)
    if user and user.show_english and next_level in ("A0", "A1", "A2", "B1", "B2", "C1", "C2") and 1 <= next_block <= 100:
        lvl = db.query(models.UserEnglishLevel).filter(models.UserEnglishLevel.user_id == user.id).first()
        if lvl:
            lvl.unlocked_level = next_level
            lvl.unlocked_block = next_block
            db.commit()
    return RedirectResponse(url="/?tab=english", status_code=303)

@app.post("/english/import")
async def import_english_words(request: Request, level: str = Form("B1"), block_num: int = Form(1), words_text: str = Form(""), words_file: UploadFile = File(None), db: Session = Depends(database.get_db)):
    user = get_current_user(request, db)
    if user and user.show_english:
        if level not in english_data.LEVEL_ORDER or not 1 <= block_num <= 100 or len(words_text or "") > 100000:
            return RedirectResponse(url="/?tab=english", status_code=303)
        combined = words_text or ""
        if words_file and words_file.filename:
            raw = await words_file.read(1024 * 1024 + 1)
            if len(raw) > 1024 * 1024:
                return RedirectResponse(url="/?tab=english", status_code=303)
            combined += "\n" + raw.decode("utf-8", errors="ignore")
        if len(combined) <= 100000:
            english_data.parse_and_import_words(combined, level, block_num, db)
    return RedirectResponse(url="/?tab=english", status_code=303)

@app.post("/settings/modules")
def update_module_visibility(
    request: Request, target_user_id: int = Form(...), role: str = Form("close_circle"),
    show_budget: str = Form(None), show_shopping: str = Form(None), show_tasks: str = Form(None),
    show_auto: str = Form(None), show_english: str = Form(None), show_chat: str = Form(None),
    show_health: str = Form(None), show_recipes: str = Form(None), show_bdays: str = Form(None),
    show_storage: str = Form(None), db: Session = Depends(database.get_db)
):
    current_user = get_current_user(request, db)
    if not current_user:
        return RedirectResponse(url="/", status_code=303)
    if not current_user.is_admin:
        return RedirectResponse(url="/?tab=settings", status_code=303)
    target = db.query(models.User).filter(models.User.id == target_user_id, models.User.family_id == current_user.family_id).first()
    if target and current_user.is_admin:
        if current_user.is_admin and target.id != current_user.id:
            target.role = role
        target.show_budget = (show_budget == "on")
        target.show_shopping = (show_shopping == "on")
        target.show_tasks = (show_tasks == "on")
        target.show_auto = (show_auto == "on")
        target.show_english = (show_english == "on")
        target.show_chat = (show_chat == "on")
        target.show_health = (show_health == "on")
        target.show_recipes = (show_recipes == "on")
        target.show_bdays = (show_bdays == "on")
        target.show_storage = (show_storage == "on")
        db.commit()
    return RedirectResponse(url="/?tab=settings", status_code=303)

# --- БЫСТРЫЕ СТАТУСЫ (ЭКРАН СЕГОДНЯ) ---
@app.post("/status/send")
async def send_quick_status(request: Request, status_text: str = Form(...), db: Session = Depends(database.get_db)):
    user = get_current_user(request, db)
    if not user or not user.show_statuses:
        return RedirectResponse(url="/?tab=settings&err=module_access_disabled", status_code=303)
    if user and status_text.strip():
        log = db.query(models.FamilyStatusLog).filter(models.FamilyStatusLog.user_id == user.id).first()
        if not log:
            log = models.FamilyStatusLog(family_id=user.family_id, user_id=user.id, user_name=user.display_name)
            db.add(log)
        log.status_text = status_text.strip()
        log.updated_at = realtime.now_msk()
        db.commit()
        status_targets = [
            member.id for member in db.query(models.User).filter(
                models.User.family_id == user.family_id,
                models.User.show_statuses == True
            ).all()
        ]
        await realtime.manager.broadcast_to_users(user.family_id, set(status_targets), {
            "type": "new_message", "room_id": 0, "sender_id": user.id,
            "sender": user.display_name, "preview": status_text.strip()
        })
        push_targets = [uid for uid in status_targets if uid != user.id]
        if push_targets:
            _send_push_to_users_safely(
                push_targets, f"⚡ {user.display_name}", status_text.strip(),
                "/?tab=today", db, category="tasks"
            )
    return RedirectResponse(url="/?tab=today", status_code=303)

@app.post("/status/button/add")
def add_status_button(request: Request, emoji: str = Form("🚗"), label: str = Form(...), db: Session = Depends(database.get_db)):
    user = get_current_user(request, db)
    if not user or not user.show_statuses:
        return RedirectResponse(url="/?tab=settings&err=module_access_disabled", status_code=303)
    if user and label.strip():
        db.add(models.QuickStatusButton(family_id=user.family_id, emoji=emoji.strip() or "⚡", label=label.strip()))
        db.commit()
    return RedirectResponse(url="/?tab=settings", status_code=303)

@app.post("/status/button/delete/{btn_id}")
def delete_status_button(btn_id: int, request: Request, db: Session = Depends(database.get_db)):
    user = get_current_user(request, db)
    if not user or not user.show_statuses:
        return RedirectResponse(url="/?tab=settings&err=module_access_disabled", status_code=303)
    if not user:
        return RedirectResponse(url="/", status_code=303)
    btn = db.query(models.QuickStatusButton).filter(models.QuickStatusButton.id == btn_id, models.QuickStatusButton.family_id == user.family_id).first()
    if btn:
        db.delete(btn)
        db.commit()
    return RedirectResponse(url="/?tab=settings", status_code=303)

# --- РЕЗЕРВНЫЕ ФОНДЫ ПОКУПОК, ЗАКРЫТИЕ ЧЕКА И МЕНЮ НА НЕДЕЛЮ ---
@app.post("/shopping/fund/create")
async def create_shopping_fund(
    request: Request,
    name: str = Form(...),
    budget: float = Form(0),
    deduct_budget: str = Form(None),
    operation_key: str = Form(""),
    db: Session = Depends(database.get_db),
):
    user = get_current_user(request, db)
    if not user or not user.show_shopping:
        return RedirectResponse(url="/?tab=settings&err=module_access_disabled", status_code=303)
    clean_name = (name or "").strip()[:50]
    if not clean_name or not math.isfinite(budget) or budget < 0:
        return RedirectResponse(url="/?tab=shopping", status_code=303)
    _lock_family_budget(db, user.family_id)
    family = db.query(models.Family).filter(models.Family.id == user.family_id).first()
    if not family:
        return RedirectResponse(url="/?tab=shopping", status_code=303)
    if budget > 0:
        active_shared = db.query(models.Transaction).filter(
            models.Transaction.family_id == user.family_id,
            models.Transaction.is_archived == False,
            models.Transaction.is_personal == False,
        ).all()
        available_budget = (
            sum(tx.amount for tx in active_shared if tx.type == "income")
            - sum(tx.amount for tx in active_shared if tx.type == "expense")
        )
        if budget > available_budget + 0.005:
            return RedirectResponse(url="/?tab=shopping&fund_error=insufficient_budget", status_code=303)
    if not _claim_budget_operation(
        db, user.family_id, user.id, operation_key, "shopping_fund_create"
    ):
        return RedirectResponse(url="/?tab=shopping", status_code=303)
    db.add(models.ShoppingFund(
        family_id=user.family_id, name=clean_name, budget=budget, spent=0.0, is_active=True,
        created_at=realtime.now_msk(),
    ))
    if budget > 0:
        db.add(models.Transaction(
            family_id=user.family_id, user_id=user.id, author_name=user.display_name,
            type="expense", category=f"Покупки · {clean_name}",
            comment=f"Создание фонда: {clean_name}", amount=budget,
            period_label=family.current_period or get_current_period_label(),
            created_at=realtime.now_msk(),
        ))
        await realtime.manager.broadcast_to_family(user.family_id, {"type": "budget_updated"})
    db.commit()
    return RedirectResponse(url="/?tab=shopping", status_code=303)


@app.post("/shopping/fund/edit/{fund_id}")
def edit_shopping_fund(
    fund_id: int,
    request: Request,
    name: str = Form(...),
    budget: float = Form(...),
    db: Session = Depends(database.get_db),
):
    user = get_current_user(request, db)
    if not user or not user.show_shopping:
        return RedirectResponse(url="/?tab=settings&err=module_access_disabled", status_code=303)
    _lock_family_budget(db, user.family_id)
    fund = db.query(models.ShoppingFund).filter(
        models.ShoppingFund.id == fund_id,
        models.ShoppingFund.family_id == user.family_id,
        models.ShoppingFund.is_active == True,
    ).first()
    clean_name = (name or "").strip()[:50]
    if not fund or not clean_name or not math.isfinite(budget):
        return RedirectResponse(url="/?tab=shopping&fund_error=invalid_limit", status_code=303)
    spent = max(float(fund.spent or 0), 0.0)
    old_budget = max(float(fund.budget or 0), 0.0)
    if budget < spent - 0.005 or budget > old_budget + 0.005:
        return RedirectResponse(url="/?tab=shopping&fund_error=invalid_limit", status_code=303)
    refund = max(old_budget - budget, 0.0)
    fund.name = clean_name
    fund.budget = budget
    if refund > 0.005:
        family = db.query(models.Family).filter(models.Family.id == user.family_id).first()
        db.add(models.Transaction(
            family_id=user.family_id, user_id=user.id, author_name=user.display_name,
            type="income", category=f"Возврат из фонда · {clean_name}",
            comment=f"Возврат остатка фонда: {clean_name}", amount=refund,
            period_label=(family.current_period if family else "") or get_current_period_label(),
            created_at=realtime.now_msk(),
        ))
    db.commit()
    return RedirectResponse(url="/?tab=shopping", status_code=303)


@app.post("/shopping/fund/delete/{fund_id}")
def delete_shopping_fund(
    fund_id: int,
    request: Request,
    db: Session = Depends(database.get_db),
):
    user = get_current_user(request, db)
    if not user or not user.show_shopping:
        return RedirectResponse(url="/?tab=settings&err=module_access_disabled", status_code=303)
    _lock_family_budget(db, user.family_id)
    fund = db.query(models.ShoppingFund).filter(
        models.ShoppingFund.id == fund_id,
        models.ShoppingFund.family_id == user.family_id,
        models.ShoppingFund.is_active == True,
    ).first()
    family = db.query(models.Family).filter(models.Family.id == user.family_id).first()
    if fund:
        remaining = max(float(fund.budget or 0) - float(fund.spent or 0), 0.0)
        fund.is_active = False
        if remaining > 0.005:
            db.add(models.Transaction(
                family_id=user.family_id, user_id=user.id, author_name=user.display_name,
                type="income", category=f"Возврат из фонда · {fund.name}",
                comment=f"Возврат остатка удалённого фонда: {fund.name}", amount=remaining,
                period_label=(family.current_period if family else "") or get_current_period_label(),
                created_at=realtime.now_msk(),
            ))
        db.commit()
    return RedirectResponse(url="/?tab=shopping", status_code=303)


@app.post("/shopping/fund/topup-custom/{fund_id}")
async def topup_custom_shopping_fund(
    fund_id: int,
    request: Request,
    amount: float = Form(...),
    deduct_budget: str = Form(None),
    operation_key: str = Form(""),
    db: Session = Depends(database.get_db),
):
    user = get_current_user(request, db)
    if not user or not user.show_shopping:
        return RedirectResponse(url="/?tab=settings&err=module_access_disabled", status_code=303)
    if not math.isfinite(amount) or amount <= 0:
        return RedirectResponse(url="/?tab=shopping", status_code=303)
    _lock_family_budget(db, user.family_id)
    fund = db.query(models.ShoppingFund).filter(
        models.ShoppingFund.id == fund_id,
        models.ShoppingFund.family_id == user.family_id,
        models.ShoppingFund.is_active == True,
    ).first()
    if not fund:
        return RedirectResponse(url="/?tab=shopping", status_code=303)
    family = db.query(models.Family).filter(models.Family.id == user.family_id).first()
    if not family:
        return RedirectResponse(url="/?tab=shopping", status_code=303)
    if deduct_budget == "on":
        active_shared = db.query(models.Transaction).filter(
            models.Transaction.family_id == user.family_id,
            models.Transaction.is_archived == False,
            models.Transaction.is_personal == False,
        ).all()
        available_budget = (
            sum(tx.amount for tx in active_shared if tx.type == "income")
            - sum(tx.amount for tx in active_shared if tx.type == "expense")
        )
        if amount > available_budget + 0.005:
            return RedirectResponse(url="/?tab=shopping&fund_error=insufficient_budget", status_code=303)
    if not _claim_budget_operation(
        db, user.family_id, user.id,
        f"{operation_key}-custom-{fund_id}" if operation_key else "",
        "shopping_fund_topup",
    ):
        return RedirectResponse(url="/?tab=shopping", status_code=303)
    fund.budget = float(fund.budget or 0) + amount
    if deduct_budget == "on":
        db.add(models.Transaction(
            family_id=user.family_id, user_id=user.id, author_name=user.display_name,
            type="expense", category=f"Покупки · {fund.name}",
            comment=f"Пополнение фонда: {fund.name}", amount=amount,
            period_label=family.current_period or get_current_period_label(),
            created_at=realtime.now_msk(),
        ))
        await realtime.manager.broadcast_to_family(user.family_id, {"type": "budget_updated"})
    db.commit()
    return RedirectResponse(url="/?tab=shopping", status_code=303)


@app.post("/shopping/fund/topup")
async def topup_shopping_fund(request: Request, fund_type: str = Form("food"), amount: float = Form(...), deduct_budget: str = Form(None), operation_key: str = Form(""), db: Session = Depends(database.get_db)):
    user = get_current_user(request, db)
    if not user or not user.show_shopping:
        return RedirectResponse(url="/?tab=settings&err=module_access_disabled", status_code=303)
    if user and math.isfinite(amount) and amount > 0 and fund_type in ("food", "household"):
        _lock_family_budget(db, user.family_id)
        family = db.query(models.Family).filter(models.Family.id == user.family_id).first()
        if not family:
            return RedirectResponse(url="/?tab=shopping", status_code=303)
        if deduct_budget == "on":
            active_shared = db.query(models.Transaction).filter(
                models.Transaction.family_id == user.family_id,
                models.Transaction.is_archived == False,
                models.Transaction.is_personal == False,
            ).all()
            available_budget = (
                sum(tx.amount for tx in active_shared if tx.type == "income")
                - sum(tx.amount for tx in active_shared if tx.type == "expense")
            )
            if amount > available_budget + 0.005:
                return RedirectResponse(
                    url="/?tab=shopping&fund_error=insufficient_budget", status_code=303
                )
        if not _claim_budget_operation(
            db, user.family_id, user.id,
            f"{operation_key}-{fund_type}" if operation_key else "",
            "shopping_fund_topup",
        ):
            return RedirectResponse(url="/?tab=shopping", status_code=303)
        if fund_type == "household":
            family.household_fund_budget += amount
            f_title = "Пополнение фонда: Быт / Дети"
        else:
            family.food_fund_budget += amount
            f_title = "Пополнение фонда: Продукты"
        if deduct_budget == "on":
            db.add(models.Transaction(
                family_id=user.family_id, user_id=user.id, author_name=user.display_name,
                type="expense",
                category=("Быт / Дети" if fund_type == "household" else "Продукты"),
                comment=f_title, amount=amount,
                period_label=family.current_period or get_current_period_label(), created_at=realtime.now_msk()
            ))
            await realtime.manager.broadcast_to_family(user.family_id, {"type": "budget_updated"})
        db.commit()
    return RedirectResponse(url="/?tab=shopping", status_code=303)

@app.post("/shopping/fund/transfer_rem")
def transfer_shopping_fund_rem(
    request: Request,
    fund_type: str = Form("food"),
    target_bank_id: int = Form(0),
    operation_key: str = Form(""),
    db: Session = Depends(database.get_db)
):
    user = get_current_user(request, db)
    if not user or not user.show_shopping:
        return RedirectResponse(url="/?tab=settings&err=module_access_disabled", status_code=303)
    if user and fund_type in ("food", "household"):
        _lock_family_budget(db, user.family_id)
        family = db.query(models.Family).filter(models.Family.id == user.family_id).first()
        if not family:
            return RedirectResponse(url="/?tab=shopping", status_code=303)
        bank = db.query(models.PiggyBank).filter(models.PiggyBank.id == target_bank_id, models.PiggyBank.family_id == user.family_id).first()
        if bank and (not can_user_see(bank, user.id) or not bank.is_shared):
            bank = None
        if not bank:
            bank = db.query(models.PiggyBank).filter(
                models.PiggyBank.family_id == user.family_id,
                models.PiggyBank.is_main == True,
                models.PiggyBank.is_shared == True,
            ).first()
            if bank and not can_user_see(bank, user.id):
                bank = None
        if fund_type == "household":
            rem = family.household_fund_budget - family.household_fund_spent
            spent_column = models.Family.household_fund_spent
            budget_column = models.Family.household_fund_budget
            log_comment = "Перенос остатка фонда «Быт / Дети»"
        else:
            rem = family.food_fund_budget - family.food_fund_spent
            spent_column = models.Family.food_fund_spent
            budget_column = models.Family.food_fund_budget
            log_comment = "Перенос остатка фонда «Продукты»"

        if rem > 0 and bank and _claim_budget_operation(
            db, user.family_id, user.id,
            f"{operation_key}-{fund_type}" if operation_key else "",
            "fund_remainder_transfer",
        ):
            # Claim the remainder by conditionally closing this fund's balance.
            # Only one request can change spent to budget; later requests see
            # zero available remainder even if they read the old value earlier.
            claimed = db.query(models.Family).filter(
                models.Family.id == user.family_id,
                spent_column < budget_column,
            ).update({spent_column: budget_column}, synchronize_session=False)
            if claimed == 1:
                db.query(models.PiggyBank).filter(
                    models.PiggyBank.id == bank.id,
                    models.PiggyBank.family_id == user.family_id,
                ).update({
                    models.PiggyBank.current_amount:
                        models.PiggyBank.current_amount + rem,
                }, synchronize_session=False)
                db.refresh(bank)
                _record_piggy_operation(
                    db, bank, user, "deposit", rem, log_comment,
                )
        db.commit()
    return RedirectResponse(url="/?tab=shopping", status_code=303)

@app.post("/shopping/close_receipt")
def close_shopping_receipt(
    request: Request,
    fund_type: str = Form("food"),
    receipt_total: float = Form(...),
    selected_item_ids: str = Form(""),
    operation_key: str = Form(""),
    db: Session = Depends(database.get_db)
):
    user = get_current_user(request, db)
    if not user or not user.show_shopping:
        return RedirectResponse(url="/?tab=settings&err=module_access_disabled", status_code=303)
    custom_fund_id = None
    if str(fund_type).startswith("custom:") and str(fund_type).split(":")[1].isdigit():
        custom_fund_id = int(str(fund_type).split(":")[1])
    valid_fund = fund_type in ("food", "household") or custom_fund_id is not None
    if not math.isfinite(receipt_total) or receipt_total <= 0 or not valid_fund:
        return RedirectResponse(url="/?tab=shopping", status_code=303)
    _lock_family_budget(db, user.family_id)
    family = db.query(models.Family).filter(models.Family.id == user.family_id).first()
    if not family:
        return RedirectResponse(url="/?tab=shopping", status_code=303)
    custom_fund = None
    if custom_fund_id is not None:
        custom_fund = db.query(models.ShoppingFund).filter(
            models.ShoppingFund.id == custom_fund_id,
            models.ShoppingFund.family_id == user.family_id,
            models.ShoppingFund.is_active == True,
        ).first()
        if not custom_fund:
            return RedirectResponse(url="/?tab=shopping", status_code=303)
    ids = list({int(x) for x in selected_item_ids.split(",") if x.strip().isdigit()})
    if not ids:
        return RedirectResponse(url="/?tab=shopping", status_code=303)
    bought_items = db.query(models.ShoppingItem).filter(
        models.ShoppingItem.family_id == user.family_id,
        models.ShoppingItem.is_base_basket == False,
        models.ShoppingItem.is_bought == True,
        models.ShoppingItem.id.in_(ids)
    ).all()
    if not bought_items:
        return RedirectResponse(url="/?tab=shopping", status_code=303)
    now_dt = realtime.now_msk()
    items_payload = []
    for it in bought_items:
        label = f"{it.name} ({it.weight})" if it.weight else it.name
        items_payload.append({"name": label, "store": it.store_name or "Любой", "price": it.actual_price or 0.0})
    if custom_fund:
        available_fund = float(custom_fund.budget or 0) - float(custom_fund.spent or 0)
    elif fund_type == "household":
        available_fund = family.household_fund_budget - family.household_fund_spent
    else:
        available_fund = family.food_fund_budget - family.food_fund_spent
    if receipt_total > max(available_fund, 0.0) + 0.005:
        return RedirectResponse(url="/?tab=shopping&fund_error=insufficient_receipt_fund", status_code=303)
    if not _claim_budget_operation(
        db, user.family_id, user.id,
        f"{operation_key}-{fund_type}" if operation_key else "",
        "shopping_receipt_close",
    ):
        return RedirectResponse(url="/?tab=shopping", status_code=303)
    # Atomically recheck and debit the selected fund to prevent concurrent overspending.
    if custom_fund:
        changed = db.query(models.ShoppingFund).filter(
            models.ShoppingFund.id == custom_fund.id,
            models.ShoppingFund.family_id == user.family_id,
            models.ShoppingFund.is_active == True,
            models.ShoppingFund.budget - models.ShoppingFund.spent >= receipt_total - 0.005,
        ).update({
            models.ShoppingFund.spent: models.ShoppingFund.spent + receipt_total,
        }, synchronize_session=False)
    elif fund_type == "household":
        changed = db.query(models.Family).filter(
            models.Family.id == user.family_id,
            models.Family.household_fund_budget - models.Family.household_fund_spent >= receipt_total - 0.005,
        ).update({
            models.Family.household_fund_spent: models.Family.household_fund_spent + receipt_total,
        }, synchronize_session=False)
    else:
        changed = db.query(models.Family).filter(
            models.Family.id == user.family_id,
            models.Family.food_fund_budget - models.Family.food_fund_spent >= receipt_total - 0.005,
        ).update({
            models.Family.food_fund_spent: models.Family.food_fund_spent + receipt_total,
        }, synchronize_session=False)
    if changed != 1:
        db.rollback()
        return RedirectResponse(url="/?tab=shopping&fund_error=insufficient_receipt_fund", status_code=303)
    db.add(models.PurchaseReceipt(
        family_id=user.family_id, user_name=user.display_name, fund_type=fund_type,
        total_amount=receipt_total, items_json=json.dumps(items_payload, ensure_ascii=False), created_at=now_dt
    ))
    for it in bought_items:
        db.delete(it)
    db.commit()
    return RedirectResponse(url="/?tab=shopping", status_code=303)


@app.post("/budget/close_month_distribute")
async def close_month_distribute(request: Request, db: Session = Depends(database.get_db)):
    user = get_current_user(request, db)
    if not user:
        return RedirectResponse(url="/", status_code=303)
    _lock_family_budget(db, user.family_id)
    family = db.query(models.Family).filter(models.Family.id == user.family_id).first()
    if not family:
        return RedirectResponse(url="/?tab=budget", status_code=303)

    # A close remains reversible until explicitly undone or superseded.
    active_close = db.query(models.PeriodCloseSnapshot).filter(
        models.PeriodCloseSnapshot.family_id == family.id,
        models.PeriodCloseSnapshot.is_active == True
    ).order_by(models.PeriodCloseSnapshot.id.desc()).first()
    if active_close:
        return RedirectResponse(url="/?tab=budget&close_error=already_closed", status_code=303)

    income_status = get_salary_cycle_status(db, family.id, family.current_period or get_current_period_label())
    if income_status["missing"]:
        return RedirectResponse(url="/?tab=budget&close_error=income_pending", status_code=303)

    form = await request.form()
    operation_key = (form.get("operation_key", "") or "").strip()
    cars = db.query(models.CarProfile).filter(
        models.CarProfile.family_id == family.id
    ).order_by(models.CarProfile.id.asc()).all()
    car = cars[0] if cars else None
    transactions = db.query(models.Transaction).filter(
        models.Transaction.family_id == family.id,
        models.Transaction.is_archived == False,
        models.Transaction.is_personal == False,
    ).all()
    banks = db.query(models.PiggyBank).filter(models.PiggyBank.family_id == family.id).all()
    mandatory_payments = db.query(models.MandatoryPayment).filter(
        models.MandatoryPayment.family_id == family.id,
        models.MandatoryPayment.is_shared == True,
    ).all()

    # Reject unknown or inaccessible destinations before claiming the one-use key
    # or changing any balance. This prevents a malformed form from silently
    # leaving a stale fund balance in the next period.
    fund_targets = {
        "food": max(family.food_fund_budget - family.food_fund_spent, 0.0),
        "household": max(family.household_fund_budget - family.household_fund_spent, 0.0),
        "auto": sum(max(item.maintenance_fund or 0.0, 0.0) for item in cars),
    }
    for fund_key, remaining in fund_targets.items():
        target = str(form.get(f"target_{fund_key}", "keep_next") or "keep_next").strip()
        if target in {"keep_next", "keep_category"}:
            continue
        match = re.fullmatch(r"bank_(\d+)", target)
        bank = next((item for item in banks if match and item.id == int(match.group(1))), None)
        if not bank or not can_user_see(bank, user.id) or not bank.is_shared:
            return RedirectResponse(
                url="/?tab=budget&close_error=invalid_target", status_code=303
            )

    if not _claim_budget_operation(
        db, user.family_id, user.id, operation_key, "period_close"
    ):
        return RedirectResponse(url="/?tab=budget&close_error=already_closed", status_code=303)

    snapshot = {
        "family": {
            "current_period": family.current_period,
            "food_fund_budget": family.food_fund_budget,
            "food_fund_spent": family.food_fund_spent,
            "household_fund_budget": family.household_fund_budget,
            "household_fund_spent": family.household_fund_spent,
        },
        "car": ({
            "id": car.id,
            "maintenance_fund": car.maintenance_fund,
            "fuel_spent_month": car.fuel_spent_month,
        } if car else None),
        "cars": [
            {
                "id": item.id,
                "maintenance_fund": item.maintenance_fund,
                "fuel_spent_month": item.fuel_spent_month,
            }
            for item in cars
        ],
        "banks": [{"id": b.id, "current_amount": b.current_amount} for b in banks if b.is_shared],
        "mandatory": [{"id": mp.id, "is_paid_this_month": bool(mp.is_paid_this_month)} for mp in mandatory_payments],
        "transactions": [
            {"id": t.id, "is_archived": bool(t.is_archived), "period_label": t.period_label}
            for t in transactions
        ],
    }
    previous_period = family.current_period or get_current_period_label()
    next_period = get_next_period_label(previous_period, family.budget_close_day or 9)
    close_record = models.PeriodCloseSnapshot(
        family_id=family.id,
        previous_period=previous_period,
        next_period=next_period,
        snapshot_json=json.dumps(snapshot, ensure_ascii=False),
        is_active=True,
        created_at=realtime.now_msk(),
    )
    db.add(close_record)

    sources = [
        ("food", max(family.food_fund_budget - family.food_fund_spent, 0.0)),
        ("household", max(family.household_fund_budget - family.household_fund_spent, 0.0)),
        ("auto", sum(max(item.maintenance_fund or 0.0, 0.0) for item in cars)),
    ]
    for key, rem in sources:
        if rem <= 0:
            # Close the previous period's fund counters even when the fund was
            # fully spent or overspent. Otherwise an old negative remainder
            # would leak into the next period and distort its available balance.
            if key == "food":
                family.food_fund_budget = 0.0
                family.food_fund_spent = 0.0
            elif key == "household":
                family.household_fund_budget = 0.0
                family.household_fund_spent = 0.0
            continue
        target = form.get(f"target_{key}", "keep_next")
        if target == "keep_category":
            # Carry only the unspent remainder forward; reset the previous
            # period's spent counter so new expenses are not counted twice.
            if key == "food":
                family.food_fund_budget = rem
                family.food_fund_spent = 0.0
            elif key == "household":
                family.household_fund_budget = rem
                family.household_fund_spent = 0.0
            continue
        if target.startswith("bank_"):
            try:
                bid = int(target.replace("bank_", "", 1))
            except ValueError:
                bid = 0
            bank = db.query(models.PiggyBank).filter(
                models.PiggyBank.id == bid,
                models.PiggyBank.family_id == family.id
            ).first() if bid > 0 else None
            if bank and (not can_user_see(bank, user.id) or not bank.is_shared):
                bank = None
            if bank:
                bank.current_amount += rem
                _record_piggy_operation(
                    db, bank, user, "deposit", rem,
                    f"Перенос остатка фонда при закрытии периода ({key})",
                )
                if key == "food":
                    family.food_fund_budget = 0.0
                    family.food_fund_spent = 0.0
                elif key == "household":
                    family.household_fund_budget = 0.0
                    family.household_fund_spent = 0.0
                elif key == "auto":
                    for item in cars:
                        item.maintenance_fund = 0.0
            else:
                target = "keep_next"
        if target == "keep_next":
            if key == "food":
                family.food_fund_budget = rem
                family.food_fund_spent = 0.0
            elif key == "household":
                family.household_fund_budget = rem
                family.household_fund_spent = 0.0

    for transaction in transactions:
        transaction.is_archived = True
        if not transaction.period_label:
            transaction.period_label = previous_period
    for payment in mandatory_payments:
        payment.is_paid_this_month = False
    for item in cars:
        item.fuel_spent_month = 0.0
    family.current_period = next_period
    # Store the exact post-close state. Reopening is safe only while no new
    # financial activity has changed the balances or period since this snapshot.
    db.flush()
    snapshot["post_close_state"] = _budget_close_state(db, family)
    close_record.snapshot_json = json.dumps(snapshot, ensure_ascii=False)
    db.commit()
    return RedirectResponse(url="/?tab=budget&period_closed=1", status_code=303)


@app.post("/budget/reopen_period")
def reopen_budget_period(request: Request, db: Session = Depends(database.get_db)):
    user = get_current_user(request, db)
    if not user:
        return RedirectResponse(url="/", status_code=303)
    _lock_family_budget(db, user.family_id)
    close_record = db.query(models.PeriodCloseSnapshot).filter(
        models.PeriodCloseSnapshot.family_id == user.family_id,
        models.PeriodCloseSnapshot.is_active == True
    ).order_by(models.PeriodCloseSnapshot.id.desc()).first()
    if not close_record:
        return RedirectResponse(url="/?tab=budget", status_code=303)

    try:
        snapshot = json.loads(close_record.snapshot_json or "{}")
        family_state = snapshot["family"]
        family = db.query(models.Family).filter(
            models.Family.id == user.family_id
        ).first()
        if not family:
            raise ValueError("Family not found")

        post_close_state = snapshot.get("post_close_state")
        if not isinstance(post_close_state, dict):
            return RedirectResponse(
                url="/?tab=budget&err=" + quote(
                    "Нельзя безопасно отменить это старое закрытие: контрольный снимок не содержит состояния после закрытия. Данные не изменены."
                ),
                status_code=303,
            )
        current_close_state = _budget_close_state(db, family)
        if "cars" not in post_close_state:
            # Older snapshots only knew about the family's first car. Preserve
            # safe reopening for those snapshots, but refuse if extra cars now
            # exist because their balances were not captured at close time.
            if len(current_close_state.get("cars", [])) > 1:
                return RedirectResponse(
                    url="/?tab=budget&err=" + quote(
                        "Это закрытие создано до поддержки нескольких автомобилей. Отмена небезопасна, потому что снимок не содержит фонды всех машин."
                    ),
                    status_code=303,
                )
            current_close_state.pop("cars", None)
        if current_close_state != post_close_state:
            return RedirectResponse(
                url="/?tab=budget&err=" + quote(
                    "После закрытия уже изменились финансовые данные. Отмена остановлена, чтобы не потерять новые операции или пополнения."
                ),
                status_code=303,
            )

        family.current_period = family_state["current_period"]
        family.food_fund_budget = family_state["food_fund_budget"]
        family.food_fund_spent = family_state["food_fund_spent"]
        family.household_fund_budget = family_state["household_fund_budget"]
        family.household_fund_spent = family_state["household_fund_spent"]

        car_states = snapshot.get("cars")
        if car_states is not None:
            restore_car_states = car_states
        else:
            # Backward compatibility with snapshots created before multi-car support.
            legacy_car_state = snapshot.get("car")
            restore_car_states = [legacy_car_state] if legacy_car_state else []
        car_ids = [item["id"] for item in restore_car_states]
        cars_by_id = {
            car.id: car for car in db.query(models.CarProfile).filter(
                models.CarProfile.family_id == user.family_id,
                models.CarProfile.id.in_(car_ids or [-1]),
            ).all()
        }
        for car_state in restore_car_states:
            car = cars_by_id.get(car_state["id"])
            if car:
                car.maintenance_fund = car_state["maintenance_fund"]
                car.fuel_spent_month = car_state["fuel_spent_month"]

        bank_states = snapshot.get("banks", [])
        banks_by_id = {
            bank.id: bank for bank in db.query(models.PiggyBank).filter(
                models.PiggyBank.family_id == user.family_id,
                models.PiggyBank.id.in_([item["id"] for item in bank_states] or [-1]),
            ).all()
        }
        for item in bank_states:
            bank = banks_by_id.get(item["id"])
            if bank:
                restored_amount = float(item["current_amount"])
                current_amount = float(bank.current_amount or 0.0)
                if abs(current_amount - restored_amount) > 0.005:
                    delta = abs(current_amount - restored_amount)
                    bank.current_amount = restored_amount
                    _record_piggy_operation(
                        db, bank, user,
                        "withdrawal" if current_amount > restored_amount else "deposit",
                        delta,
                        "Отмена переноса при отмене закрытия периода",
                    )
                else:
                    bank.current_amount = restored_amount

        mandatory_states = snapshot.get("mandatory", [])
        payments_by_id = {
            payment.id: payment for payment in db.query(models.MandatoryPayment).filter(
                models.MandatoryPayment.family_id == user.family_id,
                models.MandatoryPayment.id.in_([item["id"] for item in mandatory_states] or [-1]),
            ).all()
        }
        for item in mandatory_states:
            payment = payments_by_id.get(item["id"])
            if payment:
                payment.is_paid_this_month = item["is_paid_this_month"]

        transaction_states = snapshot.get("transactions", [])
        transactions_by_id = {
            transaction.id: transaction for transaction in db.query(models.Transaction).filter(
                models.Transaction.family_id == user.family_id,
                models.Transaction.id.in_([item["id"] for item in transaction_states] or [-1]),
            ).all()
        }
        for item in transaction_states:
            transaction = transactions_by_id.get(item["id"])
            if transaction:
                transaction.is_archived = item["is_archived"]
                transaction.period_label = item["period_label"]

        close_record.is_active = False
        db.commit()
    except (KeyError, TypeError, ValueError, json.JSONDecodeError):
        db.rollback()
        return RedirectResponse(url="/?tab=budget&close_error=restore_failed", status_code=303)
    return RedirectResponse(url="/?tab=budget&period_reopened=1", status_code=303)

@app.post("/recipe/delete/{recipe_id}")
def delete_recipe(recipe_id: int, request: Request, db: Session = Depends(database.get_db)):
    user = get_current_user(request, db)
    if not user or not user.show_recipes:
        return RedirectResponse(url="/?tab=settings&err=module_access_disabled", status_code=303)
    if not user:
        return RedirectResponse(url="/", status_code=303)
    rec = db.query(models.Recipe).filter(models.Recipe.id == recipe_id, models.Recipe.family_id == user.family_id).first()
    if rec and can_user_see(rec, user.id):
        # Название приватного рецепта нельзя переносить в семейный план.
        preserved_title = rec.title if rec.is_shared else ""
        for plan in db.query(models.WeeklyMealPlan).filter(
            models.WeeklyMealPlan.family_id == user.family_id,
            models.WeeklyMealPlan.recipe_id == rec.id
        ).all():
            plan.custom_title = preserved_title
            plan.recipe_id = None
        for plan in db.query(models.DatedMealPlan).filter(
            models.DatedMealPlan.family_id == user.family_id,
            models.DatedMealPlan.recipe_id == rec.id
        ).all():
            plan.custom_title = preserved_title
            plan.recipe_id = None
        db.delete(rec)
        db.commit()
    return RedirectResponse(url="/?tab=shopping", status_code=303)

@app.post("/mealplan/set")
def set_mealplan_cell(request: Request, day_index: int = Form(...), meal_type: str = Form(...), recipe_id: int = Form(0), custom_title: str = Form(""), db: Session = Depends(database.get_db)):
    user = get_current_user(request, db)
    if not user or not user.show_recipes:
        return RedirectResponse(url="/?tab=settings&err=module_access_disabled", status_code=303)
    if not user:
        return RedirectResponse(url="/", status_code=303)
    if day_index not in range(7) or meal_type not in ("breakfast", "lunch", "dinner") or recipe_id < 0:
        return RedirectResponse(url="/?tab=shopping", status_code=303)
    recipe = None
    if recipe_id > 0:
        recipe = db.query(models.Recipe).filter(
            models.Recipe.id == recipe_id,
            models.Recipe.family_id == user.family_id
        ).first()
        if not recipe or not can_user_see(recipe, user.id):
            return RedirectResponse(url="/?tab=shopping", status_code=303)
    row = db.query(models.WeeklyMealPlan).filter(
        models.WeeklyMealPlan.family_id == user.family_id,
        models.WeeklyMealPlan.day_index == day_index,
        models.WeeklyMealPlan.meal_type == meal_type
    ).first()
    if not row:
        row = models.WeeklyMealPlan(family_id=user.family_id, day_index=day_index, meal_type=meal_type)
        db.add(row)
    row.recipe_id = recipe.id if recipe else None
    row.custom_title = custom_title.strip()
    db.commit()
    return RedirectResponse(url="/?tab=shopping", status_code=303)

@app.post("/mealplan/move")
def move_mealplan_cell(
    request: Request,
    source_day: int = Form(...),
    source_meal: str = Form(...),
    target_day: int = Form(...),
    target_meal: str = Form(...),
    db: Session = Depends(database.get_db),
):
    user = get_current_user(request, db)
    if not user or not user.show_recipes:
        return RedirectResponse(url="/?tab=settings&err=module_access_disabled", status_code=303)
    if not user:
        return RedirectResponse(url="/", status_code=303)
    valid_meals = ("breakfast", "lunch", "dinner")
    if (
        source_day not in range(7) or target_day not in range(7)
        or source_meal not in valid_meals or target_meal not in valid_meals
        or (source_day == target_day and source_meal == target_meal)
    ):
        return RedirectResponse(url="/?tab=shopping", status_code=303)

    source = db.query(models.WeeklyMealPlan).filter(
        models.WeeklyMealPlan.family_id == user.family_id,
        models.WeeklyMealPlan.day_index == source_day,
        models.WeeklyMealPlan.meal_type == source_meal,
    ).first()
    if not source or not (source.recipe_id or (source.custom_title or "").strip()):
        return RedirectResponse(url="/?tab=shopping", status_code=303)

    target = db.query(models.WeeklyMealPlan).filter(
        models.WeeklyMealPlan.family_id == user.family_id,
        models.WeeklyMealPlan.day_index == target_day,
        models.WeeklyMealPlan.meal_type == target_meal,
    ).first()
    # Не перезаписываем блюдо в целевой ячейке: пользователь может сохранить его отдельно.
    if target and (target.recipe_id or (target.custom_title or "").strip()):
        return RedirectResponse(url="/?tab=shopping", status_code=303)

    if not target:
        target = models.WeeklyMealPlan(
            family_id=user.family_id,
            day_index=target_day,
            meal_type=target_meal,
        )
        db.add(target)
    target.recipe_id = source.recipe_id
    target.custom_title = source.custom_title
    db.delete(source)
    db.commit()
    return RedirectResponse(url="/?tab=shopping", status_code=303)


@app.post("/mealplan/move_to_date")
def move_mealplan_to_date(
    request: Request,
    source_day: int = Form(...),
    source_meal: str = Form(...),
    target_date: str = Form(...),
    db: Session = Depends(database.get_db),
):
    user = get_current_user(request, db)
    if not user or not user.show_recipes:
        return RedirectResponse(url="/?tab=settings&err=module_access_disabled", status_code=303)
    if source_day not in range(7) or source_meal not in ("breakfast", "lunch", "dinner"):
        return RedirectResponse(url="/?tab=shopping", status_code=303)
    try:
        parsed_target = datetime.strptime(target_date, "%Y-%m-%d").date()
    except (TypeError, ValueError):
        return RedirectResponse(url="/?tab=shopping", status_code=303)
    today = realtime.now_msk().date()
    current_week_start = today - timedelta(days=today.weekday())
    max_plan_date = current_week_start + timedelta(days=370)
    if parsed_target < current_week_start or parsed_target > max_plan_date:
        return RedirectResponse(url="/?tab=shopping", status_code=303)

    source = db.query(models.WeeklyMealPlan).filter(
        models.WeeklyMealPlan.family_id == user.family_id,
        models.WeeklyMealPlan.day_index == source_day,
        models.WeeklyMealPlan.meal_type == source_meal,
    ).first()
    if not source or not (source.recipe_id or (source.custom_title or "").strip()):
        return RedirectResponse(url="/?tab=shopping", status_code=303)

    recipe = None
    if source.recipe_id:
        recipe = db.query(models.Recipe).filter(
            models.Recipe.id == source.recipe_id,
            models.Recipe.family_id == user.family_id,
        ).first()
        if not recipe or not can_user_see(recipe, user.id):
            return RedirectResponse(url="/?tab=shopping", status_code=303)

    occupied = db.query(models.DatedMealPlan).filter(
        models.DatedMealPlan.family_id == user.family_id,
        models.DatedMealPlan.plan_date == target_date,
        models.DatedMealPlan.meal_type == source_meal,
    ).first()
    if occupied:
        return RedirectResponse(url="/?tab=shopping&err=meal_slot_occupied", status_code=303)

    db.add(models.DatedMealPlan(
        family_id=user.family_id,
        plan_date=target_date,
        meal_type=source_meal,
        recipe_id=recipe.id if recipe else None,
        custom_title=source.custom_title,
    ))
    db.delete(source)
    db.commit()
    return_week = parsed_target - timedelta(days=parsed_target.weekday())
    return RedirectResponse(
        url=f"/?tab=shopping&meal_week={return_week.strftime('%Y-%m-%d')}#subtab-mealplan",
        status_code=303,
    )


@app.post("/mealplan/clear")
def clear_mealplan_cell(request: Request, day_index: int = Form(...), meal_type: str = Form(...), db: Session = Depends(database.get_db)):
    user = get_current_user(request, db)
    if not user or not user.show_recipes:
        return RedirectResponse(url="/?tab=settings&err=module_access_disabled", status_code=303)
    if not user:
        return RedirectResponse(url="/", status_code=303)
    if day_index not in range(7) or meal_type not in ("breakfast", "lunch", "dinner"):
        return RedirectResponse(url="/?tab=shopping", status_code=303)
    row = db.query(models.WeeklyMealPlan).filter(
        models.WeeklyMealPlan.family_id == user.family_id,
        models.WeeklyMealPlan.day_index == day_index,
        models.WeeklyMealPlan.meal_type == meal_type,
    ).first()
    if row:
        db.delete(row)
        db.commit()
    return RedirectResponse(url="/?tab=shopping", status_code=303)


@app.post("/mealplan/date/delete/{plan_id}")
def delete_dated_mealplan(plan_id: int, request: Request, db: Session = Depends(database.get_db)):
    user = get_current_user(request, db)
    if not user or not user.show_recipes:
        return RedirectResponse(url="/?tab=settings&err=module_access_disabled", status_code=303)
    if not user:
        return RedirectResponse(url="/", status_code=303)
    row = db.query(models.DatedMealPlan).filter(
        models.DatedMealPlan.id == plan_id,
        models.DatedMealPlan.family_id == user.family_id,
    ).first()
    if row:
        db.delete(row)
        db.commit()
    return RedirectResponse(url="/?tab=shopping", status_code=303)


@app.post("/mealplan/date/set")
def set_dated_mealplan(
    request: Request,
    plan_date: str = Form(...),
    meal_type: str = Form("dinner"),
    recipe_id: int = Form(0),
    custom_title: str = Form(""),
    plan_id: int = Form(0),
    db: Session = Depends(database.get_db)
):
    user = get_current_user(request, db)
    if not user or not user.show_recipes:
        return RedirectResponse(url="/?tab=settings&err=module_access_disabled", status_code=303)
    if not user:
        return RedirectResponse(url="/", status_code=303)
    try:
        parsed_plan_date = datetime.strptime(plan_date, "%Y-%m-%d").date()
    except (TypeError, ValueError):
        return RedirectResponse(url="/?tab=shopping", status_code=303)
    today = realtime.now_msk().date()
    current_week_start = today - timedelta(days=today.weekday())
    max_plan_date = current_week_start + timedelta(days=370)
    if parsed_plan_date < current_week_start or parsed_plan_date > max_plan_date:
        return RedirectResponse(url="/?tab=shopping", status_code=303)
    if meal_type not in ("breakfast", "lunch", "dinner"):
        return RedirectResponse(url="/?tab=shopping", status_code=303)
    recipe = None
    if recipe_id > 0:
        recipe = db.query(models.Recipe).filter(
            models.Recipe.id == recipe_id,
            models.Recipe.family_id == user.family_id
        ).first()
        if not recipe or not can_user_see(recipe, user.id):
            return RedirectResponse(url="/?tab=shopping", status_code=303)
    if not recipe and not custom_title.strip():
        return RedirectResponse(url="/?tab=shopping", status_code=303)
    row = None
    if plan_id > 0:
        row = db.query(models.DatedMealPlan).filter(
            models.DatedMealPlan.id == plan_id,
            models.DatedMealPlan.family_id == user.family_id,
        ).first()
        if not row:
            return RedirectResponse(url="/?tab=shopping", status_code=303)
    conflict = db.query(models.DatedMealPlan).filter(
        models.DatedMealPlan.family_id == user.family_id,
        models.DatedMealPlan.plan_date == plan_date,
        models.DatedMealPlan.meal_type == meal_type,
    )
    if plan_id > 0:
        conflict = conflict.filter(models.DatedMealPlan.id != plan_id)
    if conflict.first():
        return RedirectResponse(url="/?tab=shopping", status_code=303)
    if not row:
        row = models.DatedMealPlan(family_id=user.family_id, plan_date=plan_date, meal_type=meal_type)
        db.add(row)
    row.plan_date = plan_date
    row.meal_type = meal_type
    row.recipe_id = recipe.id if recipe else None
    row.custom_title = custom_title.strip()
    db.commit()
    return_week = datetime.strptime(plan_date, "%Y-%m-%d").date()
    return_week -= timedelta(days=return_week.weekday())
    return RedirectResponse(url=f"/?tab=shopping&meal_week={return_week.strftime('%Y-%m-%d')}#subtab-mealplan", status_code=303)


# --- АПТЕЧКА, ЗАПИСЬ К ВРАЧУ, ЧЕКАПЫ И СИСТЕМА ХРАНЕНИЯ ВЕЩЕЙ ---
def _build_treatment_schedule(start_date, duration_days, doses_per_day, meal_relation, breakfast_time, lunch_time, dinner_time, now_dt):
    """Build a local-time reminder plan; user reviews it against the prescription."""
    meals = []
    for value in (breakfast_time, lunch_time, dinner_time):
        parsed = datetime.strptime(value, "%H:%M").time()
        meals.append(parsed.hour * 60 + parsed.minute)
    if not (meals[0] < meals[1] < meals[2]):
        raise ValueError("meal times must be increasing")
    if doses_per_day <= 3:
        anchors = {1: [meals[0]], 2: [meals[0], meals[2]], 3: meals}[doses_per_day]
    else:
        anchors = [round(7 * 60 + i * (15 * 60) / max(1, doses_per_day - 1)) for i in range(doses_per_day)]
    offset = {"before": -30, "with": 0, "after": 30, "fasting": -60}[meal_relation]
    schedule = []
    for day in range(duration_days):
        current_date = start_date + timedelta(days=day)
        for anchor in anchors:
            minute = max(0, min(23 * 60 + 59, int(anchor + offset)))
            planned = datetime.combine(current_date, datetime.min.time()) + timedelta(minutes=minute)
            if planned >= now_dt:
                schedule.append(planned)
    return sorted(schedule)


@app.post("/health/treatment/add")
def add_treatment_course(
    request: Request, patient_name: str = Form(...), medicine_name: str = Form(...),
    dosage: str = Form(...), interval_hours: float = Form(6.0), last_temp: str = Form(""),
    duration_days: int = Form(10), doses_per_day: int = Form(3),
    meal_relation: str = Form("with"), breakfast_time: str = Form("08:00"),
    lunch_time: str = Form("13:00"), dinner_time: str = Form("19:00"),
    start_date: str = Form(""), reminder_interval_minutes: int = Form(30),
    db: Session = Depends(database.get_db)
):
    user = get_current_user(request, db)
    if not user or not user.show_health:
        return RedirectResponse(url="/?tab=settings&err=health_access_disabled", status_code=303)
    clean_patient = (patient_name or "").strip()
    clean_medicine = (medicine_name or "").strip()
    clean_dosage = (dosage or "").strip()
    if not (
        clean_patient and len(clean_patient) <= 80 and clean_medicine and len(clean_medicine) <= 120
        and clean_dosage and len(clean_dosage) <= 80
        and 1 <= duration_days <= 365 and 1 <= doses_per_day <= 8
        and meal_relation in {"before", "with", "after", "fasting"}
        and reminder_interval_minutes in {10, 15, 30, 60, 120}
        and math.isfinite(interval_hours) and 0 < interval_hours <= 720
    ):
        return RedirectResponse(url="/?tab=health&err=invalid_treatment_course", status_code=303)
    try:
        now_dt = realtime.now_msk()
        start_day = datetime.strptime(start_date, "%Y-%m-%d").date() if start_date else now_dt.date()
        if start_day < now_dt.date() or start_day > now_dt.date() + timedelta(days=30):
            raise ValueError("invalid course start date")
        schedule = _build_treatment_schedule(
            start_day, duration_days, doses_per_day, meal_relation,
            breakfast_time, lunch_time, dinner_time, now_dt
        )
    except (TypeError, ValueError):
        return RedirectResponse(url="/?tab=health&err=invalid_treatment_schedule", status_code=303)
    if not schedule:
        return RedirectResponse(url="/?tab=health&err=empty_treatment_schedule", status_code=303)
    effective_interval = max(0.25, (schedule[1] - schedule[0]).total_seconds() / 3600) if len(schedule) > 1 else 24.0
    course = models.ActiveTreatmentCourse(
        family_id=user.family_id, created_by_user_id=user.id,
        patient_user_id=resolve_health_patient_id(db, user.family_id, clean_patient),
        patient_name=clean_patient, medicine_name=clean_medicine, dosage=clean_dosage,
        interval_hours=effective_interval, next_dose_at=schedule[0],
        last_temp=(last_temp or "").strip(), course_start_at=datetime.combine(start_day, datetime.min.time()),
        duration_days=duration_days, doses_per_day=doses_per_day, meal_relation=meal_relation,
        schedule_json=json.dumps([item.strftime("%Y-%m-%dT%H:%M:%S") for item in schedule]),
        next_dose_index=0, reminder_interval_minutes=reminder_interval_minutes,
        pending_dose_at=None, reminder_count=0, is_active=True,
    )
    db.add(course)
    db.commit()
    return RedirectResponse(url="/?tab=health&course_created=1", status_code=303)


@app.post("/health/treatment/dose/{tr_id}")
def give_treatment_dose(
    tr_id: int, request: Request, temp: str = Form(""), return_tab: str = Form("health"),
    confirm_dose: str = Form(""), db: Session = Depends(database.get_db)
):
    user = get_current_user(request, db)
    if not user or not user.show_health:
        return RedirectResponse(url="/?tab=settings&err=health_access_disabled", status_code=303)
    tr = db.query(models.ActiveTreatmentCourse).filter(
        models.ActiveTreatmentCourse.id == tr_id,
        models.ActiveTreatmentCourse.family_id == user.family_id
    ).first()
    if tr and can_manage_health_record(tr, user) and tr.is_active:
        try:
            schedule = json.loads(tr.schedule_json or "[]")
        except (TypeError, ValueError):
            schedule = []
        if schedule and confirm_dose != "yes":
            target_tab = return_tab if return_tab in {"today", "health"} else "health"
            return RedirectResponse(url=f"/?tab={target_tab}&err=confirm_required", status_code=303)
        if schedule:
            now_dt = realtime.now_msk()
            # Do not let an early tap or a duplicate form submission consume the next dose.
            if tr.pending_dose_at is None and (tr.next_dose_at is None or tr.next_dose_at > now_dt):
                target_tab = return_tab if return_tab in {"today", "health"} else "health"
                return RedirectResponse(url=f"/?tab={target_tab}&err=dose_not_due", status_code=303)
            index = max(0, int(tr.next_dose_index or 0))
            try:
                history = json.loads(tr.logs_json or "[]")
            except (TypeError, ValueError):
                history = []
            if not isinstance(history, list):
                history = []
            if index >= len(schedule):
                tr.is_active = False
                tr.next_dose_at = None
                tr.pending_dose_at = None
                db.commit()
                target_tab = return_tab if return_tab in {"today", "health"} else "health"
                return RedirectResponse(url=f"/?tab={target_tab}", status_code=303)
            history.append({
                "dose_index": index,
                "scheduled_at": schedule[index] if index < len(schedule) else "",
                "confirmed_at": realtime.now_msk().strftime("%Y-%m-%dT%H:%M:%S"),
                "status": "confirmed",
            })
            tr.logs_json = json.dumps(history[-1000:], ensure_ascii=False)
            tr.next_dose_index = index + 1
            tr.pending_dose_at = None
            tr.reminder_count = 0
            if tr.next_dose_index >= len(schedule):
                tr.is_active = False
                tr.next_dose_at = None
            else:
                tr.next_dose_at = datetime.strptime(schedule[tr.next_dose_index], "%Y-%m-%dT%H:%M:%S")
        else:
            tr.next_dose_at = realtime.now_msk() + timedelta(hours=tr.interval_hours)
        if temp.strip():
            tr.last_temp = temp.strip()
        db.commit()
    target_tab = return_tab if return_tab in {"today", "health"} else "health"
    return RedirectResponse(url=f"/?tab={target_tab}", status_code=303)

@app.post("/health/treatment/stop/{tr_id}")
def stop_treatment_course(tr_id: int, request: Request, db: Session = Depends(database.get_db)):
    user = get_current_user(request, db)
    if not user or not user.show_health:
        return RedirectResponse(url="/?tab=settings&err=health_access_disabled", status_code=303)
    tr = db.query(models.ActiveTreatmentCourse).filter(models.ActiveTreatmentCourse.id == tr_id, models.ActiveTreatmentCourse.family_id == user.family_id).first()
    if tr and can_manage_health_record(tr, user):
        tr.is_active = False
        # A stopped course must not leave a due time or a pending repeat reminder behind.
        tr.next_dose_at = None
        tr.pending_dose_at = None
        db.commit()
    return RedirectResponse(url="/?tab=health", status_code=303)

@app.post("/health/med/add")
def add_medicine_item(request: Request, name: str = Form(...), category: str = Form("Прочее"), expiry_date: str = Form(""), quantity_note: str = Form(""), db: Session = Depends(database.get_db)):
    user = get_current_user(request, db)
    if not user or not user.show_health:
        return RedirectResponse(url="/?tab=settings&err=health_access_disabled", status_code=303)
    if user and user.show_health and name.strip():
        db.add(models.MedicineCabinetItem(family_id=user.family_id, name=name.strip(), category=category, expiry_date=normalize_expiry_date(expiry_date), quantity_note=quantity_note.strip()))
        db.commit()
    return RedirectResponse(url="/?tab=health", status_code=303)

@app.post("/health/med/to_shop/{med_id}")
def medicine_to_shopping(med_id: int, request: Request, db: Session = Depends(database.get_db)):
    user = get_current_user(request, db)
    if not user or not user.show_health:
        return RedirectResponse(url="/?tab=settings&err=health_access_disabled", status_code=303)
    if not user.show_shopping:
        return RedirectResponse(url="/?tab=settings&err=module_access_disabled", status_code=303)
    med = db.query(models.MedicineCabinetItem).filter(models.MedicineCabinetItem.id == med_id, models.MedicineCabinetItem.family_id == user.family_id).first()
    if user and med:
        db.add(models.ShoppingItem(family_id=user.family_id, name=med.name, store_name="Аптека", is_base_basket=False))
        db.commit()
    return RedirectResponse(url="/?tab=shopping", status_code=303)

@app.post("/health/med/delete/{med_id}")
def delete_medicine_item(med_id: int, request: Request, db: Session = Depends(database.get_db)):
    user = get_current_user(request, db)
    if not user or not user.show_health:
        return RedirectResponse(url="/?tab=settings&err=health_access_disabled", status_code=303)
    med = db.query(models.MedicineCabinetItem).filter(models.MedicineCabinetItem.id == med_id, models.MedicineCabinetItem.family_id == user.family_id).first()
    if med:
        db.delete(med)
        db.commit()
    return RedirectResponse(url="/?tab=health", status_code=303)

@app.post("/health/visit/add")
def add_doctor_visit(request: Request, patient_name: str = Form(...), specialty: str = Form(...), clinic_place: str = Form(""), visit_at: str = Form(...), notes: str = Form(""), db: Session = Depends(database.get_db)):
    user = get_current_user(request, db)
    if not user or not user.show_health:
        return RedirectResponse(url="/?tab=settings&err=health_access_disabled", status_code=303)
    if user and user.show_health and patient_name.strip() and specialty.strip() and visit_at:
        try:
            datetime.strptime(visit_at, "%Y-%m-%dT%H:%M")
        except ValueError:
            return RedirectResponse(url="/?tab=health", status_code=303)
        dup = db.query(models.DoctorAppointment).filter(
            models.DoctorAppointment.family_id == user.family_id,
            models.DoctorAppointment.patient_name == patient_name.strip(),
            models.DoctorAppointment.specialty == specialty.strip(),
            models.DoctorAppointment.clinic_place == clinic_place.strip(),
            models.DoctorAppointment.visit_at == visit_at,
            models.DoctorAppointment.notes == notes.strip(),
            models.DoctorAppointment.is_completed == False
        ).first()
        if dup:
            return RedirectResponse(url="/?tab=health", status_code=303)

        db.add(models.DoctorAppointment(family_id=user.family_id, created_by_user_id=user.id,
            patient_user_id=resolve_health_patient_id(db, user.family_id, patient_name),
            patient_name=patient_name.strip(), specialty=specialty.strip(), clinic_place=clinic_place.strip(), visit_at=visit_at, notes=notes.strip()))
        db.commit()
    return RedirectResponse(url="/?tab=health", status_code=303)

@app.post("/health/visit/complete/{visit_id}")
def complete_doctor_visit(visit_id: int, request: Request, doctor_recommendations: str = Form(""), db: Session = Depends(database.get_db)):
    user = get_current_user(request, db)
    if not user or not user.show_health:
        return RedirectResponse(url="/?tab=settings&err=health_access_disabled", status_code=303)
    v = db.query(models.DoctorAppointment).filter(models.DoctorAppointment.id == visit_id, models.DoctorAppointment.family_id == user.family_id).first()
    if v and can_manage_health_record(v, user) and not v.is_completed:
        try:
            visit_dt = datetime.strptime(v.visit_at, "%Y-%m-%dT%H:%M")
        except (TypeError, ValueError):
            return RedirectResponse(url="/?tab=health", status_code=303)
        # Не разрешаем завершить приём раньше назначенного времени.
        if realtime.now_msk() >= visit_dt:
            v.is_completed = True
            v.doctor_recommendations = doctor_recommendations.strip()
            db.commit()
    return RedirectResponse(url="/?tab=health", status_code=303)

@app.post("/health/checkup/done")
def complete_checkup(request: Request, member_id: int = Form(...), checkup_code: str = Form(...), db: Session = Depends(database.get_db)):
    user = get_current_user(request, db)
    if not user or not user.show_health:
        return RedirectResponse(url="/?tab=settings&err=health_access_disabled", status_code=303)
    if user and user.show_health:
        clean_code = (checkup_code or "").strip()
        member = db.query(models.User).filter(
            models.User.id == member_id,
            models.User.family_id == user.family_id
        ).first()
        if member and clean_code and len(clean_code) <= 120:
            existing = db.query(models.CheckupHistory.id).filter(
                models.CheckupHistory.family_id == user.family_id,
                models.CheckupHistory.member_id == member.id,
                models.CheckupHistory.checkup_code == clean_code,
            ).first()
            if not existing:
                db.add(models.CheckupHistory(
                    family_id=user.family_id, member_id=member.id,
                    checkup_code=clean_code, completed_at=realtime.now_msk(),
                ))
                db.commit()
    return RedirectResponse(url="/?tab=health", status_code=303)

@app.post("/family/child/add")
def add_family_child(
    request: Request,
    name: str = Form(...),
    birth_date: str = Form(""),
    gender: str = Form(""),
    db: Session = Depends(database.get_db),
):
    user = get_current_user(request, db)
    if not user:
        return RedirectResponse(url="/", status_code=303)
    clean_name = (name or "").strip()
    if not clean_name or len(clean_name) > 60 or gender not in {"", "M", "F"}:
        return RedirectResponse(url="/?tab=family_growth&err=family_child_invalid", status_code=303)
    if birth_date:
        try:
            datetime.strptime(birth_date, "%Y-%m-%d")
        except ValueError:
            return RedirectResponse(url="/?tab=family_growth&err=family_birth_date_invalid", status_code=303)
    db.add(models.ChildProfile(
        family_id=user.family_id, name=clean_name, birth_date=birth_date,
        gender=gender, created_by_user_id=user.id
    ))
    db.commit()
    return RedirectResponse(url="/?tab=family_growth&ok_msg=child_added", status_code=303)


@app.post("/family/child/{child_id}/growth")
def add_child_growth_record(
    child_id: int,
    request: Request,
    measured_at: str = Form(...),
    height_cm: str = Form(""),
    weight_kg: str = Form(""),
    notes: str = Form(""),
    db: Session = Depends(database.get_db),
):
    user = get_current_user(request, db)
    if not user:
        return RedirectResponse(url="/", status_code=303)
    child = db.query(models.ChildProfile).filter(
        models.ChildProfile.id == child_id,
        models.ChildProfile.family_id == user.family_id
    ).first()
    if not child:
        return RedirectResponse(url="/?tab=family_growth&err=family_child_not_found", status_code=303)
    try:
        datetime.strptime(measured_at, "%Y-%m-%d")
        height = float(height_cm.replace(",", ".")) if height_cm.strip() else None
        weight = float(weight_kg.replace(",", ".")) if weight_kg.strip() else None
        if height is None and weight is None:
            raise ValueError("measurement required")
        if height is not None and not 30 <= height <= 230:
            raise ValueError("height out of range")
        if weight is not None and not 1 <= weight <= 250:
            raise ValueError("weight out of range")
    except (ValueError, TypeError):
        return RedirectResponse(url="/?tab=family_growth&err=family_measurement_invalid", status_code=303)
    db.add(models.ChildGrowthRecord(
        family_id=user.family_id, child_id=child.id, measured_at=measured_at,
        height_cm=height, weight_kg=weight, notes=(notes or "").strip()[:300],
        created_by_user_id=user.id
    ))
    db.commit()
    return RedirectResponse(url="/?tab=family_growth&ok_msg=growth_saved", status_code=303)


STORAGE_CATEGORIES = {
    "Сезонное", "Детское на вырост", "Документы / Техника",
    "Праздники / Декор", "Прочее",
}

@app.post("/storage/add")
def add_storage_item(request: Request, title: str = Form(...), category: str = Form("Сезонное"), location: str = Form(...), db: Session = Depends(database.get_db)):
    user = get_current_user(request, db)
    if not user or not user.show_storage:
        return RedirectResponse(url="/?tab=settings&err=module_access_disabled", status_code=303)
    clean_title, clean_location = (title or "").strip(), (location or "").strip()
    clean_category = (category or "Сезонное").strip()
    if user and clean_title and clean_location and len(clean_title) <= 200 and len(clean_location) <= 300 and clean_category in STORAGE_CATEGORIES:
        db.add(models.StorageItem(family_id=user.family_id, title=clean_title, category=clean_category, location=clean_location))
        db.commit()
    return RedirectResponse(url="/?tab=storage", status_code=303)

@app.post("/storage/edit/{item_id}")
def edit_storage_item(item_id: int, request: Request, title: str = Form(...), category: str = Form("Сезонное"), location: str = Form(...), db: Session = Depends(database.get_db)):
    user = get_current_user(request, db)
    if not user or not user.show_storage:
        return RedirectResponse(url="/?tab=settings&err=module_access_disabled", status_code=303)
    if not user:
        return RedirectResponse(url="/", status_code=303)
    item = db.query(models.StorageItem).filter(
        models.StorageItem.id == item_id,
        models.StorageItem.family_id == user.family_id,
    ).first()
    clean_title, clean_location = (title or "").strip(), (location or "").strip()
    clean_category = (category or "").strip()
    if item and clean_title and clean_location and len(clean_title) <= 200 and len(clean_location) <= 300 and clean_category in STORAGE_CATEGORIES:
        item.title, item.category, item.location = clean_title, clean_category, clean_location
        db.commit()
    return RedirectResponse(url="/?tab=storage", status_code=303)

@app.post("/storage/delete/{item_id}")
def delete_storage_item(item_id: int, request: Request, db: Session = Depends(database.get_db)):
    user = get_current_user(request, db)
    if not user or not user.show_storage:
        return RedirectResponse(url="/?tab=settings&err=module_access_disabled", status_code=303)
    if not user:
        return RedirectResponse(url="/", status_code=303)
    st = db.query(models.StorageItem).filter(models.StorageItem.id == item_id, models.StorageItem.family_id == user.family_id).first()
    if st:
        db.delete(st)
        db.commit()
    return RedirectResponse(url="/?tab=storage", status_code=303)

# --- ПЕРЕСЫЛКА СПИСКОВ ПОКУПОК, ИИ GIGACHAT И МАТРИЦА ПРАВ СЕМЬИ ---
@app.post("/shopping/import_from_chat/{msg_id}")
def import_list_from_chat(msg_id: int, request: Request, db: Session = Depends(database.get_db)):
    user = get_current_user(request, db)
    if not user or not user.show_shopping or not user.show_chat:
        return RedirectResponse(url="/?tab=settings&err=module_access_disabled", status_code=303)
    if not user:
        return RedirectResponse(url="/", status_code=303)
    msg = db.query(models.ChatMessage).filter(models.ChatMessage.id == msg_id, models.ChatMessage.family_id == user.family_id).first()
    msg_room = db.query(models.ChatRoom).filter(
        models.ChatRoom.id == msg.room_id,
        models.ChatRoom.family_id == user.family_id
    ).first() if msg else None
    if user and msg and can_access_chat_room(msg_room, user):
        cur_store = "Любой"
        for line in msg.text.splitlines():
            line = line.strip()
            if line.startswith("🏪 "):
                cur_store = line.replace("🏪 ", "").rstrip(":")
            elif line.startswith("• "):
                prod_name = line[2:].split("(")[0].strip()
                if prod_name:
                    db.add(models.ShoppingItem(family_id=user.family_id, name=prod_name, store_name=cur_store, is_base_basket=False))
        db.commit()
    return RedirectResponse(url="/?tab=shopping", status_code=303)

@app.post("/chat/forward_list/{msg_id}")
async def forward_list_to_spouse(msg_id: int, request: Request, target_user_id: int = Form(...), db: Session = Depends(database.get_db)):
    user = get_current_user(request, db)
    if not user or not user.show_chat:
        return RedirectResponse(url="/?tab=settings&err=module_access_disabled", status_code=303)
    if not user:
        return RedirectResponse(url="/", status_code=303)
    orig = db.query(models.ChatMessage).filter(models.ChatMessage.id == msg_id, models.ChatMessage.family_id == user.family_id).first()
    orig_room = db.query(models.ChatRoom).filter(
        models.ChatRoom.id == orig.room_id,
        models.ChatRoom.family_id == user.family_id
    ).first() if orig else None
    if not can_access_chat_room(orig_room, user):
        orig = None
    target_user = db.query(models.User).filter(
        models.User.id == target_user_id,
        models.User.family_id == user.family_id
    ).first() if user and target_user_id > 0 else None
    if user and orig and target_user:
        target_assistant = db.query(models.ChatRoom).filter(
            models.ChatRoom.family_id == user.family_id,
            models.ChatRoom.chat_type == "assistant",
            models.ChatRoom.owner_id == target_user_id
        ).first()
        if not target_assistant:
            target_assistant = models.ChatRoom(family_id=user.family_id, owner_id=target_user_id, title="Мой личный помощник", chat_type="assistant", updated_at=realtime.now_msk())
            db.add(target_assistant)
            db.commit()
            db.refresh(target_assistant)
        now_dt = realtime.now_msk()
        db.add(models.ChatMessage(
            room_id=target_assistant.id, family_id=user.family_id, sender_id=user.id,
            sender_name="Помощник", text=f"📩 Список покупок от {user.display_name}:\n\n{orig.text}",
            shopping_batch_id=orig.shopping_batch_id or "shared", status="delivered", created_at=now_dt
        ))
        target_assistant.updated_at = now_dt
        db.commit()
        if target_user.show_chat:
            await realtime.manager.broadcast_to_users(user.family_id, {target_user_id}, {
                "type": "new_message", "room_id": target_assistant.id,
                "sender_id": user.id, "sender": user.display_name,
                "preview": "Переслан список покупок"
            })
    return RedirectResponse(url="/?tab=chat", status_code=303)
@app.get("/api/push/vapid_public_key")
def get_vapid_public():
    try:
        return {"public_key": _get_push_service().get_vapid_keys()["public_key"]}
    except Exception:
        return {"public_key": ""}

@app.post("/api/push/test")
def send_push_test_notification(request: Request, db: Session = Depends(database.get_db)):
    """Send a real Web Push to the signed-in user's registered devices."""
    user = get_current_user(request, db)
    if not user:
        return JSONResponse({"status": "error", "message": "Требуется вход"}, status_code=401)
    try:
        push_module = _get_push_service()
    except Exception:
        return JSONResponse({"status": "error", "message": "Сервис Push не настроен на сервере"}, status_code=503)
    subscriptions = db.query(models.PushSubscription).filter(
        models.PushSubscription.user_id == user.id
    ).count()
    if not subscriptions:
        return JSONResponse({"status": "error", "message": "Сначала подключите это устройство к Push-уведомлениям."}, status_code=409)
    now_dt = realtime.now_msk()
    if user.push_enabled is False:
        return JSONResponse({"status": "error", "message": "Включите Push-уведомления в настройках аккаунта."}, status_code=409)
    if user.mute_until and user.mute_until > now_dt:
        return JSONResponse({"status": "error", "message": "Сейчас включён режим тишины. Снимите его для теста."}, status_code=409)
    tag = f"push_test_{user.id}_{now_dt.strftime('%Y%m%d%H%M%S')}"
    try:
        delivered = push_module.send_push_to_users(
            [user.id], "Family Center · проверка связи",
            "Тестовое уведомление. Если экран телефона заблокирован, проверьте экран блокировки.",
            "/?tab=settings", db, category="general", tag=tag,
        )
    except Exception:
        logger.exception("Test push delivery failed for user %s", user.id)
        return JSONResponse({"status": "error", "message": "Не удалось отправить тестовое уведомление."}, status_code=502)
    if user.id not in (delivered or set()):
        return JSONResponse({"status": "error", "message": "Push-сервис не подтвердил доставку. Проверьте подписку устройства."}, status_code=502)
    return {"status": "ok", "message": "Тестовое уведомление отправлено."}


@app.post("/api/push/subscribe")
async def save_push_subscription(request: Request, db: Session = Depends(database.get_db)):
    user = get_current_user(request, db)
    if not user:
        return {"status": "error"}
    try:
        data = await request.json()
    except Exception:
        return {"status": "error", "message": "Некорректные данные"}
    if not isinstance(data, dict):
        return {"status": "error", "message": "Некорректные данные"}
    endpoint = data.get("endpoint", "")
    keys = data.get("keys", {})
    if not isinstance(keys, dict):
        return {"status": "error", "message": "Некорректные ключи"}
    p256dh = keys.get("p256dh", "")
    auth = keys.get("auth", "")
    if (
        isinstance(endpoint, str)
        and is_safe_push_endpoint(endpoint)
        and isinstance(p256dh, str)
        and re.fullmatch(r"[A-Za-z0-9_-]{16,256}", p256dh)
        and isinstance(auth, str)
        and re.fullmatch(r"[A-Za-z0-9_-]{16,128}", auth)
    ):
        existing = db.query(models.PushSubscription).filter(models.PushSubscription.endpoint == endpoint).first()
        if existing:
            # Браузерная подписка принадлежит текущему аккаунту: при смене
            # аккаунта на общем устройстве переносим её, не оставляя уведомления
            # привязанными к предыдущему пользователю.
            existing.user_id = user.id
            existing.p256dh = p256dh
            existing.auth = auth
            existing.user_agent = (request.headers.get("user-agent") or "")[:500]
            existing.last_registered_at = realtime.now_msk()
        else:
            db.add(models.PushSubscription(
                user_id=user.id, endpoint=endpoint,
                p256dh=p256dh, auth=auth,
                user_agent=(request.headers.get("user-agent") or "")[:500],
                created_at=realtime.now_msk(), last_registered_at=realtime.now_msk(),
            ))
        # Explicit device setup is an opt-in: save the subscription and enable
        # server-side delivery together, so the profile toggle cannot silently
        # leave a successfully configured device unable to receive notifications.
        user.push_enabled = True
        db.commit()
    else:
        return {"status": "error", "message": "Недопустимый адрес или ключи push-подписки"}
    return {"status": "ok"}


@app.get("/api/push/devices")
def list_push_devices(request: Request, db: Session = Depends(database.get_db)):
    """List only the authenticated user's devices; never expose push endpoints or keys."""
    user = get_current_user(request, db)
    if not user:
        return JSONResponse({"status": "error", "message": "Требуется вход"}, status_code=401)
    subscriptions = db.query(models.PushSubscription).filter(
        models.PushSubscription.user_id == user.id
    ).order_by(models.PushSubscription.last_registered_at.desc(), models.PushSubscription.id.desc()).all()
    devices = []
    for subscription in subscriptions:
        agent = subscription.user_agent or ""
        if "iPhone" in agent or "iPad" in agent:
            label = "Apple · iPhone/iPad"
        elif "Android" in agent:
            label = "Android"
        elif "Firefox" in agent:
            label = "Firefox"
        elif "Edg/" in agent:
            label = "Microsoft Edge"
        elif "Chrome/" in agent:
            label = "Google Chrome"
        elif "Safari/" in agent:
            label = "Safari"
        else:
            label = "Браузер или устройство"
        try:
            host = urlsplit(subscription.endpoint).hostname or ""
        except Exception:
            host = ""
        devices.append({
            "id": subscription.id,
            "label": label,
            "provider": host,
            "created_at": subscription.created_at.isoformat() if subscription.created_at else None,
            "last_registered_at": subscription.last_registered_at.isoformat() if subscription.last_registered_at else None,
        })
    return {"status": "ok", "devices": devices}


@app.post("/api/push/devices/{subscription_id}/remove")
def remove_push_device(subscription_id: int, request: Request, db: Session = Depends(database.get_db)):
    """Revoke one device registration without affecting other devices or account preferences."""
    user = get_current_user(request, db)
    if not user:
        return JSONResponse({"status": "error", "message": "Требуется вход"}, status_code=401)
    removed = db.query(models.PushSubscription).filter(
        models.PushSubscription.id == subscription_id,
        models.PushSubscription.user_id == user.id,
    ).delete(synchronize_session=False)
    db.commit()
    return {"status": "ok", "removed": int(removed)}


@app.post("/api/push/unsubscribe")
async def remove_push_subscription(request: Request, db: Session = Depends(database.get_db)):
    """Remove only the current account's registration for this browser/device."""
    user = get_current_user(request, db)
    if not user:
        return JSONResponse({"status": "error", "message": "Требуется вход"}, status_code=401)
    try:
        data = await request.json()
    except Exception:
        return JSONResponse({"status": "error", "message": "Некорректные данные"}, status_code=400)
    if not isinstance(data, dict):
        return JSONResponse({"status": "error", "message": "Некорректные данные"}, status_code=400)
    endpoint = data.get("endpoint", "")
    if not isinstance(endpoint, str) or not is_safe_push_endpoint(endpoint):
        return JSONResponse({"status": "error", "message": "Недопустимый адрес push-подписки"}, status_code=400)
    removed = db.query(models.PushSubscription).filter(
        models.PushSubscription.user_id == user.id,
        models.PushSubscription.endpoint == endpoint,
    ).delete(synchronize_session=False)
    db.commit()
    # Do not switch off the user's global preference: another device may still be active.
    return {"status": "ok", "removed": int(removed)}


@app.post("/mandatory/edit/{mp_id}")
def edit_mandatory(mp_id: int, request: Request, title: str = Form(...), default_amount: float = Form(0.0), b_mode: str = Form("shared"), db: Session = Depends(database.get_db)):
    user = get_current_user(request, db)
    if not user:
        return RedirectResponse(url="/", status_code=303)
    _lock_family_budget(db, user.family_id)
    mp = db.query(models.MandatoryPayment).filter(models.MandatoryPayment.id == mp_id, models.MandatoryPayment.family_id == user.family_id).first()
    if (mp and can_user_see(mp, user.id) and (mp.is_shared or mp.owner_id == user.id)
        and title.strip() and math.isfinite(default_amount) and default_amount >= 0):
        mp.title = title.strip()
        mp.default_amount = default_amount
        db.commit()
    mode = b_mode if b_mode in ("shared", "personal") else "shared"
    return RedirectResponse(url=f"/?tab=budget&b_mode={mode}", status_code=303)

@app.post("/mandatory/delete/{mp_id}")
def delete_mandatory(mp_id: int, request: Request, b_mode: str = Form("shared"), db: Session = Depends(database.get_db)):
    user = get_current_user(request, db)
    if not user:
        return RedirectResponse(url="/", status_code=303)
    _lock_family_budget(db, user.family_id)
    mp = db.query(models.MandatoryPayment).filter(models.MandatoryPayment.id == mp_id, models.MandatoryPayment.family_id == user.family_id).first()
    if mp and can_user_see(mp, user.id) and (mp.is_shared or mp.owner_id == user.id):
        # Preserve the historical expense, but detach it from the deleted template.
        db.query(models.Transaction).filter(
            models.Transaction.family_id == user.family_id,
            models.Transaction.mandatory_payment_id == mp.id,
        ).update({models.Transaction.mandatory_payment_id: None}, synchronize_session=False)
        db.delete(mp)
        db.commit()
    mode = b_mode if b_mode in ("shared", "personal") else "shared"
    return RedirectResponse(url=f"/?tab=budget&b_mode={mode}", status_code=303)

@app.post("/tasks/complete_batch")
async def complete_tasks_batch(request: Request, db: Session = Depends(database.get_db)):
    user = get_current_user(request, db)
    if not user or not user.show_tasks:
        return RedirectResponse(url="/?tab=settings&err=module_access_disabled", status_code=303)
    if user:
        form = await request.form()
        list_id = int(form.get("list_id", 0) or 0)
        done_ids = {int(x) for x in (form.get("done_ids", "") or "").split(",") if x.strip().isdigit()}
        action = form.get("undone_action", "move_one")
        if action not in ("move_one", "move_each", "delete"):
            return RedirectResponse(url="/?tab=tasks", status_code=303)
        common_date = (form.get("common_date", "") or "").strip()
        if common_date:
            try:
                datetime.strptime(common_date, "%Y-%m-%d")
            except ValueError:
                return RedirectResponse(url="/?tab=tasks", status_code=303)
        split_list = (form.get("split_list", "0") == "1")
        now_dt = realtime.now_msk()

        if list_id > 0:
            tl = db.query(models.TaskList).filter(models.TaskList.id == list_id, models.TaskList.family_id == user.family_id).first()
            if not tl or not can_access_task(tl, user):
                return RedirectResponse(url="/?tab=tasks", status_code=303)
            items = db.query(models.TaskItem).filter(models.TaskItem.list_id == list_id, models.TaskItem.family_id == user.family_id).all()
        else:
            tl = None
            items = db.query(models.TaskItem).filter(models.TaskItem.list_id == None, models.TaskItem.family_id == user.family_id, models.TaskItem.is_archived == False).all()
        items = [item for item in items if can_access_task_item(item, user, db)]

        undone_left = 0
        for it in items:
            if it.id in done_ids or it.is_done:
                it.is_done = True
                it.is_archived = True
                if not it.completed_at:
                    it.completed_at = now_dt
                if not it.completed_by:
                    it.completed_by = user.display_name
            elif not it.is_done:
                if action == "delete":
                    db.query(models.OfflineTaskOperation).filter(
                        models.OfflineTaskOperation.task_item_id == it.id
                    ).delete(synchronize_session=False)
                    db.delete(it)
                else:
                    undone_left += 1
                    per_date = (form.get(f"date_{it.id}", "") or "").strip()
                    if per_date:
                        try:
                            datetime.strptime(per_date, "%Y-%m-%d")
                        except ValueError:
                            per_date = ""
                    it.due_date = per_date if (action == "move_each" and per_date) else common_date
                    if tl and split_list:
                        it.is_shared = tl.is_shared
                        it.allowed_users = tl.allowed_users
                        it.list_id = None

        if tl and (undone_left == 0 or split_list or action == "delete"):
            tl.is_archived = True
        db.commit()
    return RedirectResponse(url="/?tab=tasks", status_code=303)
@app.post("/health/med/edit/{med_id}")
def edit_medicine_item(
    med_id: int, request: Request,
    name: str = Form(...), category: str = Form("Прочее"),
    expiry_date: str = Form(""), quantity_note: str = Form(""),
    db: Session = Depends(database.get_db)
):
    user = get_current_user(request, db)
    if not user or not user.show_health:
        return RedirectResponse(url="/?tab=settings&err=health_access_disabled", status_code=303)
    med = db.query(models.MedicineCabinetItem).filter(
        models.MedicineCabinetItem.id == med_id,
        models.MedicineCabinetItem.family_id == user.family_id
    ).first()
    if med and name.strip():
        med.name = name.strip()
        med.category = category.strip() or "Прочее"
        med.expiry_date = normalize_expiry_date(expiry_date)
        med.quantity_note = quantity_note.strip()
        db.commit()
    return RedirectResponse(url="/?tab=health", status_code=303)

@app.post("/health/visit/edit/{visit_id}")
def edit_doctor_visit(
    visit_id: int, request: Request,
    patient_name: str = Form(...), specialty: str = Form(...),
    clinic_place: str = Form(""), visit_at: str = Form(...),
    notes: str = Form(""), db: Session = Depends(database.get_db)
):
    user = get_current_user(request, db)
    if not user or not user.show_health:
        return RedirectResponse(url="/?tab=settings&err=health_access_disabled", status_code=303)
    v = db.query(models.DoctorAppointment).filter(
        models.DoctorAppointment.id == visit_id,
        models.DoctorAppointment.family_id == user.family_id
    ).first()
    if v and can_manage_health_record(v, user) and patient_name.strip() and specialty.strip() and visit_at:
        try:
            datetime.strptime(visit_at, "%Y-%m-%dT%H:%M")
        except (TypeError, ValueError):
            return RedirectResponse(url="/?tab=health", status_code=303)
        v.patient_name = patient_name.strip()
        v.patient_user_id = resolve_health_patient_id(db, user.family_id, patient_name)
        v.specialty = specialty.strip()
        v.clinic_place = clinic_place.strip()
        v.visit_at = visit_at
        v.notes = notes.strip()
        db.commit()
    return RedirectResponse(url="/?tab=health", status_code=303)

@app.post("/health/visit/delete/{visit_id}")
def delete_doctor_visit(visit_id: int, request: Request, db: Session = Depends(database.get_db)):
    user = get_current_user(request, db)
    if not user or not user.show_health:
        return RedirectResponse(url="/?tab=settings&err=health_access_disabled", status_code=303)
    v = db.query(models.DoctorAppointment).filter(
        models.DoctorAppointment.id == visit_id,
        models.DoctorAppointment.family_id == user.family_id
    ).first()
    if v and can_manage_health_record(v, user):
        db.delete(v)
        db.commit()
    return RedirectResponse(url="/?tab=health", status_code=303)

@app.post("/status/button/edit/{btn_id}")
def edit_status_button(
    btn_id: int, request: Request,
    emoji: str = Form("⚡"), label: str = Form(...),
    is_active: str = Form(None), db: Session = Depends(database.get_db)
):
    user = get_current_user(request, db)
    if not user or not user.show_statuses:
        return RedirectResponse(url="/?tab=settings&err=module_access_disabled", status_code=303)
    if not user:
        return RedirectResponse(url="/", status_code=303)
    btn = db.query(models.QuickStatusButton).filter(
        models.QuickStatusButton.id == btn_id,
        models.QuickStatusButton.family_id == user.family_id
    ).first()
    if btn and label.strip():
        btn.emoji = emoji.strip() or "⚡"
        btn.label = label.strip()
        btn.is_active = (is_active == "on")
        db.commit()
    return RedirectResponse(url="/?tab=settings", status_code=303)

import asyncio as _asyncio

logger = logging.getLogger(__name__)

def _push_category_enabled(db, user_id, category, preference_cache=None):
    """Missing preference rows mean enabled, preserving existing users' behavior."""
    field_by_category = {
        "tasks": "tasks_enabled", "health": "health_enabled",
        "birthdays": "birthdays_enabled", "chat": "chat_enabled",
    }
    field = field_by_category.get(category)
    if not field:
        return True
    if preference_cache is not None:
        preference = preference_cache.get(user_id)
    else:
        preference = db.query(models.UserNotificationPreference).filter_by(user_id=user_id).first()
    if not preference:
        return True
    # Scalar cache entries avoid hidden SELECTs after ORM objects expire on commit.
    if isinstance(preference, dict):
        return bool(preference.get(field, True))
    return bool(getattr(preference, field, True))


def _queue_scheduled_push(db, event_key, user_ids, title, body, url, family_id, category="general"):
    """Persist a family-scoped reminder per recipient with idempotent event keys."""
    if not user_ids or family_id is None:
        return
    scoped_event_key = f"f{family_id}_{event_key}"[:180]
    eligible_ids = {
        user_id for (user_id,) in db.query(models.User.id).filter(
            models.User.id.in_(user_ids),
            models.User.family_id == family_id,
        ).all()
    }
    if not eligible_ids:
        return
    existing = {row.user_id for row in db.query(models.ScheduledPushDelivery).filter(
        models.ScheduledPushDelivery.event_key == scoped_event_key,
        models.ScheduledPushDelivery.user_id.in_(eligible_ids),
        models.ScheduledPushDelivery.family_id == family_id,
    ).all()}
    now_dt = realtime.now_msk()
    for user_id in eligible_ids:
        if user_id not in existing:
            db.add(models.ScheduledPushDelivery(
                event_key=scoped_event_key, user_id=user_id, family_id=family_id,
                title=title[:180], body=body[:500], url=url[:500], category=category,
                status="pending", next_attempt_at=now_dt,
            ))
    try:
        db.commit()
    except IntegrityError:
        db.rollback()  # A second worker may have enqueued the same event concurrently.

def _dispatch_scheduled_pushes(db, limit=100, preference_cache=None):
    """Claim due reminders atomically, then deliver with a recoverable lease."""
    now_dt = realtime.now_msk()
    lease_until = now_dt + timedelta(minutes=5)
    pending = db.query(models.ScheduledPushDelivery).filter(
        models.ScheduledPushDelivery.status.in_(("pending", "sending")),
        models.ScheduledPushDelivery.next_attempt_at <= now_dt,
        models.ScheduledPushDelivery.attempts < 5,
    ).order_by(models.ScheduledPushDelivery.created_at).limit(limit).all()
    pending_user_ids = {delivery.user_id for delivery in pending}
    if preference_cache is None:
        preference_rows = db.query(
            models.UserNotificationPreference.user_id,
            models.UserNotificationPreference.tasks_enabled,
            models.UserNotificationPreference.health_enabled,
            models.UserNotificationPreference.birthdays_enabled,
            models.UserNotificationPreference.chat_enabled,
        ).filter(
            models.UserNotificationPreference.user_id.in_(pending_user_ids)
        ).all() if pending_user_ids else []
        preference_cache = {
            row.user_id: {
                "tasks_enabled": row.tasks_enabled,
                "health_enabled": row.health_enabled,
                "birthdays_enabled": row.birthdays_enabled,
                "chat_enabled": row.chat_enabled,
            } for row in preference_rows
        }
    claimed_deliveries = []
    for delivery in pending:
        # Conditional UPDATE is the cross-process claim: only one worker can win.
        claimed = db.query(models.ScheduledPushDelivery).filter(
            models.ScheduledPushDelivery.id == delivery.id,
            models.ScheduledPushDelivery.status.in_(("pending", "sending")),
            models.ScheduledPushDelivery.next_attempt_at <= now_dt,
            models.ScheduledPushDelivery.attempts < 5,
        ).update({
            models.ScheduledPushDelivery.status: "sending",
            models.ScheduledPushDelivery.next_attempt_at: lease_until,
        }, synchronize_session=False)
        db.commit()
        if claimed:
            claimed_deliveries.append(delivery)

    # Read recipient state once after claims, so family membership is not taken
    # from a snapshot captured before another worker could update the delivery.
    claimed_user_ids = {delivery.user_id for delivery in claimed_deliveries}
    recipient_rows = db.query(
        models.User.id, models.User.family_id,
        models.User.push_enabled, models.User.mute_until,
    ).filter(models.User.id.in_(claimed_user_ids)).all() if claimed_user_ids else []
    recipients_by_id = {
        row.id: (row.family_id, row.push_enabled, row.mute_until)
        for row in recipient_rows
    }
    for delivery in claimed_deliveries:
        try:
            recipient = recipients_by_id.get(delivery.user_id)
            if (
                not recipient or delivery.family_id is None
                or recipient[0] != delivery.family_id
            ):
                current = db.query(models.ScheduledPushDelivery).filter_by(id=delivery.id).one()
                current.status = "skipped"
                db.commit()
                continue
            if recipient[1] is False or not _push_category_enabled(db, delivery.user_id, delivery.category, preference_cache):
                current = db.query(models.ScheduledPushDelivery).filter_by(id=delivery.id).one()
                current.status = "skipped"
                db.commit()
                continue
            if recipient[2] and recipient[2] > now_dt:
                current = db.query(models.ScheduledPushDelivery).filter_by(id=delivery.id).one()
                current.status = "pending"
                current.next_attempt_at = recipient[2]
                db.commit()
                continue
            delivered = _get_push_service().send_push_to_users(
                [delivery.user_id], delivery.title, delivery.body, delivery.url, db,
                category=delivery.category, tag=delivery.event_key,
            )
            current = db.query(models.ScheduledPushDelivery).filter_by(id=delivery.id).one()
            if delivery.user_id in (delivered or set()):
                current.status = "sent"
                current.sent_at = now_dt
            else:
                current.attempts += 1
                if current.attempts >= 5:
                    current.status = "failed"
                else:
                    current.status = "pending"
                    current.next_attempt_at = now_dt + timedelta(minutes=min(2 ** current.attempts, 30))
            db.commit()
        except Exception:
            db.rollback()
            logger.exception("Scheduled push delivery failed for queue item %s", delivery.id)
            current = db.query(models.ScheduledPushDelivery).filter_by(id=delivery.id).first()
            if current and current.status == "sending":
                current.attempts += 1
                current.status = "failed" if current.attempts >= 5 else "pending"
                current.next_attempt_at = now_dt + timedelta(minutes=min(2 ** current.attempts, 30))
                db.commit()

def _run_scheduled_push_tick():
    # Reminder creation must not depend on whether the optional push module has
    # already been imported; delivery loads it only when a queued push is due.
    now_dt = realtime.now_msk()
    cur_min = now_dt.strftime("%Y-%m-%dT%H:%M")
    in_60m = (now_dt + timedelta(minutes=60)).strftime("%Y-%m-%dT%H:%M")
    today_mmdd = now_dt.strftime("%m-%d")

    with database.SessionLocal() as db:
        families = db.query(models.Family).all()
        family_ids = [family.id for family in families]
        all_members = db.query(models.User).filter(
            models.User.family_id.in_(family_ids)
        ).all() if family_ids else []
        members_by_family = {}
        for member in all_members:
            members_by_family.setdefault(member.family_id, []).append(member)
        member_ids = [member.id for member in all_members]
        preference_rows = db.query(
            models.UserNotificationPreference.user_id,
            models.UserNotificationPreference.tasks_enabled,
            models.UserNotificationPreference.health_enabled,
            models.UserNotificationPreference.birthdays_enabled,
            models.UserNotificationPreference.chat_enabled,
        ).filter(
            models.UserNotificationPreference.user_id.in_(member_ids)
        ).all() if member_ids else []
        notification_preferences = {
            row.user_id: {
                "tasks_enabled": row.tasks_enabled,
                "health_enabled": row.health_enabled,
                "birthdays_enabled": row.birthdays_enabled,
                "chat_enabled": row.chat_enabled,
            } for row in preference_rows
        }
        for fam in families:
            members = members_by_family.get(fam.id, [])
            if not members:
                continue
            for c in db.query(models.CalendarReminder).filter(
                models.CalendarReminder.family_id == fam.id,
                models.CalendarReminder.remind_at.like(f"{cur_min}%"),
            ).all():
                targets = [u.id for u in members if u.show_tasks and can_user_see(c, u.id) and _push_category_enabled(db, u.id, "tasks", notification_preferences)]
                _queue_scheduled_push(db, f"cal_{c.id}_{cur_min}", targets, "⏰ Напоминание", c.title, "/?tab=tasks", fam.id, "tasks")
            for tl in db.query(models.TaskList).filter(
                models.TaskList.family_id == fam.id,
                models.TaskList.is_archived == False,
                models.TaskList.reminders_json.like(f"%{cur_min}%"),
            ).all():
                try: rems = json.loads(tl.reminders_json or "[]")
                except Exception: rems = []
                if any(str(r)[:16] == cur_min for r in rems):
                    targets = [u.id for u in members if u.show_tasks and can_user_see(tl, u.id) and _push_category_enabled(db, u.id, "tasks", notification_preferences)]
                    _queue_scheduled_push(db, f"tl_{tl.id}_{cur_min}", targets, "📋 Список задач", tl.title, "/?tab=tasks", fam.id, "tasks")
            for tr in db.query(models.ActiveTreatmentCourse).filter(
                models.ActiveTreatmentCourse.family_id == fam.id,
                models.ActiveTreatmentCourse.is_active == True,
                or_(
                    and_(
                        models.ActiveTreatmentCourse.pending_dose_at.isnot(None),
                        models.ActiveTreatmentCourse.pending_dose_at <= now_dt,
                    ),
                    and_(
                        models.ActiveTreatmentCourse.pending_dose_at.is_(None),
                        models.ActiveTreatmentCourse.next_dose_at.isnot(None),
                        models.ActiveTreatmentCourse.next_dose_at <= now_dt,
                    ),
                ),
            ).all():
                if tr.created_by_user_id is None:
                    targets = [member.id for member in members if member.show_health and _push_category_enabled(db, member.id, "health", notification_preferences)]
                else:
                    recipient_ids = {tr.created_by_user_id}
                    if tr.patient_user_id:
                        recipient_ids.add(tr.patient_user_id)
                    targets = [member.id for member in members if member.id in recipient_ids and member.show_health and _push_category_enabled(db, member.id, "health", notification_preferences)]
                if tr.pending_dose_at is None and tr.next_dose_at and tr.next_dose_at <= now_dt:
                    dose_index = int(tr.next_dose_index or 0)
                    tr.pending_dose_at = now_dt + timedelta(minutes=max(5, int(tr.reminder_interval_minutes or 30)))
                    tr.reminder_count = 1
                    db.commit()
                    _queue_scheduled_push(
                        db, f"med_{tr.id}_dose_{dose_index}_initial", targets,
                        "💊 Пора принять препарат",
                        "У вас запланирован приём лекарства. Откройте приложение и подтвердите его, если он состоялся.",
                        "/?tab=health", fam.id, "health"
                    )
                elif tr.pending_dose_at and tr.pending_dose_at <= now_dt:
                    dose_index = int(tr.next_dose_index or 0)
                    repeat_number = int(tr.reminder_count or 1)
                    tr.pending_dose_at = now_dt + timedelta(minutes=max(5, int(tr.reminder_interval_minutes or 30)))
                    tr.reminder_count = repeat_number + 1
                    db.commit()
                    _queue_scheduled_push(
                        db, f"med_{tr.id}_dose_{dose_index}_repeat_{repeat_number}", targets,
                        "🔔 Приём ещё не подтверждён",
                        "Приём лекарства всё ещё ожидает подтверждения. Проверьте назначение в приложении.",
                        "/?tab=health", fam.id, "health"
                    )
            due_visits = db.query(models.DoctorAppointment).filter(
                models.DoctorAppointment.family_id == fam.id,
                models.DoctorAppointment.is_completed == False,
                or_(
                    models.DoctorAppointment.visit_at.like(f"{cur_min}%"),
                    models.DoctorAppointment.visit_at.like(f"{in_60m}%"),
                ),
            ).all()
            for v in due_visits:
                v_str = (v.visit_at or "")[:16]
                prefix = "Через 1 час врач" if v_str == in_60m else "Время приёма у врача"
                if v.created_by_user_id is None:
                    targets = [member.id for member in members if member.show_health and _push_category_enabled(db, member.id, "health", notification_preferences)]
                else:
                    recipient_ids = {v.created_by_user_id}
                    if v.patient_user_id:
                        recipient_ids.add(v.patient_user_id)
                    targets = [member.id for member in members if member.id in recipient_ids and member.show_health and _push_category_enabled(db, member.id, "health", notification_preferences)]
                _queue_scheduled_push(db, f"vis_{v.id}_{v_str}", targets, f"🩺 {prefix}", "У вас есть запланированный медицинский визит.", "/?tab=health", fam.id, "health")
            if now_dt.strftime("%H:%M") == "09:00":
                for b in db.query(models.Birthday).filter(models.Birthday.family_id == fam.id).all():
                    if (b.birth_date or "")[5:10] == today_mmdd:
                        targets = [u.id for u in members if u.show_bdays and can_user_see(b, u.id) and _push_category_enabled(db, u.id, "birthdays", notification_preferences)]
                        _queue_scheduled_push(db, f"bday_{b.id}_{now_dt.strftime('%Y-%m-%d')}", targets, "🎂 День рождения сегодня!", b.person_name, "/?tab=tasks", fam.id, "birthdays")
        _dispatch_scheduled_pushes(db, preference_cache=notification_preferences)
async def _push_scheduler_loop():
    while True:
        try:
            await _asyncio.to_thread(_run_scheduled_push_tick)
        except Exception:
            logger.exception("Scheduled push tick failed")
        await _asyncio.sleep(30)


async def _daily_database_backup_loop():
    while True:
        try:
            backup_path = await _asyncio.to_thread(realtime.create_daily_database_backup, database.engine, 14)
            if backup_path:
                logger.info("Verified database backup created: %s", backup_path)
        except Exception:
            logger.exception("Daily database backup failed; existing backups were retained")
        await _asyncio.sleep(24 * 60 * 60)


@app.on_event("startup")
async def _start_background_jobs():
    _asyncio.create_task(_push_scheduler_loop())
    _asyncio.create_task(_daily_database_backup_loop())
