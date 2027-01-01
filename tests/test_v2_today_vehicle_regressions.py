from pathlib import Path
import unittest

from tests.v2_asset_helpers import read_v2_template, read_v2_styles


ROOT = Path(__file__).resolve().parents[1]


class V2TodayVehicleRegressionTests(unittest.TestCase):
    def test_essential_today_layout_keeps_priority_and_fund_cards_visible(self):
        template = read_v2_template(ROOT)
        customizer = (ROOT / "static/v2/dashboard_customizer.js").read_text(encoding="utf-8")

        self.assertIn('id="today-priority-details"', template)
        self.assertIn('id="today-budget-details"', template)
        self.assertIn('id="today-todos-details"', template)
        self.assertIn(
            'new Set(["today-priority-details", "today-budget-details", "today-quick-add", "today-todos-details", "finance-card", "shopping-card"])',
            customizer,
        )
        self.assertIn('id !== "today-budget-details"', customizer)

    def test_vehicle_empty_state_initializes_tabs_and_funds_before_return(self):
        script = (ROOT / "static/v2/vehicle.js").read_text(encoding="utf-8")
        render_start = script.index("function renderVehicle(data)")
        empty_state = script.index("    if(!v){", render_start)
        tabs = script.index("// Keep the tab selection while refreshing balances or journal rows.", render_start)
        funds = script.index("// Fuel and maintenance funds are real finance accounts", render_start)

        self.assertLess(tabs, empty_state)
        self.assertLess(funds, empty_state)
        self.assertIn('activateTab("monthly")', script[empty_state:empty_state + 1800])

    def test_vehicle_refresh_callback_is_called_as_a_promise_not_as_a_factory(self):
        script = (ROOT / "static/v2/vehicle.js").read_text(encoding="utf-8")
        self.assertNotIn("loadAll()()", script)
        self.assertGreaterEqual(script.count("await loadAll()"), 6)

    def test_family_hub_keeps_vehicle_tile_when_an_optional_card_is_missing(self):
        script = (ROOT / "static/v2/family_workspaces.js").read_text(encoding="utf-8")
        self.assertIn("if(!sourceIds.some(id=>cards[id]))return;", script)
        self.assertIn(".filter(spec=>spec.ids.length)", script)
        self.assertIn('{key:"vehicle",title:"Автомобиль"', script)

    def test_today_wallet_shortcuts_and_disclosure_state_are_wired(self):
        template = read_v2_template(ROOT)
        today = (ROOT / "static/v2/today.js").read_text(encoding="utf-8")
        wallet = (ROOT / "static/v2/today_wallet_actions.js").read_text(encoding="utf-8")
        for action in ("products", "home", "fuel"):
            self.assertIn(f'data-wallet-action="{action}"', template)
        self.assertIn("window.FCV2.openTodayWalletAction = openTodayWalletAction", wallet)
        for card_id in ("today-priority-details", "today-budget-details", "today-todos-details", "today-shopping-details"):
            self.assertIn(card_id, today)

    def test_today_section_visibility_and_core_script_order_are_consistent(self):
        template = (ROOT / "templates/v2/today.html").read_text(encoding="utf-8")
        premium = read_v2_styles(ROOT)
        for asset in ("extended.js", "finance.js", "priorities.js", "today.js"):
            self.assertIn(f"/assets/v2/{asset}?v={{{{ asset_version }}}}", template)
        self.assertLess(template.index("priorities.js"), template.index("today.js"))
        self.assertLess(template.index("finance.js"), template.index("today.js"))
        self.assertLess(template.index("extended.js"), template.index("today.js"))
        self.assertIn('html[data-fc-section="today"] .fc-grid > [data-section]:not([data-section="today"])', premium)
        self.assertIn(".fc-card[hidden] { display: none !important; }", premium)

    def test_service_worker_uses_cache_first_with_background_revalidation(self):
        worker = (ROOT / "static/sw.js").read_text(encoding="utf-8")
        self.assertIn("const cached = await cache.match(request", worker)
        self.assertIn("const updatePromise = cachePromise.then(cache => fetch(request, { cache: " + '"no-store"' + " })", worker)
        self.assertIn("event.waitUntil(updatePromise.then(() => undefined).catch(() => undefined))", worker)
        self.assertIn("await cache.put(request, response.clone())", worker)
        self.assertIn('if (url.pathname.startsWith("/api/"))', worker)
        self.assertIn('event.respondWith(fetch(request, { cache: "no-store" }))', worker)

    def test_v2_assets_are_fingerprinted_and_revalidated(self):
        template = (ROOT / "templates/v2/today.html").read_text(encoding="utf-8")
        app = (ROOT / "app/v2/main.py").read_text(encoding="utf-8")

        self.assertIn("?v={{ asset_version }}", template)
        self.assertIn("def _static_asset_version()", app)
        self.assertIn('request.url.path.startswith("/assets/v2/")', app)
        self.assertIn('response.headers["Cache-Control"] = "no-cache, must-revalidate"', app)
        self.assertIn('"asset_version": application.state.asset_version', app)


if __name__ == "__main__":
    unittest.main()
