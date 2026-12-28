from ...core.workspaces import personal_workspace_scope, require_workspace_user, workspace_owner_id
from datetime import date, datetime, timedelta
from typing import Annotated
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response, status
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator
from decimal import Decimal

from sqlalchemy import Boolean, ForeignKey, Integer, Numeric, String, Text, or_, select
from sqlalchemy.orm import Mapped, Session, mapped_column

from ...core.database import Base
from ..identity.auth import require_csrf
from ..identity.dependencies import build_current_user_dependency
from ..identity.models import User


class HomeItem(Base):
    __tablename__ = "home_items_v2"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    family_id: Mapped[int | None] = mapped_column(ForeignKey("families.id", ondelete="CASCADE"), nullable=True, index=True)
    owner_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    workspace_owner_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), nullable=True, index=True)
    item_name: Mapped[str] = mapped_column(String(180), nullable=False)
    category: Mapped[str] = mapped_column(String(80), nullable=False, default="")
    room: Mapped[str] = mapped_column(String(80), nullable=False, default="")
    storage_location: Mapped[str] = mapped_column(String(120), nullable=False, default="")
    brand_model: Mapped[str] = mapped_column(String(160), nullable=False, default="")
    serial_number: Mapped[str] = mapped_column(String(160), nullable=False, default="")
    purchase_date: Mapped[str] = mapped_column(String(10), nullable=False, default="")
    warranty_until: Mapped[str] = mapped_column(String(10), nullable=False, default="")
    maintenance_date: Mapped[str] = mapped_column(String(10), nullable=False, default="")
    notes: Mapped[str] = mapped_column(Text, nullable=False, default="")
    is_shared: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)


class HomeItemExpense(Base):
    __tablename__ = "home_item_expenses_v2"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    family_id: Mapped[int | None] = mapped_column(ForeignKey("families.id", ondelete="CASCADE"), nullable=True, index=True)
    item_id: Mapped[int] = mapped_column(ForeignKey("home_items_v2.id", ondelete="CASCADE"), nullable=False, index=True)
    owner_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    workspace_owner_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), nullable=True, index=True)
    expense_type: Mapped[str] = mapped_column(String(20), nullable=False)
    title: Mapped[str] = mapped_column(String(180), nullable=False)
    amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    occurred_on: Mapped[str] = mapped_column(String(10), nullable=False)
    notes: Mapped[str] = mapped_column(String(2000), nullable=False, default="")


class HomeItemExpensePayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    expense_type: str = Field(pattern="^(purchase|repair|maintenance|upgrade|other)$")
    title: str = Field(min_length=1, max_length=180)
    amount: Decimal = Field(gt=0, max_digits=10, decimal_places=2)
    occurred_on: date
    notes: str = Field(default="", max_length=2000)

    @field_validator("occurred_on")
    @classmethod
    def validate_occurred_on(cls, value: date) -> date:
        if value > date.today():
            raise ValueError("Дата расхода не может быть в будущем")
        return value

    @field_validator("title")
    @classmethod
    def clean_title(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Укажите название расхода")
        return value


def _is_workspace_guest(user: User) -> bool:
    return bool(getattr(user, "workspace_is_guest", False))


def _can_manage_shared_home(user: User) -> bool:
    if getattr(user, "workspace_is_guest", False):
        return False
    return bool(getattr(user, "workspace_is_owner", False) or user.is_admin)


def _serialize_expense(item: HomeItemExpense) -> dict:
    return {
        "id": item.id, "item_id": item.item_id, "expense_type": item.expense_type,
        "title": item.title, "amount": str(item.amount), "occurred_on": item.occurred_on,
        "notes": item.notes, "owner_id": item.owner_id,
    }


def list_home_item_expenses(db: Session, user: User, item_id: int) -> list[dict]:
    personal = personal_workspace_scope(HomeItem, user, shared_only=_is_workspace_guest(user))
    if user.family_id is None:
        item_scope = personal
    else:
        family_scope = (
            (HomeItem.family_id == user.family_id) & HomeItem.is_shared.is_(True)
            if _is_workspace_guest(user)
            else (HomeItem.family_id == user.family_id) & (
                or_(HomeItem.is_shared.is_(True), HomeItem.owner_id == user.id)
            )
        )
        item_scope = or_(family_scope, personal)
    item_query = select(HomeItem).where(HomeItem.id == item_id, item_scope)
    item = db.scalar(item_query)
    if item is None:
        raise HTTPException(status_code=404, detail="Вещь не найдена")
    expense_query = select(HomeItemExpense).where(
        HomeItemExpense.item_id == item_id,
        HomeItemExpense.family_id == item.family_id,
    )
    if item.family_id is None:
        expense_query = expense_query.where(
            HomeItemExpense.workspace_owner_id == workspace_owner_id(user)
        )
    rows = db.scalars(expense_query.order_by(HomeItemExpense.occurred_on.desc(), HomeItemExpense.id.desc())).all()
    return [_serialize_expense(row) for row in rows]


def _validate_home_item_dates(purchase_date: str, warranty_until: str, maintenance_date: str) -> None:
    purchase = date.fromisoformat(purchase_date) if purchase_date else None
    warranty = date.fromisoformat(warranty_until) if warranty_until else None
    maintenance = date.fromisoformat(maintenance_date) if maintenance_date else None
    if purchase and warranty and warranty < purchase:
        raise ValueError("Гарантия не может закончиться раньше даты покупки")
    if purchase and maintenance and maintenance < purchase:
        raise ValueError("Дата обслуживания не может быть раньше даты покупки")


class HomeItemPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    item_name: str = Field(min_length=1, max_length=180)
    category: str = Field(default="", max_length=80)
    room: str = Field(default="", max_length=80)
    storage_location: str = Field(default="", max_length=120)
    brand_model: str = Field(default="", max_length=160)
    serial_number: str = Field(default="", max_length=160)
    purchase_date: str = Field(default="", max_length=10)
    warranty_until: str = Field(default="", max_length=10)
    maintenance_date: str = Field(default="", max_length=10)
    notes: str = Field(default="", max_length=5000)
    is_shared: bool = False

    @field_validator("item_name")
    @classmethod
    def clean_name(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Укажите название вещи")
        return value

    @field_validator("purchase_date", "warranty_until", "maintenance_date")
    @classmethod
    def validate_date(cls, value: str) -> str:
        if value:
            try:
                parsed = date.fromisoformat(value)
                if parsed.isoformat() != value:
                    raise ValueError("Дата должна быть в формате ГГГГ-ММ-ДД")
            except ValueError as exc:
                raise ValueError("Дата должна быть в формате ГГГГ-ММ-ДД") from exc
        return value

    @model_validator(mode="after")
    def validate_date_relationships(self):
        _validate_home_item_dates(self.purchase_date, self.warranty_until, self.maintenance_date)
        return self


class HomeItemUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    item_name: str | None = Field(default=None, max_length=180)
    category: str | None = Field(default=None, max_length=80)
    room: str | None = Field(default=None, max_length=80)
    storage_location: str | None = Field(default=None, max_length=120)
    brand_model: str | None = Field(default=None, max_length=160)
    serial_number: str | None = Field(default=None, max_length=160)
    purchase_date: str | None = Field(default=None, max_length=10)
    warranty_until: str | None = Field(default=None, max_length=10)
    maintenance_date: str | None = Field(default=None, max_length=10)
    notes: str | None = Field(default=None, max_length=5000)
    is_shared: bool | None = None

    @model_validator(mode="after")
    def validate_changes(self):
        if not self.model_fields_set:
            raise ValueError("Укажите хотя бы одно поле для изменения")
        if any(getattr(self, key) is None for key in self.model_fields_set):
            raise ValueError("Для очистки поля используйте пустую строку, а не null")
        return self

    @field_validator("item_name")
    @classmethod
    def clean_name(cls, value):
        if value is None:
            return value
        value = value.strip()
        if not value:
            raise ValueError("Укажите название вещи")
        return value

    @field_validator("purchase_date", "warranty_until", "maintenance_date")
    @classmethod
    def validate_date(cls, value):
        if value is None or not value:
            return value
        try:
            parsed = date.fromisoformat(value)
            if parsed.isoformat() != value:
                raise ValueError("Дата должна быть в формате ГГГГ-ММ-ДД")
        except ValueError as exc:
            raise ValueError("Дата должна быть в формате ГГГГ-ММ-ДД") from exc
        return value

    @model_validator(mode="after")
    def validate_date_relationships_when_complete(self):
        if all(key in self.model_fields_set for key in ("purchase_date", "warranty_until", "maintenance_date")):
            _validate_home_item_dates(self.purchase_date or "", self.warranty_until or "", self.maintenance_date or "")
        return self


def _serialize(item: HomeItem, user_id: int) -> dict:
    return {
        "id": item.id, "item_name": item.item_name, "category": item.category,
        "room": item.room, "storage_location": item.storage_location,
        "brand_model": item.brand_model, "serial_number": item.serial_number,
        "purchase_date": item.purchase_date, "warranty_until": item.warranty_until,
        "maintenance_date": item.maintenance_date, "notes": item.notes,
        "is_shared": item.is_shared, "is_owner": item.owner_id == user_id,
    }


def list_home_items(db: Session, user: User, search: str = "", category: str = "",
                    room: str = "", shared: bool | None = None) -> list[dict]:
    personal = personal_workspace_scope(HomeItem, user, shared_only=_is_workspace_guest(user))
    if user.family_id is None:
        scope = personal
    else:
        family_scope = (
            (HomeItem.family_id == user.family_id) & HomeItem.is_shared.is_(True)
            if _is_workspace_guest(user)
            else (HomeItem.family_id == user.family_id) & (
                or_(HomeItem.is_shared.is_(True), HomeItem.owner_id == user.id)
            )
        )
        scope = or_(family_scope, personal)
    query = select(HomeItem).where(scope)
    query = query.order_by(HomeItem.room.asc(), HomeItem.item_name.asc(), HomeItem.id.asc())
    term, category_term, room_term = search.strip().casefold(), category.strip().casefold(), room.strip().casefold()
    rows = db.scalars(query).all()
    result = []
    for item in rows:
        if shared is not None and item.is_shared is not shared:
            continue
        if category_term and category_term not in item.category.casefold():
            continue
        if room_term and room_term not in item.room.casefold():
            continue
        searchable = " ".join((item.item_name, item.category, item.room,
                               item.storage_location, item.brand_model,
                               item.serial_number, item.notes)).casefold()
        if term and term not in searchable:
            continue
        result.append(_serialize(item, user.id))
    return result


def list_home_reminders(
    db: Session, user: User, today: date | None = None,
    days_before: int = 30, days_after: int = 30,
    timezone_name: str = "Europe/Moscow",
) -> list[dict]:
    reference = today or datetime.now(ZoneInfo(timezone_name)).date()
    window_start = (reference - timedelta(days=days_before)).isoformat()
    limit = (reference + timedelta(days=days_after)).isoformat()
    reminders = []
    for item in list_home_items(db, user):
        for field, kind in (("warranty_until", "Гарантия"), ("maintenance_date", "Обслуживание")):
            due = item[field]
            if due and window_start <= due <= limit:
                days_until = (date.fromisoformat(due) - reference).days
                reminders.append({
                    "item_id": item["id"], "item_name": item["item_name"], "kind": kind,
                    "date": due, "days_until": days_until, "is_overdue": days_until < 0,
                })
    return sorted(reminders, key=lambda row: (row["date"], row["item_name"]))


def _editable(db: Session, user: User, item_id: int) -> HomeItem:
    personal = personal_workspace_scope(HomeItem, user, shared_only=_is_workspace_guest(user))
    if user.family_id is None:
        item_scope = personal
    else:
        family_scope = (
            (HomeItem.family_id == user.family_id) & HomeItem.is_shared.is_(True)
            if _is_workspace_guest(user)
            else (HomeItem.family_id == user.family_id) & (
                or_(HomeItem.is_shared.is_(True), HomeItem.owner_id == user.id)
            )
        )
        item_scope = or_(family_scope, personal)
    query = select(HomeItem).where(HomeItem.id == item_id, item_scope)
    item = db.scalar(query)
    if item is None:
        raise HTTPException(status_code=404, detail="Вещь не найдена")
    if item.owner_id != user.id and (not _can_manage_shared_home(user) or not item.is_shared):
        raise HTTPException(status_code=403, detail="Изменять запись может её автор или администратор общей записи")
    return item


def _save(db: Session, item: HomeItem, user: User) -> dict:
    db.add(item)
    db.commit()
    db.refresh(item)
    return _serialize(item, user.id)


def build_home_router(session_dependency):
    router = APIRouter(prefix="/api/v2/home/items", tags=["home"])
    current_user = require_workspace_user("home", session_dependency)

    @router.get("")
    def get_items(
        q: str = Query(default="", max_length=120),
        category: str = Query(default="", max_length=80),
        room: str = Query(default="", max_length=80),
        shared: bool | None = None,
        user: User = Depends(current_user), db: Session = Depends(session_dependency),
    ):
        return {"items": list_home_items(db, user, q, category, room, shared)}

    @router.get("/reminders")
    def get_reminders(
        request: Request,
        days_before: int = Query(default=30, ge=0, le=365),
        days_after: int = Query(default=30, ge=0, le=365),
        user: User = Depends(current_user), db: Session = Depends(session_dependency),
    ):
        return {"items": list_home_reminders(
            db, user, days_before=days_before, days_after=days_after,
            timezone_name=request.app.state.settings.timezone_name,
        )}

    @router.post("", status_code=status.HTTP_201_CREATED)
    def post_item(payload: HomeItemPayload, _csrf: Annotated[None, Depends(require_csrf)],
                  user: User = Depends(current_user), db: Session = Depends(session_dependency)):
        values = payload.model_dump()
        if _is_workspace_guest(user):
            values["is_shared"] = True
        item = HomeItem(family_id=user.family_id, owner_id=user.id,
                        workspace_owner_id=workspace_owner_id(user), **values)
        return _save(db, item, user)

    @router.patch("/{item_id}")
    def patch_item(item_id: int, payload: HomeItemUpdate,
                   _csrf: Annotated[None, Depends(require_csrf)],
                   user: User = Depends(current_user), db: Session = Depends(session_dependency)):
        item = _editable(db, user, item_id)
        changes = payload.model_dump(exclude_unset=True)
        if _is_workspace_guest(user) and changes.get("is_shared") is False:
            raise HTTPException(status_code=422, detail="В общем пространстве гостю доступны только общие вещи")
        effective = {
            "purchase_date": changes.get("purchase_date", item.purchase_date),
            "warranty_until": changes.get("warranty_until", item.warranty_until),
            "maintenance_date": changes.get("maintenance_date", item.maintenance_date),
        }
        try:
            _validate_home_item_dates(
                effective["purchase_date"], effective["warranty_until"], effective["maintenance_date"]
            )
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        for key, value in changes.items():
            setattr(item, key, value.strip() if isinstance(value, str) else value)
        return _save(db, item, user)

    @router.delete("/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
    def remove_item(item_id: int, _csrf: Annotated[None, Depends(require_csrf)],
                    user: User = Depends(current_user), db: Session = Depends(session_dependency)):
        item = _editable(db, user, item_id)
        foreign_expense_id = db.scalar(select(HomeItemExpense.id).where(
            HomeItemExpense.item_id == item.id,
            HomeItemExpense.owner_id != user.id,
        ).limit(1))
        if foreign_expense_id is not None:
            raise HTTPException(
                status_code=409,
                detail="У вещи есть расходы других участников. Сначала сохраните их историю отдельно.",
            )
        db.delete(item)
        db.commit()
        return Response(status_code=status.HTTP_204_NO_CONTENT)

    @router.get("/{item_id}/expenses")
    def get_item_expenses(item_id: int, user: User = Depends(current_user),
                          db: Session = Depends(session_dependency)):
        return {"items": list_home_item_expenses(db, user, item_id)}

    @router.post("/{item_id}/expenses", status_code=status.HTTP_201_CREATED)
    def post_item_expense(item_id: int, payload: HomeItemExpensePayload,
                          _csrf: Annotated[None, Depends(require_csrf)],
                          user: User = Depends(current_user), db: Session = Depends(session_dependency)):
        personal = personal_workspace_scope(HomeItem, user, shared_only=_is_workspace_guest(user))
        if user.family_id is None:
            item_scope = personal
        else:
            family_scope = (
                (HomeItem.family_id == user.family_id) & HomeItem.is_shared.is_(True)
                if _is_workspace_guest(user)
                else (HomeItem.family_id == user.family_id) & (
                    or_(HomeItem.is_shared.is_(True), HomeItem.owner_id == user.id)
                )
            )
            item_scope = or_(family_scope, personal)
        item_query = select(HomeItem).where(HomeItem.id == item_id, item_scope)
        item = db.scalar(item_query)
        if item is None:
            raise HTTPException(status_code=404, detail="Вещь не найдена")
        expense = HomeItemExpense(
            family_id=item.family_id, item_id=item.id, owner_id=user.id,
            workspace_owner_id=item.workspace_owner_id or workspace_owner_id(user),
            expense_type=payload.expense_type, title=payload.title.strip(),
            amount=payload.amount, occurred_on=payload.occurred_on.isoformat(),
            notes=payload.notes.strip(),
        )
        db.add(expense)
        db.commit()
        db.refresh(expense)
        return _serialize_expense(expense)

    @router.delete("/{item_id}/expenses/{expense_id}", status_code=status.HTTP_204_NO_CONTENT)
    def delete_item_expense(item_id: int, expense_id: int,
                            _csrf: Annotated[None, Depends(require_csrf)],
                            user: User = Depends(current_user), db: Session = Depends(session_dependency)):
        expense_query = select(HomeItemExpense).join(
            HomeItem, HomeItem.id == HomeItemExpense.item_id,
        ).where(
            HomeItemExpense.id == expense_id, HomeItemExpense.item_id == item_id,
            HomeItemExpense.family_id == HomeItem.family_id,
        )
        personal = personal_workspace_scope(HomeItem, user, shared_only=_is_workspace_guest(user))
        if user.family_id is None:
            item_scope = personal
        else:
            family_scope = (
                (HomeItem.family_id == user.family_id) & HomeItem.is_shared.is_(True)
                if _is_workspace_guest(user)
                else (HomeItem.family_id == user.family_id) & (
                    or_(HomeItem.is_shared.is_(True), HomeItem.owner_id == user.id)
                )
            )
            item_scope = or_(family_scope, personal)
        expense_query = expense_query.where(item_scope)
        expense_query = expense_query.where(or_(
            HomeItem.family_id.is_not(None),
            HomeItemExpense.workspace_owner_id == workspace_owner_id(user),
        ))
        expense = db.scalar(expense_query)
        if expense is None:
            raise HTTPException(status_code=404, detail="Расход не найден")
        if expense.owner_id != user.id and not _can_manage_shared_home(user):
            raise HTTPException(status_code=403, detail="Удалить запись может её автор или администратор семьи")
        db.delete(expense)
        db.commit()
        return Response(status_code=status.HTTP_204_NO_CONTENT)

    return router
