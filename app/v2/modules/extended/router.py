"""Additional V2 family workflows: vehicle, statuses, chat, notification preferences and medication courses."""
import json
from datetime import date, datetime, timedelta
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response, status
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator
from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, String, Text, func, select
from sqlalchemy.orm import Mapped, Session, mapped_column

from ...core.database import Base
from ...core.workspaces import has_workspace_permission, personal_workspace_scope, require_workspace_user, workspace_owner_id
from ..identity.auth import require_csrf
from ..identity.dependencies import build_current_user_dependency
from ..identity.models import User
from ..family.models import WorkspaceAccess
from ..finance.models import FinanceTransaction
from ..finance.schemas import FinanceTransactionCreate
from ..finance import service as finance_service


class VehicleProfile(Base):
    __tablename__ = "vehicle_profiles_v2"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    family_id: Mapped[int | None] = mapped_column(ForeignKey("families.id", ondelete="CASCADE"), nullable=True, index=True)
    workspace_owner_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), nullable=True, index=True)
    is_shared: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, index=True)
    owner_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    make_model: Mapped[str] = mapped_column(String(160), nullable=False, default="")
    plate: Mapped[str] = mapped_column(String(24), nullable=False, default="")
    current_mileage: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    oil_interval: Mapped[int] = mapped_column(Integer, nullable=False, default=10000)
    last_oil_mileage: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    updated_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=datetime.utcnow)


class VehicleLog(Base):
    __tablename__ = "vehicle_logs_v2"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    vehicle_id: Mapped[int | None] = mapped_column(ForeignKey("vehicle_profiles_v2.id", ondelete="SET NULL"), nullable=True, index=True)
    finance_transaction_id: Mapped[int | None] = mapped_column(ForeignKey("finance_transactions_v2.id", ondelete="SET NULL"), nullable=True, index=True)
    is_budgeted: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    family_id: Mapped[int | None] = mapped_column(ForeignKey("families.id", ondelete="CASCADE"), nullable=True, index=True)
    owner_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    workspace_owner_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), nullable=True, index=True)
    is_shared: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, index=True)
    log_type: Mapped[str] = mapped_column(String(24), nullable=False)
    title: Mapped[str] = mapped_column(String(180), nullable=False)
    mileage: Mapped[int] = mapped_column(Integer, nullable=False)
    amount: Mapped[float] = mapped_column(Float, nullable=False, default=0)
    event_date: Mapped[str] = mapped_column(String(10), nullable=False)
    notes: Mapped[str] = mapped_column(Text, nullable=False, default="")


class VehicleMaintenanceRule(Base):
    __tablename__ = "vehicle_maintenance_rules_v2"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    family_id: Mapped[int | None] = mapped_column(ForeignKey("families.id", ondelete="CASCADE"), nullable=True, index=True)
    vehicle_id: Mapped[int] = mapped_column(ForeignKey("vehicle_profiles_v2.id", ondelete="CASCADE"), nullable=False, index=True)
    owner_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    workspace_owner_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), nullable=True, index=True)
    is_shared: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, index=True)
    item_name: Mapped[str] = mapped_column(String(160), nullable=False)
    interval_km: Mapped[int | None] = mapped_column(Integer, nullable=True)
    interval_months: Mapped[int | None] = mapped_column(Integer, nullable=True)
    last_service_mileage: Mapped[int | None] = mapped_column(Integer, nullable=True)
    last_service_date: Mapped[str | None] = mapped_column(String(10), nullable=True)
    notes: Mapped[str] = mapped_column(String(1000), nullable=False, default="")
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)


class VehicleMaintenancePayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    item_name: str = Field(min_length=1, max_length=160)
    interval_km: int | None = Field(default=None, ge=1000, le=500000)
    interval_months: int | None = Field(default=None, ge=1, le=120)
    last_service_mileage: int | None = Field(default=None, ge=0, le=2_000_000)
    last_service_date: date | None = None
    notes: str = Field(default="", max_length=1000)
    is_active: bool = True

    @model_validator(mode="after")
    def validate_interval(self):
        if self.interval_km is None and self.interval_months is None:
            raise ValueError("Укажите интервал по пробегу, по времени или оба")
        if not self.item_name.strip():
            raise ValueError("Укажите название обслуживания")
        if self.last_service_date is not None and self.last_service_date > date.today():
            raise ValueError("Дата последнего обслуживания не может быть в будущем")
        return self


class VehicleMaintenanceCompletion(BaseModel):
    model_config = ConfigDict(extra="forbid")
    serviced_on: date
    mileage: int = Field(ge=0, le=2_000_000)
    notes: str = Field(default="", max_length=1000)


def _add_months_to_date(value: date, months: int) -> date:
    month_index = value.year * 12 + value.month - 1 + months
    year, month_zero = divmod(month_index, 12)
    month = month_zero + 1
    import calendar
    return date(year, month, min(value.day, calendar.monthrange(year, month)[1]))



class FamilyStatus(Base):
    __tablename__ = "family_statuses_v2"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    family_id: Mapped[int] = mapped_column(ForeignKey("families.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    status: Mapped[str] = mapped_column(String(24), nullable=False)
    note: Mapped[str] = mapped_column(String(240), nullable=False, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=datetime.utcnow)
    expires_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, index=True)


class ChatRoomV2(Base):
    __tablename__ = "chat_rooms_v2"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    family_id: Mapped[int | None] = mapped_column(ForeignKey("families.id", ondelete="CASCADE"), nullable=True, index=True)
    workspace_owner_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), nullable=True, index=True)
    is_shared: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, index=True)
    owner_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    title: Mapped[str] = mapped_column(String(120), nullable=False)
    room_type: Mapped[str] = mapped_column(String(16), nullable=False, default="family")
    member_ids_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=datetime.utcnow)


class ChatMessageV2(Base):
    __tablename__ = "chat_messages_v2"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    room_id: Mapped[int] = mapped_column(ForeignKey("chat_rooms_v2.id", ondelete="CASCADE"), nullable=False, index=True)
    family_id: Mapped[int | None] = mapped_column(ForeignKey("families.id", ondelete="CASCADE"), nullable=True, index=True)
    workspace_owner_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), nullable=True, index=True)
    sender_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    body: Mapped[str] = mapped_column(String(10000), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=datetime.utcnow)
    edited_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)


class NotificationPreference(Base):
    __tablename__ = "notification_preferences_v2"
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    preferences_json: Mapped[str] = mapped_column(Text, nullable=False, default="{}")
    updated_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=datetime.utcnow)


class MedicationCourse(Base):
    __tablename__ = "medication_courses_v2"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    family_id: Mapped[int | None] = mapped_column(ForeignKey("families.id", ondelete="CASCADE"), nullable=True, index=True)
    owner_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    workspace_owner_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), nullable=True, index=True)
    member_name: Mapped[str] = mapped_column(String(120), nullable=False)
    medicine_name: Mapped[str] = mapped_column(String(160), nullable=False)
    instructions: Mapped[str] = mapped_column(String(500), nullable=False, default="")
    start_date: Mapped[str] = mapped_column(String(10), nullable=False)
    end_date: Mapped[str] = mapped_column(String(10), nullable=False, default="")
    schedule_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    is_shared: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)


class MedicationDose(Base):
    __tablename__ = "medication_doses_v2"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    course_id: Mapped[int] = mapped_column(ForeignKey("medication_courses_v2.id", ondelete="CASCADE"), nullable=False, index=True)
    family_id: Mapped[int | None] = mapped_column(ForeignKey("families.id", ondelete="CASCADE"), nullable=True, index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    workspace_owner_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), nullable=True, index=True)
    scheduled_at: Mapped[str] = mapped_column(String(32), nullable=False)
    state: Mapped[str] = mapped_column(String(16), nullable=False)
    note: Mapped[str] = mapped_column(String(240), nullable=False, default="")
    recorded_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=datetime.utcnow)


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


class VehiclePayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: str = Field(min_length=1, max_length=120)
    is_shared: bool = False
    make_model: str = Field(default="", max_length=160)
    plate: str = Field(default="", max_length=24)
    current_mileage: int = Field(ge=0, le=2_000_000)
    oil_interval: int = Field(default=10000, ge=1000, le=50000)
    last_oil_mileage: int = Field(default=0, ge=0, le=2_000_000)


class VehicleLogPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    log_type: str = Field(pattern="^(fuel|service|repair|insurance|other)$")
    title: str = Field(min_length=1, max_length=180)
    mileage: int = Field(ge=0, le=2_000_000)
    amount: float = Field(default=0, ge=0, le=100_000_000)
    event_date: date
    notes: str = Field(default="", max_length=4000)
    add_to_budget: bool = False

    @field_validator("amount")
    @classmethod
    def validate_amount_precision(cls, value):
        from decimal import Decimal, InvalidOperation
        try:
            amount = Decimal(str(value))
            if amount != amount.quantize(Decimal("0.01")):
                raise ValueError("Сумма должна быть указана с точностью до копеек")
        except (InvalidOperation, ValueError) as exc:
            raise ValueError("Сумма должна быть указана с точностью до копеек") from exc
        return float(amount)


class StatusPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    status: str = Field(pattern="^(available|busy|away|driving|home|sleeping)$")
    note: str = Field(default="", max_length=240)
    duration_hours: int = Field(default=8, ge=1, le=72)


class RoomPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    title: str = Field(min_length=1, max_length=120)
    room_type: str = Field(default="family", pattern="^(family|group|direct)$")
    member_ids: list[int] = Field(default_factory=list, max_length=50)
    is_shared: bool = False


class MessagePayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    body: str = Field(min_length=1, max_length=10000)

    @field_validator("body")
    @classmethod
    def clean_body(cls, value):
        value = value.strip()
        if not value:
            raise ValueError("Сообщение не может быть пустым")
        return value


class NotificationPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    categories: dict[str, bool] = Field(default_factory=dict)

    @field_validator("categories")
    @classmethod
    def validate_categories(cls, value):
        allowed = {"tasks", "calendar", "birthdays", "shopping", "health", "chat", "finance"}
        if set(value) - allowed:
            raise ValueError("Неизвестная категория уведомлений")
        return value


class MedicationPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    member_name: str = Field(min_length=1, max_length=120)
    medicine_name: str = Field(min_length=1, max_length=160)
    instructions: str = Field(default="", max_length=500)
    start_date: date
    end_date: date | None = None
    schedule: list[str] = Field(default_factory=list, max_length=12)
    is_shared: bool = False

    @field_validator("schedule")
    @classmethod
    def validate_schedule(cls, value):
        import re
        if any(not re.fullmatch(r"(?:[01]\d|2[0-3]):[0-5]\d", item) for item in value):
            raise ValueError("Время приёма должно быть в формате ЧЧ:ММ")
        if len(set(value)) != len(value):
            raise ValueError("В расписании есть повторяющееся время")
        return sorted(value)

    @model_validator(mode="after")
    def validate_course_dates(self):
        if self.end_date is not None and self.end_date < self.start_date:
            raise ValueError("Дата окончания курса не может быть раньше даты начала")
        return self


class DosePayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    scheduled_at: str = Field(
        min_length=16, max_length=16,
        pattern=r"^\d{4}-\d{2}-\d{2}T(?:[01]\d|2[0-3]):[0-5]\d$",
    )
    state: str = Field(pattern="^(taken|skipped)$")
    note: str = Field(default="", max_length=240)

    @field_validator("scheduled_at")
    @classmethod
    def validate_scheduled_at(cls, value):
        try:
            datetime.strptime(value, "%Y-%m-%dT%H:%M")
        except ValueError as exc:
            raise ValueError("Дата приёма должна быть в формате ГГГГ-ММ-ДДTЧЧ:ММ") from exc
        return value


def _family(user):
    if user.family_id is None and not getattr(user, "workspace_owner_id", None):
        raise HTTPException(status_code=409, detail="Личное пространство не определено")


def _room_access(db, user, room_id):
    personal = personal_workspace_scope(ChatRoomV2, user)
    scope = personal if user.family_id is None else (
        (ChatRoomV2.family_id == user.family_id) | personal
    )
    room = db.scalar(select(ChatRoomV2).where(ChatRoomV2.id == room_id, scope))
    if room is None:
        raise HTTPException(status_code=404, detail="Чат не найден")
    member_ids = set(json.loads(room.member_ids_json or "[]"))
    if room.room_type == "family" and not room.is_shared and room.owner_id != user.id:
        raise HTTPException(status_code=404, detail="Чат не найден")
    if room.room_type in {"direct", "group"} and user.id not in member_ids:
        raise HTTPException(status_code=403, detail="Нет доступа к этому чату")
    return room


def build_extended_router(session_dependency):
    router = APIRouter(tags=["family-extended"])
    current_user = build_current_user_dependency(session_dependency)
    auto_user = require_workspace_user("auto", session_dependency)
    home_user = require_workspace_user("home", session_dependency)
    chat_user = require_workspace_user("chat", session_dependency)
    health_user = require_workspace_user("health", session_dependency)

    def _vehicle_dict(item):
        due_at = item.last_oil_mileage + item.oil_interval
        remaining = due_at - item.current_mileage
        return {
            **{k: getattr(item, k) for k in ("id", "name", "make_model", "plate", "current_mileage", "oil_interval", "last_oil_mileage", "is_shared")},
            "oil_due_at": due_at,
            "oil_remaining_km": max(0, remaining),
            "oil_overdue": remaining < 0,
            "oil_due_soon": 0 <= remaining <= 1000,
        }

    def _vehicle_log_dict(item):
        return {"id": item.id, "vehicle_id": item.vehicle_id, "log_type": item.log_type, "title": item.title, "mileage": item.mileage, "amount": item.amount, "event_date": item.event_date, "notes": item.notes, "is_budgeted": item.is_budgeted}

    def _vehicle_scope(model, user):
        personal = personal_workspace_scope(
            model, user,
            shared_only=bool(getattr(user, "workspace_is_guest", False)),
        )
        if user.family_id is None:
            return [personal]
        if getattr(user, "workspace_is_guest", False):
            family_scope = (model.family_id == user.family_id) & model.is_shared.is_(True)
        else:
            family_scope = (model.family_id == user.family_id) & (
                model.is_shared.is_(True) | (model.owner_id == user.id)
            )
        return [family_scope | personal]

    def _get_vehicle(db, user, vehicle_id):
        return db.scalar(select(VehicleProfile).where(
            VehicleProfile.id == vehicle_id, *_vehicle_scope(VehicleProfile, user)
        ))

    @router.get("/api/v2/vehicles")
    def list_vehicles(user: User = Depends(auto_user), db: Session = Depends(session_dependency)):
        items = db.scalars(select(VehicleProfile).where(*_vehicle_scope(VehicleProfile, user)).order_by(VehicleProfile.id)).all()
        return {"items": [_vehicle_dict(item) for item in items]}

    @router.post("/api/v2/vehicles", status_code=201)
    def create_vehicle(payload: VehiclePayload, _csrf: Annotated[None, Depends(require_csrf)], user: User = Depends(auto_user), db: Session = Depends(session_dependency)):
        if payload.last_oil_mileage > payload.current_mileage:
            raise HTTPException(status_code=422, detail="Пробег после замены масла не может быть больше текущего")
        vehicle_values = payload.model_dump()
        if getattr(user, "workspace_is_guest", False):
            vehicle_values["is_shared"] = True
        item = VehicleProfile(family_id=user.family_id, owner_id=user.id,
                              workspace_owner_id=workspace_owner_id(user), **vehicle_values)
        db.add(item)
        db.commit()
        db.refresh(item)
        return _vehicle_dict(item)

    @router.put("/api/v2/vehicles/{vehicle_id}")
    def update_vehicle(vehicle_id: int, payload: VehiclePayload, _csrf: Annotated[None, Depends(require_csrf)], user: User = Depends(auto_user), db: Session = Depends(session_dependency)):
        item = _get_vehicle(db, user, vehicle_id)
        if item is None:
            raise HTTPException(status_code=404, detail="Автомобиль не найден")
        if not _can_manage_owned_workspace_record(user, item):
            raise HTTPException(status_code=403, detail="Изменять автомобиль может его владелец или администратор")
        if payload.last_oil_mileage > payload.current_mileage:
            raise HTTPException(status_code=422, detail="Пробег после замены масла не может быть больше текущего")
        vehicle_values = payload.model_dump()
        if getattr(user, "workspace_is_guest", False):
            vehicle_values["is_shared"] = True
        for key, value in vehicle_values.items():
            setattr(item, key, value)
        item.updated_at = datetime.utcnow()
        db.commit()
        db.refresh(item)
        return _vehicle_dict(item)

    @router.delete("/api/v2/vehicles/{vehicle_id}", status_code=204)
    def delete_vehicle(vehicle_id: int, _csrf: Annotated[None, Depends(require_csrf)], user: User = Depends(auto_user), db: Session = Depends(session_dependency)):
        vehicle = _get_vehicle(db, user, vehicle_id)
        if vehicle is None:
            raise HTTPException(status_code=404, detail="Автомобиль не найден")
        if not _can_manage_owned_workspace_record(user, vehicle):
            raise HTTPException(status_code=403, detail="Удалить автомобиль может его автор или владелец пространства")
        # Inspect all dependent rows, including private rows that the actor
        # cannot see, because deleting the parent must not cascade through them.
        logs = db.scalars(select(VehicleLog).where(
            VehicleLog.vehicle_id == vehicle.id
        )).all()
        rules = db.scalars(select(VehicleMaintenanceRule).where(
            VehicleMaintenanceRule.vehicle_id == vehicle.id
        )).all()
        if (
            any(log.owner_id != user.id for log in logs)
            or any(rule.owner_id != user.id for rule in rules)
        ):
            raise HTTPException(
                status_code=409,
                detail="Автомобиль содержит историю других участников. Удалите или перенесите эти записи отдельно перед удалением автомобиля.",
            )
        if any(log.finance_transaction_id for log in logs) and not has_workspace_permission(user, "finance"):
            raise HTTPException(
                status_code=403,
                detail="Для удаления автомобиля со связанными расходами нужны права на финансы",
            )
        for log in logs:
            if log.finance_transaction_id:
                transaction = db.get(FinanceTransaction, log.finance_transaction_id)
                if transaction is not None and transaction.family_id == user.family_id and (
                    transaction.user_id == user.id or _can_manage_shared_finance(user)
                ):
                    db.delete(transaction)
            db.delete(log)
        db.delete(vehicle)
        db.commit()
        return Response(status_code=204)

    @router.delete("/api/v2/vehicles/{vehicle_id}/logs/{log_id}", status_code=204)
    def delete_vehicle_log(vehicle_id: int, log_id: int, _csrf: Annotated[None, Depends(require_csrf)], user: User = Depends(auto_user), db: Session = Depends(session_dependency)):
        if _get_vehicle(db, user, vehicle_id) is None:
            raise HTTPException(status_code=404, detail="Автомобиль не найден")
        item = db.scalar(select(VehicleLog).where(
            VehicleLog.id == log_id, VehicleLog.vehicle_id == vehicle_id,
            *_vehicle_scope(VehicleLog, user),
        ))
        if item is None:
            raise HTTPException(status_code=404, detail="Запись журнала не найдена")
        if not _can_manage_owned_workspace_record(user, item):
            raise HTTPException(status_code=403, detail="Удалить запись может её автор или владелец пространства")
        if item.finance_transaction_id and not has_workspace_permission(user, "finance"):
            raise HTTPException(status_code=403, detail="Для удаления связанного расхода нужны права на финансы")
        if item.finance_transaction_id:
            transaction = db.get(FinanceTransaction, item.finance_transaction_id)
            if transaction is not None and transaction.family_id == user.family_id and (
                transaction.user_id == user.id or _can_manage_shared_finance(user)
            ):
                db.delete(transaction)
        db.delete(item)
        db.commit()
        return Response(status_code=204)

    @router.get("/api/v2/vehicles/{vehicle_id}/logs/summary")
    def vehicle_log_summary(
        vehicle_id: int, date_from: str = Query(default="", max_length=10),
        date_to: str = Query(default="", max_length=10),
        user: User = Depends(auto_user), db: Session = Depends(session_dependency),
    ):
        if _get_vehicle(db, user, vehicle_id) is None:
            raise HTTPException(status_code=404, detail="Автомобиль не найден")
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
        filters = [*_vehicle_scope(VehicleLog, user), VehicleLog.vehicle_id == vehicle_id]
        if date_from:
            filters.append(VehicleLog.event_date >= date_from)
        if date_to:
            filters.append(VehicleLog.event_date <= date_to)
        rows = db.execute(select(
            VehicleLog.log_type, func.count(VehicleLog.id), func.coalesce(func.sum(VehicleLog.amount), 0)
        ).where(*filters).group_by(VehicleLog.log_type)).all()
        total_count = sum(int(row[1]) for row in rows)
        total_amount = round(sum(float(row[2] or 0) for row in rows), 2)
        budgeted_amount = db.scalar(select(func.coalesce(func.sum(VehicleLog.amount), 0)).where(
            *filters, VehicleLog.is_budgeted.is_(True)
        )) or 0
        mileage_min, mileage_max = db.execute(select(
            func.min(VehicleLog.mileage), func.max(VehicleLog.mileage)
        ).where(*filters)).one()
        mileage_delta = max(0, int(mileage_max) - int(mileage_min)) if mileage_min is not None and mileage_max is not None else 0
        cost_per_100km = round(total_amount / mileage_delta * 100, 2) if mileage_delta > 0 else None
        return {
            "total_count": total_count, "total_amount": total_amount,
            "budgeted_amount": round(float(budgeted_amount), 2),
            "mileage_delta_km": mileage_delta, "cost_per_100km": cost_per_100km,
            "by_type": {str(kind): {"count": int(count), "amount": round(float(amount or 0), 2)}
                        for kind, count, amount in rows},
        }

    @router.get("/api/v2/vehicles/{vehicle_id}/logs")
    def list_vehicle_logs(
        vehicle_id: int,
        log_type: str = Query(default="", max_length=24),
        date_from: str = Query(default="", max_length=10),
        date_to: str = Query(default="", max_length=10),
        limit: int = Query(default=100, ge=1, le=100),
        offset: int = Query(default=0, ge=0),
        user: User = Depends(auto_user),
        db: Session = Depends(session_dependency),
    ):
        if _get_vehicle(db, user, vehicle_id) is None:
            raise HTTPException(status_code=404, detail="Автомобиль не найден")
        allowed_types = {"fuel", "service", "repair", "insurance", "other"}
        if log_type and log_type not in allowed_types:
            raise HTTPException(status_code=422, detail="Неизвестный тип записи автомобиля")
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
        filters = [*_vehicle_scope(VehicleLog, user), VehicleLog.vehicle_id == vehicle_id]
        if log_type:
            filters.append(VehicleLog.log_type == log_type)
        if date_from:
            filters.append(VehicleLog.event_date >= date_from)
        if date_to:
            filters.append(VehicleLog.event_date <= date_to)
        total = db.scalar(select(func.count(VehicleLog.id)).where(*filters)) or 0
        logs = db.scalars(
            select(VehicleLog).where(*filters)
            .order_by(VehicleLog.event_date.desc(), VehicleLog.id.desc())
            .offset(offset).limit(limit)
        ).all()
        return {
            "items": [_vehicle_log_dict(item) for item in logs],
            "total": total,
            "limit": limit,
            "offset": offset,
        }

    @router.post("/api/v2/vehicles/{vehicle_id}/logs", status_code=201)
    def create_vehicle_log(vehicle_id: int, payload: VehicleLogPayload, request: Request, _csrf: Annotated[None, Depends(require_csrf)], user: User = Depends(auto_user), db: Session = Depends(session_dependency)):
        vehicle = _get_vehicle(db, user, vehicle_id)
        if vehicle is None:
            raise HTTPException(status_code=404, detail="Автомобиль не найден")
        if payload.mileage < vehicle.current_mileage and payload.log_type != "fuel":
            raise HTTPException(status_code=422, detail="Пробег записи не может быть меньше текущего")
        if payload.add_to_budget and not has_workspace_permission(user, "finance"):
            raise HTTPException(status_code=403, detail="Для списания расходов в бюджет нужны права на финансы")
        if payload.add_to_budget and payload.amount <= 0:
            raise HTTPException(status_code=422, detail="Для учёта в бюджете укажите сумму больше нуля")
        values = payload.model_dump(exclude={"add_to_budget"})
        item = VehicleLog(vehicle_id=vehicle.id, family_id=vehicle.family_id, owner_id=user.id, workspace_owner_id=vehicle.workspace_owner_id or workspace_owner_id(user), is_shared=vehicle.is_shared,
                          **{**values, "event_date": payload.event_date.isoformat()})
        db.add(item)
        if payload.mileage > vehicle.current_mileage:
            vehicle.current_mileage = payload.mileage
        if payload.add_to_budget:
            try:
                transaction = finance_service.create_transaction(
                    db, user,
                    FinanceTransactionCreate(entry_type="expense", category="Автомобиль",
                        amount=payload.amount, comment=payload.title, occurred_on=payload.event_date,
                        is_shared=vehicle.is_shared),
                    request.app.state.settings.timezone_name,
                    commit=False, use_scope_override=True,
                    scope_family_id=vehicle.family_id,
                    scope_workspace_owner_id=vehicle.workspace_owner_id,
                    scope_is_personal=(vehicle.family_id is None and not getattr(user, "workspace_is_guest", False)),
                )
            except ValueError as exc:
                db.rollback()
                raise HTTPException(status_code=409, detail=str(exc)) from exc
            item.finance_transaction_id = transaction.id
            item.is_budgeted = True
            db.commit()
        else:
            db.commit()
        db.refresh(item)
        return _vehicle_log_dict(item)


    @router.get("/api/v2/vehicles/{vehicle_id}/maintenance")
    def list_vehicle_maintenance(vehicle_id: int, user: User = Depends(auto_user),
                                 db: Session = Depends(session_dependency)):
        vehicle = _get_vehicle(db, user, vehicle_id)
        if vehicle is None:
            raise HTTPException(status_code=404, detail="Автомобиль не найден")
        today = date.today()
        rows = db.scalars(select(VehicleMaintenanceRule).where(
            *_vehicle_scope(VehicleMaintenanceRule, user),
            VehicleMaintenanceRule.vehicle_id == vehicle_id,
        ).order_by(VehicleMaintenanceRule.item_name)).all()
        items = []
        for rule in rows:
            due_mileage = (rule.last_service_mileage + rule.interval_km
                           if rule.interval_km is not None and rule.last_service_mileage is not None else None)
            remaining_km = due_mileage - vehicle.current_mileage if due_mileage is not None else None
            due_date = (_add_months_to_date(date.fromisoformat(rule.last_service_date), rule.interval_months)
                        if rule.interval_months is not None and rule.last_service_date else None)
            remaining_days = (due_date - today).days if due_date else None
            overdue = bool(rule.is_active and (
                (remaining_km is not None and remaining_km < 0) or
                (remaining_days is not None and remaining_days < 0)
            ))
            due_soon = bool(rule.is_active and not overdue and (
                (remaining_km is not None and remaining_km <= 1000) or
                (remaining_days is not None and remaining_days <= 30)
            ))
            items.append({
                "id": rule.id, "vehicle_id": rule.vehicle_id, "item_name": rule.item_name,
                "interval_km": rule.interval_km, "interval_months": rule.interval_months,
                "last_service_mileage": rule.last_service_mileage,
                "last_service_date": rule.last_service_date,
                "next_due_mileage": due_mileage,
                "remaining_km": remaining_km,
                "next_due_date": due_date.isoformat() if due_date else None,
                "remaining_days": remaining_days,
                "overdue": overdue, "due_soon": due_soon, "is_active": rule.is_active,
                "notes": rule.notes, "can_edit": _can_manage_owned_workspace_record(user, rule),
            })
        return {"items": items}

    @router.post("/api/v2/vehicles/{vehicle_id}/maintenance", status_code=201)
    def create_vehicle_maintenance(vehicle_id: int, payload: VehicleMaintenancePayload,
                                   _csrf: Annotated[None, Depends(require_csrf)],
                                   user: User = Depends(auto_user), db: Session = Depends(session_dependency)):
        vehicle = _get_vehicle(db, user, vehicle_id)
        if vehicle is None:
            raise HTTPException(status_code=404, detail="Автомобиль не найден")
        if payload.last_service_mileage is not None and payload.last_service_mileage > vehicle.current_mileage:
            raise HTTPException(status_code=422, detail="Пробег последнего обслуживания не может превышать текущий")
        item = VehicleMaintenanceRule(
            family_id=vehicle.family_id, vehicle_id=vehicle.id, owner_id=user.id, workspace_owner_id=vehicle.workspace_owner_id or workspace_owner_id(user), is_shared=vehicle.is_shared,
            item_name=payload.item_name.strip(), interval_km=payload.interval_km,
            interval_months=payload.interval_months,
            last_service_mileage=(payload.last_service_mileage if payload.last_service_mileage is not None else vehicle.current_mileage) if payload.interval_km is not None else None,
            last_service_date=(payload.last_service_date or date.today()).isoformat() if payload.interval_months is not None else None,
            notes=payload.notes.strip(), is_active=payload.is_active,
        )
        db.add(item)
        db.commit()
        db.refresh(item)
        return {"id": item.id, "item_name": item.item_name, "interval_km": item.interval_km,
                "interval_months": item.interval_months, "last_service_mileage": item.last_service_mileage,
                "last_service_date": item.last_service_date, "is_active": item.is_active}

    @router.patch("/api/v2/vehicles/{vehicle_id}/maintenance/{rule_id}")
    def update_vehicle_maintenance(vehicle_id: int, rule_id: int, payload: VehicleMaintenancePayload,
                                   _csrf: Annotated[None, Depends(require_csrf)],
                                   user: User = Depends(auto_user), db: Session = Depends(session_dependency)):
        vehicle = _get_vehicle(db, user, vehicle_id)
        if vehicle is None:
            raise HTTPException(status_code=404, detail="Автомобиль не найден")
        item = db.scalar(select(VehicleMaintenanceRule).where(
            VehicleMaintenanceRule.id == rule_id, VehicleMaintenanceRule.vehicle_id == vehicle_id,
            *_vehicle_scope(VehicleMaintenanceRule, user),
        ))
        if item is None:
            raise HTTPException(status_code=404, detail="Регламент обслуживания не найден")
        if not _can_manage_owned_workspace_record(user, item):
            raise HTTPException(status_code=403, detail="Изменять регламент может его автор или администратор")
        if payload.last_service_mileage is not None and payload.last_service_mileage > vehicle.current_mileage:
            raise HTTPException(status_code=422, detail="Пробег последнего обслуживания не может превышать текущий")
        item.item_name = payload.item_name.strip()
        item.interval_km = payload.interval_km
        item.interval_months = payload.interval_months
        item.last_service_mileage = ((payload.last_service_mileage if payload.last_service_mileage is not None else vehicle.current_mileage)
                                     if payload.interval_km is not None else None)
        item.last_service_date = ((payload.last_service_date or date.today()).isoformat()
                                  if payload.interval_months is not None else None)
        item.notes = payload.notes.strip()
        item.is_active = payload.is_active
        db.commit()
        db.refresh(item)
        return {"id": item.id, "item_name": item.item_name, "interval_km": item.interval_km,
                "interval_months": item.interval_months, "last_service_mileage": item.last_service_mileage,
                "last_service_date": item.last_service_date, "is_active": item.is_active}

    @router.post("/api/v2/vehicles/{vehicle_id}/maintenance/{rule_id}/complete")
    def complete_vehicle_maintenance(vehicle_id: int, rule_id: int, payload: VehicleMaintenanceCompletion,
                                     _csrf: Annotated[None, Depends(require_csrf)],
                                     user: User = Depends(auto_user), db: Session = Depends(session_dependency)):
        vehicle = _get_vehicle(db, user, vehicle_id)
        if vehicle is None:
            raise HTTPException(status_code=404, detail="Автомобиль не найден")
        item = db.scalar(select(VehicleMaintenanceRule).where(
            VehicleMaintenanceRule.id == rule_id, VehicleMaintenanceRule.vehicle_id == vehicle_id,
            *_vehicle_scope(VehicleMaintenanceRule, user),
        ))
        if item is None:
            raise HTTPException(status_code=404, detail="Регламент обслуживания не найден")
        if not _can_manage_owned_workspace_record(user, item):
            raise HTTPException(status_code=403, detail="Отметить обслуживание может его автор или администратор")
        if payload.serviced_on > date.today():
            raise HTTPException(status_code=422, detail="Дата выполненного обслуживания не может быть в будущем")
        if item.last_service_date and payload.serviced_on < date.fromisoformat(item.last_service_date):
            raise HTTPException(status_code=422, detail="Дата обслуживания не может быть раньше предыдущего обслуживания")
        if payload.mileage < vehicle.current_mileage:
            raise HTTPException(status_code=422, detail="Пробег обслуживания не может быть меньше текущего")
        item.last_service_mileage = payload.mileage if item.interval_km is not None else None
        item.last_service_date = payload.serviced_on.isoformat() if item.interval_months is not None else None
        if payload.mileage > vehicle.current_mileage:
            vehicle.current_mileage = payload.mileage
        db.add(VehicleLog(
            vehicle_id=vehicle.id, family_id=vehicle.family_id, owner_id=user.id,
            workspace_owner_id=vehicle.workspace_owner_id or workspace_owner_id(user), is_shared=vehicle.is_shared,
            log_type="service", title=item.item_name, mileage=payload.mileage,
            amount=0, event_date=payload.serviced_on.isoformat(), notes=payload.notes.strip(),
        ))
        db.commit()
        return {"id": item.id, "last_service_mileage": item.last_service_mileage,
                "last_service_date": item.last_service_date, "current_mileage": vehicle.current_mileage}

    @router.delete("/api/v2/vehicles/{vehicle_id}/maintenance/{rule_id}", status_code=204)
    def delete_vehicle_maintenance(vehicle_id: int, rule_id: int,
                                   _csrf: Annotated[None, Depends(require_csrf)],
                                   user: User = Depends(auto_user), db: Session = Depends(session_dependency)):
        item = db.scalar(select(VehicleMaintenanceRule).where(
            VehicleMaintenanceRule.id == rule_id, VehicleMaintenanceRule.vehicle_id == vehicle_id,
            *_vehicle_scope(VehicleMaintenanceRule, user),
        ))
        if item is None:
            raise HTTPException(status_code=404, detail="Регламент обслуживания не найден")
        if not _can_manage_owned_workspace_record(user, item):
            raise HTTPException(status_code=403, detail="Удалить регламент может его автор или администратор")
        db.delete(item)
        db.commit()
        return Response(status_code=204)

    # Compatibility endpoints preserve the original single-vehicle client.
    @router.get("/api/v2/vehicle")
    def get_vehicle(user: User = Depends(auto_user), db: Session = Depends(session_dependency)):
        item = db.scalar(select(VehicleProfile).where(*_vehicle_scope(VehicleProfile, user)).order_by(VehicleProfile.id))
        if item is None:
            return {"vehicle": None, "logs": []}
        logs = db.scalars(select(VehicleLog).where(*_vehicle_scope(VehicleLog, user), (VehicleLog.vehicle_id == item.id) | (VehicleLog.vehicle_id.is_(None))).order_by(VehicleLog.event_date.desc(), VehicleLog.id.desc()).limit(100)).all()
        return {"vehicle": _vehicle_dict(item), "logs": [_vehicle_log_dict(x) for x in logs]}

    @router.put("/api/v2/vehicle")
    def put_vehicle(payload: VehiclePayload, _csrf: Annotated[None, Depends(require_csrf)], user: User = Depends(auto_user), db: Session = Depends(session_dependency)):
        if payload.last_oil_mileage > payload.current_mileage:
            raise HTTPException(status_code=422, detail="Пробег после замены масла не может быть больше текущего")
        item = db.scalar(select(VehicleProfile).where(*_vehicle_scope(VehicleProfile, user)).order_by(VehicleProfile.id))
        if item is not None and not _can_manage_owned_workspace_record(user, item):
            raise HTTPException(status_code=403, detail="Изменять автомобиль может его владелец или администратор")
        if item is None:
            vehicle_values = payload.model_dump()
            if getattr(user, "workspace_is_guest", False):
                vehicle_values["is_shared"] = True
            item = VehicleProfile(family_id=user.family_id, owner_id=user.id,
                                  workspace_owner_id=workspace_owner_id(user), **vehicle_values)
            db.add(item)
        else:
            vehicle_values = payload.model_dump()
            if getattr(user, "workspace_is_guest", False):
                vehicle_values["is_shared"] = True
            for key, value in vehicle_values.items():
                setattr(item, key, value)
            item.updated_at = datetime.utcnow()
        db.commit()
        db.refresh(item)
        return _vehicle_dict(item)

    @router.post("/api/v2/vehicle/logs", status_code=201)
    def post_vehicle_log(payload: VehicleLogPayload, _csrf: Annotated[None, Depends(require_csrf)], user: User = Depends(auto_user), db: Session = Depends(session_dependency)):
        vehicle = db.scalar(select(VehicleProfile).where(*_vehicle_scope(VehicleProfile, user)).order_by(VehicleProfile.id))
        if vehicle is None:
            raise HTTPException(status_code=409, detail="Сначала добавьте автомобиль")
        if payload.mileage < vehicle.current_mileage and payload.log_type != "fuel":
            raise HTTPException(status_code=422, detail="Пробег записи не может быть меньше текущего")
        item = VehicleLog(vehicle_id=vehicle.id, family_id=vehicle.family_id, owner_id=user.id,
                          workspace_owner_id=vehicle.workspace_owner_id or workspace_owner_id(user), is_shared=vehicle.is_shared,
                          **{**payload.model_dump(exclude={"add_to_budget"}), "event_date": payload.event_date.isoformat()})
        db.add(item)
        if payload.mileage > vehicle.current_mileage:
            vehicle.current_mileage = payload.mileage
        db.commit()
        db.refresh(item)
        return _vehicle_log_dict(item)

    @router.post("/api/v2/family/status")
    def set_status(payload: StatusPayload, _csrf: Annotated[None, Depends(require_csrf)], user: User = Depends(home_user), db: Session = Depends(session_dependency)):
        if user.family_id is None:
            raise HTTPException(status_code=409, detail="Статусы доступны только участникам семьи")
        if getattr(user, "workspace_is_guest", False):
            raise HTTPException(status_code=403, detail="Гостям личного пространства статусы семьи недоступны")
        _family(user)
        now = datetime.utcnow()
        item = FamilyStatus(family_id=user.family_id, user_id=user.id, status=payload.status, note=payload.note.strip(), created_at=now, expires_at=now + timedelta(hours=payload.duration_hours))
        db.add(item)
        db.commit()
        db.refresh(item)
        return {"id": item.id, "status": item.status, "note": item.note, "expires_at": item.expires_at.isoformat()}

    @router.get("/api/v2/family/status")
    def get_statuses(user: User = Depends(home_user), db: Session = Depends(session_dependency)):
        if user.family_id is None:
            raise HTTPException(status_code=409, detail="Статусы доступны только участникам семьи")
        if getattr(user, "workspace_is_guest", False):
            raise HTTPException(status_code=403, detail="Гостям личного пространства статусы семьи недоступны")
        _family(user)
        now = datetime.utcnow()
        rows = db.scalars(select(FamilyStatus).where(FamilyStatus.family_id == user.family_id, FamilyStatus.expires_at > now).order_by(FamilyStatus.created_at.desc())).all()
        latest = {}
        for row in rows:
            if row.user_id not in latest:
                member = db.get(User, row.user_id)
                latest[row.user_id] = {"user_id": row.user_id, "display_name": member.display_name if member else "", "status": row.status, "note": row.note, "created_at": row.created_at.isoformat(), "expires_at": row.expires_at.isoformat()}
        return {"items": list(latest.values())}

    @router.post("/api/v2/chat/rooms", status_code=201)
    def create_room(payload: RoomPayload, _csrf: Annotated[None, Depends(require_csrf)], user: User = Depends(chat_user), db: Session = Depends(session_dependency)):
        _family(user)
        member_ids = sorted(set(payload.member_ids + [user.id]))
        selected_workspace_owner_id = getattr(user, "workspace_owner_id", user.id)
        family_ids = (
            {selected_workspace_owner_id}
            if getattr(user, "workspace_is_guest", False) or user.family_id is None
            else {row[0] for row in db.execute(select(User.id).where(User.family_id == user.family_id)).all()}
        )
        invited_ids = set(db.scalars(select(WorkspaceAccess.member_id).where(
            WorkspaceAccess.owner_id == selected_workspace_owner_id,
            WorkspaceAccess.is_active.is_(True),
        )).all())
        allowed_member_ids = family_ids | invited_ids | {selected_workspace_owner_id}
        if not set(member_ids).issubset(allowed_member_ids):
            raise HTTPException(status_code=422, detail="В чате могут быть только участники этого пространства")
        if payload.room_type == "direct" and len(member_ids) != 2:
            raise HTTPException(status_code=422, detail="Для личного чата нужны ровно два участника")
        if getattr(user, "workspace_is_guest", False) and user.family_id is not None and payload.room_type == "family":
            raise HTTPException(status_code=403, detail="Гость может создавать личные и групповые чаты, но не общий чат всей семьи")
        shared_room = bool(payload.is_shared or getattr(user, "workspace_is_guest", False))
        item = ChatRoomV2(family_id=user.family_id, workspace_owner_id=selected_workspace_owner_id,
                          is_shared=shared_room, owner_id=user.id, title=payload.title.strip(),
                          room_type=payload.room_type, member_ids_json=json.dumps(member_ids),
                          created_at=datetime.utcnow(), updated_at=datetime.utcnow())
        db.add(item)
        db.commit()
        db.refresh(item)
        return {"id": item.id, "title": item.title, "room_type": item.room_type, "member_ids": member_ids}

    @router.get("/api/v2/chat/rooms")
    def list_rooms(user: User = Depends(chat_user), db: Session = Depends(session_dependency)):
        _family(user)
        personal = personal_workspace_scope(ChatRoomV2, user)
        room_scope = personal if user.family_id is None else (
            (ChatRoomV2.family_id == user.family_id) | personal
        )
        rows = db.scalars(select(ChatRoomV2).where(room_scope).order_by(ChatRoomV2.updated_at.desc())).all()
        is_guest = bool(getattr(user, "workspace_is_guest", False))
        visible = [
            room for room in rows
            if (
                room.room_type == "family"
                and (room.is_shared or (not is_guest and room.owner_id == user.id))
            ) or (
                room.room_type in {"direct", "group"}
                and user.id in set(json.loads(room.member_ids_json or "[]"))
            )
        ]
        return {"items": [{"id": x.id, "title": x.title, "room_type": x.room_type, "updated_at": x.updated_at.isoformat()} for x in visible]}

    @router.get("/api/v2/chat/rooms/{room_id}/messages")
    def list_messages(room_id: int, before_id: int | None = Query(default=None, ge=1), limit: int = Query(default=50, ge=1, le=100), user: User = Depends(chat_user), db: Session = Depends(session_dependency)):
        _family(user)
        _room_access(db, user, room_id)
        personal_messages = personal_workspace_scope(ChatMessageV2, user)
        message_scope = personal_messages if user.family_id is None else (
            (ChatMessageV2.family_id == user.family_id) | personal_messages
        )
        query = select(ChatMessageV2).where(ChatMessageV2.room_id == room_id, message_scope)
        if before_id:
            query = query.where(ChatMessageV2.id < before_id)
        rows = db.scalars(query.order_by(ChatMessageV2.id.desc()).limit(limit)).all()
        return {"items": [{"id": x.id, "sender_id": x.sender_id, "body": x.body, "created_at": x.created_at.isoformat(), "edited_at": x.edited_at.isoformat() if x.edited_at else None} for x in reversed(rows)]}

    @router.post("/api/v2/chat/rooms/{room_id}/messages", status_code=201)
    def send_message(room_id: int, payload: MessagePayload, _csrf: Annotated[None, Depends(require_csrf)], user: User = Depends(chat_user), db: Session = Depends(session_dependency)):
        _family(user)
        room = _room_access(db, user, room_id)
        now = datetime.utcnow()
        item = ChatMessageV2(room_id=room.id, family_id=room.family_id,
                             workspace_owner_id=room.workspace_owner_id or workspace_owner_id(user),
                             sender_id=user.id, body=payload.body, created_at=now)
        room.updated_at = now
        db.add(item)
        db.commit()
        db.refresh(item)
        return {"id": item.id, "room_id": room.id, "sender_id": user.id, "body": item.body, "created_at": now.isoformat()}

    @router.get("/api/v2/profile/notification-preferences")
    def get_notification_preferences(user: User = Depends(current_user), db: Session = Depends(session_dependency)):
        item = db.get(NotificationPreference, user.id)
        defaults = {key: True for key in ("tasks", "calendar", "birthdays", "shopping", "health", "chat", "finance")}
        if item:
            defaults.update(json.loads(item.preferences_json or "{}"))
        return {"push_enabled": bool(user.push_enabled), "mute_until": user.mute_until.isoformat() if user.mute_until else None, "categories": defaults}

    @router.patch("/api/v2/profile/notification-preferences")
    def patch_notification_preferences(payload: NotificationPayload, _csrf: Annotated[None, Depends(require_csrf)], user: User = Depends(current_user), db: Session = Depends(session_dependency)):
        item = db.get(NotificationPreference, user.id)
        values = json.loads(item.preferences_json or "{}") if item else {}
        values.update(payload.categories)
        if item is None:
            item = NotificationPreference(user_id=user.id, preferences_json=json.dumps(values), updated_at=datetime.utcnow())
            db.add(item)
        else:
            item.preferences_json = json.dumps(values)
            item.updated_at = datetime.utcnow()
        db.commit()
        return {"categories": values}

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
        scheduled = datetime.strptime(payload.scheduled_at, "%Y-%m-%dT%H:%M")
        scheduled_day = scheduled.date()
        course_start = date.fromisoformat(course.start_date)
        course_end = date.fromisoformat(course.end_date) if course.end_date else None
        if scheduled_day < course_start or (course_end is not None and scheduled_day > course_end):
            raise HTTPException(status_code=422, detail="Дата приёма находится вне периода курса")
        if scheduled.strftime("%H:%M") not in json.loads(course.schedule_json or "[]"):
            raise HTTPException(status_code=422, detail="Время не входит в расписание курса")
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

    return router
