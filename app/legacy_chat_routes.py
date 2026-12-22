"""Legacy chat rooms, messages and private voice-message routes."""
import os
import re
import secrets
from datetime import datetime, timedelta


def register_legacy_chat_routes(
    app, database, models, Request, Session, Depends, Form, UploadFile, File,
    RedirectResponse, Response, FileResponse, get_current_user, realtime,
    health_ai, chat_room_recipient_ids, push_service, voice_upload_dir,
):
    @app.post("/chat/room/clear_period/{room_id}")
    def clear_chat_period(room_id: int, request: Request, date_from: str = Form(...), date_to: str = Form(...), db: Session = Depends(database.get_db)):
        user = get_current_user(request, db)
        if not user:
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

    @app.post("/chat/room/create")
    def create_chat_room(request: Request, chat_type: str = Form("direct"), target_user_id: int = Form(0), group_title: str = Form(""), db: Session = Depends(database.get_db)):
        user = get_current_user(request, db)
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
        active_push_service = push_service() if callable(push_service) else push_service
        if rm.chat_type == "group" and not rm.member_ids and active_push_service:
            push_targets = [uid for uid in recipient_ids if uid != user.id]
            active_push_service.send_push_to_users(push_targets, f"💬 {user.display_name}", msg.text[:90], f"/?tab=chat&room_id={room_id}", db)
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
        active_voice_upload_dir = voice_upload_dir() if callable(voice_upload_dir) else voice_upload_dir
        path = os.path.join(active_voice_upload_dir, filename)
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
            active_voice_upload_dir = voice_upload_dir() if callable(voice_upload_dir) else voice_upload_dir
            os.makedirs(active_voice_upload_dir, exist_ok=True)
            fpath = os.path.join(active_voice_upload_dir, fname)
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
            active_push_service = push_service() if callable(push_service) else push_service
            if rm.chat_type == "group" and not rm.member_ids and active_push_service:
                # One notification per voice message; avoid duplicate generic + voice pushes.
                push_targets = [uid for uid in recipient_ids if uid != user.id]
                active_push_service.send_push_to_users(push_targets, f"🎤 {user.display_name}", f"Голосовое сообщение ({duration} сек.)", f"/?tab=chat&room_id={room_id}", db)
            return {"status": "ok", "message": payload}
        return {"status": "error"}
    return {
        "clear_chat_period": clear_chat_period,
        "create_chat_room": create_chat_room,
        "delete_chat_room": delete_chat_room,
        "api_send_chat_message": api_send_chat_message,
        "api_edit_chat_message": api_edit_chat_message,
        "api_delete_chat_message": api_delete_chat_message,
        "get_private_voice": get_private_voice,
        "api_send_chat_voice": api_send_chat_voice,
    }
