import unittest

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.v2.core.config import Settings
from app.v2.core.database import Base, build_engine, build_session_factory
from app.v2.core.passwords import hash_password
from app.v2.main import create_app
from app.v2.modules.family.models import Family
from app.v2.modules.identity.models import User


class V2TaskVisibilityApiTests(unittest.TestCase):
    def setUp(self):
        self.engine = build_engine("sqlite://")
        Base.metadata.create_all(self.engine)
        self.factory = build_session_factory(self.engine)
        with Session(self.engine) as db:
            family = Family(name="Семья", invite_code="family")
            db.add(family)
            db.flush()
            self.family_id = family.id
            db.add_all([
                User(id=1, username="task-owner", display_name="Owner",
                     hashed_password=hash_password("family password"), family_id=family.id),
                User(id=2, username="task-member", display_name="Member",
                     hashed_password=hash_password("family password"), family_id=family.id),
                User(id=3, username="task-admin", display_name="Admin",
                     hashed_password=hash_password("family password"), family_id=family.id,
                     is_admin=True),
            ])
            db.commit()
        self.settings = Settings(
            session_secret="task-visibility-test-secret-more-than-32-bytes",
            database_url="sqlite://", cookie_secure=False,
        )
        self.owner = self.client_for("task-owner")
        self.member = self.client_for("task-member")
        self.admin = self.client_for("task-admin")

    def client_for(self, username):
        client = TestClient(create_app(self.settings, session_factory=self.factory))
        csrf = client.get("/api/v2/auth/csrf").json()["csrf_token"]
        response = client.post("/api/v2/auth/login", json={"username": username, "password": "family password"},
                               headers={"x-csrf-token": csrf})
        self.assertEqual(response.status_code, 200)
        client.test_csrf = csrf
        return client

    def headers(self, client):
        return {"x-csrf-token": client.test_csrf}

    def tearDown(self):
        self.owner.close()
        self.member.close()
        self.admin.close()
        self.engine.dispose()

    def test_private_task_is_visible_only_to_owner(self):
        private = self.owner.post("/api/v2/tasks", json={"title": "Личное", "is_shared": False},
                                  headers=self.headers(self.owner))
        shared = self.owner.post("/api/v2/tasks", json={"title": "Общее", "is_shared": True},
                                 headers=self.headers(self.owner))
        self.assertEqual(private.status_code, 201)
        self.assertEqual(shared.status_code, 201)
        owner_items = self.owner.get("/api/v2/tasks").json()["items"]
        member_items = self.member.get("/api/v2/tasks").json()["items"]
        admin_items = self.admin.get("/api/v2/tasks").json()["items"]
        self.assertIn(private.json()["id"], {row["id"] for row in owner_items})
        self.assertNotIn(private.json()["id"], {row["id"] for row in member_items})
        self.assertNotIn(private.json()["id"], {row["id"] for row in admin_items})
        self.assertIn(shared.json()["id"], {row["id"] for row in member_items})

    def test_member_cannot_mutate_another_members_shared_task(self):
        task = self.owner.post("/api/v2/tasks", json={"title": "Общее", "is_shared": True},
                               headers=self.headers(self.owner)).json()
        self.assertEqual(self.member.patch(f"/api/v2/tasks/{task['id']}", json={"title": "Изменено"},
                                          headers=self.headers(self.member)).status_code, 404)
        self.assertEqual(self.member.delete(f"/api/v2/tasks/{task['id']}",
                                           headers=self.headers(self.member)).status_code, 404)
        self.assertEqual(self.admin.patch(f"/api/v2/tasks/{task['id']}", json={"title": "Админ правка"},
                                         headers=self.headers(self.admin)).status_code, 200)

    def test_private_owner_can_mutate_but_admin_cannot(self):
        task = self.owner.post("/api/v2/tasks", json={"title": "Личное", "is_shared": False},
                               headers=self.headers(self.owner)).json()
        self.assertEqual(self.admin.patch(f"/api/v2/tasks/{task['id']}", json={"title": "Нельзя"},
                                         headers=self.headers(self.admin)).status_code, 404)
        self.assertEqual(self.owner.patch(f"/api/v2/tasks/{task['id']}", json={"title": "Можно"},
                                         headers=self.headers(self.owner)).status_code, 200)

    def test_visibility_change_rejects_assignees_outside_private_scope(self):
        task = self.owner.post(
            "/api/v2/tasks", json={"title": "Shared", "is_shared": True, "assigned_user_ids": [1, 2]},
            headers=self.headers(self.owner),
        ).json()
        rejected = self.owner.patch(
            f"/api/v2/tasks/{task['id']}", json={"is_shared": False},
            headers=self.headers(self.owner),
        )
        self.assertEqual(rejected.status_code, 404)
        unchanged = self.owner.get("/api/v2/tasks").json()["items"]
        stored = next(row for row in unchanged if row["id"] == task["id"])
        self.assertTrue(stored["is_shared"])
        self.assertEqual(stored["assigned_user_ids"], [1, 2])

        accepted = self.owner.patch(
            f"/api/v2/tasks/{task['id']}",
            json={"is_shared": False, "assigned_user_ids": [1]},
            headers=self.headers(self.owner),
        )
        self.assertEqual(accepted.status_code, 200)
        self.assertEqual(accepted.json()["assigned_user_ids"], [1])

    def test_completed_filter_and_unknown_payload_field(self):
        self.owner.post("/api/v2/tasks", json={"title": "Открытая"},
                        headers=self.headers(self.owner))
        completed = self.owner.post("/api/v2/tasks", json={"title": "Готовая"},
                                    headers=self.headers(self.owner)).json()
        self.owner.patch(f"/api/v2/tasks/{completed['id']}", json={"is_completed": True},
                         headers=self.headers(self.owner))
        active = self.owner.get("/api/v2/tasks?include_completed=false").json()["items"]
        self.assertTrue(all(not row["is_completed"] for row in active))
        invalid = self.owner.post("/api/v2/tasks", json={"title": "Проверка", "surprise": True},
                                  headers=self.headers(self.owner))
        self.assertEqual(invalid.status_code, 422)


if __name__ == "__main__":
    unittest.main()
