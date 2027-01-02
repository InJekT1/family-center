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


class V2TaskRecurrenceApiTests(unittest.TestCase):
    def setUp(self):
        self.engine = build_engine("sqlite://")
        Base.metadata.create_all(self.engine)
        self.factory = build_session_factory(self.engine)
        with Session(self.engine) as db:
            family = Family(name="Семья", invite_code="recurrence-family")
            db.add(family)
            db.flush()
            db.add(User(id=1, username="recurrence-owner", display_name="Owner",
                        hashed_password=hash_password("family password"), family_id=family.id))
            db.commit()
        self.settings = Settings(session_secret="task-recurrence-test-secret-more-than-32-bytes",
                                 database_url="sqlite://", cookie_secure=False)
        self.client = TestClient(create_app(self.settings, session_factory=self.factory))
        csrf = self.client.get("/api/v2/auth/csrf").json()["csrf_token"]
        response = self.client.post("/api/v2/auth/login",
                                    json={"username": "recurrence-owner", "password": "family password"},
                                    headers={"x-csrf-token": csrf})
        self.assertEqual(response.status_code, 200)
        self.headers = {"x-csrf-token": csrf}

    def tearDown(self):
        self.client.close()
        self.engine.dispose()

    def create(self, **payload):
        data = {"title": "Проверить семейный бюджет", **payload}
        response = self.client.post("/api/v2/tasks", json=data, headers=self.headers)
        self.assertEqual(response.status_code, 201, response.text)
        return response.json()

    def complete(self, task_id):
        return self.client.patch(f"/api/v2/tasks/{task_id}", json={"is_completed": True},
                                 headers=self.headers)

    def test_daily_completion_preserves_history_and_creates_next_occurrence(self):
        first = self.create(due_at="2026-12-21T09:00:00", repeat_interval="daily")
        response = self.complete(first["id"])
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()["is_completed"])
        rows = self.client.get("/api/v2/tasks").json()["items"]
        self.assertEqual(len(rows), 2)
        next_task = next(row for row in rows if row["id"] != first["id"])
        self.assertFalse(next_task["is_completed"])
        self.assertEqual(next_task["due_at"], "2026-12-22T09:00:00")
        self.assertEqual(next_task["recurrence_root_id"], first["id"])

    def test_recurring_parent_carries_active_subtasks_forward_and_shifts_deadlines(self):
        parent = self.create(due_at="2026-12-21T09:00:00", repeat_interval="weekly")
        child_response = self.client.post(
            "/api/v2/tasks",
            json={"title": "Подготовить документы", "parent_task_id": parent["id"],
                  "due_at": "2026-12-22T09:00:00"},
            headers=self.headers,
        )
        self.assertEqual(child_response.status_code, 201, child_response.text)
        child = child_response.json()
        completed = self.complete(parent["id"])
        self.assertEqual(completed.status_code, 200, completed.text)
        rows = self.client.get("/api/v2/tasks").json()["items"]
        following = next(row for row in rows if row["recurrence_root_id"] == parent["id"])
        next_child = next(row for row in rows if row["parent_task_id"] == following["id"])
        self.assertEqual(next_child["title"], child["title"])
        self.assertEqual(next_child["due_at"], "2026-12-29T09:00:00")
        self.assertFalse(next_child["is_completed"])
        self.assertEqual(next_child["repeat_interval"], "once")

    def test_repeated_completion_does_not_duplicate_next_occurrence(self):
        first = self.create(due_at="2026-12-21T09:00:00", repeat_interval="weekly")
        self.complete(first["id"])
        self.complete(first["id"])
        self.assertEqual(len(self.client.get("/api/v2/tasks").json()["items"]), 2)

    def test_monthly_recurrence_clamps_to_last_day_of_short_month(self):
        first = self.create(due_at="2027-01-31T08:30:00", repeat_interval="monthly")
        self.complete(first["id"])
        rows = self.client.get("/api/v2/tasks").json()["items"]
        following = next(row for row in rows if row["id"] != first["id"])
        self.assertEqual(following["due_at"], "2027-02-28T08:30:00")

    def test_custom_next_date_is_one_off_then_series_stops(self):
        first = self.create(due_at="2026-12-21T09:00:00", repeat_interval="custom",
                            custom_next_at="2026-12-27T09:00:00")
        self.complete(first["id"])
        rows = self.client.get("/api/v2/tasks").json()["items"]
        following = next(row for row in rows if row["id"] != first["id"])
        self.assertEqual(following["due_at"], "2026-12-27T09:00:00")
        self.assertEqual(following["repeat_interval"], "once")
        self.assertIsNone(following["custom_next_at"])

    def test_switching_custom_recurrence_to_weekly_clears_custom_date(self):
        first = self.create(due_at="2026-12-21T09:00:00", repeat_interval="custom",
                            custom_next_at="2026-12-27T09:00:00")
        response = self.client.patch(
            f"/api/v2/tasks/{first['id']}",
            json={"repeat_interval": "weekly"},
            headers=self.headers,
        )
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(response.json()["repeat_interval"], "weekly")
        self.assertIsNone(response.json()["custom_next_at"])

    def test_switching_custom_recurrence_to_once_clears_custom_date(self):
        first = self.create(due_at="2026-12-21T09:00:00", repeat_interval="custom",
                            custom_next_at="2026-12-27T09:00:00")
        response = self.client.patch(
            f"/api/v2/tasks/{first['id']}",
            json={"repeat_interval": "once"},
            headers=self.headers,
        )
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(response.json()["repeat_interval"], "once")
        self.assertIsNone(response.json()["custom_next_at"])

    def test_switching_to_custom_recurrence_requires_and_saves_new_date(self):
        first = self.create(due_at="2026-12-21T09:00:00", repeat_interval="weekly")
        response = self.client.patch(
            f"/api/v2/tasks/{first['id']}",
            json={"repeat_interval": "custom", "custom_next_at": "2026-12-29T09:00:00"},
            headers=self.headers,
        )
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(response.json()["repeat_interval"], "custom")
        self.assertEqual(response.json()["custom_next_at"], "2026-12-29T09:00:00")

    def test_recurring_task_requires_due_date(self):
        response = self.client.post("/api/v2/tasks",
                                    json={"title": "Без срока", "repeat_interval": "daily"},
                                    headers=self.headers)
        self.assertEqual(response.status_code, 422)

    def test_batch_completion_creates_next_occurrence_once(self):
        first = self.create(due_at="2026-12-21T09:00:00", repeat_interval="weekly")
        response = self.client.post("/api/v2/tasks/complete-batch",
                                    json={"task_ids": [first["id"]]}, headers=self.headers)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(self.client.get("/api/v2/tasks").json()["items"]), 2)


    def test_batch_completion_carries_subtasks_under_generated_parent(self):
        parent = self.create(due_at="2026-12-21T09:00:00", repeat_interval="weekly")
        child_response = self.client.post(
            "/api/v2/tasks",
            json={"title": "Проверить документы", "parent_task_id": parent["id"],
                  "due_at": "2026-12-22T09:00:00"},
            headers=self.headers,
        )
        self.assertEqual(child_response.status_code, 201, child_response.text)
        response = self.client.post("/api/v2/tasks/complete-batch",
                                    json={"task_ids": [parent["id"]]}, headers=self.headers)
        self.assertEqual(response.status_code, 200, response.text)
        rows = self.client.get("/api/v2/tasks").json()["items"]
        following = next(row for row in rows if row["recurrence_root_id"] == parent["id"])
        carried = next(row for row in rows if row["parent_task_id"] == following["id"])
        self.assertEqual(carried["title"], "Проверить документы")
        self.assertEqual(carried["due_at"], "2026-12-29T09:00:00")
        self.assertFalse(carried["is_completed"])



if __name__ == "__main__":
    unittest.main()
