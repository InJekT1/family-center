from datetime import date
from decimal import Decimal, InvalidOperation
from pydantic import BaseModel, Field, field_validator, model_validator


def _validate_money_precision(value: float) -> float:
    try:
        amount = Decimal(str(value))
        if not amount.is_finite() or amount != amount.quantize(Decimal("0.01")):
            raise ValueError("Сумма должна быть указана с точностью до копеек")
    except (InvalidOperation, ValueError) as exc:
        raise ValueError("Сумма должна быть указана с точностью до копеек") from exc
    return float(amount)


class FinanceTransactionCreate(BaseModel):
    entry_type: str
    category: str = Field(min_length=1, max_length=80)
    amount: float = Field(gt=0, allow_inf_nan=False)
    comment: str = Field(default="", max_length=500)
    is_personal: bool = False
    is_shared: bool = False
    is_salary_contribution: bool = False
    occurred_on: date | None = None

    @field_validator("amount")
    @classmethod
    def validate_amount_precision(cls, value: float) -> float:
        return _validate_money_precision(value)

    @model_validator(mode="after")
    def validate_entry(self):
        if self.entry_type not in {"income", "expense"}:
            raise ValueError("Тип операции должен быть income или expense")
        if not self.category.strip():
            raise ValueError("Укажите категорию")
        if self.is_salary_contribution and (self.entry_type != "income" or self.is_personal):
            raise ValueError("Личным расходам и не-доходам нельзя назначить вклад в семейный бюджет")
        if self.is_salary_contribution:
            self.is_shared = True
        return self


class FinanceTransactionUpdate(BaseModel):
    entry_type: str | None = None
    category: str | None = Field(default=None, min_length=1, max_length=80)
    amount: float | None = Field(default=None, gt=0, allow_inf_nan=False)
    comment: str | None = Field(default=None, max_length=500)
    is_personal: bool | None = None
    is_shared: bool | None = None
    is_salary_contribution: bool | None = None
    occurred_on: date | None = None

    @field_validator("amount")
    @classmethod
    def validate_amount_precision(cls, value: float | None) -> float | None:
        return _validate_money_precision(value) if value is not None else None

    @model_validator(mode="after")
    def validate_patch(self):
        for field in ("entry_type", "category", "amount", "comment", "is_personal", "is_shared", "is_salary_contribution"):
            if field in self.model_fields_set and getattr(self, field) is None:
                raise ValueError(f"Поле {field} не может быть пустым")
        if self.entry_type is not None and self.entry_type not in {"income", "expense"}:
            raise ValueError("Тип операции должен быть income или expense")
        if self.category is not None and not self.category.strip():
            raise ValueError("Укажите категорию")
        entry_type = self.entry_type or "income"
        personal = self.is_personal if self.is_personal is not None else False
        contribution = self.is_salary_contribution if self.is_salary_contribution is not None else False
        if contribution and (entry_type != "income" or personal):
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


class FinanceCategoryUpdate(BaseModel):
    name: str = Field(min_length=1, max_length=80)

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Укажите название категории")
        return value


class FinanceAccountCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    target_amount: float = Field(default=0, ge=0, allow_inf_nan=False)
    is_shared: bool = False

    @field_validator("target_amount")
    @classmethod
    def validate_target_precision(cls, value: float) -> float:
        return _validate_money_precision(value)


class FinanceAccountUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=100)
    target_amount: float | None = Field(default=None, ge=0, allow_inf_nan=False)
    is_shared: bool | None = None

    @field_validator("target_amount")
    @classmethod
    def validate_target_precision(cls, value: float | None) -> float | None:
        return _validate_money_precision(value) if value is not None else None

    @model_validator(mode="after")
    def validate_patch(self):
        if not self.model_fields_set:
            raise ValueError("Укажите хотя бы одно поле для изменения")
        if self.name is not None and not self.name.strip():
            raise ValueError("Укажите название счёта")
        return self


class FinanceMandatoryCreate(BaseModel):
    title: str = Field(min_length=1, max_length=120)
    expected_amount: float = Field(default=0, ge=0, allow_inf_nan=False)
    due_day: int = Field(default=1, ge=1, le=31)
    category: str = Field(default="Обязательные платежи", min_length=1, max_length=80)
    is_shared: bool = False

    @field_validator("expected_amount")
    @classmethod
    def validate_expected_precision(cls, value: float) -> float:
        return _validate_money_precision(value)


class FinanceMandatoryUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=120)
    expected_amount: float | None = Field(default=None, ge=0, allow_inf_nan=False)
    due_day: int | None = Field(default=None, ge=1, le=31)
    category: str | None = Field(default=None, min_length=1, max_length=80)
    is_shared: bool | None = None

    @field_validator("expected_amount")
    @classmethod
    def validate_expected_precision(cls, value: float | None) -> float | None:
        return _validate_money_precision(value) if value is not None else None

    @model_validator(mode="after")
    def validate_patch(self):
        if not self.model_fields_set:
            raise ValueError("Укажите хотя бы одно поле для изменения")
        if self.title is not None and not self.title.strip():
            raise ValueError("Укажите название платежа")
        if self.category is not None and not self.category.strip():
            raise ValueError("Укажите категорию")
        return self


class IncomeDateSetting(BaseModel):
    user_id: int
    day_of_month: int = Field(ge=1, le=31)
    title: str = Field(default="Поступление", min_length=1, max_length=80)


class FinanceCycleUpdate(BaseModel):
    income_dates: list[IncomeDateSetting] = Field(max_length=100)
    close_day: int = Field(default=10, ge=1, le=28)
    cycle_mode: str = Field(default="salary_overlap")

    @field_validator("cycle_mode")
    @classmethod
    def validate_cycle_mode(cls, value: str) -> str:
        if value not in {"salary_overlap", "calendar_shift"}:
            raise ValueError("Правило периода должно быть salary_overlap или calendar_shift")
        return value

    @model_validator(mode="after")
    def unique_income_dates(self):
        keys = [(item.user_id, item.day_of_month) for item in self.income_dates]
        if len(keys) != len(set(keys)):
            raise ValueError("У одного участника повторяется дата поступления")
        return self


class FinancePeriodAllocation(BaseModel):
    source_account_id: int = Field(gt=0)
    action: str
    target_account_id: int | None = Field(default=None, gt=0)

    @model_validator(mode="after")
    def validate_allocation(self):
        if self.action not in {"keep", "to_auto_maintenance", "to_account", "to_general"}:
            raise ValueError("Недопустимое действие распределения остатка")
        if self.action == "to_account" and self.target_account_id is None:
            raise ValueError("Для перевода на счёт укажите счёт назначения")
        if self.action != "to_account" and self.target_account_id is not None:
            raise ValueError("Счёт назначения разрешён только для действия to_account")
        if self.target_account_id == self.source_account_id:
            raise ValueError("Счёт назначения должен отличаться от исходного")
        return self


class FinancePeriodClose(BaseModel):
    allocations: list[FinancePeriodAllocation] = Field(default_factory=list, max_length=100)


class FinanceAccountTransferCreate(BaseModel):
    source_account_id: int = Field(gt=0)
    destination_account_id: int = Field(gt=0)
    amount: float = Field(gt=0, allow_inf_nan=False)
    comment: str = Field(default="", max_length=300)

    @field_validator("amount")
    @classmethod
    def validate_amount_precision(cls, value: float) -> float:
        return _validate_money_precision(value)

    @model_validator(mode="after")
    def validate_accounts(self):
        if self.source_account_id == self.destination_account_id:
            raise ValueError("Счёт списания и счёт зачисления должны отличаться")
        return self


class FinanceAccountAdjust(BaseModel):
    action: str
    amount: float = Field(gt=0, allow_inf_nan=False)
    comment: str = Field(default="", max_length=300)

    @field_validator("amount")
    @classmethod
    def validate_amount_precision(cls, value: float) -> float:
        return _validate_money_precision(value)

    @model_validator(mode="after")
    def validate_adjustment(self):
        if self.action not in {"add", "subtract"}:
            raise ValueError("Действие должно быть add или subtract")
        return self
