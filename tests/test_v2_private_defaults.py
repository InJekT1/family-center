import unittest
from datetime import datetime

from app.v2.modules.calendar.models import CalendarEvent
from app.v2.modules.calendar.schemas import EventCreate
from app.v2.modules.finance.models import FinanceAccount, FinanceMandatoryPayment, FinanceTransaction
from app.v2.modules.finance.schemas import FinanceAccountCreate, FinanceMandatoryCreate, FinanceTransactionCreate
from app.v2.modules.health.module import ChildMeasurement
from app.v2.modules.health.module import ChildMeasurementPayload
from app.v2.modules.tasks.models import Task
from app.v2.modules.tasks.schemas import TaskCreate


class PrivateByDefaultTests(unittest.TestCase):
    def test_api_schemas_default_new_records_to_private(self):
        self.assertFalse(TaskCreate(title="Моя задача").is_shared)
        self.assertFalse(EventCreate(title="Моё событие", starts_at=datetime(2026, 12, 28)).is_shared)
        self.assertTrue(FinanceTransactionCreate(entry_type="expense", category="Продукты", amount=10).is_personal)
        self.assertFalse(FinanceAccountCreate(name="Личный счёт").is_shared)
        self.assertFalse(FinanceMandatoryCreate(title="Личный платёж").is_shared)
        self.assertFalse(ChildMeasurementPayload(
            member_name="Пользователь", measured_on="2026-12-28", height_cm=170,
        ).is_shared)

    def test_orm_models_default_new_records_to_private(self):
        for model in (Task, CalendarEvent, FinanceAccount, FinanceMandatoryPayment, ChildMeasurement):
            with self.subTest(model=model.__name__):
                self.assertIsNotNone(model.__table__.c.is_shared.default)
                self.assertIs(model.__table__.c.is_shared.default.arg, False)
        self.assertIs(FinanceTransaction.__table__.c.is_personal.default.arg, True)


if __name__ == "__main__":
    unittest.main()
