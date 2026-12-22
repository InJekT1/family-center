from datetime import date, datetime, timedelta
from typing import Annotated
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response, status
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator
from sqlalchemy import Boolean, ForeignKey, Integer, String, Text, or_, select
from sqlalchemy.orm import Mapped, Session, mapped_column

from ...core.database import Base
from ..identity.auth import require_csrf
from ..identity.dependencies import build_current_user_dependency
from ..identity.models import User


class HomeItem(Base):
    __tablename__ = "home_items_v2"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    family_id: Mapped[int] = mapped_column(ForeignKey("families.id", ondelete="CASCADE"), nullable=False, index=True)
    owner_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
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
                date.fromisoformat(value)
            except ValueError as exc:
                raise ValueError("Дата должна быть в формате ГГГГ-ММ-ДД") from exc
        return value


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
            date.fromisoformat(value)
        except ValueError as exc:
            raise ValueError("Дата должна быть в формате ГГГГ-ММ-ДД") from exc
        return value


def _serialize(item: HomeItem, user_id: int) -> dict:
    return {
        "id": item.id, "item_name": item.item_name, "category": item.category,
        "room": item.room, "storage_location": item.storage_location,
        "brand_model": item.brand_model, "serial_number": item.serial_number,
        "purchase_date": item.purchase_date, "warranty_until": item.warranty_until,
        "maintenance_date": item.maintenance_date, "notes": item.notes,
        "is_shared": item.is_shared, "is_owner": item.owner_id == user_id,
    }


def list_home_items(db: Session, user: User, search: str = "", category: str = "",\n                    room: str = "", shared: bool | None = None) -> list[dict]:
    if not user.family_id:
        return []
    query = select(HomeItem).where(
        HomeItem.family_id == user.family_id,
        or_(HomeItem.is_shared.is_(True), HomeItem.owner_id == user.id),
    )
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


def _require_family(user: User) -> None:
    if not user.family_id:
        raise HTTPException(status_code=409, detail="Сначала создайте семью или присоединитесь к ней")


def _editable(db: Session, user: User, item_id: int) -> HomeItem:
    _require_family(user)
    item = db.scalar(select(HomeItem).where(HomeItem.id == item_id, HomeItem.family_id == user.family_id))
    if item is None:
        raise HTTPException(status_code=404, detail="Вещь не найдена")
    if item.owner_id != user.id and (not user.is_admin or not item.is_shared):
        raise HTTPException(status_code=403, detail="Изменять запись может её автор или администратор общей записи")
    return item


def _save(db: Session, item: HomeItem, user: User) -> dict:
    db.add(item)
    db.commit()
    db.refresh(item)
    return _serialize(item, user.id)


def build_home_router(session_dependency):
    router = APIRouter(prefix="/api/v2/home/items", tags=["home"])
    current_user = build_current_user_dependency(session_dependency)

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
        _require_family(user)
        item = HomeItem(family_id=user.family_id, owner_id=user.id, **payload.model_dump())
        return _save(db, item, user)

    @router.patch("/{item_id}")
    def patch_item(item_id: int, payload: HomeItemUpdate,
                   _csrf: Annotated[None, Depends(require_csrf)],
                   user: User = Depends(current_user), db: Session = Depends(session_dependency)):
        item = _editable(db, user, item_id)
        for key, value in payload.model_dump(exclude_unset=True).items():
            setattr(item, key, value.strip() if isinstance(value, str) else value)
        return _save(db, item, user)

    @router.delete("/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
    def remove_item(item_id: int, _csrf: Annotated[None, Depends(require_csrf)],
                    user: User = Depends(current_user), db: Session = Depends(session_dependency)):
        db.delete(_editable(db, user, item_id))
        db.commit()
        return Response(status_code=status.HTTP_204_NO_CONTENT)

    return router
