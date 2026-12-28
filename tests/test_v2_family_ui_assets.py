import unittest
from pathlib import Path


class V2FamilyUiAssetTests(unittest.TestCase):
    def test_workspace_permission_controls_are_available(self):
        root = Path(__file__).resolve().parents[1]
        template = (root / "templates/v2/today.html").read_text(encoding="utf-8")
        settings = (root / "static/v2/settings.js").read_text(encoding="utf-8")
        self.assertIn('id="workspace-access-form"', template)
        self.assertIn('id="workspace-access-members"', template)
        for permission in ("can_shopping", "can_recipes", "can_finance", "can_tasks",
                           "can_auto", "can_home", "can_health", "can_chat"):
            self.assertIn(permission, template)
            self.assertIn(permission, settings)
        self.assertIn('"/api/v2/workspaces/access"', settings)
        self.assertIn('"/api/v2/workspaces/access/" + member.member_id', settings)
        self.assertIn("Отозвать доступ", settings)

    def test_shopping_wake_lock_and_modal_dismissal_are_explicit(self):
        from pathlib import Path
        html = Path("templates/v2/today.html").read_text(encoding="utf-8")
        script = Path("static/v2/today.js").read_text(encoding="utf-8")
        self.assertGreaterEqual(html.count('data-wake-lock-toggle'), 2)
        self.assertIn('navigator.wakeLock.request("screen")', script)
        self.assertIn('dialog.addEventListener("cancel"', script)
        self.assertIn('event.target === dialog', script)

    def test_shared_shopping_and_task_author_labels_are_rendered_compactly(self):
        html = Path("templates/v2/today.html").read_text(encoding="utf-8")
        script = Path("static/v2/today.js").read_text(encoding="utf-8")
        css = Path("static/v2/premium.css").read_text(encoding="utf-8")
        self.assertIn('Добавил: ', script)
        self.assertIn('workspace_member_count', script)
        self.assertIn('.fc-item-author', css)

    def test_workspace_selector_is_mobile_header_control_and_persists_context(self):
        root = Path(__file__).resolve().parents[1]
        template = (root / "templates/v2/today.html").read_text(encoding="utf-8")
        script = (root / "static/v2/today.js").read_text(encoding="utf-8")
        styles = (root / "static/v2/premium.css").read_text(encoding="utf-8")
        self.assertIn('id="workspace-switch"', template)
        self.assertIn('X-Workspace-Owner-ID', script)
        self.assertIn('fc-v2-workspace-owner', script)
        self.assertIn('loadWorkspaceOptions', script)
        self.assertIn('fc-workspace-switch', styles)
        self.assertIn('max-width: 520px', styles)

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
