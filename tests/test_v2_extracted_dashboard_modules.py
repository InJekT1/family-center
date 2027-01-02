from pathlib import Path
import unittest


class V2ExtractedDashboardModuleTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(__file__).resolve().parents[1]
        self.template = (self.root / "templates/v2/today.html").read_text(encoding="utf-8")
        self.orchestrator = (self.root / "static/v2/today.js").read_text(encoding="utf-8")
        self.quick_entry = (self.root / "static/v2/quick_entry.js").read_text(encoding="utf-8")
        self.family_summaries = (self.root / "static/v2/family_hub_summaries.js").read_text(encoding="utf-8")
        self.wallet_actions = (self.root / "static/v2/today_wallet_actions.js").read_text(encoding="utf-8")
        self.navigation = (self.root / "static/v2/section_navigation.js").read_text(encoding="utf-8")
        self.dashboard_renderer = (self.root / "static/v2/dashboard_renderer.js").read_text(encoding="utf-8")
        self.lifecycle = (self.root / "static/v2/today_lifecycle.js").read_text(encoding="utf-8")

    def test_quick_entry_module_loads_before_orchestrator_and_receives_lazy_dependencies(self):
        quick_script = self.template.index('src="/assets/v2/quick_entry.js')
        orchestrator_script = self.template.index('src="/assets/v2/today.js')
        self.assertLess(quick_script, orchestrator_script)
        self.assertIn("window.FCV2.initQuickEntry", self.quick_entry)
        for dependency in ("apiRequest", "getSnapshot", "getTodayDate", "refresh", "getWorkspaceOwnerId"):
            self.assertIn(dependency, self.quick_entry)
        self.assertIn('"/api/v2/tasks"', self.quick_entry)
        self.assertIn('"/api/v2/shopping/items"', self.quick_entry)
        self.assertIn("SpeechRecognition", self.quick_entry)
        self.assertIn("fc-todo-preview-time", self.quick_entry)

    def test_quick_entry_is_initialized_after_dashboard_callbacks_are_defined(self):
        dashboard_initializer = self.orchestrator.index("dashboardController =")
        initializer = self.orchestrator.index("initQuickEntry")
        lifecycle_initializer = self.orchestrator.index("initTodayLifecycle")
        self.assertLess(dashboard_initializer, initializer)
        self.assertLess(initializer, lifecycle_initializer)
        self.assertIn("getSnapshot: getDashboardSnapshot", self.orchestrator)
        self.assertIn("refresh: () => showDashboard()", self.orchestrator)
        self.assertNotIn('const quickTodoInput=document.getElementById("today-quick-text")', self.orchestrator)

    def test_today_wallet_actions_are_loaded_before_orchestrator_and_keep_finance_flows(self):
        wallet_script = self.template.index('src="/assets/v2/today_wallet_actions.js')
        quick_script = self.template.index('src="/assets/v2/quick_entry.js')
        orchestrator_script = self.template.index('src="/assets/v2/today.js')
        self.assertLess(wallet_script, quick_script)
        self.assertLess(quick_script, orchestrator_script)
        self.assertIn("window.FCV2.initTodayWalletActions", self.wallet_actions)
        self.assertIn("window.FCV2.openTodayWalletAction = openTodayWalletAction", self.wallet_actions)
        for endpoint in ("/api/v2/finance/transactions", "/api/v2/vehicles/", "/api/v2/finance/accounts/"):
            self.assertIn(endpoint, self.wallet_actions)
        self.assertIn("setTodayBudgetMode", self.wallet_actions)
        self.assertIn("add_to_budget:true", self.wallet_actions)
        self.assertIn("window.FCV2.openTodayWalletAction(action.dataset.walletAction)", self.navigation)
    def test_family_hub_summaries_are_isolated_and_keep_observer_refresh(self):
        summary_script = self.template.index('src="/assets/v2/family_hub_summaries.js')
        family_script = self.template.index('src="/assets/v2/family_workspaces.js')
        orchestrator_script = self.template.index('src="/assets/v2/today.js')
        self.assertLess(summary_script, family_script)
        self.assertLess(family_script, orchestrator_script)
        self.assertIn("window.FCV2.initFamilyHubSummaries", self.family_summaries)
        self.assertIn("window.FCV2.updateFamilyHubSummaries", self.family_summaries)
        self.assertIn("window.FCV2.observeFamilyHubSummarySources", self.family_summaries)
        self.assertIn("new MutationObserver", self.family_summaries)
        self.assertIn('["vehicle-summary","home-reminders","medication-course-list"]', self.family_summaries)
        self.assertIn("window.FCV2.updateFamilyHubSummaries(snapshot)", self.dashboard_renderer)
        self.assertIn("window.FCV2.observeFamilyHubSummarySources()", self.dashboard_renderer)


if __name__ == "__main__":
    unittest.main()
