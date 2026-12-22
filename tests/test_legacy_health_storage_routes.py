import unittest
from unittest.mock import Mock

from app.legacy_health_storage_routes import register_legacy_health_storage_routes


class LegacyHealthStorageRouteTests(unittest.TestCase):
    def test_registers_health_medicine_appointments_and_storage_routes(self):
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
        exports = register_legacy_health_storage_routes(
            App(), Database(), Mock(), Mock, Mock, dependency, dependency,
            dependency, Mock, Mock, Mock,
        )
        expected = {
            "/health/treatment/add", "/health/treatment/dose/{tr_id}",
            "/health/treatment/stop/{tr_id}", "/health/med/add",
            "/health/med/to_shop/{med_id}", "/health/med/delete/{med_id}",
            "/health/visit/add", "/health/visit/complete/{visit_id}",
            "/health/checkup/done", "/storage/add", "/storage/delete/{item_id}",
            "/health/med/edit/{med_id}", "/health/visit/edit/{visit_id}",
            "/health/visit/delete/{visit_id}",
        }
        self.assertEqual(set(routes), expected)
        self.assertEqual(set(exports), {
            "add_treatment_course", "give_treatment_dose", "stop_treatment_course",
            "add_medicine_item", "medicine_to_shopping", "delete_medicine_item",
            "add_doctor_visit", "complete_doctor_visit", "complete_checkup",
            "add_storage_item", "delete_storage_item", "edit_medicine_item",
            "edit_doctor_visit", "delete_doctor_visit",
        })
        self.assertIs(exports["add_doctor_visit"], routes["/health/visit/add"])


if __name__ == "__main__":
    unittest.main()
