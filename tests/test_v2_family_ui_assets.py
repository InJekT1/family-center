import unittest
from pathlib import Path

def _read_v2_styles(root):
    css_dir = root / "static/v2/css"
    return "\\n".join((css_dir / name).read_text(encoding="utf-8") for name in (
        "base.css", "today.css", "shopping.css", "family_finance.css", "english.css"
    ))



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
        self.assertIn("Доступ отозван. Сохранение прав повторно откроет доступ этому участнику.", settings)
        self.assertIn('member.is_active ? "Сохранить права" : "Сохранить и восстановить доступ"', settings)
        self.assertIn("revoke.hidden = !member.is_active", settings)

    def test_english_workspace_shell_opens_before_lazy_course_bundle_finishes(self):
        root = Path(__file__).resolve().parents[1]
        loader = (root / "static/v2/english_loader.js").read_text(encoding="utf-8")
        self.assertIn('const app = document.getElementById("english-app")', loader)
        self.assertIn('if (app) app.hidden = false', loader)
        self.assertIn('if (card) card.hidden = true', loader)
        self.assertLess(loader.index('if (app) app.hidden = false'), loader.index('await ensureLoaded()'))
        self.assertIn('syncStatus.textContent = error.message', loader)

    def test_shopping_wake_lock_and_modal_dismissal_are_explicit(self):
        from pathlib import Path
        html = Path("templates/v2/today.html").read_text(encoding="utf-8")
        script = Path("static/v2/today.js").read_text(encoding="utf-8")
        self.assertEqual(html.count('data-wake-lock-toggle'), 1)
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
        styles = _read_v2_styles(root)
        self.assertIn('id="workspace-switch"', template)
        self.assertIn('X-Workspace-Owner-ID', script)
        self.assertIn('fc-v2-workspace-owner', script)
        self.assertIn('loadWorkspaceOptions', script)
        self.assertIn('fc-workspace-switch', styles)
        self.assertIn('max-width: 520px', styles)

    def test_guest_workspace_permissions_hide_inaccessible_sections_and_refresh_acl(self):
        root = Path(__file__).resolve().parents[1]
        template = (root / "templates/v2/today.html").read_text(encoding="utf-8")
        today = (root / "static/v2/today.js").read_text(encoding="utf-8")
        settings = (root / "static/v2/settings.js").read_text(encoding="utf-8")
        extended = (root / "static/v2/extended.js").read_text(encoding="utf-8")
        for selector in ("today-todos-card", "today-quick-task", "today-quick-shopping", "today-quick-add", "calendar-card", "birthdays-card", "finance-card",
                         "shopping-workspace", "health-card", "medication-card",
                         "storage-card", "vehicle-card", "family-chat-card",
                         "workspace-access-details"):
            self.assertIn(f'setNodeAccess("{selector}"', today)
        self.assertIn('setNodeAccess("shopping-recipes-archive", canRecipes)', today)
        self.assertIn('setNodeAccess("shopping-history-archive", canShopping)', today)
        self.assertIn('panel.dataset.workspaceAccessHidden !== "true"', today)
        self.assertIn('targetButton?.hidden', today)
        self.assertIn('document.addEventListener("visibilitychange"', today)
        self.assertIn('fc-workspace-access-changed', today)
        self.assertIn('document.dispatchEvent(new Event("fc-workspace-access-changed"))', settings)
        self.assertIn('deniedBySelectedWorkspace', settings)
        self.assertIn('statusCard.dataset.workspaceAccessHidden', extended)
        self.assertIn('id="calendar-card"', template)
        self.assertIn('id="shopping-tabs"', template)
        self.assertIn('id="dated-meals-archive"', template)
        self.assertIn('setNodeAccess("meals-card", canShopping || canRecipes)', today)
        self.assertIn('const canAccess = (node) => Boolean(node) && node.dataset.workspaceAccessHidden !== "true"', today)
        self.assertIn('datedMealsArchive.hidden = tab !== "menu" || !canAccess(datedMealsArchive)', today)
        self.assertIn('button.hidden = tab === "list" || tab === "menu" ? !canShopping : !(canShopping || canRecipes)', today)
        self.assertIn('workspaceListCache = result', today)
        self.assertIn('applyWorkspacePermissions();', today)
        workspace_change = today[today.index('workspaceSwitch?.addEventListener("change"'):]
        immediate_acl_position = workspace_change.find('applyWorkspacePermissions();')
        refresh_position = workspace_change.find('await showDashboard();')
        self.assertGreaterEqual(immediate_acl_position, 0, "Workspace switch must apply ACL.")
        self.assertGreaterEqual(refresh_position, 0, "Workspace switch must refresh the dashboard.")
        self.assertLess(
            immediate_acl_position,
            refresh_position,
            "Cached ACL must be applied before the asynchronous dashboard refresh.",
        )
        self.assertIn('node.tagName === "DIALOG" && node.open', today)
        for dialog_id in ("shopping-trash-dialog", "shopping-stores-dialog",
                          "shopping-receipt-dialog", "shopping-item-dialog",
                          "shopping-fund-topup-dialog", "shopping-checkout-dialog",
                          "weekly-ingredients-dialog"):
            self.assertIn(f'"{dialog_id}"', today)
        self.assertIn('].forEach(id => setNodeAccess(id, canShopping))', today)
        for dialog_id in ("recipe-detail-dialog", "recipe-categories-dialog",
                          "recipe-menu-choice-dialog", "recipe-menu-date-dialog"):
            self.assertIn(f'"{dialog_id}"', today)
        self.assertIn('].forEach(id => setNodeAccess(id, canRecipes))', today)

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
