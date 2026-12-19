from datetime import date, datetime

from pydantic import BaseModel, Field, model_validator


MEAL_TYPES = {"breakfast", "lunch", "dinner"}


class MealSlotUpdate(BaseModel):
    recipe_id: int | None = Field(default=None, ge=1)
    custom_title: str = Field(default="", max_length=200)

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
