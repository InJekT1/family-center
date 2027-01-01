import unittest
from datetime import date, timedelta

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.v2.core.config import Settings
from app.v2.core.database import Base, build_engine, build_session_factory
from app.v2.core.passwords import hash_password
from app.v2.main import create_app
from app.v2.modules.family.models import Family
from app.v2.modules.identity.models import User


class V2HomeApiTests(unittest.TestCase):
    def setUp(self):
        self.engine = build_engine("sqlite://")
        Base.metadata.create_all(self.engine)
        self.factory = build_session_factory(self.engine)
        with Session(self.engine) as db:
            family = Family(name="Тестовый дом", invite_code="home-items-family")
            db.add(family)
            db.flush()
            db.add_all([
                User(username="home-owner", display_name="Owner", hashed_password=hash_password("owner password long enough"), family_id=family.id, is_admin=True),
                User(username="home-member", display_name="Member", hashed_password=hash_password("member password long enough"), family_id=family.id),
                User(username="home-outsider", display_name="Outsider", hashed_password=hash_password("outsider password long enough")),
            ])
            db.commit()
        self.app = create_app(
            Settings(session_secret="home-items-test-secret-at-least-32-bytes", database_url="sqlite://", timezone_name="UTC", cookie_secure=False),
            session_factory=self.factory,
        )
        self.owner = self._login("home-owner", "owner password long enough")
        self.member = self._login("home-member", "member password long enough")
        self.outsider = self._login("home-outsider", "outsider password long enough")

    def _login(self, username, password):
        client = TestClient(self.app)
        csrf = client.get("/api/v2/auth/csrf").json()["csrf_token"]
        response = client.post("/api/v2/auth/login", json={"username": username, "password": password}, headers={"x-csrf-token": csrf})
        self.assertEqual(response.status_code, 200)
        return client

    def _csrf(self, client):
        return client.cookies.get("fc_v2_csrf")

    def tearDown(self):
        for client in (self.owner, self.member, self.outsider):
            client.close()
        self.engine.dispose()

    def test_private_and_shared_items_and_search(self):
        headers = {"x-csrf-token": self._csrf(self.owner)}
        shared = self.owner.post("/api/v2/home/items", json={
            "item_name": "Пылесос", "category": "Техника", "room": "Кладовая",
            "storage_location": "Верхняя полка", "brand_model": "Model X",
            "serial_number": "SYNTHETIC-001", "warranty_until": "2027-01-20",
            "maintenance_date": "2027-01-25", "is_shared": True,
        }, headers=headers)
        private = self.owner.post("/api/v2/home/items", json={
            "item_name": "Личный чемодан", "room": "Спальня",
        }, headers=headers)
        self.assertEqual(shared.status_code, 201)
        self.assertEqual(private.status_code, 201)
        member_items = self.member.get("/api/v2/home/items").json()["items"]
        self.assertEqual([item["item_name"] for item in member_items], ["Пылесос"])
        search = self.member.get("/api/v2/home/items?q=кладовая").json()["items"]
        self.assertEqual(len(search), 1)
        self.assertEqual(self.outsider.get("/api/v2/home/items").json()["items"], [])
        forbidden = self.member.patch(
            f"/api/v2/home/items/{shared.json()['id']}",
            json={"item_name": "Изменено", "category": "Техника", "room": "Кладовая",
                  "storage_location": "Верхняя полка", "brand_model": "Model X",
                  "serial_number": "SYNTHETIC-001", "warranty_until": "2027-01-20",
                  "maintenance_date": "2027-01-25", "is_shared": True},
            headers={"x-csrf-token": self._csrf(self.member)},
        )
        self.assertEqual(forbidden.status_code, 403)

    def test_standalone_user_can_manage_private_home_items_and_expenses(self):
        headers = {"x-csrf-token": self._csrf(self.outsider)}
        created = self.outsider.post("/api/v2/home/items", json={
            "item_name": "Личный инструмент", "room": "Кладовая",
        }, headers=headers)
        self.assertEqual(created.status_code, 201, created.text)
        item_id = created.json()["id"]
        self.assertEqual([x["item_name"] for x in self.outsider.get("/api/v2/home/items").json()["items"]],
                         ["Личный инструмент"])
        self.assertEqual(self.owner.get("/api/v2/home/items").json()["items"], [])
        expense = self.outsider.post(f"/api/v2/home/items/{item_id}/expenses", json={
            "expense_type": "repair", "title": "Замена детали",
            "amount": "125.50", "occurred_on": date.today().isoformat(),
        }, headers=headers)
        self.assertEqual(expense.status_code, 201, expense.text)
        self.assertEqual(len(self.outsider.get(f"/api/v2/home/items/{item_id}/expenses").json()["items"]), 1)
        updated = self.outsider.patch(f"/api/v2/home/items/{item_id}", json={"room": "Балкон"}, headers=headers)
        self.assertEqual(updated.status_code, 200, updated.text)
        deleted_expense = self.outsider.delete(
            f"/api/v2/home/items/{item_id}/expenses/{expense.json()['id']}", headers=headers
        )
        self.assertEqual(deleted_expense.status_code, 204)
        deleted_item = self.outsider.delete(f"/api/v2/home/items/{item_id}", headers=headers)
        self.assertEqual(deleted_item.status_code, 204)

    def test_update_delete_validation_and_csrf(self):
        headers = {"x-csrf-token": self._csrf(self.owner)}
        created = self.owner.post("/api/v2/home/items", json={
            "item_name": "Фильтр воды", "category": "Техника",
            "maintenance_date": "2027-02-01",
        }, headers=headers)
        self.assertEqual(created.status_code, 201)
        updated = self.owner.patch(f"/api/v2/home/items/{created.json()['id']}", json={
            "item_name": "Фильтр воды", "category": "Техника", "room": "Кухня",
            "maintenance_date": "2027-03-01",
        }, headers=headers)
        self.assertEqual(updated.status_code, 200)
        self.assertEqual(updated.json()["room"], "Кухня")
        deleted = self.owner.delete(f"/api/v2/home/items/{created.json()['id']}", headers=headers)
        self.assertEqual(deleted.status_code, 204)
        invalid = self.owner.post("/api/v2/home/items", json={
            "item_name": "Неверная дата", "purchase_date": "31.12.2026",
        }, headers=headers)
        self.assertEqual(invalid.status_code, 422)
        compact_date = self.owner.post("/api/v2/home/items", json={
            "item_name": "Компактная дата", "purchase_date": "20261223",
        }, headers=headers)
        self.assertEqual(compact_date.status_code, 422)
        no_csrf = self.owner.post("/api/v2/home/items", json={"item_name": "No CSRF"})
        self.assertEqual(no_csrf.status_code, 403)

    def test_home_item_rejects_warranty_or_maintenance_before_purchase(self):
        headers = {"x-csrf-token": self._csrf(self.owner)}
        invalid_create = self.owner.post("/api/v2/home/items", json={
            "item_name": "Неверная гарантия", "purchase_date": "2026-06-01",
            "warranty_until": "2026-05-31",
        }, headers=headers)
        self.assertEqual(invalid_create.status_code, 422, invalid_create.text)

        created = self.owner.post("/api/v2/home/items", json={
            "item_name": "Существующая вещь", "purchase_date": "2026-06-01",
            "warranty_until": "2027-06-01", "maintenance_date": "2026-07-01",
        }, headers=headers)
        self.assertEqual(created.status_code, 201, created.text)
        item_id = created.json()["id"]
        invalid_patch = self.owner.patch(f"/api/v2/home/items/{item_id}", json={
            "warranty_until": "2026-05-01",
        }, headers=headers)
        self.assertEqual(invalid_patch.status_code, 422, invalid_patch.text)
        unchanged = self.owner.get("/api/v2/home/items").json()["items"][0]
        self.assertEqual(unchanged["warranty_until"], "2027-06-01")

    def test_patch_updates_only_supplied_fields_and_allows_clearing(self):
        headers = {"x-csrf-token": self._csrf(self.owner)}
        created = self.owner.post("/api/v2/home/items", json={
            "item_name": "Роутер", "room": "Кабинет", "brand_model": "AX-100",
            "serial_number": "SYNTH-ROUTER-01", "notes": "Установлен в шкафу",
        }, headers=headers)
        self.assertEqual(created.status_code, 201, created.text)
        item_id = created.json()["id"]

        updated = self.owner.patch(f"/api/v2/home/items/{item_id}", json={
            "room": "Гостиная", "notes": "",
        }, headers=headers)
        self.assertEqual(updated.status_code, 200, updated.text)
        self.assertEqual(updated.json()["room"], "Гостиная")
        self.assertEqual(updated.json()["notes"], "")
        self.assertEqual(updated.json()["item_name"], "Роутер")
        self.assertEqual(updated.json()["brand_model"], "AX-100")
        self.assertEqual(updated.json()["serial_number"], "SYNTH-ROUTER-01")

        empty = self.owner.patch(f"/api/v2/home/items/{item_id}", json={}, headers=headers)
        self.assertEqual(empty.status_code, 422)
        null_value = self.owner.patch(f"/api/v2/home/items/{item_id}", json={"room": None}, headers=headers)
        self.assertEqual(null_value.status_code, 422)

    def test_reminders_include_recently_overdue_and_upcoming_but_respect_visibility(self):
        headers = {"x-csrf-token": self._csrf(self.owner)}
        today = date.today()
        records = [
            {"item_name": "Фильтр", "maintenance_date": (today - timedelta(days=5)).isoformat(), "is_shared": True},
            {"item_name": "Холодильник", "warranty_until": today.isoformat(), "is_shared": True},
            {"item_name": "Стиральная машина", "maintenance_date": (today + timedelta(days=20)).isoformat(), "is_shared": True},
            {"item_name": "Старый кондиционер", "warranty_until": (today - timedelta(days=60)).isoformat(), "is_shared": True},
            {"item_name": "Личный ноутбук", "maintenance_date": (today - timedelta(days=2)).isoformat(), "is_shared": False},
        ]
        for record in records:
            response = self.owner.post("/api/v2/home/items", json=record, headers=headers)
            self.assertEqual(response.status_code, 201, response.text)

        owner_items = self.owner.get("/api/v2/home/items/reminders").json()["items"]
        self.assertEqual({item["item_name"] for item in owner_items}, {
            "Фильтр", "Холодильник", "Стиральная машина", "Личный ноутбук",
        })
        overdue = next(item for item in owner_items if item["item_name"] == "Фильтр")
        self.assertTrue(overdue["is_overdue"])
        self.assertEqual(overdue["days_until"], -5)
        due_today = next(item for item in owner_items if item["item_name"] == "Холодильник")
        self.assertFalse(due_today["is_overdue"])
        self.assertEqual(due_today["days_until"], 0)

        member_items = self.member.get("/api/v2/home/items/reminders").json()["items"]
        self.assertEqual({item["item_name"] for item in member_items}, {
            "Фильтр", "Холодильник", "Стиральная машина",
        })


    def test_inventory_filters_search_notes_and_cyrillic_casefold(self):
        headers = {"x-csrf-token": self._csrf(self.owner)}
        created = self.owner.post("/api/v2/home/items", json={
            "item_name": "Пылесос", "category": "Бытовая техника",
            "room": "Кладовая", "notes": "Запасной HEPA фильтр", "is_shared": True,
        }, headers=headers)
        self.assertEqual(created.status_code, 201, created.text)
        self.assertEqual(len(self.owner.get("/api/v2/home/items?q=hepa").json()["items"]), 1)
        self.assertEqual(len(self.member.get("/api/v2/home/items?category=ТЕХНИКА&room=кладовая&shared=true").json()["items"]), 1)
        self.assertEqual(self.member.get("/api/v2/home/items?shared=false").json()["items"], [])

    def test_user_without_family_can_create_personal_item(self):
        response = self.outsider.post("/api/v2/home/items", json={"item_name": "Personal item"},
                                      headers={"x-csrf-token": self._csrf(self.outsider)})
        self.assertEqual(response.status_code, 201, response.text)
        self.assertEqual([item["item_name"] for item in self.outsider.get("/api/v2/home/items").json()["items"]],
                         ["Personal item"])

    def test_reminder_horizon_can_be_adjusted(self):
        headers = {"x-csrf-token": self._csrf(self.owner)}
        today = date.today()
        for name, days in (("Soon", 10), ("Later", 50)):
            response = self.owner.post("/api/v2/home/items", json={
                "item_name": name,
                "maintenance_date": (today + timedelta(days=days)).isoformat(),
                "is_shared": True,
            }, headers=headers)
            self.assertEqual(response.status_code, 201, response.text)
        short = self.owner.get("/api/v2/home/items/reminders?days_after=30").json()["items"]
        long = self.owner.get("/api/v2/home/items/reminders?days_after=60").json()["items"]
        self.assertEqual({item["item_name"] for item in short}, {"Soon"})
        self.assertEqual({item["item_name"] for item in long}, {"Soon", "Later"})
        self.assertEqual(self.owner.get("/api/v2/home/items/reminders?days_after=500").status_code, 422)


    def test_home_item_expense_history_is_shared_and_family_isolated(self):
        headers = {"x-csrf-token": self._csrf(self.owner)}
        created = self.owner.post("/api/v2/home/items", json={
            "item_name": "Холодильник", "is_shared": True,
        }, headers=headers)
        self.assertEqual(created.status_code, 201, created.text)
        item_id = created.json()["id"]
        payload = {
            "expense_type": "purchase", "title": "Покупка холодильника",
            "amount": "84990.00", "occurred_on": "2026-12-01",
            "notes": "Гарантия 2 года",
        }
        added = self.member.post(f"/api/v2/home/items/{item_id}/expenses", json=payload,
                                 headers={"x-csrf-token": self._csrf(self.member)})
        self.assertEqual(added.status_code, 201, added.text)
        self.assertEqual(added.json()["amount"], "84990.00")
        listed = self.owner.get(f"/api/v2/home/items/{item_id}/expenses")
        self.assertEqual(listed.status_code, 200)
        self.assertEqual(len(listed.json()["items"]), 1)
        self.assertEqual(listed.json()["items"][0]["title"], "Покупка холодильника")
        self.assertEqual(self.outsider.get(f"/api/v2/home/items/{item_id}/expenses").status_code, 404)

    def test_home_item_expense_validation_and_delete_permissions(self):
        headers = {"x-csrf-token": self._csrf(self.owner)}
        created = self.owner.post("/api/v2/home/items", json={
            "item_name": "Стиральная машина", "is_shared": True,
        }, headers=headers)
        item_id = created.json()["id"]
        invalid = self.member.post(f"/api/v2/home/items/{item_id}/expenses", json={
            "expense_type": "repair", "title": "Ремонт", "amount": "12.345",
            "occurred_on": "2026-12-01",
        }, headers={"x-csrf-token": self._csrf(self.member)})
        self.assertEqual(invalid.status_code, 422)
        future = self.member.post(f"/api/v2/home/items/{item_id}/expenses", json={
            "expense_type": "repair", "title": "Будущий ремонт", "amount": "4500",
            "occurred_on": (date.today() + timedelta(days=1)).isoformat(),
        }, headers={"x-csrf-token": self._csrf(self.member)})
        self.assertEqual(future.status_code, 422)
        added = self.member.post(f"/api/v2/home/items/{item_id}/expenses", json={
            "expense_type": "repair", "title": "Замена насоса", "amount": "4500",
            "occurred_on": "2026-12-02",
        }, headers={"x-csrf-token": self._csrf(self.member)})
        expense_id = added.json()["id"]
        removed_by_admin = self.owner.delete(f"/api/v2/home/items/{item_id}/expenses/{expense_id}",
                                              headers={"x-csrf-token": self._csrf(self.owner)})
        self.assertEqual(removed_by_admin.status_code, 204)
        owner_expense = self.owner.post(f"/api/v2/home/items/{item_id}/expenses", json={
            "expense_type": "maintenance", "title": "Плановое обслуживание",
            "amount": "900", "occurred_on": "2026-12-03",
        }, headers={"x-csrf-token": self._csrf(self.owner)})
        owner_expense_id = owner_expense.json()["id"]
        denied = self.member.delete(f"/api/v2/home/items/{item_id}/expenses/{owner_expense_id}",
                                    headers={"x-csrf-token": self._csrf(self.member)})
        self.assertEqual(denied.status_code, 403)
        removed = self.owner.delete(f"/api/v2/home/items/{item_id}/expenses/{owner_expense_id}",
                                    headers={"x-csrf-token": self._csrf(self.owner)})
        self.assertEqual(removed.status_code, 204)
        self.assertEqual(self.owner.get(f"/api/v2/home/items/{item_id}/expenses").json()["items"], [])

    def test_private_home_item_expenses_are_not_visible_to_other_family_members(self):
        created = self.owner.post("/api/v2/home/items", json={
            "item_name": "Личный ноутбук", "is_shared": False,
        }, headers={"x-csrf-token": self._csrf(self.owner)})
        item_id = created.json()["id"]
        self.assertEqual(self.member.get(f"/api/v2/home/items/{item_id}/expenses").status_code, 404)


    def test_standalone_home_items_can_be_shared_with_invited_users(self):
        headers = {"x-csrf-token": self._csrf(self.outsider)}
        rejected_create = self.outsider.post("/api/v2/home/items", json={
            "item_name": "Не должна стать общей", "is_shared": True,
        }, headers=headers)
        self.assertEqual(rejected_create.status_code, 201, rejected_create.text)
        self.assertTrue(rejected_create.json()["is_shared"])

        created = self.outsider.post("/api/v2/home/items", json={
            "item_name": "Личная вещь",
        }, headers=headers)
        self.assertEqual(created.status_code, 201, created.text)
        rejected_update = self.outsider.patch(
            f"/api/v2/home/items/{created.json()['id']}",
            json={"is_shared": True}, headers=headers,
        )
        self.assertEqual(rejected_update.status_code, 200, rejected_update.text)
        self.assertTrue(rejected_update.json()["is_shared"])
        visible = self.outsider.get("/api/v2/home/items").json()["items"]
        self.assertEqual(len(visible), 2)
        self.assertTrue(any(item["is_shared"] for item in visible))


if __name__ == "__main__":
    unittest.main()
