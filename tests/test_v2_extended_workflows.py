import unittest
from datetime import date, timedelta

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.v2.core.config import Settings
from app.v2.core.database import Base, build_engine, build_session_factory
from app.v2.core.passwords import hash_password
from app.v2.main import create_app
from app.v2.modules.family.models import Family
from app.v2.modules.finance.models import FinanceCycleSettings
from app.v2.modules.identity.models import User
from app.v2.modules.finance.models import FinanceCycleSettings


class V2ExtendedWorkflowTests(unittest.TestCase):
    def setUp(self):
        self.engine = build_engine("sqlite://")
        Base.metadata.create_all(self.engine)
        self.factory = build_session_factory(self.engine)
        with Session(self.engine) as db:
            family = Family(name="Synthetic family", invite_code="extended-family")
            db.add(family)
            db.flush()
            db.add_all([
                User(username="extended-owner", display_name="Owner", hashed_password=hash_password("owner password long enough"), family_id=family.id, is_admin=True),
                User(username="extended-member", display_name="Member", hashed_password=hash_password("member password long enough"), family_id=family.id),
                User(username="extended-outsider", display_name="Outsider", hashed_password=hash_password("outsider password long enough")),
            ])
            db.commit()
        self.app = create_app(
            Settings(session_secret="extended-test-secret-with-at-least-32-bytes", database_url="sqlite://", cookie_secure=False),
            session_factory=self.factory,
        )
        self.owner = self._login("extended-owner", "owner password long enough")
        self.member = self._login("extended-member", "member password long enough")
        self.outsider = self._login("extended-outsider", "outsider password long enough")

    def _login(self, username, password):
        client = TestClient(self.app)
        csrf = client.get("/api/v2/auth/csrf").json()["csrf_token"]
        response = client.post("/api/v2/auth/login", json={"username": username, "password": password}, headers={"x-csrf-token": csrf})
        self.assertEqual(response.status_code, 200, response.text)
        return client

    def _headers(self, client):
        return {"x-csrf-token": client.cookies.get("fc_v2_csrf")}

    def tearDown(self):
        for client in (self.owner, self.member, self.outsider):
            client.close()
        self.engine.dispose()

    def test_vehicle_optional_fields_and_osago_date_round_trip_on_create_and_update(self):
        payload = {
            "name": "Payload regression car",
            "make_model": "Test model",
            "current_mileage": 42000,
            "oil_interval": 10000,
            "last_oil_mileage": 40000,
            "work_days_per_month": 21,
            "commute_one_way_km": 18.5,
            "weekend_km_per_month": 125.0,
            "oil_warn_km": 750,
            "parts_note": "Проверить ремень и тормоза",
            "osago_expires_on": "2027-05-01",
        }
        created = self.owner.post(
            "/api/v2/vehicles", json=payload, headers=self._headers(self.owner),
        )
        self.assertEqual(created.status_code, 201, created.text)
        vehicle = created.json()
        self.assertEqual(vehicle["osago_expires_on"], "2027-05-01")
        for key in ("work_days_per_month", "commute_one_way_km", "weekend_km_per_month",
                    "oil_warn_km", "parts_note"):
            self.assertEqual(vehicle[key], payload[key])

        updated_payload = {
            **payload,
            "name": "Updated payload regression car",
            "work_days_per_month": 19,
            "commute_one_way_km": 22.25,
            "weekend_km_per_month": 90.0,
            "oil_warn_km": 500,
            "parts_note": "Проверка обновления",
            "osago_expires_on": "2027-08-15",
        }
        updated = self.owner.put(
            f"/api/v2/vehicles/{vehicle['id']}",
            json=updated_payload,
            headers=self._headers(self.owner),
        )
        self.assertEqual(updated.status_code, 200, updated.text)
        self.assertEqual(updated.json()["osago_expires_on"], "2027-08-15")
        self.assertEqual(updated.json()["work_days_per_month"], 19)
        self.assertEqual(updated.json()["commute_one_way_km"], 22.25)
        self.assertEqual(updated.json()["weekend_km_per_month"], 90.0)
        self.assertEqual(updated.json()["oil_warn_km"], 500)
        self.assertEqual(updated.json()["parts_note"], "Проверка обновления")

        log = self.owner.post(
            f"/api/v2/vehicles/{vehicle['id']}/logs",
            json={
                "log_type": "fuel", "title": "Fuel liters round trip",
                "mileage": 42000, "amount": 2500, "liters": 38.5,
                "event_date": date.today().isoformat(),
            },
            headers=self._headers(self.owner),
        )
        self.assertEqual(log.status_code, 201, log.text)
        self.assertEqual(log.json()["liters"], 38.5)

    def test_vehicle_oil_service_forecast_reports_remaining_and_overdue_mileage(self):
        created = self.owner.put("/api/v2/vehicle", json={
            "name": "Forecast car", "make_model": "Model", "current_mileage": 50000,
            "oil_interval": 10000, "last_oil_mileage": 45000,
        }, headers=self._headers(self.owner))
        self.assertEqual(created.status_code, 200, created.text)
        first = self.owner.get("/api/v2/vehicle").json()["vehicle"]
        self.assertEqual(first["oil_due_at"], 55000)
        self.assertEqual(first["oil_remaining_km"], 5000)
        self.assertFalse(first["oil_overdue"])
        self.assertFalse(first["oil_due_soon"])
        second = self.owner.put("/api/v2/vehicles/" + str(first["id"]), json={
            "name": "Forecast car", "make_model": "Model", "current_mileage": 54500,
            "oil_interval": 10000, "last_oil_mileage": 45000,
        }, headers=self._headers(self.owner))
        self.assertEqual(second.json()["oil_remaining_km"], 500)
        self.assertTrue(second.json()["oil_due_soon"])
        third = self.owner.put("/api/v2/vehicles/" + str(first["id"]), json={
            "name": "Forecast car", "make_model": "Model", "current_mileage": 56000,
            "oil_interval": 10000, "last_oil_mileage": 45000,
        }, headers=self._headers(self.owner))
        self.assertEqual(third.json()["oil_remaining_km"], 0)
        self.assertTrue(third.json()["oil_overdue"])

    def test_vehicle_profile_and_service_log_update_mileage(self):
        created = self.owner.put("/api/v2/vehicle", json={
            "name": "Family car", "make_model": "Synthetic model", "current_mileage": 50000,
            "oil_interval": 10000, "last_oil_mileage": 45000, "is_shared": True,
        }, headers=self._headers(self.owner))
        self.assertEqual(created.status_code, 200, created.text)
        log = self.member.post("/api/v2/vehicle/logs", json={
            "log_type": "service", "title": "Scheduled service", "mileage": 51000,
            "amount": 12500.5, "event_date": "2026-12-01",
        }, headers=self._headers(self.member))
        self.assertEqual(log.status_code, 201, log.text)
        snapshot = self.owner.get("/api/v2/vehicle").json()
        self.assertEqual(snapshot["vehicle"]["current_mileage"], 51000)
        self.assertEqual(snapshot["logs"][0]["amount"], 12500.5)
        self.assertEqual(self.outsider.get("/api/v2/vehicle").status_code, 200)
        self.assertIsNone(self.outsider.get("/api/v2/vehicle").json()["vehicle"])

    def test_vehicle_log_spends_and_refunds_the_selected_vehicle_fund(self):
        # Keep the current period aligned to the calendar month. In salary-overlap
        # mode the income transaction is assigned to the following expense period,
        # so this case verifies the income-window query rather than period_id alone.
        with Session(self.engine) as db:
            db.add(FinanceCycleSettings(
                family_id=self.owner.get("/api/v2/auth/me").json().get("family_id"),
                workspace_owner_id=None, close_day=31, cycle_mode="salary_overlap",
            ))
            db.commit()
        income = self.owner.post("/api/v2/finance/transactions", json={
            "entry_type": "income", "category": "Income", "amount": 1000,
            "comment": "Vehicle fund seed", "is_shared": True,
        }, headers=self._headers(self.owner))
        self.assertEqual(income.status_code, 201, income.text)
        funds = self.owner.get("/api/v2/vehicles/funds")
        self.assertEqual(funds.status_code, 200, funds.text)
        fuel = next(item for item in funds.json()["items"] if item["name"] == "Бензин")
        topup = self.owner.post("/api/v2/vehicles/funds/topup", json={
            "fund_name": "Бензин", "amount": 100,
        }, headers=self._headers(self.owner))
        self.assertEqual(topup.status_code, 200, topup.text)

        vehicle = self.owner.post("/api/v2/vehicles", json={
            "name": "Fund car", "current_mileage": 10000, "last_oil_mileage": 9000,
            "oil_interval": 10000, "is_shared": True,
        }, headers=self._headers(self.owner))
        self.assertEqual(vehicle.status_code, 201, vehicle.text)
        vehicle_id = vehicle.json()["id"]
        log = self.member.post(f"/api/v2/vehicles/{vehicle_id}/logs", json={
            "log_type": "fuel", "title": "Fuel receipt", "mileage": 10000,
            "amount": 50, "event_date": date.today().isoformat(),
            "add_to_budget": True, "fund_source": "fuel",
        }, headers=self._headers(self.member))
        self.assertEqual(log.status_code, 201, log.text)
        self.assertEqual(log.json()["fund_source"], "fuel")
        funds = self.owner.get("/api/v2/vehicles/funds").json()
        self.assertEqual(next(item for item in funds["items"] if item["name"] == "Бензин")["balance"], 50)

        deleted = self.member.delete(
            f"/api/v2/vehicles/{vehicle_id}/logs/{log.json()['id']}",
            headers=self._headers(self.member),
        )
        self.assertEqual(deleted.status_code, 204, deleted.text)
        funds = self.owner.get("/api/v2/vehicles/funds").json()
        self.assertEqual(next(item for item in funds["items"] if item["name"] == "Бензин")["balance"], 100)

    def test_multiple_vehicles_keep_profiles_and_logs_isolated(self):
        first = self.owner.put("/api/v2/vehicle", json={
            "name": "Primary", "make_model": "Model A", "current_mileage": 40000,
            "oil_interval": 10000, "last_oil_mileage": 35000, "is_shared": True,
        }, headers=self._headers(self.owner))
        self.assertEqual(first.status_code, 200, first.text)
        first_id = first.json()["id"]
        second = self.owner.post("/api/v2/vehicles", json={
            "name": "Second", "make_model": "Model B", "current_mileage": 12000,
            "oil_interval": 8000, "last_oil_mileage": 10000, "is_shared": True,
        }, headers=self._headers(self.owner))
        self.assertEqual(second.status_code, 201, second.text)
        second_id = second.json()["id"]
        self.assertNotEqual(first_id, second_id)
        first_log = self.member.post(f"/api/v2/vehicles/{first_id}/logs", json={
            "log_type": "service", "title": "Service A", "mileage": 41000,
            "amount": 1000, "event_date": "2026-12-01",
        }, headers=self._headers(self.member))
        second_log = self.member.post(f"/api/v2/vehicles/{second_id}/logs", json={
            "log_type": "fuel", "title": "Fuel B", "mileage": 11500,
            "amount": 2500, "event_date": "2026-12-02",
        }, headers=self._headers(self.member))
        self.assertEqual(first_log.status_code, 201, first_log.text)
        self.assertEqual(second_log.status_code, 201, second_log.text)
        listed = self.owner.get("/api/v2/vehicles").json()["items"]
        self.assertEqual({item["id"] for item in listed}, {first_id, second_id})
        self.assertEqual([x["title"] for x in self.owner.get(f"/api/v2/vehicles/{first_id}/logs").json()["items"]], ["Service A"])
        self.assertEqual([x["title"] for x in self.owner.get(f"/api/v2/vehicles/{second_id}/logs").json()["items"]], ["Fuel B"])
        self.assertEqual(self.outsider.get(f"/api/v2/vehicles/{first_id}/logs").status_code, 404)
        self.assertEqual(self.owner.get("/api/v2/vehicles/999999/logs").status_code, 404)

    def test_vehicle_log_history_supports_server_filters_and_pagination(self):
        created = self.owner.post("/api/v2/vehicles", json={
            "name": "History car", "make_model": "Model", "current_mileage": 10000,
            "oil_interval": 10000, "last_oil_mileage": 9000, "is_shared": True,
        }, headers=self._headers(self.owner))
        self.assertEqual(created.status_code, 201, created.text)
        vehicle_id = created.json()["id"]
        for log_type, title, event_date, mileage in (
            ("fuel", "Fuel one", "2026-10-01", 9500),
            ("service", "Service one", "2026-11-01", 10000),
            ("fuel", "Fuel two", "2026-12-01", 10000),
        ):
            response = self.member.post(f"/api/v2/vehicles/{vehicle_id}/logs", json={
                "log_type": log_type, "title": title, "mileage": mileage,
                "amount": 100, "event_date": event_date,
            }, headers=self._headers(self.member))
            self.assertEqual(response.status_code, 201, response.text)
        all_rows = self.owner.get(f"/api/v2/vehicles/{vehicle_id}/logs").json()
        self.assertEqual(all_rows["total"], 3)
        summary = self.owner.get(f"/api/v2/vehicles/{vehicle_id}/logs/summary").json()
        self.assertEqual(summary["total_count"], 3)
        self.assertEqual(summary["total_amount"], 300)
        self.assertEqual(summary["by_type"]["fuel"]["count"], 2)
        self.assertEqual(summary["by_type"]["service"]["amount"], 100)
        self.assertEqual(summary["mileage_delta_km"], 500)
        self.assertEqual(summary["cost_per_100km"], 60.0)
        self.assertEqual(all_rows["limit"], 100)
        service = self.owner.get(f"/api/v2/vehicles/{vehicle_id}/logs?log_type=service")
        self.assertEqual([row["title"] for row in service.json()["items"]], ["Service one"])
        period = self.owner.get(
            f"/api/v2/vehicles/{vehicle_id}/logs?date_from=2026-11-01&date_to=2026-12-31"
        )
        self.assertEqual({row["title"] for row in period.json()["items"]}, {"Service one", "Fuel two"})
        page = self.owner.get(f"/api/v2/vehicles/{vehicle_id}/logs?limit=1&offset=1")
        self.assertEqual(page.json()["total"], 3)
        self.assertEqual(len(page.json()["items"]), 1)
        self.assertEqual(page.json()["items"][0]["title"], "Service one")
        self.assertEqual(self.owner.get(
            f"/api/v2/vehicles/{vehicle_id}/logs?date_from=2026-12-31&date_to=2026-01-01"
        ).status_code, 422)
        self.assertEqual(self.owner.get(
            f"/api/v2/vehicles/{vehicle_id}/logs?log_type=unknown"
        ).status_code, 422)

    def test_vehicle_log_can_create_linked_shared_budget_expense_and_remove_it(self):
        created = self.owner.put("/api/v2/vehicle", json={
            "name": "Budget car", "make_model": "Model", "current_mileage": 1000,
            "oil_interval": 10000, "last_oil_mileage": 0, "is_shared": True,
        }, headers=self._headers(self.owner))
        vehicle_id = created.json()["id"]
        log = self.member.post(f"/api/v2/vehicles/{vehicle_id}/logs", json={
            "log_type": "fuel", "title": "Fuel fill", "mileage": 1050,
            "amount": 2500.50, "event_date": "2026-12-22", "add_to_budget": True,
        }, headers=self._headers(self.member))
        self.assertEqual(log.status_code, 201, log.text)
        self.assertTrue(log.json()["is_budgeted"])
        self.assertEqual(self.owner.get("/api/v2/finance/summary").json()["expense"], 2500.5)
        self.assertEqual(self.member.get("/api/v2/finance/summary").json()["expense"], 2500.5)
        removed = self.member.delete(f"/api/v2/vehicles/{vehicle_id}/logs/{log.json()['id']}", headers=self._headers(self.member))
        self.assertEqual(removed.status_code, 204)
        self.assertEqual(self.owner.get("/api/v2/finance/summary").json()["expense"], 0)

    def test_budgeted_vehicle_log_rejects_zero_and_out_of_period_amounts_without_partial_records(self):
        created = self.owner.put("/api/v2/vehicle", json={
            "name": "Budget car", "make_model": "Model", "current_mileage": 1000,
            "oil_interval": 10000, "last_oil_mileage": 0, "is_shared": True,
        }, headers=self._headers(self.owner))
        vehicle_id = created.json()["id"]
        payload = {"log_type": "fuel", "title": "Fuel", "mileage": 1050,
                   "amount": 0, "event_date": "2026-12-22", "add_to_budget": True}
        zero = self.member.post(f"/api/v2/vehicles/{vehicle_id}/logs", json=payload, headers=self._headers(self.member))
        self.assertEqual(zero.status_code, 422)
        self.assertEqual(self.owner.get(f"/api/v2/vehicles/{vehicle_id}/logs").json()["items"], [])
        payload.update({"amount": 100, "event_date": "2020-01-01"})
        old = self.member.post(f"/api/v2/vehicles/{vehicle_id}/logs", json=payload, headers=self._headers(self.member))
        self.assertEqual(old.status_code, 409)
        self.assertEqual(self.owner.get(f"/api/v2/vehicles/{vehicle_id}/logs").json()["items"], [])

    def test_workspace_owner_can_remove_guest_created_vehicle_and_log(self):
        from app.v2.modules.family.models import WorkspaceAccess
        with Session(self.engine) as db:
            owner = db.query(User).filter(User.username == "extended-owner").one()
            guest = db.query(User).filter(User.username == "extended-outsider").one()
            owner_id, guest_id = owner.id, guest.id
            db.add(WorkspaceAccess(
                owner_id=owner_id, member_id=guest_id, invited_by=owner_id,
                can_auto=True, is_active=True,
            ))
            db.commit()

        car = self.owner.post("/api/v2/vehicles", json={
            "name": "Member workspace car", "make_model": "Model",
            "current_mileage": 1000, "oil_interval": 10000, "last_oil_mileage": 0, "is_shared": True,
        }, headers=self._headers(self.owner))
        self.assertEqual(car.status_code, 201, car.text)
        workspace_headers = {
            **self._headers(self.outsider), "X-Workspace-Owner-ID": str(owner_id),
        }
        guest_log = self.outsider.post(
            f"/api/v2/vehicles/{car.json()['id']}/logs",
            json={
                "log_type": "fuel", "title": "Guest fuel", "mileage": 1050,
                "amount": 100, "event_date": "2026-12-10",
            },
            headers=workspace_headers,
        )
        self.assertEqual(guest_log.status_code, 201, guest_log.text)

        guest_cannot_delete_owner_car = self.outsider.delete(
            f"/api/v2/vehicles/{car.json()['id']}", headers=workspace_headers,
        )
        self.assertEqual(guest_cannot_delete_owner_car.status_code, 403)

        owner_deletes_guest_log = self.owner.delete(
            f"/api/v2/vehicles/{car.json()['id']}/logs/{guest_log.json()['id']}",
            headers=self._headers(self.owner),
        )
        self.assertEqual(owner_deletes_guest_log.status_code, 204)

        guest_car = self.outsider.post("/api/v2/vehicles", json={
            "name": "Guest workspace car", "make_model": "Model",
            "current_mileage": 500, "oil_interval": 10000, "last_oil_mileage": 0,
        }, headers=workspace_headers)
        self.assertEqual(guest_car.status_code, 201, guest_car.text)
        owner_deletes_guest_car = self.owner.delete(
            f"/api/v2/vehicles/{guest_car.json()['id']}",
            headers=self._headers(self.owner),
        )
        self.assertEqual(owner_deletes_guest_car.status_code, 204)

    def test_vehicle_delete_cannot_remove_linked_finance_expenses_without_finance_permission(self):
        from app.v2.modules.family.models import WorkspaceAccess
        with Session(self.engine) as db:
            owner = db.query(User).filter(User.username == "extended-owner").one()
            guest = db.query(User).filter(User.username == "extended-outsider").one()
            owner_id, guest_id = owner.id, guest.id
            access = WorkspaceAccess(
                owner_id=owner_id, member_id=guest_id, invited_by=owner_id,
                can_auto=True, can_finance=True, is_active=True,
            )
            db.add(access)
            db.add(FinanceCycleSettings(
                family_id=owner.family_id, workspace_owner_id=None,
                close_day=9, cycle_mode="salary_overlap",
            ))
            db.commit()

        workspace_headers = {
            **self._headers(self.outsider), "X-Workspace-Owner-ID": str(owner_id),
        }
        car = self.outsider.post("/api/v2/vehicles", json={
            "name": "Budgeted guest car", "make_model": "Model",
            "current_mileage": 1000, "oil_interval": 10000, "last_oil_mileage": 0,
        }, headers=workspace_headers)
        self.assertEqual(car.status_code, 201, car.text)
        log = self.outsider.post(
            f"/api/v2/vehicles/{car.json()['id']}/logs",
            json={
                "log_type": "fuel", "title": "Budgeted fuel", "mileage": 1050,
                "amount": 125.50, "event_date": "2026-12-10", "add_to_budget": True,
            },
            headers=workspace_headers,
        )
        self.assertEqual(log.status_code, 201, log.text)
        self.assertEqual(self.owner.get("/api/v2/finance/summary").json()["expense"], 125.50)

        with Session(self.engine) as db:
            access = db.query(WorkspaceAccess).filter(
                WorkspaceAccess.owner_id == owner_id,
                WorkspaceAccess.member_id == guest_id,
            ).one()
            access.can_finance = False
            db.commit()

        denied = self.outsider.delete(
            f"/api/v2/vehicles/{car.json()['id']}", headers=workspace_headers,
        )
        self.assertEqual(denied.status_code, 403, denied.text)
        self.assertEqual(self.owner.get("/api/v2/finance/summary").json()["expense"], 125.50)
        self.assertEqual(
            len(self.owner.get(f"/api/v2/vehicles/{car.json()['id']}/logs").json()["items"]),
            1,
        )

        owner_delete = self.owner.delete(
            f"/api/v2/vehicles/{car.json()['id']}", headers=self._headers(self.owner),
        )
        self.assertEqual(owner_delete.status_code, 409, owner_delete.text)
        self.assertEqual(self.owner.get("/api/v2/finance/summary").json()["expense"], 125.50)
        self.assertEqual(len(self.owner.get(f"/api/v2/vehicles/{car.json()['id']}/logs").json()["items"]), 1)

    def test_workspace_owner_can_manage_guest_vehicle_maintenance_rules(self):
        from app.v2.modules.family.models import WorkspaceAccess
        with Session(self.engine) as db:
            owner = db.query(User).filter(User.username == "extended-owner").one()
            guest = db.query(User).filter(User.username == "extended-outsider").one()
            owner_id, guest_id = owner.id, guest.id
            db.add(WorkspaceAccess(
                owner_id=owner_id, member_id=guest_id, invited_by=owner_id,
                can_auto=True, is_active=True,
            ))
            db.commit()

        car = self.owner.post("/api/v2/vehicles", json={
            "name": "Maintenance workspace car", "make_model": "Model",
            "current_mileage": 1000, "oil_interval": 10000, "last_oil_mileage": 0, "is_shared": True,
        }, headers=self._headers(self.owner))
        self.assertEqual(car.status_code, 201, car.text)
        vehicle_id = car.json()["id"]
        selected = {
            **self._headers(self.outsider), "X-Workspace-Owner-ID": str(owner_id),
        }
        guest_rule = self.outsider.post(
            f"/api/v2/vehicles/{vehicle_id}/maintenance",
            json={"item_name": "Guest service", "interval_km": 10000,
                  "last_service_mileage": 1000},
            headers=selected,
        )
        self.assertEqual(guest_rule.status_code, 201, guest_rule.text)

        owner_rule = self.owner.post(
            f"/api/v2/vehicles/{vehicle_id}/maintenance",
            json={"item_name": "Owner service", "interval_months": 12},
            headers=self._headers(self.owner),
        )
        self.assertEqual(owner_rule.status_code, 201, owner_rule.text)

        listed = self.owner.get(f"/api/v2/vehicles/{vehicle_id}/maintenance").json()["items"]
        guest_entry = next(row for row in listed if row["id"] == guest_rule.json()["id"])
        self.assertTrue(guest_entry["can_edit"])

        guest_cannot_delete_owner_rule = self.outsider.delete(
            f"/api/v2/vehicles/{vehicle_id}/maintenance/{owner_rule.json()['id']}",
            headers=selected,
        )
        self.assertEqual(guest_cannot_delete_owner_rule.status_code, 403)

        updated = self.owner.patch(
            f"/api/v2/vehicles/{vehicle_id}/maintenance/{guest_rule.json()['id']}",
            json={"item_name": "Guest service updated", "interval_km": 12000,
                  "last_service_mileage": 1000},
            headers=self._headers(self.owner),
        )
        self.assertEqual(updated.status_code, 200, updated.text)

        completed = self.owner.post(
            f"/api/v2/vehicles/{vehicle_id}/maintenance/{guest_rule.json()['id']}/complete",
            json={"serviced_on": date.today().isoformat(), "mileage": 1100},
            headers=self._headers(self.owner),
        )
        self.assertEqual(completed.status_code, 200, completed.text)

        removed = self.owner.delete(
            f"/api/v2/vehicles/{vehicle_id}/maintenance/{guest_rule.json()['id']}",
            headers=self._headers(self.owner),
        )
        self.assertEqual(removed.status_code, 204)

    def test_vehicle_log_and_vehicle_deletion_are_scoped_and_clean_up_history(self):
        created = self.owner.put("/api/v2/vehicle", json={
            "name": "Temporary", "make_model": "Model", "current_mileage": 1000,
            "oil_interval": 10000, "last_oil_mileage": 0, "is_shared": True,
        }, headers=self._headers(self.owner))
        self.assertEqual(created.status_code, 200, created.text)
        vehicle_id = created.json()["id"]
        log = self.member.post(f"/api/v2/vehicles/{vehicle_id}/logs", json={
            "log_type": "fuel", "title": "Fuel", "mileage": 950,
            "amount": 100, "event_date": "2026-12-10",
        }, headers=self._headers(self.member))
        self.assertEqual(log.status_code, 201, log.text)
        log_id = log.json()["id"]
        member_cannot_delete_owner_car = self.member.delete(
            f"/api/v2/vehicles/{vehicle_id}", headers=self._headers(self.member)
        )
        self.assertEqual(member_cannot_delete_owner_car.status_code, 403)
        owner_log = self.owner.post(f"/api/v2/vehicles/{vehicle_id}/logs", json={
            "log_type": "fuel", "title": "Owner fuel", "mileage": 960,
            "amount": 50, "event_date": "2026-12-10",
        }, headers=self._headers(self.owner))
        self.assertEqual(owner_log.status_code, 201, owner_log.text)
        member_cannot_delete_owner_log = self.member.delete(
            f"/api/v2/vehicles/{vehicle_id}/logs/{owner_log.json()['id']}",
            headers=self._headers(self.member),
        )
        self.assertEqual(member_cannot_delete_owner_log.status_code, 403)
        denied = self.outsider.delete(
            f"/api/v2/vehicles/{vehicle_id}/logs/{log_id}",
            headers=self._headers(self.outsider),
        )
        self.assertEqual(denied.status_code, 404)
        deleted_log = self.member.delete(
            f"/api/v2/vehicles/{vehicle_id}/logs/{log_id}",
            headers=self._headers(self.member),
        )
        self.assertEqual(deleted_log.status_code, 204)
        remaining_logs = self.owner.get(f"/api/v2/vehicles/{vehicle_id}/logs").json()["items"]
        self.assertEqual([item["title"] for item in remaining_logs], ["Owner fuel"])
        self.owner.post(f"/api/v2/vehicles/{vehicle_id}/logs", json={
            "log_type": "service", "title": "Service", "mileage": 1000,
            "amount": 500, "event_date": "2026-12-11",
        }, headers=self._headers(self.owner))
        removed = self.owner.delete(f"/api/v2/vehicles/{vehicle_id}", headers=self._headers(self.owner))
        self.assertEqual(removed.status_code, 204)
        self.assertEqual(self.owner.get("/api/v2/vehicles").json()["items"], [])
        self.assertEqual(self.owner.get(f"/api/v2/vehicles/{vehicle_id}/logs").status_code, 404)

    def test_family_statuses_expire_and_are_visible_to_members(self):
        response = self.owner.post("/api/v2/family/status", json={
            "status": "driving", "note": "On the way", "duration_hours": 2,
        }, headers=self._headers(self.owner))
        self.assertEqual(response.status_code, 200, response.text)
        items = self.member.get("/api/v2/family/status").json()["items"]
        self.assertEqual(items[0]["status"], "driving")
        self.assertEqual(items[0]["display_name"], "Owner")

    def test_chat_room_membership_and_message_history_are_family_scoped(self):
        room = self.owner.post("/api/v2/chat/rooms", json={
            "title": "Family room", "room_type": "family", "is_shared": True,
        }, headers=self._headers(self.owner))
        self.assertEqual(room.status_code, 201, room.text)
        room_id = room.json()["id"]
        sent = self.member.post(f"/api/v2/chat/rooms/{room_id}/messages", json={"body": "Hello family"}, headers=self._headers(self.member))
        self.assertEqual(sent.status_code, 201, sent.text)
        messages = self.owner.get(f"/api/v2/chat/rooms/{room_id}/messages").json()["items"]
        self.assertEqual(messages[0]["body"], "Hello family")
        self.assertEqual(self.outsider.get(f"/api/v2/chat/rooms/{room_id}/messages").status_code, 404)

    def test_notification_categories_are_validated_and_persisted_per_user(self):
        response = self.owner.patch("/api/v2/profile/notification-preferences", json={
            "categories": {"tasks": False, "health": True},
        }, headers=self._headers(self.owner))
        self.assertEqual(response.status_code, 200, response.text)
        preferences = self.owner.get("/api/v2/profile/notification-preferences").json()
        self.assertFalse(preferences["categories"]["tasks"])
        self.assertTrue(preferences["categories"]["health"])
        invalid = self.owner.patch("/api/v2/profile/notification-preferences", json={
            "categories": {"unknown": False},
        }, headers=self._headers(self.owner))
        self.assertEqual(invalid.status_code, 422)
        self.assertTrue(self.member.get("/api/v2/profile/notification-preferences").json()["categories"]["tasks"])

    def test_standalone_user_can_manage_private_medication_course_and_doses(self):
        headers = self._headers(self.outsider)
        today = date.today().isoformat()
        created = self.outsider.post("/api/v2/health/medication-courses", json={
            "member_name": "Личная запись", "medicine_name": "Лекарство",
            "start_date": today, "schedule": ["08:00"], "is_shared": False,
        }, headers=headers)
        self.assertEqual(created.status_code, 201, created.text)
        course_id = created.json()["id"]
        self.assertEqual(len(self.outsider.get("/api/v2/health/medication-courses").json()["items"]), 1)
        self.assertEqual(self.owner.get("/api/v2/health/medication-courses").json()["items"], [])
        rejected = self.outsider.post("/api/v2/health/medication-courses", json={
            "member_name": "Общий курс", "medicine_name": "Не должен быть общим",
            "start_date": today, "schedule": ["08:00"], "is_shared": True,
        }, headers=headers)
        self.assertEqual(rejected.status_code, 201, rejected.text)
        self.assertTrue(rejected.json()["is_shared"])
        dose = self.outsider.post(f"/api/v2/health/medication-courses/{course_id}/doses", json={
            "scheduled_at": f"{today}T08:00", "state": "taken",
        }, headers=headers)
        self.assertEqual(dose.status_code, 201, dose.text)
        self.assertEqual(len(self.outsider.get(
            f"/api/v2/health/medication-courses/{course_id}/doses"
        ).json()["items"]), 1)
        self.assertEqual(self.owner.get(
            f"/api/v2/health/medication-courses/{course_id}/doses"
        ).status_code, 404)

    def test_medication_course_dose_history_and_private_visibility(self):
        created = self.owner.post("/api/v2/health/medication-courses", json={
            "member_name": "Synthetic member", "medicine_name": "Example medicine",
            "instructions": "Follow clinician instructions", "start_date": "2026-12-20",
            "end_date": "2026-12-25", "schedule": ["08:00", "20:00"], "is_shared": False,
        }, headers=self._headers(self.owner))
        self.assertEqual(created.status_code, 201, created.text)
        course_id = created.json()["id"]
        self.assertEqual(self.member.get("/api/v2/health/medication-courses").json()["items"], [])
        dose = self.owner.post(f"/api/v2/health/medication-courses/{course_id}/doses", json={
            "scheduled_at": "2026-12-23T08:00", "state": "taken", "note": "",
        }, headers=self._headers(self.owner))
        self.assertEqual(dose.status_code, 201, dose.text)
        duplicate = self.owner.post(f"/api/v2/health/medication-courses/{course_id}/doses", json={
            "scheduled_at": "2026-12-23T08:00", "state": "taken",
        }, headers=self._headers(self.owner))
        self.assertEqual(duplicate.status_code, 409)
        self.assertEqual(len(self.owner.get(f"/api/v2/health/medication-courses/{course_id}/doses").json()["items"]), 1)

    def test_medication_course_can_be_edited_only_by_owner_or_admin(self):
        created = self.owner.post("/api/v2/health/medication-courses", json={
            "member_name": "Synthetic member", "medicine_name": "Example medicine",
            "start_date": "2026-12-20", "end_date": "2026-12-25",
            "schedule": ["08:00"], "is_shared": True,
        }, headers=self._headers(self.owner))
        self.assertEqual(created.status_code, 201, created.text)
        course_id = created.json()["id"]
        payload = {"member_name": "Synthetic member", "medicine_name": "Updated medicine",
                   "instructions": "Updated instructions", "start_date": "2026-12-21",
                   "end_date": "2026-12-26", "schedule": ["09:00"], "is_shared": True}
        denied = self.member.patch(f"/api/v2/health/medication-courses/{course_id}", json=payload, headers=self._headers(self.member))
        self.assertEqual(denied.status_code, 403)
        updated = self.owner.patch(f"/api/v2/health/medication-courses/{course_id}", json=payload, headers=self._headers(self.owner))
        self.assertEqual(updated.status_code, 200, updated.text)
        self.assertEqual(updated.json()["medicine_name"], "Updated medicine")
        self.assertEqual(updated.json()["schedule"], ["09:00"])

    def test_medication_dose_can_be_undone_by_author_but_not_another_member(self):
        created = self.owner.post("/api/v2/health/medication-courses", json={
            "member_name": "Synthetic member", "medicine_name": "Example medicine",
            "start_date": "2026-12-20", "schedule": ["08:00"], "is_shared": True,
        }, headers=self._headers(self.owner))
        course_id = created.json()["id"]
        dose = self.owner.post(f"/api/v2/health/medication-courses/{course_id}/doses", json={
            "scheduled_at": "2026-12-23T08:00", "state": "taken",
        }, headers=self._headers(self.owner))
        dose_id = dose.json()["id"]
        denied = self.member.delete(f"/api/v2/health/medication-courses/{course_id}/doses/{dose_id}", headers=self._headers(self.member))
        self.assertEqual(denied.status_code, 403)
        removed = self.owner.delete(f"/api/v2/health/medication-courses/{course_id}/doses/{dose_id}", headers=self._headers(self.owner))
        self.assertEqual(removed.status_code, 204)
        self.assertEqual(self.owner.get(f"/api/v2/health/medication-courses/{course_id}/doses").json()["items"], [])


    def test_medication_course_rejects_end_date_before_start_date(self):
        response = self.owner.post("/api/v2/health/medication-courses", json={
            "member_name": "Участник", "medicine_name": "Тестовый препарат",
            "start_date": "2026-12-20", "end_date": "2026-12-19",
            "schedule": ["08:00"],
        }, headers=self._headers(self.owner))
        self.assertEqual(response.status_code, 422, response.text)

    def test_medication_adherence_counts_taken_skipped_and_unrecorded_doses(self):
        yesterday = (date.today() - timedelta(days=1)).isoformat()
        created = self.owner.post("/api/v2/health/medication-courses", json={
            "member_name": "Synthetic member", "medicine_name": "Example medicine",
            "start_date": yesterday, "end_date": yesterday,
            "schedule": ["00:01", "00:02"], "is_shared": True,
        }, headers=self._headers(self.owner))
        self.assertEqual(created.status_code, 201, created.text)
        course_id = created.json()["id"]
        taken = self.owner.post(f"/api/v2/health/medication-courses/{course_id}/doses", json={
            "scheduled_at": f"{yesterday}T00:01", "state": "taken",
        }, headers=self._headers(self.owner))
        skipped = self.member.post(f"/api/v2/health/medication-courses/{course_id}/doses", json={
            "scheduled_at": f"{yesterday}T00:02", "state": "skipped",
        }, headers=self._headers(self.member))
        self.assertEqual(taken.status_code, 201, taken.text)
        self.assertEqual(skipped.status_code, 201, skipped.text)
        summary = self.owner.get(f"/api/v2/health/medication-courses/{course_id}/adherence")
        self.assertEqual(summary.status_code, 200, summary.text)
        self.assertEqual(summary.json()["expected_due_count"], 2)
        self.assertEqual(summary.json()["taken_count"], 1)
        self.assertEqual(summary.json()["skipped_count"], 1)
        self.assertEqual(summary.json()["adherence_percent"], 50.0)
        self.assertEqual(self.outsider.get(f"/api/v2/health/medication-courses/{course_id}/adherence").status_code, 404)


    def test_medication_dose_rejects_invalid_date_and_unscheduled_slots(self):
        yesterday = (date.today() - timedelta(days=1)).isoformat()
        created = self.owner.post("/api/v2/health/medication-courses", json={
            "member_name": "Synthetic member", "medicine_name": "Example medicine",
            "start_date": yesterday, "end_date": yesterday,
            "schedule": ["08:00"], "is_shared": True,
        }, headers=self._headers(self.owner))
        self.assertEqual(created.status_code, 201, created.text)
        course_id = created.json()["id"]
        invalid_date = self.owner.post(f"/api/v2/health/medication-courses/{course_id}/doses", json={
            "scheduled_at": "2026-99-99T08:00", "state": "taken",
        }, headers=self._headers(self.owner))
        self.assertEqual(invalid_date.status_code, 422)
        unscheduled_time = self.owner.post(f"/api/v2/health/medication-courses/{course_id}/doses", json={
            "scheduled_at": f"{yesterday}T09:00", "state": "taken",
        }, headers=self._headers(self.owner))
        self.assertEqual(unscheduled_time.status_code, 422)
        outside_course = self.owner.post(f"/api/v2/health/medication-courses/{course_id}/doses", json={
            "scheduled_at": "2026-12-01T08:00", "state": "taken",
        }, headers=self._headers(self.owner))
        self.assertEqual(outside_course.status_code, 422)
        self.assertEqual(self.owner.get(f"/api/v2/health/medication-courses/{course_id}/doses").json()["items"], [])

    def test_medication_adherence_counts_unrecorded_overdue_doses_as_missed(self):
        yesterday = (date.today() - timedelta(days=1)).isoformat()
        created = self.owner.post("/api/v2/health/medication-courses", json={
            "member_name": "Synthetic member", "medicine_name": "Example medicine",
            "start_date": yesterday, "end_date": yesterday,
            "schedule": ["00:01", "00:02"], "is_shared": True,
        }, headers=self._headers(self.owner))
        self.assertEqual(created.status_code, 201, created.text)
        course_id = created.json()["id"]
        taken = self.owner.post(f"/api/v2/health/medication-courses/{course_id}/doses", json={
            "scheduled_at": f"{yesterday}T00:01", "state": "taken",
        }, headers=self._headers(self.owner))
        self.assertEqual(taken.status_code, 201, taken.text)
        summary = self.owner.get(f"/api/v2/health/medication-courses/{course_id}/adherence")
        self.assertEqual(summary.status_code, 200, summary.text)
        self.assertEqual(summary.json()["expected_due_count"], 2)
        self.assertEqual(summary.json()["taken_count"], 1)
        self.assertEqual(summary.json()["unrecorded_overdue_count"], 1)
        self.assertEqual(summary.json()["adherence_percent"], 50.0)


    def test_vehicle_maintenance_rule_supports_mileage_and_date_due_states(self):
        vehicle = self.owner.post("/api/v2/vehicles", json={
            "name": "Maintenance car", "make_model": "Model", "current_mileage": 50000,
            "oil_interval": 10000, "last_oil_mileage": 45000,
        }, headers=self._headers(self.owner))
        vehicle_id = vehicle.json()["id"]
        created = self.owner.post(f"/api/v2/vehicles/{vehicle_id}/maintenance", json={
            "item_name": "Тормозная жидкость", "interval_km": 20000,
            "interval_months": 12, "last_service_mileage": 40000,
            "last_service_date": (date.today() - timedelta(days=350)).isoformat(),
        }, headers=self._headers(self.owner))
        self.assertEqual(created.status_code, 201, created.text)
        rules = self.owner.get(f"/api/v2/vehicles/{vehicle_id}/maintenance").json()["items"]
        self.assertEqual(len(rules), 1)
        self.assertEqual(rules[0]["remaining_km"], 10000)
        self.assertTrue(rules[0]["due_soon"])
        second = self.owner.post(f"/api/v2/vehicles/{vehicle_id}/maintenance", json={
            "item_name": "Свечи зажигания", "interval_km": 50000,
            "last_service_mileage": 10000,
        }, headers=self._headers(self.owner))
        self.assertEqual(second.status_code, 201, second.text)
        self.assertEqual(self.outsider.get(f"/api/v2/vehicles/{vehicle_id}/maintenance").status_code, 404)
        self.assertEqual(self.owner.get(f"/api/v2/vehicles/999999/maintenance").status_code, 404)

    def test_vehicle_maintenance_completion_resets_due_counters_and_records_service(self):
        vehicle = self.owner.post("/api/v2/vehicles", json={
            "name": "Service car", "make_model": "Model", "current_mileage": 50000,
            "oil_interval": 10000, "last_oil_mileage": 45000,
        }, headers=self._headers(self.owner))
        vehicle_id = vehicle.json()["id"]
        created = self.owner.post(f"/api/v2/vehicles/{vehicle_id}/maintenance", json={
            "item_name": "Воздушный фильтр", "interval_km": 15000,
            "interval_months": 12,
        }, headers=self._headers(self.owner))
        rule_id = created.json()["id"]
        future = self.owner.post(f"/api/v2/vehicles/{vehicle_id}/maintenance/{rule_id}/complete", json={
            "serviced_on": (date.today() + timedelta(days=1)).isoformat(),
            "mileage": 50500, "notes": "Не должно сохраниться",
        }, headers=self._headers(self.owner))
        self.assertEqual(future.status_code, 422)
        self.assertEqual(self.owner.get(f"/api/v2/vehicles/{vehicle_id}/logs").json()["items"], [])
        completed = self.owner.post(f"/api/v2/vehicles/{vehicle_id}/maintenance/{rule_id}/complete", json={
            "serviced_on": date.today().isoformat(), "mileage": 50500, "notes": "Заменён",
        }, headers=self._headers(self.owner))
        self.assertEqual(completed.status_code, 200, completed.text)
        self.assertEqual(completed.json()["last_service_mileage"], 50500)
        self.assertEqual(self.owner.get(f"/api/v2/vehicles/{vehicle_id}/maintenance").json()["items"][0]["remaining_km"], 15000)
        logs = self.owner.get(f"/api/v2/vehicles/{vehicle_id}/logs").json()["items"]
        self.assertEqual(logs[0]["title"], "Воздушный фильтр")
        self.assertEqual(logs[0]["log_type"], "service")

    def test_vehicle_maintenance_rejects_backdated_completion_and_future_last_service_date(self):
        vehicle = self.owner.post("/api/v2/vehicles", json={
            "name": "Chronology car", "make_model": "Model", "current_mileage": 50000,
            "oil_interval": 10000, "last_oil_mileage": 45000,
        }, headers=self._headers(self.owner))
        vehicle_id = vehicle.json()["id"]
        rule = self.owner.post(f"/api/v2/vehicles/{vehicle_id}/maintenance", json={
            "item_name": "Замена масла", "interval_km": 10000,
            "interval_months": 12, "last_service_mileage": 49000,
            "last_service_date": (date.today() - timedelta(days=2)).isoformat(),
        }, headers=self._headers(self.owner))
        self.assertEqual(rule.status_code, 201, rule.text)
        rule_id = rule.json()["id"]

        backdated = self.owner.post(
            f"/api/v2/vehicles/{vehicle_id}/maintenance/{rule_id}/complete",
            json={"serviced_on": (date.today() - timedelta(days=3)).isoformat(),
                  "mileage": 50500, "notes": "Не должно сохраниться"},
            headers=self._headers(self.owner),
        )
        self.assertEqual(backdated.status_code, 422)
        current = self.owner.get(f"/api/v2/vehicles/{vehicle_id}/maintenance").json()["items"][0]
        self.assertEqual(current["last_service_mileage"], 49000)
        self.assertEqual(current["last_service_date"], (date.today() - timedelta(days=2)).isoformat())

        future_rule = self.owner.post(f"/api/v2/vehicles/{vehicle_id}/maintenance", json={
            "item_name": "Будущее ТО", "interval_months": 12,
            "last_service_date": (date.today() + timedelta(days=1)).isoformat(),
        }, headers=self._headers(self.owner))
        self.assertEqual(future_rule.status_code, 422)

    def test_vehicle_maintenance_validates_intervals_and_rule_ownership(self):
        vehicle = self.owner.post("/api/v2/vehicles", json={
            "name": "Ownership car", "make_model": "Model", "current_mileage": 50000,
            "oil_interval": 10000, "last_oil_mileage": 45000, "is_shared": True,
        }, headers=self._headers(self.owner))
        vehicle_id = vehicle.json()["id"]
        invalid = self.owner.post(f"/api/v2/vehicles/{vehicle_id}/maintenance", json={
            "item_name": "Invalid rule",
        }, headers=self._headers(self.owner))
        self.assertEqual(invalid.status_code, 422)
        created = self.owner.post(f"/api/v2/vehicles/{vehicle_id}/maintenance", json={
            "item_name": "АКБ", "interval_months": 48,
        }, headers=self._headers(self.owner))
        rule_id = created.json()["id"]
        denied = self.member.patch(f"/api/v2/vehicles/{vehicle_id}/maintenance/{rule_id}", json={
            "item_name": "АКБ", "interval_months": 60,
        }, headers=self._headers(self.member))
        self.assertEqual(denied.status_code, 403)


    def test_standalone_user_can_manage_private_vehicle_profile_logs_and_maintenance(self):
        headers = self._headers(self.outsider)
        created = self.outsider.post("/api/v2/vehicles", json={
            "name": "Личный автомобиль", "make_model": "Private model",
            "current_mileage": 12000, "oil_interval": 10000, "last_oil_mileage": 10000,
        }, headers=headers)
        self.assertEqual(created.status_code, 201, created.text)
        vehicle_id = created.json()["id"]

        log = self.outsider.post(f"/api/v2/vehicles/{vehicle_id}/logs", json={
            "log_type": "fuel", "title": "Заправка", "mileage": 12000,
            "amount": 2500, "event_date": date.today().isoformat(),
        }, headers=headers)
        self.assertEqual(log.status_code, 201, log.text)

        rule = self.outsider.post(f"/api/v2/vehicles/{vehicle_id}/maintenance", json={
            "item_name": "Замена масла", "interval_km": 10000,
        }, headers=headers)
        self.assertEqual(rule.status_code, 201, rule.text)

        self.assertEqual(len(self.outsider.get("/api/v2/vehicles").json()["items"]), 1)
        self.assertEqual(len(self.outsider.get(f"/api/v2/vehicles/{vehicle_id}/logs").json()["items"]), 1)
        self.assertEqual(len(self.outsider.get(f"/api/v2/vehicles/{vehicle_id}/maintenance").json()["items"]), 1)
        self.assertEqual(self.owner.get(f"/api/v2/vehicles/{vehicle_id}/logs").status_code, 404)


    def test_vehicle_weekly_mileage_patch_and_maintenance_preferences(self):
        vehicle = self.owner.post("/api/v2/vehicles", json={
            "name": "Weekly mileage car", "current_mileage": 50000,
            "last_oil_mileage": 48000, "oil_interval": 10000,
            "oil_warn_km": 1500, "parts_note": "Масло 5W-30\\nФильтр 123",
            "osago_expires_on": (date.today() + timedelta(days=7)).isoformat(),
        }, headers=self._headers(self.owner))
        self.assertEqual(vehicle.status_code, 201, vehicle.text)
        vehicle_id = vehicle.json()["id"]
        self.assertEqual(vehicle.json()["oil_warn_km"], 1500)
        self.assertEqual(vehicle.json()["parts_note"], "Масло 5W-30\\nФильтр 123")
        self.assertEqual(vehicle.json()["osago_expires_on"], (date.today() + timedelta(days=7)).isoformat())

        invalid = self.owner.patch(f"/api/v2/vehicles/{vehicle_id}/mileage", json={
            "current_mileage": 47999,
        }, headers=self._headers(self.owner))
        self.assertEqual(invalid.status_code, 422)
        updated = self.owner.patch(f"/api/v2/vehicles/{vehicle_id}/mileage", json={
            "current_mileage": 50120,
        }, headers=self._headers(self.owner))
        self.assertEqual(updated.status_code, 200, updated.text)
        self.assertEqual(updated.json()["current_mileage"], 50120)

        log = self.owner.post(f"/api/v2/vehicles/{vehicle_id}/logs", json={
            "log_type": "fuel", "title": "Заправка", "mileage": 50120,
            "amount": 2000, "liters": 30.5, "event_date": date.today().isoformat(),
        }, headers=self._headers(self.owner))
        self.assertEqual(log.status_code, 201, log.text)
        self.assertEqual(log.json()["liters"], 30.5)

    def test_vehicle_month_summary_includes_cost_per_km(self):
        vehicle = self.owner.post("/api/v2/vehicles", json={
            "name": "Cost per km car", "current_mileage": 10000,
            "last_oil_mileage": 9000,
        }, headers=self._headers(self.owner))
        self.assertEqual(vehicle.status_code, 201, vehicle.text)
        vehicle_id = vehicle.json()["id"]
        for mileage, amount in ((10000, 1200), (10100, 800)):
            response = self.owner.post(f"/api/v2/vehicles/{vehicle_id}/logs", json={
                "log_type": "fuel", "title": "Заправка", "mileage": mileage,
                "amount": amount, "event_date": date.today().isoformat(),
            }, headers=self._headers(self.owner))
            self.assertEqual(response.status_code, 201, response.text)
        summary = self.owner.get(f"/api/v2/vehicles/{vehicle_id}/logs/summary").json()
        self.assertEqual(summary["mileage_delta_km"], 100)
        self.assertEqual(summary["cost_per_km"], 20.0)

if __name__ == "__main__":
    unittest.main()
