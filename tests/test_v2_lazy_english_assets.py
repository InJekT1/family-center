"""Regression checks for deferred English assets and mobile dashboard UX."""
from pathlib import Path
import re
import unittest

from tests.v2_asset_helpers import read_v2_template

def _read_v2_styles(root):
    css_dir = root / "static/v2/css"
    return "\n".join((css_dir / name).read_text(encoding="utf-8") for name in (
        "base.css", "today.css", "shopping.css", "family_finance.css", "english.css"
    ))


ROOT = Path(__file__).resolve().parents[1]


class LazyEnglishAssetsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.template = read_v2_template(ROOT)
        cls.loader = (ROOT / "static/v2/english_loader.js").read_text(encoding="utf-8")
        cls.css = _read_v2_styles(ROOT)
        cls.e2e = (ROOT / "scripts/v2_browser_e2e.py").read_text(encoding="utf-8")

    def test_english_payload_is_not_downloaded_during_initial_page_load(self):
        english_tags = re.findall(r'<script[^>]+src=["\']([^"\']*english[^"\']*)["\']', self.template)
        self.assertEqual(english_tags, ["/assets/v2/english_loader.js?v={{ asset_version }}"])
        self.assertIn('id="english-loader-status"', self.template)

    def test_loader_preserves_dependency_order_and_loads_only_once(self):
        expected = [
            "english_a1_full.js", "english_grammar_a1.js", "english_vocabulary_registry.js",
            "english_content_a2.js", "english_content_b1.js", "english_content_b2.js",
            "english_practice.js", "english_practice_levels.js", "english.js",
            "english_assessment.js", "english_study_plan.js", "english_sync.js",
            "english_content_c1.js", "english_content_c2.js",
        ]
        positions = [self.loader.index(name) for name in expected]
        self.assertEqual(positions, sorted(positions))
        self.assertIn("const loaded = new Set()", self.loader)
        self.assertIn("sources.filter((src) => !loaded.has(src)).map(loadScript)", self.loader)
        self.assertIn("deferredSources.filter((src) => !loaded.has(src)).map(loadScript)", self.loader)
        self.assertIn("if (ready) return Promise.resolve();", self.loader)
        self.assertIn("if (loading) return loading;", self.loader)
        self.assertIn("script.async = false", self.loader)

    def test_loader_has_retry_and_accessible_failure_feedback(self):
        self.assertIn("loading = null", self.loader)
        self.assertIn("Не удалось загрузить модуль английского", self.loader)
        self.assertIn('role="status"', self.template)
        self.assertIn("aria-busy", self.loader)
        self.assertIn("button.focus()", self.loader)

    def test_english_manifest_remains_documented_for_existing_course_checks(self):
        self.assertIn("english_content_a2.js", self.template)
        self.assertIn("english_practice.js", self.template)
        self.assertIn("/assets/v2/english.js", self.loader)
        self.assertIn("/assets/v2/english_assessment.js", self.loader)

    def test_mobile_dashboard_spacing_is_compact_and_navigation_stays_touchable(self):
        self.assertIn("@media (max-width: 720px)", self.css)
        self.assertIn(".fc-grid { gap: 10px; }", self.css)
        self.assertIn(".fc-card { padding: 14px;", self.css)
        self.assertIn(".fc-nav-item { min-width: 0;", self.css)
        self.assertIn("prefers-reduced-motion", self.css)

    def test_browser_smoke_matches_the_intentional_essential_layout(self):
        self.assertIn('page.locator("#english-card").wait_for(state="hidden")', self.e2e)
        self.assertIn('page.locator("#today-priority-list").wait_for(state="attached")', self.e2e)
        self.assertIn('page.locator(\'script[data-fc-english-module="true"]\').count() == 0', self.e2e)


if __name__ == "__main__":
    unittest.main()
