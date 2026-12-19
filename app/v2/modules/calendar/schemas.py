from datetime import datetime

from pydantic import BaseModel, Field, model_validator


class EventCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    notes: str = Field(default="", max_length=4000)
    starts_at: datetime
    ends_at: datetime | None = None
    all_day: bool = False

    @model_validator(mode="after")
    def validate_range(self):
        if self.ends_at:
            try:
                invalid = self.ends_at < self.starts_at
            except TypeError as exc:
                raise ValueError("Даты события должны использовать совместимые часовые пояса") from exc
            if invalid:
                raise ValueError("Окончание события не может быть раньше начала")
        if not self.title.strip():
            raise ValueError("Название события не может быть пустым")
        return self


class EventUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    notes: str | None = Field(default=None, max_length=4000)
    starts_at: datetime | None = None
    ends_at: datetime | None = None
    all_day: bool | None = None

    @model_validator(mode="after")
    def validate_patch(self):
        if "starts_at" in self.model_fields_set and self.starts_at is None:
            raise ValueError("Дата начала обязательна")
        for field in ("title", "notes", "starts_at", "all_day"):
            if field in self.model_fields_set and getattr(self, field) is None:
                raise ValueError(f"Поле {field} не может быть пустым")
        if self.title is not None and not self.title.strip():
            raise ValueError("Название события не может быть пустым")
        return self
