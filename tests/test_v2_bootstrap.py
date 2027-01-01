import unittest
from datetime import date, timedelta

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.v2.core.config import Settings
from app.v2.core.database import Base, build_engine, build_session_factory
from app.v2.core.passwords import hash_password
from app.v2.main import create_app
from app.v2.modules.family.models import Family
from app.v2.modules.identity.models import User


class V2BootstrapTests(unittest.TestCase):
    def setUp(self):
        self.engine = build_engine("sqlite://")
        Base.metadata.create_all(self.engine)
        self.factory = build_session_factory(self.engine)
        with Session(self.engine) as db:
            family = Family(name="Тестовая семья", invite_code="bootstrap-family")
            db.add(family)
            db.flush()
            db.add(User(username="bootstrap-user", display_name="Пользователь",
                        hashed_password=hash_password("bootstrap password"), family_id=family.id))
            db.commit()
        settings = Settings(environment="test", database_url="sqlite://",
                            session_secret="bootstrap-test-secret-with-at-least-32-bytes",
                            cookie_secure=False)
        self.app = create_app(settings, session_factory=self.factory)
        self.client = TestClient(self.app)

    def tearDown(self):
        self.client.close()
        self.engine.dispose()

    def login(self):
        csrf = self.client.get("/api/v2/auth/csrf").json()["csrf_token"]
        return self.client.post("/api/v2/auth/login",
            json={"username": "bootstrap-user", "password": "bootstrap password"},
            headers={"x-csrf-token": csrf})

    def test_healthcheck_is_available(self):
        response = self.client.get("/healthz")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "ok", "version": "2.0.0"})

    def test_readiness_check_confirms_database_connectivity(self):
        response = self.client.get("/readyz")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "ready", "checks": {"database": "ok"}})

    def test_readiness_returns_service_unavailable_when_database_is_down(self):
        broken_app = create_app(
            Settings(environment="test", database_url="sqlite://",
                     session_secret="bootstrap-test-secret-with-at-least-32-bytes"),
            session_factory=lambda: (_ for _ in ()).throw(RuntimeError("database unavailable")),
        )
        with TestClient(broken_app) as broken_client:
            response = broken_client.get("/readyz")
        self.assertEqual(response.status_code, 503)
        self.assertEqual(
            response.json(),
            {"status": "not_ready", "checks": {"database": "unavailable"}},
        )

    def test_today_page_renders_dashboard_and_theme_assets(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertIn("Сегодня", response.text)
        self.assertIn("Войти в Family Center", response.text)
        self.assertIn('id="today-priority-list"', response.text)
        self.assertIn('id="today-priority-task-count"', response.text)
        css = self.client.get("/assets/v2/family-center.css")
        self.assertEqual(css.status_code, 200)
        self.assertIn("--fc-bg", css.text)
        css_paths = (
            "base.css", "today.css", "shopping.css", "family_finance.css", "english.css",
        )
        self.assertTrue(all(f"/assets/v2/css/{path}" in response.text for path in css_paths))
        split_css = []
        for path in css_paths:
            asset = self.client.get(f"/assets/v2/css/{path}")
            self.assertEqual(asset.status_code, 200)
            split_css.append(asset.text)
        styles = "\n".join(split_css)
        self.assertIn("--fc-accent", styles)
        self.assertIn("color-scheme: dark", styles)
        self.assertIn("color-scheme: light", styles)
        self.assertIn('.fc-nav-item[aria-current="page"]', styles)
        self.assertIn("::selection", styles)
        self.assertIn("env(safe-area-inset-bottom)", styles)
        self.assertIn("@media (prefers-reduced-motion: reduce)", styles)
        self.assertIn("#shopping-list .fc-shopping-row", styles)
        self.assertIn(".fc-meal-day", styles)
        self.assertIn("grid-template-columns: minmax(0, 1fr) minmax(0, .72fr) 46px", styles)
        premium = self.client.get("/assets/v2/premium.css")
        self.assertEqual(premium.status_code, 200)
        self.assertIn("@import url", premium.text)

    def test_dashboard_contract_has_all_primary_widgets(self):
        self.assertEqual(self.client.get("/api/v2/dashboard/snapshot").status_code, 401)
        self.assertEqual(self.login().status_code, 200)
        response = self.client.get("/api/v2/dashboard/snapshot")
        self.assertEqual(response.status_code, 200)
        payload = response.json()
        for key in (
            "priority_items", "calendar_events", "tasks", "finance",
            "shopping", "meals", "health_reminders", "family",
        ):
            self.assertIn(key, payload)
        self.assertEqual(payload["family"]["name"], "Тестовая семья")

    def test_dashboard_priorities_use_due_dates_and_include_today_events_and_birthdays(self):
        self.assertEqual(self.login().status_code, 200)
        dashboard_date = self.client.get("/api/v2/dashboard/snapshot").json()["date"]
        today = date.fromisoformat(dashboard_date)
        yesterday = today - timedelta(days=1)
        tomorrow = today + timedelta(days=1)
        csrf_token = self.client.cookies.get("fc_v2_csrf")
        self.assertIsNotNone(csrf_token)
        headers = {"x-csrf-token": csrf_token}
        for title, due_date in (
            ("Просроченная задача", yesterday),
            ("Задача сегодня", today),
            ("Задача завтра", tomorrow),
        ):
            created = self.client.post(
                "/api/v2/tasks",
                json={"title": title, "due_at": due_date.isoformat() + "T09:30:00"},
                headers=headers,
            )
            self.assertEqual(created.status_code, 201, created.text)
        event = self.client.post(
            "/api/v2/calendar/events",
            json={"title": "Событие сегодня", "starts_at": today.isoformat() + "T11:00:00"},
            headers=headers,
        )
        self.assertEqual(event.status_code, 201, event.text)
        birthday = self.client.post(
            "/api/v2/birthdays",
            json={"person_name": "День рождения сегодня",
                  "birth_date": today.replace(year=today.year - 20).isoformat()},
            headers=headers,
        )
        self.assertEqual(birthday.status_code, 201, birthday.text)
        snapshot = self.client.get("/api/v2/dashboard/snapshot")
        self.assertEqual(snapshot.status_code, 200)
        priorities = snapshot.json()["priority_items"]
        titles = [item["title"] for item in priorities]
        self.assertIn("Задача сегодня", titles)
        self.assertIn("Просроченная задача", titles)
        overdue = next(item for item in priorities if item["title"] == "Просроченная задача")
        self.assertEqual(overdue["detail"], "Просрочено")
        self.assertIn("Событие сегодня", titles)
        self.assertIn("День рождения сегодня", titles)
        self.assertNotIn("Задача завтра", titles)
        self.assertEqual(
            next(item for item in priorities if item["title"] == "Задача сегодня")["kind"],
            "task",
        )

    def test_dashboard_finance_snapshot_uses_current_workspace_period_totals(self):
        self.assertEqual(self.login().status_code, 200)
        csrf_token = self.client.cookies.get("fc_v2_csrf")
        headers = {"x-csrf-token": csrf_token}
        initial_finance = self.client.get("/api/v2/dashboard/snapshot").json()["finance"]
        # Salary-overlap income belongs to the current calendar month,
        # not to the shifted expense-cycle start month.
        dashboard_date = date.fromisoformat(self.client.get("/api/v2/dashboard/snapshot").json()["date"])
        income_date = date(dashboard_date.year, dashboard_date.month, 20)
        for entry_type, category, amount, occurred_on in (
            ("income", "Зарплата", 1250.00, income_date),
            ("expense", "Продукты", 320.00, date.today()),
        ):
            created = self.client.post(
                "/api/v2/finance/transactions",
                json={"entry_type": entry_type, "category": category, "amount": amount,
                      "is_shared": True, "occurred_on": occurred_on.isoformat()},
                headers=headers,
            )
            self.assertEqual(created.status_code, 201, created.text)

        snapshot = self.client.get("/api/v2/dashboard/snapshot")
        self.assertEqual(snapshot.status_code, 200, snapshot.text)
        finance = snapshot.json()["finance"]
        self.assertIsNotNone(finance)
        self.assertEqual(finance["income"], 1250.00)
        self.assertEqual(finance["expense"], 320.00)
        self.assertEqual(finance["balance"], 930.00)
        self.assertEqual(finance["personal_income"], 0)
        self.assertEqual(finance["personal_expense"], 0)
        self.assertIsNotNone(finance["period"])
        vehicle_funds = snapshot.json()["vehicle_funds"]
        self.assertEqual(vehicle_funds["general_budget_balance"], 930.00)
        self.assertEqual(
            {item["name"] for item in vehicle_funds["items"]},
            {"Бензин", "ТО и ремонт"},
        )

    def test_factory_does_not_change_legacy_entrypoint(self):
        self.assertEqual(self.app.version, "2.0.0")
        self.assertEqual(self.app.state.settings.environment, "test")


if __name__ == "__main__":
    unittest.main()
