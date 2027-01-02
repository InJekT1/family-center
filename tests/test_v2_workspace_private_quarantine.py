"""Regression coverage for legacy private rows inside shared workspaces."""

import unittest

from sqlalchemy.orm import Session

from app.v2.core.config import Settings
from app.v2.core.database import Base, build_engine, build_session_factory
from app.v2.core.passwords import hash_password
from app.v2.main import create_app
from app.v2.modules.family.models import Family
from app.v2.modules.identity.models import User
from app.v2.modules.home.module import HomeItem
from app.v2.modules.health.module import HealthRecord


class LegacyPrivateWorkspaceQuarantineTests(unittest.TestCase):
    def setUp(self):
        from fastapi.testclient import TestClient

        self.engine = build_engine("sqlite://")
        Base.metadata.create_all(self.engine)
        self.factory = build_session_factory(self.engine)
        with Session(self.engine) as db:
            family = Family(name="Владелец", invite_code="workspace-owner-code")
            db.add(family)
            db.flush()
            db.add_all([
                User(
                    id=101, username="workspace-owner", display_name="Владелец",
                    hashed_password=hash_password("workspace test password"),
                    family_id=family.id, is_admin=True,
                ),
                User(
                    id=102, username="workspace-guest", display_name="Гость",
                    hashed_password=hash_password("workspace test password"),
                ),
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

    def test_legacy_private_home_and_health_rows_remain_quarantined_after_revoke(self):
        with Session(self.engine) as db:
            owner = db.get(User, 101)
            family_id = owner.family_id
            legacy_home = HomeItem(
                family_id=family_id, owner_id=102, workspace_owner_id=101,
                item_name="Старая личная вещь гостя", is_shared=False,
            )
            legacy_health = HealthRecord(
                family_id=family_id, owner_id=102, workspace_owner_id=101,
                member_name="Гость", record_type="note",
                title="Старая личная запись гостя", is_shared=False,
            )
            db.add_all([legacy_home, legacy_health])
            db.commit()
            home_id, health_id = legacy_home.id, legacy_health.id

        headers = {"x-csrf-token": self.csrf}
        granted = self.client.post("/api/v2/workspaces/access", headers=headers, json={
            "username": "workspace-guest", "can_home": True, "can_health": True,
        })
        self.assertEqual(granted.status_code, 201, granted.text)

        owner_home = self.client.get("/api/v2/home/items")
        owner_health = self.client.get("/api/v2/health/records")
        self.assertEqual(owner_home.status_code, 200, owner_home.text)
        self.assertEqual(owner_health.status_code, 200, owner_health.text)
        self.assertNotIn(home_id, {item["id"] for item in owner_home.json()["items"]})
        self.assertNotIn(health_id, {item["id"] for item in owner_health.json()["items"]})

        guest = self.client.__class__(self.app)
        try:
            self._login(guest, "workspace-guest")
            selected = {"X-Workspace-Owner-ID": "101"}
            guest_home = guest.get("/api/v2/home/items", headers=selected)
            guest_health = guest.get("/api/v2/health/records", headers=selected)
            self.assertEqual(guest_home.status_code, 200, guest_home.text)
            self.assertEqual(guest_health.status_code, 200, guest_health.text)
            self.assertNotIn(home_id, {item["id"] for item in guest_home.json()["items"]})
            self.assertNotIn(health_id, {item["id"] for item in guest_health.json()["items"]})
        finally:
            guest.close()

        revoked = self.client.delete("/api/v2/workspaces/access/102", headers=headers)
        self.assertEqual(revoked.status_code, 204, revoked.text)
        owner_home_after_revoke = self.client.get("/api/v2/home/items")
        owner_health_after_revoke = self.client.get("/api/v2/health/records")
        self.assertNotIn(home_id, {item["id"] for item in owner_home_after_revoke.json()["items"]})
        self.assertNotIn(health_id, {item["id"] for item in owner_health_after_revoke.json()["items"]})
        with Session(self.engine) as db:
            self.assertIsNotNone(db.get(HomeItem, home_id))
            self.assertIsNotNone(db.get(HealthRecord, health_id))


if __name__ == "__main__":
    unittest.main()
