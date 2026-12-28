from ...core.workspaces import personal_workspace_scope, require_workspace_user, workspace_owner_id
from datetime import date, datetime, timedelta
from typing import Annotated
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response, status
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator
from sqlalchemy import Boolean, Float, ForeignKey, Integer, String, Text, or_, select
from sqlalchemy.orm import Mapped, Session, mapped_column

from ...core.database import Base
from ..identity.auth import require_csrf
from ..identity.dependencies import build_current_user_dependency
from ..identity.models import User


class HealthRecord(Base):
    __tablename__ = "health_records_v2"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    family_id: Mapped[int | None] = mapped_column(ForeignKey("families.id", ondelete="CASCADE"), nullable=True, index=True)
    owner_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    workspace_owner_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), nullable=True, index=True)
    member_name: Mapped[str] = mapped_column(String(120), nullable=False)
    record_type: Mapped[str] = mapped_column(String(24), nullable=False, default="note")
    title: Mapped[str] = mapped_column(String(180), nullable=False)
    details: Mapped[str] = mapped_column(Text, nullable=False, default="")
    event_date: Mapped[str] = mapped_column(String(10), nullable=False, default="")
    reminder_date: Mapped[str] = mapped_column(String(10), nullable=False, default="")
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="planned")
    is_shared: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)


_TYPES = {"appointment", "medication", "vaccination", "measurement", "note"}
_STATUSES = {"planned", "active", "completed", "cancelled"}


class ChildMeasurement(Base):
    __tablename__ = "child_measurements_v2"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    family_id: Mapped[int | None] = mapped_column(ForeignKey("families.id", ondelete="CASCADE"), nullable=True, index=True)
    owner_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    workspace_owner_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), nullable=True, index=True)
    member_name: Mapped[str] = mapped_column(String(120), nullable=False)
    measured_on: Mapped[str] = mapped_column(String(10), nullable=False, index=True)
    height_cm: Mapped[float | None] = mapped_column(Float, nullable=True)
    weight_kg: Mapped[float | None] = mapped_column(Float, nullable=True)
    notes: Mapped[str] = mapped_column(String(500), nullable=False, default="")
    is_shared: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)


class ChildMeasurementPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    member_name: str = Field(min_length=1, max_length=120)
    measured_on: str
    height_cm: float | None = Field(default=None, gt=20, le=250)
    weight_kg: float | None = Field(default=None, gt=0.5, le=300)
    notes: str = Field(default="", max_length=500)
    is_shared: bool = False

    @field_validator("member_name")
    @classmethod
    def clean_member(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Укажите имя члена семьи")
        return value

    @field_validator("measured_on")
    @classmethod
    def validate_measurement_date(cls, value: str) -> str:
        try:
            parsed = date.fromisoformat(value)
        except ValueError as exc:
            raise ValueError("Дата должна быть в формате ГГГГ-ММ-ДД") from exc
        if parsed.isoformat() != value:
            raise ValueError("Дата должна быть в формате ГГГГ-ММ-ДД")
        return value

    @model_validator(mode="after")
    def require_measurement_value(self):
        if self.height_cm is None and self.weight_kg is None:
            raise ValueError("Укажите рост или вес")
        return self


class HealthRecordPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    member_name: str = Field(min_length=1, max_length=120)
    record_type: str = "note"
    title: str = Field(min_length=1, max_length=180)
    details: str = Field(default="", max_length=5000)
    event_date: str = Field(default="", max_length=10)
    reminder_date: str = Field(default="", max_length=10)
    status: str = "planned"
    is_shared: bool = False

    @field_validator("member_name", "title")
    @classmethod
    def clean_required(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Это поле обязательно")
        return value

    @field_validator("record_type")
    @classmethod
    def validate_type(cls, value: str) -> str:
        if value not in _TYPES:
            raise ValueError("Неизвестный тип медицинской записи")
        return value

    @field_validator("status")
    @classmethod
    def validate_status(cls, value: str) -> str:
        if value not in _STATUSES:
            raise ValueError("Неизвестный статус записи")
        return value

    @field_validator("event_date", "reminder_date")
    @classmethod
    def validate_date(cls, value: str) -> str:
        if value:
            try:
                parsed = date.fromisoformat(value)
            except ValueError as exc:
                raise ValueError("Дата должна быть в формате ГГГГ-ММ-ДД") from exc
            if parsed.isoformat() != value:
                raise ValueError("Дата должна быть в формате ГГГГ-ММ-ДД")
        return value


def _is_workspace_guest(user: User) -> bool:
    return bool(getattr(user, "workspace_is_guest", False))


def _can_manage_shared_health(user: User) -> bool:
    if getattr(user, "workspace_is_guest", False):
        return False
    return bool(getattr(user, "workspace_is_owner", False) or user.is_admin)


def _serialize(item: HealthRecord, user_id: int) -> dict:
    return {
        "id": item.id, "member_name": item.member_name, "record_type": item.record_type,
        "title": item.title, "details": item.details, "event_date": item.event_date,
        "reminder_date": item.reminder_date, "status": item.status,
        "is_shared": item.is_shared, "is_owner": item.owner_id == user_id,
    }


def list_health_records(db: Session, user: User, record_type: str = "",
                        member_name: str = "", status_filter: str = "",
                        date_from: str = "", date_to: str = "") -> list[dict]:
    # Standalone accounts use NULL family_id and are scoped strictly by owner.
    # Family/workspace views see shared records plus their own private records.
    personal = personal_workspace_scope(HealthRecord, user, shared_only=_is_workspace_guest(user))
    if user.family_id is None:
        scope = personal
    elif _is_workspace_guest(user):
        scope = (HealthRecord.family_id == user.family_id) & HealthRecord.is_shared.is_(True)
    else:
        scope = (HealthRecord.family_id == user.family_id) & (
            or_(HealthRecord.is_shared.is_(True), HealthRecord.owner_id == user.id)
        )
    query = select(HealthRecord).where(scope).order_by(
        HealthRecord.reminder_date.asc(), HealthRecord.event_date.asc(), HealthRecord.id.desc()
    )
    items = [_serialize(item, user.id) for item in db.scalars(query).all()]
    type_key, member_key, status_key = record_type.strip().casefold(), member_name.strip().casefold(), status_filter.strip().casefold()
    return [item for item in items
            if (not type_key or item["record_type"].casefold() == type_key)
            and (not member_key or member_key in item["member_name"].casefold())
            and (not status_key or item["status"].casefold() == status_key)
            and (not date_from or (item["event_date"] and item["event_date"] >= date_from))
            and (not date_to or (item["event_date"] and item["event_date"] <= date_to))]


def list_upcoming_reminders(
    db: Session,
    user: User,
    today: date | None = None,
    timezone_name: str = "Europe/Moscow",
    days_ahead: int = 30,
) -> list[dict]:
    reference = today or datetime.now(ZoneInfo(timezone_name)).date()
    limit = (reference + timedelta(days=days_ahead)).isoformat()
    return [
        item for item in list_health_records(db, user)
        if item["reminder_date"] and reference.isoformat() <= item["reminder_date"] <= limit
        and item["status"] in {"planned", "active"}
    ]


def _require_family(user: User) -> None:
    if not user.family_id:
        raise HTTPException(status_code=409, detail="Сначала создайте семью или присоединитесь к ней")


def _editable(db: Session, user: User, record_id: int) -> HealthRecord:
    personal = personal_workspace_scope(HealthRecord, user, shared_only=_is_workspace_guest(user))
    scope = (
        personal if user.family_id is None
        else ((HealthRecord.family_id == user.family_id) & (
            HealthRecord.is_shared.is_(True) if _is_workspace_guest(user)
            else or_(HealthRecord.is_shared.is_(True), HealthRecord.owner_id == user.id)
        ))
    )
    item = db.scalar(select(HealthRecord).where(HealthRecord.id == record_id, scope))
    if item is None:
        raise HTTPException(status_code=404, detail="Медицинская запись не найдена")
    if item.owner_id != user.id and (not _can_manage_shared_health(user) or not item.is_shared):
        raise HTTPException(status_code=403, detail="Изменять запись может её автор или администратор общей записи")
    return item


def _save(db: Session, item: HealthRecord, user: User) -> dict:
    db.add(item)
    db.commit()
    db.refresh(item)
    return _serialize(item, user.id)


def build_health_router(session_dependency):
    router = APIRouter(prefix="/api/v2/health/records", tags=["health"])
    current_user = require_workspace_user("health", session_dependency)

    @router.get("")
    def get_records(
        record_type: str = Query(default="", max_length=24),
        member: str = Query(default="", max_length=120),
        status_filter: str = Query(default="", alias="status", max_length=20),
        date_from: str = Query(default="", max_length=10),
        date_to: str = Query(default="", max_length=10),
        user: User = Depends(current_user), db: Session = Depends(session_dependency),
    ):
        if record_type and record_type not in _TYPES:
            raise HTTPException(status_code=422, detail="Неизвестный тип медицинской записи")
        if status_filter and status_filter not in _STATUSES:
            raise HTTPException(status_code=422, detail="Неизвестный статус записи")
        for value in (date_from, date_to):
            if value:
                try:
                    parsed = date.fromisoformat(value)
                except ValueError as exc:
                    raise HTTPException(status_code=422, detail="Дата должна быть в формате ГГГГ-ММ-ДД") from exc
                if parsed.isoformat() != value:
                    raise HTTPException(status_code=422, detail="Дата должна быть в формате ГГГГ-ММ-ДД")
        if date_from and date_to and date_from > date_to:
            raise HTTPException(status_code=422, detail="Начальная дата не может быть позже конечной")
        return {"items": list_health_records(db, user, record_type, member, status_filter, date_from, date_to)}

    @router.get("/measurements")
    def get_measurements(
        member: str = Query(default="", max_length=120),
        date_from: str = Query(default="", max_length=10),
        date_to: str = Query(default="", max_length=10),
        user: User = Depends(current_user), db: Session = Depends(session_dependency),
    ):
        for value in (date_from, date_to):
            if value:
                try:
                    parsed = date.fromisoformat(value)
                except ValueError as exc:
                    raise HTTPException(status_code=422, detail="Дата должна быть в формате ГГГГ-ММ-ДД") from exc
                if parsed.isoformat() != value:
                    raise HTTPException(status_code=422, detail="Дата должна быть в формате ГГГГ-ММ-ДД")
        if date_from and date_to and date_from > date_to:
            raise HTTPException(status_code=422, detail="Начальная дата не может быть позже конечной")
        personal = personal_workspace_scope(ChildMeasurement, user, shared_only=_is_workspace_guest(user))
        if user.family_id is None:
            scope = personal
        elif _is_workspace_guest(user):
            scope = (ChildMeasurement.family_id == user.family_id) & ChildMeasurement.is_shared.is_(True)
        else:
            scope = (ChildMeasurement.family_id == user.family_id) & (
                or_(ChildMeasurement.is_shared.is_(True), ChildMeasurement.owner_id == user.id)
            )
        query = select(ChildMeasurement).where(scope).order_by(
            ChildMeasurement.measured_on.desc(), ChildMeasurement.id.desc()
        )
        items = list(db.scalars(query).all())
        term = member.strip().casefold()
        if term:
            items = [item for item in items if term in item.member_name.casefold()]
        all_visible_items = items
        grouped = {}
        for item in items:
            grouped.setdefault(item.member_name.casefold(), []).append(item)
        trends = {}
        for member_items in grouped.values():
            for index, item in enumerate(member_items):
                earlier = member_items[index + 1:]
                old_height = next((row for row in earlier if row.height_cm is not None), None)
                old_weight = next((row for row in earlier if row.weight_kg is not None), None)
                height_delta = round(item.height_cm - old_height.height_cm, 1) if item.height_cm is not None and old_height else None
                weight_delta = round(item.weight_kg - old_weight.weight_kg, 2) if item.weight_kg is not None and old_weight else None
                trends[item.id] = (height_delta, weight_delta)
        items = [item for item in all_visible_items
                 if (not date_from or item.measured_on >= date_from)
                 and (not date_to or item.measured_on <= date_to)]
        return {"items": [{
            "id": item.id, "member_name": item.member_name, "measured_on": item.measured_on,
            "height_cm": item.height_cm, "weight_kg": item.weight_kg, "notes": item.notes,
            "height_delta_cm": trends[item.id][0], "weight_delta_kg": trends[item.id][1],
            "is_shared": item.is_shared, "is_owner": item.owner_id == user.id,
        } for item in items]}

    @router.post("/measurements", status_code=status.HTTP_201_CREATED)
    def post_measurement(
        payload: ChildMeasurementPayload, _csrf: Annotated[None, Depends(require_csrf)],
        user: User = Depends(current_user), db: Session = Depends(session_dependency),
    ):
        if user.family_id is None and not _is_workspace_guest(user) and payload.is_shared:
            raise HTTPException(status_code=422, detail="В личном пространстве нельзя создавать общие измерения")
        if _is_workspace_guest(user) and not payload.is_shared:
            raise HTTPException(status_code=422, detail="В общем пространстве гостю доступны только общие измерения")
        item = ChildMeasurement(
            family_id=user.family_id, owner_id=user.id, workspace_owner_id=workspace_owner_id(user), member_name=payload.member_name,
            measured_on=payload.measured_on, height_cm=payload.height_cm,
            weight_kg=payload.weight_kg, notes=payload.notes.strip(), is_shared=payload.is_shared,
        )
        db.add(item)
        db.commit()
        db.refresh(item)
        return {"id": item.id, "member_name": item.member_name, "measured_on": item.measured_on,
                "height_cm": item.height_cm, "weight_kg": item.weight_kg, "notes": item.notes,
                "is_shared": item.is_shared, "is_owner": True}

    @router.patch("/measurements/{measurement_id}")
    def patch_measurement(
        measurement_id: int, payload: ChildMeasurementPayload,
        _csrf: Annotated[None, Depends(require_csrf)],
        user: User = Depends(current_user), db: Session = Depends(session_dependency),
    ):
        personal = personal_workspace_scope(ChildMeasurement, user, shared_only=_is_workspace_guest(user))
        scope = (personal if user.family_id is None else ChildMeasurement.family_id == user.family_id)
        query = select(ChildMeasurement).where(ChildMeasurement.id == measurement_id, scope)
        if user.family_id is not None:
            query = query.where(
                ChildMeasurement.is_shared.is_(True) if _is_workspace_guest(user)
                else or_(ChildMeasurement.is_shared.is_(True), ChildMeasurement.owner_id == user.id)
            )
        item = db.scalar(query)
        if item is None:
            raise HTTPException(status_code=404, detail="Измерение не найдено")
        if user.family_id is None and not _is_workspace_guest(user) and payload.is_shared:
            raise HTTPException(status_code=422, detail="В личном пространстве нельзя создавать общие измерения")
        if _is_workspace_guest(user) and not payload.is_shared:
            raise HTTPException(status_code=422, detail="В общем пространстве гостю доступны только общие измерения")
        if item.owner_id != user.id and (not _can_manage_shared_health(user) or not item.is_shared):
            raise HTTPException(status_code=403, detail="Изменить измерение может его автор или администратор общей записи")
        item.member_name = payload.member_name
        item.measured_on = payload.measured_on
        item.height_cm = payload.height_cm
        item.weight_kg = payload.weight_kg
        item.notes = payload.notes.strip()
        item.is_shared = payload.is_shared
        db.commit()
        db.refresh(item)
        return {"id": item.id, "member_name": item.member_name, "measured_on": item.measured_on,
                "height_cm": item.height_cm, "weight_kg": item.weight_kg, "notes": item.notes,
                "is_shared": item.is_shared, "is_owner": item.owner_id == user.id}

    @router.delete("/measurements/{measurement_id}", status_code=status.HTTP_204_NO_CONTENT)
    def delete_measurement(
        measurement_id: int, _csrf: Annotated[None, Depends(require_csrf)],
        user: User = Depends(current_user), db: Session = Depends(session_dependency),
    ):
        personal = personal_workspace_scope(ChildMeasurement, user, shared_only=_is_workspace_guest(user))
        scope = (personal if user.family_id is None else ChildMeasurement.family_id == user.family_id)
        query = select(ChildMeasurement).where(ChildMeasurement.id == measurement_id, scope)
        if user.family_id is not None:
            visible_scope = (
                ChildMeasurement.is_shared.is_(True)
                if _is_workspace_guest(user)
                else or_(ChildMeasurement.is_shared.is_(True), ChildMeasurement.owner_id == user.id)
            )
            query = query.where(visible_scope)
        item = db.scalar(query)
        if item is None:
            raise HTTPException(status_code=404, detail="Измерение не найдено")
        if item.owner_id != user.id and (not _can_manage_shared_health(user) or not item.is_shared):
            raise HTTPException(status_code=403, detail="Удалить измерение может его автор или владелец пространства")
        db.delete(item)
        db.commit()
        return Response(status_code=status.HTTP_204_NO_CONTENT)

    @router.get("/reminders")
    def get_reminders(
        request: Request,
        days: int = Query(default=30, ge=0, le=365),
        user: User = Depends(current_user), db: Session = Depends(session_dependency),
    ):
        return {"items": list_upcoming_reminders(
            db, user, timezone_name=request.app.state.settings.timezone_name, days_ahead=days
        )}

    @router.post("", status_code=status.HTTP_201_CREATED)
    def post_record(payload: HealthRecordPayload, _csrf: Annotated[None, Depends(require_csrf)],
                    user: User = Depends(current_user), db: Session = Depends(session_dependency)):
        if user.family_id is None and not _is_workspace_guest(user) and payload.is_shared:
            raise HTTPException(status_code=422, detail="В личном пространстве нельзя создавать общие медицинские записи")
        if _is_workspace_guest(user) and not payload.is_shared:
            raise HTTPException(status_code=422, detail="В общем пространстве гостю доступны только общие медицинские записи")
        item = HealthRecord(
            family_id=user.family_id, owner_id=user.id, workspace_owner_id=workspace_owner_id(user),
            member_name=payload.member_name,
            record_type=payload.record_type, title=payload.title, details=payload.details.strip(),
            event_date=payload.event_date, reminder_date=payload.reminder_date,
            status=payload.status, is_shared=payload.is_shared,
        )
        return _save(db, item, user)

    @router.patch("/{record_id}")
    def patch_record(record_id: int, payload: HealthRecordPayload,
                     _csrf: Annotated[None, Depends(require_csrf)],
                     user: User = Depends(current_user), db: Session = Depends(session_dependency)):
        item = _editable(db, user, record_id)
        if user.family_id is None and payload.is_shared:
            raise HTTPException(status_code=422, detail="В личном пространстве нельзя создавать общие медицинские записи")
        if _is_workspace_guest(user) and not payload.is_shared:
            raise HTTPException(status_code=422, detail="В общем пространстве гостю доступны только общие медицинские записи")
        for field in ("member_name", "record_type", "title", "details", "event_date",
                      "reminder_date", "status", "is_shared"):
            value = getattr(payload, field)
            setattr(item, field, value.strip() if field == "details" else value)
        return _save(db, item, user)

    @router.delete("/{record_id}", status_code=status.HTTP_204_NO_CONTENT)
    def remove_record(record_id: int, _csrf: Annotated[None, Depends(require_csrf)],
                      user: User = Depends(current_user), db: Session = Depends(session_dependency)):
        item = _editable(db, user, record_id)
        db.delete(item)
        db.commit()
        return Response(status_code=status.HTTP_204_NO_CONTENT)

    return router
