from datetime import date
from pydantic import BaseModel, Field, model_validator


class FinanceTransactionCreate(BaseModel):
    entry_type: str
    category: str = Field(min_length=1, max_length=80)
    amount: float = Field(gt=0, allow_inf_nan=False)
    comment: str = Field(default="", max_length=500)
    is_personal: bool = False
    is_salary_contribution: bool = False

    @model_validator(mode="after")
    def validate_entry(self):
        if self.entry_type not in {"income", "expense"}:
            raise ValueError("Тип операции должен быть income или expense")
        if not self.category.strip():
            raise ValueError("Укажите категорию")
        if self.is_salary_contribution and (self.entry_type != "income" or self.is_personal):
            raise ValueError("Личным расходам и не-доходам нельзя назначить вклад в семейный бюджет")
        return self


class FinanceCategoryCreate(BaseModel):
    entry_type: str
    name: str = Field(min_length=1, max_length=80)

    @model_validator(mode="after")
    def validate_category(self):
        if self.entry_type not in {"income", "expense"} or not self.name.strip():
            raise ValueError("Некорректная категория")
        return self


class FinanceAccountCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    target_amount: float = Field(default=0, ge=0, allow_inf_nan=False)
    is_shared: bool = True


class FinanceMandatoryCreate(BaseModel):
    title: str = Field(min_length=1, max_length=120)
    expected_amount: float = Field(default=0, ge=0, allow_inf_nan=False)
    due_day: int = Field(default=1, ge=1, le=31)
    category: str = Field(default="Обязательные платежи", min_length=1, max_length=80)
    is_shared: bool = True


class IncomeDateSetting(BaseModel):
    user_id: int
    day_of_month: int = Field(ge=1, le=31)
    title: str = Field(default="Поступление", min_length=1, max_length=80)


class FinanceCycleUpdate(BaseModel):
    income_dates: list[IncomeDateSetting] = Field(max_length=100)

    @model_validator(mode="after")
    def unique_income_dates(self):
        keys = [(item.user_id, item.day_of_month) for item in self.income_dates]
        if len(keys) != len(set(keys)):
            raise ValueError("У одного участника повторяется дата поступления")
        return self


class FinancePeriodClose(BaseModel):
    confirm: bool = True


class FinanceAccountAdjust(BaseModel):
    action: str
    amount: float = Field(gt=0, allow_inf_nan=False)
    comment: str = Field(default="", max_length=300)

    @model_validator(mode="after")
    def validate_adjustment(self):
        if self.action not in {"add", "subtract"}:
            raise ValueError("Действие должно быть add или subtract")
        return self
