"""Legacy per-object visibility and chat permission helpers."""
from sqlalchemy.orm import Session

from . import models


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
