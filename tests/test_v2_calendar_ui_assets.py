import unittest
from pathlib import Path


class V2CalendarUiAssetTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(__file__).resolve().parents[1]

    def test_calendar_has_day_picker_and_previous_next_today_controls(self):
        template = (self.root / "templates/v2/today.html").read_text(encoding="utf-8")
        script = (self.root / "static/v2/today.js").read_text(encoding="utf-8")
        for control in ("calendar-date", "calendar-prev", "calendar-next", "calendar-today"):
            self.assertIn(f'id="{control}"', template)
            self.assertIn(f'getElementById("{control}")', script)
        self.assertIn("selectedCalendarDate", script)
        self.assertIn('showDashboard().catch', script)

    def test_agenda_fetch_uses_selected_local_day_and_keeps_date_after_refresh(self):
        script = (self.root / "static/v2/today.js").read_text(encoding="utf-8")
        self.assertIn('new Date(selectedCalendarDate + "T00:00:00")', script)
        self.assertIn('new Date(selectedCalendarDate + "T23:59:59")', script)
        self.assertIn("calendarDateInput.value = selectedCalendarDate", script)
        self.assertNotIn("agendaEnd.setDate(agendaEnd.getDate() + 30)", script)

    def test_dated_menu_shopping_form_calls_bulk_add_api(self):
        template = (self.root / "templates/v2/today.html").read_text(encoding="utf-8")
        script = (self.root / "static/v2/today.js").read_text(encoding="utf-8")
        self.assertIn('id="dated-menu-shopping-form"', template)
        self.assertIn('name="from_date" type="date"', template)
        self.assertIn('name="to_date" type="date"', template)
        self.assertIn('getElementById("dated-menu-shopping-form")', script)
        self.assertIn('"/api/v2/meals/dated/add-to-shopping"', script)
        self.assertIn("result.created_count", script)
        self.assertIn("result.skipped_count", script)

    def test_agenda_renders_all_items_for_selected_day(self):
        script = (self.root / "static/v2/calendar.js").read_text(encoding="utf-8")
        self.assertIn("items.forEach((item) => {", script)
        self.assertNotIn("items.slice(0, 8)", script)


if __name__ == "__main__":
    unittest.main()
