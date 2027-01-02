from pathlib import Path
import unittest

from tests.v2_asset_helpers import read_v2_template


class V2TodayCompactCardsTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(__file__).resolve().parents[1]
        self.template = read_v2_template(self.root)
        self.css = (self.root / "static/v2/css/today.css").read_text(encoding="utf-8")

    def test_all_four_today_cards_have_one_last_disclosure_control(self):
        for card_id in (
            "today-priority-details",
            "today-budget-details",
            "today-todos-details",
            "today-shopping-details",
        ):
            card = self.template.split(f'id="{card_id}"', 1)[1].split("</details>", 1)[0]
            summary = card.split("</summary>", 1)[0]
            self.assertEqual(summary.count('class="fc-card-collapse"'), 1, card_id)
            self.assertGreater(summary.rfind('class="fc-card-collapse"'), summary.rfind("</button>"), card_id)

    def test_shopping_header_has_no_add_button_and_keeps_navigation_before_collapse(self):
        card = self.template.split('id="today-shopping-details"', 1)[1].split("</details>", 1)[0]
        summary = card.split("</summary>", 1)[0]
        self.assertNotIn("today-shopping-add", summary)
        self.assertLess(summary.index('id="today-shopping-open"'), summary.index('class="fc-card-collapse"'))

    def test_budget_has_four_compact_clickable_tiles_and_operation_in_header(self):
        card = self.template.split('id="today-budget-details"', 1)[1].split("</details>", 1)[0]
        summary = card.split("</summary>", 1)[0]
        self.assertIn('data-wallet-action="budget"', summary)
        self.assertNotIn("Общий бюджет", card)
        self.assertIn('data-wallet-open="finance"', card)
        for key in ("today-fund-budget", "today-fund-products", "today-fund-home", "today-fund-fuel"):
            self.assertIn(f'id="{key}"', card)
        self.assertIn("grid-template-columns:repeat(4,minmax(0,1fr))", self.css)
        self.assertIn("letter-spacing:-.02em", self.css)

    def test_today_disclosure_controls_share_a_fixed_right_edge(self):
        for card_id in ("today-priority-details", "today-budget-details", "today-todos-details", "today-shopping-details"):
            self.assertIn(f"#{card_id} .fc-card-collapse", self.css)
        self.assertIn("#today-priority-details .fc-priority-title-short", self.css)
        self.assertIn("#today-shopping-details .fc-today-shopping-heading", self.css)


if __name__ == "__main__":
    unittest.main()
