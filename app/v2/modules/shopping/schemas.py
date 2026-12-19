from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator


class ShoppingItemCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    quantity: str = Field(default="", max_length=60)
    store_name: str = Field(default="", max_length=100)
    notes: str = Field(default="", max_length=2000)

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
    title: str | None = Field(default=None, min_length=1, max_length=200)
    quantity: str | None = Field(default=None, max_length=60)
    store_name: str | None = Field(default=None, max_length=100)
    notes: str | None = Field(default=None, max_length=2000)
    is_purchased: bool | None = None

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
