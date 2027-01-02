from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class RecipeCreate(BaseModel):
    category: str = Field(default="Другое", max_length=80)
    title: str = Field(min_length=1, max_length=200)
    ingredients: str = Field(min_length=1, max_length=12000)
    instructions: str = Field(default="", max_length=20000)
    is_shared: bool = False

    @field_validator("category", "title", "ingredients", "instructions")
    @classmethod
    def trim_text(cls, value: str) -> str:
        return value.strip()

    @field_validator("category", "title", "ingredients")
    @classmethod
    def require_content(cls, value: str) -> str:
        if not value:
            raise ValueError("Поле не должно быть пустым")
        return value


class RecipeUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    category: str | None = Field(default=None, max_length=80)
    title: str | None = Field(default=None, min_length=1, max_length=200)
    ingredients: str | None = Field(default=None, min_length=1, max_length=12000)
    instructions: str | None = Field(default=None, max_length=20000)
    is_shared: bool | None = None

    @model_validator(mode="after")
    def reject_explicit_nulls(self):
        for field in ("category", "title", "ingredients", "instructions", "is_shared"):
            if field in self.model_fields_set and getattr(self, field) is None:
                raise ValueError(f"Поле {field} не может быть пустым")
        return self

    @field_validator("category", "title", "ingredients", "instructions")
    @classmethod
    def trim_text(cls, value: str | None) -> str | None:
        return value.strip() if value is not None else None

    @field_validator("category", "title", "ingredients")
    @classmethod
    def require_content(cls, value: str | None) -> str | None:
        if value is not None and not value:
            raise ValueError("Поле не должно быть пустым")
        return value


class RecipeShoppingRequest(BaseModel):
    selected_ingredients: list[str] | None = Field(default=None, max_length=200)
    store_name: str = Field(default="", max_length=100)

    @field_validator("selected_ingredients")
    @classmethod
    def clean_selected_ingredients(cls, value: list[str] | None) -> list[str] | None:
        if value is None:
            return None
        cleaned = [" ".join(item.split()) for item in value if item.strip()]
        if not cleaned:
            raise ValueError("Выберите хотя бы один ингредиент")
        if len(cleaned) != len(set(item.casefold() for item in cleaned)):
            raise ValueError("Ингредиенты не должны повторяться")
        return cleaned

    @field_validator("store_name")
    @classmethod
    def trim_store(cls, value: str) -> str:
        return value.strip()


class RecipeOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    category: str
    title: str
    ingredients: str
    instructions: str
    is_shared: bool
    created_at: datetime
    updated_at: datetime


class RecipeCategoryCreate(BaseModel):
    name: str = Field(min_length=1, max_length=80)

    @field_validator("name")
    @classmethod
    def clean_name(cls, value: str) -> str:
        value = " ".join(value.split())
        if not value:
            raise ValueError("Название категории не должно быть пустым")
        return value


class RecipeCategoryUpdate(RecipeCategoryCreate):
    pass
