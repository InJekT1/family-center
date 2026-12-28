import unittest
from itertools import product
from types import SimpleNamespace

from fastapi import HTTPException
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.v2.core.workspaces import (
    MODULE_PERMISSION_FIELDS, WorkspaceContext, has_workspace_permission,
    require_module_access,
)
from app.v2.modules.family.models import WorkspaceAccess


class WorkspaceAccessDependencyTests(unittest.TestCase):
    def setUp(self):
        from app.v2.modules.family.models import Family
        from app.v2.modules.identity.models import User
        self.engine = create_engine("sqlite://")
        Family.__table__.create(self.engine)
        User.__table__.create(self.engine)
        WorkspaceAccess.__table__.create(self.engine)
        self.session_factory = sessionmaker(bind=self.engine, expire_on_commit=False)
        self.db = self.session_factory()
        self.db.add_all([
            User(id=10, username="workspace-owner", hashed_password="test-hash"),
            User(id=20, username="workspace-guest", hashed_password="test-hash"),
        ])
        self.db.commit()

    def tearDown(self):
        self.db.close()
        self.engine.dispose()

    def test_personal_workspace_is_default_and_needs_no_acl_row(self):
        dependency = require_module_access("finance", lambda: None)
        context = dependency(owner_id=None, user=SimpleNamespace(id=10), db=self.db)
        self.assertEqual(
            context,
            WorkspaceContext(
                owner_id=10, member_id=10, is_owner=True, module_name="finance"
            ),
        )

    def test_shared_workspace_requires_active_permission_for_requested_module(self):
        self.db.add(WorkspaceAccess(
            owner_id=10, member_id=20, can_recipes=True, can_finance=False,
            is_active=True,
        ))
        self.db.commit()

        recipes = require_module_access("recipes", lambda: None)
        context = recipes(owner_id=10, user=SimpleNamespace(id=20), db=self.db)
        self.assertEqual(context.owner_id, 10)
        self.assertEqual(context.member_id, 20)
        self.assertFalse(context.is_owner)

        finance = require_module_access("finance", lambda: None)
        with self.assertRaises(HTTPException) as raised:
            finance(owner_id=10, user=SimpleNamespace(id=20), db=self.db)
        self.assertEqual(raised.exception.status_code, 403)

    def test_unknown_workspace_is_not_disclosed_and_inactive_access_is_denied(self):
        self.db.add(WorkspaceAccess(
            owner_id=10, member_id=20, can_auto=True, is_active=False,
        ))
        self.db.commit()
        dependency = require_module_access("auto", lambda: None)
        with self.assertRaises(HTTPException) as raised:
            dependency(owner_id=10, user=SimpleNamespace(id=20), db=self.db)
        self.assertEqual(raised.exception.status_code, 404)

    def test_unknown_module_fails_at_dependency_construction(self):
        with self.assertRaises(ValueError):
            require_module_access("unregistered-module", lambda: None)


class WorkspaceAccessApiTests(unittest.TestCase):
    def setUp(self):
        from fastapi.testclient import TestClient
        from sqlalchemy.orm import Session
        from app.v2.core.config import Settings
        from app.v2.core.database import Base, build_engine, build_session_factory
        from app.v2.core.passwords import hash_password
        from app.v2.main import create_app
        from app.v2.modules.family.models import Family
        from app.v2.modules.identity.models import User

        self.engine = build_engine("sqlite://")
        Base.metadata.create_all(self.engine)
        self.factory = build_session_factory(self.engine)
        with Session(self.engine) as db:
            family = Family(name="Владелец", invite_code="workspace-owner-code")
            db.add(family)
            db.flush()
            db.add_all([
                User(id=101, username="workspace-owner", display_name="Владелец",
                     hashed_password=hash_password("workspace test password"), family_id=family.id,
                     is_admin=True),
                User(id=102, username="workspace-guest", display_name="Гость",
                     hashed_password=hash_password("workspace test password")),
                User(id=103, username="standalone-owner", display_name="Личный владелец",
                     hashed_password=hash_password("workspace test password")),
            ])
            db.commit()
        self.app = create_app(Settings(
            session_secret="workspace-api-test-secret-more-than-32-bytes",
            database_url="sqlite://", cookie_secure=False,
        ), session_factory=self.factory)
        self.client = TestClient(self.app)
        self.csrf = self._login(self.client, "workspace-owner")

    def _login(self, client, username):
        csrf = client.get("/api/v2/auth/csrf").json()["csrf_token"]
        response = client.post("/api/v2/auth/login", json={
            "username": username, "password": "workspace test password",
        }, headers={"x-csrf-token": csrf})
        self.assertEqual(response.status_code, 200, response.text)
        return csrf

    def tearDown(self):
        self.client.close()
        self.engine.dispose()

    def test_standalone_workspace_owner_can_invite_and_guest_can_select_workspace(self):
        personal_owner = self.client.__class__(self.app)
        try:
            csrf = self._login(personal_owner, "standalone-owner")
            response = personal_owner.post("/api/v2/workspaces/access", headers={
                "x-csrf-token": csrf,
            }, json={
                "username": "workspace-guest", "can_shopping": True,
            })
            self.assertEqual(response.status_code, 201, response.text)
            self.assertTrue(response.json()["can_shopping"])
            guest = self.client.__class__(self.app)
            try:
                self._login(guest, "workspace-guest")
                available = guest.get("/api/v2/workspaces")
                self.assertEqual(available.status_code, 200, available.text)
                self.assertIn(103, {item["owner_id"] for item in available.json()["available"]})
            finally:
                guest.close()
        finally:
            personal_owner.close()

    def test_owner_can_grant_and_revoke_individual_module_permissions(self):
        headers = {"x-csrf-token": self.csrf}
        granted = self.client.post("/api/v2/workspaces/access", headers=headers, json={
            "username": "workspace-guest", "can_recipes": True, "can_shopping": True,
        })
        self.assertEqual(granted.status_code, 201, granted.text)
        self.assertTrue(granted.json()["can_recipes"])
        self.assertFalse(granted.json()["can_finance"])

        guest = self.client.__class__(self.app)
        try:
            guest_csrf = self._login(guest, "workspace-guest")
            workspaces = guest.get("/api/v2/workspaces")
            self.assertEqual(workspaces.status_code, 200, workspaces.text)
            self.assertEqual(len(workspaces.json()["available"]), 1)
            self.assertEqual(workspaces.json()["available"][0]["owner_id"], 101)
            self.assertTrue(workspaces.json()["available"][0]["permissions"]["can_recipes"])
        finally:
            guest.close()

        updated = self.client.patch("/api/v2/workspaces/access/102", headers=headers, json={
            "can_shopping": False, "can_recipes": False, "can_finance": True,
            "can_tasks": False, "can_auto": False, "can_home": False,
            "can_health": False, "can_chat": False,
        })
        self.assertEqual(updated.status_code, 200, updated.text)
        self.assertTrue(updated.json()["can_finance"])

        # Keep the guest session alive across revocation. A stale selected
        # workspace header must stop working immediately without re-login.
        active_guest = self.client.__class__(self.app)
        try:
            self._login(active_guest, "workspace-guest")
            selected_headers = {"X-Workspace-Owner-ID": "101"}
            finance_before_revoke = active_guest.get(
                "/api/v2/finance/summary", headers=selected_headers,
            )
            self.assertEqual(finance_before_revoke.status_code, 200, finance_before_revoke.text)
            removed = self.client.delete("/api/v2/workspaces/access/102", headers=headers)
            self.assertEqual(removed.status_code, 204)
            members = self.client.get("/api/v2/workspaces").json()["members"]
            revoked = next(item for item in members if item["member_id"] == 102)
            self.assertFalse(revoked["is_active"])

            stale_request = active_guest.get(
                "/api/v2/finance/summary", headers=selected_headers,
            )
            self.assertEqual(stale_request.status_code, 404, stale_request.text)
            available = active_guest.get("/api/v2/workspaces")
            self.assertEqual(available.status_code, 200, available.text)
            self.assertEqual(available.json()["available"], [])
        finally:
            active_guest.close()

    def test_module_routes_use_selected_workspace_and_filter_private_recipes(self):
        from sqlalchemy.orm import Session
        from app.v2.modules.identity.models import User
        from app.v2.modules.recipes.models import Recipe

        with Session(self.engine) as db:
            owner = db.get(User, 101)
            family_id = owner.family_id
            db.add_all([
                Recipe(family_id=family_id, owner_id=101, category="Другое",
                       title="Общий рецепт", ingredients="Мука", instructions="",
                       is_shared=True),
                Recipe(family_id=family_id, owner_id=101, category="Другое",
                       title="Личный рецепт", ingredients="Сахар", instructions="",
                       is_shared=False),
            ])
            db.commit()

        headers = {"x-csrf-token": self.csrf}
        owner_item = self.client.post("/api/v2/shopping/items", headers=headers, json={
            "title": "Покупка семьи", "is_shared": True,
        })
        owner_meal = self.client.put("/api/v2/meals/week/0/breakfast", headers=headers, json={
            "custom_title": "Общий завтрак", "is_shared": True,
        })
        self.assertEqual(owner_item.status_code, 201, owner_item.text)
        self.assertEqual(owner_meal.status_code, 200, owner_meal.text)

        granted = self.client.post("/api/v2/workspaces/access", headers=headers, json={
            "username": "workspace-guest", "can_recipes": True, "can_shopping": True,
        })
        self.assertEqual(granted.status_code, 201, granted.text)

        guest = self.client.__class__(self.app)
        try:
            guest_csrf = self._login(guest, "workspace-guest")
            own_space = guest.get("/api/v2/recipes")
            self.assertEqual(own_space.status_code, 200, own_space.text)
            self.assertEqual(own_space.json()["recipes"], [])
            personal_recipe = guest.post("/api/v2/recipes", headers={"x-csrf-token": guest_csrf}, json={
                "category": "Другое", "title": "Личный рецепт гостя",
                "ingredients": "Сахар", "instructions": "", "is_shared": False,
            })
            self.assertEqual(personal_recipe.status_code, 201, personal_recipe.text)
            personal_item = guest.post("/api/v2/shopping/items", headers={"x-csrf-token": guest_csrf}, json={
                "title": "Личная покупка гостя",
            })
            self.assertEqual(personal_item.status_code, 201, personal_item.text)
            personal_meal = guest.put("/api/v2/meals/week/0/breakfast", headers={"x-csrf-token": guest_csrf}, json={
                "custom_title": "Личный завтрак гостя",
            })
            self.assertEqual(personal_meal.status_code, 200, personal_meal.text)

            selected_headers = {"X-Workspace-Owner-ID": "101"}
            selected = guest.get("/api/v2/recipes", headers=selected_headers)
            self.assertEqual(selected.status_code, 200, selected.text)
            titles = {item["title"] for item in selected.json()["recipes"]}
            self.assertEqual(titles, {"Общий рецепт"})
            shopping = guest.get("/api/v2/shopping/items", headers=selected_headers)
            self.assertEqual(shopping.status_code, 200, shopping.text)
            self.assertEqual({item["title"] for item in shopping.json()["items"]}, {"Покупка семьи"})
            shared_item = guest.post("/api/v2/shopping/items", headers={
                "x-csrf-token": guest_csrf, **selected_headers,
            }, json={"title": "Покупка, добавленная гостем"})
            self.assertEqual(shared_item.status_code, 201, shared_item.text)
            guest_delete_owner_item = guest.delete(
                f"/api/v2/shopping/items/{owner_item.json()['id']}",
                headers={"x-csrf-token": guest_csrf, **selected_headers},
            )
            self.assertEqual(guest_delete_owner_item.status_code, 404, guest_delete_owner_item.text)
            owner_delete_guest_item = self.client.delete(
                f"/api/v2/shopping/items/{shared_item.json()['id']}",
                headers=headers,
            )
            self.assertEqual(owner_delete_guest_item.status_code, 204, owner_delete_guest_item.text)
            meals = guest.get("/api/v2/meals/week", headers=selected_headers)
            self.assertEqual(meals.status_code, 200, meals.text)
            self.assertEqual({item["custom_title"] for item in meals.json()["items"]}, {"Общий завтрак"})

            denied = guest.get("/api/v2/finance/summary", headers={"X-Workspace-Owner-ID": "101"})
            self.assertEqual(denied.status_code, 403, denied.text)
        finally:
            guest.close()

    def test_extended_module_routes_enforce_auto_chat_health_and_home_permissions(self):
        headers = {"x-csrf-token": self.csrf}
        granted = self.client.post("/api/v2/workspaces/access", headers=headers, json={
            "username": "workspace-guest", "can_auto": True, "can_home": True,
        })
        self.assertEqual(granted.status_code, 201, granted.text)

        guest = self.client.__class__(self.app)
        try:
            self._login(guest, "workspace-guest")
            selected = {"X-Workspace-Owner-ID": "101"}
            vehicles = guest.get("/api/v2/vehicles", headers=selected)
            self.assertEqual(vehicles.status_code, 200, vehicles.text)
            statuses = guest.get("/api/v2/family/status", headers=selected)
            self.assertEqual(statuses.status_code, 403, statuses.text)
            chat_denied = guest.get("/api/v2/chat/rooms", headers=selected)
            self.assertEqual(chat_denied.status_code, 403, chat_denied.text)
            health_denied = guest.get("/api/v2/health/medication-courses", headers=selected)
            self.assertEqual(health_denied.status_code, 403, health_denied.text)
        finally:
            guest.close()

        updated = self.client.patch("/api/v2/workspaces/access/102", headers=headers, json={
            "can_shopping": False, "can_recipes": False, "can_finance": False,
            "can_tasks": False, "can_auto": True, "can_home": True,
            "can_health": True, "can_chat": True,
        })
        self.assertEqual(updated.status_code, 200, updated.text)

        guest = self.client.__class__(self.app)
        try:
            guest_csrf = self._login(guest, "workspace-guest")
            selected = {"X-Workspace-Owner-ID": "101"}
            chat = guest.get("/api/v2/chat/rooms", headers=selected)
            self.assertEqual(chat.status_code, 200, chat.text)
            room = guest.post("/api/v2/chat/rooms", headers={
                "x-csrf-token": guest_csrf, **selected,
            }, json={
                "title": "Чат семьи и гостя", "room_type": "direct", "member_ids": [101],
            })
            self.assertEqual(room.status_code, 201, room.text)
            message = guest.post(
                f"/api/v2/chat/rooms/{room.json()['id']}/messages",
                headers={"x-csrf-token": guest_csrf, **selected},
                json={"body": "Привет!"},
            )
            self.assertEqual(message.status_code, 201, message.text)
            owner_rooms = self.client.get("/api/v2/chat/rooms")
            self.assertIn(room.json()["id"], {row["id"] for row in owner_rooms.json()["items"]})
            owner_messages = self.client.get(
                f"/api/v2/chat/rooms/{room.json()['id']}/messages",
            )
            self.assertEqual(owner_messages.status_code, 200, owner_messages.text)
            self.assertEqual(owner_messages.json()["items"][-1]["body"], "Привет!")
            health = guest.get("/api/v2/health/medication-courses", headers=selected)
            self.assertEqual(health.status_code, 200, health.text)

            revoked = self.client.delete(
                "/api/v2/workspaces/access/102", headers={"x-csrf-token": self.csrf},
            )
            self.assertEqual(revoked.status_code, 204, revoked.text)
            guest_after_revoke = guest.get("/api/v2/chat/rooms", headers=selected)
            self.assertEqual(guest_after_revoke.status_code, 404, guest_after_revoke.text)
            # Health data must be revoked immediately too, even when the guest
            # retains a previously authenticated session and workspace ID.
            health_after_revoke = guest.get(
                "/api/v2/health/medication-courses", headers=selected,
            )
            self.assertEqual(health_after_revoke.status_code, 404, health_after_revoke.text)
            owner_after_revoke = self.client.get("/api/v2/chat/rooms")
            self.assertIn(room.json()["id"], {
                row["id"] for row in owner_after_revoke.json()["items"]
            })
            owner_history = self.client.get(
                f"/api/v2/chat/rooms/{room.json()['id']}/messages",
            )
            self.assertEqual(owner_history.json()["items"][-1]["body"], "Привет!")
        finally:
            guest.close()

    def test_tasks_are_private_by_default_inside_shared_workspace(self):
        headers = {"x-csrf-token": self.csrf}
        created = self.client.post("/api/v2/tasks", headers=headers, json={
            "title": "Личная задача владельца",
        })
        self.assertEqual(created.status_code, 201, created.text)
        self.assertFalse(created.json()["is_shared"])

        granted = self.client.post("/api/v2/workspaces/access", headers=headers, json={
            "username": "workspace-guest", "can_tasks": True,
        })
        self.assertEqual(granted.status_code, 201, granted.text)

        guest = self.client.__class__(self.app)
        try:
            self._login(guest, "workspace-guest")
            response = guest.get("/api/v2/tasks", headers={"X-Workspace-Owner-ID": "101"})
            self.assertEqual(response.status_code, 200, response.text)
            self.assertEqual(response.json()["items"], [])
        finally:
            guest.close()

    def test_finance_permission_never_exposes_owner_personal_transactions(self):
        headers = {"x-csrf-token": self.csrf}
        private = self.client.post("/api/v2/finance/transactions", headers=headers, json={
            "entry_type": "expense", "category": "Личное владельца", "amount": 125,
            "is_personal": True,
        })
        shared = self.client.post("/api/v2/finance/transactions", headers=headers, json={
            "entry_type": "expense", "category": "Общий расход", "amount": 300,
            "is_personal": False, "is_shared": True,
        })
        self.assertEqual(private.status_code, 201, private.text)
        self.assertEqual(shared.status_code, 201, shared.text)

        granted = self.client.post("/api/v2/workspaces/access", headers=headers, json={
            "username": "workspace-guest", "can_finance": True,
        })
        self.assertEqual(granted.status_code, 201, granted.text)

        guest = self.client.__class__(self.app)
        try:
            guest_csrf = self._login(guest, "workspace-guest")
            own_private = guest.post("/api/v2/finance/transactions", headers={"x-csrf-token": guest_csrf}, json={
                "entry_type": "expense", "category": "Личное гостя", "amount": 55,
                "is_personal": True,
            })
            self.assertEqual(own_private.status_code, 201, own_private.text)
            selected = {"X-Workspace-Owner-ID": "101"}
            summary = guest.get("/api/v2/finance/summary", headers=selected)
            self.assertEqual(summary.status_code, 200, summary.text)
            ids = {item["id"] for item in summary.json()["transactions"]}
            self.assertIn(shared.json()["id"], ids)
            self.assertNotIn(private.json()["id"], ids)
            self.assertNotIn(own_private.json()["id"], ids)
            self.assertEqual(summary.json()["personal_expense"], 0)

            private_create = guest.post("/api/v2/finance/transactions", headers={
                "x-csrf-token": guest_csrf, **selected,
            }, json={
                "entry_type": "expense", "category": "Личное в чужом пространстве",
                "amount": 10, "is_personal": True,
            })
            self.assertEqual(private_create.status_code, 409, private_create.text)
            guest_shared = guest.post("/api/v2/finance/transactions", headers={
                "x-csrf-token": guest_csrf, **selected,
            }, json={
                "entry_type": "expense", "category": "Общий расход гостя",
                "amount": 20, "is_personal": False, "is_shared": True,
            })
            self.assertEqual(guest_shared.status_code, 201, guest_shared.text)
            owner_update = self.client.patch(
                f"/api/v2/finance/transactions/{guest_shared.json()['id']}",
                headers=headers, json={"amount": 25},
            )
            self.assertEqual(owner_update.status_code, 200, owner_update.text)

            update = guest.patch(
                f"/api/v2/finance/transactions/{private.json()['id']}",
                headers={"x-csrf-token": guest_csrf, **selected},
                json={"amount": 1},
            )
            self.assertEqual(update.status_code, 404, update.text)
        finally:
            guest.close()

    def test_shared_record_author_attribution_survives_workspace_revocation(self):
        headers = {"x-csrf-token": self.csrf}
        granted = self.client.post("/api/v2/workspaces/access", headers=headers, json={
            "username": "workspace-guest", "can_tasks": True, "can_shopping": True,
        })
        self.assertEqual(granted.status_code, 201, granted.text)

        guest = self.client.__class__(self.app)
        try:
            guest_csrf = self._login(guest, "workspace-guest")
            selected = {"X-Workspace-Owner-ID": "101"}
            task = guest.post("/api/v2/tasks", headers={
                "x-csrf-token": guest_csrf, **selected,
            }, json={"title": "Задача приглашённого", "is_shared": True})
            item = guest.post("/api/v2/shopping/items", headers={
                "x-csrf-token": guest_csrf, **selected,
            }, json={"title": "Покупка приглашённого"})
            self.assertEqual(task.status_code, 201, task.text)
            self.assertEqual(item.status_code, 201, item.text)
            self.assertEqual(task.json()["created_by_name"], "Гость")
            self.assertEqual(item.json()["created_by_name"], "Гость")
            marked = guest.patch(
                f"/api/v2/shopping/items/{item.json()['id']}",
                headers={"x-csrf-token": guest_csrf, **selected},
                json={"is_purchased": True},
            )
            self.assertEqual(marked.status_code, 200, marked.text)
            receipt = guest.post("/api/v2/shopping/items/checkout", headers={
                "x-csrf-token": guest_csrf, **selected,
            }, json={
                "store_name": "Магазин гостя", "receipt_total": 75,
                "add_to_budget": False, "item_ids": [item.json()["id"]],
            })
            self.assertEqual(receipt.status_code, 201, receipt.text)
            self.assertEqual(receipt.json()["paid_by_name"], "Гость")
            receipt_id = receipt.json()["id"]
        finally:
            guest.close()

        revoked = self.client.delete(
            "/api/v2/workspaces/access/102",
            headers={"x-csrf-token": self.csrf},
        )
        self.assertEqual(revoked.status_code, 204, revoked.text)

        # Revocation blocks the former member but does not erase authorship
        # or shared records already owned by the workspace.
        tasks = self.client.get("/api/v2/tasks")
        items = self.client.get("/api/v2/shopping/items")
        self.assertEqual(tasks.status_code, 200, tasks.text)
        self.assertEqual(items.status_code, 200, items.text)
        saved_task = next(row for row in tasks.json()["items"] if row["id"] == task.json()["id"])
        saved_item = next(row for row in items.json()["items"] if row["id"] == item.json()["id"])
        self.assertEqual(saved_task["created_by"], 102)
        self.assertEqual(saved_task["created_by_name"], "Гость")
        self.assertEqual(saved_item["created_by"], 102)
        self.assertEqual(saved_item["created_by_name"], "Гость")
        receipts = self.client.get("/api/v2/shopping/items/receipts")
        self.assertEqual(receipts.status_code, 200, receipts.text)
        saved_receipt = next(row for row in receipts.json()["items"] if row["id"] == receipt_id)
        self.assertEqual(saved_receipt["paid_by_user_id"], 102)
        self.assertEqual(saved_receipt["paid_by_name"], "Гость")
        self.assertEqual(saved_receipt["created_by"], 102)
        self.assertEqual(saved_receipt["created_by_name"], "Гость")


    def test_legacy_private_home_and_health_rows_remain_quarantined_after_revoke(self):
        from sqlalchemy.orm import Session
        from app.v2.modules.identity.models import User
        from app.v2.modules.home.module import HomeItem
        from app.v2.modules.health.module import HealthRecord

        with Session(self.engine) as db:
            owner = db.get(User, 101)
            family_id = owner.family_id
            legacy_home = HomeItem(
                family_id=family_id, owner_id=102, workspace_owner_id=101,
                item_name="Старая личная вещь гостя", is_shared=False,
            )
            legacy_health = HealthRecord(
                family_id=family_id, owner_id=102, workspace_owner_id=101,
                member_name="Гость", record_type="note",
                title="Старая личная запись гостя", is_shared=False,
            )
            db.add_all([legacy_home, legacy_health])
            db.commit()
            home_id, health_id = legacy_home.id, legacy_health.id

        headers = {"x-csrf-token": self.csrf}
        granted = self.client.post("/api/v2/workspaces/access", headers=headers, json={
            "username": "workspace-guest", "can_home": True, "can_health": True,
        })
        self.assertEqual(granted.status_code, 201, granted.text)

        owner_home = self.client.get("/api/v2/home/items")
        owner_health = self.client.get("/api/v2/health/records")
        self.assertEqual(owner_home.status_code, 200, owner_home.text)
        self.assertEqual(owner_health.status_code, 200, owner_health.text)
        self.assertNotIn(home_id, {item["id"] for item in owner_home.json()["items"]})
        self.assertNotIn(health_id, {item["id"] for item in owner_health.json()["items"]})

        guest = self.client.__class__(self.app)
        try:
            self._login(guest, "workspace-guest")
            selected = {"X-Workspace-Owner-ID": "101"}
            guest_home = guest.get("/api/v2/home/items", headers=selected)
            guest_health = guest.get("/api/v2/health/records", headers=selected)
            self.assertEqual(guest_home.status_code, 200, guest_home.text)
            self.assertEqual(guest_health.status_code, 200, guest_health.text)
            self.assertNotIn(home_id, {item["id"] for item in guest_home.json()["items"]})
            self.assertNotIn(health_id, {item["id"] for item in guest_health.json()["items"]})
        finally:
            guest.close()

        revoked = self.client.delete("/api/v2/workspaces/access/102", headers=headers)
        self.assertEqual(revoked.status_code, 204, revoked.text)
        owner_home_after_revoke = self.client.get("/api/v2/home/items")
        owner_health_after_revoke = self.client.get("/api/v2/health/records")
        self.assertNotIn(home_id, {item["id"] for item in owner_home_after_revoke.json()["items"]})
        self.assertNotIn(health_id, {item["id"] for item in owner_health_after_revoke.json()["items"]})
        with Session(self.engine) as db:
            self.assertIsNotNone(db.get(HomeItem, home_id))
            self.assertIsNotNone(db.get(HealthRecord, health_id))


    def test_home_and_health_shared_records_keep_guest_author_and_workspace_owner(self):
        from sqlalchemy.orm import Session
        from app.v2.modules.home.module import HomeItem
        from app.v2.modules.health.module import HealthRecord

        headers = {"x-csrf-token": self.csrf}
        granted = self.client.post("/api/v2/workspaces/access", headers=headers, json={
            "username": "workspace-guest", "can_home": True, "can_health": True,
        })
        self.assertEqual(granted.status_code, 201, granted.text)

        guest = self.client.__class__(self.app)
        try:
            guest_csrf = self._login(guest, "workspace-guest")
            selected = {"X-Workspace-Owner-ID": "101"}
            home = guest.post("/api/v2/home/items", headers={
                "x-csrf-token": guest_csrf, **selected,
            }, json={"item_name": "Шкаф, добавленный гостем", "is_shared": True})
            health = guest.post("/api/v2/health/records", headers={
                "x-csrf-token": guest_csrf, **selected,
            }, json={
                "member_name": "Семья", "record_type": "note",
                "title": "Запись здоровья от гостя", "is_shared": True,
            })
            self.assertEqual(home.status_code, 201, home.text)
            self.assertEqual(health.status_code, 201, health.text)
            home_id, health_id = home.json()["id"], health.json()["id"]
        finally:
            guest.close()

        with Session(self.engine) as db:
            home_row = db.get(HomeItem, home_id)
            health_row = db.get(HealthRecord, health_id)
            self.assertEqual(home_row.owner_id, 102)
            self.assertEqual(home_row.workspace_owner_id, 101)
            self.assertEqual(health_row.owner_id, 102)
            self.assertEqual(health_row.workspace_owner_id, 101)

        revoked = self.client.delete("/api/v2/workspaces/access/102", headers=headers)
        self.assertEqual(revoked.status_code, 204, revoked.text)
        home_rows = self.client.get("/api/v2/home/items").json()["items"]
        health_rows = self.client.get("/api/v2/health/records").json()["items"]
        saved_home = next(row for row in home_rows if row["id"] == home_id)
        saved_health = next(row for row in health_rows if row["id"] == health_id)
        self.assertFalse(saved_home["is_owner"])
        self.assertFalse(saved_health["is_owner"])


    def test_dashboard_snapshot_only_includes_authorized_workspace_modules(self):
        from sqlalchemy.orm import Session
        from app.v2.modules.identity.models import User
        from app.v2.modules.recipes.models import Recipe

        with Session(self.engine) as db:
            owner = db.get(User, 101)
            db.add(Recipe(
                family_id=owner.family_id, owner_id=owner.id, category="Другое",
                title="Общий рецепт для панели", ingredients="Мука",
                instructions="", is_shared=True,
            ))
            db.commit()

        headers = {"x-csrf-token": self.csrf}
        granted = self.client.post("/api/v2/workspaces/access", headers=headers, json={
            "username": "workspace-guest", "can_recipes": True,
        })
        self.assertEqual(granted.status_code, 201, granted.text)

        guest = self.client.__class__(self.app)
        try:
            self._login(guest, "workspace-guest")
            snapshot = guest.get(
                "/api/v2/dashboard/snapshot",
                headers={"X-Workspace-Owner-ID": "101"},
            )
            self.assertEqual(snapshot.status_code, 200, snapshot.text)
            data = snapshot.json()
            self.assertEqual(
                {item["title"] for item in data["meals"]["recipes"]},
                {"Общий рецепт для панели"},
            )
            self.assertEqual(data["workspace_member_count"], 2)
            self.assertEqual(data["tasks"]["items"], [])
            self.assertEqual(data["shopping"]["items"], [])
            self.assertEqual(data["shopping"]["stores"], [])
            self.assertEqual(data["health"]["items"], [])
            self.assertEqual(data["home"]["items"], [])
            self.assertIsNone(data["family"])
        finally:
            guest.close()

    def test_workspace_list_includes_invited_standalone_personal_spaces(self):
        from sqlalchemy.orm import Session
        from app.v2.core.passwords import hash_password
        from app.v2.modules.identity.models import User
        from app.v2.modules.family.models import WorkspaceAccess

        with Session(self.engine) as db:
            # The standalone owner (id=103) is already seeded by setUp.
            # Add only the ACL row to avoid duplicating the users.id primary key.
            db.add(WorkspaceAccess(
                owner_id=103, member_id=102, invited_by=103,
                can_recipes=True, is_active=True,
            ))
            db.commit()

        guest = self.client.__class__(self.app)
        try:
            self._login(guest, "workspace-guest")
            workspaces = guest.get("/api/v2/workspaces")
            self.assertEqual(workspaces.status_code, 200, workspaces.text)
            self.assertIn(103, {item["owner_id"] for item in workspaces.json()["available"]})
        finally:
            guest.close()

    def test_standalone_workspace_acl_is_enforced_at_each_module_boundary(self):
        from sqlalchemy.orm import Session
        from app.v2.modules.family.models import WorkspaceAccess

        with Session(self.engine) as db:
            db.add(WorkspaceAccess(
                owner_id=103, member_id=102, invited_by=103,
                can_shopping=True, can_recipes=True, can_finance=True,
                can_tasks=True, can_auto=True, can_home=True,
                can_health=True, can_chat=True, is_active=True,
            ))
            db.commit()

        guest = self.client.__class__(self.app)
        try:
            self._login(guest, "workspace-guest")
            selected = {"X-Workspace-Owner-ID": "103"}
            for path in (
                "/api/v2/tasks",
                "/api/v2/calendar/events",
                "/api/v2/shopping/items",
                "/api/v2/recipes",
                "/api/v2/meals/week",
                "/api/v2/finance/summary",
                "/api/v2/vehicles",
                "/api/v2/home/items",
                "/api/v2/health/records",
                "/api/v2/chat/rooms",
                "/api/v2/dashboard/snapshot",
            ):
                with self.subTest(path=path):
                    response = guest.get(path, headers=selected)
                    self.assertEqual(response.status_code, 200, response.text)
        finally:
            guest.close()

    def test_user_cannot_grant_access_to_self_or_unknown_user(self):
        headers = {"x-csrf-token": self.csrf}
        self.assertEqual(self.client.post("/api/v2/workspaces/access", headers=headers,
            json={"username": "workspace-owner"}).status_code, 422)
        self.assertEqual(self.client.post("/api/v2/workspaces/access", headers=headers,
            json={"username": "missing-user"}).status_code, 404)


    def test_cross_module_permissions_are_checked_separately(self):
        from types import SimpleNamespace
        member = SimpleNamespace(workspace_permissions={
            "shopping": True, "recipes": True, "finance": False, "auto": True,
        })
        self.assertTrue(has_workspace_permission(member, "shopping"))
        self.assertTrue(has_workspace_permission(member, "recipes"))
        self.assertFalse(has_workspace_permission(member, "finance"))
        self.assertTrue(has_workspace_permission(SimpleNamespace(), "finance"))


    def test_all_256_workspace_permission_combinations_map_to_exact_modules(self):
        permission_fields = tuple(dict.fromkeys(MODULE_PERMISSION_FIELDS.values()))
        self.assertEqual(len(permission_fields), 8)
        module_aliases = {"meals": "shopping"}
        for values in product((False, True), repeat=len(permission_fields)):
            granted = dict(zip(permission_fields, values))
            permissions = {
                module: granted[field]
                for module, field in MODULE_PERMISSION_FIELDS.items()
            }
            member = SimpleNamespace(workspace_permissions=permissions)
            for module, field in MODULE_PERMISSION_FIELDS.items():
                expected = granted[field]
                self.assertEqual(
                    has_workspace_permission(member, module),
                    expected,
                    f"{module} must follow {field} in ACL combination {granted}",
                )
            self.assertEqual(
                permissions["meals"], permissions["shopping"],
                f"Meals must share the shopping permission: {granted}",
            )
            for module in module_aliases:
                self.assertEqual(
                    has_workspace_permission(member, module),
                    granted[MODULE_PERMISSION_FIELDS[module]],
                )

        # A projected member with an incomplete ACL fails closed; an owner
        # without a projected ACL remains unrestricted in their own workspace.
        incomplete_member = SimpleNamespace(workspace_permissions={"shopping": True})
        self.assertFalse(has_workspace_permission(incomplete_member, "finance"))
        self.assertTrue(has_workspace_permission(SimpleNamespace(), "finance"))


    def test_workspace_guest_sees_only_shared_tasks_and_owner_can_remove_guest_shared_task(self):
        headers = {"x-csrf-token": self.csrf}
        private = self.client.post("/api/v2/tasks", headers=headers, json={
            "title": "Личная задача владельца",
        })
        shared = self.client.post("/api/v2/tasks", headers=headers, json={
            "title": "Общая задача владельца", "is_shared": True,
        })
        self.assertEqual(private.status_code, 201, private.text)
        self.assertEqual(shared.status_code, 201, shared.text)

        granted = self.client.post("/api/v2/workspaces/access", headers=headers, json={
            "username": "workspace-guest", "can_tasks": True,
        })
        self.assertEqual(granted.status_code, 201, granted.text)

        guest = self.client.__class__(self.app)
        try:
            guest_csrf = self._login(guest, "workspace-guest")
            selected = {"X-Workspace-Owner-ID": "101"}
            listing = guest.get("/api/v2/tasks", headers=selected)
            self.assertEqual(listing.status_code, 200, listing.text)
            self.assertEqual(
                {item["title"] for item in listing.json()["items"]},
                {"Общая задача владельца"},
            )

            private_create = guest.post("/api/v2/tasks", headers={
                "x-csrf-token": guest_csrf, **selected,
            }, json={"title": "Личная задача гостя"})
            self.assertEqual(private_create.status_code, 409, private_create.text)

            guest_shared = guest.post("/api/v2/tasks", headers={
                "x-csrf-token": guest_csrf, **selected,
            }, json={"title": "Общая задача гостя", "is_shared": True})
            self.assertEqual(guest_shared.status_code, 201, guest_shared.text)

            forbidden_delete = guest.delete(
                f"/api/v2/tasks/{shared.json()['id']}",
                headers={"x-csrf-token": guest_csrf, **selected},
            )
            self.assertEqual(forbidden_delete.status_code, 404, forbidden_delete.text)

            owner_delete = self.client.delete(
                f"/api/v2/tasks/{guest_shared.json()['id']}",
                headers=headers,
            )
            self.assertEqual(owner_delete.status_code, 204, owner_delete.text)
        finally:
            guest.close()


    def test_workspace_guest_sees_only_shared_events_and_owner_controls_shared_deletion(self):
        headers = {"x-csrf-token": self.csrf}
        private = self.client.post("/api/v2/calendar/events", headers=headers, json={
            "title": "Личное событие владельца", "starts_at": "2027-01-05T10:00:00",
        })
        shared = self.client.post("/api/v2/calendar/events", headers=headers, json={
            "title": "Общее событие владельца", "starts_at": "2027-01-05T11:00:00",
            "is_shared": True,
        })
        self.assertEqual(private.status_code, 201, private.text)
        self.assertEqual(shared.status_code, 201, shared.text)

        granted = self.client.post("/api/v2/workspaces/access", headers=headers, json={
            "username": "workspace-guest", "can_tasks": True,
        })
        self.assertEqual(granted.status_code, 201, granted.text)

        guest = self.client.__class__(self.app)
        try:
            guest_csrf = self._login(guest, "workspace-guest")
            selected = {"X-Workspace-Owner-ID": "101"}
            listing = guest.get("/api/v2/calendar/events", headers=selected)
            self.assertEqual(listing.status_code, 200, listing.text)
            self.assertEqual(
                {item["title"] for item in listing.json()["items"]},
                {"Общее событие владельца"},
            )

            private_create = guest.post("/api/v2/calendar/events", headers={
                "x-csrf-token": guest_csrf, **selected,
            }, json={
                "title": "Личное событие гостя", "starts_at": "2027-01-06T10:00:00",
            })
            self.assertEqual(private_create.status_code, 409, private_create.text)

            guest_shared = guest.post("/api/v2/calendar/events", headers={
                "x-csrf-token": guest_csrf, **selected,
            }, json={
                "title": "Общее событие гостя", "starts_at": "2027-01-06T11:00:00",
                "is_shared": True,
            })
            self.assertEqual(guest_shared.status_code, 201, guest_shared.text)

            forbidden_delete = guest.delete(
                f"/api/v2/calendar/events/{shared.json()['id']}",
                headers={"x-csrf-token": guest_csrf, **selected},
            )
            self.assertEqual(forbidden_delete.status_code, 403, forbidden_delete.text)

            owner_delete = self.client.delete(
                f"/api/v2/calendar/events/{guest_shared.json()['id']}",
                headers=headers,
            )
            self.assertEqual(owner_delete.status_code, 204, owner_delete.text)
        finally:
            guest.close()


    def test_guest_personal_home_and_health_records_do_not_follow_them_into_owner_workspace(self):
        headers = {"x-csrf-token": self.csrf}
        private_home = self.client.post("/api/v2/home/items", headers=headers, json={
            "item_name": "Личная вещь владельца", "is_shared": False,
        })
        shared_home = self.client.post("/api/v2/home/items", headers=headers, json={
            "item_name": "Общая вещь семьи", "is_shared": True,
        })
        private_health = self.client.post("/api/v2/health/records", headers=headers, json={
            "member_name": "Владелец", "record_type": "note",
            "title": "Личная запись владельца", "is_shared": False,
        })
        shared_health = self.client.post("/api/v2/health/records", headers=headers, json={
            "member_name": "Семья", "record_type": "note",
            "title": "Общая запись семьи", "is_shared": True,
        })
        self.assertEqual(private_home.status_code, 201, private_home.text)
        self.assertEqual(shared_home.status_code, 201, shared_home.text)
        self.assertEqual(private_health.status_code, 201, private_health.text)
        self.assertEqual(shared_health.status_code, 201, shared_health.text)

        granted = self.client.post("/api/v2/workspaces/access", headers=headers, json={
            "username": "workspace-guest", "can_home": True, "can_health": True,
        })
        self.assertEqual(granted.status_code, 201, granted.text)

        guest = self.client.__class__(self.app)
        try:
            guest_csrf = self._login(guest, "workspace-guest")
            own_home = guest.post("/api/v2/home/items", headers={"x-csrf-token": guest_csrf}, json={
                "item_name": "Личная вещь гостя", "is_shared": False,
            })
            own_health = guest.post("/api/v2/health/records", headers={"x-csrf-token": guest_csrf}, json={
                "member_name": "Гость", "record_type": "note",
                "title": "Личная запись гостя", "is_shared": False,
            })
            self.assertEqual(own_home.status_code, 201, own_home.text)
            self.assertEqual(own_health.status_code, 201, own_health.text)

            selected = {"X-Workspace-Owner-ID": "101"}
            home = guest.get("/api/v2/home/items", headers=selected)
            health = guest.get("/api/v2/health/records", headers=selected)
            self.assertEqual(home.status_code, 200, home.text)
            self.assertEqual(health.status_code, 200, health.text)
            self.assertEqual(
                {item["item_name"] for item in home.json()["items"]},
                {"Общая вещь семьи"},
            )
            self.assertEqual(
                {item["title"] for item in health.json()["items"]},
                {"Общая запись семьи"},
            )
        finally:
            guest.close()


    def test_birthdays_routes_enforce_home_workspace_permission(self):
        headers = {"x-csrf-token": self.csrf}
        created = self.client.post("/api/v2/birthdays", headers=headers, json={
            "person_name": "Общий день рождения", "birth_date": "1990-04-15",
            "gift_ideas": "Книги", "is_shared": True,
        })
        self.assertEqual(created.status_code, 201, created.text)

        granted = self.client.post("/api/v2/workspaces/access", headers=headers, json={
            "username": "workspace-guest",
        })
        self.assertEqual(granted.status_code, 201, granted.text)

        guest = self.client.__class__(self.app)
        try:
            guest_csrf = self._login(guest, "workspace-guest")
            selected = {"X-Workspace-Owner-ID": "101"}
            denied_read = guest.get("/api/v2/birthdays", headers=selected)
            denied_write = guest.post("/api/v2/birthdays", headers={
                **selected, "x-csrf-token": guest_csrf,
            }, json={
                "person_name": "Неавторизованная запись", "birth_date": "2000-01-01",
            })
            self.assertEqual(denied_read.status_code, 403, denied_read.text)
            self.assertEqual(denied_write.status_code, 403, denied_write.text)

            updated = self.client.patch("/api/v2/workspaces/access/102", headers=headers, json={
                "can_shopping": False, "can_recipes": False, "can_finance": False,
                "can_tasks": False, "can_auto": False, "can_home": True,
                "can_health": False, "can_chat": False,
            })
            self.assertEqual(updated.status_code, 200, updated.text)

            allowed = guest.get("/api/v2/birthdays", headers=selected)
            self.assertEqual(allowed.status_code, 200, allowed.text)
            self.assertEqual(
                [item["person_name"] for item in allowed.json()["items"]],
                ["Общий день рождения"],
            )
            created_by_guest = guest.post("/api/v2/birthdays", headers={
                **selected, "x-csrf-token": guest_csrf,
            }, json={
                "person_name": "Запись гостя", "birth_date": "2001-02-03",
                "is_shared": True,
            })
            self.assertEqual(created_by_guest.status_code, 201, created_by_guest.text)
        finally:
            guest.close()



    def test_revoked_member_can_be_reinvited_without_duplicate_acl_or_stale_permissions(self):
        headers = {"x-csrf-token": self.csrf}
        first_invite = self.client.post("/api/v2/workspaces/access", headers=headers, json={
            "username": "workspace-guest", "can_shopping": True, "can_home": True,
        })
        self.assertEqual(first_invite.status_code, 201, first_invite.text)

        revoked = self.client.delete(
            "/api/v2/workspaces/access/102", headers=headers,
        )
        self.assertEqual(revoked.status_code, 204, revoked.text)

        guest = self.client.__class__(self.app)
        try:
            self._login(guest, "workspace-guest")
            selected = {"X-Workspace-Owner-ID": "101"}
            denied_while_revoked = guest.get("/api/v2/shopping/items", headers=selected)
            self.assertEqual(denied_while_revoked.status_code, 404, denied_while_revoked.text)

            reinvited = self.client.post("/api/v2/workspaces/access", headers=headers, json={
                "username": "workspace-guest", "can_home": True,
            })
            self.assertEqual(reinvited.status_code, 201, reinvited.text)
            self.assertTrue(reinvited.json()["is_active"])
            self.assertTrue(reinvited.json()["can_home"])
            self.assertFalse(reinvited.json()["can_shopping"])

            available = guest.get("/api/v2/workspaces")
            self.assertEqual(available.status_code, 200, available.text)
            memberships = [row for row in available.json()["available"] if row["owner_id"] == 101]
            self.assertEqual(len(memberships), 1)
            self.assertTrue(memberships[0]["permissions"]["can_home"])
            self.assertFalse(memberships[0]["permissions"]["can_shopping"])

            home = guest.get("/api/v2/home/items", headers=selected)
            shopping = guest.get("/api/v2/shopping/items", headers=selected)
            self.assertEqual(home.status_code, 200, home.text)
            self.assertEqual(shopping.status_code, 403, shopping.text)
        finally:
            guest.close()


if __name__ == "__main__":
    unittest.main()
