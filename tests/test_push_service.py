import json
import os
import stat
import tempfile
import unittest
from unittest.mock import patch

from app import push_service


class VapidKeyPersistenceTests(unittest.TestCase):
    def test_vapid_key_pair_is_stable_across_loads_and_owner_only(self):
        with tempfile.TemporaryDirectory() as directory:
            path = os.path.join(directory, "vapid_keys.json")
            with patch.object(push_service, "KEYS_PATH", path):
                first = push_service.get_vapid_keys()
                second = push_service.get_vapid_keys()

            self.assertEqual(first, second)
            self.assertEqual(set(first), {"private_key", "public_key"})
            if os.name == "posix":
                self.assertEqual(stat.S_IMODE(os.stat(path).st_mode), 0o600)

    def test_invalid_existing_vapid_file_fails_closed_instead_of_rotating_keys(self):
        with tempfile.TemporaryDirectory() as directory:
            path = os.path.join(directory, "vapid_keys.json")
            with open(path, "w", encoding="utf-8") as handle:
                json.dump({"private_key": "broken", "public_key": "broken"}, handle)
            with patch.object(push_service, "KEYS_PATH", path):
                with self.assertRaisesRegex(RuntimeError, "VAPID key file"):
                    push_service.get_vapid_keys()
            with open(path, "r", encoding="utf-8") as handle:
                self.assertEqual(json.load(handle), {"private_key": "broken", "public_key": "broken"})


    def test_push_endpoint_allowlist_rejects_lookalike_hosts_and_plain_http(self):
        self.assertTrue(push_service.is_trusted_push_endpoint(
            "https://web.push.apple.com/device/token"
        ))
        self.assertTrue(push_service.is_trusted_push_endpoint(
            "https://fcm.googleapis.com/fcm/send/token"
        ))
        self.assertFalse(push_service.is_trusted_push_endpoint(
            "https://web.push.apple.com.attacker.example/device/token"
        ))
        self.assertFalse(push_service.is_trusted_push_endpoint(
            "http://fcm.googleapis.com/fcm/send/token"
        ))
        self.assertFalse(push_service.is_trusted_push_endpoint(
            "https://user:pass@fcm.googleapis.com/fcm/send/token"
        ))


if __name__ == "__main__":
    unittest.main()
