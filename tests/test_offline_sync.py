import os
import unittest
import uuid

os.environ.setdefault("SESSION_SECRET", "offline-sync-test-session-secret")
os.environ.setdefault("VOICE_UPLOAD_DIR", "/tmp/family-center-offline-sync-test-voice")

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from starlette.testclient import TestClient

from app import database, models
from app.main import app, make_session_cookie


class OfflineBudgetSyncTests(unittest.TestCase):
    """Server-side contract tests for the financial offline queue."""

    @classmethod
    def setUpClass(cls):
        cls.engine = create_engine(
            "sqlite://",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
        cls.SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=cls.engine)
        cls.original_session_local = database.SessionLocal
        database.SessionLocal = cls.SessionLocal
        app.dependency_overrides[database.get_db] = cls.override_get_db
        cls.client = TestClient(app)

    @classmethod
    def tearDownClass(cls):
        app.dependency_overrides.pop(database.get_db, None)
        database.SessionLocal = cls.original_session_local
        cls.engine.dispose()

    @classmethod
    def override_get_db(cls):
        db = cls.SessionLocal()
        try:
            yield db
        finally:
            db.close()

    def setUp(self):
        models.Base.metadata.drop_all(bind=self.engine)
        models.Base.metadata.create_all(bind=self.engine)
        with self.SessionLocal() as db:
            family_a = models.Family(name="Offline Family A", invite_code="offline-a", current_period="Current")
            family_b = models.Family(name="Offline Family B", invite_code="offline-b", current_period="Current")
            db.add_all([family_a, family_b])
            db.flush()
            self.family_a_id = family_a.id
            self.family_b_id = family_b.id

            user_a = models.User(
                username="offline-a", display_name="Offline A",
                hashed_password="unused", family_id=family_a.id,
                show_budget=True,
            )
            user_b = models.User(
                username="offline-b", display_name="Offline B",
                hashed_password="unused", family_id=family_a.id,
                show_budget=True,
            )
            foreign_user = models.User(
                username="offline-foreign", display_name="Offline Foreign",
                hashed_password="unused", family_id=family_b.id,
                show_budget=True,
            )
            db.add_all([user_a, user_b, foreign_user])
            db.flush()
            self.user_a_id = user_a.id
            self.user_b_id = user_b.id
            self.foreign_user_id = foreign_user.id
            db.add_all([
                models.Category(family_id=family_a.id, name="Food", t_type="expense"),
                models.Category(family_id=family_a.id, name="Salary", t_type="income"),
                models.Category(family_id=family_b.id, name="Food", t_type="expense"),
            ])
            db.commit()

        self.client.cookies.clear()
        self.login_as(self.user_a_id)

    def login_as(self, user_id):
        self.client.cookies.set("user_id", make_session_cookie(user_id))

    def payload(self, operation_key=None, **overrides):
        result = {
            "type": "expense",
            "category": "Food",
            "amount": 1250.50,
            "comment": "Offline purchase",
            "is_personal": False,
            "operation_key": operation_key or str(uuid.uuid4()),
            "expected_period_label": "Current",
            "expected_user_id": self.user_a_id,
            "expected_family_id": self.family_a_id,
        }
        result.update(overrides)
        return result

    def _shopping_base_state(self, item):
        return {
            "name": item.name or "", "store_name": item.store_name or "Любой",
            "weight": item.weight or "", "max_price": float(item.max_price or 0),
            "product_url": item.product_url or "", "is_bought": bool(item.is_bought),
            "is_base_basket": bool(item.is_base_basket),
            "actual_price": float(item.actual_price or 0), "last_price": float(item.last_price or 0),
            "price_weight": item.price_weight or "",
        }

    def _shopping_operation(self, operation_type, **fields):
        payload = {
            "type": operation_type, "operation_key": str(uuid.uuid4()),
            "expected_user_id": self.user_a_id, "expected_family_id": self.family_a_id,
        }
        payload.update(fields)
        return payload

    def test_offline_shopping_add_is_idempotent_and_family_scoped(self):
        payload = self._shopping_operation(
            "add", name="Молоко", store_name="Пятёрочка", weight="1 л",
            max_price=120, product_url="https://example.com/milk",
        )
        first = self.client.post("/api/offline/shopping/operation", json=payload)
        retry = self.client.post("/api/offline/shopping/operation", json=payload)
        self.assertEqual(first.status_code, 200)
        self.assertEqual(first.json()["status"], "applied")
        self.assertEqual(retry.json()["status"], "already_applied")
        with self.SessionLocal() as db:
            items = db.query(models.ShoppingItem).filter_by(family_id=self.family_a_id).all()
            self.assertEqual(len(items), 1)
            self.assertEqual(items[0].name, "Молоко")
            self.assertEqual(db.query(models.OfflineShoppingOperation).count(), 1)

    def test_concurrent_device_updates_are_serialized_and_stale_second_write_conflicts(self):
        import tempfile
        import threading
        from sqlalchemy import create_engine

        with tempfile.TemporaryDirectory(prefix="family-center-shopping-race-") as directory:
            engine = create_engine(
                "sqlite:///" + os.path.join(directory, "race.db"),
                connect_args={"check_same_thread": False, "timeout": 30},
            )
            with engine.begin() as connection:
                connection.exec_driver_sql("PRAGMA journal_mode=WAL")
                connection.exec_driver_sql("PRAGMA busy_timeout=30000")
            models.Base.metadata.create_all(bind=engine)
            RaceSession = sessionmaker(autocommit=False, autoflush=False, bind=engine)
            original_session_local = database.SessionLocal
            original_override = app.dependency_overrides.get(database.get_db)

            def override_race_db():
                db = RaceSession()
                try:
                    yield db
                finally:
                    db.close()

            try:
                database.SessionLocal = RaceSession
                app.dependency_overrides[database.get_db] = override_race_db
                with RaceSession() as db:
                    family = models.Family(
                        name="Concurrent Shopping Family",
                        invite_code="concurrent-shopping",
                        current_period="Current",
                    )
                    db.add(family)
                    db.flush()
                    user = models.User(
                        username="concurrent-shopping-user",
                        display_name="Concurrent Shopping",
                        hashed_password="unused",
                        family_id=family.id,
                        show_budget=True,
                        show_shopping=True,
                    )
                    db.add(user)
                    db.flush()
                    item = models.ShoppingItem(
                        family_id=family.id, name="Яблоки", store_name="Любой",
                        weight="1 кг", max_price=100, actual_price=0,
                        is_bought=False, is_base_basket=False,
                    )
                    db.add(item)
                    db.commit()
                    user_id, family_id, item_id = user.id, family.id, item.id

                base_state = {
                    "name": "Яблоки", "store_name": "Любой", "weight": "1 кг",
                    "max_price": 100.0, "product_url": "", "is_bought": False,
                    "is_base_basket": False, "actual_price": 0.0,
                    "last_price": 0.0, "price_weight": "",
                }
                barrier = threading.Barrier(2)
                results = []
                result_lock = threading.Lock()

                def send_update(new_weight):
                    with TestClient(app) as client:
                        client.cookies.set("user_id", make_session_cookie(user_id))
                        payload = {
                            "type": "update", "operation_key": str(uuid.uuid4()),
                            "expected_user_id": user_id, "expected_family_id": family_id,
                            "item_id": item_id, "base_state": base_state,
                            "changes": {"name": "Яблоки", "weight": new_weight, "max_price": 100},
                        }
                        barrier.wait(timeout=10)
                        response = client.post("/api/offline/shopping/operation", json=payload)
                        with result_lock:
                            results.append((response.status_code, response.json()))

                threads = [
                    threading.Thread(target=send_update, args=("2 кг",)),
                    threading.Thread(target=send_update, args=("3 кг",)),
                ]
                for thread in threads:
                    thread.start()
                for thread in threads:
                    thread.join(timeout=20)
                self.assertTrue(all(not thread.is_alive() for thread in threads), "Concurrent requests did not finish")
                self.assertEqual(sorted(status for status, _ in results), [200, 409])
                self.assertEqual(sum(body.get("error") == "shopping_item_conflict" for _, body in results), 1)
                with RaceSession() as db:
                    saved = db.query(models.ShoppingItem).filter_by(id=item_id).one()
                    self.assertIn(saved.weight, {"2 кг", "3 кг"})
                    self.assertEqual(db.query(models.OfflineShoppingOperation).count(), 1)
            finally:
                app.dependency_overrides.pop(database.get_db, None)
                if original_override is not None:
                    app.dependency_overrides[database.get_db] = original_override
                database.SessionLocal = original_session_local
                engine.dispose()

    def test_offline_shopping_rejects_reused_key_with_changed_payload(self):
        payload = self._shopping_operation("add", name="Хлеб", max_price=80)
        first = self.client.post("/api/offline/shopping/operation", json=payload)
        changed = dict(payload, name="Молоко")
        retry = self.client.post("/api/offline/shopping/operation", json=changed)
        self.assertEqual(first.status_code, 200)
        self.assertEqual(retry.status_code, 409)
        self.assertEqual(retry.json()["error"], "operation_key_conflict")
        with self.SessionLocal() as db:
            self.assertEqual(db.query(models.ShoppingItem).count(), 1)

    def test_offline_shopping_update_requires_matching_base_state_and_preserves_price_history(self):
        with self.SessionLocal() as db:
            item = models.ShoppingItem(
                family_id=self.family_a_id, name="Сыр", store_name="Любой",
                weight="200 г", max_price=250, actual_price=0,
                last_price=180, price_weight="200 г",
            )
            db.add(item)
            db.commit()
            item_id = item.id
            base_state = self._shopping_base_state(item)
        payload = self._shopping_operation(
            "update", item_id=item_id, base_state=base_state,
            changes={"name":"Сыр российский","store_name":"Пятёрочка","weight":"300 г","max_price":270,"actual_price":0,"product_url":""},
        )
        response = self.client.post("/api/offline/shopping/operation", json=payload)
        self.assertEqual(response.status_code, 200)
        with self.SessionLocal() as db:
            saved = db.query(models.ShoppingItem).filter_by(id=item_id).one()
            self.assertEqual(saved.name, "Сыр российский")
            self.assertEqual(saved.last_price, 180)
            self.assertEqual(saved.price_weight, "200 г")

    def test_offline_shopping_stale_update_conflicts_without_overwriting_other_member_change(self):
        with self.SessionLocal() as db:
            item = models.ShoppingItem(family_id=self.family_a_id, name="Яблоки", weight="1 кг")
            db.add(item)
            db.commit()
            item_id = item.id
            stale_base = self._shopping_base_state(item)
            item.weight = "2 кг"
            db.commit()
        payload = self._shopping_operation(
            "update", item_id=item_id, base_state=stale_base,
            changes={"name":"Яблоки","weight":"3 кг"},
        )
        response = self.client.post("/api/offline/shopping/operation", json=payload)
        self.assertEqual(response.status_code, 409)
        self.assertEqual(response.json()["error"], "shopping_item_conflict")
        with self.SessionLocal() as db:
            self.assertEqual(db.query(models.ShoppingItem).filter_by(id=item_id).one().weight, "2 кг")
            self.assertEqual(db.query(models.OfflineShoppingOperation).count(), 0)

    def test_offline_shopping_set_bought_is_replay_safe_and_does_not_create_budget_spend(self):
        with self.SessionLocal() as db:
            item = models.ShoppingItem(
                family_id=self.family_a_id, name="Кофе", weight="250 г",
                last_price=350, price_weight="250 г", actual_price=0,
            )
            db.add(item)
            db.commit()
            item_id = item.id
            base_state = self._shopping_base_state(item)
        payload = self._shopping_operation(
            "set_bought", item_id=item_id, base_state=base_state, is_bought=True,
        )
        first = self.client.post("/api/offline/shopping/operation", json=payload)
        retry = self.client.post("/api/offline/shopping/operation", json=payload)
        self.assertEqual(first.status_code, 200)
        self.assertEqual(retry.json()["status"], "already_applied")
        with self.SessionLocal() as db:
            saved = db.query(models.ShoppingItem).filter_by(id=item_id).one()
            self.assertTrue(saved.is_bought)
            self.assertIsNotNone(saved.bought_at)
            self.assertEqual(saved.last_price, 350)
            self.assertEqual(saved.price_weight, "250 г")
            self.assertEqual(db.query(models.Transaction).count(), 0)
            self.assertEqual(db.query(models.PurchaseReceipt).count(), 0)

    def test_offline_store_add_rename_delete_are_replay_safe_and_family_scoped(self):
        add_payload = self._shopping_operation("store_add", name="Магазин у дома")
        added = self.client.post("/api/offline/shopping/operation", json=add_payload)
        replay = self.client.post("/api/offline/shopping/operation", json=add_payload)
        self.assertEqual(added.status_code, 200)
        self.assertEqual(replay.json()["status"], "already_applied")
        store_id = added.json()["store_id"]
        with self.SessionLocal() as db:
            db.add(models.ShoppingItem(family_id=self.family_a_id, name="Хлеб", store_name="Магазин у дома"))
            db.commit()
            foreign_store = models.Store(family_id=self.family_b_id, name="Чужой магазин")
            db.add(foreign_store)
            db.commit()
            foreign_store_id = foreign_store.id
        rename_payload = self._shopping_operation(
            "store_rename", store_id=store_id, base_state={"name": "Магазин у дома"}, name="Новый магазин",
        )
        renamed = self.client.post("/api/offline/shopping/operation", json=rename_payload)
        self.assertEqual(renamed.status_code, 200)
        with self.SessionLocal() as db:
            self.assertEqual(db.query(models.ShoppingItem).filter_by(family_id=self.family_a_id).one().store_name, "Новый магазин")
        delete_payload = self._shopping_operation(
            "store_delete", store_id=store_id, base_state={"name": "Новый магазин"},
        )
        deleted = self.client.post("/api/offline/shopping/operation", json=delete_payload)
        self.assertEqual(deleted.status_code, 200)
        with self.SessionLocal() as db:
            self.assertEqual(db.query(models.ShoppingItem).filter_by(family_id=self.family_a_id).one().store_name, "Любой")
        foreign_payload = self._shopping_operation(
            "store_delete", store_id=foreign_store_id, base_state={"name": "Чужой магазин"},
        )
        self.assertEqual(self.client.post("/api/offline/shopping/operation", json=foreign_payload).status_code, 404)

    def test_offline_store_rejects_duplicate_names_and_stale_rename(self):
        with self.SessionLocal() as db:
            store = models.Store(family_id=self.family_a_id, name="Пятёрочка")
            db.add(store)
            db.commit()
            store_id = store.id
        duplicate = self.client.post(
            "/api/offline/shopping/operation",
            json=self._shopping_operation("store_add", name="  ПЯТЁРОЧКА  "),
        )
        self.assertEqual(duplicate.status_code, 409)
        stale = self.client.post(
            "/api/offline/shopping/operation",
            json=self._shopping_operation(
                "store_rename", store_id=store_id, base_state={"name": "Старое имя"}, name="Новое имя",
            ),
        )
        self.assertEqual(stale.status_code, 409)
        self.assertEqual(stale.json()["error"], "shopping_store_conflict")
        self.assertEqual(stale.json()["current_state"], {"name": "Пятёрочка"})

    def test_offline_load_base_is_idempotent_and_deduplicates_by_normalized_name_and_store(self):
        with self.SessionLocal() as db:
            db.add_all([
                models.ShoppingItem(family_id=self.family_a_id, name="  Молоко ", store_name="Любой", is_base_basket=True),
                models.ShoppingItem(family_id=self.family_a_id, name="ХЛЕБ", store_name="Пятёрочка", is_base_basket=True),
                models.ShoppingItem(family_id=self.family_a_id, name="Хлеб", store_name="Пятёрочка", is_base_basket=False),
                models.ShoppingItem(family_id=self.family_b_id, name="Масло", store_name="Любой", is_base_basket=True),
            ])
            db.commit()
        payload = self._shopping_operation("load_base")
        first = self.client.post("/api/offline/shopping/operation", json=payload)
        retry = self.client.post("/api/offline/shopping/operation", json=payload)
        self.assertEqual(first.status_code, 200)
        self.assertEqual(first.json()["added_count"], 1)
        self.assertEqual(retry.json()["status"], "already_applied")
        with self.SessionLocal() as db:
            family_items = db.query(models.ShoppingItem).filter_by(
                family_id=self.family_a_id, is_base_basket=False,
            ).all()
            self.assertEqual(len(family_items), 2)
            self.assertEqual({item.name.strip() for item in family_items}, {"Хлеб", "Молоко"})
            self.assertEqual(db.query(models.ShoppingItem).filter_by(family_id=self.family_b_id).count(), 1)

    def test_offline_shopping_rejects_identity_mismatch_and_disabled_module(self):
        payload = self._shopping_operation("add", name="Чай")
        payload["expected_user_id"] = self.user_b_id
        mismatch = self.client.post("/api/offline/shopping/operation", json=payload)
        self.assertEqual(mismatch.status_code, 409)
        self.assertEqual(mismatch.json()["error"], "identity_mismatch")
        with self.SessionLocal() as db:
            user = db.query(models.User).filter_by(id=self.user_a_id).one()
            user.show_shopping = False
            db.commit()
        denied = self.client.post("/api/offline/shopping/operation", json=self._shopping_operation("add", name="Чай"))
        self.assertEqual(denied.status_code, 403)
        with self.SessionLocal() as db:
            self.assertEqual(db.query(models.ShoppingItem).count(), 0)

    def test_offline_shopping_cannot_mutate_foreign_family_or_spend_receipt_fund(self):
        with self.SessionLocal() as db:
            foreign = models.ShoppingItem(family_id=self.family_b_id, name="Чужой товар")
            db.add(foreign)
            db.commit()
            foreign_id = foreign.id
        payload = self._shopping_operation(
            "delete", item_id=foreign_id,
            base_state={"name":"Чужой товар","store_name":"Любой","weight":"","max_price":0.0,"product_url":"","is_bought":False,"is_base_basket":False,"actual_price":0.0,"last_price":0.0,"price_weight":""},
        )
        response = self.client.post("/api/offline/shopping/operation", json=payload)
        self.assertEqual(response.status_code, 404)
        self.assertEqual(self.client.post("/api/offline/shopping/operation", json=self._shopping_operation("close_receipt")).status_code, 400)
        with self.SessionLocal() as db:
            self.assertEqual(db.query(models.ShoppingItem).filter_by(id=foreign_id).count(), 1)
            self.assertEqual(db.query(models.PurchaseReceipt).count(), 0)

    def test_budget_operation_replay_after_success_creates_exactly_one_transaction(self):
        payload = self.payload()
        first = self.client.post("/api/offline/budget/transaction", json=payload)
        retry = self.client.post("/api/offline/budget/transaction", json=payload)

        self.assertEqual(first.status_code, 200)
        self.assertEqual(first.json()["status"], "applied")
        self.assertEqual(retry.status_code, 200)
        self.assertEqual(retry.json()["status"], "already_applied")
        with self.SessionLocal() as db:
            self.assertEqual(db.query(models.Transaction).count(), 1)
            self.assertEqual(db.query(models.BudgetOperation).count(), 1)

    def test_same_operation_key_with_changed_payload_never_creates_a_second_transaction(self):
        operation_key = str(uuid.uuid4())
        first = self.client.post(
            "/api/offline/budget/transaction",
            json=self.payload(operation_key=operation_key),
        )
        changed = self.client.post(
            "/api/offline/budget/transaction",
            json=self.payload(operation_key=operation_key, amount=99999, comment="Changed retry"),
        )

        self.assertEqual(first.status_code, 200)
        self.assertEqual(changed.status_code, 200)
        self.assertEqual(changed.json()["status"], "already_applied")
        with self.SessionLocal() as db:
            rows = db.query(models.Transaction).all()
            self.assertEqual(len(rows), 1)
            self.assertEqual(float(rows[0].amount), 1250.50)

    def test_offline_transaction_without_original_period_is_rejected(self):
        payload = self.payload()
        payload.pop("expected_period_label")
        response = self.client.post("/api/offline/budget/transaction", json=payload)

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json()["error"], "invalid_period_label")
        with self.SessionLocal() as db:
            self.assertEqual(db.query(models.Transaction).count(), 0)
            self.assertEqual(db.query(models.BudgetOperation).count(), 0)

    def test_offline_transaction_from_previous_budget_period_is_blocked(self):
        with self.SessionLocal() as db:
            family = db.query(models.Family).filter_by(id=self.family_a_id).one()
            family.current_period = "January"
            db.commit()

        response = self.client.post(
            "/api/offline/budget/transaction",
            json=self.payload(expected_period_label="December"),
        )

        self.assertEqual(response.status_code, 409)
        self.assertEqual(response.json()["error"], "budget_period_changed")
        with self.SessionLocal() as db:
            self.assertEqual(db.query(models.Transaction).count(), 0)
            self.assertEqual(db.query(models.BudgetOperation).count(), 0)

    def test_identity_change_blocks_queued_operation_before_any_financial_write(self):
        payload = self.payload()
        self.login_as(self.user_b_id)
        response = self.client.post("/api/offline/budget/transaction", json=payload)

        self.assertEqual(response.status_code, 409)
        self.assertEqual(response.json()["error"], "identity_mismatch")
        with self.SessionLocal() as db:
            self.assertEqual(db.query(models.Transaction).count(), 0)
            self.assertEqual(db.query(models.BudgetOperation).count(), 0)

    def test_operation_key_cannot_be_replayed_by_another_member_of_same_family(self):
        payload = self.payload()
        first = self.client.post("/api/offline/budget/transaction", json=payload)
        self.login_as(self.user_b_id)
        second = self.client.post(
            "/api/offline/budget/transaction",
            json=self.payload(
                operation_key=payload["operation_key"],
                expected_user_id=self.user_b_id,
            ),
        )

        self.assertEqual(first.status_code, 200)
        self.assertEqual(second.status_code, 409)
        self.assertEqual(second.json()["error"], "operation_key_conflict")
        with self.SessionLocal() as db:
            self.assertEqual(db.query(models.Transaction).count(), 1)

    def test_invalid_amount_and_unknown_category_do_not_claim_operation_key(self):
        invalid_amount = self.client.post(
            "/api/offline/budget/transaction",
            json=self.payload(amount=-1),
        )
        unknown_category = self.client.post(
            "/api/offline/budget/transaction",
            json=self.payload(category="Not in family categories"),
        )

        self.assertEqual(invalid_amount.status_code, 400)
        self.assertEqual(unknown_category.status_code, 422)
        with self.SessionLocal() as db:
            self.assertEqual(db.query(models.Transaction).count(), 0)
            self.assertEqual(db.query(models.BudgetOperation).count(), 0)

    def test_stale_offline_task_update_conflicts_even_if_boolean_state_matches_old_value(self):
        from datetime import datetime

        original_revision = datetime(2026, 12, 15, 12, 0, 0)
        newer_revision = datetime(2026, 12, 15, 12, 5, 0)
        item_id = self._create_task(is_done=False, updated_at=original_revision)
        with self.SessionLocal() as db:
            item = db.query(models.TaskItem).filter_by(id=item_id).one()
            # Another family member changed the task twice and returned it to the
            # original boolean state. The revision still proves the offline copy is stale.
            item.is_done = False
            item.updated_at = newer_revision
            db.commit()

        response = self.client.post("/api/offline/task-state", json={
            "action_id": str(uuid.uuid4()),
            "task_item_id": item_id,
            "base_is_done": False,
            "base_updated_at": original_revision.isoformat(),
            "is_done": True,
            "expected_user_id": self.user_a_id,
            "expected_family_id": self.family_a_id,
        })

        self.assertEqual(response.status_code, 409)
        self.assertEqual(response.json()["error"], "task_state_conflict")
        self.assertEqual(response.json()["current_updated_at"], newer_revision.isoformat())
        with self.SessionLocal() as db:
            self.assertFalse(db.query(models.TaskItem).filter_by(id=item_id).one().is_done)
            self.assertEqual(db.query(models.OfflineTaskOperation).count(), 0)

    def test_offline_task_update_succeeds_when_revision_is_unchanged(self):
        from datetime import datetime

        revision = datetime(2026, 12, 15, 12, 0, 0)
        item_id = self._create_task(is_done=False, updated_at=revision)
        response = self.client.post("/api/offline/task-state", json={
            "action_id": str(uuid.uuid4()),
            "task_item_id": item_id,
            "base_is_done": False,
            "base_updated_at": revision.isoformat(),
            "is_done": True,
            "expected_user_id": self.user_a_id,
            "expected_family_id": self.family_a_id,
        })

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "applied")
        with self.SessionLocal() as db:
            saved = db.query(models.TaskItem).filter_by(id=item_id).one()
            self.assertTrue(saved.is_done)
            self.assertNotEqual(saved.updated_at, revision)
            self.assertEqual(db.query(models.OfflineTaskOperation).count(), 1)

    def _create_task(self, is_done, updated_at=None):
        with self.SessionLocal() as db:
            item = models.TaskItem(
                family_id=self.family_a_id,
                owner_id=self.user_a_id,
                title="Offline conflict task",
                is_shared=True,
                is_done=is_done,
                updated_at=updated_at,
            )
            db.add(item)
            db.commit()
            return item.id

    def test_budget_snapshot_separates_shared_and_personal_transactions(self):
        with self.SessionLocal() as db:
            db.add_all([
                models.Transaction(
                    family_id=self.family_a_id, user_id=self.user_a_id,
                    author_name="Offline A", type="expense", category="Food",
                    amount=100, is_personal=False, period_label="Current",
                ),
                models.Transaction(
                    family_id=self.family_a_id, user_id=self.user_a_id,
                    author_name="Offline A", type="expense", category="Food",
                    amount=200, is_personal=True, period_label="Current",
                ),
                models.Transaction(
                    family_id=self.family_a_id, user_id=self.user_b_id,
                    author_name="Offline B", type="expense", category="Food",
                    amount=300, is_personal=True, period_label="Current",
                ),
            ])
            family = db.query(models.Family).filter_by(id=self.family_a_id).one()
            family.current_period = "Current"
            db.commit()

        shared = self.client.get("/api/offline/budget")
        personal = self.client.get("/api/offline/budget?b_mode=personal")

        self.assertEqual(shared.status_code, 200)
        self.assertEqual(personal.status_code, 200)
        self.assertEqual([row["amount"] for row in shared.json()["transactions"]], [100.0])
        self.assertEqual([row["amount"] for row in personal.json()["transactions"]], [200.0])

    def test_budget_snapshot_is_private_and_requires_authenticated_budget_access(self):
        response = self.client.get("/api/offline/budget")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.headers.get("cache-control"), "no-store, private")

        self.client.cookies.clear()
        denied = self.client.get("/api/offline/budget")
        self.assertEqual(denied.status_code, 401)
        self.assertEqual(denied.headers.get("cache-control"), "no-store, private")

        self.login_as(self.user_a_id)
        with self.SessionLocal() as db:
            user = db.query(models.User).filter_by(id=self.user_a_id).one()
            user.show_budget = False
            db.commit()
        forbidden = self.client.post(
            "/api/offline/budget/transaction",
            json=self.payload(),
        )
        self.assertEqual(forbidden.status_code, 403)
        with self.SessionLocal() as db:
            self.assertEqual(db.query(models.Transaction).count(), 0)


if __name__ == "__main__":
    unittest.main()
