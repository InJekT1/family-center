import unittest
from unittest.mock import Mock
from app.legacy_family_controls_routes import register_legacy_family_controls_routes


class LegacyFamilyControlsRouteRegistrationTests(unittest.TestCase):
    def test_registers_family_controls_status_and_fund_endpoints(self):
        routes = {}
        class App:
            def post(self, path):
                def register(handler): routes[path] = handler; return handler
                return register
        class Database:
            @staticmethod
            def get_db(): return None
        def dependency(value=None): return value
        exports = register_legacy_family_controls_routes(
            App(), Database(), Mock(), Mock, Mock, dependency, dependency,
            Mock, Mock, Mock, Mock, Mock, Mock,
        )
        expected = {
            "/settings/modules", "/status/send", "/status/button/add",
            "/status/button/delete/{btn_id}", "/shopping/fund/topup",
            "/shopping/fund/transfer_rem", "/shopping/close_receipt",
        }
        self.assertEqual(set(routes), expected)
        self.assertEqual(set(exports), {
            "update_module_visibility", "send_quick_status", "add_status_button",
            "delete_status_button", "topup_shopping_fund",
            "transfer_shopping_fund_rem", "close_shopping_receipt",
        })
        self.assertIs(exports["close_shopping_receipt"], routes["/shopping/close_receipt"])


if __name__ == "__main__": unittest.main()
