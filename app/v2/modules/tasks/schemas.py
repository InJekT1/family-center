from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, model_validator

from ..calendar.recurrence import REPEAT_INTERVALS


class TaskCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    title: str = Field(min_length=1, max_length=200)
    notes: str = Field(default="", max_length=4000)
    due_at: datetime | None = None
    repeat_interval: str = "once"
    custom_next_at: datetime | None = None
    is_shared: bool = False
    parent_task_id: int | None = Field(default=None, gt=0)
    assigned_user_ids: list[int] = Field(default_factory=list, max_length=50)

    @model_validator(mode="after")
    def validate_task(self):
        if not self.title.strip():
            raise ValueError("Название задачи не может быть пустым")
        if self.repeat_interval not in REPEAT_INTERVALS:
            raise ValueError("Недопустимый интервал повторения")
        if self.repeat_interval != "once" and self.due_at is None:
            raise ValueError("Для повторяющейся задачи укажите срок")
        if self.repeat_interval == "custom":
            if self.custom_next_at is None:
                raise ValueError("Для произвольного повтора укажите следующую дату")
            try:
                if self.custom_next_at <= self.due_at:
                    raise ValueError("Следующий срок должен быть позже текущего")
            except TypeError as exc:
                raise ValueError("Даты задачи должны использовать совместимые часовые пояса") from exc
        elif self.custom_next_at is not None:
            raise ValueError("Произвольная дата допустима только для своего интервала")
        if self.parent_task_id is not None and self.repeat_interval != "once":
            raise ValueError("Повторение можно настроить только для родительской задачи")
        if len(set(self.assigned_user_ids)) != len(self.assigned_user_ids) or any(uid <= 0 for uid in self.assigned_user_ids):
            raise ValueError("Список исполнителей содержит некорректные идентификаторы")
        return self


class TaskUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    title: str | None = Field(default=None, min_length=1, max_length=200)
    notes: str | None = Field(default=None, max_length=4000)
    due_at: datetime | None = None
    repeat_interval: str | None = None
    custom_next_at: datetime | None = None
    is_shared: bool | None = None
    is_completed: bool | None = None
    is_archived: bool | None = None
    parent_task_id: int | None = Field(default=None, gt=0)
    assigned_user_ids: list[int] | None = Field(default=None, max_length=50)

    @model_validator(mode="after")
    def validate_patch(self):
        for field in ("title", "notes", "is_shared", "is_completed", "is_archived", "repeat_interval", "assigned_user_ids"):
            if field in self.model_fields_set and getattr(self, field) is None:
                raise ValueError(f"Поле {field} не может быть пустым")
        if self.title is not None and not self.title.strip():
            raise ValueError("Название задачи не может быть пустым")
        if self.repeat_interval is not None and self.repeat_interval not in REPEAT_INTERVALS:
            raise ValueError("Недопустимый интервал повторения")
        interval = self.repeat_interval
        if interval == "custom" and self.custom_next_at is None:
            raise ValueError("Для произвольного повтора укажите следующую дату")
        if interval is not None and interval != "custom" and self.custom_next_at is not None:
            raise ValueError("Произвольная дата допустима только для своего интервала")
        if self.custom_next_at is not None and self.due_at is not None:
            try:
                if self.custom_next_at <= self.due_at:
                    raise ValueError("Следующий срок должен быть позже текущего")
            except TypeError as exc:
                raise ValueError("Даты задачи должны использовать совместимые часовые пояса") from exc
        if self.parent_task_id is not None and interval not in (None, "once"):
            raise ValueError("Повторение можно настроить только для родительской задачи")
        if self.assigned_user_ids is not None and (
            len(set(self.assigned_user_ids)) != len(self.assigned_user_ids)
            or any(uid <= 0 for uid in self.assigned_user_ids)
        ):
            raise ValueError("Список исполнителей содержит некорректные идентификаторы")
        return self


class TaskBatchComplete(BaseModel):
    model_config = ConfigDict(extra="forbid")
    task_ids: list[int] = Field(min_length=1, max_length=100)
    completed: bool = True

    @model_validator(mode="after")
    def validate_ids(self):
        if len(set(self.task_ids)) != len(self.task_ids):
            raise ValueError("Список задач содержит повторяющиеся ID")
        if any(task_id <= 0 for task_id in self.task_ids):
            raise ValueError("ID задач должны быть положительными")
        return self


class TaskBatchArchive(BaseModel):
    model_config = ConfigDict(extra="forbid")
    task_ids: list[int] = Field(min_length=1, max_length=100)

    @model_validator(mode="after")
    def validate_ids(self):
        if len(set(self.task_ids)) != len(self.task_ids) or any(task_id <= 0 for task_id in self.task_ids):
            raise ValueError("Список задач содержит некорректные или повторяющиеся ID")
        return self


class TaskBatchReschedule(BaseModel):
    model_config = ConfigDict(extra="forbid")
    task_ids: list[int] = Field(min_length=1, max_length=100)
    due_at: datetime

    @model_validator(mode="after")
    def validate_ids(self):
        if len(set(self.task_ids)) != len(self.task_ids) or any(task_id <= 0 for task_id in self.task_ids):
            raise ValueError("Список задач содержит некорректные или повторяющиеся ID")
        return self
