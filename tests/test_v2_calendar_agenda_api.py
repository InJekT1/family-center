import unittest
from datetime import datetime, timedelta

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.v2.core.config import Settings
from app.v2.core.database import Base, build_engine, build_session_factory
from app.v2.core.passwords import hash_password
from app.v2.main import create_app
from app.v2.modules.family.models import Family
from app.v2.modules.identity.models import User


class V2CalendarAgendaApiTests(unittest.TestCase):
    def setUp(self):
        self.engine = build_engine("sqlite://")
        Base.metadata.create_all(self.engine)
        self.factory = build_session_factory(self.engine)
        with Session(self.engine) as db:
            family = Family(name="Agenda", invite_code="agenda-family")
            db.add(family)
            db.flush()
            db.add_all([
                User(id=1, username="agenda-owner", display_name="Owner",
                     hashed_password=hash_password("family password"), family_id=family.id),
                User(id=2, username="agenda-member", display_name="Member",
                     hashed_password=hash_password("family password"), family_id=family.id),
            ])
            other = Family(name="Other", invite_code="agenda-other")
            db.add(other)
            db.flush()
            db.add(User(id=3, username="agenda-outsider", display_name="Outsider",
                        hashed_password=hash_password("family password"), family_id=other.id))
            db.commit()
        self.settings = Settings(session_secret="calendar-agenda-test-secret-more-than-32-bytes",
                                 database_url="sqlite://", cookie_secure=False)
        self.client = TestClient(create_app(self.settings, session_factory=self.factory))
        csrf = self.client.get("/api/v2/auth/csrf").json()["csrf_token"]
        login = self.client.post("/api/v2/auth/login",
            json={"username": "agenda-owner", "password": "family password"},
            headers={"x-csrf-token": csrf})
        self.assertEqual(login.status_code, 200)
        self.headers = {"x-csrf-token": csrf}

    def tearDown(self):
        self.client.close()
        self.engine.dispose()

    def test_agenda_includes_compact_workload_stats(self):
        self.client.post("/api/v2/tasks", json={"title": "Просроченная", "due_at": "2020-01-01T09:00:00"}, headers=self.headers)
        self.client.post("/api/v2/tasks", json={"title": "Без срока"}, headers=self.headers)
        self.client.post("/api/v2/calendar/events", json={"title": "Событие", "starts_at": "2035-01-01T10:00:00"}, headers=self.headers)
        stats = self.client.get("/api/v2/calendar/events/agenda?include_undated=true").json()["stats"]
        self.assertEqual(stats["tasks_total"], 2)
        self.assertEqual(stats["tasks_open"], 2)
        self.assertEqual(stats["tasks_overdue"], 1)
        self.assertEqual(stats["tasks_undated"], 1)
        self.assertEqual(stats["events_total"], 1)
        self.assertEqual(stats["items_total"], 3)

    def test_agenda_stats_count_overdue_and_upcoming_events(self):
        past = self.client.post("/api/v2/calendar/events", json={"title": "Прошло", "starts_at": "2020-01-01T10:00:00"}, headers=self.headers)
        soon = self.client.post("/api/v2/calendar/events", json={"title": "Скоро", "starts_at": (datetime.now() + timedelta(days=3)).isoformat()}, headers=self.headers)
        completed = self.client.post("/api/v2/calendar/events", json={"title": "Завершено", "starts_at": "2020-01-02T10:00:00"}, headers=self.headers)
        self.assertTrue(all(x.status_code == 201 for x in (past, soon, completed)))
        self.client.post(f"/api/v2/calendar/events/{completed.json()['id']}/complete", headers=self.headers)
        stats = self.client.get("/api/v2/calendar/events/agenda").json()["stats"]
        self.assertEqual(stats["events_overdue"], 1)
        self.assertEqual(stats["events_upcoming_7d"], 1)

    def test_event_can_be_duplicated_without_mutating_original_and_with_access_checks(self):
        created = self.client.post("/api/v2/calendar/events", json={
            "title": "Приём врача", "notes": "Взять документы",
            "starts_at": "2026-12-29T10:00:00", "ends_at": "2026-12-29T10:30:00",
            "is_shared": True,
        }, headers=self.headers)
        self.assertEqual(created.status_code, 201, created.text)
        original = created.json()
        copied = self.client.post(f"/api/v2/calendar/events/{original['id']}/duplicate", headers=self.headers)
        self.assertEqual(copied.status_code, 201, copied.text)
        duplicate = copied.json()
        self.assertNotEqual(duplicate["id"], original["id"])
        self.assertEqual(duplicate["title"], original["title"])
        self.assertEqual(duplicate["starts_at"], original["starts_at"])
        self.assertFalse(duplicate["is_completed"])
        self.assertEqual(len(self.client.get("/api/v2/calendar/events").json()["items"]), 2)
        outsider = TestClient(create_app(self.settings, session_factory=self.factory))
        try:
            csrf = outsider.get("/api/v2/auth/csrf").json()["csrf_token"]
            outsider.post("/api/v2/auth/login", json={"username": "agenda-outsider", "password": "family password"}, headers={"x-csrf-token": csrf})
            denied = outsider.post(f"/api/v2/calendar/events/{original['id']}/duplicate", headers={"x-csrf-token": csrf})
            self.assertEqual(denied.status_code, 404)
        finally:
            outsider.close()

    def test_agenda_sorts_mixed_timezone_timestamps_by_absolute_time(self):
        later_task = self.client.post(
            "/api/v2/tasks",
            json={"title": "Позже", "due_at": "2026-12-24T08:00:00Z"},
            headers=self.headers,
        )
        earlier_event = self.client.post(
            "/api/v2/calendar/events",
            json={"title": "Раньше", "starts_at": "2026-12-24T10:00:00+03:00"},
            headers=self.headers,
        )
        self.assertEqual(later_task.status_code, 201, later_task.text)
        self.assertEqual(earlier_event.status_code, 201, earlier_event.text)
        agenda = self.client.get("/api/v2/calendar/events/agenda").json()
        self.assertEqual(
            [(item["item_type"], item["title"]) for item in agenda["items"]],
            [("event", "Раньше"), ("task", "Позже")],
        )

    def test_agenda_can_return_only_events_or_only_tasks(self):
        task = self.client.post("/api/v2/tasks", json={"title": "Оплатить счета", "due_at": "2026-12-22T09:00:00"}, headers=self.headers)
        event = self.client.post("/api/v2/calendar/events", json={"title": "Врач", "starts_at": "2026-12-22T10:00:00"}, headers=self.headers)
        self.assertEqual(task.status_code, 201, task.text)
        self.assertEqual(event.status_code, 201, event.text)
        only_tasks = self.client.get("/api/v2/calendar/events/agenda?item_type=tasks").json()
        only_events = self.client.get("/api/v2/calendar/events/agenda?item_type=events").json()
        self.assertEqual([item["item_type"] for item in only_tasks["items"]], ["task"])
        self.assertEqual([item["item_type"] for item in only_events["items"]], ["event"])
        self.assertEqual(only_tasks["events"], [])
        self.assertEqual(only_events["tasks"], [])

    def test_agenda_merges_events_and_tasks_without_creating_duplicates(self):
        task = self.client.post("/api/v2/tasks",
            json={"title": "Оплатить счета", "due_at": "2026-12-22T09:00:00"},
            headers=self.headers)
        self.assertEqual(task.status_code, 201, task.text)
        event = self.client.post("/api/v2/calendar/events",
            json={"title": "Врач", "starts_at": "2026-12-22T10:00:00"},
            headers=self.headers)
        self.assertEqual(event.status_code, 201, event.text)
        response = self.client.get("/api/v2/calendar/events/agenda?from_at=2026-12-22T00:00:00&to_at=2026-12-22T23:59:59")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(len(data["tasks"]), 1)
        self.assertEqual(len(data["events"]), 1)
        self.assertEqual([item["item_type"] for item in data["items"]], ["task", "event"])
        self.assertEqual(data["items"][0]["source_id"], task.json()["id"])
        self.assertEqual(data["items"][1]["source_id"], event.json()["id"])
        self.assertEqual(self.client.get("/api/v2/tasks").json()["items"][0]["id"], task.json()["id"])

    def test_calendar_range_includes_events_overlapping_from_before(self):
        previous_day = self.client.post(
            "/api/v2/calendar/events",
            json={
                "title": "Поездка",
                "starts_at": "2026-12-21T20:00:00",
                "ends_at": "2026-12-22T10:00:00",
            },
            headers=self.headers,
        )
        same_day = self.client.post(
            "/api/v2/calendar/events",
            json={"title": "Встреча", "starts_at": "2026-12-22T12:00:00"},
            headers=self.headers,
        )
        already_ended = self.client.post(
            "/api/v2/calendar/events",
            json={
                "title": "Вчерашнее",
                "starts_at": "2026-12-21T08:00:00",
                "ends_at": "2026-12-21T09:00:00",
            },
            headers=self.headers,
        )
        self.assertEqual(previous_day.status_code, 201, previous_day.text)
        self.assertEqual(same_day.status_code, 201, same_day.text)
        self.assertEqual(already_ended.status_code, 201, already_ended.text)
        params = {
            "from_at": "2026-12-22T00:00:00",
            "to_at": "2026-12-22T23:59:59",
        }
        events = self.client.get("/api/v2/calendar/events", params=params).json()["items"]
        expected = {previous_day.json()["id"], same_day.json()["id"]}
        self.assertEqual({item["id"] for item in events}, expected)
        agenda = self.client.get("/api/v2/calendar/events/agenda", params=params).json()
        self.assertEqual({item["id"] for item in agenda["events"]}, expected)

    def test_agenda_respects_date_range_completion_and_archiving(self):
        one = self.client.post("/api/v2/tasks",
            json={"title": "Сегодня", "due_at": "2026-12-22T09:00:00"}, headers=self.headers).json()
        self.client.post("/api/v2/tasks",
            json={"title": "Завтра", "due_at": "2026-12-23T09:00:00"}, headers=self.headers)
        self.client.patch(f"/api/v2/tasks/{one['id']}", json={"is_completed": True}, headers=self.headers)
        response = self.client.get("/api/v2/calendar/events/agenda?from_at=2026-12-22T00:00:00&to_at=2026-12-22T23:59:59&include_completed=false")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["tasks"], [])

    def test_agenda_reports_subtask_progress_including_tasks_without_due_date(self):
        parent = self.client.post(
            "/api/v2/tasks",
            json={"title": "План поездки", "due_at": "2026-12-22T09:00:00"},
            headers=self.headers,
        )
        self.assertEqual(parent.status_code, 201, parent.text)
        done_child = self.client.post(
            "/api/v2/tasks",
            json={"title": "Документы", "parent_task_id": parent.json()["id"]},
            headers=self.headers,
        )
        open_child = self.client.post(
            "/api/v2/tasks",
            json={"title": "Чемоданы", "parent_task_id": parent.json()["id"],
                  "due_at": "2026-12-22T11:00:00"},
            headers=self.headers,
        )
        self.assertEqual(done_child.status_code, 201, done_child.text)
        self.assertEqual(open_child.status_code, 201, open_child.text)
        self.client.patch(
            f"/api/v2/tasks/{done_child.json()['id']}",
            json={"is_completed": True}, headers=self.headers,
        )
        agenda = self.client.get(
            "/api/v2/calendar/events/agenda?from_at=2026-12-22T00:00:00&to_at=2026-12-22T23:59:59"
        ).json()
        parent_item = next(item for item in agenda["items"] if item["id"] == parent.json()["id"])
        self.assertEqual(parent_item["subtask_count"], 2)
        self.assertEqual(parent_item["completed_subtask_count"], 1)

    def test_agenda_does_not_expose_private_tasks_to_other_family_member(self):
        private = self.client.post("/api/v2/tasks",
            json={"title": "Личное", "is_shared": False, "due_at": "2026-12-22T09:00:00"},
            headers=self.headers).json()
        member = TestClient(create_app(self.settings, session_factory=self.factory))
        csrf = member.get("/api/v2/auth/csrf").json()["csrf_token"]
        member.post("/api/v2/auth/login", json={"username": "agenda-member", "password": "family password"},
                    headers={"x-csrf-token": csrf})
        try:
            response = member.get("/api/v2/calendar/events/agenda?from_at=2026-12-22T00:00:00&to_at=2026-12-22T23:59:59")
            self.assertEqual(response.status_code, 200)
            self.assertNotIn(private["id"], [task["id"] for task in response.json()["tasks"]])
        finally:
            member.close()

    def test_agenda_include_completed_filters_completed_events_too(self):
        event = self.client.post("/api/v2/calendar/events", json={
            "title": "Completed event", "starts_at": "2026-12-22T10:00:00",
        }, headers=self.headers).json()
        completed = self.client.post(
            f"/api/v2/calendar/events/{event['id']}/complete", headers=self.headers
        )
        self.assertEqual(completed.status_code, 200, completed.text)
        params = {
            "from_at": "2026-12-22T00:00:00", "to_at": "2026-12-22T23:59:59",
            "include_completed": "false",
        }
        agenda = self.client.get("/api/v2/calendar/events/agenda", params=params)
        self.assertEqual(agenda.status_code, 200)
        self.assertEqual(agenda.json()["events"], [])
        self.assertEqual(agenda.json()["items"], [])


    def test_week_agenda_can_include_undated_backlog_without_leaking_private_tasks(self):
        dated = self.client.post("/api/v2/tasks", json={
            "title": "С датой", "due_at": "2026-12-22T09:00:00",
        }, headers=self.headers).json()
        undated = self.client.post("/api/v2/tasks", json={
            "title": "Без срока",
        }, headers=self.headers).json()
        private = self.client.post("/api/v2/tasks", json={
            "title": "Личная без срока", "is_shared": False,
        }, headers=self.headers).json()
        params = {
            "from_at": "2026-12-21T00:00:00",
            "to_at": "2026-12-27T23:59:59",
        }
        member = TestClient(create_app(self.settings, session_factory=self.factory))
        csrf = member.get("/api/v2/auth/csrf").json()["csrf_token"]
        login = member.post(
            "/api/v2/auth/login",
            json={"username": "agenda-member", "password": "family password"},
            headers={"x-csrf-token": csrf},
        )
        self.assertEqual(login.status_code, 200, login.text)
        try:
            day = member.get("/api/v2/calendar/events/agenda", params=params)
            self.assertEqual(day.status_code, 200, day.text)
            self.assertNotIn(undated["id"], [item["id"] for item in day.json()["tasks"]])
            week = member.get(
                "/api/v2/calendar/events/agenda",
                params={**params, "include_undated": "true"},
            )
            self.assertEqual(week.status_code, 200, week.text)
            task_ids = [item["id"] for item in week.json()["tasks"]]
            self.assertIn(dated["id"], task_ids)
            self.assertIn(undated["id"], task_ids)
            self.assertNotIn(private["id"], task_ids)
            backlog_item = next(item for item in week.json()["items"] if item["id"] == undated["id"])
            self.assertIsNone(backlog_item["starts_at"])
            self.assertEqual(backlog_item["item_type"], "task")
        finally:
            member.close()

    def test_batch_complete_advances_recurring_events_and_rejects_foreign_ids(self):
        one = self.client.post("/api/v2/calendar/events", json={
            "title": "Еженедельная встреча", "starts_at": "2026-12-22T10:00:00",
            "repeat_interval": "weekly",
        }, headers=self.headers).json()
        two = self.client.post("/api/v2/calendar/events", json={
            "title": "Разовая встреча", "starts_at": "2026-12-22T11:00:00",
        }, headers=self.headers).json()
        response = self.client.post("/api/v2/calendar/events/complete-batch", json={
            "event_ids": [one["id"], two["id"]],
        }, headers=self.headers)
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(response.json()["updated_count"], 2)
        current = self.client.get("/api/v2/calendar/events").json()["items"]
        recurring = next(row for row in current if row["id"] == one["id"])
        single = next(row for row in current if row["id"] == two["id"])
        self.assertTrue(recurring["starts_at"].startswith("2026-12-22"))
        self.assertTrue(recurring["is_completed"])
        series = self.client.get(f"/api/v2/calendar/events/{one['id']}/series").json()["items"]
        self.assertEqual(len(series), 2)
        self.assertTrue(series[1]["starts_at"].startswith("2026-12-29"))
        self.assertFalse(series[1]["is_completed"])
        self.assertTrue(single["is_completed"])
        invalid = self.client.post("/api/v2/calendar/events/complete-batch", json={
            "event_ids": [one["id"], 999999],
        }, headers=self.headers)
        self.assertEqual(invalid.status_code, 404)
        unchanged = next(row for row in self.client.get("/api/v2/calendar/events").json()["items"] if row["id"] == one["id"])
        self.assertEqual(unchanged["starts_at"], recurring["starts_at"])


if __name__ == "__main__":
    unittest.main()
