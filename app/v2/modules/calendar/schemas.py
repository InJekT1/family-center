from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, model_validator

from .recurrence import REPEAT_INTERVALS


class EventFields(BaseModel):
    model_config = ConfigDict(extra="forbid")
    title: str = Field(min_length=1, max_length=200)
    notes: str = Field(default="", max_length=4000)
    starts_at: datetime
    ends_at: datetime | None = None
    all_day: bool = False
    repeat_interval: str = "once"
    custom_next_at: datetime | None = None
    is_shared: bool = False
    allowed_user_ids: list[int] = Field(default_factory=list, max_length=50)

    @model_validator(mode="after")
    def validate_event(self):
        if not self.title.strip():
            raise ValueError("Название события не может быть пустым")
        if self.repeat_interval not in REPEAT_INTERVALS:
            raise ValueError("Недопустимый интервал повторения")
        if self.repeat_interval == "custom" and self.custom_next_at is None:
            raise ValueError("Для произвольного повтора укажите следующую дату")
        if self.repeat_interval != "custom" and self.custom_next_at is not None:
            raise ValueError("Произвольная дата допустима только для своего интервала")
        if self.ends_at is not None:
            try:
                if self.ends_at < self.starts_at:
                    raise ValueError("Окончание события не может быть раньше начала")
            except TypeError as exc:
                raise ValueError("Даты события должны использовать совместимые часовые пояса") from exc
        if self.custom_next_at is not None:
            try:
                if self.custom_next_at <= self.starts_at:
                    raise ValueError("Следующее напоминание должно быть позже текущего")
            except TypeError as exc:
                raise ValueError("Даты события должны использовать совместимые часовые пояса") from exc
        if len(set(self.allowed_user_ids)) != len(self.allowed_user_ids) or any(uid <= 0 for uid in self.allowed_user_ids):
            raise ValueError("Список участников содержит некорректные идентификаторы")
        return self


class EventCreate(EventFields):
    pass


class EventUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    title: str | None = Field(default=None, min_length=1, max_length=200)
    notes: str | None = Field(default=None, max_length=4000)
    starts_at: datetime | None = None
    ends_at: datetime | None = None
    all_day: bool | None = None
    repeat_interval: str | None = None
    custom_next_at: datetime | None = None
    is_shared: bool | None = None
    allowed_user_ids: list[int] | None = Field(default=None, max_length=50)

    @model_validator(mode="after")
    def validate_patch(self):
        if "starts_at" in self.model_fields_set and self.starts_at is None:
            raise ValueError("Дата начала обязательна")
        for field in ("title", "notes", "all_day", "repeat_interval", "is_shared", "allowed_user_ids"):
            if field in self.model_fields_set and getattr(self, field) is None:
                raise ValueError(f"Поле {field} не может быть пустым")
        if self.title is not None and not self.title.strip():
            raise ValueError("Название события не может быть пустым")
        if self.repeat_interval is not None and self.repeat_interval not in REPEAT_INTERVALS:
            raise ValueError("Недопустимый интервал повторения")
        if self.allowed_user_ids is not None and (
            len(set(self.allowed_user_ids)) != len(self.allowed_user_ids)
            or any(uid <= 0 for uid in self.allowed_user_ids)
        ):
            raise ValueError("Список участников содержит некорректные идентификаторы")
        return self


class EventBatchDelete(BaseModel):
    model_config = ConfigDict(extra="forbid")
    event_ids: list[int] = Field(min_length=1, max_length=100)

    @model_validator(mode="after")
    def validate_ids(self):
        if len(set(self.event_ids)) != len(self.event_ids) or any(event_id <= 0 for event_id in self.event_ids):
            raise ValueError("Список событий содержит некорректные или повторяющиеся ID")
        return self


class EventBatchComplete(BaseModel):
    model_config = ConfigDict(extra="forbid")
    event_ids: list[int] = Field(min_length=1, max_length=100)

    @model_validator(mode="after")
    def validate_ids(self):
        if len(set(self.event_ids)) != len(self.event_ids) or any(event_id <= 0 for event_id in self.event_ids):
            raise ValueError("Список событий содержит некорректные или повторяющиеся ID")
        return self
