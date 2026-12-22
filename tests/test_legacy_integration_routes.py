import unittest
from unittest.mock import Mock

from app.legacy_integration_routes import register_legacy_integration_routes


class LegacyIntegrationRouteRegistrationTests(unittest.TestCase):
    def test_registers_cross_module_integration_endpoints(self):
        routes = {}

        class App:
            def post(self, path):
                def register(handler):
                    routes[path] = handler
                    return handler
                return register

            def get(self, path):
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

        exports = register_legacy_integration_routes(
            App(), Database(), Mock(), Mock, Mock, dependency, dependency,
            Mock, Mock, Mock, Mock, Mock, Mock, Mock, Mock,
        )
        expected = {
            "/shopping/import_from_chat/{msg_id}",
            "/chat/forward_list/{msg_id}",
            "/api/push/vapid_public_key",
            "/api/push/subscribe",
            "/status/button/edit/{btn_id}",
        }
        self.assertEqual(set(routes), expected)
        self.assertEqual(set(exports), {
            "import_list_from_chat", "forward_list_to_spouse",
            "get_vapid_public", "save_push_subscription", "edit_status_button",
        })
        self.assertIs(exports["forward_list_to_spouse"], routes["/chat/forward_list/{msg_id}"])


if __name__ == "__main__":
    unittest.main()
