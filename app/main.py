import os
import re
import json
import secrets
from urllib.parse import quote
from datetime import datetime, date, timedelta
from fastapi import FastAPI, Depends, HTTPException, Request, Form, UploadFile, File
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from sqlalchemy import or_, and_
from passlib.context import CryptContext

from . import models, database, english_data

models.Base.metadata.create_all(bind=database.engine)

os.makedirs("static/voice", exist_ok=True)

app = FastAPI(title="Семейный Центр")
app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")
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

def get_current_period_label():
    today = date.today()
    if today.day >= 10:
        start = today.replace(day=10)
        end = date(today.year + 1, 1, 9) if today.month == 12 else date(today.year, today.month + 1, 9)
    else:
        end = today.replace(day=9)
        start = date(today.year - 1, 12, 10) if today.month == 1 else date(today.year, today.month - 1, 10)
    return f"{start.strftime('%d.%m.%Y')} – {end.strftime('%d.%m.%Y')}"

def get_current_user(request: Request, db: Session = Depends(database.get_db)):
    user_id = request.cookies.get("user_id")
    if not user_id:
        return None
    return db.query(models.User).filter(models.User.id == int(user_id)).first()

def recalculate_piggy_percents(family_id: int, db: Session):
    banks = db.query(models.PiggyBank).filter(models.PiggyBank.family_id == family_id).all()
    if not banks:
        return
    txs = db.query(models.Transaction).filter(models.Transaction.family_id == family_id, models.Transaction.is_archived == False).all()
    income = sum(t.amount for t in txs if t.type == "income")
    expense = sum(t.amount for t in txs if t.type == "expense")
    base_free = (income - expense) if (income - expense) > 5000 else 50000.0

    main_bank = next((b for b in banks if b.is_main), None)
    used_percent = 0.0

    for b in banks:
        if b.is_main:
            continue
        if not b.is_manual_percent:
            if b.target_amount > b.current_amount and b.months_to_goal > 0:
                needed_per_month = (b.target_amount - b.current_amount) / b.months_to_goal
                calc_pct = round((needed_per_month / base_free) * 100.0, 1)
                b.allocation_percent = min(max(calc_pct, 5.0), 80.0)
            else:
                b.allocation_percent = 10.0
        used_percent += b.allocation_percent

    if used_percent > 95.0:
        scale = 90.0 / used_percent
        used_percent = 0.0
        for b in banks:
            if not b.is_main:
                b.allocation_percent = round(b.allocation_percent * scale, 1)
                used_percent += b.allocation_percent

    if main_bank:
        main_bank.allocation_percent = round(max(100.0 - used_percent, 0.0), 1)
    db.commit()
@app.get("/", response_class=HTMLResponse)
def home(request: Request, tab: str = "budget", edit_period: str = "", chat_with: int = 0, err: str = "", ok_msg: str = "", db: Session = Depends(database.get_db)):
    user = get_current_user(request, db)
    if not user:
        return templates.TemplateResponse(request=request, name="index.html", context={"user": None, "err": err})
    
    family = db.query(models.Family).filter(models.Family.id == user.family_id).first()
    if not family.current_period:
        family.current_period = get_current_period_label()
        db.commit()

    family_members = db.query(models.User).filter(models.User.family_id == family.id).all()
    all_banks = db.query(models.PiggyBank).filter(models.PiggyBank.family_id == family.id).all()
    visible_banks = [b for b in all_banks if can_user_see(b, user.id)]
    
    all_mandatory = db.query(models.MandatoryPayment).filter(models.MandatoryPayment.family_id == family.id).all()
    mandatory = [mp for mp in all_mandatory if can_user_see(mp, user.id)]
    categories = db.query(models.Category).filter(models.Category.family_id == family.id).all()
    
    if edit_period and edit_period != family.current_period:
        transactions = db.query(models.Transaction).filter(models.Transaction.family_id == family.id, models.Transaction.period_label == edit_period).order_by(models.Transaction.created_at.desc()).all()
        active_period_label = edit_period
        is_editing_archive = True
    else:
        transactions = db.query(models.Transaction).filter(models.Transaction.family_id == family.id, models.Transaction.is_archived == False).order_by(models.Transaction.created_at.desc()).all()
        active_period_label = family.current_period
        is_editing_archive = False

    archived_txs = db.query(models.Transaction).filter(models.Transaction.family_id == family.id, models.Transaction.is_archived == True).order_by(models.Transaction.created_at.desc()).all()
    budget_archive = {}
    for t in archived_txs:
        p = t.period_label or "Прошлый период"
        budget_archive.setdefault(p, {"income": 0.0, "expense": 0.0, "items": []})
        if t.type == "income":
            budget_archive[p]["income"] += t.amount
        else:
            budget_archive[p]["expense"] += t.amount
        budget_archive[p]["items"].append(t)

    total_income = sum(t.amount for t in transactions if t.type == "income")
    total_expense = sum(t.amount for t in transactions if t.type == "expense")
    free_balance = total_income - total_expense

    stores = db.query(models.Store).filter(models.Store.family_id == family.id).all()
    catalog = db.query(models.ProductCatalog).filter(models.ProductCatalog.family_id == family.id).all()
    shopping_active = db.query(models.ShoppingItem).filter(models.ShoppingItem.family_id == family.id, models.ShoppingItem.is_base_basket == False).order_by(models.ShoppingItem.is_bought).all()
    shopping_base = db.query(models.ShoppingItem).filter(models.ShoppingItem.family_id == family.id, models.ShoppingItem.is_base_basket == True).all()
    
    all_recipes = db.query(models.Recipe).filter(models.Recipe.family_id == family.id).all()
    recipes_by_cat = {}
    for r in all_recipes:
        if can_user_see(r, user.id):
            recipes_by_cat.setdefault(r.category, []).append(r)

    all_single_tasks = db.query(models.TaskItem).filter(models.TaskItem.family_id == family.id, models.TaskItem.list_id == None).all()
    single_tasks = [t for t in all_single_tasks if can_user_see(t, user.id)]

    all_lists = db.query(models.TaskList).filter(models.TaskList.family_id == family.id).all()
    visible_lists = [l for l in all_lists if can_user_see(l, user.id)]
    task_lists_data = []
    all_reminders_for_push = []

    for tl in visible_lists:
        items = db.query(models.TaskItem).filter(models.TaskItem.list_id == tl.id).all()
        try:
            rems = json.loads(tl.reminders_json or "[]")
        except Exception:
            rems = []
        if any(not i.is_done for i in items):
            for r_dt in rems:
                all_reminders_for_push.append({"title": tl.title, "dt": r_dt})
        task_lists_data.append({"list": tl, "items": items, "reminders": rems})

    all_cal = db.query(models.CalendarReminder).filter(models.CalendarReminder.family_id == family.id).order_by(models.CalendarReminder.remind_at).all()
    cal_reminders = [c for c in all_cal if can_user_see(c, user.id)]
    for c in cal_reminders:
        all_reminders_for_push.append({"title": c.title, "dt": c.remind_at})

    all_bdays = db.query(models.Birthday).filter(models.Birthday.family_id == family.id).all()
    bdays_list = []
    today = date.today()
    for b in all_bdays:
        if not can_user_see(b, user.id):
            continue
        try:
            bdate = datetime.strptime(b.birth_date, "%Y-%m-%d").date()
            next_bday = bdate.replace(year=today.year)
            if next_bday < today:
                next_bday = next_bday.replace(year=today.year + 1)
            days_left = (next_bday - today).days
            turning_age = next_bday.year - bdate.year
        except Exception:
            days_left = 999
            turning_age = 0
        bdays_list.append({"obj": b, "days_left": days_left, "turning_age": turning_age})
    bdays_list.sort(key=lambda x: x["days_left"])

    car = db.query(models.CarProfile).filter(models.CarProfile.family_id == family.id).first()
    if not car:
        car = models.CarProfile(family_id=family.id)
        db.add(car)
        db.commit()
        db.refresh(car)
    car_logs = db.query(models.CarLog).filter(models.CarLog.family_id == family.id).order_by(models.CarLog.created_at.desc()).limit(20).all()

    eng_lvl = db.query(models.UserEnglishLevel).filter(models.UserEnglishLevel.user_id == user.id).first()
    if not eng_lvl:
        eng_lvl = models.UserEnglishLevel(user_id=user.id, unlocked_level="A0", unlocked_block=1)
        db.add(eng_lvl)
        db.commit()
        db.refresh(eng_lvl)

    all_words = db.query(models.EnglishWord).all()
    user_prog = {p.word_id: p for p in db.query(models.UserEnglishProgress).filter(models.UserEnglishProgress.user_id == user.id).all()}
    known_words_set = {w.word for w in all_words if w.id in user_prog and (user_prog[w.id].is_mastered or user_prog[w.id].correct_count >= 1)}
    available_stories = english_data.get_available_stories(known_words_set)

    if chat_with > 0:
        chat_messages = db.query(models.ChatMessage).filter(
            models.ChatMessage.family_id == family.id,
            or_(
                and_(models.ChatMessage.sender_id == user.id, models.ChatMessage.recipient_id == chat_with),
                and_(models.ChatMessage.sender_id == chat_with, models.ChatMessage.recipient_id == user.id)
            )
        ).order_by(models.ChatMessage.created_at.asc()).limit(80).all()
    else:
        chat_messages = db.query(models.ChatMessage).filter(
            models.ChatMessage.family_id == family.id,
            models.ChatMessage.recipient_id == None
        ).order_by(models.ChatMessage.created_at.asc()).limit(80).all()

    return templates.TemplateResponse(
        request=request, name="index.html",
        context={
            "user": user, "family": family, "members": family_members, "active_tab": tab,
            "err": err, "ok_msg": ok_msg,
            "banks": visible_banks, "mandatory": mandatory, "categories": categories,
            "transactions": transactions, "budget_archive": budget_archive,
            "active_period_label": active_period_label, "is_editing_archive": is_editing_archive,
            "total_income": total_income, "total_expense": total_expense, "free_balance": free_balance,
            "stores": stores, "catalog": catalog, "shopping_active": shopping_active,
            "shopping_base": shopping_base, "recipes_by_cat": recipes_by_cat,
            "single_tasks": single_tasks, "task_lists_data": task_lists_data,
            "cal_reminders": cal_reminders, "push_reminders": all_reminders_for_push,
            "bdays": bdays_list, "car": car, "car_logs": car_logs,
            "eng_lvl": eng_lvl, "all_words": all_words, "user_prog": user_prog,
            "available_stories": available_stories, "level_order": english_data.LEVEL_ORDER,
            "chat_messages": chat_messages, "chat_with": chat_with
        }
    )
@app.post("/register")
def register(
    username: str = Form(...), display_name: str = Form(...),
    password: str = Form(...), invite_code: str = Form(None),
    db: Session = Depends(database.get_db)
):
    pw_err = check_password_errors(password)
    if pw_err:
        return RedirectResponse(url=f"/?err={quote(pw_err)}", status_code=303)

    if db.query(models.User).filter(models.User.username == username.lower()).first():
        return RedirectResponse(url=f"/?err={quote('Этот логин уже занят, придумайте другой.')}", status_code=303)

    hashed_pw = pwd_context.hash(password)
    if invite_code and invite_code.strip():
        family = db.query(models.Family).filter(models.Family.invite_code == invite_code.strip().upper()).first()
        if not family:
            return RedirectResponse(url=f"/?err={quote('Семья с таким кодом приглашения не найдена.')}", status_code=303)
        is_admin = False
    else:
        family = models.Family(
            name=f"Семья ({display_name})",
            invite_code=secrets.token_hex(3).upper(),
            current_period=get_current_period_label()
        )
        db.add(family)
        db.commit()
        db.refresh(family)
        is_admin = True

    new_user = models.User(
        username=username.lower(), display_name=display_name,
        hashed_password=hashed_pw, family_id=family.id, is_admin=is_admin
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    if is_admin:
        db.add_all([
            models.PiggyBank(family_id=family.id, owner_id=new_user.id, name="Основная кубышка", is_main=True, allocation_percent=70.0, is_shared=False),
            models.PiggyBank(family_id=family.id, owner_id=new_user.id, name="Подушка безопасности", target_amount=300000, months_to_goal=12, allocation_percent=30.0, is_shared=True),
        ])
        for t_type, name in [("income", "Зарплата (10 число)"), ("income", "Аванс (25 число)"), ("income", "Прочее"), ("expense", "Продукты"), ("expense", "Дети"), ("expense", "Бензин")]:
            db.add(models.Category(family_id=family.id, t_type=t_type, name=name))
        for st in ["Магнит", "Пятёрочка", "Ашан", "Ozon", "ВкусВилл"]:
            db.add(models.Store(family_id=family.id, name=st))
        for prod in ["Молоко", "Мука", "Морковь", "Масло сливочное", "Макароны", "Хлеб", "Яйца", "Сыр", "Курица", "Картофель", "Сахар", "Чай"]:
            db.add(models.ProductCatalog(family_id=family.id, name=prod))
        db.add(models.CarProfile(family_id=family.id))
        db.commit()
        recalculate_piggy_percents(family.id, db)

    resp = RedirectResponse(url="/", status_code=303)
    resp.set_cookie(key="user_id", value=str(new_user.id), httponly=True)
    return resp

@app.post("/login")
def login(username: str = Form(...), password: str = Form(...), db: Session = Depends(database.get_db)):
    user = db.query(models.User).filter(models.User.username == username.lower()).first()
    if not user or not pwd_context.verify(password, user.hashed_password):
        return RedirectResponse(url=f"/?err={quote('Неверный логин или пароль. Проверьте раскладку и повторите попытку.')}", status_code=303)
    resp = RedirectResponse(url="/", status_code=303)
    resp.set_cookie(key="user_id", value=str(user.id), httponly=True)
    return resp

@app.get("/logout")
def logout():
    resp = RedirectResponse(url="/", status_code=303)
    resp.delete_cookie("user_id")
    return resp

@app.post("/profile/update")
def update_profile(request: Request, display_name: str = Form(...), new_password: str = Form(""), db: Session = Depends(database.get_db)):
    user = get_current_user(request, db)
    if user:
        if new_password.strip():
            pw_err = check_password_errors(new_password.strip())
            if pw_err:
                return RedirectResponse(url=f"/?tab=settings&err={quote(pw_err)}", status_code=303)
            user.hashed_password = pwd_context.hash(new_password.strip())
        if display_name.strip():
            user.display_name = display_name.strip()
        db.commit()
    return RedirectResponse(url=f"/?tab=settings&ok_msg={quote('Профиль успешно обновлен!')}", status_code=303)

@app.post("/profile/join_family")
def join_family(request: Request, invite_code: str = Form(...), db: Session = Depends(database.get_db)):
    user = get_current_user(request, db)
    if user and invite_code.strip():
        target_fam = db.query(models.Family).filter(models.Family.invite_code == invite_code.strip().upper()).first()
        if not target_fam:
            return RedirectResponse(url=f"/?tab=settings&err={quote('Семья с таким кодом не найдена.')}", status_code=303)
        user.family_id = target_fam.id
        user.is_admin = False
        db.commit()
    return RedirectResponse(url=f"/?tab=settings&ok_msg={quote('Вы успешно присоединились к семье!')}", status_code=303)

@app.post("/transaction/add")
def add_transaction(request: Request, t_type: str = Form(...), category: str = Form(...), amount: float = Form(...), comment: str = Form(""), target_period: str = Form(""), db: Session = Depends(database.get_db)):
    user = get_current_user(request, db)
    if user:
        family = db.query(models.Family).filter(models.Family.id == user.family_id).first()
        cur_p = family.current_period or get_current_period_label()
        use_p = target_period.strip() if target_period.strip() else cur_p
        is_arch = (use_p != cur_p)
        db.add(models.Transaction(family_id=user.family_id, user_id=user.id, type=t_type, category=category, amount=amount, comment=comment, period_label=use_p, is_archived=is_arch))
        db.commit()
        recalculate_piggy_percents(user.family_id, db)
        if is_arch:
            return RedirectResponse(url=f"/?tab=budget&edit_period={use_p}", status_code=303)
    return RedirectResponse(url="/?tab=budget", status_code=303)

@app.post("/transaction/delete/{tx_id}")
def delete_transaction(tx_id: int, request: Request, edit_period: str = Form(""), db: Session = Depends(database.get_db)):
    user = get_current_user(request, db)
    tx = db.query(models.Transaction).filter(models.Transaction.id == tx_id, models.Transaction.family_id == user.family_id).first()
    if tx:
        db.delete(tx)
        db.commit()
        recalculate_piggy_percents(user.family_id, db)
    return RedirectResponse(url=f"/?tab=budget&edit_period={edit_period}" if edit_period else "/?tab=budget", status_code=303)

@app.post("/budget/close_month")
def close_month(request: Request, db: Session = Depends(database.get_db)):
    user = get_current_user(request, db)
    if user:
        family = db.query(models.Family).filter(models.Family.id == user.family_id).first()
        for t in db.query(models.Transaction).filter(models.Transaction.family_id == user.family_id, models.Transaction.is_archived == False).all():
            t.is_archived = True
            if not t.period_label:
                t.period_label = family.current_period
        for mp in db.query(models.MandatoryPayment).filter(models.MandatoryPayment.family_id == user.family_id).all():
            mp.is_paid_this_month = False
        car = db.query(models.CarProfile).filter(models.CarProfile.family_id == user.family_id).first()
        if car:
            car.fuel_spent_month = 0.0
        family.current_period = get_current_period_label()
        db.commit()
    return RedirectResponse(url="/?tab=budget", status_code=303)

@app.post("/piggy/adjust/{bank_id}")
def adjust_piggy(bank_id: int, request: Request, action: str = Form(...), amount: float = Form(...), db: Session = Depends(database.get_db)):
    user = get_current_user(request, db)
    bank = db.query(models.PiggyBank).filter(models.PiggyBank.id == bank_id, models.PiggyBank.family_id == user.family_id).first()
    if user and bank and amount > 0:
        if action == "add":
            bank.current_amount += amount
        elif action == "sub":
            bank.current_amount = max(bank.current_amount - amount, 0.0)
        db.commit()
        recalculate_piggy_percents(user.family_id, db)
    return RedirectResponse(url="/?tab=budget", status_code=303)

@app.post("/piggy/set_percent/{bank_id}")
def set_piggy_percent(bank_id: int, request: Request, new_percent: float = Form(...), db: Session = Depends(database.get_db)):
    user = get_current_user(request, db)
    bank = db.query(models.PiggyBank).filter(models.PiggyBank.id == bank_id, models.PiggyBank.family_id == user.family_id).first()
    if user and bank and not bank.is_main:
        bank.allocation_percent = min(max(new_percent, 0.0), 100.0)
        bank.is_manual_percent = True
        db.commit()
        recalculate_piggy_percents(user.family_id, db)
    return RedirectResponse(url="/?tab=budget", status_code=303)

@app.post("/mandatory/add")
def add_mandatory(request: Request, title: str = Form(...), amount: float = Form(0.0), remember_amount: str = Form(None), is_shared: str = Form(None), db: Session = Depends(database.get_db)):
    user = get_current_user(request, db)
    if user:
        db.add(models.MandatoryPayment(
            family_id=user.family_id, owner_id=user.id, title=title,
            default_amount=amount, remember_amount=(remember_amount == "on"),
            is_shared=(is_shared == "on")
        ))
        db.commit()
    return RedirectResponse(url="/?tab=budget", status_code=303)

@app.post("/mandatory/pay/{mp_id}")
def pay_mandatory(mp_id: int, request: Request, actual_amount: float = Form(...), db: Session = Depends(database.get_db)):
    user = get_current_user(request, db)
    mp = db.query(models.MandatoryPayment).filter(models.MandatoryPayment.id == mp_id).first()
    if user and mp:
        family = db.query(models.Family).filter(models.Family.id == user.family_id).first()
        mp.is_paid_this_month = True
        if mp.remember_amount:
            mp.default_amount = actual_amount
        db.add(models.Transaction(family_id=user.family_id, user_id=user.id, type="expense", category="Обязательный платеж", comment=mp.title, amount=actual_amount, period_label=family.current_period or get_current_period_label()))
        db.commit()
        recalculate_piggy_percents(user.family_id, db)
    return RedirectResponse(url="/?tab=budget", status_code=303)

@app.post("/piggy/add")
def add_piggy(request: Request, name: str = Form(...), sub_tag: str = Form(""), target_amount: float = Form(0.0), months_to_goal: int = Form(3), is_shared: str = Form(None), allowed_ids: list[str] = Form([]), db: Session = Depends(database.get_db)):
    user = get_current_user(request, db)
    if user:
        db.add(models.PiggyBank(family_id=user.family_id, owner_id=user.id, name=name, sub_tag=sub_tag, target_amount=target_amount, months_to_goal=max(months_to_goal, 1), is_shared=(is_shared == "on"), allowed_users=",".join(allowed_ids)))
        db.commit()
        recalculate_piggy_percents(user.family_id, db)
    return RedirectResponse(url="/?tab=budget", status_code=303)

@app.post("/piggy/delete/{bank_id}")
def delete_piggy(bank_id: int, request: Request, db: Session = Depends(database.get_db)):
    user = get_current_user(request, db)
    bank = db.query(models.PiggyBank).filter(models.PiggyBank.id == bank_id, models.PiggyBank.family_id == user.family_id).first()
    if bank and not bank.is_main:
        main_bank = db.query(models.PiggyBank).filter(models.PiggyBank.family_id == user.family_id, models.PiggyBank.is_main == True).first()
        if main_bank:
            main_bank.current_amount += bank.current_amount
        db.delete(bank)
        db.commit()
        recalculate_piggy_percents(user.family_id, db)
    return RedirectResponse(url="/?tab=budget", status_code=303)

@app.post("/piggy/distribute")
def distribute_balance(request: Request, amount_to_split: float = Form(...), db: Session = Depends(database.get_db)):
    user = get_current_user(request, db)
    if user and amount_to_split > 0:
        for b in db.query(models.PiggyBank).filter(models.PiggyBank.family_id == user.family_id).all():
            if b.allocation_percent > 0:
                b.current_amount += round(amount_to_split * (b.allocation_percent / 100.0), 2)
        db.commit()
    return RedirectResponse(url="/?tab=budget", status_code=303)

@app.post("/piggy/toggle_share/{bank_id}")
def toggle_bank_share(bank_id: int, request: Request, db: Session = Depends(database.get_db)):
    user = get_current_user(request, db)
    bank = db.query(models.PiggyBank).filter(models.PiggyBank.id == bank_id, models.PiggyBank.owner_id == user.id).first()
    if bank:
        bank.is_shared = not bank.is_shared
        db.commit()
    return RedirectResponse(url="/?tab=budget", status_code=303)
# --- МОДУЛЬ 2: ПОКУПКИ, МАГАЗИНЫ И РЕЦЕПТЫ ---
@app.post("/store/add")
def add_store(request: Request, name: str = Form(...), db: Session = Depends(database.get_db)):
    user = get_current_user(request, db)
    if user and name.strip():
        db.add(models.Store(family_id=user.family_id, name=name.strip()))
        db.commit()
    return RedirectResponse(url="/?tab=shopping", status_code=303)

@app.post("/store/delete/{store_id}")
def delete_store(store_id: int, request: Request, db: Session = Depends(database.get_db)):
    user = get_current_user(request, db)
    st = db.query(models.Store).filter(models.Store.id == store_id, models.Store.family_id == user.family_id).first()
    if st:
        db.delete(st)
        db.commit()
    return RedirectResponse(url="/?tab=shopping", status_code=303)

@app.post("/shopping/add")
def add_shopping(request: Request, name: str = Form(...), store_name: str = Form("Любой"), max_price: float = Form(0.0), is_base: str = Form(None), db: Session = Depends(database.get_db)):
    user = get_current_user(request, db)
    if user and name.strip():
        clean_name = name.strip()
        exists = db.query(models.ProductCatalog).filter(models.ProductCatalog.family_id == user.family_id, models.ProductCatalog.name.ilike(clean_name)).first()
        if not exists:
            db.add(models.ProductCatalog(family_id=user.family_id, name=clean_name.capitalize()))
        db.add(models.ShoppingItem(family_id=user.family_id, name=clean_name, store_name=store_name, max_price=max_price, is_base_basket=(is_base == "on")))
        db.commit()
    return RedirectResponse(url="/?tab=shopping", status_code=303)

@app.post("/shopping/toggle/{item_id}")
def toggle_shopping(item_id: int, request: Request, db: Session = Depends(database.get_db)):
    user = get_current_user(request, db)
    item = db.query(models.ShoppingItem).filter(models.ShoppingItem.id == item_id, models.ShoppingItem.family_id == user.family_id).first()
    if item:
        item.is_bought = not item.is_bought
        db.commit()
    return RedirectResponse(url="/?tab=shopping", status_code=303)

@app.post("/shopping/delete/{item_id}")
def delete_shopping(item_id: int, request: Request, db: Session = Depends(database.get_db)):
    user = get_current_user(request, db)
    item = db.query(models.ShoppingItem).filter(models.ShoppingItem.id == item_id, models.ShoppingItem.family_id == user.family_id).first()
    if item:
        db.delete(item)
        db.commit()
    return RedirectResponse(url="/?tab=shopping", status_code=303)

@app.post("/shopping/load_base")
def load_base_basket(request: Request, db: Session = Depends(database.get_db)):
    user = get_current_user(request, db)
    if user:
        base_items = db.query(models.ShoppingItem).filter(models.ShoppingItem.family_id == user.family_id, models.ShoppingItem.is_base_basket == True).all()
        for b in base_items:
            db.add(models.ShoppingItem(family_id=user.family_id, name=b.name, store_name=b.store_name, max_price=b.max_price, is_base_basket=False))
        db.commit()
    return RedirectResponse(url="/?tab=shopping", status_code=303)

@app.post("/shopping/send_to")
def send_shopping_list(request: Request, recipient_name: str = Form(...), db: Session = Depends(database.get_db)):
    user = get_current_user(request, db)
    if user:
        items = db.query(models.ShoppingItem).filter(models.ShoppingItem.family_id == user.family_id, models.ShoppingItem.is_base_basket == False, models.ShoppingItem.is_bought == False).all()
        for it in items:
            it.assigned_to = recipient_name
        db.commit()
    return RedirectResponse(url="/?tab=shopping", status_code=303)

@app.post("/recipe/add")
def add_recipe(request: Request, category: str = Form(...), title: str = Form(...), ingredients: str = Form(...), instructions: str = Form(""), is_shared: str = Form(None), db: Session = Depends(database.get_db)):
    user = get_current_user(request, db)
    if user:
        db.add(models.Recipe(family_id=user.family_id, owner_id=user.id, category=category, title=title, ingredients=ingredients, instructions=instructions, is_shared=(is_shared == "on")))
        db.commit()
    return RedirectResponse(url="/?tab=shopping", status_code=303)

@app.post("/recipe/edit/{recipe_id}")
def edit_recipe(recipe_id: int, request: Request, category: str = Form(...), title: str = Form(...), ingredients: str = Form(...), instructions: str = Form(""), db: Session = Depends(database.get_db)):
    user = get_current_user(request, db)
    rec = db.query(models.Recipe).filter(models.Recipe.id == recipe_id, models.Recipe.family_id == user.family_id).first()
    if rec:
        rec.category = category
        rec.title = title
        rec.ingredients = ingredients
        rec.instructions = instructions
        db.commit()
    return RedirectResponse(url="/?tab=shopping", status_code=303)

@app.post("/recipe/to_cart_selected")
def recipe_to_cart_selected(request: Request, selected_items: list[str] = Form([]), db: Session = Depends(database.get_db)):
    """Отправляет в покупки только отмеченные галочками ингредиенты рецепта"""
    user = get_current_user(request, db)
    if user and selected_items:
        for prod in selected_items:
            if prod.strip():
                db.add(models.ShoppingItem(family_id=user.family_id, name=prod.strip(), store_name="Любой", is_base_basket=False))
        db.commit()
    return RedirectResponse(url="/?tab=shopping", status_code=303)

# --- ДЕЛА: ОДИНОЧНЫЕ ЗАДАЧИ И СПИСКИ С ТОЧЕЧНЫМ ДОСТУПОМ ---
@app.post("/task/create_smart")
def create_smart_task(
    request: Request,
    mode: str = Form("single"),
    title: str = Form(...),
    tasks_text: str = Form(""),
    rem1: str = Form(""),
    rem2: str = Form(""),
    is_shared: str = Form(None),
    allowed_ids: list[str] = Form([]),
    db: Session = Depends(database.get_db)
):
    user = get_current_user(request, db)
    if user and title.strip():
        allowed_str = ",".join(allowed_ids)
        shared_flag = (is_shared == "on")
        if mode == "single":
            db.add(models.TaskItem(
                list_id=None, family_id=user.family_id, owner_id=user.id,
                title=title.strip(), is_shared=shared_flag, allowed_users=allowed_str
            ))
            db.commit()
        else:
            rems = [r for r in [rem1, rem2] if r and r.strip()]
            tl = models.TaskList(
                family_id=user.family_id, owner_id=user.id, title=title.strip(),
                reminders_json=json.dumps(rems), is_shared=shared_flag, allowed_users=allowed_str
            )
            db.add(tl)
            db.commit()
            db.refresh(tl)
            for line in [l.strip() for l in tasks_text.splitlines() if l.strip()]:
                db.add(models.TaskItem(list_id=tl.id, family_id=user.family_id, owner_id=user.id, title=line))
            db.commit()
    return RedirectResponse(url="/?tab=tasks", status_code=303)

@app.post("/tasklist/edit/{list_id}")
def edit_task_list(list_id: int, request: Request, title: str = Form(...), rem1: str = Form(""), rem2: str = Form(""), db: Session = Depends(database.get_db)):
    user = get_current_user(request, db)
    tl = db.query(models.TaskList).filter(models.TaskList.id == list_id, models.TaskList.family_id == user.family_id).first()
    if tl and title.strip():
        tl.title = title.strip()
        tl.reminders_json = json.dumps([r for r in [rem1, rem2] if r and r.strip()])
        db.commit()
    return RedirectResponse(url="/?tab=tasks", status_code=303)

@app.post("/taskitem/add/{list_id}")
def add_task_item(list_id: int, request: Request, title: str = Form(...), db: Session = Depends(database.get_db)):
    user = get_current_user(request, db)
    if user and title.strip():
        db.add(models.TaskItem(list_id=list_id, family_id=user.family_id, owner_id=user.id, title=title.strip()))
        db.commit()
    return RedirectResponse(url="/?tab=tasks", status_code=303)

@app.post("/taskitem/edit/{item_id}")
def edit_task_item(item_id: int, request: Request, title: str = Form(...), db: Session = Depends(database.get_db)):
    user = get_current_user(request, db)
    item = db.query(models.TaskItem).filter(models.TaskItem.id == item_id, models.TaskItem.family_id == user.family_id).first()
    if item and title.strip():
        item.title = title.strip()
        db.commit()
    return RedirectResponse(url="/?tab=tasks", status_code=303)

@app.post("/taskitem/toggle/{item_id}")
def toggle_task_item(item_id: int, request: Request, db: Session = Depends(database.get_db)):
    user = get_current_user(request, db)
    item = db.query(models.TaskItem).filter(models.TaskItem.id == item_id, models.TaskItem.family_id == user.family_id).first()
    if user and item:
        if not item.is_done:
            item.is_done = True
            item.completed_at = datetime.now()
            item.completed_by = user.display_name
        else:
            item.is_done = False
            item.completed_at = None
            item.completed_by = None
        db.commit()
    return RedirectResponse(url="/?tab=tasks", status_code=303)

@app.post("/bday/add")
def add_bday(request: Request, person_name: str = Form(...), birth_date: str = Form(...), gift_ideas: str = Form(""), is_shared: str = Form(None), db: Session = Depends(database.get_db)):
    user = get_current_user(request, db)
    if user:
        db.add(models.Birthday(family_id=user.family_id, owner_id=user.id, person_name=person_name, birth_date=birth_date, gift_ideas=gift_ideas, is_shared=(is_shared == "on")))
        db.commit()
    return RedirectResponse(url="/?tab=tasks", status_code=303)

@app.post("/bday/update_gifts/{bday_id}")
def update_bday_gifts(bday_id: int, request: Request, gift_ideas: str = Form(...), db: Session = Depends(database.get_db)):
    user = get_current_user(request, db)
    b = db.query(models.Birthday).filter(models.Birthday.id == bday_id, models.Birthday.family_id == user.family_id).first()
    if b:
        b.gift_ideas = gift_ideas
        db.commit()
    return RedirectResponse(url="/?tab=tasks", status_code=303)

def shift_reminder_date(dt_str: str, interval: str, custom_date: str = "") -> str:
    if interval == "custom" and custom_date:
        return custom_date
    try:
        dt = datetime.strptime(dt_str, "%Y-%m-%dT%H:%M")
    except Exception:
        return ""
    if interval == "daily":
        dt += timedelta(days=1)
    elif interval == "weekly":
        dt += timedelta(weeks=1)
    elif interval == "monthly":
        m = dt.month + 1
        y = dt.year + (1 if m > 12 else 0)
        m = 1 if m > 12 else m
        dt = dt.replace(year=y, month=m, day=min(dt.day, 28))
    elif interval == "3months":
        m = dt.month + 3
        y = dt.year + (m - 1) // 12
        m = ((m - 1) % 12) + 1
        dt = dt.replace(year=y, month=m, day=min(dt.day, 28))
    elif interval == "6months":
        m = dt.month + 6
        y = dt.year + (m - 1) // 12
        m = ((m - 1) % 12) + 1
        dt = dt.replace(year=y, month=m, day=min(dt.day, 28))
    elif interval == "yearly":
        dt = dt.replace(year=dt.year + 1, day=min(dt.day, 28))
    else:
        return ""
    return dt.strftime("%Y-%m-%dT%H:%M")

@app.post("/cal/add")
def add_calendar_reminder(request: Request, title: str = Form(...), remind_at: str = Form(...), repeat_interval: str = Form("once"), custom_next_date: str = Form(""), is_shared: str = Form(None), allowed_ids: list[str] = Form([]), db: Session = Depends(database.get_db)):
    user = get_current_user(request, db)
    if user and title.strip() and remind_at:
        db.add(models.CalendarReminder(family_id=user.family_id, owner_id=user.id, title=title.strip(), remind_at=remind_at, repeat_interval=repeat_interval, custom_next_date=custom_next_date, is_shared=(is_shared == "on"), allowed_users=",".join(allowed_ids)))
        db.commit()
    return RedirectResponse(url="/?tab=tasks", status_code=303)

@app.post("/cal/edit/{rem_id}")
def edit_calendar_reminder(rem_id: int, request: Request, title: str = Form(...), remind_at: str = Form(...), repeat_interval: str = Form("once"), custom_next_date: str = Form(""), is_shared: str = Form(None), allowed_ids: list[str] = Form([]), db: Session = Depends(database.get_db)):
    user = get_current_user(request, db)
    rem = db.query(models.CalendarReminder).filter(models.CalendarReminder.id == rem_id, models.CalendarReminder.family_id == user.family_id).first()
    if rem and title.strip():
        rem.title = title.strip()
        rem.remind_at = remind_at
        rem.repeat_interval = repeat_interval
        rem.custom_next_date = custom_next_date
        rem.is_shared = (is_shared == "on")
        rem.allowed_users = ",".join(allowed_ids)
        db.commit()
    return RedirectResponse(url="/?tab=tasks", status_code=303)

@app.post("/cal/delete/{rem_id}")
def delete_calendar_reminder(rem_id: int, request: Request, db: Session = Depends(database.get_db)):
    user = get_current_user(request, db)
    rem = db.query(models.CalendarReminder).filter(models.CalendarReminder.id == rem_id, models.CalendarReminder.family_id == user.family_id).first()
    if rem:
        db.delete(rem)
        db.commit()
    return RedirectResponse(url="/?tab=tasks", status_code=303)

@app.post("/cal/done/{rem_id}")
def done_calendar_reminder(rem_id: int, request: Request, db: Session = Depends(database.get_db)):
    user = get_current_user(request, db)
    rem = db.query(models.CalendarReminder).filter(models.CalendarReminder.id == rem_id, models.CalendarReminder.family_id == user.family_id).first()
    if rem:
        if rem.repeat_interval == "once":
            db.delete(rem)
        else:
            next_dt = shift_reminder_date(rem.remind_at, rem.repeat_interval, rem.custom_next_date or "")
            if next_dt:
                rem.remind_at = next_dt
                if rem.repeat_interval == "custom":
                    rem.repeat_interval = "once"
            else:
                db.delete(rem)
        db.commit()
    return RedirectResponse(url="/?tab=tasks", status_code=303)

# --- СЕМЕЙНЫЙ ЧАТ (ОБЩИЙ И ЛИЧНЫЕ ДИАЛОГИ + ГОЛОСОВЫЕ) ---
@app.post("/chat/send")
def send_chat_text(request: Request, text: str = Form(...), recipient_id: int = Form(0), db: Session = Depends(database.get_db)):
    user = get_current_user(request, db)
    if user and text.strip():
        rec_id = recipient_id if recipient_id > 0 else None
        db.add(models.ChatMessage(
            family_id=user.family_id, sender_id=user.id,
            recipient_id=rec_id, sender_name=user.display_name, text=text.strip()
        ))
        db.commit()
    return RedirectResponse(url=f"/?tab=chat&chat_with={recipient_id}", status_code=303)

@app.post("/chat/voice")
async def send_chat_voice(request: Request, recipient_id: int = Form(0), audio: UploadFile = File(...), db: Session = Depends(database.get_db)):
    user = get_current_user(request, db)
    if user and audio:
        ext = "webm" if "webm" in (audio.content_type or "") else "mp4"
        fname = f"voice_{user.family_id}_{secrets.token_hex(6)}.{ext}"
        fpath = os.path.join("static", "voice", fname)
        content = await audio.read()
        with open(fpath, "wb") as f:
            f.write(content)
        rec_id = recipient_id if recipient_id > 0 else None
        db.add(models.ChatMessage(
            family_id=user.family_id, sender_id=user.id,
            recipient_id=rec_id, sender_name=user.display_name,
            text="🎤 Голосовое сообщение", audio_path=f"/static/voice/{fname}"
        ))
        db.commit()
    return {"status": "ok"}

@app.post("/car/settings")
def update_car_settings(request: Request, car_name: str = Form(...), current_mileage: int = Form(...), last_oil_mileage: int = Form(...), oil_interval: int = Form(7500), work_days: int = Form(15), work_dist_roundtrip: float = Form(75.0), weekend_days: int = Form(15), weekend_dist_per_day: float = Form(20.0), avg_consumption: float = Form(10.5), planned_fuel_price: float = Form(75.0), buffer_percent: float = Form(10.0), db: Session = Depends(database.get_db)):
    user = get_current_user(request, db)
    car = db.query(models.CarProfile).filter(models.CarProfile.family_id == user.family_id).first()
    if user and car:
        car.car_name = car_name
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
        total_km = (work_days * work_dist_roundtrip) + (weekend_days * weekend_dist_per_day)
        liters_needed = (total_km / 100.0) * avg_consumption
        car.fuel_budget_month = round((liters_needed * planned_fuel_price) * (1 + buffer_percent / 100.0), 2)
        db.commit()
    return RedirectResponse(url="/?tab=auto", status_code=303)

@app.post("/car/fuel")
def add_car_fuel(request: Request, price_per_liter: float = Form(...), amount: float = Form(...), new_mileage: int = Form(0), db: Session = Depends(database.get_db)):
    user = get_current_user(request, db)
    car = db.query(models.CarProfile).filter(models.CarProfile.family_id == user.family_id).first()
    if user and car and amount > 0:
        liters = round(amount / price_per_liter, 2) if price_per_liter > 0 else 0.0
        car.fuel_spent_month += amount
        if new_mileage > car.current_mileage:
            car.current_mileage = new_mileage
        db.add(models.CarLog(family_id=user.family_id, log_type="fuel", title=f"Заправка ({liters} л по {price_per_liter} ₽)", liters=liters, price_per_liter=price_per_liter, amount=amount, mileage_at=car.current_mileage))
        db.commit()
    return RedirectResponse(url="/?tab=auto", status_code=303)

@app.post("/car/transfer_remainder")
def transfer_fuel_remainder(request: Request, db: Session = Depends(database.get_db)):
    user = get_current_user(request, db)
    car = db.query(models.CarProfile).filter(models.CarProfile.family_id == user.family_id).first()
    if user and car:
        rem = car.fuel_budget_month - car.fuel_spent_month
        if rem > 0:
            car.maintenance_fund += rem
            car.fuel_spent_month = car.fuel_budget_month
            db.add(models.CarLog(family_id=user.family_id, log_type="transfer", title="Перевод остатка бензина в фонд ТО", amount=rem, mileage_at=car.current_mileage))
            db.commit()
    return RedirectResponse(url="/?tab=auto", status_code=303)

@app.post("/car/maintenance")
def add_car_maintenance(request: Request, action_type: str = Form(...), title: str = Form(...), amount: float = Form(0.0), new_mileage: int = Form(0), db: Session = Depends(database.get_db)):
    user = get_current_user(request, db)
    car = db.query(models.CarProfile).filter(models.CarProfile.family_id == user.family_id).first()
    if user and car:
        if new_mileage > car.current_mileage:
            car.current_mileage = new_mileage
        if action_type == "deposit":
            car.maintenance_fund += amount
            log_title = f"Пополнение фонда ТО: {title}"
        elif action_type == "parts":
            car.maintenance_fund = max(car.maintenance_fund - amount, 0.0)
            log_title = f"Запчасти / ТО: {title}"
        elif action_type == "oil_change":
            car.last_oil_mileage = car.current_mileage
            car.maintenance_fund = max(car.maintenance_fund - amount, 0.0)
            log_title = f"Замена масла на {car.current_mileage} км"
        db.add(models.CarLog(family_id=user.family_id, log_type=action_type, title=log_title, amount=amount, mileage_at=car.current_mileage))
        db.commit()
    return RedirectResponse(url="/?tab=auto", status_code=303)

# --- МОДУЛЬ 4: АНГЛИЙСКИЙ ЯЗЫК (ЗАПОМИНАНИЕ И РАБОТА НАД ОШИБКАМИ) ---
@app.post("/english/answer")
def english_answer(request: Request, word_id: int = Form(...), is_correct: int = Form(...), mode: str = Form("quiz"), db: Session = Depends(database.get_db)):
    user = get_current_user(request, db)
    if user:
        prog = db.query(models.UserEnglishProgress).filter(models.UserEnglishProgress.user_id == user.id, models.UserEnglishProgress.word_id == word_id).first()
        if not prog:
            prog = models.UserEnglishProgress(user_id=user.id, word_id=word_id, correct_count=0, error_count=0)
            db.add(prog)

        if mode == "card_master":
            # Нажали "Запомнил" в карточках -> убираем из колоды изучения в "Выучено"
            prog.is_mastered = True
            prog.correct_count = max(prog.correct_count, 3)
        elif is_correct == 1:
            prog.correct_count += 1
            if mode == "mistakes":
                # Исправили слово в работе над ошибками
                prog.error_count = max(prog.error_count - 1, 0)
            if prog.correct_count >= 4:
                prog.is_mastered = True
        else:
            # Ошибка: записываем в "Работу над ошибками"
            prog.error_count += 1
            prog.correct_count = max(prog.correct_count - 1, 0)
            # Если ошиблись 2 и более раз — слово возвращается в колоду изучения!
            if prog.error_count >= 2:
                prog.is_mastered = False

        prog.last_practiced = datetime.now()
        db.commit()
    return {"status": "ok"}

@app.post("/english/unlock_next")
def unlock_next_english(request: Request, next_level: str = Form(...), next_block: int = Form(1), db: Session = Depends(database.get_db)):
    user = get_current_user(request, db)
    if user:
        lvl = db.query(models.UserEnglishLevel).filter(models.UserEnglishLevel.user_id == user.id).first()
        if lvl:
            lvl.unlocked_level = next_level
            lvl.unlocked_block = next_block
            db.commit()
    return RedirectResponse(url="/?tab=english", status_code=303)

@app.post("/english/import")
async def import_english_words(request: Request, level: str = Form("B1"), block_num: int = Form(1), words_text: str = Form(""), words_file: UploadFile = File(None), db: Session = Depends(database.get_db)):
    user = get_current_user(request, db)
    if user:
        combined = words_text or ""
        if words_file and words_file.filename:
            raw = await words_file.read()
            combined += "\n" + raw.decode("utf-8", errors="ignore")
        english_data.parse_and_import_words(combined, level, block_num, db)
    return RedirectResponse(url="/?tab=english", status_code=303)

@app.post("/settings/modules")
def update_module_visibility(request: Request, target_user_id: int = Form(...), show_budget: str = Form(None), show_shopping: str = Form(None), show_tasks: str = Form(None), show_auto: str = Form(None), show_english: str = Form(None), show_chat: str = Form(None), db: Session = Depends(database.get_db)):
    current_user = get_current_user(request, db)
    target_user = db.query(models.User).filter(models.User.id == target_user_id, models.User.family_id == current_user.family_id).first()
    if target_user and (current_user.is_admin or current_user.id == target_user.id):
        target_user.show_budget = (show_budget == "on")
        target_user.show_shopping = (show_shopping == "on")
        target_user.show_tasks = (show_tasks == "on")
        target_user.show_auto = (show_auto == "on")
        target_user.show_english = (show_english == "on")
        target_user.show_chat = (show_chat == "on")
        db.commit()
    return RedirectResponse(url="/?tab=settings", status_code=303)
