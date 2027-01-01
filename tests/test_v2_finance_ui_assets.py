import unittest
from pathlib import Path

def _read_v2_styles(root):
    css_dir = root / "static/v2/css"
    return "\\n".join((css_dir / name).read_text(encoding="utf-8") for name in (
        "base.css", "today.css", "shopping.css", "family_finance.css", "english.css"
    ))



class V2FinanceUiAssetTests(unittest.TestCase):
    def test_savings_goal_progress_is_rendered_accessibly(self):
        root = Path(__file__).resolve().parents[1]
        finance = (root / "static/v2/finance.js").read_text(encoding="utf-8")
        self.assertIn("target_progress_percent", finance)
        self.assertIn("target_remaining", finance)
        self.assertIn('role", "progressbar"', finance)
        self.assertIn("Цель достигнута", finance)
        styles = _read_v2_styles(root)
        self.assertIn(".fc-finance-goal-track", styles)
        self.assertIn(".fc-finance-goal-progress", styles)

    def test_category_spending_shares_have_accessible_progress_bars(self):
        root = Path(__file__).resolve().parents[1]
        finance = (root / "static/v2/finance.js").read_text(encoding="utf-8")
        self.assertIn("fc-finance-category-track", finance)
        self.assertIn('role", "progressbar"', finance)
        self.assertIn('aria-valuenow', finance)
        self.assertIn('style.width = share + "%"', finance)
        self.assertIn("Сравнение с предыдущим периодом", finance)
        self.assertIn("data.comparison.previous_start", finance)

    def test_account_transfer_and_history_are_available_in_the_funds_panel(self):
        root = Path(__file__).resolve().parents[1]
        template = (root / "templates/v2/today.html").read_text(encoding="utf-8")
        finance = (root / "static/v2/finance.js").read_text(encoding="utf-8")
        today = (root / "static/v2/today.js").read_text(encoding="utf-8")

        self.assertIn('id="finance-account-transfer-form"', template)
        self.assertIn('name="source_account_id"', template)
        self.assertIn('name="destination_account_id"', template)
        self.assertIn('name="amount" type="number"', template)
        self.assertIn('transferForm.hidden = accountItems.length < 2;', finance)
        self.assertIn('"/api/v2/finance/accounts/" + account.id + "/history"', finance)
        self.assertIn('"/api/v2/finance/accounts/transfer"', today)
        self.assertIn("source_account_id: Number(source)", today)
        self.assertIn("destination_account_id: Number(destination)", today)

    def test_mandatory_payment_forecast_is_loaded_and_rendered(self):
        root = Path(__file__).resolve().parents[1]
        finance = (root / "static/v2/finance.js").read_text(encoding="utf-8")
        today = (root / "static/v2/today.js").read_text(encoding="utf-8")
        self.assertIn('"/api/v2/finance/mandatory/overview"', today)
        self.assertIn("mandatoryOverview: financeMandatoryOverview", today)
        self.assertIn("overview.remaining_total", finance)
        self.assertIn('payment.status === "overdue"', finance)
        self.assertIn("payment.due_date", finance)
        self.assertIn('id="finance-filter-summary"', (root / "templates/v2/today.html").read_text(encoding="utf-8"))
        self.assertIn("income - expense", finance)

    def test_account_history_labels_transfer_ledger_entries(self):
        root = Path(__file__).resolve().parents[1]
        finance = (root / "static/v2/finance.js").read_text(encoding="utf-8")
        self.assertIn("Перевод · зачисление", finance)
        self.assertIn("Перевод · списание", finance)
        self.assertIn('historyButton.setAttribute("aria-expanded", "false")', finance)


    def test_transaction_edit_and_archive_use_inline_controls_and_cent_validation(self):
        root = Path(__file__).resolve().parents[1]
        finance = (root / "static/v2/finance.js").read_text(encoding="utf-8")
        styles = _read_v2_styles(root)
        self.assertIn("fc-finance-edit-form", finance)
        self.assertIn(r"/^\d+([.,]\d{1,2})?$/", finance)
        self.assertIn('method: "PATCH"', finance)
        self.assertIn('method: "DELETE"', finance)
        self.assertIn('remove.textContent = "Точно?"', finance)
        self.assertNotIn("window.prompt", finance)
        self.assertNotIn("window.confirm", finance)
        self.assertIn(".fc-finance-edit-form", styles)



if __name__ == "__main__":
    unittest.main()

    def test_spending_forecast_is_loaded_and_rendered(self):
        root = Path(__file__).resolve().parents[1]
        template = (root / "templates/v2/today.html").read_text(encoding="utf-8")
        today = (root / "static/v2/today.js").read_text(encoding="utf-8")
        finance = (root / "static/v2/finance.js").read_text(encoding="utf-8")
        self.assertIn('id="finance-spending-forecast"', template)
        self.assertIn('"/api/v2/finance/forecast"', today)
        self.assertIn("daily_spending_limit", finance)
        self.assertIn("available_after_mandatory", finance)
