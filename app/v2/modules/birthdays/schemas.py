from datetime import date

from pydantic import BaseModel, ConfigDict, Field, field_validator


class BirthdayCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    person_name: str = Field(min_length=1, max_length=120)
    birth_date: str = Field(min_length=10, max_length=10)
    gift_ideas: str = Field(default="", max_length=4000)
    is_shared: bool = True

    @field_validator("person_name")
    @classmethod
    def validate_person_name(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Укажите имя")
        return value

    @field_validator("birth_date")
    @classmethod
    def validate_birth_date(cls, value: str) -> str:
        try:
            date.fromisoformat(value)
        except ValueError as exc:
            raise ValueError("Дата рождения должна быть в формате ГГГГ-ММ-ДД") from exc
        return value


class BirthdayUpdate(BirthdayCreate):
    pass
