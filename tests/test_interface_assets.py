import os
import unittest

os.environ.setdefault("SESSION_SECRET", "interface-test-session-secret")
os.environ.setdefault("VOICE_UPLOAD_DIR", "/tmp/family-center-interface-test-voice")

from starlette.testclient import TestClient

from app.main import app


class InterfaceAssetTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app)

    def test_new_interface_assets_are_served(self):
        css = self.client.get("/static/family-center-ui.css")
        js = self.client.get("/static/family-center-ui.js")
        self.assertEqual(css.status_code, 200)
        self.assertEqual(js.status_code, 200)
        self.assertIn("min-width: 900px", css.text)
        self.assertIn("window.showTab = activateTab", js.text)
        self.assertIn("addSectionHeadings", js.text)
        self.assertIn("sectionMeta", js.text)
        self.assertIn("aria-current", js.text)

    def test_application_shell_loads_new_interface_assets(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertIn("/static/family-center-ui.css", response.text)
        self.assertIn("/static/family-center-ui.js?v=2", response.text)
        self.assertIn("/static/family-center-ui.css?v=2", response.text)
        self.assertIn("defer", response.text)


    def test_module_templates_and_responsive_styles_are_present(self):
        from pathlib import Path

        root = Path(__file__).resolve().parents[1]
        expected_sections = {
            "tab_budget.html": 'id="budget"',
            "tab_shopping.html": 'id="shopping"',
            "tab_tasks.html": 'id="tasks"',
            "tab_chat.html": 'id="chat"',
            "tab_auto.html": 'id="auto"',
            "tab_english.html": 'id="english"',
            "tab_health.html": 'id="health"',
            "tab_storage.html": 'id="storage"',
            "tab_settings.html": 'id="settings"',
        }
        for filename, marker in expected_sections.items():
            with self.subTest(template=filename):
                content = (root / "templates" / filename).read_text(encoding="utf-8")
                self.assertIn(marker, content)

        css = (root / "static" / "family-center-ui.css").read_text(encoding="utf-8")
        self.assertIn("#health .card form.row", css)
        self.assertIn("#storage .storage-row", css)
        self.assertIn("#english .card", css)
        self.assertIn("#chat .tg-container", css)
        self.assertIn("@media (max-width: 560px)", css)


    def test_navigation_registry_and_history_sync(self):
        from pathlib import Path
        import re

        root = Path(__file__).resolve().parents[1]
        js = (root / "static" / "family-center-ui.js").read_text(encoding="utf-8")
        expected_tabs = {
            "today", "shopping", "budget", "tasks", "chat",
            "auto", "english", "health", "storage", "settings",
        }
        match = re.search(r"knownTabs\s*=\s*new Set\(\[(.*?)\]\)", js, re.S)
        self.assertIsNotNone(match, "Navigation registry must exist")
        registered = set(re.findall("[\\x27\\x22]([a-z_]+)[\\x27\\x22]", match.group(1)))
        self.assertEqual(registered, expected_tabs)
        self.assertIn("window.addEventListener('popstate', syncTabFromLocation)", js)
        self.assertIn("window.addEventListener('pageshow', syncTabFromLocation)", js)
        self.assertIn("history.pushState", js)


    def test_modal_keyboard_and_accessibility_support(self):
        from pathlib import Path

        root = Path(__file__).resolve().parents[1]
        js = (root / "static" / "family-center-ui.js").read_text(encoding="utf-8")
        self.assertIn("event.key === 'Escape'", js)
        self.assertIn("event.key === 'Tab'", js)
        self.assertIn("aria-modal", js)
        self.assertIn("aria-hidden", js)
        self.assertIn("modalFocusReturn", js)
        self.assertIn("close_month", js)

if __name__ == "__main__":
    unittest.main()
