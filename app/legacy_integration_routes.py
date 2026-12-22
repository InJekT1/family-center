"""Legacy cross-module integrations, push subscriptions and status-button editing."""


def register_legacy_integration_routes(
    app, database, models, Request, Session, Depends, Form, RedirectResponse,
    get_current_user, realtime, can_access_chat_room, is_safe_push_endpoint,
    push_service, re,
):
    """Register routes that connect chat, shopping, push and family status UI."""
    @app.post("/shopping/import_from_chat/{msg_id}")
    def import_list_from_chat(msg_id: int, request: Request, db: Session = Depends(database.get_db)):
        user = get_current_user(request, db)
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
        service = push_service() if callable(push_service) else push_service
        if service:
            return {"public_key": service.get_vapid_keys()["public_key"]}
        return {"public_key": ""}
    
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
            else:
                db.add(models.PushSubscription(
                    user_id=user.id, endpoint=endpoint,
                    p256dh=p256dh, auth=auth
                ))
            db.commit()
        else:
            return {"status": "error", "message": "Недопустимый адрес или ключи push-подписки"}
        return {"status": "ok"}
    @app.post("/status/button/edit/{btn_id}")
    def edit_status_button(
        btn_id: int, request: Request,
        emoji: str = Form("⚡"), label: str = Form(...),
        is_active: str = Form(None), db: Session = Depends(database.get_db)
    ):
        user = get_current_user(request, db)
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
    return {
        "import_list_from_chat": import_list_from_chat,
        "forward_list_to_spouse": forward_list_to_spouse,
        "get_vapid_public": get_vapid_public,
        "save_push_subscription": save_push_subscription,
        "edit_status_button": edit_status_button,
    }
