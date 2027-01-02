import unittest
from datetime import date, timedelta  # shared fixtures for reminder-window cases

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.v2.core.config import Settings
from app.v2.core.database import Base, build_engine, build_session_factory
from app.v2.core.passwords import hash_password
from app.v2.main import create_app
from app.v2.modules.family.models import Family
from app.v2.modules.identity.models import User
from app.v2.modules.health.module import ChildMeasurement, HealthRecord, list_upcoming_reminders


class V2HealthApiTests(unittest.TestCase):
    def setUp(self):
        self.engine = build_engine("sqlite://")
        Base.metadata.create_all(self.engine)
        self.factory = build_session_factory(self.engine)
        with Session(self.engine) as db:
            family = Family(name="Тестовая семья", invite_code="health-family")
            db.add(family)
            db.flush()
            db.add_all([
                User(username="health-owner", display_name="Parent", hashed_password=hash_password("parent password long enough"), family_id=family.id, is_admin=True),
                User(username="health-member", display_name="Member", hashed_password=hash_password("member password long enough"), family_id=family.id),
                User(username="health-outsider", display_name="Outsider", hashed_password=hash_password("outsider password long enough")),
            ])
            db.commit()
        self.app = create_app(
            Settings(session_secret="health-test-secret-with-at-least-32-bytes", database_url="sqlite://", cookie_secure=False),
            session_factory=self.factory,
        )
        self.owner = self._login("health-owner", "parent password long enough")
        self.member = self._login("health-member", "member password long enough")
        self.outsider = self._login("health-outsider", "outsider password long enough")

    def _login(self, username, password):
        client = TestClient(self.app)
        csrf = client.get("/api/v2/auth/csrf").json()["csrf_token"]
        response = client.post("/api/v2/auth/login", json={"username": username, "password": password}, headers={"x-csrf-token": csrf})
        self.assertEqual(response.status_code, 200)
        return client

    def _csrf(self, client):
        return client.cookies.get("fc_v2_csrf")

    def tearDown(self):
        for client in (self.owner, self.member, self.outsider):
            client.close()
        self.engine.dispose()

    def test_private_and_shared_records_are_isolated_by_family(self):
        headers = {"x-csrf-token": self._csrf(self.owner)}
        shared = self.owner.post("/api/v2/health/records", json={
            "member_name": "Дочь", "record_type": "vaccination", "title": "Плановая прививка",
            "event_date": "2027-01-20", "reminder_date": "2027-01-15", "is_shared": True,
        }, headers=headers)
        private = self.owner.post("/api/v2/health/records", json={
            "member_name": "Взрослый", "record_type": "note", "title": "Личная заметка",
        }, headers=headers)
        self.assertEqual(shared.status_code, 201)
        self.assertEqual(private.status_code, 201)
        member_items = self.member.get("/api/v2/health/records").json()["items"]
        self.assertEqual([item["title"] for item in member_items], ["Плановая прививка"])
        self.assertEqual(self.outsider.get("/api/v2/health/records").json()["items"], [])
        forbidden = self.member.patch(
            f"/api/v2/health/records/{shared.json()['id']}",
            json={"member_name": "Изменено", "record_type": "vaccination", "title": "Плановая прививка",
                  "event_date": "2027-01-20", "reminder_date": "2027-01-15", "is_shared": True},
            headers={"x-csrf-token": self._csrf(self.member)},
        )
        self.assertEqual(forbidden.status_code, 403)

    def test_standalone_user_can_create_list_edit_and_delete_private_health_record(self):
        headers = {"x-csrf-token": self._csrf(self.outsider)}
        created = self.outsider.post("/api/v2/health/records", json={
            "member_name": "Личное", "record_type": "note", "title": "Личная запись",
        }, headers=headers)
        self.assertEqual(created.status_code, 201, created.text)
        record_id = created.json()["id"]
        self.assertEqual([x["title"] for x in self.outsider.get("/api/v2/health/records").json()["items"]],
                         ["Личная запись"])
        self.assertEqual(self.owner.get("/api/v2/health/records").json()["items"], [])
        changed = self.outsider.patch(f"/api/v2/health/records/{record_id}", json={
            "member_name": "Личное", "record_type": "note", "title": "Обновлённая запись",
        }, headers=headers)
        self.assertEqual(changed.status_code, 200, changed.text)
        deleted = self.outsider.delete(f"/api/v2/health/records/{record_id}", headers=headers)
        self.assertEqual(deleted.status_code, 204)

    def test_health_records_can_be_filtered_by_member_type_and_status(self):
        headers = {"x-csrf-token": self._csrf(self.owner)}
        for member, kind, title, state in (
            ("Дочь", "vaccination", "Плановая вакцинация", "planned"),
            ("Папа", "appointment", "Приём врача", "completed"),
            ("Дочь", "note", "Заметка", "active"),
        ):
            response = self.owner.post("/api/v2/health/records", json={
                "member_name": member, "record_type": kind, "title": title,
                "status": state, "is_shared": True,
            }, headers=headers)
            self.assertEqual(response.status_code, 201, response.text)
        result = self.owner.get("/api/v2/health/records?member=дочь&record_type=vaccination&status=planned")
        self.assertEqual(result.status_code, 200, result.text)
        self.assertEqual([item["title"] for item in result.json()["items"]], ["Плановая вакцинация"])
        self.assertEqual(self.owner.get("/api/v2/health/records?status=unknown").status_code, 422)

    def test_create_update_delete_and_validation(self):
        headers = {"x-csrf-token": self._csrf(self.owner)}
        created = self.owner.post("/api/v2/health/records", json={
            "member_name": "Папа", "record_type": "medication", "title": "Курс лечения",
            "details": "Принимать по назначению врача", "status": "active",
        }, headers=headers)
        self.assertEqual(created.status_code, 201)
        updated = self.owner.patch(f"/api/v2/health/records/{created.json()['id']}", json={
            "member_name": "Папа", "record_type": "medication", "title": "Курс завершён",
            "details": "", "status": "completed", "is_shared": False,
        }, headers=headers)
        self.assertEqual(updated.status_code, 200)
        self.assertEqual(updated.json()["status"], "completed")
        deleted = self.owner.delete(f"/api/v2/health/records/{created.json()['id']}", headers=headers)
        self.assertEqual(deleted.status_code, 204)
        invalid = self.owner.post("/api/v2/health/records", json={
            "member_name": "Дочь", "record_type": "unknown", "title": "Тест",
        }, headers=headers)
        self.assertEqual(invalid.status_code, 422)
        compact_date = self.owner.post("/api/v2/health/records", json={
            "member_name": "Дочь", "record_type": "appointment", "title": "Некорректный формат",
            "event_date": "20270120",
        }, headers=headers)
        self.assertEqual(compact_date.status_code, 422)

    def test_upcoming_reminders_use_inclusive_window_and_ignore_completed_records(self):
        from datetime import date
        with Session(self.engine) as db:
            owner = db.query(User).filter(User.username == "health-owner").first()
            db.add_all([
                HealthRecord(family_id=owner.family_id, owner_id=owner.id, member_name="Дочь",
                    record_type="appointment", title="Сегодня", reminder_date="2027-01-10",
                    status="planned", is_shared=True),
                HealthRecord(family_id=owner.family_id, owner_id=owner.id, member_name="Дочь",
                    record_type="vaccination", title="Через 30 дней", reminder_date="2027-02-09",
                    status="active", is_shared=True),
                HealthRecord(family_id=owner.family_id, owner_id=owner.id, member_name="Дочь",
                    record_type="medication", title="Уже завершено", reminder_date="2027-01-11",
                    status="completed", is_shared=True),
                HealthRecord(family_id=owner.family_id, owner_id=owner.id, member_name="Дочь",
                    record_type="note", title="За пределами окна", reminder_date="2027-02-10",
                    status="planned", is_shared=True),
            ])
            db.commit()
            items = list_upcoming_reminders(db, owner, today=date(2027, 1, 10))
            self.assertEqual({item["title"] for item in items}, {"Сегодня", "Через 30 дней"})

    def test_workspace_owner_can_delete_guest_measurement_but_guest_cannot_delete_owner_measurement(self):
        from app.v2.modules.family.models import WorkspaceAccess
        with Session(self.engine) as db:
            owner = db.query(User).filter(User.username == "health-owner").one()
            guest = db.query(User).filter(User.username == "health-outsider").one()
            owner_id, guest_id = owner.id, guest.id
            db.add(WorkspaceAccess(
                owner_id=owner_id, member_id=guest_id, invited_by=owner_id,
                can_health=True, is_active=True,
            ))
            db.add(ChildMeasurement(
                family_id=owner.family_id, owner_id=guest_id, member_name="Приватный профиль",
                measured_on=date.today().isoformat(), height_cm=90, is_shared=False,
            ))
            db.commit()

        owner_headers = {"x-csrf-token": self._csrf(self.owner)}
        owner_record = self.owner.post("/api/v2/health/records/measurements", json={
            "member_name": "Общий профиль", "measured_on": date.today().isoformat(),
            "height_cm": 100, "is_shared": True,
        }, headers=owner_headers)
        self.assertEqual(owner_record.status_code, 201, owner_record.text)

        selected_headers = {
            "x-csrf-token": self._csrf(self.outsider),
            "X-Workspace-Owner-ID": str(owner_id),
        }
        guest_record = self.outsider.post("/api/v2/health/records/measurements", json={
            "member_name": "Профиль гостя", "measured_on": date.today().isoformat(),
            "height_cm": 95, "is_shared": True,
        }, headers=selected_headers)
        self.assertEqual(guest_record.status_code, 201, guest_record.text)

        guest_cannot_delete_owner_record = self.outsider.delete(
            f"/api/v2/health/records/measurements/{owner_record.json()['id']}",
            headers=selected_headers,
        )
        self.assertEqual(guest_cannot_delete_owner_record.status_code, 403)

        with Session(self.engine) as db:
            private_guest_record = db.query(ChildMeasurement).filter(
                ChildMeasurement.member_name == "Приватный профиль"
            ).one()
            private_guest_record_id = private_guest_record.id
        guest_cannot_delete_private_record = self.outsider.delete(
            f"/api/v2/health/records/measurements/{private_guest_record_id}",
            headers=selected_headers,
        )
        self.assertEqual(guest_cannot_delete_private_record.status_code, 404)

        owner_deletes_guest_record = self.owner.delete(
            f"/api/v2/health/records/measurements/{guest_record.json()['id']}",
            headers=owner_headers,
        )
        self.assertEqual(owner_deletes_guest_record.status_code, 204)

    def test_growth_measurements_can_be_edited_with_visibility_and_ownership_checks(self):
        headers = {"x-csrf-token": self._csrf(self.owner)}
        created = self.owner.post("/api/v2/health/records/measurements", json={
            "member_name": "Дочь", "measured_on": "2026-10-01", "height_cm": 90,
            "weight_kg": 12, "notes": "Первое", "is_shared": True,
        }, headers=headers)
        self.assertEqual(created.status_code, 201, created.text)
        measurement_id = created.json()["id"]
        payload = {"member_name": "Дочь", "measured_on": "2026-10-02", "height_cm": 91,
                   "weight_kg": 12.2, "notes": "Исправлено", "is_shared": True}
        denied = self.member.patch(f"/api/v2/health/records/measurements/{measurement_id}", json=payload,
                                   headers={"x-csrf-token": self._csrf(self.member)})
        self.assertEqual(denied.status_code, 403)
        changed = self.owner.patch(f"/api/v2/health/records/measurements/{measurement_id}", json=payload, headers=headers)
        self.assertEqual(changed.status_code, 200, changed.text)
        self.assertEqual(changed.json()["height_cm"], 91)
        self.assertEqual(changed.json()["measured_on"], "2026-10-02")
        self.assertEqual(self.member.get("/api/v2/health/records/measurements").json()["items"][0]["notes"], "Исправлено")

    def test_growth_measurements_support_validated_date_range_without_breaking_trend_baseline(self):
        headers = {"x-csrf-token": self._csrf(self.owner)}
        for measured_on, height in (("2026-10-01", 90), ("2026-11-01", 92), ("2026-12-01", 94)):
            response = self.owner.post("/api/v2/health/records/measurements", json={"member_name": "Дочь", "measured_on": measured_on, "height_cm": height}, headers=headers)
            self.assertEqual(response.status_code, 201, response.text)
        filtered = self.owner.get("/api/v2/health/records/measurements?date_from=2026-11-01&date_to=2026-12-01")
        self.assertEqual(filtered.status_code, 200, filtered.text)
        self.assertEqual([item["measured_on"] for item in filtered.json()["items"]], ["2026-12-01", "2026-11-01"])
        self.assertEqual(filtered.json()["items"][0]["height_delta_cm"], 2.0)
        self.assertEqual(self.owner.get("/api/v2/health/records/measurements?date_from=2026-13-01").status_code, 422)
        self.assertEqual(self.owner.get("/api/v2/health/records/measurements?date_from=2026-12-01&date_to=2026-11-01").status_code, 422)

    def test_growth_measurements_are_validated_sorted_and_family_scoped(self):
        headers = {"x-csrf-token": self._csrf(self.owner)}
        first = self.owner.post("/api/v2/health/records/measurements", json={
            "member_name": "Дочь", "measured_on": "2026-01-10",
            "height_cm": 80.5, "weight_kg": 10.2, "is_shared": True,
        }, headers=headers)
        middle = self.owner.post("/api/v2/health/records/measurements", json={
            "member_name": "Дочь", "measured_on": "2026-03-10",
            "weight_kg": 10.6, "is_shared": True,
        }, headers=headers)
        second = self.owner.post("/api/v2/health/records/measurements", json={
            "member_name": "Дочь", "measured_on": "2026-06-10",
            "height_cm": 86.0, "weight_kg": 11.1, "is_shared": True,
        }, headers=headers)
        self.assertEqual(first.status_code, 201, first.text)
        self.assertEqual(middle.status_code, 201, middle.text)
        self.assertEqual(second.status_code, 201, second.text)
        rows = self.member.get("/api/v2/health/records/measurements").json()["items"]
        self.assertEqual([row["measured_on"] for row in rows], ["2026-06-10", "2026-03-10", "2026-01-10"])
        self.assertEqual(rows[0]["height_cm"], 86.0)
        self.assertEqual(rows[0]["height_delta_cm"], 5.5)
        self.assertEqual(rows[0]["weight_delta_kg"], 0.5)
        self.assertIsNone(rows[1]["height_delta_cm"])
        hidden = self.owner.post("/api/v2/health/records/measurements", json={
            "member_name": "Личная запись", "measured_on": "2026-07-01",
            "weight_kg": 12, "is_shared": False,
        }, headers=headers)
        self.assertEqual(hidden.status_code, 201, hidden.text)
        visible_after_private = self.member.get("/api/v2/health/records/measurements").json()["items"]
        self.assertEqual(len(visible_after_private), 3)
        self.assertNotIn("Личная запись", {item["member_name"] for item in visible_after_private})
        invalid = self.owner.post("/api/v2/health/records/measurements", json={
            "member_name": "Дочь", "measured_on": "2026-07-01",
        }, headers=headers)
        self.assertEqual(invalid.status_code, 422)
        forbidden = self.member.delete(
            f"/api/v2/health/records/measurements/{first.json()['id']}",
            headers={"x-csrf-token": self._csrf(self.member)},
        )
        self.assertEqual(forbidden.status_code, 403)
        self.assertEqual(self.outsider.get("/api/v2/health/records/measurements").status_code, 200)
        self.assertEqual(self.outsider.get("/api/v2/health/records/measurements").json()["items"], [])

    def test_health_records_support_date_range_and_reject_invalid_ranges(self):
        headers = {"x-csrf-token": self._csrf(self.owner)}
        for title, event_date in (("Осмотр", "2026-01-10"), ("Вакцинация", "2026-02-15"), ("Заметка", "2026-03-20")):
            response = self.owner.post("/api/v2/health/records", json={
                "member_name": "Дочь", "record_type": "note", "title": title,
                "event_date": event_date, "is_shared": True,
            }, headers=headers)
            self.assertEqual(response.status_code, 201, response.text)
        filtered = self.owner.get("/api/v2/health/records?date_from=2026-02-01&date_to=2026-03-01")
        self.assertEqual([item["title"] for item in filtered.json()["items"]], ["Вакцинация"])
        self.assertEqual(self.owner.get("/api/v2/health/records?date_from=2026-03-01&date_to=2026-02-01").status_code, 422)
        self.assertEqual(self.owner.get("/api/v2/health/records?date_from=not-a-date").status_code, 422)

    def test_csrf_and_standalone_health_record_creation(self):
        response = self.owner.post("/api/v2/health/records", json={
            "member_name": "Дочь", "title": "Визит",
        })
        self.assertEqual(response.status_code, 403)
        outsider = self.outsider.post("/api/v2/health/records", json={
            "member_name": "Кто-то", "title": "Визит",
        }, headers={"x-csrf-token": self._csrf(self.outsider)})
        self.assertEqual(outsider.status_code, 201, outsider.text)
        shared = self.outsider.post("/api/v2/health/records", json={
            "member_name": "Личная запись", "title": "Не общая", "is_shared": True,
        }, headers={"x-csrf-token": self._csrf(self.outsider)})
        self.assertEqual(shared.status_code, 201, shared.text)
        self.assertTrue(shared.json()["is_shared"])

    def test_reminders_endpoint_supports_custom_horizon_and_hides_completed(self):
        headers = {"x-csrf-token": self._csrf(self.owner)}
        today = date.today()
        for title, offset, state in (("Soon", 20, "planned"), ("Later", 45, "active"), ("Done", 5, "completed")):
            response = self.owner.post("/api/v2/health/records", json={
                "member_name": "Synthetic member", "title": title,
                "reminder_date": (today + timedelta(days=offset)).isoformat(),
                "status": state, "is_shared": True,
            }, headers=headers)
            self.assertEqual(response.status_code, 201, response.text)
        short = self.owner.get("/api/v2/health/records/reminders?days=30")
        self.assertEqual({item["title"] for item in short.json()["items"]}, {"Soon"})
        long = self.owner.get("/api/v2/health/records/reminders?days=60")
        self.assertEqual({item["title"] for item in long.json()["items"]}, {"Soon", "Later"})
        self.assertEqual(self.owner.get("/api/v2/health/records/reminders?days=500").status_code, 422)


    def test_standalone_user_can_manage_private_growth_measurements(self):
        headers = {"x-csrf-token": self._csrf(self.outsider)}
        created = self.outsider.post("/api/v2/health/records/measurements", json={
            "member_name": "Личный профиль", "measured_on": date.today().isoformat(),
            "height_cm": 92.5, "weight_kg": 13.2, "notes": "Личная запись",
        }, headers=headers)
        self.assertEqual(created.status_code, 201, created.text)
        measurement_id = created.json()["id"]
        self.assertEqual(len(self.outsider.get("/api/v2/health/records/measurements").json()["items"]), 1)
        self.assertEqual(self.owner.get("/api/v2/health/records/measurements").json()["items"], [])

        updated = self.outsider.patch(
            f"/api/v2/health/records/measurements/{measurement_id}",
            json={"member_name": "Личный профиль", "measured_on": date.today().isoformat(),
                  "height_cm": 93.0, "weight_kg": 13.4, "notes": "Обновлено"},
            headers=headers,
        )
        self.assertEqual(updated.status_code, 200, updated.text)
        self.assertEqual(updated.json()["height_cm"], 93.0)

        rejected_create = self.outsider.post("/api/v2/health/records/measurements", json={
            "member_name": "Не общая запись", "measured_on": date.today().isoformat(),
            "height_cm": 90, "is_shared": True,
        }, headers=headers)
        self.assertEqual(rejected_create.status_code, 201, rejected_create.text)
        self.assertTrue(rejected_create.json()["is_shared"])

        rejected_update = self.outsider.patch(
            f"/api/v2/health/records/measurements/{measurement_id}",
            json={"member_name": "Личный профиль", "measured_on": date.today().isoformat(),
                  "height_cm": 93.0, "weight_kg": 13.4, "is_shared": True},
            headers=headers,
        )
        self.assertEqual(rejected_update.status_code, 200, rejected_update.text)
        self.assertTrue(rejected_update.json()["is_shared"])

        removed = self.outsider.delete(
            f"/api/v2/health/records/measurements/{measurement_id}", headers=headers
        )
        self.assertEqual(removed.status_code, 204)


if __name__ == "__main__":
    unittest.main()
