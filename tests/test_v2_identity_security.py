import unittest

from sqlalchemy.orm import Session

from app.v2.core.database import Base, build_engine
from app.v2.core.passwords import hash_password, verify_password_and_update
from app.v2.modules.family.models import Family
from app.v2.modules.identity.models import User
from app.v2.modules.identity.repository import get_user_by_id, get_user_by_username


class V2IdentitySecurityTests(unittest.TestCase):
    def test_password_hash_and_verification(self):
        stored = hash_password("correct horse battery")
        valid, replacement = verify_password_and_update("correct horse battery", stored)
        self.assertTrue(valid)
        self.assertIsNone(replacement)
        self.assertFalse(verify_password_and_update("wrong password", stored)[0])

    def test_legacy_bcrypt_hash_is_verified_and_upgraded(self):
        from passlib.context import CryptContext

        legacy_hash = CryptContext(schemes=["bcrypt"]).hash("legacy password")
        valid, replacement = verify_password_and_update("legacy password", legacy_hash)
        self.assertTrue(valid)
        self.assertIsNotNone(replacement)
        self.assertTrue(verify_password_and_update("legacy password", replacement)[0])

    def test_identity_lookup_uses_exact_username_and_id(self):
        engine = build_engine("sqlite://")
        Base.metadata.create_all(engine)
        try:
            with Session(engine) as db:
                family = Family(name="Test", invite_code="identity-family")
                db.add(family)
                db.flush()
                user = User(
                    username="ExactUser", display_name="Test User",
                    hashed_password=hash_password("safe test password"),
                    family_id=family.id,
                )
                db.add(user)
                db.commit()
                self.assertEqual(get_user_by_id(db, user.id).username, "ExactUser")
                self.assertEqual(get_user_by_username(db, "ExactUser").id, user.id)
                self.assertIsNone(get_user_by_username(db, "exactuser"))
                self.assertIsNone(get_user_by_username(db, "" ))
        finally:
            engine.dispose()


if __name__ == "__main__":
    unittest.main()
