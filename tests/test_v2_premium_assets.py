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

    def test_finance_breakdown_is_connected_to_the_current_period(self):
        finance = (ROOT / "static/v2/finance.js").read_text(encoding="utf-8")
        self.assertIn('id="finance-breakdown"', self.template)
        self.assertIn('"/api/v2/finance/breakdown?period_id="', finance)
        self.assertIn("Общий бюджет", finance)
        self.assertIn("Личные операции", finance)
        self.assertIn("По участникам", finance)

    def test_health_records_have_member_type_and_status_filters(self):
        health = (ROOT / "static/v2/health.js").read_text(encoding="utf-8")
        for control in ("health-filter-member", "health-filter-type", "health-filter-status", "health-filter-reset"):
            self.assertIn(f'id="{control}"', self.template)
        self.assertIn('"/api/v2/health/records"', health)
        self.assertIn('params.set("record_type", type)', health)
        self.assertIn('params.set("status", status)', health)

    def test_home_inventory_filters_are_sent_to_the_api(self):
        home = (ROOT / "static/v2/home.js").read_text(encoding="utf-8")
        for control in ("home-category-filter", "home-room-filter", "home-shared-filter"):
            self.assertIn(f'id="{control}"', self.template)
        self.assertIn('params.set("category", category)', home)
        self.assertIn('params.set("room", room)', home)
        self.assertIn('params.set("shared", shared)', home)

    def test_shopping_store_summary_is_loaded_and_rendered(self):
        self.assertIn('id="shopping-store-summary"', self.template)
        self.assertIn('"/api/v2/shopping/items/stores/summary"', self.script)
        self.assertIn("snapshot.shopping.stores = shoppingStores.items || []", self.script)
        self.assertIn("store.active_count", self.script)
        self.assertIn("store.purchased_count", self.script)

    def test_calendar_can_show_only_events_or_only_tasks(self):
        calendar = (ROOT / "static/v2/calendar.js").read_text(encoding="utf-8")
        self.assertIn('id="calendar-item-type-filter"', self.template)
        self.assertIn('activeItemTypeFilter === "events"', calendar)
        self.assertIn('activeItemTypeFilter === "tasks"', calendar)
        self.assertIn('itemTypeFilter.addEventListener("change"', calendar)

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
