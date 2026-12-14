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
        self.assertIn("/static/family-center-ui.js", response.text)
        self.assertIn("defer", response.text)


if __name__ == "__main__":
    unittest.main()
