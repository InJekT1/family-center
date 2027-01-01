from pathlib import Path
import unittest

from tests.v2_asset_helpers import read_v2_template


class V2EnglishSyncAssetTests(unittest.TestCase):
    def test_server_sync_is_loaded_and_profile_scoped(self):
        root = Path(__file__).resolve().parents[1]
        html = read_v2_template(root)
        sync = (root / "static" / "v2" / "english_sync.js").read_text(encoding="utf-8")
        module = (root / "app" / "v2" / "modules" / "english_progress" / "module.py").read_text(encoding="utf-8")
        self.assertIn("english_sync.js", html)
        self.assertIn("english-sync-status", html)
        self.assertLess(html.index("english-sync-status"), html.index('data-english-view="learn"'))
        self.assertIn('"fc-v2-english-progress-v3:" + id', sync)
        self.assertIn("fc-v2-english-assessments:", sync)
        self.assertIn("fc-v2-english-practice-v1:", sync)
        self.assertIn("fc-v2-english-practice-skills:", sync)
        self.assertIn("/api/v2/english/progress", module)
        self.assertIn("require_csrf", module)
        self.assertIn("user.id", module)
        self.assertIn("250000", module)
        self.assertIn("if (pending) { dirty = true; return; }", sync)
        self.assertIn("if (dirty) {", sync)
        self.assertIn('window.addEventListener("online", schedulePush)', sync)
        self.assertIn("if (ready || starting) return;", sync)
        self.assertIn("retryTimer = setTimeout(start, 1500);", sync)
        self.assertIn('window.addEventListener("online", start)', sync)

    def test_completed_study_dates_merge_as_valid_sorted_unique_history(self):
        root = Path(__file__).resolve().parents[1]
        sync = (root / "static" / "v2" / "english_sync.js").read_text(encoding="utf-8")
        course = (root / "static" / "v2" / "english.js").read_text(encoding="utf-8")
        self.assertIn('if (path === "completedDates") return normalizeCompletedDates([...left, ...right]);', sync)
        self.assertIn('daily.completedDates = normalizeCompletedDates(daily.completedDates);', sync)
        self.assertIn("return [...valid].sort().slice(-365);", sync)
        self.assertIn("completedDates: normalizeCompletedDates(savedDaily.completedDates)", course)
        self.assertIn("state.daily.completedDates = normalizeCompletedDates([...state.daily.completedDates, state.daily.date]);", course)
        self.assertIn("parsed.toISOString().slice(0, 10) === day", course)
        self.assertIn("return [...valid].sort().slice(-365);", course)


if __name__ == "__main__":
    unittest.main()
