import unittest

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.v2.core.config import Settings
from app.v2.core.database import Base, build_engine, build_session_factory
from app.v2.core.passwords import hash_password
from app.v2.main import create_app
from app.v2.modules.family.models import Family
from app.v2.modules.identity.models import User


class V2TaskBatchArchiveApiTests(unittest.TestCase):
    def setUp(self):
        self.engine = build_engine("sqlite://")
        Base.metadata.create_all(self.engine)
        self.factory = build_session_factory(self.engine)
        with Session(self.engine) as db:
            family = Family(name="Семья", invite_code="family")
            db.add(family)
            db.flush()
            db.add_all([
                User(id=1, username="batch-owner", display_name="Owner",
                     hashed_password=hash_password("family password"), family_id=family.id),
                User(id=2, username="batch-member", display_name="Member",
                     hashed_password=hash_password("family password"), family_id=family.id),
            ])
            db.commit()
        self.settings = Settings(session_secret="task-batch-test-secret-more-than-32-bytes",
                                database_url="sqlite://", cookie_secure=False)
        self.owner = self.client_for("batch-owner")
        self.member = self.client_for("batch-member")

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

    def create(self, title, shared=True):
        response = self.owner.post("/api/v2/tasks", json={"title": title, "is_shared": shared},
                                  headers=self.headers(self.owner))
        self.assertEqual(response.status_code, 201)
        return response.json()

    def test_batch_complete_and_reopen_shared_tasks(self):
        one, two = self.create("One"), self.create("Two")
        response = self.member.post("/api/v2/tasks/complete-batch",
                                    json={"task_ids": [one["id"], two["id"]]},
                                    headers=self.headers(self.member))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["updated_count"], 2)
        self.assertTrue(all(item["is_completed"] for item in
                            self.member.get("/api/v2/tasks").json()["items"]))
        undone = self.member.post("/api/v2/tasks/complete-batch",
                                  json={"task_ids": [one["id"], two["id"]], "completed": False},
                                  headers=self.headers(self.member))
        self.assertEqual(undone.status_code, 200)

    def test_batch_is_atomic_when_private_task_included(self):
        shared, private = self.create("Shared"), self.create("Private", shared=False)
        response = self.member.post("/api/v2/tasks/complete-batch",
                                    json={"task_ids": [shared["id"], private["id"]]},
                                    headers=self.headers(self.member))
        self.assertEqual(response.status_code, 404)
        rows = {item["id"]: item for item in self.owner.get("/api/v2/tasks").json()["items"]}
        self.assertFalse(rows[shared["id"]]["is_completed"])

    def test_archive_hides_by_default_and_can_be_restored(self):
        task = self.create("Archive me")
        archived = self.owner.patch(f"/api/v2/tasks/{task['id']}", json={"is_archived": True},
                                    headers=self.headers(self.owner))
        self.assertTrue(archived.json()["is_archived"])
        self.assertNotIn(task["id"], {row["id"] for row in self.owner.get("/api/v2/tasks").json()["items"]})
        self.assertIn(task["id"], {row["id"] for row in
                                   self.owner.get("/api/v2/tasks?include_archived=true").json()["items"]})
        restored = self.owner.patch(f"/api/v2/tasks/{task['id']}", json={"is_archived": False},
                                    headers=self.headers(self.owner))
        self.assertFalse(restored.json()["is_archived"])

    def test_archiving_parent_archives_open_subtasks_and_keeps_history(self):
        parent = self.create("Parent")
        child_response = self.owner.post(
            "/api/v2/tasks",
            json={"title": "Child", "is_shared": True, "parent_task_id": parent["id"]},
            headers=self.headers(self.owner),
        )
        self.assertEqual(child_response.status_code, 201, child_response.text)
        child = child_response.json()
        archived = self.owner.patch(
            f"/api/v2/tasks/{parent['id']}", json={"is_archived": True},
            headers=self.headers(self.owner),
        )
        self.assertEqual(archived.status_code, 200)
        rows = {item["id"]: item for item in self.owner.get(
            "/api/v2/tasks?include_archived=true"
        ).json()["items"]}
        self.assertTrue(rows[parent["id"]]["is_archived"])
        self.assertTrue(rows[child["id"]]["is_archived"])
        visible = {item["id"] for item in self.owner.get("/api/v2/tasks").json()["items"]}
        self.assertNotIn(parent["id"], visible)
        self.assertNotIn(child["id"], visible)

    def test_batch_reschedule_moves_only_authorized_open_tasks_atomically(self):
        created = [
            self.member.post("/api/v2/tasks", json={"title": title},
                             headers=self.headers(self.member))
            for title in ("First", "Second")
        ]
        self.assertTrue(all(response.status_code == 201 for response in created))
        first, second = [response.json() for response in created]
        response = self.member.post(
            "/api/v2/tasks/reschedule-batch",
            json={"task_ids": [first["id"], second["id"]], "due_at": "2026-12-29T10:30:00"},
            headers=self.headers(self.member),
        )
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(response.json()["updated_count"], 2)
        rows = {item["id"]: item for item in self.member.get("/api/v2/tasks").json()["items"]}
        self.assertEqual(rows[first["id"]]["due_at"], "2026-12-29T10:30:00")
        self.assertEqual(rows[second["id"]]["due_at"], "2026-12-29T10:30:00")

        private = self.create("Private", shared=False)
        rejected = self.member.post(
            "/api/v2/tasks/reschedule-batch",
            json={"task_ids": [first["id"], private["id"]], "due_at": "2026-12-30T10:30:00"},
            headers=self.headers(self.member),
        )
        self.assertEqual(rejected.status_code, 404)
        unchanged = {item["id"]: item for item in self.member.get("/api/v2/tasks").json()["items"]}
        self.assertEqual(unchanged[first["id"]]["due_at"], "2026-12-29T10:30:00")

    def test_batch_reschedule_rejects_duplicate_ids(self):
        task = self.create("Unique")
        response = self.owner.post(
            "/api/v2/tasks/reschedule-batch",
            json={"task_ids": [task["id"], task["id"]], "due_at": "2026-12-30T10:30:00"},
            headers=self.headers(self.owner),
        )
        self.assertEqual(response.status_code, 422)

    def test_batch_rejects_duplicate_ids_and_unknown_fields(self):
        task = self.create("Unique")
        duplicate = self.member.post("/api/v2/tasks/complete-batch",
                                    json={"task_ids": [task["id"], task["id"]]},
                                    headers=self.headers(self.member))
        self.assertEqual(duplicate.status_code, 422)
        extra = self.member.post("/api/v2/tasks/complete-batch",
                                 json={"task_ids": [task["id"]], "unexpected": 1},
                                 headers=self.headers(self.member))
        self.assertEqual(extra.status_code, 422)


if __name__ == "__main__":
    unittest.main()
