from datetime import date, datetime

from pydantic import BaseModel, Field, field_validator, model_validator


MEAL_TYPES = {"breakfast", "lunch", "dinner"}
DATED_MEAL_TYPES = MEAL_TYPES | {"holiday"}


class WeeklyMealShoppingRequest(BaseModel):
    store_name: str = Field(default="", max_length=100)
    selected_ingredients: list[str] | None = Field(default=None, max_length=200)

    @field_validator("store_name")
    @classmethod
    def trim_store_name(cls, value: str) -> str:
        return value.strip()

    @field_validator("selected_ingredients")
    @classmethod
    def clean_selected_ingredients(cls, value: list[str] | None) -> list[str] | None:
        if value is None:
            return None
        cleaned = [" ".join(item.split()) for item in value if item.strip()]
        if not cleaned or len(cleaned) != len(set(item.casefold() for item in cleaned)):
            raise ValueError("Выберите неповторяющиеся ингредиенты")
        return cleaned


class DatedMealShoppingRequest(BaseModel):
    from_date: date
    to_date: date
    store_name: str = Field(default="", max_length=100)
    selected_ingredients: list[str] | None = Field(default=None, max_length=200)

    @field_validator("store_name")
    @classmethod
    def trim_store_name(cls, value: str) -> str:
        return value.strip()

    @field_validator("selected_ingredients")
    @classmethod
    def clean_selected_ingredients(cls, value: list[str] | None) -> list[str] | None:
        if value is None:
            return None
        cleaned = [" ".join(item.split()) for item in value if item.strip()]
        if not cleaned or len(cleaned) != len(set(item.casefold() for item in cleaned)):
            raise ValueError("Выберите неповторяющиеся ингредиенты")
        return cleaned

    @model_validator(mode="after")
    def validate_range(self):
        if self.to_date < self.from_date or (self.to_date - self.from_date).days > 366:
            raise ValueError("Некорректный диапазон дат")
        return self


class WeeklyMealApplyRequest(BaseModel):
    from_date: date
    days: int = Field(default=7, ge=1, le=31)
    replace_existing: bool = False


class MealSlotUpdate(BaseModel):
    recipe_id: int | None = Field(default=None, ge=1)
    custom_title: str = Field(default="", max_length=200)
    is_shared: bool = False

    @model_validator(mode="after")
    def require_one_meal(self):
        if self.recipe_id is None and not self.custom_title.strip():
            raise ValueError("Выберите рецепт или укажите блюдо")
        return self


class MealSlotOut(BaseModel):
    id: int
    day_index: int | None = None
    plan_date: date | None = None
    meal_type: str
    recipe_id: int | None
    recipe_title: str | None
    custom_title: str
    updated_at: datetime
    is_shared: bool = False
