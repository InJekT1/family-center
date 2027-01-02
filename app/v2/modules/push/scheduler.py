"""Single-process V2 reminder scheduler; idempotency keys guard duplicate minute ticks."""
import asyncio
import json
import logging
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from sqlalchemy import select

from ..identity.models import User
from ..family.models import WorkspaceAccess
from ..tasks.models import Task, TaskAssignee
from ..calendar.models import CalendarEvent
from ..birthdays.models import Birthday
from ..finance.models import FinanceMandatoryPayment, FinanceMandatoryPaymentRun, FinancePeriod
from ..extended.models import MedicationCourse, MedicationDose, VehicleProfile, ChatRoomV2, ChatMessageV2
from .service import send_push_to_user

logger = logging.getLogger(__name__)
_sent_keys: set[str] = set()


def _workspace_users_for_record(db, user, model, record):
    """Select recipients only from the same access scope as the underlying V2 record."""
    owner_id = getattr(record, "workspace_owner_id", None) or getattr(record, "owner_id", None) or getattr(record, "created_by", None)
    if record.family_id is not None:
        family_users = db.scalars(select(User).where(User.family_id == record.family_id)).all()
        if bool(getattr(record, "is_shared", False)):
            return family_users
        return [member for member in family_users if member.id == getattr(record, "owner_id", owner_id)]

    recipients = set([owner_id] if owner_id is not None else [])
    if bool(getattr(record, "is_shared", False)) and owner_id is not None:
        access_flag = (
            "can_auto" if model is VehicleProfile
            else "can_home" if model is Birthday
            else "can_health"
        )
        grants = db.scalars(select(WorkspaceAccess).where(
            WorkspaceAccess.owner_id == owner_id,
            WorkspaceAccess.is_active.is_(True),
            getattr(WorkspaceAccess, access_flag).is_(True),
        )).all()
        recipients.update(grant.member_id for grant in grants)
    if not recipients:
        return []
    return db.scalars(select(User).where(User.id.in_(recipients))).all()



def _calendar_event_recipients(db, event):
    try:
        allowed_ids = {int(value) for value in (event.allowed_users or "").split(",") if value.strip().isdigit()}
    except (TypeError, ValueError):
        allowed_ids = set()
    if event.family_id is not None:
        members = db.scalars(select(User).where(User.family_id == event.family_id)).all()
        return [
            member.id for member in members
            if member.id == event.created_by
            or member.is_admin
            or (member.id in allowed_ids if allowed_ids else bool(event.is_shared))
        ]

    owner_id = event.workspace_owner_id or event.created_by
    candidates = {owner_id, event.created_by}
    if event.is_shared and owner_id is not None:
        grants = db.scalars(select(WorkspaceAccess).where(
            WorkspaceAccess.owner_id == owner_id,
            WorkspaceAccess.is_active.is_(True),
            WorkspaceAccess.can_tasks.is_(True),
        )).all()
        candidates.update(grant.member_id for grant in grants
                         if not allowed_ids or grant.member_id in allowed_ids)
    return list(candidates)


def _send_once(db, key, targets, title, body, url, category):
    if key in _sent_keys:
        return
    _sent_keys.add(key)
    for target_id in set(targets):
        send_push_to_user(db, target_id, title, body, url, category)


def run_push_scheduler_tick(session_factory, timezone_name="Europe/Moscow"):
    now = datetime.now(ZoneInfo(timezone_name)).replace(tzinfo=None)
    minute = now.replace(second=0, microsecond=0)
    window_end = minute + timedelta(minutes=1)
    with session_factory() as db:
        # Tasks: deliver when due_at enters the current minute to creator and assigned users.
        tasks = db.scalars(select(Task).where(Task.is_completed.is_(False), Task.is_archived.is_(False),
            Task.due_at >= minute, Task.due_at < window_end)).all()
        for task in tasks:
            assigned = db.scalars(select(TaskAssignee.user_id).where(TaskAssignee.task_id == task.id)).all()
            recipients = set(assigned or [task.created_by])
            _send_once(db, f"task:{task.id}:{minute.isoformat()}", recipients,
                       "📋 Срок задачи", task.title, "/?section=tasks", "tasks")

        events = db.scalars(select(CalendarEvent).where(CalendarEvent.is_completed.is_(False),
            CalendarEvent.starts_at >= minute, CalendarEvent.starts_at < window_end)).all()
        for event in events:
            recipients = _calendar_event_recipients(db, event)
            _send_once(db, f"event:{event.id}:{minute.isoformat()}", recipients,
                       "📅 Событие календаря", event.title, "/?section=calendar", "calendar")

        # Medication course slots: skip if the user already recorded a taken/skipped dose.
        today = minute.strftime("%Y-%m-%d")
        time_slot = minute.strftime("%H:%M")
        courses = db.scalars(select(MedicationCourse).where(MedicationCourse.is_active.is_(True),
            MedicationCourse.start_date <= today,
            (MedicationCourse.end_date == "") | (MedicationCourse.end_date >= today))).all()
        for course in courses:
            if time_slot not in json.loads(course.schedule_json or "[]"):
                continue
            scheduled = f"{today}T{time_slot}"
            recorded = db.scalar(select(MedicationDose.id).where(
                MedicationDose.course_id == course.id, MedicationDose.scheduled_at == scheduled))
            if recorded:
                continue
            recipients = [u.id for u in _workspace_users_for_record(db, None, MedicationCourse, course)]
            _send_once(db, f"med:{course.id}:{scheduled}", recipients,
                       "💊 Время приёма лекарства", f"{course.member_name}: {course.medicine_name}",
                       "/?section=health", "health")

        # OSAGO expiry: daily alert in the seven-day lead window (one alert per vehicle/day).
        today_date = minute.date()
        # Birthdays: one family/workspace reminder at 09:00 on the birthday.
        if minute.hour == 9:
            birthdays = db.scalars(select(Birthday)).all()
            for birthday in birthdays:
                try:
                    birth_date = datetime.strptime(birthday.birth_date, "%Y-%m-%d").date()
                except (TypeError, ValueError):
                    continue
                if (birth_date.month, birth_date.day) != (today_date.month, today_date.day):
                    continue
                recipients = [u.id for u in _workspace_users_for_record(db, None, Birthday, birthday)]
                _send_once(db, f"birthday:{birthday.id}:{today_date.isoformat()}", recipients,
                           "🎂 День рождения", birthday.person_name, "/?section=family", "birthdays")

        # Mandatory payment reminders; paid records in the current period are skipped.
        if minute.hour == 9:
            payments = db.scalars(select(FinanceMandatoryPayment).where(
                FinanceMandatoryPayment.is_active.is_(True),
                FinanceMandatoryPayment.due_day == today_date.day,
            )).all()
            for payment in payments:
                period_query = select(FinancePeriod).where(
                    FinancePeriod.start_date <= today_date, FinancePeriod.end_date >= today_date
                )
                if payment.family_id is not None:
                    period_query = period_query.where(FinancePeriod.family_id == payment.family_id)
                else:
                    period_query = period_query.where(FinancePeriod.family_id.is_(None),
                        FinancePeriod.workspace_owner_id == payment.workspace_owner_id)
                period = db.scalar(period_query)
                if period and db.scalar(select(FinanceMandatoryPaymentRun.id).where(
                    FinanceMandatoryPaymentRun.mandatory_payment_id == payment.id,
                    FinanceMandatoryPaymentRun.period_id == period.id,
                )):
                    continue
                if payment.family_id is not None and payment.is_shared:
                    recipients = [u.id for u in db.scalars(select(User).where(User.family_id == payment.family_id)).all()]
                elif payment.owner_id:
                    recipients = [payment.owner_id]
                    if payment.is_shared and payment.workspace_owner_id:
                        grants = db.scalars(select(WorkspaceAccess).where(
                            WorkspaceAccess.owner_id == payment.workspace_owner_id,
                            WorkspaceAccess.is_active.is_(True),
                            WorkspaceAccess.can_finance.is_(True),
                        )).all()
                        recipients.extend(grant.member_id for grant in grants)
                else:
                    recipients = []
                _send_once(db, f"mandatory-payment:{payment.id}:{today_date.isoformat()}", recipients,
                           "💳 Срок обязательного платежа", payment.title, "/?section=finance", "finance")

        vehicles = db.scalars(select(VehicleProfile).where(VehicleProfile.osago_expires_on.is_not(None))).all()
        for vehicle in vehicles:
            try:
                expiry = datetime.strptime(vehicle.osago_expires_on, "%Y-%m-%d").date()
            except (TypeError, ValueError):
                continue
            days_left = (expiry - today_date).days
            if 0 <= days_left <= 7 and minute.hour == 9:
                recipients = [u.id for u in _workspace_users_for_record(db, None, VehicleProfile, vehicle)]
                _send_once(db, f"osago:{vehicle.id}:{today_date.isoformat()}", recipients,
                           "🚗 Скоро закончится ОСАГО", f"{vehicle.name}: осталось {days_left} дн.",
                           "/?section=auto", "finance")

        # Chat: notify room members about messages created in the last minute, excluding sender.
        messages = db.scalars(select(ChatMessageV2).where(
            ChatMessageV2.created_at >= minute, ChatMessageV2.created_at < window_end)).all()
        for message in messages:
            room = db.get(ChatRoomV2, message.room_id)
            if room is None:
                continue
            try:
                members = set(json.loads(room.member_ids_json or "[]"))
            except (TypeError, ValueError):
                members = set()
            if room.room_type == "family":
                if room.is_shared and room.family_id:
                    members.update(u.id for u in db.scalars(select(User).where(User.family_id == room.family_id)).all())
                else:
                    # Private family rooms are visible to their owner only.
                    members = {room.owner_id}
            members.discard(message.sender_id)
            _send_once(db, f"chat:{message.id}", members,
                       "💬 Новое сообщение", message.body[:180], "/?section=chat", "chat")


async def push_scheduler_loop(session_factory, timezone_name):
    while True:
        try:
            await asyncio.to_thread(run_push_scheduler_tick, session_factory, timezone_name)
        except asyncio.CancelledError:
            raise
        except Exception:
            logger.exception("V2 push scheduler tick failed")
        await asyncio.sleep(30)
