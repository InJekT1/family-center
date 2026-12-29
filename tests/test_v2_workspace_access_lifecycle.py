import unittest

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.v2.core.config import Settings
from app.v2.core.database import Base, build_engine, build_session_factory
from app.v2.core.passwords import hash_password
from app.v2.main import create_app
from app.v2.modules.family.models import Family
from app.v2.modules.identity.models import User


class WorkspaceAccessLifecycleApiTests(unittest.TestCase):
    def setUp(self):
        self.engine = build_engine("sqlite://")
        Base.metadata.create_all(self.engine)
        self.factory = build_session_factory(self.engine)
        with Session(self.engine) as db:
            family = Family(name="Владелец", invite_code="workspace-owner-code")
            db.add(family)
            db.flush()
            db.add_all([
                User(id=101, username="workspace-owner", display_name="Владелец",
                     hashed_password=hash_password("workspace test password"), family_id=family.id,
                     is_admin=True),
                User(id=102, username="workspace-guest", display_name="Гость",
                     hashed_password=hash_password("workspace test password")),
                User(id=103, username="standalone-owner", display_name="Личный владелец",
                     hashed_password=hash_password("workspace test password")),
            ])
            db.commit()
        self.app = create_app(Settings(
            session_secret="workspace-api-test-secret-more-than-32-bytes",
            database_url="sqlite://", cookie_secure=False,
        ), session_factory=self.factory)
        self.client = TestClient(self.app)
        self.csrf = self._login(self.client, "workspace-owner")

    def _login(self, client, username):
        csrf = client.get("/api/v2/auth/csrf").json()["csrf_token"]
        response = client.post("/api/v2/auth/login", json={
            "username": username, "password": "workspace test password",
        }, headers={"x-csrf-token": csrf})
        self.assertEqual(response.status_code, 200, response.text)
        return csrf

    def tearDown(self):
        self.client.close()
        self.engine.dispose()

    def test_revoked_member_can_be_reinvited_without_duplicate_acl_or_stale_permissions(self):
        headers = {"x-csrf-token": self.csrf}
        first_invite = self.client.post("/api/v2/workspaces/access", headers=headers, json={
            "username": "workspace-guest", "can_shopping": True, "can_home": True,
        })
        self.assertEqual(first_invite.status_code, 201, first_invite.text)

        revoked = self.client.delete(
            "/api/v2/workspaces/access/102", headers=headers,
        )
        self.assertEqual(revoked.status_code, 204, revoked.text)

        guest = self.client.__class__(self.app)
        try:
            self._login(guest, "workspace-guest")
            selected = {"X-Workspace-Owner-ID": "101"}
            denied_while_revoked = guest.get("/api/v2/shopping/items", headers=selected)
            self.assertEqual(denied_while_revoked.status_code, 404, denied_while_revoked.text)

            reinvited = self.client.post("/api/v2/workspaces/access", headers=headers, json={
                "username": "workspace-guest", "can_home": True,
            })
            self.assertEqual(reinvited.status_code, 201, reinvited.text)
            self.assertTrue(reinvited.json()["is_active"])
            self.assertTrue(reinvited.json()["can_home"])
            self.assertFalse(reinvited.json()["can_shopping"])

            available = guest.get("/api/v2/workspaces")
            self.assertEqual(available.status_code, 200, available.text)
            memberships = [row for row in available.json()["available"] if row["owner_id"] == 101]
            self.assertEqual(len(memberships), 1)
            self.assertTrue(memberships[0]["permissions"]["can_home"])
            self.assertFalse(memberships[0]["permissions"]["can_shopping"])

            home = guest.get("/api/v2/home/items", headers=selected)
            shopping = guest.get("/api/v2/shopping/items", headers=selected)
            self.assertEqual(home.status_code, 200, home.text)
            self.assertEqual(shopping.status_code, 403, shopping.text)
        finally:
            guest.close()


    def test_empty_permission_grant_is_rejected_and_clearing_all_permissions_revokes_membership(self):
        headers = {"x-csrf-token": self.csrf}
        empty_grant = self.client.post("/api/v2/workspaces/access", headers=headers, json={
            "username": "workspace-guest",
        })
        self.assertEqual(empty_grant.status_code, 422, empty_grant.text)

        granted = self.client.post("/api/v2/workspaces/access", headers=headers, json={
            "username": "workspace-guest", "can_tasks": True,
        })
        self.assertEqual(granted.status_code, 201, granted.text)
        self.assertTrue(granted.json()["is_active"])

        cleared = self.client.patch("/api/v2/workspaces/access/102", headers=headers, json={
            "can_shopping": False, "can_recipes": False, "can_finance": False,
            "can_tasks": False, "can_auto": False, "can_home": False,
            "can_health": False, "can_chat": False,
        })
        self.assertEqual(cleared.status_code, 200, cleared.text)
        self.assertFalse(cleared.json()["is_active"])

        guest = self.client.__class__(self.app)
        try:
            self._login(guest, "workspace-guest")
            available = guest.get("/api/v2/workspaces")
            self.assertEqual(available.status_code, 200, available.text)
            self.assertEqual(available.json()["available"], [])
            denied = guest.get("/api/v2/tasks", headers={"X-Workspace-Owner-ID": "101"})
            self.assertEqual(denied.status_code, 404, denied.text)
        finally:
            guest.close()

        reinvited = self.client.post("/api/v2/workspaces/access", headers=headers, json={
            "username": "workspace-guest", "can_home": True,
        })
        self.assertEqual(reinvited.status_code, 201, reinvited.text)
        self.assertTrue(reinvited.json()["is_active"])
        self.assertTrue(reinvited.json()["can_home"])
        self.assertFalse(reinvited.json()["can_tasks"])


if __name__ == "__main__":
    unittest.main()
