from datetime import date, datetime
from decimal import Decimal, InvalidOperation

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class ShoppingItemCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    quantity: str = Field(default="", max_length=60)
    store_name: str = Field(default="", max_length=100)
    notes: str = Field(default="", max_length=2000)
    is_shared: bool = False

    @field_validator("title")
    @classmethod
    def clean_title(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Укажите название товара")
        return value

    @field_validator("quantity", "store_name", "notes")
    @classmethod
    def trim_optional_text(cls, value: str) -> str:
        return value.strip()


class ShoppingItemUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str | None = Field(default=None, min_length=1, max_length=200)
    quantity: str | None = Field(default=None, max_length=60)
    store_name: str | None = Field(default=None, max_length=100)
    notes: str | None = Field(default=None, max_length=2000)
    is_purchased: bool | None = None
    is_shared: bool | None = None

    @model_validator(mode="after")
    def reject_explicit_nulls(self):
        for field in ("title", "quantity", "store_name", "notes", "is_purchased", "is_shared"):
            if field in self.model_fields_set and getattr(self, field) is None:
                raise ValueError(f"Поле {field} не может быть пустым")
        return self

    @field_validator("title")
    @classmethod
    def clean_title(cls, value: str | None) -> str | None:
        if value is None:
            return value
        value = value.strip()
        if not value:
            raise ValueError("Укажите название товара")
        return value

    @field_validator("quantity", "store_name", "notes")
    @classmethod
    def trim_optional_text(cls, value: str | None) -> str | None:
        return value.strip() if value is not None else None


class ShoppingItemOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    quantity: str
    store_name: str
    notes: str
    is_purchased: bool
    purchased_at: datetime | None
    created_at: datetime

 
class ShoppingRepeatPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    item_ids: list[int] = Field(min_length=1, max_length=100)

    @model_validator(mode="after")
    def validate_ids(self):
        if any(item_id <= 0 for item_id in self.item_ids) or len(set(self.item_ids)) != len(self.item_ids):
            raise ValueError("Список покупок содержит некорректные или повторяющиеся ID")
        return self


class ShoppingBatchPurchase(BaseModel):
    model_config = ConfigDict(extra="forbid")
    item_ids: list[int] = Field(min_length=1, max_length=100)
    is_purchased: bool = True

    @model_validator(mode="after")
    def validate_ids(self):
        if any(item_id <= 0 for item_id in self.item_ids) or len(set(self.item_ids)) != len(self.item_ids):
            raise ValueError("Список товаров содержит некорректные или повторяющиеся ID")
        return self


class ShoppingRepeatDatePayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    purchase_date: date
    store_name: str | None = Field(default=None, max_length=100)

    @field_validator("store_name")
    @classmethod
    def clean_store_name(cls, value: str | None) -> str | None:
        value = value.strip() if value is not None else None
        return value or None


class ShoppingRepeatStorePayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    store_name: str = Field(min_length=1, max_length=100)

    @field_validator("store_name")
    @classmethod
    def clean_store_name(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Укажите магазин")
        return value



class ShoppingCheckoutPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    store_name: str = Field(default="", max_length=100)
    receipt_total: float = Field(gt=0, allow_inf_nan=False)
    add_to_budget: bool = True
    fund_account_id: int | None = Field(default=None, gt=0)
    item_ids: list[int] | None = Field(default=None, min_length=1, max_length=100)

    @field_validator("item_ids")
    @classmethod
    def validate_item_ids(cls, value: list[int] | None) -> list[int] | None:
        if value is not None and (any(item_id <= 0 for item_id in value) or len(set(value)) != len(value)):
            raise ValueError("Список товаров содержит некорректные или повторяющиеся ID")
        return value

    @field_validator("store_name")
    @classmethod
    def clean_checkout_store(cls, value: str) -> str:
        return value.strip()

    @field_validator("receipt_total")
    @classmethod
    def validate_receipt_total(cls, value: float) -> float:
        try:
            amount = Decimal(str(value))
            if not amount.is_finite() or amount != amount.quantize(Decimal("0.01")):
                raise ValueError("Сумма чека должна быть указана с точностью до копеек")
        except (InvalidOperation, ValueError) as exc:
            raise ValueError("Сумма чека должна быть указана с точностью до копеек") from exc
        return float(amount)


class ShoppingStoreCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: str = Field(min_length=1, max_length=100)

    @field_validator("name")
    @classmethod
    def clean_name(cls, value: str) -> str:
        value = " ".join(value.split())
        if not value:
            raise ValueError("Укажите название магазина")
        return value


class ShoppingStoreUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: str = Field(min_length=1, max_length=100)

    @field_validator("name")
    @classmethod
    def clean_name(cls, value: str) -> str:
        value = " ".join(value.split())
        if not value:
            raise ValueError("Укажите название магазина")
        return value
