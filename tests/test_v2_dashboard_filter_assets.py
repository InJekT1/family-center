from pathlib import Path
import unittest


class V2DashboardFilterAssetTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(__file__).resolve().parents[1]
        self.template = (self.root / "templates/v2/today.html").read_text(encoding="utf-8")

    def test_calendar_search_filters_tasks_events_and_assignees(self):
        script = (self.root / "static/v2/calendar.js").read_text(encoding="utf-8")
        self.assertIn('id="calendar-search"', self.template)
        self.assertIn("activeCalendarSearch", script)
        self.assertIn("searchable.includes(searchTerm)", script)

    def test_health_search_filters_record_text_without_replacing_server_filters(self):
        script = (self.root / "static/v2/health.js").read_text(encoding="utf-8")
        self.assertIn('id="health-filter-search"', self.template)
        self.assertIn("activeHealthSearch", script)
        self.assertIn("item.details", script)
        self.assertIn("applyHealthFilters()", script)

    def test_home_reminders_can_be_filtered_by_due_kind(self):
        script = (self.root / "static/v2/home.js").read_text(encoding="utf-8")
        self.assertIn('id="home-reminder-kind-filter"', self.template)
        self.assertIn('item.kind === "Гарантия"', script)
        self.assertIn('item.kind === "Обслуживание"', script)

    def test_birthdays_can_expand_beyond_initial_eight(self):
        script = (self.root / "static/v2/birthdays.js").read_text(encoding="utf-8")
        self.assertIn('id="birthdays-toggle"', self.template)
        self.assertIn("showAllBirthdays ? birthdays : birthdays.slice(0, 8)", script)

    def test_finance_transactions_can_be_searched_and_filtered_by_type(self):
        script = (self.root / "static/v2/finance.js").read_text(encoding="utf-8")
        self.assertIn('id="finance-transaction-search"', self.template)
        self.assertIn('id="finance-transaction-type"', self.template)
        self.assertIn("financeTransactionsRows.filter", script)
        self.assertIn("rows.forEach((item)", script)


if __name__ == "__main__":
    unittest.main()
