import unittest

from app.v2.core.config import Settings
from app.v2.main import create_app


class V2RouteRegistryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        settings = Settings(
            environment="test",
            database_url="sqlite://",
            session_secret="route-registry-test-secret-at-least-32-bytes",
            cookie_secure=False,
        )
        cls.app = create_app(settings, session_factory=lambda: None)
        paths = cls.app.openapi()["paths"]
        cls.routes = {
            (method.upper(), path)
            for path, operations in paths.items()
            for method in operations
            if method in {"get", "post", "put", "patch", "delete"}
        }

    def test_primary_v2_domain_routes_are_registered(self):
        expected = {
            ("GET", "/api/v2/auth/csrf"),
            ("POST", "/api/v2/auth/login"),
            ("POST", "/api/v2/auth/register"),
            ("GET", "/api/v2/auth/me"),
            ("POST", "/api/v2/auth/logout"),
            ("GET", "/api/v2/profile"),
            ("PATCH", "/api/v2/profile"),
            ("PATCH", "/api/v2/profile/notifications"),
            ("POST", "/api/v2/profile/password"),
            ("GET", "/api/v2/family"),
            ("POST", "/api/v2/family"),
            ("PATCH", "/api/v2/family"),
            ("POST", "/api/v2/family/invite/rotate"),
            ("POST", "/api/v2/family/join"),
            ("GET", "/api/v2/dashboard/snapshot"),
            ("GET", "/api/v2/english/progress"),
            ("PUT", "/api/v2/english/progress"),
            ("GET", "/api/v2/home/items"),
            ("POST", "/api/v2/home/items"),
            ("PATCH", "/api/v2/home/items/{item_id}"),
            ("DELETE", "/api/v2/home/items/{item_id}"),
            ("GET", "/api/v2/health/records"),
            ("POST", "/api/v2/health/records"),
            ("PATCH", "/api/v2/health/records/{record_id}"),
            ("DELETE", "/api/v2/health/records/{record_id}"),
            ("GET", "/api/v2/birthdays"),
            ("POST", "/api/v2/birthdays"),
            ("PATCH", "/api/v2/birthdays/{birthday_id}"),
            ("DELETE", "/api/v2/birthdays/{birthday_id}"),
            ("GET", "/api/v2/tasks"),
            ("POST", "/api/v2/tasks"),
            ("PATCH", "/api/v2/tasks/{task_id}"),
            ("DELETE", "/api/v2/tasks/{task_id}"),
            ("GET", "/api/v2/calendar/events"),
            ("POST", "/api/v2/calendar/events"),
            ("POST", "/api/v2/calendar/events/{event_id}/complete"),
            ("PATCH", "/api/v2/calendar/events/{event_id}"),
            ("DELETE", "/api/v2/calendar/events/{event_id}"),
            ("GET", "/api/v2/shopping/items"),
            ("POST", "/api/v2/shopping/items"),
            ("PATCH", "/api/v2/shopping/items/{item_id}"),
            ("DELETE", "/api/v2/shopping/items/{item_id}"),
            ("GET", "/api/v2/recipes"),
            ("POST", "/api/v2/recipes"),
            ("POST", "/api/v2/recipes/{recipe_id}/add-to-shopping"),
            ("PATCH", "/api/v2/recipes/{recipe_id}"),
            ("DELETE", "/api/v2/recipes/{recipe_id}"),
            ("GET", "/api/v2/meals/week"),
            ("PUT", "/api/v2/meals/week/{day_index}/{meal_type}"),
            ("GET", "/api/v2/meals/dated"),
            ("PUT", "/api/v2/meals/dated/{plan_date}/{meal_type}"),
            ("DELETE", "/api/v2/meals/dated/{plan_date}/{meal_type}"),
            ("GET", "/api/v2/finance/summary"),
            ("GET", "/api/v2/finance/cycle"),
            ("PUT", "/api/v2/finance/cycle"),
            ("POST", "/api/v2/finance/transactions"),
            ("POST", "/api/v2/finance/categories"),
            ("GET", "/api/v2/finance/accounts"),
            ("GET", "/api/v2/finance/mandatory"),
            ("POST", "/api/v2/finance/period/close"),
            ("POST", "/api/v2/finance/period/reopen"),
            ("GET", "/healthz"),
            ("GET", "/api/v2/meta"),
        }
        missing = expected - self.routes
        self.assertEqual(missing, set(), f"Missing V2 routes: {sorted(missing)}")

    def test_legacy_only_endpoints_are_not_accidentally_exposed_by_v2(self):
        legacy_only = {
            ("POST", "/register"),
            ("POST", "/profile/update"),
            ("POST", "/bday/add"),
            ("POST", "/api/chat/send"),
            ("GET", "/api/english/progress"),
            ("POST", "/health/med/add"),
            ("POST", "/car/fuel"),
            ("POST", "/storage/add"),
        }
        exposed = legacy_only & self.routes
        self.assertEqual(exposed, set(), f"Unexpected legacy routes: {sorted(exposed)}")


if __name__ == "__main__":
    unittest.main()
