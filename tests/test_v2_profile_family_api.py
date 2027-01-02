import unittest

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.v2.core.config import Settings
from app.v2.core.database import Base, build_engine, build_session_factory
from app.v2.core.passwords import hash_password
from app.v2.main import create_app
from app.v2.modules.family.models import Family
from app.v2.modules.identity.models import User


class V2ProfileFamilyApiTests(unittest.TestCase):
    def setUp(self):
        self.engine = build_engine("sqlite://")
        Base.metadata.create_all(self.engine)
        self.factory = build_session_factory(self.engine)
        with Session(self.engine) as db:
            family = Family(name="Дом", invite_code="family-invite-original")
            other_family = Family(name="Другая семья", invite_code="other-family-invite")
            db.add_all([family, other_family])
            db.flush()
            self.family_id = family.id
            self.other_family_id = other_family.id
            db.add_all([
                User(username="admin", display_name="Администратор",
                     hashed_password=hash_password("current secure password"), family_id=family.id,
                     is_admin=True),
                User(username="member", display_name="Участник",
                     hashed_password=hash_password("member secure password"), family_id=family.id),
                User(username="outsider", display_name="Новый участник",
                     hashed_password=hash_password("outsider secure password")),
                User(username="other", display_name="Другая семья",
                     hashed_password=hash_password("other secure password"), family_id=other_family.id),
            ])
            db.commit()
        self.app = create_app(
            Settings(session_secret="profile-family-test-secret-more-than-32-bytes",
                     database_url="sqlite://", cookie_secure=False),
            session_factory=self.factory,
        )
        self.admin = self._login("admin", "current secure password")
        self.member = self._login("member", "member secure password")
        self.outsider = self._login("outsider", "outsider secure password")
        self.other = self._login("other", "other secure password")

    def _login(self, username, password):
        client = TestClient(self.app)
        token = client.get("/api/v2/auth/csrf").json()["csrf_token"]
        response = client.post(
            "/api/v2/auth/login",
            json={"username": username, "password": password},
            headers={"x-csrf-token": token},
        )
        self.assertEqual(response.status_code, 200)
        return client

    def tearDown(self):
        for client in (self.admin, self.member, self.outsider, self.other):
            client.close()
        self.engine.dispose()

    def test_profile_read_update_and_validation(self):
        profile = self.admin.get("/api/v2/profile")
        self.assertEqual(profile.status_code, 200)
        self.assertEqual(profile.json()["display_name"], "Администратор")
        self.assertNotIn("hashed_password", profile.json())
        csrf = self.admin.cookies.get("fc_v2_csrf")
        updated = self.admin.patch(
            "/api/v2/profile",
            json={"display_name": "Новое имя", "theme": "light", "show_health": False},
            headers={"x-csrf-token": csrf},
        )
        self.assertEqual(updated.status_code, 200)
        self.assertEqual(updated.json()["display_name"], "Новое имя")
        self.assertEqual(updated.json()["theme"], "light")
        self.assertFalse(updated.json()["module_visibility"]["show_health"])
        invalid_date = self.admin.patch(
            "/api/v2/profile", json={"birth_date": "31-12-2000"},
            headers={"x-csrf-token": csrf},
        )
        self.assertEqual(invalid_date.status_code, 422)
        self.assertEqual(self.admin.patch("/api/v2/profile", json={"is_admin": True},
                                          headers={"x-csrf-token": csrf}).status_code, 422)

    def test_profile_and_family_mutations_require_csrf(self):
        profile = self.admin.patch("/api/v2/profile", json={"display_name": "Без CSRF"})
        family = self.admin.patch("/api/v2/family", json={"name": "Без CSRF"})
        invite = self.admin.post("/api/v2/family/invite/rotate")
        self.assertEqual(profile.status_code, 403)
        self.assertEqual(family.status_code, 403)
        self.assertEqual(invite.status_code, 403)

    def test_notification_settings_are_user_scoped(self):
        csrf = self.admin.cookies.get("fc_v2_csrf")
        response = self.admin.patch(
            "/api/v2/profile/notifications",
            json={"push_enabled": False, "mute_minutes": 30},
            headers={"x-csrf-token": csrf},
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.json()["push_enabled"])
        self.assertIsNotNone(response.json()["mute_until"])
        member_profile = self.member.get("/api/v2/profile").json()
        self.assertTrue(member_profile["notifications"]["push_enabled"])

    def test_password_change_requires_current_password_and_revokes_other_sessions(self):
        secondary = self._login("admin", "current secure password")
        csrf = self.admin.cookies.get("fc_v2_csrf")
        wrong = self.admin.post(
            "/api/v2/profile/password",
            json={"current_password": "wrong password", "new_password": "new secure password 123"},
            headers={"x-csrf-token": csrf},
        )
        self.assertEqual(wrong.status_code, 400)
        changed = self.admin.post(
            "/api/v2/profile/password",
            json={"current_password": "current secure password", "new_password": "new secure password 123"},
            headers={"x-csrf-token": csrf},
        )
        self.assertEqual(changed.status_code, 200)
        self.assertEqual(self.admin.get("/api/v2/auth/me").status_code, 200)
        self.assertEqual(secondary.get("/api/v2/auth/me").status_code, 401)
        secondary.close()
        self.admin.cookies.clear()
        token = self.admin.get("/api/v2/auth/csrf").json()["csrf_token"]
        old_login = self.admin.post("/api/v2/auth/login",
            json={"username": "admin", "password": "current secure password"},
            headers={"x-csrf-token": token})
        self.assertEqual(old_login.status_code, 401)
        new_login = self.admin.post("/api/v2/auth/login",
            json={"username": "admin", "password": "new secure password 123"},
            headers={"x-csrf-token": token})
        self.assertEqual(new_login.status_code, 200)

    def test_family_settings_are_admin_only_and_invite_code_is_private(self):
        family = self.admin.get("/api/v2/family")
        self.assertEqual(family.status_code, 200)
        self.assertEqual(family.json()["name"], "Дом")
        self.assertEqual(family.json()["invite_code"], "family-invite-original")
        self.assertNotIn("invite_code", self.member.get("/api/v2/family").json())
        csrf = self.member.cookies.get("fc_v2_csrf")
        forbidden = self.member.patch("/api/v2/family", json={"name": "Чужое имя"},
                                      headers={"x-csrf-token": csrf})
        self.assertEqual(forbidden.status_code, 403)
        csrf = self.admin.cookies.get("fc_v2_csrf")
        renamed = self.admin.patch("/api/v2/family", json={"name": "Новый дом"},
                                   headers={"x-csrf-token": csrf})
        self.assertEqual(renamed.status_code, 200)
        self.assertEqual(renamed.json()["name"], "Новый дом")
        rotated = self.admin.post("/api/v2/family/invite/rotate",
                                  headers={"x-csrf-token": csrf})
        self.assertEqual(rotated.status_code, 200)
        self.assertNotEqual(rotated.json()["invite_code"], "family-invite-original")

    def test_admin_can_grant_and_revoke_co_admin_without_transferring_own_role(self):
        csrf = self.admin.cookies.get("fc_v2_csrf")
        granted = self.admin.post("/api/v2/family/admin/grant", json={"member_id": 2}, headers={"x-csrf-token": csrf})
        self.assertEqual(granted.status_code, 200, granted.text)
        self.assertTrue(granted.json()["is_admin"])
        self.assertTrue(next(x for x in granted.json()["members"] if x["id"] == 2)["is_admin"])
        revoked = self.admin.post("/api/v2/family/admin/revoke", json={"member_id": 2}, headers={"x-csrf-token": csrf})
        self.assertEqual(revoked.status_code, 200, revoked.text)
        self.assertTrue(revoked.json()["is_admin"])
        self.assertFalse(next(x for x in revoked.json()["members"] if x["id"] == 2)["is_admin"])
        denied = self.member.post("/api/v2/family/admin/grant", json={"member_id": 1}, headers={"x-csrf-token": self.member.cookies.get("fc_v2_csrf")})
        self.assertEqual(denied.status_code, 403)

    def test_admin_can_transfer_family_administration_to_another_member(self):
        csrf = self.admin.cookies.get("fc_v2_csrf")
        response = self.admin.post(
            "/api/v2/family/admin/transfer",
            json={"member_id": 2},
            headers={"x-csrf-token": csrf},
        )
        self.assertEqual(response.status_code, 200, response.text)
        self.assertFalse(response.json()["is_admin"])
        self.assertNotIn("invite_code", response.json())
        former_admin = self.admin.get("/api/v2/family")
        new_admin = self.member.get("/api/v2/family")
        self.assertEqual(former_admin.status_code, 200)
        self.assertFalse(former_admin.json()["is_admin"])
        self.assertTrue(new_admin.json()["is_admin"])
        self.assertTrue(new_admin.json()["invite_code"])
        self.assertTrue(next(item for item in new_admin.json()["members"] if item["id"] == 2)["is_admin"])

    def test_admin_can_remove_member_without_deleting_personal_account(self):
        csrf = self.admin.cookies.get("fc_v2_csrf")
        response = self.admin.delete(
            "/api/v2/family/members/2", headers={"x-csrf-token": csrf}
        )
        self.assertEqual(response.status_code, 200, response.text)
        self.assertTrue(response.json()["removed"])
        no_family = self.member.get("/api/v2/family")
        self.assertEqual(no_family.status_code, 200)
        self.assertFalse(no_family.json()["has_family"])
        self.assertEqual(no_family.json()["members"], [])
        with Session(self.engine) as db:
            member = db.get(User, 2)
            self.assertIsNone(member.family_id)
            self.assertFalse(member.is_admin)
            self.assertEqual(member.username, "member")


    def test_member_can_leave_but_admin_must_transfer_first(self):
        admin_leave = self.admin.post(
            "/api/v2/family/leave",
            headers={"x-csrf-token": self.admin.cookies.get("fc_v2_csrf")},
        )
        self.assertEqual(admin_leave.status_code, 409)
        member_leave = self.member.post(
            "/api/v2/family/leave",
            headers={"x-csrf-token": self.member.cookies.get("fc_v2_csrf")},
        )
        self.assertEqual(member_leave.status_code, 200, member_leave.text)
        self.assertTrue(member_leave.json()["left"])
        no_family = self.member.get("/api/v2/family")
        self.assertEqual(no_family.status_code, 200)
        self.assertFalse(no_family.json()["has_family"])
        self.assertEqual(no_family.json()["members"], [])
        with Session(self.engine) as db:
            member = db.query(User).filter(User.username == "member").one()
            self.assertIsNone(member.family_id)
            self.assertFalse(member.is_admin)

    def test_user_can_revoke_other_sessions_without_revoking_current(self):
        second = self._login("admin", "current secure password")
        try:
            sessions = self.admin.get("/api/v2/auth/sessions")
            self.assertEqual(sessions.status_code, 200, sessions.text)
            self.assertGreaterEqual(len(sessions.json()["items"]), 2)
            revoked = self.admin.post(
                "/api/v2/auth/sessions/revoke-others",
                headers={"x-csrf-token": self.admin.cookies.get("fc_v2_csrf")},
            )
            self.assertEqual(revoked.status_code, 200, revoked.text)
            self.assertGreaterEqual(revoked.json()["revoked"], 1)
            self.assertTrue(self.admin.get("/api/v2/auth/me").json()["authenticated"])
            self.assertEqual(second.get("/api/v2/auth/me").status_code, 401)
        finally:
            second.close()

    def test_family_overview_returns_empty_state_for_user_without_membership(self):
        response = self.outsider.get("/api/v2/family")
        self.assertEqual(response.status_code, 200, response.text)
        self.assertFalse(response.json()["has_family"])
        self.assertIsNone(response.json()["id"])
        self.assertEqual(response.json()["members"], [])

    def test_create_family_for_user_without_membership(self):
        csrf = self.outsider.cookies.get("fc_v2_csrf")
        response = self.outsider.post(
            "/api/v2/family",
            json={"name": "New family"},
            headers={"x-csrf-token": csrf},
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["name"], "New family")
        self.assertTrue(response.json()["is_admin"])
        self.assertTrue(response.json()["invite_code"])
        refused = self.member.post(
            "/api/v2/family",
            json={"name": "Another family"},
            headers={"x-csrf-token": self.member.cookies.get("fc_v2_csrf")},
        )
        self.assertEqual(refused.status_code, 409)

    def test_join_family_and_prevent_silent_family_transfer(self):
        csrf = self.admin.cookies.get("fc_v2_csrf")
        rotated = self.admin.post("/api/v2/family/invite/rotate",
                                  headers={"x-csrf-token": csrf}).json()
        outsider_csrf = self.outsider.cookies.get("fc_v2_csrf")
        joined = self.outsider.post(
            "/api/v2/family/join", json={"invite_code": rotated["invite_code"].lower()},
            headers={"x-csrf-token": outsider_csrf},
        )
        self.assertEqual(joined.status_code, 200)
        self.assertEqual(joined.json()["id"], self.family_id)
        repeated_join = self.outsider.post(
            "/api/v2/family/join", json={"invite_code": "  " + rotated["invite_code"].lower() + "  "},
            headers={"x-csrf-token": outsider_csrf},
        )
        self.assertEqual(repeated_join.status_code, 200)
        self.assertEqual(repeated_join.json()["id"], self.family_id)
        other_csrf = self.other.cookies.get("fc_v2_csrf")
        refused = self.other.post(
            "/api/v2/family/join", json={"invite_code": rotated["invite_code"]},
            headers={"x-csrf-token": other_csrf},
        )
        self.assertEqual(refused.status_code, 409)
        self.assertEqual(self.other.get("/api/v2/family").json()["name"], "Другая семья")


if __name__ == "__main__":
    unittest.main()
