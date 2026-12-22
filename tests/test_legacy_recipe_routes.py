import unittest
from unittest.mock import Mock

from app.legacy_recipe_routes import register_legacy_recipe_routes


class LegacyRecipeRouteRegistrationTests(unittest.TestCase):
    def test_registers_all_recipe_endpoints_and_returns_compatibility_exports(self):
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

        def identity_dependency(value=None):
            return value

        exports = register_legacy_recipe_routes(
            App(), Database(), Mock(), Mock, Mock, identity_dependency,
            identity_dependency, Mock, Mock, Mock,
        )

        self.assertEqual(
            set(routes),
            {"/recipe/add", "/recipe/edit/{recipe_id}", "/recipe/to_cart_selected"},
        )
        self.assertEqual(set(exports), {"add_recipe", "edit_recipe", "recipe_to_cart_selected"})
        self.assertIs(exports["add_recipe"], routes["/recipe/add"])
        self.assertIs(exports["edit_recipe"], routes["/recipe/edit/{recipe_id}"])
        self.assertIs(exports["recipe_to_cart_selected"], routes["/recipe/to_cart_selected"])


if __name__ == "__main__":
    unittest.main()
