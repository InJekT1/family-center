import unittest

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.v2.core.config import Settings
from app.v2.core.database import Base, build_engine, build_session_factory
from app.v2.core.passwords import hash_password
from app.v2.main import create_app
from app.v2.modules.family.models import Family
from app.v2.modules.identity.models import User


class V2TaskHierarchyApiTests(unittest.TestCase):
    def setUp(self):
        self.engine = build_engine("sqlite://")
        Base.metadata.create_all(self.engine)
        self.factory = build_session_factory(self.engine)
        with Session(self.engine) as db:
            family = Family(name="Семья", invite_code="hierarchy-family")
            db.add(family)
            db.flush()
            db.add_all([
                User(id=1, username="hierarchy-owner", display_name="Owner",
                     hashed_password=hash_password("family password"), family_id=family.id),
                User(id=2, username="hierarchy-member", display_name="Member",
                     hashed_password=hash_password("family password"), family_id=family.id),
            ])
            db.commit()
        self.settings = Settings(session_secret="task-hierarchy-test-secret-more-than-32-bytes",
                                 database_url="sqlite://", cookie_secure=False)
        self.owner = self.client_for("hierarchy-owner")
        self.member = self.client_for("hierarchy-member")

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
        self.engine.dispose()

    def create(self, title, shared=True, parent_task_id=None):
        data = {"title": title, "is_shared": shared}
        if parent_task_id is not None:
            data["parent_task_id"] = parent_task_id
        response = self.owner.post("/api/v2/tasks", json=data, headers=self.headers(self.owner))
        self.assertEqual(response.status_code, 201, response.text)
        return response.json()

    def test_create_and_list_parent_with_child(self):
        parent = self.create("Подготовиться к поездке")
        child = self.create("Собрать документы", parent_task_id=parent["id"])
        self.assertEqual(child["parent_task_id"], parent["id"])
        rows = self.owner.get("/api/v2/tasks").json()["items"]
        self.assertIn(parent["id"], {row["id"] for row in rows})
        self.assertIn(child["id"], {row["id"] for row in rows})

    def test_reject_child_of_child_and_visibility_mismatch(self):
        parent = self.create("Root")
        child = self.create("Child", parent_task_id=parent["id"])
        nested = self.owner.post("/api/v2/tasks",
                                json={"title": "Nested", "parent_task_id": child["id"]},
                                headers=self.headers(self.owner))
        self.assertEqual(nested.status_code, 409)
        private_parent = self.create("Private root", shared=False)
        mismatch = self.owner.post("/api/v2/tasks",
                                  json={"title": "Shared child", "is_shared": True,
                                        "parent_task_id": private_parent["id"]},
                                  headers=self.headers(self.owner))
        self.assertEqual(mismatch.status_code, 409)

    def test_root_with_children_cannot_be_moved_under_another_root(self):
        root = self.create("Root with children")
        self.create("Existing child", parent_task_id=root["id"])
        target = self.create("Another root")
        response = self.owner.patch(
            f"/api/v2/tasks/{root['id']}",
            json={"parent_task_id": target["id"]},
            headers=self.headers(self.owner),
        )
        self.assertEqual(response.status_code, 404)
        rows = self.owner.get("/api/v2/tasks").json()["items"]
        root_row = next(row for row in rows if row["id"] == root["id"])
        self.assertIsNone(root_row["parent_task_id"])

    def test_deleting_parent_preserves_child_as_standalone_task(self):
        parent = self.create("Родительская задача")
        child = self.create("Сохранить документы", parent_task_id=parent["id"])
        response = self.owner.delete(
            f"/api/v2/tasks/{parent['id']}", headers=self.headers(self.owner)
        )
        self.assertEqual(response.status_code, 204)
        rows = self.owner.get("/api/v2/tasks").json()["items"]
        preserved = next((row for row in rows if row["id"] == child["id"]), None)
        self.assertIsNotNone(preserved)
        self.assertIsNone(preserved["parent_task_id"])
        self.assertEqual(preserved["title"], "Сохранить документы")

    def test_member_can_add_child_to_shared_parent_but_not_private_parent(self):
        shared_parent = self.create("Shared root")
        child = self.member.post("/api/v2/tasks",
                                 json={"title": "Member child", "parent_task_id": shared_parent["id"], "is_shared": True},
                                 headers=self.headers(self.member))
        self.assertEqual(child.status_code, 201)
        private_parent = self.create("Private root", shared=False)
        denied = self.member.post("/api/v2/tasks",
                                  json={"title": "Denied child", "is_shared": False,
                                        "parent_task_id": private_parent["id"]},
                                  headers=self.headers(self.member))
        self.assertEqual(denied.status_code, 409)


if __name__ == "__main__":
    unittest.main()
