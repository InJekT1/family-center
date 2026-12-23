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


if __name__ == "__main__":
    unittest.main()
