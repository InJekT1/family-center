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
    tank_volume: Mapped[float] = mapped_column(Float, nullable=False, default=55.0)
    avg_consumption: Mapped[float] = mapped_column(Float, nullable=False, default=9.5)
    fuel_price: Mapped[float] = mapped_column(Float, nullable=False, default=60.0)
    work_days_per_month: Mapped[int] = mapped_column(Integer, nullable=False, default=15)
    commute_one_way_km: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    weekend_km_per_month: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    oil_warn_km: Mapped[int] = mapped_column(Integer, nullable=False, default=1000)
    parts_note: Mapped[str] = mapped_column(String(2000), nullable=False, default="")
    osago_expires_on: Mapped[str | None] = mapped_column(String(10), nullable=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=datetime.utcnow)


class VehicleLog(Base):
    __tablename__ = "vehicle_logs_v2"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    vehicle_id: Mapped[int | None] = mapped_column(ForeignKey("vehicle_profiles_v2.id", ondelete="SET NULL"), nullable=True, index=True)
    finance_transaction_id: Mapped[int | None] = mapped_column(ForeignKey("finance_transactions_v2.id", ondelete="SET NULL"), nullable=True, index=True)
    is_budgeted: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    fund_source: Mapped[str] = mapped_column(String(16), nullable=False, default="general")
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
    liters: Mapped[float | None] = mapped_column(Float, nullable=True)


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
    amount: float = Field(default=0, ge=0, le=100_000_000)
    add_to_budget: bool = False
    fund_source: str = Field(default="general", pattern="^(fuel|maintenance|general)$")
    notes: str = Field(default="", max_length=1000)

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


class VehiclePayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: str = Field(min_length=1, max_length=120)
    is_shared: bool = False
    make_model: str = Field(default="", max_length=160)
    plate: str = Field(default="", max_length=24)
    current_mileage: int = Field(ge=0, le=2_000_000)
    oil_interval: int = Field(default=10000, ge=1000, le=50000)
    last_oil_mileage: int = Field(default=0, ge=0, le=2_000_000)
    tank_volume: float = Field(default=55.0, ge=5, le=250, allow_inf_nan=False)
    avg_consumption: float = Field(default=9.5, ge=1, le=60, allow_inf_nan=False)
    fuel_price: float = Field(default=60.0, ge=0.1, le=1000, allow_inf_nan=False)
    work_days_per_month: int = Field(default=15, ge=0, le=31)
    commute_one_way_km: float = Field(default=0.0, ge=0, le=1000, allow_inf_nan=False)
    weekend_km_per_month: float = Field(default=0.0, ge=0, le=10000, allow_inf_nan=False)
    oil_warn_km: int = Field(default=1000, ge=0, le=10000)
    parts_note: str = Field(default="", max_length=2000)
    osago_expires_on: date | None = None


class VehicleMileagePayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    current_mileage: int = Field(ge=0, le=2_000_000)


class VehicleFundTopupPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    fund_name: str = Field(pattern="^(Бензин|ТО и ремонт)$")
    amount: float = Field(gt=0, le=100_000_000, allow_inf_nan=False)

    @field_validator("amount")
    @classmethod
    def validate_amount_precision(cls, value):
        from decimal import Decimal
        amount = Decimal(str(value))
        if not amount.is_finite() or amount != amount.quantize(Decimal("0.01")):
            raise ValueError("Сумма должна быть указана с точностью до копеек")
        return float(amount)


class VehicleLogPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    log_type: str = Field(pattern="^(fuel|service|repair|insurance|other)$")
    title: str = Field(min_length=1, max_length=180)
    mileage: int = Field(ge=0, le=2_000_000)
    amount: float = Field(default=0, ge=0, le=100_000_000)
    liters: float | None = Field(default=None, gt=0, le=1000, allow_inf_nan=False)
    event_date: date
    notes: str = Field(default="", max_length=4000)
    add_to_budget: bool = False
    fund_source: str = Field(default="general", pattern="^(fuel|maintenance|general)$")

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

