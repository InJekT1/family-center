import unittest
from datetime import datetime, timedelta

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.v2.core.config import Settings
from app.v2.core.database import Base, build_engine, build_session_factory
from app.v2.core.passwords import hash_password
from app.v2.main import create_app
from app.v2.modules.family.models import Family
from app.v2.modules.identity.models import AuthSession, User


class V2AuthApiTests(unittest.TestCase):
    def setUp(self):
        self.engine = build_engine("sqlite://")
        Base.metadata.create_all(self.engine)
        self.factory = build_session_factory(self.engine)
        with Session(self.engine) as db:
            family = Family(name="Дом", invite_code="auth-test-family")
            db.add(family)
            db.flush()
            db.add(User(username="test-user", display_name="Тест",
                        hashed_password=hash_password("strong test password"), family_id=family.id))
            db.commit()
        settings = Settings(session_secret="test-session-secret-with-more-than-32-bytes",
                            database_url="sqlite://", cookie_secure=False)
        self.app = create_app(settings, session_factory=self.factory)
        self.client = TestClient(self.app)

    def tearDown(self):
        self.client.close()
        self.engine.dispose()

    def test_dashboard_requires_login_and_returns_scoped_family_after_login(self):
        self.assertEqual(self.client.get("/api/v2/dashboard/snapshot").status_code, 401)
        csrf = self.client.get("/api/v2/auth/csrf").json()["csrf_token"]
        response = self.client.post("/api/v2/auth/login",
            json={"username": "test-user", "password": "strong test password"},
            headers={"x-csrf-token": csrf})
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()["authenticated"])
        snapshot = self.client.get("/api/v2/dashboard/snapshot")
        self.assertEqual(snapshot.status_code, 200)
        self.assertEqual(snapshot.json()["family"]["name"], "Дом")
        self.assertEqual(snapshot.json()["family"]["members"][0]["display_name"], "Тест")

    def test_login_normalizes_legacy_mixed_case_username(self):
        csrf = self.client.get("/api/v2/auth/csrf").json()["csrf_token"]
        response = self.client.post(
            "/api/v2/auth/login",
            json={"username": "  TEST-USER  ", "password": "strong test password"},
            headers={"x-csrf-token": csrf},
        )
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(response.json()["user"]["username"], "test-user")

    def test_login_rejects_missing_csrf_and_bad_credentials(self):
        no_csrf = self.client.post("/api/v2/auth/login",
            json={"username": "test-user", "password": "strong test password"})
        self.assertEqual(no_csrf.status_code, 403)
        csrf = self.client.get("/api/v2/auth/csrf").json()["csrf_token"]
        bad = self.client.post("/api/v2/auth/login",
            json={"username": "test-user", "password": "wrong"},
            headers={"x-csrf-token": csrf})
        self.assertEqual(bad.status_code, 401)

    def test_login_throttle_persists_and_blocks_after_five_failures(self):
        csrf = self.client.get("/api/v2/auth/csrf").json()["csrf_token"]
        headers = {"x-csrf-token": csrf}
        for attempt in range(4):
            response = self.client.post(
                "/api/v2/auth/login",
                json={"username": "test-user", "password": "incorrect"},
                headers=headers,
            )
            self.assertEqual(response.status_code, 401, f"attempt {attempt + 1}")
        fifth = self.client.post(
            "/api/v2/auth/login",
            json={"username": "test-user", "password": "incorrect"},
            headers=headers,
        )
        self.assertEqual(fifth.status_code, 429)
        self.assertEqual(fifth.headers.get("retry-after"), "900")
        blocked = self.client.post(
            "/api/v2/auth/login",
            json={"username": "test-user", "password": "strong test password"},
            headers=headers,
        )
        self.assertEqual(blocked.status_code, 429)

    def test_registration_creates_normalized_account_and_authenticated_session(self):
        csrf = self.client.get("/api/v2/auth/csrf").json()["csrf_token"]
        response = self.client.post(
            "/api/v2/auth/register",
            json={"username": "New.User_1", "display_name": "Новый пользователь",
                  "password": "a very strong new password"},
            headers={"x-csrf-token": csrf},
        )
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()["user"]["username"], "new.user_1")
        self.assertIsNone(response.json()["user"]["family_id"])
        self.assertEqual(self.client.get("/api/v2/auth/me").status_code, 200)
        duplicate = self.client.post(
            "/api/v2/auth/register",
            json={"username": "NEW.USER_1", "display_name": "Дубликат",
                  "password": "another very strong password"},
            headers={"x-csrf-token": csrf},
        )
        self.assertEqual(duplicate.status_code, 409)

    def test_registration_requires_csrf_and_strong_password(self):
        missing_csrf = self.client.post(
            "/api/v2/auth/register",
            json={"username": "new-user", "display_name": "Имя",
                  "password": "a very strong new password"},
        )
        self.assertEqual(missing_csrf.status_code, 403)
        csrf = self.client.get("/api/v2/auth/csrf").json()["csrf_token"]
        weak = self.client.post(
            "/api/v2/auth/register",
            json={"username": "new-user", "display_name": "Имя", "password": "short"},
            headers={"x-csrf-token": csrf},
        )
        self.assertEqual(weak.status_code, 422)


    def test_session_is_renewed_before_expiry_without_changing_session_identity(self):
        csrf = self.client.get("/api/v2/auth/csrf").json()["csrf_token"]
        login = self.client.post("/api/v2/auth/login",
            json={"username": "test-user", "password": "strong test password"},
            headers={"x-csrf-token": csrf})
        self.assertEqual(login.status_code, 200)
        original_token = self.client.cookies.get("fc_v2_session")
        original_parts = original_token.split(".")
        session_id = original_parts[4]
        with Session(self.engine) as db:
            session = db.get(AuthSession, session_id)
            session.expires_at = datetime.utcnow() + timedelta(days=2)
            db.commit()

        snapshot = self.client.get("/api/v2/dashboard/snapshot")
        self.assertEqual(snapshot.status_code, 200, snapshot.text)
        renewed_token = self.client.cookies.get("fc_v2_session")
        renewed_parts = renewed_token.split(".")
        self.assertEqual(renewed_parts[4], session_id)
        self.assertGreater(int(renewed_parts[3]), int(original_parts[3]))
        set_cookies = snapshot.headers.get_list("set-cookie")
        renewed_cookie = next(
            value for value in set_cookies if value.startswith("fc_v2_session=")
        )
        renewed_csrf_cookie = next(
            value for value in set_cookies if value.startswith("fc_v2_csrf=")
        )
        self.assertIn(f"fc_v2_csrf={csrf}", renewed_csrf_cookie)
        self.assertIn("Max-Age=7776000", renewed_csrf_cookie)
        max_age = int(next(
            part.strip().split("=", 1)[1] for part in renewed_cookie.split(";")
            if part.strip().startswith("Max-Age=")
        ))
        self.assertGreaterEqual(max_age, 29 * 24 * 60 * 60)
        self.assertLessEqual(max_age, 90 * 24 * 60 * 60)
        with Session(self.engine) as db:
            session = db.get(AuthSession, session_id)
            self.assertGreater(session.expires_at, datetime.utcnow() + timedelta(days=29))

    def test_session_is_not_renewed_outside_seven_day_window(self):
        csrf = self.client.get("/api/v2/auth/csrf").json()["csrf_token"]
        login = self.client.post(
            "/api/v2/auth/login",
            json={"username": "test-user", "password": "strong test password"},
            headers={"x-csrf-token": csrf},
        )
        self.assertEqual(login.status_code, 200, login.text)
        original_token = self.client.cookies.get("fc_v2_session")
        session_id = original_token.split(".")[4]
        with Session(self.engine) as db:
            session = db.get(AuthSession, session_id)
            session.expires_at = datetime.utcnow() + timedelta(days=8)
            db.commit()
            original_expiry = session.expires_at

        response = self.client.get("/api/v2/auth/me")
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(response.headers.get_list("set-cookie"), [])
        self.assertEqual(self.client.cookies.get("fc_v2_session"), original_token)
        with Session(self.engine) as db:
            session = db.get(AuthSession, session_id)
            self.assertEqual(session.expires_at, original_expiry)

    def test_database_expired_and_revoked_sessions_are_rejected_even_with_valid_token(self):
        csrf = self.client.get("/api/v2/auth/csrf").json()["csrf_token"]
        login = self.client.post("/api/v2/auth/login",
            json={"username": "test-user", "password": "strong test password"},
            headers={"x-csrf-token": csrf})
        self.assertEqual(login.status_code, 200, login.text)
        token = self.client.cookies.get("fc_v2_session")
        session_id = token.split(".")[4]

        with Session(self.engine) as db:
            session = db.get(AuthSession, session_id)
            session.expires_at = datetime.utcnow() - timedelta(seconds=1)
            db.commit()
        expired = self.client.get("/api/v2/auth/me")
        self.assertEqual(expired.status_code, 401, expired.text)

        with Session(self.engine) as db:
            session = db.get(AuthSession, session_id)
            session.expires_at = datetime.utcnow() + timedelta(days=30)
            session.revoked_at = datetime.utcnow()
            db.commit()
        revoked = self.client.get("/api/v2/auth/me")
        self.assertEqual(revoked.status_code, 401, revoked.text)

    def test_csrf_cookie_lifetime_supports_long_lived_sessions(self):
        response = self.client.get("/api/v2/auth/csrf")
        self.assertEqual(response.status_code, 200)
        cookie = response.headers.get("set-cookie", "")
        self.assertIn("fc_v2_csrf=", cookie)
        self.assertIn("Max-Age=7776000", cookie)

    def test_default_session_lifetime_is_thirty_days(self):
        self.assertEqual(Settings().session_ttl_seconds, 60 * 60 * 24 * 30)


    def test_logout_clears_session_cookie(self):
        csrf = self.client.get("/api/v2/auth/csrf").json()["csrf_token"]
        self.client.post("/api/v2/auth/login",
            json={"username": "test-user", "password": "strong test password"},
            headers={"x-csrf-token": csrf})
        self.assertEqual(self.client.get("/api/v2/auth/me").status_code, 200)
        copied_session = self.client.cookies.get("fc_v2_session")
        out = self.client.post("/api/v2/auth/logout", headers={"x-csrf-token": csrf})
        self.assertEqual(out.status_code, 200)
        self.assertEqual(self.client.get("/api/v2/auth/me").status_code, 401)
        # A copied cookie must remain invalid after server-side revocation.
        self.client.cookies.set("fc_v2_session", copied_session)
        self.assertEqual(self.client.get("/api/v2/auth/me").status_code, 401)


if __name__ == "__main__":
    unittest.main()
