"""Legacy shopping list and store routes."""
import math
import secrets


def register_legacy_shopping_routes(
    app, database, models, Request, Session, Depends, Form, RedirectResponse,
    get_current_user, realtime, get_current_period_label, safe_external_url,
):
    """Register shopping endpoints with the existing family-scoped data rules."""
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
        if not user:
            return RedirectResponse(url="/", status_code=303)
        st = db.query(models.Store).filter(models.Store.id == store_id, models.Store.family_id == user.family_id).first()
        if st:
            db.delete(st)
            db.commit()
        return RedirectResponse(url="/?tab=shopping", status_code=303)
    
    @app.post("/shopping/add")
    def add_shopping(request: Request, name: str = Form(...), store_name: str = Form("Любой"), weight: str = Form(""), max_price: float = Form(0.0), product_url: str = Form(""), is_base: str = Form(None), db: Session = Depends(database.get_db)):
        user = get_current_user(request, db)
        if user and name.strip() and math.isfinite(max_price) and max_price >= 0:
            clean_name = name.strip()
            exists = db.query(models.ProductCatalog).filter(models.ProductCatalog.family_id == user.family_id, models.ProductCatalog.name.ilike(clean_name)).first()
            if not exists:
                db.add(models.ProductCatalog(family_id=user.family_id, name=clean_name.capitalize()))
            db.add(models.ShoppingItem(family_id=user.family_id, name=clean_name, store_name=store_name, weight=weight.strip(), max_price=max_price, product_url=safe_external_url(product_url), is_base_basket=(is_base == "on")))
            db.commit()
        return RedirectResponse(url="/?tab=shopping", status_code=303)
    
    @app.post("/shopping/update/{item_id}")
    def update_shopping_item(item_id: int, request: Request, name: str = Form(...), store_name: str = Form("Любой"), weight: str = Form(""), max_price: float = Form(0.0), actual_price: float = Form(0.0), product_url: str = Form(""), db: Session = Depends(database.get_db)):
        user = get_current_user(request, db)
        if not user:
            return RedirectResponse(url="/", status_code=303)
        item = db.query(models.ShoppingItem).filter(models.ShoppingItem.id == item_id, models.ShoppingItem.family_id == user.family_id).first()
        if item and name.strip() and math.isfinite(max_price) and max_price >= 0 and math.isfinite(actual_price) and actual_price >= 0:
            item.name = name.strip()
            item.store_name = store_name
            item.weight = weight.strip()
            item.max_price = max_price
            item.actual_price = actual_price
            item.product_url = safe_external_url(product_url)
            db.commit()
        return RedirectResponse(url="/?tab=shopping", status_code=303)
    
    @app.post("/shopping/toggle/{item_id}")
    async def toggle_shopping(item_id: int, request: Request, actual_spent: float = Form(0.0), db: Session = Depends(database.get_db)):
        user = get_current_user(request, db)
        if not user:
            return RedirectResponse(url="/", status_code=303)
        item = db.query(models.ShoppingItem).filter(models.ShoppingItem.id == item_id, models.ShoppingItem.family_id == user.family_id).first()
        if user and item and math.isfinite(actual_spent) and actual_spent >= 0:
            item.is_bought = not item.is_bought
            item.bought_at = realtime.now_msk() if item.is_bought else None
    
            if item.is_bought and actual_spent > 0:
                family = db.query(models.Family).filter(models.Family.id == user.family_id).first()
                db.add(models.Transaction(
                    family_id=user.family_id, user_id=user.id, author_name=user.display_name,
                    type="expense", category="Продукты", comment=f"Покупка: {item.name}",
                    amount=actual_spent, is_personal=False,
                    period_label=family.current_period or get_current_period_label(),
                    created_at=realtime.now_msk()
                ))
                await realtime.manager.broadcast_to_family(user.family_id, {"type": "budget_updated"})
    
            # Если все товары партии куплены — автоматически удаляем сообщение в Чате с помощником
            if item.is_bought and item.batch_id:
                # Autoflush выключен: сбрасываем флаг покупки перед подсчётом оставшихся товаров.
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
    
    @app.post("/shopping/delete_batch")
    async def delete_shopping_batch(request: Request, db: Session = Depends(database.get_db)):
        user = get_current_user(request, db)
        if not user:
            return RedirectResponse(url="/", status_code=303)
        form = await request.form()
        ids = list({int(x) for x in (form.get("selected_item_ids", "") or "").split(",") if x.strip().isdigit()})
        if ids:
            db.query(models.ShoppingItem).filter(
                models.ShoppingItem.family_id == user.family_id,
                models.ShoppingItem.is_base_basket == False,
                models.ShoppingItem.is_bought == True,
                models.ShoppingItem.id.in_(ids)
            ).delete(synchronize_session=False)
            db.commit()
        return RedirectResponse(url="/?tab=shopping", status_code=303)
    
    @app.post("/shopping/delete/{item_id}")
    def delete_shopping(item_id: int, request: Request, db: Session = Depends(database.get_db)):
        user = get_current_user(request, db)
        if not user:
            return RedirectResponse(url="/", status_code=303)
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
                db.add(models.ShoppingItem(family_id=user.family_id, name=b.name, store_name=b.store_name, max_price=b.max_price, product_url=b.product_url, is_base_basket=False))
            db.commit()
        return RedirectResponse(url="/?tab=shopping", status_code=303)
    
    @app.post("/shopping/send_to")
    async def send_shopping_list(request: Request, db: Session = Depends(database.get_db)):
        user = get_current_user(request, db)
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

    return {
        "add_store": add_store,
        "delete_store": delete_store,
        "add_shopping": add_shopping,
        "update_shopping_item": update_shopping_item,
        "toggle_shopping": toggle_shopping,
        "delete_shopping_batch": delete_shopping_batch,
        "delete_shopping": delete_shopping,
        "load_base_basket": load_base_basket,
        "send_shopping_list": send_shopping_list,
    }
