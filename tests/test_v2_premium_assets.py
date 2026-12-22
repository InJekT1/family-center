"""Premium dashboard design regression checks."""
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]


class PremiumDashboardAssetTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.css = (ROOT / "static/v2/premium.css").read_text(encoding="utf-8")
        cls.template = (ROOT / "templates/v2/today.html").read_text(encoding="utf-8")
        cls.script = (ROOT / "static/v2/today.js").read_text(encoding="utf-8")

    def test_premium_styles_load_after_base_styles(self):
        base = self.template.index("/assets/v2/family-center.css")
        premium = self.template.index("/assets/v2/premium.css")
        self.assertLess(base, premium)

    def test_dark_and_light_theme_tokens_exist(self):
        self.assertIn("--fc-bg: #101318", self.css)
        self.assertIn(':root[data-theme="light"]', self.css)
        self.assertIn("--fc-surface-raised: #ffffff", self.css)

    def test_mobile_and_safe_area_support(self):
        self.assertIn("@media (max-width: 720px)", self.css)
        self.assertIn("env(safe-area-inset-bottom)", self.css)
        self.assertIn("@media (max-width: 360px)", self.css)

    def test_reduced_motion_support(self):
        self.assertIn("@media (prefers-reduced-motion: reduce)", self.css)

    def test_dashboard_feature_regions_exist(self):
        for element_id in ("today-priority-list", "tasks-list", "shopping-list", "meal-week-list", "finance-income"):
            with self.subTest(element_id=element_id):
                self.assertIn(f'id="{element_id}"', self.template)

    def test_selected_section_is_restored_from_local_storage(self):
        self.assertIn('localStorage.getItem("fc-v2-section")', self.script)
        self.assertIn('localStorage.setItem("fc-v2-section", section)', self.script)
        self.assertIn('sectionTargets.has(savedSection)', self.script)

    def test_bottom_navigation_has_real_accessible_destinations(self):
        for section in ("today", "family", "shopping", "finance", "development"):
            with self.subTest(section=section):
                self.assertIn(f'data-section-target="{section}"', self.template)
                self.assertIn(f'data-section="{section}"', self.template)
        self.assertIn('type="button" data-section-target="today"', self.template)


if __name__ == "__main__":
    unittest.main()
