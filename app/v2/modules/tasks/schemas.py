from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, model_validator


class TaskCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str = Field(min_length=1, max_length=200)
    notes: str = Field(default="", max_length=4000)
    due_at: datetime | None = None
    is_shared: bool = True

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

    @model_validator(mode="after")
    def validate_patch(self):
        for field in ("title", "notes", "is_shared", "is_completed"):
            if field in self.model_fields_set and getattr(self, field) is None:
                raise ValueError(f"Поле {field} не может быть пустым")
        if self.title is not None and not self.title.strip():
            raise ValueError("Название задачи не может быть пустым")
        return self
