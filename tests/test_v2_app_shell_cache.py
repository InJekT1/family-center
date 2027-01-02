import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


class V2AppShellCacheTests(unittest.TestCase):
    def read(self, relative_path):
        return (ROOT / relative_path).read_text(encoding="utf-8")

    def test_service_worker_uses_versioned_cache_first_app_shell(self):
        source = self.read("static/sw.js")
        self.assertIn("family-center-v2-app-shell-v4", source)
        self.assertIn('const APP_SHELL = ["/"]', source)
        self.assertIn("cache.match(request", source)
        self.assertIn("event.waitUntil(updatePromise", source)

    def test_service_worker_never_caches_authenticated_api_responses(self):
        source = self.read("static/sw.js")
        api_branch = source.split('if (url.pathname.startsWith("/api/")) {', 1)[1].split("const isNavigation", 1)[0]
        self.assertIn('fetch(request, { cache: "no-store" })', api_branch)
        self.assertNotIn("cache.put", api_branch)

    def test_cached_snapshot_is_rendered_before_session_revalidation(self):
        source = self.read("static/v2/session_bootstrap.js")
        cache_read = source.index('getItem(cacheKey)')
        cached_render = source.index("renderDashboard(cached.snapshot)")
        csrf_check = source.index("await getCsrf()")
        self.assertLess(cache_read, cached_render)
        self.assertLess(cached_render, csrf_check)
        self.assertIn("fc-v2-cached-snapshot", source)
        self.assertIn("selectedWorkspaceOwnerId", source)

    def test_background_refresh_persists_snapshot_and_preserves_ui_state(self):
        source = self.read("static/v2/dashboard_controller.js")
        self.assertIn('setItem("fc-v2-cached-snapshot"', source)
        self.assertIn("options.background ? window.scrollY", source)
        self.assertIn('querySelectorAll("#dashboard-content details[id]")', source)
        self.assertIn('classList.add("fc-refreshing")', source)

    def test_logout_clears_cached_private_snapshot(self):
        source = self.read("static/v2/auth_session_actions.js")
        self.assertIn('removeItem("fc-v2-cached-snapshot")', source)


if __name__ == "__main__":
    unittest.main()
