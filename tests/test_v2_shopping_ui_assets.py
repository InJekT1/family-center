import unittest
from pathlib import Path


class V2ShoppingUiAssetTests(unittest.TestCase):
    def test_purchase_history_supports_restore_and_repeat_as_separate_actions(self):
        root = Path(__file__).resolve().parents[1]
        script = (root / "static/v2/today.js").read_text(encoding="utf-8")
        self.assertIn('textContent = "Вернуть"', script)
        self.assertIn('textContent = "Повторить"', script)
        self.assertIn('/api/v2/shopping/items/history/repeat', script)
        self.assertIn("Копия добавлена в текущий список покупок.", script)
        self.assertIn("/api/v2/shopping/items/history/repeat-store", script)
        self.assertIn("Повторить покупки магазина", script)
        self.assertIn("/api/v2/shopping/items/history/repeat-latest-store", script)
        self.assertIn("Повторить последний чек", script)
        self.assertIn("/api/v2/shopping/items/history/repeat-date", script)
        self.assertIn("Повторить чек за дату", script)
        self.assertIn("latest_purchase_at", script)
        self.assertIn("latest_purchase_count", script)
        self.assertIn("Повторить выбранные (", script)
        self.assertIn("selectedHistoryIds", script)
        self.assertIn("item_ids: [...selectedHistoryIds]", script)

    def test_shopping_workspace_has_three_persistent_views_and_mobile_layout(self):
        root = Path(__file__).resolve().parents[1]
        template = (root / "templates/v2/today.html").read_text(encoding="utf-8")
        script = (root / "static/v2/today.js").read_text(encoding="utf-8")
        styles = (root / "static/v2/premium.css").read_text(encoding="utf-8")

        self.assertIn('id="shopping-workspace" data-section="shopping"', template)
        self.assertIn('data-shopping-tab="list"', template)
        self.assertIn('data-shopping-tab="menu"', template)
        self.assertIn('data-shopping-tab="archive"', template)
        self.assertIn('select name="store_name"', template)
        self.assertIn('fc-v2-shopping-tab', script)
        self.assertIn('setShoppingTab', script)
        self.assertIn('@media (max-width: 768px)', styles)
        self.assertIn('.fc-app { padding-bottom: calc(90px + env(safe-area-inset-bottom)); }', styles)
        self.assertIn(':root[data-theme="light"]', styles)
        self.assertIn('--fc-bg: #101318', styles)


if __name__ == "__main__":
    unittest.main()
