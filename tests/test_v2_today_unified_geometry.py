from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]


class V2TodayUnifiedGeometryTests(unittest.TestCase):
    def test_budget_tile_opens_quick_operation_and_header_has_no_action_button(self):
        html = (ROOT / "templates/v2/partials/section_today.html").read_text(encoding="utf-8")
        dialogs = (ROOT / "templates/v2/partials/today_action_dialogs.html").read_text(encoding="utf-8")
        wallet = (ROOT / "static/v2/today_wallet_actions.js").read_text(encoding="utf-8")
        self.assertIn('class="fc-wallet-card fc-wallet-mini fc-wallet-budget-tile" data-wallet-action="budget"', html)
        self.assertNotIn('data-wallet-action="budget">⇄ Операция', html)
        self.assertIn('button.dataset.walletActionReady="true"', wallet)
        self.assertIn('>Пополнить бюджет</button>', dialogs)
        self.assertIn('>Списать расход</button>', dialogs)
        self.assertIn('>Перевести в фонд</button>', dialogs)

    def test_today_header_and_all_disclosures_share_compact_geometry(self):
        template = (ROOT / "templates/v2/today.html").read_text(encoding="utf-8")
        css = (ROOT / "static/v2/css/today.css").read_text(encoding="utf-8") + (ROOT / "static/v2/css/today_overrides.css").read_text(encoding="utf-8")
        self.assertIn('id="today-title"', template)
        self.assertIn('id="today-date-line"', template)
        self.assertIn('id="today-weather-strip"', template)
        for card in ("today-priority-details", "today-budget-details", "today-todos-details", "today-shopping-details"):
            self.assertIn(f"#{card}>summary", css)
        self.assertIn("grid-template-columns:repeat(4,minmax(0,1fr))", css)
        self.assertIn("white-space:nowrap", css)

    def test_overdue_tasks_use_one_bulk_reschedule_panel(self):
        renderer = (ROOT / "static/v2/task_renderer.js").read_text(encoding="utf-8")
        css = (ROOT / "static/v2/css/today_overrides.css").read_text(encoding="utf-8")
        self.assertIn('openBulk.textContent="📅 Перенести"', renderer)
        self.assertIn('input.checked=true', renderer)
        self.assertIn('selectAll.textContent="Выбрать все"', renderer)
        self.assertIn('date.type="date"', renderer)
        self.assertIn('time.type="time"', renderer)
        self.assertIn('JSON.stringify({due_at:due})', renderer)
        self.assertNotIn('reschedule.textContent="📅"', renderer)
        self.assertIn('width: auto !important;', css)
        self.assertIn('flex: 1 1 auto !important;', css)
        self.assertIn('.fc-todo-bulk-reschedule', css)



    def test_compact_weather_full_greeting_and_product_label(self):
        weather = (ROOT / "static/v2/weather.js").read_text(encoding="utf-8")
        css = (ROOT / "static/v2/css/today.css").read_text(encoding="utf-8")
        self.assertIn('fmt(min)+"° / "+fmt(max)+"°"', weather)
        self.assertNotIn('fmt(max)+"° · "+place', weather)
        self.assertIn('#today-weather-strip {', css)
        self.assertIn('font-size: 19px;', css)
        self.assertIn('overflow: visible !important;', css)
        self.assertIn('font-size: 9.5px !important;', css)

    def test_overdue_rows_have_no_individual_calendar_controls(self):
        renderer = (ROOT / "static/v2/task_renderer.js").read_text(encoding="utf-8")
        self.assertNotIn('fc-todo-reschedule-menu', renderer)
        self.assertNotIn('data-reschedule-menu', renderer)
        self.assertIn('row.querySelector(".fc-todo-time-badge")?.addEventListener("click",openDateEditor)', renderer)


    def test_pull_to_refresh_is_top_only_and_ignores_modal_and_english(self):
        lifecycle = (ROOT / "static/v2/today_lifecycle.js").read_text(encoding="utf-8")
        css = (ROOT / "static/v2/css/today.css").read_text(encoding="utf-8")
        self.assertIn('const threshold = 72;', lifecycle)
        self.assertIn('window.scrollY <= 0', lifecycle)
        self.assertIn('dialog[open]', lifecycle)
        self.assertIn('.fc-english-app:not([hidden])', lifecycle)
        self.assertIn('await refresh();', lifecycle)
        self.assertIn('.fc-pull-refresh.is-visible', css)

if __name__ == "__main__":
    unittest.main()
