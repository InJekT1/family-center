from pathlib import Path
import re
import unittest

from tests.v2_asset_helpers import read_v2_template


ROOT = Path(__file__).resolve().parents[1]


class EnglishStudyPlanTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.template = read_v2_template(ROOT)
        cls.loader = (ROOT / "static/v2/english_loader.js").read_text(encoding="utf-8")
        cls.planner = (ROOT / "static/v2/english_study_plan.js").read_text(encoding="utf-8")
        cls.a2 = (ROOT / "static/v2/english_content_a2.js").read_text(encoding="utf-8")
        cls.levels = {
            level: (ROOT / f"static/v2/english_content_{level.lower()}.js").read_text(encoding="utf-8")
            for level in ("B1", "B2", "C1", "C2")
        }

    def test_planner_is_loaded_after_all_progress_providers(self):
        for path in ("/assets/v2/english.js", "/assets/v2/english_assessment.js", "/assets/v2/english_study_plan.js"):
            self.assertIn(path, self.loader)
        self.assertLess(self.loader.index("/assets/v2/english.js"), self.loader.index("/assets/v2/english_assessment.js"))
        self.assertLess(self.loader.index("/assets/v2/english_assessment.js"), self.loader.index("/assets/v2/english_study_plan.js"))

    def test_recommendations_cover_due_words_and_both_error_queues(self):
        for marker in ("fc-v2-english-progress-v3:", "fc-v2-english-assessments:", "fc-v2-english-practice-skills:",
                       "examMistakes", "weakTopics", "wordMistakes", "due", "buildRecommendation"):
            self.assertIn(marker, self.planner)

    def test_plan_is_profile_scoped_and_handles_missing_profile(self):
        self.assertIn("/api/v2/auth/me", self.planner)
        self.assertIn('credentials: "same-origin"', self.planner)
        self.assertIn("Войди в профиль", self.planner)
        self.assertIn("requestToken", self.planner)
        self.assertIn("byMode", self.planner)
        self.assertIn("fc-v2-english-practice-v1:", self.planner)

    def test_recommendations_refresh_after_word_review_and_lesson_progress_changes(self):
        for marker in ("#english-lesson-known", "#english-word-again", "#english-word-hard",
                       "#english-word-known", "#english-word-easy", "#english-daily-complete",
                       "#english-set-level"):
            self.assertIn(marker, self.planner)

    def test_actions_open_existing_learning_modes(self):
        for marker in ("[data-english-tab=", 'clickTab("learn")', 'clickTab("words")',
                       "data-practice-mode", "data-lp-mode", "data-english-review-filter",
                       "english-assessment-retry", "Начать занятие"):
            self.assertIn(marker, self.planner)

    def test_a2_and_advanced_practice_materials_exist_for_recommended_skills(self):
        for marker in ("listeningPractice", "writingProjects", "extendedListeningDialogues"):
            self.assertIn(marker, self.a2)
        for source in self.levels.values():
            for marker in ('const readings', 'const listening', 'const speaking', 'const writing'):
                self.assertIn(marker, source)

    def test_a2_practice_tracks_attempts_per_skill_and_migrates_old_stats(self):
        practice = (ROOT / "static/v2/english_practice.js").read_text(encoding="utf-8")
        for marker in ("emptyModeStats", "stats.byMode[mode].attempts", "saved.byMode", "stats.byMode[mode].correct"):
            self.assertIn(marker, practice)

    def test_four_top_level_course_tabs_are_unchanged(self):
        self.assertEqual(len(re.findall(r'data-english-tab="(learn|words|games|stats)"', self.template)), 4)


if __name__ == "__main__":
    unittest.main()
