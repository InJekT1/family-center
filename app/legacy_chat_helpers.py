"""Legacy chat-room bootstrap and family quick-status defaults."""
from datetime import timedelta

from sqlalchemy.orm import Session

from . import models, realtime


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

    two_hours_ago = realtime.now_msk() - timedelta(hours=2)
    for m in db.query(models.ChatMessage).join(models.ChatRoom).filter(
        models.ChatRoom.chat_type == "assistant",
        models.ChatMessage.created_at < two_hours_ago,
        models.ChatMessage.deleted_at == None
    ).all():
        m.deleted_at = realtime.now_msk()

    today_start = realtime.now_msk().replace(hour=0, minute=0, second=0, microsecond=0)
    for t in db.query(models.TaskItem).filter(
        models.TaskItem.family_id == family_id,
        models.TaskItem.is_done == True,
        models.TaskItem.is_archived == False,
        models.TaskItem.completed_at < today_start
    ).all():
        t.is_archived = True

    db.commit()
