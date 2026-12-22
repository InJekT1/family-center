"""Legacy family controls, quick-status and shopping-fund routes."""
import json
import math


def register_legacy_family_controls_routes(
    app, database, models, Request, Session, Depends, Form, RedirectResponse,
    get_current_user, realtime, can_user_see, get_current_period_label,
    push_service,
):
    """Register family visibility, status and shopping-fund endpoints."""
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
            service = push_service() if callable(push_service) else push_service
            if service:
                service.send_push_to_users(
                    [uid for uid in status_targets if uid != user.id],
                    f"⚡ {user.display_name}", status_text.strip(), "/?tab=today", db
                )
        return RedirectResponse(url="/?tab=today", status_code=303)
    
    @app.post("/status/button/add")
    def add_status_button(request: Request, emoji: str = Form("🚗"), label: str = Form(...), db: Session = Depends(database.get_db)):
        user = get_current_user(request, db)
        if user and label.strip():
            db.add(models.QuickStatusButton(family_id=user.family_id, emoji=emoji.strip() or "⚡", label=label.strip()))
            db.commit()
        return RedirectResponse(url="/?tab=settings", status_code=303)
    
    @app.post("/status/button/delete/{btn_id}")
    def delete_status_button(btn_id: int, request: Request, db: Session = Depends(database.get_db)):
        user = get_current_user(request, db)
        if not user:
            return RedirectResponse(url="/", status_code=303)
        btn = db.query(models.QuickStatusButton).filter(models.QuickStatusButton.id == btn_id, models.QuickStatusButton.family_id == user.family_id).first()
        if btn:
            db.delete(btn)
            db.commit()
        return RedirectResponse(url="/?tab=settings", status_code=303)
    
    # --- РЕЗЕРВНЫЕ ФОНДЫ ПОКУПОК, ЗАКРЫТИЕ ЧЕКА И МЕНЮ НА НЕДЕЛЮ ---
    @app.post("/shopping/fund/topup")
    async def topup_shopping_fund(request: Request, fund_type: str = Form("food"), amount: float = Form(...), deduct_budget: str = Form(None), db: Session = Depends(database.get_db)):
        user = get_current_user(request, db)
        if user and math.isfinite(amount) and amount > 0 and fund_type in ("food", "household"):
            family = db.query(models.Family).filter(models.Family.id == user.family_id).first()
            if not family:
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
                    type="expense", category="Продукты", comment=f_title, amount=amount,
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
        db: Session = Depends(database.get_db)
    ):
        user = get_current_user(request, db)
        if user and fund_type in ("food", "household"):
            family = db.query(models.Family).filter(models.Family.id == user.family_id).first()
            if not family:
                return RedirectResponse(url="/?tab=shopping", status_code=303)
            bank = db.query(models.PiggyBank).filter(models.PiggyBank.id == target_bank_id, models.PiggyBank.family_id == user.family_id).first()
            if bank and not can_user_see(bank, user.id):
                bank = None
            if not bank:
                bank = db.query(models.PiggyBank).filter(models.PiggyBank.family_id == user.family_id, models.PiggyBank.is_main == True).first()
                if bank and not can_user_see(bank, user.id):
                    bank = None
            if fund_type == "household":
                rem = family.household_fund_budget - family.household_fund_spent
                if rem > 0 and bank:
                    bank.current_amount += rem
                    family.household_fund_spent = family.household_fund_budget
            else:
                rem = family.food_fund_budget - family.food_fund_spent
                if rem > 0 and bank:
                    bank.current_amount += rem
                    family.food_fund_spent = family.food_fund_budget
            db.commit()
        return RedirectResponse(url="/?tab=shopping", status_code=303)
    
    @app.post("/shopping/close_receipt")
    def close_shopping_receipt(
        request: Request,
        fund_type: str = Form("food"),
        receipt_total: float = Form(...),
        selected_item_ids: str = Form(""),
        db: Session = Depends(database.get_db)
    ):
        user = get_current_user(request, db)
        if user and math.isfinite(receipt_total) and receipt_total > 0 and fund_type in ("food", "household"):
            family = db.query(models.Family).filter(models.Family.id == user.family_id).first()
            if not family:
                return RedirectResponse(url="/?tab=shopping", status_code=303)
            ids = list({int(x) for x in selected_item_ids.split(",") if x.strip().isdigit()})
            if not ids:
                return RedirectResponse(url="/?tab=shopping", status_code=303)
            q = db.query(models.ShoppingItem).filter(
                models.ShoppingItem.family_id == user.family_id,
                models.ShoppingItem.is_base_basket == False,
                models.ShoppingItem.is_bought == True,
                models.ShoppingItem.id.in_(ids)
            )
            bought_items = q.all()
            items_payload = []
            now_dt = realtime.now_msk()
            for it in bought_items:
                label = f"{it.name} ({it.weight})" if it.weight else it.name
                items_payload.append({"name": label, "store": it.store_name or "Любой", "price": it.actual_price or 0.0})
            if not items_payload:
                return RedirectResponse(url="/?tab=shopping", status_code=303)
            if fund_type == "household":
                family.household_fund_spent += receipt_total
            else:
                family.food_fund_spent += receipt_total
            db.add(models.PurchaseReceipt(
                family_id=user.family_id, user_name=user.display_name, fund_type=fund_type,
                total_amount=receipt_total, items_json=json.dumps(items_payload, ensure_ascii=False), created_at=now_dt
            ))
            # The receipt is the archive record; remove checked products from the active list.
            for it in bought_items:
                db.delete(it)
            db.commit()
        return RedirectResponse(url="/?tab=shopping", status_code=303)

    return {
        "update_module_visibility": update_module_visibility,
        "send_quick_status": send_quick_status,
        "add_status_button": add_status_button,
        "delete_status_button": delete_status_button,
        "topup_shopping_fund": topup_shopping_fund,
        "transfer_shopping_fund_rem": transfer_shopping_fund_rem,
        "close_shopping_receipt": close_shopping_receipt,
    }
