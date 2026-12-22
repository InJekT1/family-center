"""Legacy account, authentication and profile routes."""


def register_legacy_account_routes(
    app, database, models, Request, Session, Depends, Form, RedirectResponse,
    get_current_user, realtime, templates, pwd_context, check_password_errors,
    make_session_cookie, get_current_period_label, _period_dates, _month_day,
    datetime, timedelta, quote, re, secrets,
):
    """Register account lifecycle and profile endpoints."""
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
            value=make_session_cookie(new_user.id),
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
        resp.set_cookie(key="user_id", value=make_session_cookie(user.id), max_age=2592000, httponly=True, secure=True, samesite="lax", path="/")
        return resp
    
    @app.post("/logout")
    def logout():
        resp = RedirectResponse(url="/", status_code=303)
        resp.delete_cookie("user_id")
        return resp
    
    @app.post("/profile/update")
    def update_profile(
        request: Request,
        display_name: str = Form(""),
        birth_date: str = Form(""),
        gender: str = Form("M"),
        new_password: str = Form(""),
        theme: str = Form("light"),
        show_statuses: str = Form(None),
        salary_day: str = Form(""),
        db: Session = Depends(database.get_db)
    ):
        user = get_current_user(request, db)
        if user:
            allowed_themes = {"light", "tg_dark", "emerald", "royal", "sand", "lavender", "graphite", "peach"}
            if len(display_name.strip()) > 60:
                return RedirectResponse(url="/?tab=settings&err=Имя%20не%20должно%20превышать%2060%20символов", status_code=303)
            if birth_date.strip():
                try:
                    datetime.strptime(birth_date, "%Y-%m-%d")
                except (TypeError, ValueError):
                    return RedirectResponse(url="/?tab=settings&err=Некорректная%20дата%20рождения", status_code=303)
            salary_day_value = None
            if salary_day.strip():
                try:
                    salary_day_value = int(salary_day)
                except (TypeError, ValueError):
                    return RedirectResponse(url="/?tab=settings&err=Некорректный%20день%20зарплаты", status_code=303)
                if not 1 <= salary_day_value <= 31:
                    return RedirectResponse(url="/?tab=settings&err=День%20зарплаты%20должен%20быть%20от%201%20до%2031", status_code=303)
            if new_password.strip():
                pw_err = check_password_errors(new_password.strip())
                if pw_err:
                    return RedirectResponse(url=f"/?tab=settings&err={quote(pw_err)}", status_code=303)
                user.hashed_password = pwd_context.hash(new_password.strip())
            if display_name.strip():
                user.display_name = display_name.strip()
            user.birth_date = birth_date.strip()
            user.gender = gender if gender in ("M", "F") else "M"
            user.theme = theme if theme in allowed_themes else "light"
            user.show_statuses = (show_statuses == "on")
            user.salary_day = salary_day_value
    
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
        return RedirectResponse(url=f"/?tab=settings&ok_msg={quote('Профиль сохранён!')}", status_code=303)
    
    @app.post("/profile/notifications")
    def update_notifications(
        request: Request,
        push_enabled: str = Form(None),
        mute_minutes: int = Form(0),
        mute_time: str = Form(""),
        mute_hours: int = Form(0),
        mute_extra_minutes: int = Form(0),
        db: Session = Depends(database.get_db)
    ):
        user = get_current_user(request, db)
        if user:
            user.push_enabled = (push_enabled == "on")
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
    return {
        "register": register,
        "login": login,
        "logout": logout,
        "update_profile": update_profile,
        "update_notifications": update_notifications,
        "join_family": join_family,
    }
