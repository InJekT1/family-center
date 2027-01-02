import unittest
from types import SimpleNamespace

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.v2.core.config import Settings
from app.v2.core.database import Base, build_engine, build_session_factory
from app.v2.core.passwords import hash_password
from app.v2.main import create_app
from app.v2.modules.family.models import Family
from app.v2.modules.identity.models import User
from app.v2.modules.tasks.models import Task
from app.v2.modules.calendar.models import CalendarEvent
from app.v2.modules.tasks import repository as task_repository
from app.v2.modules.calendar import repository as calendar_repository
from app.v2.modules.calendar.service import can_view_event


class V2TaskCalendarApiTests(unittest.TestCase):
    def setUp(self):
        self.engine = build_engine("sqlite://")
        Base.metadata.create_all(self.engine)
        self.factory = build_session_factory(self.engine)
        with Session(self.engine) as db:
            family = Family(name="Семья А", invite_code="family-a")
            other = Family(name="Семья Б", invite_code="family-b")
            db.add_all([family, other])
            db.flush()
            self.family_id = family.id
            foreign_task = Task(family_id=other.id, created_by=1, title="Чужая задача")
            db.add_all([
                User(id=1, username="member-a", display_name="Участник",
                     hashed_password=hash_password("family password"), family_id=family.id),
                User(id=2, username="member-b", display_name="Второй участник",
                     hashed_password=hash_password("family password"), family_id=family.id),
                User(id=3, username="space-owner", display_name="Владелец личного пространства",
                     hashed_password=hash_password("owner password"), family_id=None),
                User(id=4, username="space-guest", display_name="Гость личного пространства",
                     hashed_password=hash_password("guest password"), family_id=None),
            ])
            db.flush()
            foreign_task.created_by = 1
            db.add(foreign_task)
            db.commit()
            self.foreign_task_id = foreign_task.id
        settings = Settings(
            session_secret="task-calendar-test-secret-more-than-32-bytes",
            database_url="sqlite://", cookie_secure=False,
        )
        self.app = create_app(settings, session_factory=self.factory)
        self.client = TestClient(self.app)
        csrf = self.client.get("/api/v2/auth/csrf").json()["csrf_token"]
        login = self.client.post(
            "/api/v2/auth/login",
            json={"username": "member-a", "password": "family password"},
            headers={"x-csrf-token": csrf},
        )
        self.assertEqual(login.status_code, 200)
        self.csrf = csrf

    def tearDown(self):
        self.client.close()
        self.engine.dispose()

    def headers(self):
        return {"x-csrf-token": self.csrf}

    def test_standalone_user_tasks_are_private_and_fully_editable(self):
        with Session(self.engine) as db:
            db.add(User(username="standalone-task-user", display_name="Личный",
                        hashed_password=hash_password("standalone task password"), family_id=None))
            db.commit()
        client = TestClient(self.app)
        csrf = client.get("/api/v2/auth/csrf").json()["csrf_token"]
        login = client.post("/api/v2/auth/login", json={
            "username": "standalone-task-user", "password": "standalone task password",
        }, headers={"x-csrf-token": csrf})
        self.assertEqual(login.status_code, 200, login.text)
        headers = {"x-csrf-token": csrf}
        try:
            created = client.post("/api/v2/tasks", json={"title": "Личная задача"}, headers=headers)
            self.assertEqual(created.status_code, 201, created.text)
            task_id = created.json()["id"]
            with Session(self.engine) as db:
                owner_id = db.query(User.id).filter_by(username="standalone-task-user").scalar()
                stored_task = db.get(Task, task_id)
                self.assertEqual(stored_task.workspace_owner_id, owner_id)
                self.assertEqual(stored_task.created_by, owner_id)
            self.assertEqual([x["title"] for x in client.get("/api/v2/tasks").json()["items"]], ["Личная задача"])
            self.assertEqual(self.client.get("/api/v2/tasks").json()["items"], [])
            updated = client.patch(f"/api/v2/tasks/{task_id}", json={"title": "Изменённая задача"}, headers=headers)
            self.assertEqual(updated.status_code, 200, updated.text)
            self.assertEqual(client.delete(f"/api/v2/tasks/{task_id}", headers=headers).status_code, 204)
            event = client.post("/api/v2/calendar/events", json={
                "title": "Личное событие", "starts_at": "2027-01-15T10:00:00",
            }, headers=headers)
            self.assertEqual(event.status_code, 201, event.text)
            event_id = event.json()["id"]
            with Session(self.engine) as db:
                stored_event = db.get(CalendarEvent, event_id)
                self.assertEqual(stored_event.workspace_owner_id, owner_id)
                self.assertEqual(stored_event.created_by, owner_id)
            self.assertEqual([x["title"] for x in client.get("/api/v2/calendar/events").json()["items"]],
                             ["Личное событие"])
            self.assertEqual(self.client.get("/api/v2/calendar/events").json()["items"], [])
            changed_event = client.patch(f"/api/v2/calendar/events/{event_id}", json={
                "title": "Обновлённое событие", "starts_at": "2027-01-15T11:00:00",
            }, headers=headers)
            self.assertEqual(changed_event.status_code, 200, changed_event.text)
            self.assertEqual(client.delete(f"/api/v2/calendar/events/{event_id}", headers=headers).status_code, 204)
        finally:
            client.close()

    def test_family_task_repository_helpers_preserve_private_visibility(self):
        with Session(self.engine) as db:
            private = Task(family_id=self.family_id, created_by=2, title="Чужая личная задача",
                           is_shared=False)
            shared = Task(family_id=self.family_id, created_by=2, title="Общая задача",
                          is_shared=True)
            db.add_all([private, shared])
            db.flush()
            private_child = Task(family_id=self.family_id, created_by=2,
                                 title="Приватная подзадача", is_shared=False,
                                 parent_task_id=private.id)
            shared_child = Task(family_id=self.family_id, created_by=2,
                                title="Общая подзадача", is_shared=True,
                                parent_task_id=shared.id)
            db.add_all([private_child, shared_child])
            db.commit()
            self.assertIsNone(task_repository.get_task(db, self.family_id, private.id, 1, True))
            self.assertIsNotNone(task_repository.get_task(db, self.family_id, shared.id, 1, True))
            self.assertEqual(task_repository.get_children(db, self.family_id, private.id, 1, True), [])
            self.assertEqual(task_repository.get_children(db, self.family_id, shared.id, 1, True),
                             [shared_child])
            visible_ids = {row.id for row in task_repository.get_tasks_by_ids(
                db, self.family_id, [private.id, shared.id], 1, True
            )}
            self.assertEqual(visible_ids, {shared.id})
            self.assertEqual(task_repository.list_series(
                db, self.family_id, private.id, 1, True
            ), [])
            self.assertEqual(task_repository.list_series(
                db, self.family_id, shared.id, 1, True
            ), [shared])

    def test_calendar_creator_and_workspace_owner_can_see_shared_restricted_events(self):
        event = CalendarEvent(
            family_id=self.family_id, created_by=4, title="Событие с ограниченным списком",
            starts_at=__import__("datetime").datetime(2027, 1, 15, 10),
            is_shared=True, allowed_users="2",
        )
        guest_creator = SimpleNamespace(
            id=4, family_id=self.family_id, is_admin=False,
            workspace_is_guest=True, workspace_is_owner=False,
        )
        workspace_owner = SimpleNamespace(
            id=1, family_id=self.family_id, is_admin=False,
            workspace_is_guest=False, workspace_is_owner=True,
        )
        unrelated_member = SimpleNamespace(
            id=3, family_id=self.family_id, is_admin=False,
            workspace_is_guest=False, workspace_is_owner=False,
        )
        self.assertTrue(can_view_event(event, guest_creator))
        self.assertTrue(can_view_event(event, workspace_owner))
        self.assertFalse(can_view_event(event, unrelated_member))

    def test_family_calendar_series_repository_hides_private_occurrences_for_guest(self):
        from datetime import datetime
        with Session(self.engine) as db:
            private = CalendarEvent(
                family_id=self.family_id, created_by=2, title="Личная серия",
                starts_at=datetime(2027, 1, 15, 9), is_shared=False,
            )
            shared = CalendarEvent(
                family_id=self.family_id, created_by=2, title="Общая серия",
                starts_at=datetime(2027, 1, 15, 10), is_shared=True,
            )
            db.add_all([private, shared])
            db.flush()
            private_next = CalendarEvent(
                family_id=self.family_id, created_by=2, title="Личная серия",
                starts_at=datetime(2027, 1, 22, 9), is_shared=False,
                recurrence_root_id=private.id,
            )
            shared_next = CalendarEvent(
                family_id=self.family_id, created_by=2, title="Общая серия",
                starts_at=datetime(2027, 1, 22, 10), is_shared=True,
                recurrence_root_id=shared.id,
            )
            db.add_all([private_next, shared_next])
            db.commit()
            visible = calendar_repository.list_series(
                db, self.family_id, shared.id, owner_id=1, include_private=False
            )
            self.assertEqual({row.id for row in visible}, {shared.id, shared_next.id})
            hidden = calendar_repository.list_series(
                db, self.family_id, private.id, owner_id=1, include_private=False
            )
            self.assertEqual(hidden, [])

    def test_standalone_task_queries_use_workspace_owner_not_record_author(self):
        with Session(self.engine) as db:
            db.add_all([
                Task(family_id=None, workspace_owner_id=3, created_by=4,
                     title="Общая задача гостя", is_shared=True),
                Task(family_id=None, workspace_owner_id=3, created_by=3,
                     title="Личная задача владельца", is_shared=False),
                Task(family_id=None, workspace_owner_id=4, created_by=4,
                     title="Чужая задача", is_shared=True),
            ])
            db.commit()
            owner_rows = task_repository.list_tasks(db, None, 3)
            shared_rows = task_repository.list_tasks(db, None, 3, include_private=False)
            self.assertEqual({row.title for row in owner_rows}, {
                "Общая задача гостя", "Личная задача владельца",
            })
            self.assertEqual([row.title for row in shared_rows], ["Общая задача гостя"])
            guest_authored = next(row for row in owner_rows if row.title == "Общая задача гостя")
            self.assertIsNotNone(task_repository.get_task(db, None, guest_authored.id, 3))
            self.assertIsNone(task_repository.get_task(db, None, guest_authored.id, 4))

    def test_standalone_calendar_queries_use_workspace_owner_not_record_author(self):
        from datetime import datetime
        with Session(self.engine) as db:
            db.add_all([
                CalendarEvent(family_id=None, workspace_owner_id=3, created_by=4,
                              title="Общее событие гостя", starts_at=datetime(2027, 1, 15, 10), is_shared=True),
                CalendarEvent(family_id=None, workspace_owner_id=3, created_by=3,
                              title="Личное событие владельца", starts_at=datetime(2027, 1, 15, 9), is_shared=False),
                CalendarEvent(family_id=None, workspace_owner_id=4, created_by=4,
                              title="Чужое событие", starts_at=datetime(2027, 1, 15, 11)),
            ])
            db.commit()
            owner_rows = calendar_repository.list_events(db, None, owner_id=3)
            self.assertEqual({row.title for row in owner_rows}, {
                "Общее событие гостя", "Личное событие владельца",
            })
            shared_rows = calendar_repository.list_events(db, None, owner_id=3, include_private=False)
            self.assertEqual([row.title for row in shared_rows], ["Общее событие гостя"])
            self.assertEqual(len(calendar_repository.list_series(db, None, shared_rows[0].id, 3, False)), 1)
            event = next(row for row in owner_rows if row.title == "Общее событие гостя")
            self.assertIsNotNone(calendar_repository.get_event(db, None, event.id, 3))
            self.assertIsNone(calendar_repository.get_event(db, None, event.id, 4))

    def test_tasks_crud_and_family_isolation(self):
        listing = self.client.get("/api/v2/tasks")
        self.assertEqual(listing.status_code, 200)
        self.assertEqual(listing.json()["items"], [])
        created = self.client.post(
            "/api/v2/tasks",
            json={"title": "Купить продукты", "notes": "Молоко и хлеб"},
            headers=self.headers(),
        )
        self.assertEqual(created.status_code, 201)
        task_id = created.json()["id"]
        dashboard = self.client.get("/api/v2/dashboard/snapshot")
        self.assertEqual(dashboard.status_code, 200)
        self.assertEqual(dashboard.json()["tasks"]["open"], 1)
        changed = self.client.patch(
            f"/api/v2/tasks/{task_id}",
            json={"is_completed": True},
            headers=self.headers(),
        )
        self.assertTrue(changed.json()["is_completed"])
        foreign = self.client.get("/api/v2/tasks").json()["items"]
        self.assertNotIn(self.foreign_task_id, [item["id"] for item in foreign])
        self.assertEqual(
            self.client.patch(
                f"/api/v2/tasks/{self.foreign_task_id}",
                json={"title": "Подмена"},
                headers=self.headers(),
            ).status_code,
            404,
        )
        self.assertEqual(
            self.client.delete(f"/api/v2/tasks/{task_id}", headers=self.headers()).status_code,
            204,
        )

    def test_dashboard_marks_task_due_earlier_today_as_overdue_by_clock_time(self):
        from datetime import datetime, timedelta
        from zoneinfo import ZoneInfo

        due_at = datetime.now(ZoneInfo("Europe/Moscow")).replace(tzinfo=None) - timedelta(minutes=5)
        created = self.client.post("/api/v2/tasks", json={
            "title": "Срок уже прошёл сегодня", "due_at": due_at.isoformat(),
        }, headers=self.headers())
        self.assertEqual(created.status_code, 201, created.text)

        snapshot = self.client.get("/api/v2/dashboard/snapshot")
        self.assertEqual(snapshot.status_code, 200)
        priority = next(
            item for item in snapshot.json()["priority_items"]
            if item["title"] == "Срок уже прошёл сегодня"
        )
        self.assertEqual(priority["detail"], "Просрочено")

    def test_task_duplicate_copies_content_and_recurrence_becomes_one_off(self):
        created = self.client.post("/api/v2/tasks", json={
            "title": "Подготовить поездку", "notes": "Проверить документы",
            "due_at": "2026-12-30T09:00:00", "repeat_interval": "weekly",
        }, headers=self.headers())
        self.assertEqual(created.status_code, 201, created.text)
        copied = self.client.post(f"/api/v2/tasks/{created.json()['id']}/duplicate", headers=self.headers())
        self.assertEqual(copied.status_code, 201, copied.text)
        self.assertNotEqual(copied.json()["id"], created.json()["id"])
        self.assertEqual(copied.json()["title"], created.json()["title"])
        self.assertEqual(copied.json()["notes"], created.json()["notes"])
        self.assertEqual(copied.json()["due_at"], created.json()["due_at"])
        self.assertEqual(copied.json()["repeat_interval"], "once")
        self.assertFalse(copied.json()["is_completed"])

    def test_task_list_can_filter_overdue_upcoming_and_undated_open_tasks(self):
        from datetime import datetime, timedelta
        overdue = self.client.post("/api/v2/tasks", json={"title": "Просрочена", "due_at": "2020-01-01T09:00:00"}, headers=self.headers())
        upcoming = self.client.post("/api/v2/tasks", json={"title": "Предстоит", "due_at": (datetime.utcnow() + timedelta(days=2)).isoformat()}, headers=self.headers())
        undated = self.client.post("/api/v2/tasks", json={"title": "Без срока"}, headers=self.headers())
        completed = self.client.post("/api/v2/tasks", json={"title": "Закрыта", "due_at": "2020-01-01T09:00:00"}, headers=self.headers())
        self.assertTrue(all(item.status_code == 201 for item in (overdue, upcoming, undated, completed)))
        self.client.patch(f"/api/v2/tasks/{completed.json()['id']}", json={"is_completed": True}, headers=self.headers())
        self.assertEqual([x["id"] for x in self.client.get("/api/v2/tasks?due_state=overdue").json()["items"]], [overdue.json()["id"]])
        self.assertEqual([x["id"] for x in self.client.get("/api/v2/tasks?due_state=upcoming").json()["items"]], [upcoming.json()["id"]])
        self.assertEqual([x["id"] for x in self.client.get("/api/v2/tasks?due_state=undated").json()["items"]], [undated.json()["id"]])
        self.assertEqual(self.client.get("/api/v2/tasks?due_state=invalid").status_code, 422)

    def test_task_list_search_matches_title_and_notes(self):
        first = self.client.post("/api/v2/tasks", json={"title": "Купить молоко", "notes": "Безлактозное"}, headers=self.headers())
        second = self.client.post("/api/v2/tasks", json={"title": "Записать ребёнка", "notes": "К врачу"}, headers=self.headers())
        self.assertEqual(first.status_code, 201, first.text)
        self.assertEqual(second.status_code, 201, second.text)
        self.assertEqual([x["title"] for x in self.client.get("/api/v2/tasks?q=молоко").json()["items"]], ["Купить молоко"])
        self.assertEqual([x["title"] for x in self.client.get("/api/v2/tasks?q=купить").json()["items"]], ["Купить молоко"])
        self.assertEqual([x["title"] for x in self.client.get("/api/v2/tasks?q=врачу").json()["items"]], ["Записать ребёнка"])
        self.assertEqual(self.client.get("/api/v2/tasks?q=не-найти").json()["items"], [])

    def test_task_list_can_be_filtered_by_assignee(self):
        first = self.client.post("/api/v2/tasks", json={
            "title": "Задача супругу", "assigned_user_ids": [2], "is_shared": True,
        }, headers=self.headers())
        second = self.client.post("/api/v2/tasks", json={
            "title": "Моя задача", "assigned_user_ids": [1],
        }, headers=self.headers())
        self.assertEqual(first.status_code, 201, first.text)
        self.assertEqual(second.status_code, 201, second.text)
        spouse_tasks = self.client.get("/api/v2/tasks?assignee_id=2").json()["items"]
        self.assertEqual([item["title"] for item in spouse_tasks], ["Задача супругу"])
        self.assertEqual(self.client.get("/api/v2/tasks?assignee_id=999").json()["items"], [])

    def test_task_list_serializes_assignees_consistently_for_multiple_tasks(self):
        first = self.client.post(
            "/api/v2/tasks", json={"title": "Первая", "assigned_user_ids": [1, 2], "is_shared": True},
            headers=self.headers(),
        )
        second = self.client.post(
            "/api/v2/tasks", json={"title": "Вторая", "assigned_user_ids": [2], "is_shared": True},
            headers=self.headers(),
        )
        self.assertEqual(first.status_code, 201, first.text)
        self.assertEqual(second.status_code, 201, second.text)
        listing = self.client.get("/api/v2/tasks").json()["items"]
        by_id = {item["id"]: item["assigned_user_ids"] for item in listing}
        self.assertEqual(by_id[first.json()["id"]], [1, 2])
        self.assertEqual(by_id[second.json()["id"]], [2])

    def test_calendar_crud_and_invalid_time_range(self):
        invalid = self.client.post(
            "/api/v2/calendar/events",
            json={"title": "Некорректное", "starts_at": "2026-12-20T12:00:00",
                  "ends_at": "2026-12-20T11:00:00"},
            headers=self.headers(),
        )
        self.assertEqual(invalid.status_code, 422)
        created = self.client.post(
            "/api/v2/calendar/events",
            json={"title": "Детский сад", "starts_at": "2026-12-20T09:00:00",
                  "ends_at": "2026-12-20T10:00:00"},
            headers=self.headers(),
        )
        self.assertEqual(created.status_code, 201)
        event_id = created.json()["id"]
        self.assertEqual(len(self.client.get("/api/v2/calendar/events").json()["items"]), 1)
        updated = self.client.patch(
            f"/api/v2/calendar/events/{event_id}",
            json={"title": "Утренник"},
            headers=self.headers(),
        )
        self.assertEqual(updated.json()["title"], "Утренник")
        self.assertEqual(
            self.client.delete(
                f"/api/v2/calendar/events/{event_id}", headers=self.headers()
            ).status_code,
            204,
        )


    def test_calendar_batch_delete_is_atomic_for_missing_or_foreign_events(self):
        first = self.client.post("/api/v2/calendar/events", json={
            "title": "Первое событие", "starts_at": "2026-12-24T09:00:00",
        }, headers=self.headers())
        self.assertEqual(first.status_code, 201)
        with Session(self.engine) as db:
            foreign = CalendarEvent(family_id=2, created_by=1, title="Чужое событие",
                                    starts_at=__import__("datetime").datetime(2026, 12, 24, 10, 0),
                                    is_shared=True, allowed_users="")
            db.add(foreign)
            db.commit()
            foreign_id = foreign.id
        denied = self.client.post("/api/v2/calendar/events/delete-batch",
                                  json={"event_ids": [first.json()["id"], foreign_id]}, headers=self.headers())
        self.assertEqual(denied.status_code, 404)
        self.assertEqual(len(self.client.get("/api/v2/calendar/events").json()["items"]), 1)
        second = self.client.post("/api/v2/calendar/events", json={
            "title": "Второе событие", "starts_at": "2026-12-25T09:00:00",
        }, headers=self.headers())
        deleted = self.client.post("/api/v2/calendar/events/delete-batch",
                                   json={"event_ids": [first.json()["id"], second.json()["id"]]}, headers=self.headers())
        self.assertEqual(deleted.status_code, 200, deleted.text)
        self.assertEqual(deleted.json()["deleted_count"], 2)
        self.assertEqual(self.client.get("/api/v2/calendar/events").json()["items"], [])

    def test_calendar_complete_batch_updates_recurring_events_in_one_request(self):
        first = self.client.post("/api/v2/calendar/events", json={
            "title": "Еженедельное событие", "starts_at": "2026-12-21T09:00:00",
            "repeat_interval": "weekly",
        }, headers=self.headers())
        second = self.client.post("/api/v2/calendar/events", json={
            "title": "Разовое событие", "starts_at": "2026-12-22T10:00:00",
        }, headers=self.headers())
        self.assertEqual(first.status_code, 201, first.text)
        self.assertEqual(second.status_code, 201, second.text)
        response = self.client.post("/api/v2/calendar/events/complete-batch", json={
            "event_ids": [first.json()["id"], second.json()["id"]],
        }, headers=self.headers())
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(response.json()["updated_count"], 2)
        by_id = {item["id"]: item for item in response.json()["items"]}
        self.assertEqual(by_id[first.json()["id"]]["starts_at"], "2026-12-21T09:00:00")
        self.assertTrue(by_id[first.json()["id"]]["is_completed"])
        self.assertTrue(by_id[second.json()["id"]]["is_completed"])
        persisted = {item["id"]: item for item in self.client.get("/api/v2/calendar/events").json()["items"]}
        self.assertEqual(persisted[first.json()["id"]]["starts_at"], "2026-12-21T09:00:00")
        self.assertTrue(persisted[second.json()["id"]]["is_completed"])
        generated = self.client.get("/api/v2/calendar/events/" + str(first.json()["id"]) + "/series").json()["items"]
        self.assertEqual(generated[1]["starts_at"], "2026-12-28T09:00:00")

    def test_calendar_complete_batch_rejects_duplicate_ids(self):
        event = self.client.post("/api/v2/calendar/events", json={
            "title": "Одно событие", "starts_at": "2026-12-21T09:00:00",
        }, headers=self.headers())
        self.assertEqual(event.status_code, 201)
        response = self.client.post("/api/v2/calendar/events/complete-batch", json={
            "event_ids": [event.json()["id"], event.json()["id"]],
        }, headers=self.headers())
        self.assertEqual(response.status_code, 422)
        persisted = self.client.get("/api/v2/calendar/events").json()["items"]
        self.assertFalse(persisted[0]["is_completed"])

    def test_calendar_recurrence_preserves_completed_occurrence_and_creates_next(self):
        created = self.client.post(
            "/api/v2/calendar/events",
            json={"title": "Плановый осмотр", "starts_at": "2026-01-31T09:00:00",
                  "repeat_interval": "monthly"},
            headers=self.headers(),
        )
        self.assertEqual(created.status_code, 201)
        event_id = created.json()["id"]
        completed = self.client.post(
            f"/api/v2/calendar/events/{event_id}/complete", headers=self.headers()
        )
        self.assertEqual(completed.status_code, 200)
        self.assertEqual(completed.json()["starts_at"], "2026-01-31T09:00:00")
        self.assertTrue(completed.json()["is_completed"])
        series = self.client.get(f"/api/v2/calendar/events/{event_id}/series")
        self.assertEqual(series.status_code, 200)
        self.assertEqual(len(series.json()["items"]), 2)
        self.assertEqual(series.json()["items"][1]["starts_at"], "2026-02-28T09:00:00")
        self.assertEqual(series.json()["items"][1]["recurrence_root_id"], event_id)

        custom = self.client.post(
            "/api/v2/calendar/events",
            json={"title": "Повтор по дате", "starts_at": "2026-01-01T10:00:00",
                  "repeat_interval": "custom", "custom_next_at": "2026-01-17T10:00:00"},
            headers=self.headers(),
        )
        self.assertEqual(custom.status_code, 201)
        custom_id = custom.json()["id"]
        completed_custom = self.client.post(
            f"/api/v2/calendar/events/{custom_id}/complete", headers=self.headers()
        )
        self.assertTrue(completed_custom.json()["is_completed"])
        custom_series = self.client.get(f"/api/v2/calendar/events/{custom_id}/series").json()["items"]
        self.assertEqual(custom_series[1]["starts_at"], "2026-01-17T10:00:00")
        self.assertEqual(custom_series[1]["repeat_interval"], "once")
        self.assertIsNone(custom_series[1]["custom_next_at"])

    def test_calendar_series_support_single_following_and_all_scopes(self):
        created = self.client.post("/api/v2/calendar/events", json={
            "title": "Исходное событие", "starts_at": "2026-01-01T10:00:00",
            "repeat_interval": "weekly",
        }, headers=self.headers())
        root_id = created.json()["id"]
        self.client.post(f"/api/v2/calendar/events/{root_id}/complete", headers=self.headers())
        series = self.client.get(f"/api/v2/calendar/events/{root_id}/series").json()["items"]
        self.assertEqual(len(series), 2)
        second_id = series[1]["id"]
        single = self.client.patch(f"/api/v2/calendar/events/{second_id}?scope=single", json={
            "title": "Только одно событие",
        }, headers=self.headers())
        self.assertEqual(single.status_code, 200, single.text)
        self.assertEqual(single.json()["repeat_interval"], "once")
        series = self.client.get(f"/api/v2/calendar/events/{root_id}/series").json()["items"]
        self.assertEqual(len(series), 3)
        self.assertEqual(series[0]["title"], "Исходное событие")
        self.assertEqual(series[1]["title"], "Только одно событие")
        self.assertEqual(series[2]["title"], "Исходное событие")
        following = self.client.patch(f"/api/v2/calendar/events/{second_id}?scope=following", json={
            "title": "Текущие и будущие",
        }, headers=self.headers())
        self.assertEqual(following.status_code, 200, following.text)
        series = self.client.get(f"/api/v2/calendar/events/{root_id}/series").json()["items"]
        self.assertEqual(series[0]["title"], "Исходное событие")
        self.assertEqual(series[1]["title"], "Текущие и будущие")
        self.assertEqual(series[2]["title"], "Текущие и будущие")
        all_updated = self.client.patch(f"/api/v2/calendar/events/{second_id}?scope=all", json={
            "title": "Вся серия",
        }, headers=self.headers())
        self.assertEqual(all_updated.status_code, 200, all_updated.text)
        series = self.client.get(f"/api/v2/calendar/events/{root_id}/series").json()["items"]
        self.assertTrue(all(item["title"] == "Вся серия" for item in series))
        removed = self.client.delete(f"/api/v2/calendar/events/{second_id}?scope=following",
                                     headers=self.headers())
        self.assertEqual(removed.status_code, 204)
        remaining = self.client.get(f"/api/v2/calendar/events/{root_id}/series").json()["items"]
        self.assertEqual(len(remaining), 1)
        self.assertEqual(remaining[0]["id"], root_id)


    def test_calendar_deleting_single_recurring_occurrence_preserves_future_schedule(self):
        root = self.client.post("/api/v2/calendar/events", json={
            "title": "Еженедельный осмотр", "starts_at": "2026-01-01T10:00:00",
            "repeat_interval": "weekly",
        }, headers=self.headers())
        self.assertEqual(root.status_code, 201, root.text)
        root_id = root.json()["id"]

        deleted = self.client.delete(
            f"/api/v2/calendar/events/{root_id}?scope=single",
            headers=self.headers(),
        )
        self.assertEqual(deleted.status_code, 204)
        events = self.client.get("/api/v2/calendar/events").json()["items"]
        self.assertEqual(len(events), 1)
        successor = events[0]
        self.assertEqual(successor["starts_at"], "2026-01-08T10:00:00")
        self.assertEqual(successor["repeat_interval"], "weekly")
        self.assertIsNone(successor["recurrence_root_id"])

    def test_calendar_skipping_last_generated_occurrence_creates_following_one(self):
        root = self.client.post("/api/v2/calendar/events", json={
            "title": "Контрольный визит", "starts_at": "2026-01-01T10:00:00",
            "repeat_interval": "weekly",
        }, headers=self.headers())
        root_id = root.json()["id"]
        self.client.post(f"/api/v2/calendar/events/{root_id}/complete", headers=self.headers())
        series = self.client.get(f"/api/v2/calendar/events/{root_id}/series").json()["items"]
        current_id = series[-1]["id"]
        deleted = self.client.delete(
            f"/api/v2/calendar/events/{current_id}?scope=single",
            headers=self.headers(),
        )
        self.assertEqual(deleted.status_code, 204)
        series = self.client.get(f"/api/v2/calendar/events/{root_id}/series").json()["items"]
        self.assertEqual(len(series), 2)
        self.assertEqual(series[-1]["starts_at"], "2026-01-15T10:00:00")

    def test_calendar_rejects_invalid_custom_repeat_and_unknown_member(self):
        invalid = self.client.post(
            "/api/v2/calendar/events",
            json={"title": "Без даты", "starts_at": "2026-01-01T10:00:00",
                  "repeat_interval": "custom"},
            headers=self.headers(),
        )
        self.assertEqual(invalid.status_code, 422)
        outsider = self.client.post(
            "/api/v2/calendar/events",
            json={"title": "Чужой участник", "starts_at": "2026-01-01T10:00:00",
                  "allowed_user_ids": [99999]},
            headers=self.headers(),
        )
        self.assertEqual(outsider.status_code, 409)


    def test_calendar_visibility_and_author_permissions(self):
        shared = self.client.post(
            "/api/v2/calendar/events",
            json={"title": "Семейное событие", "starts_at": "2026-12-22T12:00:00",
                  "is_shared": True},
            headers=self.headers(),
        )
        private = self.client.post(
            "/api/v2/calendar/events",
            json={"title": "Личное событие", "starts_at": "2026-12-22T13:00:00",
                  "is_shared": False},
            headers=self.headers(),
        )
        self.assertEqual(shared.status_code, 201)
        self.assertEqual(private.status_code, 201)
        second = TestClient(create_app(
            Settings(session_secret="task-calendar-test-secret-more-than-32-bytes",
                    database_url="sqlite://", cookie_secure=False),
            session_factory=self.factory,
        ))
        try:
            csrf = second.get("/api/v2/auth/csrf").json()["csrf_token"]
            login = second.post(
                "/api/v2/auth/login",
                json={"username": "member-b", "password": "family password"},
                headers={"x-csrf-token": csrf},
            )
            self.assertEqual(login.status_code, 200)
            visible = second.get("/api/v2/calendar/events").json()["items"]
            visible_ids = {item["id"] for item in visible}
            self.assertIn(shared.json()["id"], visible_ids)
            self.assertNotIn(private.json()["id"], visible_ids)
            self.assertEqual(second.patch(
                f"/api/v2/calendar/events/{shared.json()['id']}",
                json={"title": "Подмена"}, headers={"x-csrf-token": csrf},
            ).status_code, 403)
            self.assertEqual(second.delete(
                f"/api/v2/calendar/events/{shared.json()['id']}",
                headers={"x-csrf-token": csrf},
            ).status_code, 403)
        finally:
            second.close()

    def test_calendar_rejects_unknown_payload_fields(self):
        response = self.client.post(
            "/api/v2/calendar/events",
            json={"title": "Событие", "starts_at": "2026-12-22T12:00:00",
                  "unexpected_field": "ignored data"},
            headers=self.headers(),
        )
        self.assertEqual(response.status_code, 422)

    def test_task_list_can_be_filtered_by_due_date_range(self):
        first = self.client.post("/api/v2/tasks", json={
            "title": "До диапазона", "due_at": "2026-12-20T09:00:00",
        }, headers=self.headers()).json()
        inside = self.client.post("/api/v2/tasks", json={
            "title": "В диапазоне", "due_at": "2026-12-22T09:00:00",
        }, headers=self.headers()).json()
        self.client.post("/api/v2/tasks", json={"title": "Без срока"}, headers=self.headers())
        params = {"due_from": "2026-12-21T00:00:00", "due_to": "2026-12-23T00:00:00"}
        response = self.client.get("/api/v2/tasks", params=params)
        self.assertEqual(response.status_code, 200)
        self.assertEqual([item["id"] for item in response.json()["items"]], [inside["id"]])
        self.assertNotIn(first["id"], [item["id"] for item in response.json()["items"]])
        invalid = self.client.get("/api/v2/tasks", params={
            "due_from": "2026-12-23T00:00:00", "due_to": "2026-12-21T00:00:00",
        })
        self.assertEqual(invalid.status_code, 422)


    def test_batch_archive_archives_selected_tasks_and_their_subtasks_atomically(self):
        parent = self.client.post("/api/v2/tasks", json={"title": "Подготовка поездки"}, headers=self.headers()).json()
        child = self.client.post("/api/v2/tasks", json={"title": "Документы", "parent_task_id": parent["id"]}, headers=self.headers()).json()
        independent = self.client.post("/api/v2/tasks", json={"title": "Купить билеты"}, headers=self.headers()).json()
        response = self.client.post("/api/v2/tasks/archive-batch", json={
            "task_ids": [parent["id"], independent["id"]],
        }, headers=self.headers())
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(response.json()["archived_count"], 3)
        visible = self.client.get("/api/v2/tasks?include_archived=false").json()["items"]
        self.assertEqual(visible, [])
        archived = self.client.get("/api/v2/tasks?include_archived=true").json()["items"]
        self.assertEqual({row["id"] for row in archived}, {parent["id"], child["id"], independent["id"]})


if __name__ == "__main__":
    unittest.main()
