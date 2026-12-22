"""Legacy finance and budget routes, registered separately from the main application module."""
import json
import math


def register_legacy_finance_routes(
    app, database, models, Request, Session, Depends, Form, RedirectResponse,
    get_current_user, realtime, can_user_see, get_current_period_label,
):
    """Register finance endpoints while preserving their legacy URLs and names."""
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
        is_salary_contribution: str = Form(None),
        db: Session = Depends(database.get_db)
    ):
        user = get_current_user(request, db)
        if user:
            if t_type not in ("income", "expense") or not category.strip() or not math.isfinite(amount) or amount <= 0:
                return RedirectResponse(url="/?tab=budget", status_code=303)
            family = db.query(models.Family).filter(models.Family.id == user.family_id).first()
            if not family:
                return RedirectResponse(url="/?tab=budget", status_code=303)
            cur_p = family.current_period or get_current_period_label()
            use_p = target_period.strip() if target_period.strip() else cur_p
            is_arch = (use_p != cur_p)
            pers_flag = (is_personal == "on")
    
            db.add(models.Transaction(
                family_id=user.family_id, user_id=user.id, author_name=user.display_name,
                type=t_type, category=category, amount=amount, comment=comment,
                is_personal=pers_flag, is_salary_contribution=(t_type == "income" and not pers_flag and is_salary_contribution == "on"),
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
    
    @app.post("/transaction/delete/{tx_id}")
    async def delete_transaction(tx_id: int, request: Request, edit_period: str = Form(""), b_mode: str = Form("shared"), db: Session = Depends(database.get_db)):
        user = get_current_user(request, db)
        if not user:
            return RedirectResponse(url="/", status_code=303)
        tx = db.query(models.Transaction).filter(models.Transaction.id == tx_id, models.Transaction.family_id == user.family_id).first()
        if tx and (not tx.is_personal or tx.user_id == user.id):
            db.delete(tx)
            db.commit()
            await realtime.manager.broadcast_to_family(user.family_id, {"type": "budget_updated"})
        url = f"/?tab=budget&b_mode={b_mode}"
        if edit_period:
            url += f"&edit_period={edit_period}"
        return RedirectResponse(url=url, status_code=303)
    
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
        """Ручное распределение: пользователь сам указывает, куда и какую сумму зачислить"""
        user = get_current_user(request, db)
        if user:
            form = await request.form()
            banks = db.query(models.PiggyBank).filter(models.PiggyBank.family_id == user.family_id).all()
            for b in banks:
                if not can_user_see(b, user.id):
                    continue
                val_str = form.get(f"amt_{b.id}", "").strip()
                if val_str:
                    try:
                        amt = float(val_str)
                        if math.isfinite(amt) and amt > 0:
                            b.current_amount += amt
                    except ValueError:
                        pass
            db.commit()
            await realtime.manager.broadcast_to_family(user.family_id, {"type": "budget_updated"})
        return RedirectResponse(url="/?tab=budget", status_code=303)
    
    @app.post("/piggy/adjust/{bank_id}")
    async def adjust_piggy(bank_id: int, request: Request, action: str = Form(...), amount: float = Form(...), db: Session = Depends(database.get_db)):
        user = get_current_user(request, db)
        if not user:
            return RedirectResponse(url="/", status_code=303)
        bank = db.query(models.PiggyBank).filter(models.PiggyBank.id == bank_id, models.PiggyBank.family_id == user.family_id).first()
        if bank and can_user_see(bank, user.id) and action in ("add", "sub") and math.isfinite(amount) and amount > 0:
            if action == "add":
                bank.current_amount += amount
            else:
                bank.current_amount = max(bank.current_amount - amount, 0.0)
            db.commit()
            await realtime.manager.broadcast_to_family(user.family_id, {"type": "budget_updated"})
        return RedirectResponse(url="/?tab=budget", status_code=303)
    
    @app.post("/mandatory/add")
    def add_mandatory(request: Request, title: str = Form(...), amount: float = Form(0.0), remember_amount: str = Form(None), is_shared: str = Form(None), db: Session = Depends(database.get_db)):
        user = get_current_user(request, db)
        if user and title.strip() and math.isfinite(amount) and amount >= 0:
            db.add(models.MandatoryPayment(family_id=user.family_id, owner_id=user.id, title=title.strip(), default_amount=amount, remember_amount=(remember_amount == "on"), is_shared=(is_shared == "on")))
            db.commit()
        return RedirectResponse(url="/?tab=budget", status_code=303)
    
    @app.post("/mandatory/pay/{mp_id}")
    async def pay_mandatory(mp_id: int, request: Request, actual_amount: float = Form(...), db: Session = Depends(database.get_db)):
        user = get_current_user(request, db)
        if not user:
            return RedirectResponse(url="/", status_code=303)
        mp = db.query(models.MandatoryPayment).filter(models.MandatoryPayment.id == mp_id, models.MandatoryPayment.family_id == user.family_id).first()
        if mp and can_user_see(mp, user.id) and not mp.is_paid_this_month and math.isfinite(actual_amount) and actual_amount > 0:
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
                db.add(models.Transaction(family_id=user.family_id, user_id=user.id, author_name=user.display_name, type="expense", category="Обязательный платеж", comment=mp.title, amount=actual_amount, period_label=family.current_period or get_current_period_label(), created_at=realtime.now_msk()))
                db.commit()
                await realtime.manager.broadcast_to_family(user.family_id, {"type": "budget_updated"})
            else:
                db.rollback()
        return RedirectResponse(url="/?tab=budget", status_code=303)
    
    @app.post("/piggy/add")
    def add_piggy(request: Request, name: str = Form(...), sub_tag: str = Form(""), target_amount: float = Form(0.0), months_to_goal: int = Form(3), is_shared: str = Form(None), allowed_ids: list[str] = Form([]), db: Session = Depends(database.get_db)):
        user = get_current_user(request, db)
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
        bank = db.query(models.PiggyBank).filter(models.PiggyBank.id == bank_id, models.PiggyBank.family_id == user.family_id).first()
        if bank and can_user_see(bank, user.id) and name.strip() and math.isfinite(target_amount) and target_amount >= 0 and months_to_goal > 0:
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
        bank = db.query(models.PiggyBank).filter(models.PiggyBank.id == bank_id, models.PiggyBank.family_id == user.family_id).first()
        if bank and can_user_see(bank, user.id):
            db.delete(bank)
            db.commit()
        return RedirectResponse(url="/?tab=budget", status_code=303)
    
    @app.post("/piggy/toggle_share/{bank_id}")
    def toggle_bank_share(bank_id: int, request: Request, db: Session = Depends(database.get_db)):
        user = get_current_user(request, db)
        if not user:
            return RedirectResponse(url="/", status_code=303)
        bank = db.query(models.PiggyBank).filter(models.PiggyBank.id == bank_id, models.PiggyBank.owner_id == user.id).first()
        if bank:
            bank.is_shared = not bank.is_shared
            db.commit()
        return RedirectResponse(url="/?tab=budget", status_code=303)

    return {
        "add_category": add_category,
        "edit_category": edit_category,
        "delete_category": delete_category,
        "add_transaction": add_transaction,
        "delete_transaction": delete_transaction,
        "close_month": close_month,
        "distribute_custom": distribute_custom,
        "adjust_piggy": adjust_piggy,
        "add_mandatory": add_mandatory,
        "pay_mandatory": pay_mandatory,
        "add_piggy": add_piggy,
        "edit_piggy": edit_piggy,
        "delete_piggy": delete_piggy,
        "toggle_bank_share": toggle_bank_share,
    }

def register_legacy_finance_period_routes(
    app, database, models, Request, Session, Depends, Form, RedirectResponse,
    get_current_user, realtime, can_user_see, get_current_period_label,
    get_next_period_label,
):
    """Register budget-period closing, reopening and mandatory-payment routes."""
    @app.post("/budget/close_month_distribute")
    async def close_month_distribute(request: Request, db: Session = Depends(database.get_db)):
        user = get_current_user(request, db)
        if not user:
            return RedirectResponse(url="/", status_code=303)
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
    
        form = await request.form()
        car = db.query(models.CarProfile).filter(models.CarProfile.family_id == family.id).first()
        transactions = db.query(models.Transaction).filter(
            models.Transaction.family_id == family.id,
            models.Transaction.is_archived == False
        ).all()
        banks = db.query(models.PiggyBank).filter(models.PiggyBank.family_id == family.id).all()
        mandatory_payments = db.query(models.MandatoryPayment).filter(
            models.MandatoryPayment.family_id == family.id
        ).all()
    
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
            "banks": [{"id": b.id, "current_amount": b.current_amount} for b in banks],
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
            ("auto", max(car.maintenance_fund, 0.0) if car else 0.0),
        ]
        for key, rem in sources:
            if rem <= 0:
                continue
            target = form.get(f"target_{key}", "keep_next")
            if target == "keep_category":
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
                if bank and not can_user_see(bank, user.id):
                    bank = None
                if bank:
                    bank.current_amount += rem
                    if key == "food":
                        family.food_fund_budget = 0.0
                        family.food_fund_spent = 0.0
                    elif key == "household":
                        family.household_fund_budget = 0.0
                        family.household_fund_spent = 0.0
                    elif key == "auto" and car:
                        car.maintenance_fund = 0.0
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
        if car:
            car.fuel_spent_month = 0.0
        family.current_period = next_period
        db.commit()
        return RedirectResponse(url="/?tab=budget&period_closed=1", status_code=303)
    
    @app.post("/budget/reopen_period")
    def reopen_budget_period(request: Request, db: Session = Depends(database.get_db)):
        user = get_current_user(request, db)
        if not user:
            return RedirectResponse(url="/", status_code=303)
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
    
            family.current_period = family_state["current_period"]
            family.food_fund_budget = family_state["food_fund_budget"]
            family.food_fund_spent = family_state["food_fund_spent"]
            family.household_fund_budget = family_state["household_fund_budget"]
            family.household_fund_spent = family_state["household_fund_spent"]
    
            car_state = snapshot.get("car")
            if car_state:
                car = db.query(models.CarProfile).filter(
                    models.CarProfile.id == car_state["id"],
                    models.CarProfile.family_id == user.family_id
                ).first()
                if car:
                    car.maintenance_fund = car_state["maintenance_fund"]
                    car.fuel_spent_month = car_state["fuel_spent_month"]
    
            for item in snapshot.get("banks", []):
                bank = db.query(models.PiggyBank).filter(
                    models.PiggyBank.id == item["id"],
                    models.PiggyBank.family_id == user.family_id
                ).first()
                if bank:
                    bank.current_amount = item["current_amount"]
    
            for item in snapshot.get("mandatory", []):
                payment = db.query(models.MandatoryPayment).filter(
                    models.MandatoryPayment.id == item["id"],
                    models.MandatoryPayment.family_id == user.family_id
                ).first()
                if payment:
                    payment.is_paid_this_month = item["is_paid_this_month"]
    
            for item in snapshot.get("transactions", []):
                transaction = db.query(models.Transaction).filter(
                    models.Transaction.id == item["id"],
                    models.Transaction.family_id == user.family_id
                ).first()
                if transaction:
                    transaction.is_archived = item["is_archived"]
                    transaction.period_label = item["period_label"]
    
            close_record.is_active = False
            db.commit()
        except (KeyError, TypeError, ValueError, json.JSONDecodeError):
            db.rollback()
            return RedirectResponse(url="/?tab=budget&close_error=restore_failed", status_code=303)
        return RedirectResponse(url="/?tab=budget&period_reopened=1", status_code=303)
    
    @app.post("/mandatory/edit/{mp_id}")
    def edit_mandatory(mp_id: int, request: Request, title: str = Form(...), default_amount: float = Form(0.0), db: Session = Depends(database.get_db)):
        user = get_current_user(request, db)
        if not user:
            return RedirectResponse(url="/", status_code=303)
        mp = db.query(models.MandatoryPayment).filter(models.MandatoryPayment.id == mp_id, models.MandatoryPayment.family_id == user.family_id).first()
        if mp and can_user_see(mp, user.id) and title.strip() and math.isfinite(default_amount) and default_amount >= 0:
            mp.title = title.strip()
            mp.default_amount = default_amount
            db.commit()
        return RedirectResponse(url="/?tab=budget", status_code=303)
    
    @app.post("/mandatory/delete/{mp_id}")
    def delete_mandatory(mp_id: int, request: Request, db: Session = Depends(database.get_db)):
        user = get_current_user(request, db)
        if not user:
            return RedirectResponse(url="/", status_code=303)
        mp = db.query(models.MandatoryPayment).filter(models.MandatoryPayment.id == mp_id, models.MandatoryPayment.family_id == user.family_id).first()
        if mp and can_user_see(mp, user.id):
            db.delete(mp)
            db.commit()
        return RedirectResponse(url="/?tab=budget", status_code=303)

    return {
        "close_month_distribute": close_month_distribute,
        "reopen_budget_period": reopen_budget_period,
        "edit_mandatory": edit_mandatory,
        "delete_mandatory": delete_mandatory,
    }
