import unittest
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo
from unittest.mock import patch

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.v2.core.config import Settings
from app.v2.core.database import Base, build_engine, build_session_factory
from app.v2.core.passwords import hash_password
from app.v2.main import create_app
from app.v2.modules.family.models import Family, WorkspaceAccess
from app.v2.modules.identity.models import User
from app.v2.modules.finance.models import FinanceAccount, FinanceAccountEntry, FinanceAccountTransfer, FinancePeriod, FinanceTransaction, FinanceCycleSettings
from app.v2.modules.finance.schemas import FinanceAccountTransferCreate
from app.v2.modules.finance.schemas import FinanceTransactionCreate
from app.v2.modules.finance.common import get_or_create_user_period
from app.v2.modules.finance import service as finance_service


class V2FinanceApiTests(unittest.TestCase):
    def setUp(self):
        self.engine = build_engine("sqlite://")
        Base.metadata.create_all(self.engine)
        self.factory = build_session_factory(self.engine)
        with Session(self.engine) as db:
            family = Family(name="Семья А", invite_code="finance-family-a")
            other = Family(name="Семья Б", invite_code="finance-family-b")
            db.add_all([family, other])
            db.flush()
            self.family_id, self.other_family_id = family.id, other.id
            db.add_all([
                User(id=1, username="admin", display_name="Основной", hashed_password=hash_password("family password"),
                     family_id=family.id, is_admin=True),
                User(id=2, username="spouse", display_name="Супруга", hashed_password=hash_password("family password"),
                     family_id=family.id),
                User(id=3, username="outsider", display_name="Чужой", hashed_password=hash_password("family password"),
                     family_id=other.id),
                User(id=4, username="standalone", display_name="Личное пространство", hashed_password=hash_password("family password")),
            ])
            db.commit()
        settings = Settings(session_secret="finance-test-secret-more-than-32-bytes",
                            database_url="sqlite://", cookie_secure=False)
        self.app = create_app(settings, session_factory=self.factory)
        self.client = TestClient(self.app)
        self.csrf = self.login(self.client, "admin")

    def tearDown(self):
        self.client.close()
        self.engine.dispose()

    def login(self, client, username):
        csrf = client.get("/api/v2/auth/csrf").json()["csrf_token"]
        response = client.post("/api/v2/auth/login",
                               json={"username": username, "password": "family password"},
                               headers={"x-csrf-token": csrf})
        self.assertEqual(response.status_code, 200)
        return csrf

    def headers(self, csrf=None):
        return {"x-csrf-token": csrf or self.csrf}

    def test_standalone_user_can_create_list_and_edit_private_transactions(self):
        personal = TestClient(self.app)
        try:
            csrf = self.login(personal, "standalone")
            headers = {"x-csrf-token": csrf}
            account = personal.post("/api/v2/finance/accounts", json={
                "name": "Личный резерв",
            }, headers=headers)
            self.assertEqual(account.status_code, 201, account.text)
            self.assertFalse(account.json()["is_shared"])
            visible_accounts = personal.get("/api/v2/finance/accounts").json()["items"]
            self.assertIn(account.json()["id"], {item["id"] for item in visible_accounts})

            created = personal.post("/api/v2/finance/transactions", json={
                "entry_type": "expense", "category": "Личное", "amount": 275.50,
            }, headers=headers)
            self.assertEqual(created.status_code, 201, created.text)
            self.assertTrue(created.json()["is_personal"])
            with Session(self.engine) as db:
                saved_transaction = db.get(FinanceTransaction, created.json()["id"])
                self.assertIsNone(saved_transaction.family_id)
                self.assertIsNotNone(saved_transaction.period_id)

            summary = personal.get("/api/v2/finance/summary")
            self.assertEqual(summary.status_code, 200, summary.text)
            self.assertEqual(summary.json()["personal_expense"], 275.50)
            self.assertEqual(summary.json()["transactions"][0]["id"], created.json()["id"])

            updated = personal.patch(
                f"/api/v2/finance/transactions/{created.json()['id']}",
                json={"amount": 300, "comment": "Обновлено"},
                headers=headers,
            )
            self.assertEqual(updated.status_code, 200, updated.text)
            self.assertTrue(updated.json()["is_personal"])
            self.assertEqual(updated.json()["amount"], 300)

            # A different user's personal transaction is never included.
            self.assertEqual(self.client.get("/api/v2/finance/summary").status_code, 200)
            owner_transactions = self.client.get("/api/v2/finance/summary").json()["transactions"]
            self.assertNotIn(created.json()["id"], {item["id"] for item in owner_transactions})
        finally:
            personal.close()


    def test_personal_workspace_with_active_member_counts_only_explicit_personal_expenses(self):
        personal = TestClient(self.app)
        try:
            csrf = self.login(personal, "standalone")
            with Session(self.engine) as db:
                standalone_user = db.get(User, 4)
                personal_period = get_or_create_user_period(db, standalone_user)
                db.add(WorkspaceAccess(
                    owner_id=4, member_id=1, can_finance=True, is_active=True,
                    invited_by=4,
                ))
                db.add_all([
                    FinanceTransaction(
                        family_id=None, period_id=personal_period.id, user_id=4,
                        workspace_owner_id=4, is_shared=True, entry_type="expense",
                        category="Личные расходы", amount=80, comment="",
                        is_personal=True, is_salary_contribution=False, author_name="Личное",
                    ),
                    FinanceTransaction(
                        family_id=None, period_id=personal_period.id, user_id=4,
                        workspace_owner_id=4, is_shared=True, entry_type="expense",
                        category="Общие расходы", amount=50, comment="",
                        is_personal=False, is_salary_contribution=False, author_name="Личное",
                    ),
                ])
                db.commit()
            summary = personal.get("/api/v2/finance/summary")
            self.assertEqual(summary.status_code, 200, summary.text)
            self.assertEqual(summary.json()["expense"], 130)
            self.assertEqual(summary.json()["personal_expense"], 80)
        finally:
            personal.close()


    def test_vehicle_funds_can_be_topped_up_and_fuel_balance_rolled_over(self):
        # Exercise vehicle-fund operations independently of salary-overlap income windows.
        with Session(self.engine) as db:
            db.add(FinanceCycleSettings(family_id=self.family_id, close_day=10, cycle_mode="calendar_shift"))
            db.commit()
        income = self.client.post("/api/v2/finance/transactions", json={
            "entry_type": "income", "category": "Доход", "amount": 1000,
            "comment": "Для автомобильных фондов", "is_shared": True,
            "occurred_on": (date.today() - timedelta(days=10)).isoformat(),
        }, headers=self.headers())
        self.assertEqual(income.status_code, 201, income.text)

        overview = self.client.get("/api/v2/vehicles/funds")
        self.assertEqual(overview.status_code, 200, overview.text)
        self.assertEqual(overview.json()["general_budget_balance"], 1000)
        balances = {item["name"]: item["balance"] for item in overview.json()["items"]}
        self.assertEqual(balances, {"Бензин": 0, "ТО и ремонт": 0})

        topup = self.client.post("/api/v2/vehicles/funds/topup", json={
            "fund_name": "Бензин", "amount": 250,
        }, headers=self.headers())
        self.assertEqual(topup.status_code, 200, topup.text)
        overview = self.client.get("/api/v2/vehicles/funds")
        self.assertEqual(overview.json()["general_budget_balance"], 750)
        self.assertEqual({item["name"]: item["balance"] for item in overview.json()["items"]}["Бензин"], 250)

        rollover = self.client.post("/api/v2/vehicles/funds/rollover-fuel", json={}, headers=self.headers())
        self.assertEqual(rollover.status_code, 200, rollover.text)
        overview = self.client.get("/api/v2/vehicles/funds")
        balances = {item["name"]: item["balance"] for item in overview.json()["items"]}
        self.assertEqual(balances, {"Бензин": 0, "ТО и ремонт": 250})
        self.assertEqual(overview.json()["general_budget_balance"], 750)

    def test_multiple_income_dates_determine_cycle_close_day(self):
        response = self.client.put("/api/v2/finance/cycle", json={"income_dates": [
            {"user_id": 1, "day_of_month": 10, "title": "Основная зарплата"},
            {"user_id": 1, "day_of_month": 15, "title": "Доплата"},
            {"user_id": 1, "day_of_month": 25, "title": "Премия"},
            {"user_id": 2, "day_of_month": 5, "title": "Зарплата супруги"},
        ]}, headers=self.headers())
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["close_day"], 25)
        self.assertEqual(len(response.json()["income_dates"]), 4)

    def test_invalid_foreign_member_income_schedule_does_not_replace_existing_cycle(self):
        initial = self.client.put("/api/v2/finance/cycle", json={"income_dates": [
            {"user_id": 1, "day_of_month": 10, "title": "Зарплата"},
            {"user_id": 2, "day_of_month": 5, "title": "Зарплата супруги"},
        ]}, headers=self.headers())
        self.assertEqual(initial.status_code, 200)
        rejected = self.client.put("/api/v2/finance/cycle", json={"income_dates": [
            {"user_id": 3, "day_of_month": 20, "title": "Чужой участник"},
        ]}, headers=self.headers())
        self.assertEqual(rejected.status_code, 422)
        current = self.client.get("/api/v2/finance/cycle").json()
        self.assertEqual(
            {(item["user_id"], item["day_of_month"]) for item in current["income_dates"]},
            {(1, 10), (2, 5)},
        )

    def test_shared_and_personal_transactions_are_separated(self):
        shared = self.client.post("/api/v2/finance/transactions", json={
            "entry_type": "income", "category": "Зарплата", "amount": 100000,
            "is_salary_contribution": True,
            "occurred_on": (date.today() - timedelta(days=10)).isoformat(),
        }, headers=self.headers())
        personal = self.client.post("/api/v2/finance/transactions", json={
            "entry_type": "expense", "category": "Личное", "amount": 2500,
            "is_personal": True,
            "occurred_on": (date.today() - timedelta(days=10)).isoformat(),
        }, headers=self.headers())
        self.assertEqual(shared.status_code, 201)
        self.assertEqual(personal.status_code, 201)
        invalid_patch = self.client.patch(
            f"/api/v2/finance/transactions/{shared.json()['id']}",
            json={"entry_type": "expense"}, headers=self.headers(),
        )
        self.assertEqual(invalid_patch.status_code, 422, invalid_patch.text)
        spouse = TestClient(self.app)
        try:
            spouse_csrf = self.login(spouse, "spouse")
            summary = spouse.get("/api/v2/finance/summary").json()
            self.assertEqual(summary["income"], 100000)
            self.assertEqual(summary["personal_expense"], 0)
            self.assertNotIn(personal.json()["id"], {item["id"] for item in summary["transactions"]})
            self.assertIn(shared.json()["id"], {item["id"] for item in summary["transactions"]})
        finally:
            spouse.close()

    def test_transaction_author_snapshot_and_archived_state_are_preserved_but_hidden_from_active_summary(self):
        created = self.client.post("/api/v2/finance/transactions", json={
            "entry_type": "expense", "category": "Архив", "amount": 99.90,
        }, headers=self.headers())
        self.assertEqual(created.status_code, 201, created.text)
        self.assertEqual(created.json()["author_name"], "Основной")
        self.assertFalse(created.json()["is_archived"])
        with Session(self.engine) as db:
            transaction = db.get(FinanceTransaction, created.json()["id"])
            transaction.is_archived = True
            transaction.author_name = "Историческое имя"
            db.commit()
        summary = self.client.get("/api/v2/finance/summary")
        self.assertEqual(summary.status_code, 200, summary.text)
        self.assertNotIn(created.json()["id"], {item["id"] for item in summary.json()["transactions"]})
        with Session(self.engine) as db:
            stored = db.get(FinanceTransaction, created.json()["id"])
            self.assertTrue(stored.is_archived)
            self.assertEqual(stored.author_name, "Историческое имя")

    def test_default_transaction_timestamp_uses_family_local_date(self):
        class FixedDateTime(datetime):
            @classmethod
            def now(cls, tz=None):
                value = cls(2026, 1, 1, 1, 15)
                return value.replace(tzinfo=tz) if tz else value

        with Session(self.engine) as db:
            user = db.get(User, 1)
            payload = FinanceTransactionCreate(
                entry_type="expense", category="Продукты", amount=10,
            )
            with patch.object(finance_service, "datetime", FixedDateTime):
                item = finance_service.create_transaction(db, user, payload)
            self.assertEqual(item.occurred_at, datetime(2026, 1, 1, 1, 15))

    def test_transaction_date_can_be_backdated_inside_open_cycle_only(self):
        period = self.client.get("/api/v2/finance/cycle").json()["period"]
        start = date.fromisoformat(period["start_date"])
        backdated = self.client.post("/api/v2/finance/transactions", json={
            "entry_type": "expense", "category": "Продукты", "amount": 123.45,
            "occurred_on": start.isoformat(),
        }, headers=self.headers())
        self.assertEqual(backdated.status_code, 201, backdated.text)
        self.assertTrue(backdated.json()["occurred_at"].startswith(start.isoformat()))

        future = datetime.now(ZoneInfo("Europe/Moscow")).date() + timedelta(days=1)
        rejected_future = self.client.post("/api/v2/finance/transactions", json={
            "entry_type": "expense", "category": "Будущее", "amount": 1,
            "occurred_on": future.isoformat(),
        }, headers=self.headers())
        self.assertEqual(rejected_future.status_code, 409)

        outside_cycle = start - timedelta(days=1)
        rejected_old = self.client.post("/api/v2/finance/transactions", json={
            "entry_type": "expense", "category": "Старый период", "amount": 1,
            "occurred_on": outside_cycle.isoformat(),
        }, headers=self.headers())
        self.assertEqual(rejected_old.status_code, 409)

    def test_only_family_admin_can_close_or_reopen_period(self):
        spouse = TestClient(self.app)
        try:
            csrf = self.login(spouse, "spouse")
            headers = {"x-csrf-token": csrf}
            closed = spouse.post("/api/v2/finance/period/close", headers=headers)
            self.assertEqual(closed.status_code, 403)
            opened = spouse.post("/api/v2/finance/period/reopen", headers=headers)
            self.assertEqual(opened.status_code, 403)
        finally:
            spouse.close()

    def test_close_snapshot_counts_shared_transactions_and_excludes_personal(self):
        for payload in [
            {"entry_type": "income", "category": "Зарплата", "amount": 100000},
            {"entry_type": "expense", "category": "Продукты", "amount": 12000},
            {"entry_type": "expense", "category": "Личное", "amount": 3500, "is_personal": True},
        ]:
            payload["occurred_on"] = (date.today() - timedelta(days=10)).isoformat()
            response = self.client.post(
                "/api/v2/finance/transactions", json=payload, headers=self.headers()
            )
            self.assertEqual(response.status_code, 201, response.text)

        closed = self.client.post("/api/v2/finance/period/close", headers=self.headers())
        self.assertEqual(closed.status_code, 200, closed.text)
        snapshot = closed.json()["close_snapshot"]
        self.assertEqual(snapshot["income"], 100000)
        self.assertEqual(snapshot["expense"], 12000)
        self.assertEqual(snapshot["balance"], 88000)
        self.assertEqual(snapshot["transaction_count"], 2)
        self.assertEqual(snapshot["category_totals"]["Зарплата"]["income"], 100000)
        self.assertEqual(snapshot["category_totals"]["Продукты"]["expense"], 12000)
        self.assertNotIn("Личное", snapshot["category_totals"])
        self.assertEqual(snapshot["income_by_member"][0]["display_name"], "Основной")
        self.assertEqual(snapshot["income_by_member"][0]["amount"], 100000)

    def test_period_close_blocks_entries_until_reopened(self):
        closed = self.client.post("/api/v2/finance/period/close", headers=self.headers())
        self.assertEqual(closed.status_code, 200)
        self.assertEqual(closed.json()["status"], "closed")
        snapshot = closed.json()["close_snapshot"]
        self.assertIsNotNone(snapshot)
        self.assertEqual(snapshot["income"], 0)
        self.assertEqual(snapshot["expense"], 0)
        self.assertEqual(snapshot["transaction_count"], 0)
        blocked = self.client.post("/api/v2/finance/transactions", json={
            "entry_type": "expense", "category": "Продукты", "amount": 100,
        }, headers=self.headers())
        self.assertEqual(blocked.status_code, 409)
        reopened = self.client.post("/api/v2/finance/period/reopen", headers=self.headers())
        self.assertEqual(reopened.status_code, 200)
        accepted = self.client.post("/api/v2/finance/transactions", json={
            "entry_type": "expense", "category": "Продукты", "amount": 100,
        }, headers=self.headers())
        self.assertEqual(accepted.status_code, 201)

    def test_reopen_only_targets_current_period_and_preserves_close_audit(self):
        closed = self.client.post("/api/v2/finance/period/close", headers=self.headers())
        self.assertEqual(closed.status_code, 200)
        closed_data = closed.json()
        self.assertIsNotNone(closed_data["closed_at"])

        reopened = self.client.post("/api/v2/finance/period/reopen", headers=self.headers())
        self.assertEqual(reopened.status_code, 200)
        reopened_data = reopened.json()
        self.assertEqual(reopened_data["id"], closed_data["id"])
        self.assertEqual(reopened_data["status"], "open")
        self.assertEqual(reopened_data["closed_at"], closed_data["closed_at"])
        self.assertIsNotNone(reopened_data["reopened_at"])

        # A closed historical cycle must not be selected while the current cycle
        # is open. This used to reopen the most recent closed row indiscriminately.
        from datetime import date, timedelta
        from app.v2.modules.finance.models import FinancePeriod
        current = date.fromisoformat(reopened_data["start_date"])
        historical_end = current - timedelta(days=1)
        historical_start = historical_end - timedelta(days=29)
        with Session(self.engine) as db:
            historical = FinancePeriod(
                family_id=self.family_id,
                start_date=historical_start,
                end_date=historical_end,
                status="closed",
            )
            db.add(historical)
            db.commit()
            historical_id = historical.id

        no_current_close = self.client.post(
            "/api/v2/finance/period/reopen", headers=self.headers()
        )
        self.assertEqual(no_current_close.status_code, 404)
        with Session(self.engine) as db:
            historical = db.get(FinancePeriod, historical_id)
            self.assertEqual(historical.status, "closed")

    def test_private_accounts_and_mandatory_payments_are_hidden_from_spouse(self):
        account = self.client.post("/api/v2/finance/accounts", json={
            "name": "Личный резерв", "target_amount": 20000, "is_shared": False,
        }, headers=self.headers())
        payment = self.client.post("/api/v2/finance/mandatory", json={
            "title": "Личный платеж", "expected_amount": 900, "due_day": 12,
            "category": "Личное", "is_shared": False,
        }, headers=self.headers())
        self.assertEqual(account.status_code, 201)
        self.assertEqual(payment.status_code, 201)

        spouse = TestClient(self.app)
        try:
            spouse_csrf = self.login(spouse, "spouse")
            account_list = spouse.get("/api/v2/finance/accounts").json()["items"]
            mandatory_list = spouse.get("/api/v2/finance/mandatory").json()["items"]
            self.assertNotIn(account.json()["id"], {item["id"] for item in account_list})
            self.assertNotIn(payment.json()["id"], {item["id"] for item in mandatory_list})
            adjust = spouse.post(
                f"/api/v2/finance/accounts/{account.json()['id']}/adjust",
                json={"action": "add", "amount": 100}, headers={"x-csrf-token": spouse_csrf},
            )
            pay = spouse.post(
                f"/api/v2/finance/mandatory/{payment.json()['id']}/pay",
                headers={"x-csrf-token": spouse_csrf},
            )
            self.assertEqual(adjust.status_code, 404)
            self.assertEqual(pay.status_code, 404)
        finally:
            spouse.close()

    def test_transfer_between_accounts_updates_both_balances_and_linked_history(self):
        source = self.client.post("/api/v2/finance/accounts", json={
            "name": "Основной счёт", "is_shared": True,
        }, headers=self.headers())
        destination = self.client.post("/api/v2/finance/accounts", json={
            "name": "Резерв", "is_shared": True,
        }, headers=self.headers())
        self.assertEqual(source.status_code, 201)
        self.assertEqual(destination.status_code, 201)
        self.client.post(
            f"/api/v2/finance/accounts/{source.json()['id']}/adjust",
            json={"action": "add", "amount": 1000}, headers=self.headers(),
        )

        summary_before_transfer = self.client.get("/api/v2/finance/summary").json()
        response = self.client.post("/api/v2/finance/accounts/transfer", json={
            "source_account_id": source.json()["id"],
            "destination_account_id": destination.json()["id"],
            "amount": 250.50,
            "comment": "Распределение в резерв",
        }, headers=self.headers())
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(response.json()["source_balance"], 749.5)
        self.assertEqual(response.json()["destination_balance"], 250.5)

        source_history = self.client.get(
            f"/api/v2/finance/accounts/{source.json()['id']}/history"
        ).json()["items"]
        destination_history = self.client.get(
            f"/api/v2/finance/accounts/{destination.json()['id']}/history"
        ).json()["items"]
        debit, credit = source_history[0], destination_history[0]
        self.assertEqual(debit["action"], "subtract")
        self.assertEqual(credit["action"], "add")
        self.assertEqual(debit["transfer_id"], credit["transfer_id"])
        self.assertEqual(debit["transfer_id"], response.json()["id"])
        self.assertEqual(debit["amount"], 250.5)
        self.assertEqual(credit["amount"], 250.5)
        summary_after_transfer = self.client.get("/api/v2/finance/summary").json()
        self.assertEqual(summary_after_transfer["income"], summary_before_transfer["income"])
        self.assertEqual(summary_after_transfer["expense"], summary_before_transfer["expense"])
        with Session(self.engine) as db:
            transfer_rows = db.query(FinanceAccountTransfer).filter(
                FinanceAccountTransfer.id == response.json()["id"]
            ).count()
            ledger_rows = db.query(FinanceAccountEntry).filter(
                FinanceAccountEntry.transfer_id == response.json()["id"]
            ).count()
            self.assertEqual(transfer_rows, 1)
            self.assertEqual(ledger_rows, 2)

    def test_transfer_rejects_insufficient_funds_and_inaccessible_accounts(self):
        source = self.client.post("/api/v2/finance/accounts", json={
            "name": "Личный", "is_shared": False,
        }, headers=self.headers())
        destination = self.client.post("/api/v2/finance/accounts", json={
            "name": "Общий", "is_shared": True,
        }, headers=self.headers())
        denied = self.client.post("/api/v2/finance/accounts/transfer", json={
            "source_account_id": source.json()["id"],
            "destination_account_id": destination.json()["id"],
            "amount": 1,
        }, headers=self.headers())
        self.assertEqual(denied.status_code, 409)
        self.assertEqual(self.client.get("/api/v2/finance/accounts").json()["items"][0]["balance"], 0)

        spouse = TestClient(self.app)
        try:
            csrf = self.login(spouse, "spouse")
            private_destination = spouse.post("/api/v2/finance/accounts", json={
                "name": "Личный счёт супруги", "is_shared": False,
            }, headers={"x-csrf-token": csrf})
            self.assertEqual(private_destination.status_code, 201)
            forbidden = spouse.post("/api/v2/finance/accounts/transfer", json={
                "source_account_id": source.json()["id"],
                "destination_account_id": private_destination.json()["id"],
                "amount": 1,
            }, headers={"x-csrf-token": csrf})
            self.assertEqual(forbidden.status_code, 404)
        finally:
            spouse.close()

    def test_transfer_commit_failure_rolls_back_both_balances_and_audit_rows(self):
        source = self.client.post("/api/v2/finance/accounts", json={
            "name": "Источник", "is_shared": True,
        }, headers=self.headers()).json()
        destination = self.client.post("/api/v2/finance/accounts", json={
            "name": "Назначение", "is_shared": True,
        }, headers=self.headers()).json()
        funded = self.client.post(
            f"/api/v2/finance/accounts/{source['id']}/adjust",
            json={"action": "add", "amount": 500}, headers=self.headers(),
        )
        self.assertEqual(funded.status_code, 200)

        with Session(self.engine) as db:
            user = db.get(User, 1)
            payload = FinanceAccountTransferCreate(
                source_account_id=source["id"],
                destination_account_id=destination["id"],
                amount=125,
                comment="Проверка отката",
            )
            with patch.object(db, "commit", side_effect=RuntimeError("simulated commit failure")):
                with self.assertRaisesRegex(RuntimeError, "simulated commit failure"):
                    finance_service.transfer_between_accounts(db, user, payload)

            balances = {
                item.id: item.balance
                for item in db.query(FinanceAccount).filter(
                    FinanceAccount.id.in_([source["id"], destination["id"]])
                ).all()
            }
            self.assertEqual(balances[source["id"]], 500)
            self.assertEqual(balances[destination["id"]], 0)
            self.assertEqual(db.query(FinanceAccountTransfer).count(), 0)
            self.assertEqual(
                db.query(FinanceAccountEntry).filter(
                    FinanceAccountEntry.transfer_id.is_not(None)
                ).count(),
                0,
            )

    def test_transfer_validation_rejects_same_account_and_fractional_kopecks(self):
        account = self.client.post("/api/v2/finance/accounts", json={
            "name": "Один счёт",
        }, headers=self.headers()).json()
        for amount in (1.001, 0):
            response = self.client.post("/api/v2/finance/accounts/transfer", json={
                "source_account_id": account["id"],
                "destination_account_id": account["id"] + 1,
                "amount": amount,
            }, headers=self.headers())
            self.assertEqual(response.status_code, 422)
        same = self.client.post("/api/v2/finance/accounts/transfer", json={
            "source_account_id": account["id"],
            "destination_account_id": account["id"],
            "amount": 1,
        }, headers=self.headers())
        self.assertEqual(same.status_code, 422)

    def test_finance_api_rejects_sub_kopeck_and_overprecision_amounts(self):
        for amount in (0.001, 12.345):
            response = self.client.post(
                "/api/v2/finance/transactions",
                json={"entry_type": "expense", "category": "Тест", "amount": amount},
                headers=self.headers(),
            )
            self.assertEqual(response.status_code, 422, response.text)

        account = self.client.post(
            "/api/v2/finance/accounts",
            json={"name": "Копилка", "target_amount": 100.001},
            headers=self.headers(),
        )
        self.assertEqual(account.status_code, 422, account.text)

        mandatory = self.client.post(
            "/api/v2/finance/mandatory",
            json={"title": "Платёж", "expected_amount": 0.009},
            headers=self.headers(),
        )
        self.assertEqual(mandatory.status_code, 422, mandatory.text)

        created = self.client.post(
            "/api/v2/finance/accounts",
            json={"name": "Копилка", "target_amount": 100.25},
            headers=self.headers(),
        )
        self.assertEqual(created.status_code, 201, created.text)
        adjustment = self.client.post(
            f"/api/v2/finance/accounts/{created.json()['id']}/adjust",
            json={"action": "add", "amount": 0.001},
            headers=self.headers(),
        )
        self.assertEqual(adjustment.status_code, 422, adjustment.text)

    def test_finance_account_allow_list_controls_visibility_and_adjustment(self):
        with Session(self.engine) as db:
            accounts = [
                FinanceAccount(family_id=self.family_id, owner_id=1, name="Owner only", is_shared=False, allowed_users=""),
                FinanceAccount(family_id=self.family_id, owner_id=1, name="Allowed spouse", is_shared=False, allowed_users="2"),
                FinanceAccount(family_id=self.family_id, owner_id=1, name="Shared", is_shared=True, allowed_users=""),
                FinanceAccount(family_id=self.family_id, owner_id=1, name="Allow-list overrides shared", is_shared=True, allowed_users="3"),
            ]
            db.add_all(accounts)
            db.commit()
            private_id = accounts[0].id
            allowed_id = accounts[1].id
            second_allowed_id = accounts[2].id

        spouse = TestClient(self.app)
        try:
            csrf = self.login(spouse, "spouse")
            visible = spouse.get("/api/v2/finance/accounts").json()["items"]
            visible_names = {item["name"] for item in visible}
            self.assertIn("Allowed spouse", visible_names)
            self.assertIn("Shared", visible_names)
            self.assertNotIn("Owner only", visible_names)
            self.assertNotIn("Allow-list overrides shared", visible_names)

            denied = spouse.post(
                f"/api/v2/finance/accounts/{private_id}/adjust",
                json={"action": "add", "amount": 10},
                headers={"x-csrf-token": csrf},
            )
            self.assertEqual(denied.status_code, 404)
            allowed = spouse.post(
                f"/api/v2/finance/accounts/{allowed_id}/adjust",
                json={"action": "add", "amount": 10},
                headers={"x-csrf-token": csrf},
            )
            self.assertEqual(allowed.status_code, 200, allowed.text)
            self.assertEqual(allowed.json()["balance"], 10)
            history = spouse.get(f"/api/v2/finance/accounts/{allowed_id}/history")
            self.assertEqual(history.status_code, 200, history.text)
            self.assertEqual(len(history.json()["items"]), 1)

            second = spouse.post(
                "/api/v2/finance/accounts/transfer",
                json={"source_account_id": allowed_id, "destination_account_id": second_allowed_id,
                      "amount": 5, "comment": "Проверка allow-list"},
                headers={"x-csrf-token": csrf},
            )
            self.assertEqual(second.status_code, 200, second.text)
            self.assertEqual(second.json()["source_balance"], 5)
            self.assertEqual(second.json()["destination_balance"], 5)
        finally:
            spouse.close()

    def test_accounts_and_mandatory_payments_are_family_scoped(self):
        account = self.client.post("/api/v2/finance/accounts", json={
            "name": "Подушка", "target_amount": 50000, "is_shared": False,
        }, headers=self.headers())
        self.assertEqual(account.status_code, 201)
        adjust = self.client.post(f"/api/v2/finance/accounts/{account.json()['id']}/adjust",
                                  json={"action": "add", "amount": 1200}, headers=self.headers())
        self.assertEqual(adjust.status_code, 200)
        self.assertEqual(adjust.json()["balance"], 1200)
        history = self.client.get(f"/api/v2/finance/accounts/{account.json()['id']}/history")
        self.assertEqual(history.status_code, 200)
        self.assertEqual(len(history.json()["items"]), 1)
        self.assertEqual(history.json()["items"][0]["comment"], "")
        added_again = self.client.post(
            f"/api/v2/finance/accounts/{account.json()['id']}/adjust",
            json={"action": "add", "amount": 300}, headers=self.headers(),
        )
        self.assertEqual(added_again.status_code, 200)
        self.assertEqual(added_again.json()["balance"], 1500)
        history_after_add = self.client.get(
            f"/api/v2/finance/accounts/{account.json()['id']}/history"
        ).json()["items"]
        self.assertEqual([item["balance_after"] for item in history_after_add], [1500, 1200])

        denied = self.client.post(f"/api/v2/finance/accounts/{account.json()['id']}/adjust",
                                  json={"action": "subtract", "amount": 1501}, headers=self.headers())
        self.assertEqual(denied.status_code, 409)

        mandatory = self.client.post("/api/v2/finance/mandatory", json={
            "title": "Ипотека", "expected_amount": 40000, "is_shared": True,
        }, headers=self.headers())
        self.assertEqual(mandatory.status_code, 201)
        items = self.client.get("/api/v2/finance/mandatory").json()["items"]
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0]["due_day"], 1)
        paid = self.client.post(f"/api/v2/finance/mandatory/{mandatory.json()['id']}/pay",
                                headers=self.headers())
        self.assertEqual(paid.status_code, 200)
        self.assertEqual(paid.json()["mandatory_payment_id"], mandatory.json()["id"])
        duplicate = self.client.post(f"/api/v2/finance/mandatory/{mandatory.json()['id']}/pay",
                                     headers=self.headers())
        self.assertEqual(duplicate.status_code, 409)
        runs = self.client.get("/api/v2/finance/mandatory/runs").json()["items"]
        self.assertEqual(len(runs), 1)
        summary = self.client.get("/api/v2/finance/summary").json()
        self.assertEqual(summary["expense"], 40000)

        outsider = TestClient(self.app)
        try:
            self.login(outsider, "outsider")
            self.assertEqual(outsider.get("/api/v2/finance/accounts").json()["items"], [])
            self.assertEqual(outsider.get("/api/v2/finance/mandatory").json()["items"], [])
        finally:
            outsider.close()



    def test_breakdown_separates_shared_and_personal_transactions(self):
        headers = self.headers()
        shared = self.client.post("/api/v2/finance/transactions", json={
            "entry_type": "expense", "category": "Продукты", "amount": 1250,
            "comment": "Общий расход",
        }, headers=headers)
        personal = self.client.post("/api/v2/finance/transactions", json={
            "entry_type": "expense", "category": "Кофе", "amount": 180,
            "comment": "Личный расход", "is_personal": True,
        }, headers=headers)
        self.assertEqual(shared.status_code, 201, shared.text)
        self.assertEqual(personal.status_code, 201, personal.text)
        report = self.client.get("/api/v2/finance/breakdown")
        self.assertEqual(report.status_code, 200, report.text)
        data = report.json()
        self.assertEqual(data["shared"]["expense"], 1250)
        self.assertEqual(data["personal"]["expense"], 180)
        self.assertEqual(data["shared"]["by_category"]["Продукты"]["expense"], 1250)
        self.assertEqual(data["shared"]["by_category"]["Продукты"]["expense_share_percent"], 100.0)
        self.assertEqual(data["personal"]["by_category"]["Кофе"]["expense_share_percent"], 100.0)
        self.assertEqual(data["personal"]["by_category"]["Кофе"]["expense"], 180)

    def test_breakdown_compares_selected_period_with_previous_equal_length_window(self):
        current_start, current_end = date(2026, 12, 1), date(2026, 12, 31)
        previous_start, previous_end = date(2026, 11, 1), date(2026, 11, 30)
        with Session(self.engine) as db:
            previous_period = FinancePeriod(family_id=self.family_id, start_date=previous_start,
                                            end_date=previous_end, status="closed")
            current_period = FinancePeriod(family_id=self.family_id, start_date=current_start,
                                           end_date=current_end, status="open")
            db.add_all([previous_period, current_period])
            db.flush()
            db.add_all([
                FinanceTransaction(family_id=self.family_id, period_id=previous_period.id,
                    user_id=1, entry_type="expense", category="Продукты", amount=900,
                    comment="Предыдущий период", is_personal=False,
                    occurred_at=datetime.combine(previous_start, datetime.min.time())),
                FinanceTransaction(family_id=self.family_id, period_id=current_period.id,
                    user_id=1, entry_type="expense", category="Продукты", amount=1200,
                    comment="Текущий период", is_personal=False,
                    occurred_at=datetime.combine(current_start, datetime.min.time())),
                FinanceTransaction(family_id=None, workspace_owner_id=1, period_id=previous_period.id,
                    user_id=1, entry_type="expense", category="Личное пространство", amount=777,
                    comment="Не должно попадать в семейное сравнение", is_shared=True,
                    is_personal=True, occurred_at=datetime.combine(previous_start, datetime.min.time())),
            ])
            db.commit()
            user = db.query(User).filter(User.id == 1).one()
            report = finance_service.period_breakdown(db, user, current_period.id)
        comparison = report["comparison"]
        self.assertEqual(comparison["shared"]["expense"], 900)
        self.assertEqual(comparison["personal"]["expense"], 0)
        self.assertEqual(comparison["previous_start"], previous_start.isoformat())
        self.assertEqual(report["shared"]["expense"], 1200)

    def test_spending_forecast_subtracts_unpaid_bills_and_excludes_personal_spending(self):
        for payload in (
            {"entry_type": "income", "category": "Зарплата", "amount": 50000},
            {"entry_type": "expense", "category": "Продукты", "amount": 10000},
            {"entry_type": "expense", "category": "Личное", "amount": 3000, "is_personal": True},
        ):
            payload["occurred_on"] = (date.today() - timedelta(days=10)).isoformat()
            response = self.client.post("/api/v2/finance/transactions", json=payload, headers=self.headers())
            self.assertEqual(response.status_code, 201, response.text)
        bill = self.client.post("/api/v2/finance/mandatory", json={
            "title": "Интернет", "expected_amount": 2000, "due_day": 28,
        }, headers=self.headers())
        self.assertEqual(bill.status_code, 201, bill.text)
        response = self.client.get("/api/v2/finance/forecast")
        self.assertEqual(response.status_code, 200, response.text)
        data = response.json()
        self.assertEqual(data["recorded_balance"], 40000)
        self.assertEqual(data["mandatory_remaining"], 2000)
        self.assertEqual(data["available_after_mandatory"], 38000)
        self.assertGreaterEqual(data["days_remaining"], 1)
        self.assertAlmostEqual(data["daily_spending_limit"], 38000 / data["days_remaining"], places=2)
        self.assertEqual(data["shared_expense"], 10000)
        self.assertGreaterEqual(data["elapsed_days"], 1)
        self.assertAlmostEqual(data["average_daily_expense"], 10000 / data["elapsed_days"], places=2)
        self.assertAlmostEqual(
            data["projected_period_end_balance"],
            38000 - data["average_daily_expense"] * data["days_remaining"],
            places=2,
        )
        self.assertEqual(
            data["projected_is_shortfall"],
            data["projected_period_end_balance"] < 0,
        )

    def test_mandatory_overview_reports_paid_and_overdue_items(self):
        # This regression is about overdue status; pin the cycle to its historical day-9 boundary.
        with Session(self.engine) as db:
            db.add(FinanceCycleSettings(
                family_id=self.family_id, workspace_owner_id=None,
                close_day=9, cycle_mode="salary_overlap",
            ))
            db.commit()
        paid = self.client.post("/api/v2/finance/mandatory", json={
            "title": "Интернет", "expected_amount": 900, "due_day": 1,
        }, headers=self.headers())
        overdue = self.client.post("/api/v2/finance/mandatory", json={
            "title": "Страховка", "expected_amount": 2500, "due_day": 10,
        }, headers=self.headers())
        self.assertEqual(paid.status_code, 201)
        self.assertEqual(overdue.status_code, 201)
        self.client.post(
            f"/api/v2/finance/mandatory/{paid.json()['id']}/pay",
            headers=self.headers(),
        )
        overview = self.client.get("/api/v2/finance/mandatory/overview")
        self.assertEqual(overview.status_code, 200, overview.text)
        data = overview.json()
        by_id = {item["id"]: item for item in data["items"]}
        self.assertEqual(by_id[paid.json()["id"]]["status"], "paid")
        self.assertEqual(by_id[overdue.json()["id"]]["status"], "overdue")
        self.assertLess(by_id[overdue.json()["id"]]["days_until_due"], 0)
        self.assertEqual(data["paid_total"], 900)
        self.assertEqual(data["remaining_total"], 2500)
        self.assertEqual(data["overdue_count"], 1)


    def test_transaction_can_be_edited_within_its_open_period_and_respects_ownership(self):
        created = self.client.post("/api/v2/finance/transactions", json={
            "entry_type": "expense", "category": "Продукты", "amount": 1200,
            "comment": "Первичная запись",
        }, headers=self.headers())
        self.assertEqual(created.status_code, 201, created.text)
        transaction_id = created.json()["id"]
        updated = self.client.patch(f"/api/v2/finance/transactions/{transaction_id}", json={
            "amount": 1450.75, "category": "Питание", "comment": "Исправлено",
        }, headers=self.headers())
        self.assertEqual(updated.status_code, 200, updated.text)
        self.assertEqual(updated.json()["amount"], 1450.75)
        self.assertEqual(updated.json()["category"], "Питание")
        spouse = TestClient(self.app)
        try:
            csrf = self.login(spouse, "spouse")
            denied = spouse.patch(f"/api/v2/finance/transactions/{transaction_id}",
                                  json={"amount": 1}, headers={"x-csrf-token": csrf})
            self.assertEqual(denied.status_code, 404)
        finally:
            spouse.close()
        invalid = self.client.patch(f"/api/v2/finance/transactions/{transaction_id}",
                                    json={"amount": 1.234}, headers=self.headers())
        self.assertEqual(invalid.status_code, 422)
        saved = self.client.get("/api/v2/finance/summary").json()["transactions"]
        self.assertEqual(next(row for row in saved if row["id"] == transaction_id)["amount"], 1450.75)


    def test_monthly_trend_aggregates_visible_family_transactions_and_hides_private_entries(self):
        today = date.today()
        with Session(self.engine) as db:
            period = finance_service.get_or_create_current_period(db, self.family_id, today)
            db.add_all([
                FinanceTransaction(family_id=self.family_id, period_id=period.id, user_id=1,
                    entry_type="income", category="Зарплата", amount=100000,
                    comment="", is_personal=False, is_salary_contribution=False,
                    occurred_at=datetime.combine(today, datetime.min.time())),
                FinanceTransaction(family_id=self.family_id, period_id=period.id, user_id=1,
                    entry_type="expense", category="Продукты", amount=12500,
                    comment="", is_personal=False, is_salary_contribution=False,
                    occurred_at=datetime.combine(today, datetime.min.time())),
                FinanceTransaction(family_id=self.family_id, period_id=period.id, user_id=2,
                    entry_type="expense", category="Личное", amount=7000,
                    comment="", is_personal=True, is_salary_contribution=False,
                    occurred_at=datetime.combine(today, datetime.min.time())),
            ])
            db.commit()
        response = self.client.get("/api/v2/finance/trend?months=6")
        self.assertEqual(response.status_code, 200, response.text)
        data = response.json()
        self.assertEqual(len(data["months"]), 6)
        current = data["months"][-1]
        self.assertEqual(current["income"], 100000.0)
        self.assertEqual(current["expense"], 12500.0)
        self.assertEqual(current["balance"], 87500.0)
        self.assertEqual(data["category_expenses"], [{"category": "Продукты", "amount": 12500.0}])
        self.assertEqual(self.client.get("/api/v2/finance/trend?months=48").status_code, 422)


    def test_account_adjustments_reconcile_with_ledger_without_changing_budget_totals(self):
        account = self.client.post(
            "/api/v2/finance/accounts",
            json={"name": "Резерв", "is_shared": True},
            headers=self.headers(),
        )
        self.assertEqual(account.status_code, 201, account.text)
        account_id = account.json()["id"]
        before = self.client.get("/api/v2/finance/summary").json()

        added = self.client.post(
            f"/api/v2/finance/accounts/{account_id}/adjust",
            json={"action": "add", "amount": 1000, "comment": "Пополнение"},
            headers=self.headers(),
        )
        self.assertEqual(added.status_code, 200, added.text)
        self.assertEqual(added.json()["balance"], 1000)

        spent = self.client.post(
            f"/api/v2/finance/accounts/{account_id}/adjust",
            json={"action": "subtract", "amount": 250.25, "comment": "Списание"},
            headers=self.headers(),
        )
        self.assertEqual(spent.status_code, 200, spent.text)
        self.assertEqual(spent.json()["balance"], 749.75)

        after = self.client.get("/api/v2/finance/summary").json()
        self.assertEqual(after["income"], before["income"])
        self.assertEqual(after["expense"], before["expense"])

        history = self.client.get(
            f"/api/v2/finance/accounts/{account_id}/history"
        )
        self.assertEqual(history.status_code, 200, history.text)
        entries = history.json()["items"]
        self.assertEqual(len(entries), 2)
        self.assertEqual(
            {item["action"]: item["amount"] for item in entries},
            {"add": 1000, "subtract": 250.25},
        )
        self.assertEqual(
            [item["balance_after"] for item in reversed(entries)],
            [1000, 749.75],
        )
        with Session(self.engine) as db:
            budget_transactions = db.query(FinanceTransaction).count()
            self.assertEqual(budget_transactions, 0)


if __name__ == "__main__":
    unittest.main()
