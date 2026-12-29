"""Medication course and dose API routes for V2."""

import json
from datetime import date, datetime, timedelta
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from ...core.workspaces import personal_workspace_scope, workspace_owner_id
from ..identity.auth import require_csrf
from ..identity.models import User
from .models import MedicationCourse, MedicationDose, MedicationPayload, DosePayload


def _medication_course_scope(user):
    personal = personal_workspace_scope(
        MedicationCourse, user,
        shared_only=bool(getattr(user, "workspace_is_guest", False)),
    )
    if user.family_id is None:
        return personal
    if getattr(user, "workspace_is_guest", False):
        family_scope = (MedicationCourse.family_id == user.family_id) & MedicationCourse.is_shared.is_(True)
    else:
        family_scope = (MedicationCourse.family_id == user.family_id) & (
            MedicationCourse.is_shared.is_(True) | (MedicationCourse.owner_id == user.id)
        )
    return family_scope | personal


def _medication_dose_scope(user):
    personal = personal_workspace_scope(MedicationDose, user)
    if user.family_id is None:
        return personal
    return (MedicationDose.family_id == user.family_id) | personal


def _can_manage_owned_workspace_record(user, record):
    if record.owner_id == user.id:
        return True
    if getattr(user, "workspace_is_guest", False):
        return False
    return bool(getattr(user, "workspace_is_owner", False) or user.is_admin)

def register_medication_routes(router: APIRouter, session_dependency, health_user):
    @router.post("/api/v2/health/medication-courses", status_code=201)
    def create_medication_course(payload: MedicationPayload, _csrf: Annotated[None, Depends(require_csrf)], user: User = Depends(health_user), db: Session = Depends(session_dependency)):
        if getattr(user, "workspace_is_guest", False) and not payload.is_shared:
            raise HTTPException(status_code=422, detail="В общем пространстве гостю доступны только общие курсы")
        if payload.end_date and payload.end_date < payload.start_date:
            raise HTTPException(status_code=422, detail="Дата окончания раньше даты начала")
        item = MedicationCourse(family_id=user.family_id, owner_id=user.id, workspace_owner_id=workspace_owner_id(user), member_name=payload.member_name.strip(), medicine_name=payload.medicine_name.strip(), instructions=payload.instructions.strip(), start_date=payload.start_date.isoformat(), end_date=payload.end_date.isoformat() if payload.end_date else "", schedule_json=json.dumps(payload.schedule), is_shared=payload.is_shared, is_active=True)
        db.add(item)
        db.commit()
        db.refresh(item)
        return {"id": item.id, "member_name": item.member_name, "medicine_name": item.medicine_name, "start_date": item.start_date, "end_date": item.end_date, "schedule": payload.schedule, "is_shared": item.is_shared, "is_active": item.is_active}

    @router.get("/api/v2/health/medication-courses")
    def list_medication_courses(user: User = Depends(health_user), db: Session = Depends(session_dependency)):
        query = select(MedicationCourse).where(_medication_course_scope(user))
        rows = db.scalars(query.order_by(MedicationCourse.start_date.desc())).all()
        return {"items": [{"id": x.id, "member_name": x.member_name, "medicine_name": x.medicine_name, "instructions": x.instructions, "start_date": x.start_date, "end_date": x.end_date, "schedule": json.loads(x.schedule_json or "[]"), "is_shared": x.is_shared, "is_active": x.is_active, "can_edit": x.owner_id == user.id or _can_manage_owned_workspace_record(user, x)} for x in rows]}

    @router.patch("/api/v2/health/medication-courses/{course_id}")
    def update_medication_course(course_id: int, payload: MedicationPayload, _csrf: Annotated[None, Depends(require_csrf)], user: User = Depends(health_user), db: Session = Depends(session_dependency)):
        course_scope = _medication_course_scope(user)
        item = db.scalar(select(MedicationCourse).where(MedicationCourse.id == course_id, course_scope))
        if item is None:
            raise HTTPException(status_code=404, detail="Курс лечения не найден")
        if not _can_manage_owned_workspace_record(user, item):
            raise HTTPException(status_code=403, detail="Изменять курс может его автор или владелец пространства")
        if getattr(user, "workspace_is_guest", False) and not payload.is_shared:
            raise HTTPException(status_code=422, detail="В общем пространстве гостю доступны только общие курсы")
        if payload.end_date and payload.end_date < payload.start_date:
            raise HTTPException(status_code=422, detail="Дата окончания раньше даты начала")
        item.member_name = payload.member_name.strip()
        item.medicine_name = payload.medicine_name.strip()
        item.instructions = payload.instructions.strip()
        item.start_date = payload.start_date.isoformat()
        item.end_date = payload.end_date.isoformat() if payload.end_date else ""
        item.schedule_json = json.dumps(payload.schedule)
        item.is_shared = payload.is_shared
        db.commit()
        db.refresh(item)
        return {"id": item.id, "member_name": item.member_name, "medicine_name": item.medicine_name, "instructions": item.instructions, "start_date": item.start_date, "end_date": item.end_date, "schedule": payload.schedule, "is_shared": item.is_shared, "is_active": item.is_active}

    @router.post("/api/v2/health/medication-courses/{course_id}/doses", status_code=201)
    def record_dose(course_id: int, payload: DosePayload, _csrf: Annotated[None, Depends(require_csrf)], user: User = Depends(health_user), db: Session = Depends(session_dependency)):
        course_scope = _medication_course_scope(user)
        course = db.scalar(select(MedicationCourse).where(MedicationCourse.id == course_id, course_scope))
        if course is None or (course.owner_id != user.id and not course.is_shared):
            raise HTTPException(status_code=404, detail="Курс лечения не найден")
        if not course.is_active:
            raise HTTPException(status_code=409, detail="Курс лечения неактивен")
        try:
            scheduled = datetime.strptime(payload.scheduled_at, "%Y-%m-%dT%H:%M")
        except ValueError as exc:
            raise HTTPException(status_code=422, detail="Некорректная дата или время приёма") from exc
        scheduled_day = scheduled.date()
        course_start = date.fromisoformat(course.start_date)
        course_end = date.fromisoformat(course.end_date) if course.end_date else None
        if scheduled_day < course_start or (course_end is not None and scheduled_day > course_end):
            raise HTTPException(status_code=422, detail="Дата приёма находится вне периода курса")
        if scheduled.strftime("%H:%M") not in json.loads(course.schedule_json or "[]"):
            raise HTTPException(status_code=422, detail="Время приёма не входит в расписание курса")
        if db.scalar(select(MedicationDose).where(MedicationDose.course_id == course.id, MedicationDose.scheduled_at == payload.scheduled_at)):
            raise HTTPException(status_code=409, detail="Для этого времени отметка уже существует")
        item = MedicationDose(course_id=course.id, family_id=course.family_id, user_id=user.id, workspace_owner_id=course.workspace_owner_id or workspace_owner_id(user), scheduled_at=payload.scheduled_at, state=payload.state, note=payload.note.strip())
        db.add(item)
        db.commit()
        db.refresh(item)
        return {"id": item.id, "course_id": course.id, "scheduled_at": item.scheduled_at, "state": item.state, "note": item.note}

    @router.delete("/api/v2/health/medication-courses/{course_id}/doses/{dose_id}", status_code=204)
    def delete_dose(course_id: int, dose_id: int, _csrf: Annotated[None, Depends(require_csrf)], user: User = Depends(health_user), db: Session = Depends(session_dependency)):
        course_scope = _medication_course_scope(user)
        course = db.scalar(select(MedicationCourse).where(MedicationCourse.id == course_id, course_scope))
        if course is None:
            raise HTTPException(status_code=404, detail="Курс лечения не найден")
        dose = db.scalar(select(MedicationDose).where(MedicationDose.id == dose_id, MedicationDose.course_id == course_id, _medication_dose_scope(user)))
        if dose is None:
            raise HTTPException(status_code=404, detail="Отметка не найдена")
        if dose.user_id != user.id and not _can_manage_owned_workspace_record(user, course):
            raise HTTPException(status_code=403, detail="Удалить отметку может её автор, владелец курса или администратор")
        db.delete(dose)
        db.commit()
        return Response(status_code=204)

    @router.get("/api/v2/health/medication-courses/{course_id}/doses")
    def list_doses(course_id: int, user: User = Depends(health_user), db: Session = Depends(session_dependency)):
        course_scope = _medication_course_scope(user)
        course = db.scalar(select(MedicationCourse).where(MedicationCourse.id == course_id, course_scope))
        if course is None:
            raise HTTPException(status_code=404, detail="Курс лечения не найден")
        rows = db.scalars(select(MedicationDose).where(MedicationDose.course_id == course_id, _medication_dose_scope(user)).order_by(MedicationDose.scheduled_at.desc()).limit(200)).all()
        return {"items": [{"id": x.id, "scheduled_at": x.scheduled_at, "state": x.state, "note": x.note, "user_id": x.user_id, "can_delete": x.user_id == user.id or _can_manage_owned_workspace_record(user, course), "recorded_at": x.recorded_at.isoformat()} for x in rows]}


    @router.get("/api/v2/health/medication-courses/{course_id}/adherence")
    def medication_adherence(course_id: int, user: User = Depends(health_user),
                             db: Session = Depends(session_dependency)):
        course_scope = _medication_course_scope(user)
        course = db.scalar(select(MedicationCourse).where(
            MedicationCourse.id == course_id,
            course_scope,
        ))
        if course is None:
            raise HTTPException(status_code=404, detail="Курс лечения не найден")
        today = date.today()
        start = date.fromisoformat(course.start_date)
        end = min(date.fromisoformat(course.end_date), today) if course.end_date else today
        schedule = json.loads(course.schedule_json or "[]")
        expected_slots = set()
        if start <= end:
            day = start
            while day <= end:
                for scheduled_time in schedule:
                    expected_slots.add(f"{day.isoformat()}T{scheduled_time}")
                day += timedelta(days=1)
        now = datetime.now()
        due_slots = {slot for slot in expected_slots
                     if datetime.fromisoformat(slot) <= now}
        rows = db.scalars(select(MedicationDose).where(
            MedicationDose.course_id == course.id,
            _medication_dose_scope(user),
        )).all()
        recorded = {row.scheduled_at: row.state for row in rows if row.scheduled_at in due_slots}
        taken = sum(state == "taken" for state in recorded.values())
        skipped = sum(state == "skipped" for state in recorded.values())
        overdue_unrecorded = max(0, len(due_slots) - len(recorded))
        future_pending = len(expected_slots) - len(due_slots)
        denominator = taken + skipped
        return {
            "course_id": course.id,
            "expected_due_count": len(due_slots),
            "taken_count": taken,
            "skipped_count": skipped,
            "unrecorded_overdue_count": overdue_unrecorded,
            "future_pending_count": future_pending,
            "adherence_percent": round(taken / len(due_slots) * 100, 1) if due_slots else None,
            "recorded_count": denominator,
        }
