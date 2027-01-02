import unittest

from sqlalchemy.orm import Session

from app.v2.core.database import Base, build_engine
from app.v2.core.permissions import belongs_to_family
from app.v2.modules.family.models import Family
from app.v2.modules.family.repository import get_family, get_member, list_members
from app.v2.modules.family.service import get_family_overview
from app.v2.modules.identity.models import User


class V2FamilyRepositoryTests(unittest.TestCase):
    def setUp(self):
        self.engine = build_engine("sqlite://")
        Base.metadata.create_all(self.engine)
        self.db = Session(self.engine)
        family_a = Family(name="A", invite_code="family-a")
        family_b = Family(name="B", invite_code="family-b")
        self.db.add_all([family_a, family_b])
        self.db.flush()
        self.family_a_id = family_a.id
        self.family_b_id = family_b.id
        self.user_a = User(
            username="user-a", display_name="User A", hashed_password="legacy-hash",
            family_id=self.family_a_id,
        )
        self.user_b = User(
            username="user-b", display_name="User B", hashed_password="legacy-hash",
            family_id=self.family_b_id,
        )
        self.db.add_all([self.user_a, self.user_b])
        self.db.commit()

    def tearDown(self):
        self.db.close()
        self.engine.dispose()

    def test_family_and_member_queries_are_scoped(self):
        self.assertEqual(get_family(self.db, self.family_a_id).name, "A")
        self.assertIsNotNone(get_member(self.db, self.family_a_id, self.user_a.id))
        self.assertIsNone(get_member(self.db, self.family_a_id, self.user_b.id))
        self.assertEqual([u.username for u in list_members(self.db, self.family_a_id)], ["user-a"])

    def test_family_membership_policy_fails_closed(self):
        self.assertTrue(belongs_to_family(self.user_a, self.family_a_id))
        self.assertFalse(belongs_to_family(self.user_a, self.family_b_id))
        self.assertFalse(belongs_to_family(None, self.family_a_id))

    def test_family_overview_excludes_credentials_and_other_families(self):
        payload = get_family_overview(self.db, self.user_a)
        self.assertEqual(payload["name"], "A")
        self.assertEqual([m["display_name"] for m in payload["members"]], ["User A"])
        self.assertNotIn("hashed_password", payload)
        self.assertNotIn("hashed_password", payload["members"][0])
        orphan = User(username="orphan", display_name="Orphan", hashed_password="hash")
        self.assertIsNone(get_family_overview(self.db, orphan))


if __name__ == "__main__":
    unittest.main()
