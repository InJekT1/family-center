import unittest
from datetime import datetime

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.v2.core.config import Settings
from app.v2.core.database import Base, build_engine, build_session_factory
from app.v2.core.passwords import hash_password
from app.v2.main import create_app
from app.v2.modules.family.models import Family
from app.v2.modules.identity.models import User
from app.v2.modules.shopping.models import ShoppingItem


class V2ShoppingApiTests(unittest.TestCase):
    def setUp(self):
        self.engine = build_engine("sqlite://")
        Base.metadata.create_all(self.engine)
        self.factory = build_session_factory(self.engine)
        with Session(self.engine) as db:
            family = Family(name="Семья А", invite_code="shopping-family-a")
            other = Family(name="Семья Б", invite_code="shopping-family-b")
            db.add_all([family, other])
            db.flush()
            self.family_id = family.id
            user = User(
                id=1, username="shopper", display_name="Покупатель",
                hashed_password=hash_password("family password"), family_id=family.id,
            )
            db.add_all([
                user,
                User(
                    id=2, username="solo-shopper", display_name="Личный пользователь",
                    hashed_password=hash_password("family password"), family_id=None,
                ),
            ])
            db.flush()
            foreign = ShoppingItem(
                family_id=other.id, created_by=user.id, title="Чужой товар",
                is_purchased=True, purchased_at=datetime.utcnow(),
            )
            db.add(foreign)
            db.commit()
            self.foreign_item_id = foreign.id
        settings = Settings(
            session_secret="shopping-test-secret-more-than-32-bytes",
            database_url="sqlite://",
            cookie_secure=False,
        )
        self.client = TestClient(create_app(settings, session_factory=self.factory))
        csrf = self.client.get("/api/v2/auth/csrf").json()["csrf_token"]
        login = self.client.post(
            "/api/v2/auth/login",
            json={"username": "shopper", "password": "family password"},
            headers={"x-csrf-token": csrf},
        )
        self.assertEqual(login.status_code, 200)
        self.csrf = csrf

    def tearDown(self):
        self.client.close()
        self.engine.dispose()

    def headers(self):
        return {"x-csrf-token": self.csrf}


    def test_standalone_user_can_manage_private_shopping_stores_suggestions_and_receipts(self):
        solo = TestClient(create_app(
            Settings(session_secret="shopping-solo-test-secret-more-than-32-bytes",
                     database_url="sqlite://", cookie_secure=False),
            session_factory=self.factory,
        ))
        try:
            csrf = solo.get("/api/v2/auth/csrf").json()["csrf_token"]
            login = solo.post("/api/v2/auth/login",
                json={"username": "solo-shopper", "password": "family password"},
                headers={"x-csrf-token": csrf})
            self.assertEqual(login.status_code, 200, login.text)
            headers = {"x-csrf-token": csrf}

            created = solo.post("/api/v2/shopping/items",
                json={"title": "Молоко"}, headers=headers)
            self.assertEqual(created.status_code, 201, created.text)
            self.assertIsNone(created.json().get("family_id"))
            self.assertEqual(len(solo.get("/api/v2/shopping/items").json()["items"]), 1)

            suggestions = solo.get("/api/v2/shopping/items/suggestions?q=м")
            self.assertEqual(suggestions.status_code, 200)
            self.assertIn("Молоко", suggestions.json()["items"])
            self.assertIn("Морковь", suggestions.json()["items"])

            store = solo.post("/api/v2/shopping/items/stores",
                json={"name": "  Магнит  "}, headers=headers)
            self.assertEqual(store.status_code, 201, store.text)
            store_id = store.json()["id"]
            dashboard = solo.get("/api/v2/dashboard/snapshot")
            self.assertEqual(dashboard.status_code, 200, dashboard.text)
            self.assertIn("Магнит", {row["store_name"] for row in dashboard.json()["shopping"]["stores"]})
            renamed = solo.patch(f"/api/v2/shopping/items/stores/{store_id}",
                json={"name": "Магнит у дома"}, headers=headers)
            self.assertEqual(renamed.status_code, 200)
            self.assertEqual(renamed.json()["store_name"], "Магнит у дома")
            self.assertEqual(solo.delete(f"/api/v2/shopping/items/stores/{store_id}",
                headers=headers).status_code, 204)

            checkout = solo.post("/api/v2/shopping/items/checkout",
                json={"store_name": "Магнит", "receipt_total": 250.00, "add_to_budget": False},
                headers=headers)
            self.assertEqual(checkout.status_code, 201, checkout.text)
            self.assertEqual(solo.get("/api/v2/shopping/items/receipts").json()["total"], 1)
            solo.post("/api/v2/shopping/items", json={"title": "Соль"}, headers=headers)

            blocked_budget = solo.post("/api/v2/shopping/items/checkout",
                json={"store_name": "Магнит", "receipt_total": 10.00, "add_to_budget": True},
                headers=headers)
            self.assertEqual(blocked_budget.status_code, 409)
            self.assertEqual(len(solo.get("/api/v2/shopping/items?include_purchased=false").json()["items"]), 1)
        finally:
            solo.close()

    def test_store_edits_change_active_items_without_rewriting_purchase_history(self):
        active = self.client.post("/api/v2/shopping/items", json={
            "title": "Активный товар", "store_name": "Магнит",
        }, headers=self.headers()).json()
        purchased = self.client.post("/api/v2/shopping/items", json={
            "title": "Купленный товар", "store_name": "Магнит",
        }, headers=self.headers()).json()
        self.client.patch(f"/api/v2/shopping/items/{purchased['id']}",
            json={"is_purchased": True}, headers=self.headers())

        stores = self.client.get("/api/v2/shopping/items/stores").json()["items"]
        store_id = next(item["id"] for item in stores if item["store_name"] == "Магнит")
        renamed = self.client.patch(f"/api/v2/shopping/items/stores/{store_id}",
            json={"name": "Магнит у дома"}, headers=self.headers())
        self.assertEqual(renamed.status_code, 200, renamed.text)

        items = {item["id"]: item for item in self.client.get(
            "/api/v2/shopping/items?include_purchased=true").json()["items"]}
        self.assertEqual(items[active["id"]]["store_name"], "Магнит у дома")
        self.assertEqual(items[purchased["id"]]["store_name"], "Магнит")

        deleted = self.client.delete(f"/api/v2/shopping/items/stores/{store_id}",
            headers=self.headers())
        self.assertEqual(deleted.status_code, 204)
        items = {item["id"]: item for item in self.client.get(
            "/api/v2/shopping/items?include_purchased=true").json()["items"]}
        self.assertEqual(items[active["id"]]["store_name"], "")
        self.assertEqual(items[purchased["id"]]["store_name"], "Магнит")

    def test_create_update_purchase_history_and_delete(self):
        created = self.client.post(
            "/api/v2/shopping/items",
            json={
                "title": "Молоко",
                "quantity": "2 л",
                "store_name": "Перекрёсток",
                "notes": "Безлактозное",
            },
            headers=self.headers(),
        )
        self.assertEqual(created.status_code, 201)
        item_id = created.json()["id"]
        self.assertEqual(created.json()["store_name"], "Перекрёсток")
        renamed_store_item = self.client.patch(
            f"/api/v2/shopping/items/{item_id}", json={"store_name": "Перекрёсток Экспресс"},
            headers=self.headers(),
        )
        self.assertEqual(renamed_store_item.status_code, 200)
        self.assertIn("Перекрёсток Экспресс", {
            store["store_name"] for store in self.client.get("/api/v2/shopping/items/stores").json()["items"]
        })

        dashboard = self.client.get("/api/v2/dashboard/snapshot")
        self.assertEqual(dashboard.status_code, 200)
        self.assertEqual(dashboard.json()["shopping"]["active_count"], 1)
        self.assertEqual(dashboard.json()["shopping"]["items"][0]["title"], "Молоко")

        purchased = self.client.patch(
            f"/api/v2/shopping/items/{item_id}",
            json={"is_purchased": True},
            headers=self.headers(),
        )
        self.assertTrue(purchased.json()["is_purchased"])
        self.assertIsNotNone(purchased.json()["purchased_at"])
        active = self.client.get("/api/v2/shopping/items?include_purchased=false")
        self.assertEqual(active.json()["items"], [])
        history = self.client.get("/api/v2/shopping/items")
        self.assertTrue(history.json()["items"][0]["is_purchased"])

        self.assertEqual(
            self.client.delete(
                f"/api/v2/shopping/items/{item_id}", headers=self.headers()
            ).status_code,
            204,
        )

    def test_store_summary_groups_active_and_purchased_items(self):
        first = self.client.post("/api/v2/shopping/items", json={"title": "Молоко", "store_name": "Магазин А"}, headers=self.headers())
        second = self.client.post("/api/v2/shopping/items", json={"title": "Хлеб", "store_name": "магазин а"}, headers=self.headers())
        third = self.client.post("/api/v2/shopping/items", json={"title": "Соль"}, headers=self.headers())
        self.assertEqual(first.status_code, 201)
        self.assertEqual(second.status_code, 201)
        self.assertEqual(third.status_code, 201)
        self.client.patch(f"/api/v2/shopping/items/{second.json()['id']}", json={"is_purchased": True}, headers=self.headers())
        rows = self.client.get("/api/v2/shopping/items/stores/summary").json()["items"]
        store = next(row for row in rows if row["store_name"] == "Магазин А")
        self.assertEqual(store["active_count"], 1)
        self.assertEqual(store["purchased_count"], 1)
        self.assertEqual(store["total_count"], 2)
        no_store = next(row for row in rows if row["store_name"] == "Без магазина")
        self.assertEqual(no_store["active_count"], 1)

    def test_store_summary_includes_latest_purchase_batch_metadata(self):
        older = self.client.post("/api/v2/shopping/items", json={"title": "Старый", "store_name": "Магазин"}, headers=self.headers()).json()
        newer_a = self.client.post("/api/v2/shopping/items", json={"title": "Новый 1", "store_name": "Магазин"}, headers=self.headers()).json()
        newer_b = self.client.post("/api/v2/shopping/items", json={"title": "Новый 2", "store_name": "магазин"}, headers=self.headers()).json()
        for item_id in (older["id"], newer_a["id"], newer_b["id"]):
            self.client.patch(f"/api/v2/shopping/items/{item_id}", json={"is_purchased": True}, headers=self.headers())
        with Session(self.engine) as db:
            rows = {item.id: item for item in db.query(ShoppingItem).filter(ShoppingItem.id.in_([older["id"], newer_a["id"], newer_b["id"]])).all()}
            rows[older["id"]].purchased_at = datetime(2026, 12, 1, 10, 0)
            rows[newer_a["id"]].purchased_at = datetime(2026, 12, 20, 10, 0)
            rows[newer_b["id"]].purchased_at = datetime(2026, 12, 20, 10, 5)
            db.commit()
        summary = self.client.get("/api/v2/shopping/items/stores/summary").json()["items"]
        store = next(row for row in summary if row["store_name"] == "Магазин")
        self.assertEqual(store["latest_purchase_at"], "2026-12-20T10:05:00")
        self.assertEqual(store["latest_purchase_count"], 2)

    def test_history_is_family_scoped_sorted_and_can_be_restored(self):
        older = self.client.post(
            "/api/v2/shopping/items", json={"title": "Сахар"}, headers=self.headers()
        )
        newer = self.client.post(
            "/api/v2/shopping/items", json={"title": "Кофе"}, headers=self.headers()
        )
        self.assertEqual(older.status_code, 201)
        self.assertEqual(newer.status_code, 201)
        for response in (older, newer):
            purchased = self.client.patch(
                f"/api/v2/shopping/items/{response.json()['id']}",
                json={"is_purchased": True}, headers=self.headers(),
            )
            self.assertEqual(purchased.status_code, 200)
        history = self.client.get("/api/v2/shopping/items/history?limit=1")
        self.assertEqual(history.status_code, 200)
        self.assertEqual(history.json()["total"], 2)
        self.assertEqual(len(history.json()["items"]), 1)
        self.assertEqual(history.json()["items"][0]["title"], "Кофе")
        self.assertEqual(
            self.client.get("/api/v2/shopping/items/history?limit=100").json()["total"], 2
        )
        item_id = history.json()["items"][0]["id"]
        restored = self.client.patch(
            f"/api/v2/shopping/items/{item_id}",
            json={"is_purchased": False}, headers=self.headers(),
        )
        self.assertFalse(restored.json()["is_purchased"])
        self.assertIsNone(restored.json()["purchased_at"])
        self.assertEqual(
            self.client.get("/api/v2/shopping/items/history").json()["total"], 1
        )
        self.assertEqual(
            self.client.get("/api/v2/shopping/items/history?limit=0").status_code, 422
        )

    def test_history_items_can_be_repeated_without_mutating_archived_rows(self):
        created = self.client.post("/api/v2/shopping/items", json={
            "title": "Корм", "quantity": "2 упаковки", "store_name": "Зоомагазин",
            "notes": "Привычный вариант",
        }, headers=self.headers())
        self.assertEqual(created.status_code, 201)
        original_id = created.json()["id"]
        self.client.patch(f"/api/v2/shopping/items/{original_id}", json={"is_purchased": True}, headers=self.headers())
        repeated = self.client.post("/api/v2/shopping/items/history/repeat",
            json={"item_ids": [original_id]}, headers=self.headers())
        self.assertEqual(repeated.status_code, 201, repeated.text)
        self.assertEqual(repeated.json()["created_count"], 1)
        clone = repeated.json()["items"][0]
        self.assertNotEqual(clone["id"], original_id)
        self.assertEqual(clone["title"], "Корм")
        self.assertEqual(clone["quantity"], "2 упаковки")
        self.assertEqual(clone["store_name"], "Зоомагазин")
        self.assertFalse(clone["is_purchased"])
        rows = self.client.get("/api/v2/shopping/items").json()["items"]
        original = next(row for row in rows if row["id"] == original_id)
        self.assertTrue(original["is_purchased"])
        self.assertEqual(self.client.get("/api/v2/shopping/items/history").json()["total"], 1)

    def test_repeat_rejects_foreign_or_active_items_atomically(self):
        active = self.client.post("/api/v2/shopping/items", json={"title": "Активный"}, headers=self.headers())
        response = self.client.post("/api/v2/shopping/items/history/repeat",
            json={"item_ids": [self.foreign_item_id, active.json()["id"]]}, headers=self.headers())
        self.assertEqual(response.status_code, 404)
        self.assertEqual(self.client.get("/api/v2/shopping/items?include_purchased=false").json()["items"][0]["title"], "Активный")

    def test_repeat_store_copies_all_matching_history_rows_without_touching_other_stores(self):
        created = []
        for title, store in (("Молоко", "Супермаркет"), ("Хлеб", "супермаркет"), ("Кофе", "Кофейня")):
            response = self.client.post("/api/v2/shopping/items", json={
                "title": title, "store_name": store, "quantity": "1",
            }, headers=self.headers())
            self.assertEqual(response.status_code, 201, response.text)
            created.append(response.json())
            self.client.patch(f"/api/v2/shopping/items/{response.json()['id']}",
                json={"is_purchased": True}, headers=self.headers())
        repeated = self.client.post("/api/v2/shopping/items/history/repeat-store",
            json={"store_name": " СУПЕРМАРКЕТ "}, headers=self.headers())
        self.assertEqual(repeated.status_code, 201, repeated.text)
        self.assertEqual(repeated.json()["created_count"], 2)
        self.assertEqual({row["title"] for row in repeated.json()["items"]}, {"Молоко", "Хлеб"})
        self.assertTrue(all(not row["is_purchased"] for row in repeated.json()["items"]))
        self.assertEqual(self.client.get("/api/v2/shopping/items/history").json()["total"], 3)
        missing = self.client.post("/api/v2/shopping/items/history/repeat-store",
            json={"store_name": "Несуществующий"}, headers=self.headers())
        self.assertEqual(missing.status_code, 404)

    def test_repeat_latest_store_copies_only_the_latest_purchase_day(self):
        created = []
        for title in ("Старое молоко", "Новый хлеб", "Новый сыр"):
            response = self.client.post("/api/v2/shopping/items", json={
                "title": title, "store_name": "Супермаркет", "quantity": "1",
            }, headers=self.headers())
            self.assertEqual(response.status_code, 201, response.text)
            created.append(response.json()["id"])
            self.client.patch(f"/api/v2/shopping/items/{response.json()['id']}",
                json={"is_purchased": True}, headers=self.headers())
        with Session(self.engine) as db:
            rows = {item.id: item for item in db.query(ShoppingItem).filter(ShoppingItem.id.in_(created)).all()}
            rows[created[0]].purchased_at = datetime(2026, 12, 1, 10, 0)
            rows[created[1]].purchased_at = datetime(2026, 12, 20, 10, 0)
            rows[created[2]].purchased_at = datetime(2026, 12, 20, 10, 5)
            db.commit()
        repeated = self.client.post("/api/v2/shopping/items/history/repeat-latest-store",
            json={"store_name": " СУПЕРМАРКЕТ "}, headers=self.headers())
        self.assertEqual(repeated.status_code, 201, repeated.text)
        self.assertEqual(repeated.json()["created_count"], 2)
        self.assertEqual({row["title"] for row in repeated.json()["items"]}, {"Новый хлеб", "Новый сыр"})
        self.assertTrue(all(not row["is_purchased"] for row in repeated.json()["items"]))
        self.assertEqual(self.client.get("/api/v2/shopping/items/history").json()["total"], 3)

    def test_repeat_purchase_date_copies_only_selected_day_and_store(self):
        created = []
        for title, store in (("Молоко", "А"), ("Хлеб", "Б"), ("Сыр", "А")):
            response = self.client.post("/api/v2/shopping/items", json={"title": title, "store_name": store}, headers=self.headers())
            self.assertEqual(response.status_code, 201, response.text)
            created.append(response.json()["id"])
            self.client.patch(f"/api/v2/shopping/items/{response.json()['id']}", json={"is_purchased": True}, headers=self.headers())
        with Session(self.engine) as db:
            rows = {item.id: item for item in db.query(ShoppingItem).filter(ShoppingItem.id.in_(created)).all()}
            rows[created[0]].purchased_at = datetime(2026, 12, 20, 10, 0)
            rows[created[1]].purchased_at = datetime(2026, 12, 20, 10, 5)
            rows[created[2]].purchased_at = datetime(2026, 12, 21, 10, 0)
            db.commit()
        repeated = self.client.post("/api/v2/shopping/items/history/repeat-date", json={"purchase_date": "2026-12-20", "store_name": "  А  "}, headers=self.headers())
        self.assertEqual(repeated.status_code, 201, repeated.text)
        self.assertEqual([row["title"] for row in repeated.json()["items"]], ["Молоко"])
        self.assertFalse(repeated.json()["items"][0]["is_purchased"])

    def test_patch_rejects_null_for_required_columns(self):
        created = self.client.post("/api/v2/shopping/items", json={"title": "Хлеб"}, headers=self.headers())
        self.assertEqual(created.status_code, 201)
        item_id = created.json()["id"]
        for field in ("title", "quantity", "store_name", "notes", "is_purchased"):
            response = self.client.patch(f"/api/v2/shopping/items/{item_id}", json={field: None}, headers=self.headers())
            self.assertEqual(response.status_code, 422, field)
        saved = self.client.get("/api/v2/shopping/items").json()["items"][0]
        self.assertEqual(saved["title"], "Хлеб")
        self.assertFalse(saved["is_purchased"])

    def test_family_isolation_and_validation(self):
        foreign = self.client.patch(
            f"/api/v2/shopping/items/{self.foreign_item_id}",
            json={"title": "Подмена"},
            headers=self.headers(),
        )
        self.assertEqual(foreign.status_code, 404)
        invalid = self.client.post(
            "/api/v2/shopping/items",
            json={"title": "   "},
            headers=self.headers(),
        )
        self.assertEqual(invalid.status_code, 422)

    def test_active_list_filters_by_text_and_store(self):
        for title, store, notes in (("Молоко", "Магазин А", "Безлактозное"),
                                    ("Хлеб", "Магазин Б", "Цельнозерновой"),
                                    ("Кофе", "Магазин А", "Зёрна")):
            response = self.client.post("/api/v2/shopping/items", json={
                "title": title, "store_name": store, "notes": notes,
            }, headers=self.headers())
            self.assertEqual(response.status_code, 201, response.text)
        by_store = self.client.get("/api/v2/shopping/items?store=Магазин%20А&include_purchased=false")
        self.assertEqual({item["title"] for item in by_store.json()["items"]}, {"Молоко", "Кофе"})
        by_text = self.client.get("/api/v2/shopping/items?q=цельнозерновой&include_purchased=false")
        self.assertEqual([item["title"] for item in by_text.json()["items"]], ["Хлеб"])
        combined = self.client.get("/api/v2/shopping/items?q=молоко&store=Магазин%20Б")
        self.assertEqual(combined.json()["items"], [])


    def test_dashboard_returns_all_active_items_and_purchase_all_handles_more_than_batch_limit(self):
        with Session(self.engine) as db:
            db.add_all([
                ShoppingItem(
                    family_id=self.family_id, created_by=1, title=f"Товар {index}",
                    is_purchased=False,
                )
                for index in range(105)
            ])
            db.commit()

        snapshot = self.client.get("/api/v2/dashboard/snapshot")
        self.assertEqual(snapshot.status_code, 200)
        self.assertEqual(snapshot.json()["shopping"]["active_count"], 105)
        self.assertEqual(len(snapshot.json()["shopping"]["items"]), 105)

        purchased = self.client.post(
            "/api/v2/shopping/items/purchase-all", headers=self.headers()
        )
        self.assertEqual(purchased.status_code, 200, purchased.text)
        self.assertEqual(purchased.json()["updated_count"], 105)
        self.assertEqual(self.client.get("/api/v2/shopping/items/history").json()["total"], 105)
        self.assertEqual(self.client.get("/api/v2/shopping/items?include_purchased=false").json()["items"], [])
        with Session(self.engine) as db:
            foreign = db.get(ShoppingItem, self.foreign_item_id)
            self.assertTrue(foreign.is_purchased)
            self.assertEqual(foreign.title, "Чужой товар")

    def test_dashboard_empty_state_ignores_family_metadata_without_user_content(self):
        empty = self.client.get("/api/v2/dashboard/snapshot").json()
        self.assertTrue(empty["empty_state"])
        created = self.client.post(
            "/api/v2/shopping/items", json={"title": "Первый товар"}, headers=self.headers()
        )
        self.assertEqual(created.status_code, 201)
        populated = self.client.get("/api/v2/dashboard/snapshot").json()
        self.assertFalse(populated["empty_state"])

    def test_batch_purchase_and_restore_are_atomic_and_family_scoped(self):
        first = self.client.post("/api/v2/shopping/items", json={"title": "Молоко"}, headers=self.headers()).json()
        second = self.client.post("/api/v2/shopping/items", json={"title": "Хлеб"}, headers=self.headers()).json()
        completed = self.client.post("/api/v2/shopping/items/purchase-batch", json={
            "item_ids": [first["id"], second["id"]], "is_purchased": True,
        }, headers=self.headers())
        self.assertEqual(completed.status_code, 200, completed.text)
        self.assertEqual(completed.json()["updated_count"], 2)
        self.assertEqual(self.client.get("/api/v2/shopping/items/history").json()["total"], 2)
        restored = self.client.post("/api/v2/shopping/items/purchase-batch", json={
            "item_ids": [first["id"], second["id"]], "is_purchased": False,
        }, headers=self.headers())
        self.assertEqual(restored.status_code, 200)
        self.assertEqual(self.client.get("/api/v2/shopping/items/history").json()["total"], 0)
        mixed = self.client.post("/api/v2/shopping/items/purchase-batch", json={
            "item_ids": [first["id"], self.foreign_item_id], "is_purchased": True,
        }, headers=self.headers())
        self.assertEqual(mixed.status_code, 404)
        current = self.client.get("/api/v2/shopping/items?include_purchased=false").json()["items"]
        self.assertEqual({row["id"] for row in current}, {first["id"], second["id"]})


    def test_checkout_creates_receipt_and_finance_expense_in_one_operation(self):
        first = self.client.post(
            "/api/v2/shopping/items",
            json={"title": "Молоко", "quantity": "2 л", "store_name": "Ашан"},
            headers=self.headers(),
        )
        second = self.client.post(
            "/api/v2/shopping/items",
            json={"title": "Хлеб", "store_name": "Ашан"},
            headers=self.headers(),
        )
        self.assertEqual(first.status_code, 201)
        self.assertEqual(second.status_code, 201)

        checkout = self.client.post(
            "/api/v2/shopping/items/checkout",
            json={"store_name": "Ашан", "receipt_total": 425.50, "add_to_budget": True},
            headers=self.headers(),
        )
        self.assertEqual(checkout.status_code, 201, checkout.text)
        receipt = checkout.json()
        self.assertEqual(receipt["total"], 425.50)
        self.assertEqual(receipt["paid_by_user_id"], self.client.get("/api/v2/auth/me").json()["user"]["id"])
        self.assertEqual(receipt["item_count"], 2)
        self.assertIsNotNone(receipt["finance_transaction_id"])

        detail = self.client.get(f"/api/v2/shopping/items/receipts/{receipt['id']}")
        self.assertEqual(detail.status_code, 200)
        self.assertEqual({item["title"] for item in detail.json()["items"]}, {"Молоко", "Хлеб"})
        self.assertTrue(all(item["is_purchased"] for item in detail.json()["items"]))

        receipts = self.client.get("/api/v2/shopping/items/receipts")
        self.assertEqual(receipts.status_code, 200)
        self.assertEqual(receipts.json()["total"], 1)
        self.assertEqual(receipts.json()["items"][0]["total"], 425.50)

        finance = self.client.get("/api/v2/finance/summary")
        self.assertEqual(finance.status_code, 200)
        self.assertEqual(finance.json()["expense"], 425.50)

        restored = self.client.patch(
            f"/api/v2/shopping/items/{first.json()['id']}",
            json={"is_purchased": False}, headers=self.headers(),
        )
        self.assertEqual(restored.status_code, 200)
        # Receipt lines are immutable snapshots; restoring a source item does not rewrite the old receipt.
        unchanged = self.client.get(f"/api/v2/shopping/items/receipts/{receipt['id']}").json()
        self.assertEqual(unchanged["item_count"], 2)
        self.assertEqual({item["title"] for item in unchanged["items"]}, {"Молоко", "Хлеб"})
        repeated = self.client.post(
            f"/api/v2/shopping/items/receipts/{receipt['id']}/repeat",
            headers=self.headers(),
        )
        self.assertEqual(repeated.status_code, 201)
        self.assertEqual(repeated.json()["created_count"], 2)
        active = self.client.get("/api/v2/shopping/items?include_purchased=false").json()["items"]
        self.assertEqual({item["title"] for item in active}, {"Молоко", "Хлеб"})

    def test_checkout_without_budget_still_saves_receipt_without_finance_entry(self):
        created = self.client.post(
            "/api/v2/shopping/items", json={"title": "Яблоки"}, headers=self.headers()
        )
        checkout = self.client.post(
            "/api/v2/shopping/items/checkout",
            json={"store_name": "Рынок", "receipt_total": 99.99, "add_to_budget": False},
            headers=self.headers(),
        )
        self.assertEqual(checkout.status_code, 201, checkout.text)
        self.assertIsNone(checkout.json()["finance_transaction_id"])
        self.assertEqual(checkout.json()["total"], 99.99)
        finance = self.client.get("/api/v2/finance/summary").json()
        self.assertEqual(finance["expense"], 0)

    def test_checkout_closed_finance_period_rolls_back_purchase_and_receipt(self):
        from app.v2.modules.finance.service import get_or_create_current_period
        with Session(self.engine) as db:
            user = db.query(User).filter(User.username == "shopper").one()
            period = get_or_create_current_period(db, user.family_id)
            period.status = "closed"
            db.commit()
        self.client.post(
            "/api/v2/shopping/items", json={"title": "Крупа"}, headers=self.headers()
        )
        checkout = self.client.post(
            "/api/v2/shopping/items/checkout",
            json={"receipt_total": 100, "add_to_budget": True},
            headers=self.headers(),
        )
        self.assertEqual(checkout.status_code, 409)
        active = self.client.get("/api/v2/shopping/items?include_purchased=false").json()["items"]
        self.assertEqual([item["title"] for item in active], ["Крупа"])
        self.assertEqual(self.client.get("/api/v2/shopping/items/receipts").json()["total"], 0)



    def test_checkout_closes_only_checked_items_and_leaves_unchecked_cart_items(self):
        checked_ids = []
        for title in ("Молоко", "Хлеб"):
            created = self.client.post(
                "/api/v2/shopping/items", json={"title": title, "store_name": "Магазин"},
                headers=self.headers(),
            )
            self.assertEqual(created.status_code, 201, created.text)
            item_id = created.json()["id"]
            checked_ids.append(item_id)
            marked = self.client.patch(
                f"/api/v2/shopping/items/{item_id}", json={"is_purchased": True},
                headers=self.headers(),
            )
            self.assertEqual(marked.status_code, 200, marked.text)

        untouched = self.client.post(
            "/api/v2/shopping/items", json={"title": "Яблоки"}, headers=self.headers()
        )
        self.assertEqual(untouched.status_code, 201, untouched.text)
        before_checkout = self.client.get("/api/v2/dashboard/snapshot").json()["shopping"]
        self.assertEqual(before_checkout["active_count"], 1)
        self.assertEqual({row["title"] for row in before_checkout["items"]}, {"Молоко", "Хлеб", "Яблоки"})

        checkout = self.client.post(
            "/api/v2/shopping/items/checkout",
            json={"store_name": "Магазин", "receipt_total": 321.50,
                  "add_to_budget": False, "item_ids": checked_ids},
            headers=self.headers(),
        )
        self.assertEqual(checkout.status_code, 201, checkout.text)
        self.assertEqual(checkout.json()["item_count"], 2)
        receipt = self.client.get(
            f"/api/v2/shopping/items/receipts/{checkout.json()['id']}"
        )
        self.assertEqual({row["title"] for row in receipt.json()["items"]}, {"Молоко", "Хлеб"})
        active = self.client.get(
            "/api/v2/shopping/items?include_purchased=false"
        ).json()["items"]
        self.assertEqual([row["title"] for row in active], ["Яблоки"])
        after_checkout = self.client.get("/api/v2/dashboard/snapshot").json()["shopping"]
        self.assertEqual([row["title"] for row in after_checkout["items"]], ["Яблоки"])
    def test_receipt_checkout_debits_selected_target_fund(self):
        income = self.client.post("/api/v2/finance/transactions", json={
            "entry_type": "income", "category": "Зарплата", "amount": 500,
        }, headers=self.headers())
        self.assertEqual(income.status_code, 201, income.text)
        funds = self.client.get("/api/v2/finance/accounts/shopping-funds")
        self.assertEqual(funds.status_code, 200, funds.text)
        products = next(row for row in funds.json()["items"] if row["name"] == "Продукты")
        topup = self.client.post(
            f"/api/v2/finance/accounts/shopping-funds/{products['id']}/topup",
            json={"action": "add", "amount": 200, "comment": "Пополнение"},
            headers=self.headers(),
        )
        self.assertEqual(topup.status_code, 200, topup.text)
        item = self.client.post("/api/v2/shopping/items", json={"title": "Молоко"}, headers=self.headers()).json()
        self.client.patch(f"/api/v2/shopping/items/{item['id']}", json={"is_purchased": True}, headers=self.headers())
        checkout = self.client.post("/api/v2/shopping/items/checkout", json={
            "receipt_total": 120, "add_to_budget": True,
            "fund_account_id": products["id"], "item_ids": [item["id"]],
        }, headers=self.headers())
        self.assertEqual(checkout.status_code, 201, checkout.text)
        refreshed = self.client.get("/api/v2/finance/accounts/shopping-funds").json()
        balance = next(row["balance"] for row in refreshed["items"] if row["name"] == "Продукты")
        self.assertEqual(balance, 80)
        summary = self.client.get("/api/v2/finance/summary").json()
        self.assertEqual(summary["income"], 500)
        self.assertEqual(summary["expense"], 120)
        self.assertEqual(refreshed["general_budget_balance"], 300)


    def test_checkout_insufficient_fund_rolls_back_receipt_expense_and_item_links(self):
        income = self.client.post("/api/v2/finance/transactions", json={
            "entry_type": "income", "category": "Зарплата", "amount": 200,
        }, headers=self.headers())
        self.assertEqual(income.status_code, 201, income.text)
        funds = self.client.get("/api/v2/finance/accounts/shopping-funds")
        self.assertEqual(funds.status_code, 200, funds.text)
        products = next(row for row in funds.json()["items"] if row["name"] == "Продукты")
        topup = self.client.post(
            f"/api/v2/finance/accounts/shopping-funds/{products['id']}/topup",
            json={"action": "add", "amount": 50, "comment": "Тестовый лимит"},
            headers=self.headers(),
        )
        self.assertEqual(topup.status_code, 200, topup.text)

        item = self.client.post(
            "/api/v2/shopping/items", json={"title": "Покупка дороже остатка"},
            headers=self.headers(),
        ).json()
        marked = self.client.patch(
            f"/api/v2/shopping/items/{item['id']}", json={"is_purchased": True},
            headers=self.headers(),
        )
        self.assertEqual(marked.status_code, 200, marked.text)
        expense_before = self.client.get("/api/v2/finance/summary").json()["expense"]
        receipts_before = self.client.get("/api/v2/shopping/items/receipts").json()["total"]

        checkout = self.client.post("/api/v2/shopping/items/checkout", json={
            "receipt_total": 120, "add_to_budget": True,
            "fund_account_id": products["id"], "item_ids": [item["id"]],
        }, headers=self.headers())
        self.assertEqual(checkout.status_code, 409, checkout.text)

        refreshed_funds = self.client.get("/api/v2/finance/accounts/shopping-funds").json()
        balance = next(row["balance"] for row in refreshed_funds["items"] if row["id"] == products["id"])
        self.assertEqual(balance, 50)
        self.assertEqual(
            self.client.get("/api/v2/finance/summary").json()["expense"], expense_before,
        )
        self.assertEqual(
            self.client.get("/api/v2/shopping/items/receipts").json()["total"], receipts_before,
        )
        current = self.client.get("/api/v2/shopping/items").json()["items"]
        unchanged = next(row for row in current if row["id"] == item["id"])
        self.assertTrue(unchanged["is_purchased"])
        self.assertIsNone(unchanged.get("receipt_id"))

    def test_standalone_user_can_top_up_and_spend_personal_shopping_fund(self):
        solo = TestClient(create_app(
            Settings(session_secret="shopping-solo-fund-secret-more-than-32-bytes",
                     database_url="sqlite://", cookie_secure=False),
            session_factory=self.factory,
        ))
        try:
            csrf = solo.get("/api/v2/auth/csrf").json()["csrf_token"]
            login = solo.post("/api/v2/auth/login",
                json={"username": "solo-shopper", "password": "family password"},
                headers={"x-csrf-token": csrf})
            self.assertEqual(login.status_code, 200, login.text)
            headers = {"x-csrf-token": csrf}
            funds = solo.get("/api/v2/finance/accounts/shopping-funds").json()["items"]
            products = next(row for row in funds if row["name"] == "Продукты")
            topup = solo.post(
                f"/api/v2/finance/accounts/shopping-funds/{products['id']}/topup",
                json={"action": "add", "amount": 400}, headers=headers,
            )
            self.assertEqual(topup.status_code, 200, topup.text)
            item = solo.post("/api/v2/shopping/items", json={"title": "Хлеб"}, headers=headers).json()
            solo.patch(f"/api/v2/shopping/items/{item['id']}",
                json={"is_purchased": True}, headers=headers)
            checkout = solo.post("/api/v2/shopping/items/checkout", json={
                "receipt_total": 120, "add_to_budget": False,
                "fund_account_id": products["id"], "item_ids": [item["id"]],
            }, headers=headers)
            self.assertEqual(checkout.status_code, 201, checkout.text)
            balance = next(row["balance"] for row in solo.get(
                "/api/v2/finance/accounts/shopping-funds"
            ).json()["items"] if row["name"] == "Продукты")
            self.assertEqual(balance, 280)
        finally:
            solo.close()



    def test_both_shopping_fund_topups_are_internal_transfers_not_budget_transactions(self):
        income = self.client.post("/api/v2/finance/transactions", json={
            "entry_type": "income", "category": "Зарплата", "amount": 1000,
        }, headers=self.headers())
        self.assertEqual(income.status_code, 201, income.text)
        funds = self.client.get("/api/v2/finance/accounts/shopping-funds").json()
        summary_before = self.client.get("/api/v2/finance/summary").json()
        source_id = next(
            row["id"] for row in self.client.get("/api/v2/finance/accounts").json()["items"]
            if row["name"] == "Общий бюджет"
        )

        for fund in funds["items"]:
            topup = self.client.post(
                f"/api/v2/finance/accounts/shopping-funds/{fund['id']}/topup",
                json={"action": "add", "amount": 100, "comment": "Проверка внутреннего перевода"},
                headers=self.headers(),
            )
            self.assertEqual(topup.status_code, 200, topup.text)
            transfer = topup.json()
            self.assertEqual(transfer["source_account_id"], source_id)
            self.assertEqual(transfer["destination_account_id"], fund["id"])
            self.assertEqual(transfer["amount"], 100)
            self.assertTrue(transfer.get("transfer_id"))

            source_history = self.client.get(
                f"/api/v2/finance/accounts/{source_id}/history"
            ).json()["items"]
            destination_history = self.client.get(
                f"/api/v2/finance/accounts/{fund['id']}/history"
            ).json()["items"]
            self.assertTrue(any(
                row["transfer_id"] == transfer["transfer_id"] and row["action"] == "subtract"
                for row in source_history
            ))
            self.assertTrue(any(
                row["transfer_id"] == transfer["transfer_id"] and row["action"] == "add"
                for row in destination_history
            ))
            summary_after = self.client.get("/api/v2/finance/summary").json()
            self.assertEqual(summary_after["income"], summary_before["income"])
            self.assertEqual(summary_after["expense"], summary_before["expense"])


if __name__ == "__main__":
    unittest.main()
