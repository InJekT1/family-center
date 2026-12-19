import unittest

from fastapi.testclient import TestClient

from app.v2.core.config import Settings
from app.v2.main import create_app


class V2BootstrapTests(unittest.TestCase):
    def setUp(self):
        self.app = create_app(Settings(environment="test"))
        self.client = TestClient(self.app)

    def test_healthcheck_is_available(self):
        response = self.client.get("/healthz")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "ok", "version": "2.0.0"})

    def test_today_page_renders_dashboard_and_theme_assets(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertIn("Сегодня", response.text)
        self.assertIn("Семейная панель", response.text)
        css = self.client.get("/assets/v2/family-center.css")
        self.assertEqual(css.status_code, 200)
        self.assertIn("--fc-bg", css.text)

    def test_dashboard_contract_has_all_primary_widgets(self):
        response = self.client.get("/api/v2/dashboard/snapshot")
        self.assertEqual(response.status_code, 200)
        payload = response.json()
        for key in (
            "priority_items", "calendar_events", "tasks", "finance",
            "shopping", "meals", "health_reminders",
        ):
            self.assertIn(key, payload)

    def test_factory_does_not_change_legacy_entrypoint(self):
        self.assertEqual(self.app.version, "2.0.0")
        self.assertEqual(self.app.state.settings.environment, "test")


if __name__ == "__main__":
    unittest.main()
