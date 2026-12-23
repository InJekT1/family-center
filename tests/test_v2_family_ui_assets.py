import unittest
from pathlib import Path


class V2FamilyUiAssetTests(unittest.TestCase):
    def test_admin_can_copy_invitation_code_and_rotate_it(self):
        root = Path(__file__).resolve().parents[1]
        template = (root / "templates/v2/today.html").read_text(encoding="utf-8")
        settings = (root / "static/v2/settings.js").read_text(encoding="utf-8")
        self.assertIn('id="family-invite-copy"', template)
        self.assertIn('id="family-invite-code"', template)
        self.assertIn('getElementById("family-invite-copy")?.addEventListener', settings)
        self.assertIn("navigator.clipboard?.writeText", settings)
        self.assertIn("Код приглашения скопирован.", settings)
        self.assertIn('copyInvite.hidden = !family.is_admin || !family.invite_code;', settings)
        self.assertIn('getElementById("family-invite-rotate")?.addEventListener', settings)
        self.assertIn("/api/v2/family/admin/", settings)
        self.assertIn('member.is_admin ? "revoke" : "grant"', settings)
        self.assertIn("Снять права", settings)
        self.assertIn("Сделать администратором", settings)


if __name__ == "__main__":
    unittest.main()
