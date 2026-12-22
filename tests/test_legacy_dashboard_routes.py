import unittest
from unittest.mock import Mock

from app.legacy_dashboard_routes import register_legacy_dashboard_routes


class LegacyDashboardRouteRegistrationTests(unittest.TestCase):
    def test_registers_home_route_and_exports_handler(self):
        routes = {}

        class App:
            def get(self, path, **kwargs):
                def register(handler):
                    routes[path] = handler
                    return handler
                return register

        class Database:
            @staticmethod
            def get_db():
                return None

        def dependency(value=None):
            return value

        dependencies = [Mock() for _ in range(22)]
        exports = register_legacy_dashboard_routes(
            App(), Database(), Mock(), Mock, Mock, dependency, Mock,
            *dependencies[0:4], *dependencies[4:]
        )
        self.assertEqual(set(routes), {"/"})
        self.assertEqual(set(exports), {"home"})
        self.assertIs(exports["home"], routes["/"])


if __name__ == "__main__":
    unittest.main()
