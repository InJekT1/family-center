import unittest
from unittest.mock import Mock

from app.legacy_task_routes import register_legacy_task_routes


class LegacyTaskRouteRegistrationTests(unittest.TestCase):
    def test_registers_task_endpoints_and_exports_handlers(self):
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
        exports = register_legacy_task_routes(
            App(), Database(), Mock(), Mock, Mock, dependency, dependency,
            Mock, Mock, Mock, Mock, Mock,
        )
        expected = {
            "/task/create_smart", "/tasklist/edit/{list_id}",
            "/taskitem/add/{list_id}", "/taskitem/edit/{item_id}",
            "/taskitem/toggle/{item_id}", "/tasks/complete_batch",
        }
        self.assertEqual(set(routes), expected)
        self.assertEqual(len(exports), len(expected))
        self.assertIs(exports["complete_tasks_batch"], routes["/tasks/complete_batch"])


if __name__ == "__main__":
    unittest.main()
