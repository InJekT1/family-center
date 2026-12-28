import unittest

from app.v2.core.security import create_session_token, verify_session_token


class V2SessionTokenTests(unittest.TestCase):
    SECRET = "test-only-secret-that-is-at-least-32-bytes"

    def test_round_trip_returns_user_id(self):
        token = create_session_token(42, self.SECRET, 3600, now=1_000)
        self.assertEqual(verify_session_token(token, self.SECRET, now=1_100), 42)

    def test_tampering_is_rejected(self):
        token = create_session_token(42, self.SECRET, 3600, now=1_000)
        changed = token.replace(".42.", ".43.", 1)
        self.assertIsNone(verify_session_token(changed, self.SECRET, now=1_100))

    def test_expired_token_is_rejected(self):
        token = create_session_token(42, self.SECRET, 300, now=1_000)
        self.assertIsNone(verify_session_token(token, self.SECRET, now=1_300))

    def test_future_issued_token_is_rejected(self):
        token = create_session_token(42, self.SECRET, 3600, now=2_000)
        self.assertIsNone(verify_session_token(token, self.SECRET, now=1_000))

    def test_weak_secret_is_rejected(self):
        with self.assertRaises(ValueError):
            create_session_token(42, "short", 3600, now=1_000)


    def test_session_renewal_can_preserve_server_side_session_id(self):
        token = create_session_token(42, self.SECRET, 3600, now=2_000, nonce="existing-session-id")
        self.assertEqual(token.split(".")[4], "existing-session-id")
        self.assertEqual(verify_session_token(token, self.SECRET, now=2_100), 42)

    def test_invalid_user_id_is_rejected(self):
        with self.assertRaises(ValueError):
            create_session_token(0, self.SECRET, 3600, now=1_000)


if __name__ == "__main__":
    unittest.main()
