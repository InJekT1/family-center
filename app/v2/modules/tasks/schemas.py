from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, model_validator


class TaskCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str = Field(min_length=1, max_length=200)
    notes: str = Field(default="", max_length=4000)
    due_at: datetime | None = None
    is_shared: bool = True
    parent_task_id: int | None = Field(default=None, gt=0)

    @model_validator(mode="after")
    def validate_title(self):
        if not self.title.strip():
            raise ValueError("Название задачи не может быть пустым")
        return self


class TaskUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str | None = Field(default=None, min_length=1, max_length=200)
    notes: str | None = Field(default=None, max_length=4000)
    due_at: datetime | None = None
    is_shared: bool | None = None
    is_completed: bool | None = None
    is_archived: bool | None = None
    parent_task_id: int | None = Field(default=None, gt=0)

    @model_validator(mode="after")
    def validate_patch(self):
        for field in ("title", "notes", "is_shared", "is_completed", "is_archived"):
            if field in self.model_fields_set and getattr(self, field) is None:
                raise ValueError(f"Поле {field} не может быть пустым")
        if self.title is not None and not self.title.strip():
            raise ValueError("Название задачи не может быть пустым")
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
