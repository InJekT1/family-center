import unittest
from unittest.mock import Mock

from app.legacy_account_routes import register_legacy_account_routes


class LegacyAccountRouteRegistrationTests(unittest.TestCase):
    def test_registers_account_and_profile_endpoints(self):
        routes = {}

        class App:
            def post(self, path):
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

        exports = register_legacy_account_routes(
            App(), Database(), Mock(), Mock, Mock, dependency, dependency,
            Mock, Mock, Mock, Mock, Mock, Mock, Mock, Mock, Mock,
            Mock, Mock, Mock, Mock, Mock, Mock, Mock, Mock, Mock,
        )
        expected = {
            "/register", "/login", "/logout", "/profile/update",
            "/profile/notifications", "/profile/join_family",
        }
        self.assertEqual(set(routes), expected)
        self.assertEqual(set(exports), {
            "register", "login", "logout", "update_profile",
            "update_notifications", "join_family",
        })
        self.assertIs(exports["register"], routes["/register"])


if __name__ == "__main__":
    unittest.main()
