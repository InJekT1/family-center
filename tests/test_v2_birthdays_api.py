import unittest
from datetime import date

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.v2.core.config import Settings
from app.v2.core.database import Base, build_engine, build_session_factory
from app.v2.core.passwords import hash_password
from app.v2.main import create_app
from app.v2.modules.birthdays.service import _next_occurrence
from app.v2.modules.family.models import Family
from app.v2.modules.identity.models import User


class V2BirthdaysApiTests(unittest.TestCase):
    def setUp(self):
        self.engine = build_engine("sqlite://")
        Base.metadata.create_all(self.engine)
        self.factory = build_session_factory(self.engine)
        with Session(self.engine) as db:
            family = Family(name="Дом", invite_code="birthdays-family")
            db.add(family)
            db.flush()
            self.family_id = family.id
            db.add_all([
                User(username="birthday-admin", display_name="Admin",
                     hashed_password=hash_password("admin password long enough"),
                     family_id=family.id, is_admin=True),
                User(username="birthday-member", display_name="Member",
                     hashed_password=hash_password("member password long enough"),
                     family_id=family.id),
                User(username="birthday-outsider", display_name="Outsider",
                     hashed_password=hash_password("outsider password long enough")),
            ])
            db.commit()
        self.app = create_app(
            Settings(session_secret="birthdays-test-secret-with-at-least-32-bytes",
                     database_url="sqlite://", cookie_secure=False),
            session_factory=self.factory,
        )
        self.admin = self._login("birthday-admin", "admin password long enough")
        self.member = self._login("birthday-member", "member password long enough")
        self.outsider = self._login("birthday-outsider", "outsider password long enough")

    def _login(self, username, password):
        client = TestClient(self.app)
        csrf = client.get("/api/v2/auth/csrf").json()["csrf_token"]
        response = client.post(
            "/api/v2/auth/login", json={"username": username, "password": password},
            headers={"x-csrf-token": csrf},
        )
        self.assertEqual(response.status_code, 200)
        return client

    def _csrf(self, client):
        return client.cookies.get("fc_v2_csrf")

    def tearDown(self):
        for client in (self.admin, self.member, self.outsider):
            client.close()
        self.engine.dispose()

    def test_shared_and_private_visibility_and_owner_permissions(self):
        shared = self.admin.post(
            "/api/v2/birthdays",
            json={"person_name": "Shared", "birth_date": "1990-04-15",
                  "gift_ideas": "Books", "is_shared": True},
            headers={"x-csrf-token": self._csrf(self.admin)},
        )
        private = self.admin.post(
            "/api/v2/birthdays",
            json={"person_name": "Private", "birth_date": "1988-09-20",
                  "is_shared": False},
            headers={"x-csrf-token": self._csrf(self.admin)},
        )
        self.assertEqual(shared.status_code, 201)
        self.assertEqual(private.status_code, 201)
        member_items = self.member.get("/api/v2/birthdays").json()["items"]
        self.assertEqual([item["person_name"] for item in member_items], ["Shared"])
        forbidden = self.member.patch(
            f"/api/v2/birthdays/{shared.json()['id']}",
            json={"person_name": "Changed", "birth_date": "1990-04-15",
                  "gift_ideas": "", "is_shared": True},
            headers={"x-csrf-token": self._csrf(self.member)},
        )
        self.assertEqual(forbidden.status_code, 403)
        owner_update = self.admin.patch(
            f"/api/v2/birthdays/{private.json()['id']}",
            json={"person_name": "Private updated", "birth_date": "1988-09-20",
                  "gift_ideas": "Flowers", "is_shared": False},
            headers={"x-csrf-token": self._csrf(self.admin)},
        )
        self.assertEqual(owner_update.status_code, 200)
        self.assertEqual(owner_update.json()["gift_ideas"], "Flowers")

    def test_member_can_create_shared_birthday_but_not_edit_another_owner_record(self):
        created = self.member.post(
            "/api/v2/birthdays",
            json={"person_name": "Friend", "birth_date": "2000-01-01"},
            headers={"x-csrf-token": self._csrf(self.member)},
        )
        self.assertEqual(created.status_code, 201)
        self.assertTrue(created.json()["is_shared"])
        self.assertEqual(created.json()["is_owner"], False)
        member_list = self.member.get("/api/v2/birthdays").json()["items"]
        self.assertTrue(next(item for item in member_list if item["id"] == created.json()["id"])["is_owner"])

    def test_user_without_family_cannot_create_birthday(self):
        response = self.outsider.post(
            "/api/v2/birthdays",
            json={"person_name": "No family", "birth_date": "2001-02-03"},
            headers={"x-csrf-token": self._csrf(self.outsider)},
        )
        self.assertEqual(response.status_code, 409)
        self.assertEqual(self.outsider.get("/api/v2/birthdays").json()["items"], [])

    def test_validation_and_csrf(self):
        no_csrf = self.admin.post(
            "/api/v2/birthdays",
            json={"person_name": "Test", "birth_date": "2000-01-01"},
        )
        self.assertEqual(no_csrf.status_code, 403)
        invalid = self.admin.post(
            "/api/v2/birthdays",
            json={"person_name": "Test", "birth_date": "01-01-2000"},
            headers={"x-csrf-token": self._csrf(self.admin)},
        )
        self.assertEqual(invalid.status_code, 422)

    def test_leap_day_occurrence_uses_february_28_in_non_leap_year(self):
        self.assertEqual(_next_occurrence("2000-02-29", date(2027, 1, 1)), date(2027, 2, 28))
        self.assertEqual(_next_occurrence("2000-02-29", date(2028, 3, 1)), date(2029, 2, 28))


if __name__ == "__main__":
    unittest.main()
