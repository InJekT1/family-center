"""Legacy application background jobs, isolated from the HTTP route module."""
import asyncio
import json
import logging
from datetime import timedelta

logger = logging.getLogger(__name__)
_SENT_PUSH_KEYS: set[str] = set()


def register_legacy_background_jobs(
    app, database, models, realtime, push_service, can_user_see
) -> None:
    """Register the legacy push scheduler and daily backup worker on app startup."""

    def run_scheduled_push_tick(push_service_override=None):
        active_push_service = (
            push_service_override if push_service_override is not None else push_service
        )
        if not active_push_service:
            return
        now_dt = realtime.now_msk()
        current_minute = now_dt.strftime("%Y-%m-%dT%H:%M")
        in_60_minutes = (now_dt + timedelta(minutes=60)).strftime("%Y-%m-%dT%H:%M")
        today_month_day = now_dt.strftime("%m-%d")

        with database.SessionLocal() as db:
            for family in db.query(models.Family).all():
                members = db.query(models.User).filter(
                    models.User.family_id == family.id
                ).all()
                if not members:
                    continue

                reminders = db.query(models.CalendarReminder).filter(
                    models.CalendarReminder.family_id == family.id
                ).all()
                for reminder in reminders:
                    if (reminder.remind_at or "")[:16] == current_minute:
                        key = f"cal_{reminder.id}_{current_minute}"
                        if key not in _SENT_PUSH_KEYS:
                            _SENT_PUSH_KEYS.add(key)
                            targets = [
                                user.id for user in members
                                if user.show_tasks and can_user_see(reminder, user.id)
                            ]
                            active_active_push_service.send_push_to_users(
                                targets, "⏰ Напоминание", reminder.title, "/?tab=tasks", db
                            )

                task_lists = db.query(models.TaskList).filter(
                    models.TaskList.family_id == family.id,
                    models.TaskList.is_archived == False,
                ).all()
                for task_list in task_lists:
                    try:
                        scheduled_reminders = json.loads(task_list.reminders_json or "[]")
                    except Exception:
                        scheduled_reminders = []
                    if any(str(item)[:16] == current_minute for item in scheduled_reminders):
                        key = f"tl_{task_list.id}_{current_minute}"
                        if key not in _SENT_PUSH_KEYS:
                            _SENT_PUSH_KEYS.add(key)
                            targets = [
                                user.id for user in members
                                if user.show_tasks and can_user_see(task_list, user.id)
                            ]
                            active_push_service.send_push_to_users(
                                targets, "📋 Список задач", task_list.title, "/?tab=tasks", db
                            )

                treatments = db.query(models.ActiveTreatmentCourse).filter(
                    models.ActiveTreatmentCourse.family_id == family.id,
                    models.ActiveTreatmentCourse.is_active == True,
                ).all()
                for treatment in treatments:
                    if treatment.next_dose_at and treatment.next_dose_at.strftime(
                        "%Y-%m-%dT%H:%M"
                    ) == current_minute:
                        key = f"med_{treatment.id}_{current_minute}"
                        if key not in _SENT_PUSH_KEYS:
                            _SENT_PUSH_KEYS.add(key)
                            targets = [user.id for user in members if user.show_health]
                            active_push_service.send_push_to_users(
                                targets,
                                f"💊 Приём лекарства: {treatment.patient_name}",
                                f"{treatment.medicine_name} ({treatment.dosage})",
                                "/?tab=health",
                                db,
                            )

                appointments = db.query(models.DoctorAppointment).filter(
                    models.DoctorAppointment.family_id == family.id,
                    models.DoctorAppointment.is_completed == False,
                ).all()
                for appointment in appointments:
                    visit_minute = (appointment.visit_at or "")[:16]
                    if visit_minute in (current_minute, in_60_minutes):
                        key = f"vis_{appointment.id}_{visit_minute}_{current_minute}"
                        if key not in _SENT_PUSH_KEYS:
                            _SENT_PUSH_KEYS.add(key)
                            prefix = (
                                "Через 1 час врач"
                                if visit_minute == in_60_minutes
                                else "Время приёма у врача"
                            )
                            targets = [user.id for user in members if user.show_health]
                            active_push_service.send_push_to_users(
                                targets,
                                f"🩺 {prefix}",
                                f"{appointment.patient_name} — {appointment.specialty}",
                                "/?tab=health",
                                db,
                            )

                if now_dt.strftime("%H:%M") == "09:00":
                    birthdays = db.query(models.Birthday).filter(
                        models.Birthday.family_id == family.id
                    ).all()
                    for birthday in birthdays:
                        if (birthday.birth_date or "")[5:10] == today_month_day:
                            key = f"bday_{birthday.id}_{now_dt.strftime('%Y-%m-%d')}"
                            if key not in _SENT_PUSH_KEYS:
                                _SENT_PUSH_KEYS.add(key)
                                targets = [
                                    user.id for user in members
                                    if user.show_bdays and can_user_see(birthday, user.id)
                                ]
                                active_push_service.send_push_to_users(
                                    targets,
                                    "🎂 День рождения сегодня!",
                                    birthday.person_name,
                                    "/?tab=tasks",
                                    db,
                                )

    async def push_scheduler_loop():
        while True:
            try:
                await asyncio.to_thread(run_scheduled_push_tick)
            except Exception:
                logger.exception("Scheduled push tick failed")
            await asyncio.sleep(30)

    async def daily_database_backup_loop():
        while True:
            try:
                backup_path = await asyncio.to_thread(
                    realtime.create_daily_database_backup, database.engine, 14
                )
                if backup_path:
                    logger.info("Verified database backup created: %s", backup_path)
            except Exception:
                logger.exception("Daily database backup failed; existing backups were retained")
            await asyncio.sleep(24 * 60 * 60)

    async def start_background_jobs():
        asyncio.create_task(push_scheduler_loop())
        asyncio.create_task(daily_database_backup_loop())

    app.router.on_startup.append(start_background_jobs)
    return run_scheduled_push_tick
