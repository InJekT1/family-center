"""Legacy birthday and calendar reminder endpoints."""
from datetime import datetime, timedelta


def shift_reminder_date(dt_str: str, interval: str, custom_date: str = "") -> str:
    if interval == "custom" and custom_date:
        try:
            datetime.strptime(custom_date, "%Y-%m-%dT%H:%M")
            return custom_date
        except (TypeError, ValueError):
            return ""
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



def register_legacy_family_calendar_routes(
    app, database, models, Request, Session, Depends, Form, RedirectResponse,
    get_current_user, can_user_see,
):
    @app.post("/bday/add")
    def add_bday(request: Request, person_name: str = Form(...), birth_date: str = Form(...), gift_ideas: str = Form(""), is_shared: str = Form(None), db: Session = Depends(database.get_db)):
        user = get_current_user(request, db)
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
        if not user:
            return RedirectResponse(url="/", status_code=303)
        b = db.query(models.Birthday).filter(models.Birthday.id == bday_id, models.Birthday.family_id == user.family_id).first()
        if b and can_user_see(b, user.id):
            b.gift_ideas = gift_ideas
            db.commit()
        return RedirectResponse(url="/?tab=tasks", status_code=303)
    
    @app.post("/cal/add")
    def add_calendar_reminder(request: Request, title: str = Form(...), remind_at: str = Form(...), repeat_interval: str = Form("once"), custom_next_date: str = Form(""), is_shared: str = Form(None), allowed_ids: list[str] = Form([]), db: Session = Depends(database.get_db)):
        user = get_current_user(request, db)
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
            db.add(models.CalendarReminder(family_id=user.family_id, owner_id=user.id, title=title.strip(), remind_at=remind_at, repeat_interval=repeat_interval, custom_next_date=custom_next_date, is_shared=(is_shared == "on"), allowed_users=",".join(safe_allowed_ids)))
            db.commit()
        return RedirectResponse(url="/?tab=tasks", status_code=303)
    
    @app.post("/cal/edit/{rem_id}")
    def edit_calendar_reminder(rem_id: int, request: Request, title: str = Form(...), remind_at: str = Form(...), repeat_interval: str = Form("once"), custom_next_date: str = Form(""), is_shared: str = Form(None), allowed_ids: list[str] = Form([]), db: Session = Depends(database.get_db)):
        user = get_current_user(request, db)
        if not user:
            return RedirectResponse(url="/", status_code=303)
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
        if not user:
            return RedirectResponse(url="/", status_code=303)
        rem = db.query(models.CalendarReminder).filter(models.CalendarReminder.id == rem_id, models.CalendarReminder.family_id == user.family_id).first()
        if rem and can_user_see(rem, user.id):
            db.delete(rem)
            db.commit()
        return RedirectResponse(url="/?tab=tasks", status_code=303)
    
    @app.post("/cal/done/{rem_id}")
    def done_calendar_reminder(rem_id: int, request: Request, db: Session = Depends(database.get_db)):
        user = get_current_user(request, db)
        if not user:
            return RedirectResponse(url="/", status_code=303)
        rem = db.query(models.CalendarReminder).filter(models.CalendarReminder.id == rem_id, models.CalendarReminder.family_id == user.family_id).first()
        if rem and can_user_see(rem, user.id):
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
    

    return {
        "add_bday": add_bday,
        "edit_bday": edit_bday,
        "delete_bday": delete_bday,
        "update_bday_gifts": update_bday_gifts,
        "shift_reminder_date": shift_reminder_date,
        "add_calendar_reminder": add_calendar_reminder,
        "edit_calendar_reminder": edit_calendar_reminder,
        "delete_calendar_reminder": delete_calendar_reminder,
        "done_calendar_reminder": done_calendar_reminder,
    }
