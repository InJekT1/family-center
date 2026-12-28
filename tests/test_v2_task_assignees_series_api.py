import unittest

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.v2.core.config import Settings
from app.v2.core.database import Base, build_engine, build_session_factory
from app.v2.core.passwords import hash_password
from app.v2.main import create_app
from app.v2.modules.family.models import Family
from app.v2.modules.identity.models import User


class V2TaskAssigneesSeriesApiTests(unittest.TestCase):
    def setUp(self):
        self.engine = build_engine("sqlite://")
        Base.metadata.create_all(self.engine)
        self.factory = build_session_factory(self.engine)
        with Session(self.engine) as db:
            family = Family(name="Семья", invite_code="assignees-family")
            db.add(family)
            db.flush()
            db.add_all([
                User(id=1, username="assign-owner", display_name="Owner",
                     hashed_password=hash_password("family password"), family_id=family.id),
                User(id=2, username="assign-member", display_name="Member",
                     hashed_password=hash_password("family password"), family_id=family.id),
            ])
            other = Family(name="Other", invite_code="other-family")
            db.add(other)
            db.flush()
            db.add(User(id=3, username="assign-outsider", display_name="Outsider",
                        hashed_password=hash_password("family password"), family_id=other.id))
            db.commit()
        self.settings = Settings(session_secret="task-assignees-test-secret-more-than-32-bytes",
                                 database_url="sqlite://", cookie_secure=False)
        self.owner = self.client_for("assign-owner")

    def client_for(self, username):
        client = TestClient(create_app(self.settings, session_factory=self.factory))
        csrf = client.get("/api/v2/auth/csrf").json()["csrf_token"]
        response = client.post("/api/v2/auth/login", json={"username": username, "password": "family password"},
                               headers={"x-csrf-token": csrf})
        self.assertEqual(response.status_code, 200)
        client.test_csrf = csrf
        return client

    def headers(self):
        return {"x-csrf-token": self.owner.test_csrf}

    def tearDown(self):
        self.owner.close()
        self.engine.dispose()

    def create(self, **payload):
        response = self.owner.post("/api/v2/tasks", json={"title": "Семейная задача", "is_shared": True, **payload},
                                   headers=self.headers())
        self.assertEqual(response.status_code, 201, response.text)
        return response.json()

    def test_assignees_are_family_scoped_and_returned(self):
        task = self.create(assigned_user_ids=[1, 2])
        self.assertEqual(task["assigned_user_ids"], [1, 2])
        members = self.owner.get("/api/v2/tasks/assignees").json()["items"]
        self.assertEqual({m["id"] for m in members}, {1, 2})
        outsider = self.owner.post("/api/v2/tasks",
            json={"title": "Нельзя", "assigned_user_ids": [3]}, headers=self.headers())
        self.assertEqual(outsider.status_code, 409)

    def test_private_task_cannot_be_assigned_to_other_family_member(self):
        response = self.owner.post("/api/v2/tasks",
            json={"title": "Личная", "is_shared": False, "assigned_user_ids": [2]},
            headers=self.headers())
        self.assertEqual(response.status_code, 409)

    def test_update_assignees(self):
        task = self.create(assigned_user_ids=[1])
        updated = self.owner.patch(f"/api/v2/tasks/{task['id']}",
            json={"assigned_user_ids": [2]}, headers=self.headers())
        self.assertEqual(updated.status_code, 200)
        self.assertEqual(updated.json()["assigned_user_ids"], [2])

    def test_recurring_completion_carries_subtask_assignees_forward(self):
        parent = self.create(
            due_at="2026-12-21T09:00:00", repeat_interval="weekly",
            assigned_user_ids=[1, 2],
        )
        child = self.create(parent_task_id=parent["id"], assigned_user_ids=[2])
        completed = self.owner.patch(
            f"/api/v2/tasks/{parent['id']}", json={"is_completed": True},
            headers=self.headers(),
        )
        self.assertEqual(completed.status_code, 200, completed.text)
        series = self.owner.get(f"/api/v2/tasks/{parent['id']}/series").json()["items"]
        following = next(row for row in series if row["id"] != parent["id"])
        rows = self.owner.get("/api/v2/tasks").json()["items"]
        next_child = next(row for row in rows if row["parent_task_id"] == following["id"])
        self.assertEqual(next_child["assigned_user_ids"], [2])
        self.assertEqual(next_child["title"], child["title"])

    def test_batch_recurring_completion_carries_subtask_assignees_forward(self):
        parent = self.create(due_at="2026-12-21T09:00:00", repeat_interval="weekly")
        child = self.create(parent_task_id=parent["id"], assigned_user_ids=[2])
        completed = self.owner.post(
            "/api/v2/tasks/complete-batch", json={"task_ids": [parent["id"]]},
            headers=self.headers(),
        )
        self.assertEqual(completed.status_code, 200, completed.text)
        series = self.owner.get(f"/api/v2/tasks/{parent['id']}/series").json()["items"]
        following = next(row for row in series if row["id"] != parent["id"])
        rows = self.owner.get("/api/v2/tasks").json()["items"]
        next_child = next(row for row in rows if row["parent_task_id"] == following["id"])
        self.assertEqual(next_child["assigned_user_ids"], [2])
        self.assertEqual(next_child["title"], child["title"])

    def test_invalid_assignee_update_is_atomic(self):
        task = self.create(assigned_user_ids=[1])
        rejected = self.owner.patch(
            f"/api/v2/tasks/{task['id']}", json={"assigned_user_ids": [3]},
            headers=self.headers(),
        )
        self.assertEqual(rejected.status_code, 404)
        current = self.owner.get("/api/v2/tasks").json()["items"]
        saved = next(row for row in current if row["id"] == task["id"])
        self.assertEqual(saved["assigned_user_ids"], [1])

    def test_series_history_and_archive_open_future_only(self):
        first = self.create(due_at="2026-12-21T09:00:00", repeat_interval="weekly",
                            assigned_user_ids=[1, 2])
        done = self.owner.patch(f"/api/v2/tasks/{first['id']}", json={"is_completed": True},
                                headers=self.headers())
        self.assertEqual(done.status_code, 200)
        future = self.owner.get(f"/api/v2/tasks/{first['id']}/series").json()["items"]
        self.assertEqual(len(future), 2)
        next_task = next(item for item in future if item["id"] != first["id"])
        self.assertEqual(next_task["assigned_user_ids"], [1, 2])
        archived = self.owner.post(f"/api/v2/tasks/{first['id']}/series/archive", headers=self.headers())
        self.assertEqual(archived.status_code, 200)
        self.assertEqual(archived.json()["archived_count"], 1)
        history = self.owner.get(f"/api/v2/tasks/{first['id']}/series").json()["items"]
        original = next(item for item in history if item["id"] == first["id"])
        self.assertTrue(original["is_completed"])
        self.assertTrue(next(item for item in history if item["id"] != first["id"])["is_archived"])

    def test_archiving_open_series_also_archives_subtasks_of_future_occurrences(self):
        first = self.create(due_at="2026-12-21T09:00:00", repeat_interval="weekly")
        self.owner.patch(f"/api/v2/tasks/{first['id']}", json={"is_completed": True},
                         headers=self.headers())
        series = self.owner.get(f"/api/v2/tasks/{first['id']}/series").json()["items"]
        future = next(item for item in series if item["id"] != first["id"])
        child = self.create(parent_task_id=future["id"], due_at="2026-12-28T10:00:00")
        archived = self.owner.post(f"/api/v2/tasks/{first['id']}/series/archive",
                                   headers=self.headers())
        self.assertEqual(archived.status_code, 200, archived.text)
        self.assertEqual(archived.json()["archived_count"], 2)
        visible = self.owner.get("/api/v2/tasks").json()["items"]
        self.assertNotIn(future["id"], {item["id"] for item in visible})
        self.assertNotIn(child["id"], {item["id"] for item in visible})
        history = self.owner.get("/api/v2/tasks?include_archived=true").json()["items"]
        self.assertTrue(next(item for item in history if item["id"] == future["id"])["is_archived"])
        self.assertTrue(next(item for item in history if item["id"] == child["id"])["is_archived"])


if __name__ == "__main__":
    unittest.main()
