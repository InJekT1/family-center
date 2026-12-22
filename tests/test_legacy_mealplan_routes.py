import unittest
from unittest.mock import Mock
from app.legacy_mealplan_routes import register_legacy_mealplan_routes

class LegacyMealplanRouteRegistrationTests(unittest.TestCase):
    def test_registers_delete_and_mealplan_endpoints(self):
        routes = {}
        class App:
            def post(self, path):
                def register(handler): routes[path] = handler; return handler
                return register
        class Database:
            @staticmethod
            def get_db(): return None
        def dependency(value=None): return value
        exports = register_legacy_mealplan_routes(App(), Database(), Mock(), Mock, Mock, dependency, dependency, Mock, Mock, Mock)
        expected = {"/recipe/delete/{recipe_id}", "/mealplan/set", "/mealplan/date/set"}
        self.assertEqual(set(routes), expected)
        self.assertEqual(set(exports), {"delete_recipe", "set_mealplan_cell", "set_dated_mealplan"})
        self.assertIs(exports["set_mealplan_cell"], routes["/mealplan/set"])

if __name__ == "__main__": unittest.main()
