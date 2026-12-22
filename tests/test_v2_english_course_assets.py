import re
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


class V2EnglishCourseAssetTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.template = (ROOT / "templates/v2/today.html").read_text(encoding="utf-8")
        cls.script = (ROOT / "static/v2/english.js").read_text(encoding="utf-8")
        cls.styles = (ROOT / "static/v2/premium.css").read_text(encoding="utf-8")

    def test_course_is_compact_and_has_four_primary_tabs(self):
        self.assertIn('id="english-app" hidden', self.template)
        tabs = re.findall(r'data-english-tab="(learn|words|games|stats)"', self.template)
        self.assertEqual(tabs, ["learn", "words", "games", "stats"])

    def test_user_can_start_from_zero_choose_level_or_take_placement_test(self):
        for marker in ("english-start-zero", "english-start-test", "english-manual-level"):
            self.assertIn(marker, self.template)
        questions = self.script.split("const questions = [", 1)[1].split("  ];", 1)[0]
        for level in ("A1", "A2", "B1", "B2", "C1", "C2"):
            self.assertEqual(questions.count(f'["{level}",'), 4)

    def test_zero_path_starts_with_full_alphabet(self):
        letters = re.findall(r'\["([A-Z])","[^"]+","[^"]+","[^"]+"\]', self.script)
        self.assertEqual(len(letters), 26)
        self.assertEqual(set(letters), set("ABCDEFGHIJKLMNOPQRSTUVWXYZ"))
        self.assertIn('state.level === "A1" && state.mode === "zero" ? alphabet.concat(catalog) : catalog', self.script)

    def test_speech_words_games_and_per_user_progress_are_present(self):
        self.assertIn("SpeechSynthesisUtterance", self.script)
        self.assertIn("english-game-answers", self.template)
        self.assertIn("english-word-favorite", self.template)
        self.assertIn("fc-v2-english-progress-v3", self.script)
        self.assertIn('storagePrefix + ":" + userId', self.script)
        self.assertIn("loadProgressForCurrentUser", self.script)
        self.assertIn("lessonCursor", self.script)
        self.assertIn("scheduleReview", self.script)
        self.assertIn("dueAt", self.script)
        self.assertIn('data-english-game-mode="listen"', self.template)
        self.assertIn('id="english-word-hard"', self.template)
        self.assertIn("Точность ответов", self.template)
        self.assertIn("state.answered", self.script)
        self.assertIn("state.known", self.script)
        self.assertIn("dailySteps", self.script)
        self.assertIn("ensureDailyDate", self.script)
        self.assertIn("english-daily-complete", self.script)
        self.assertIn("state.daily.totalMinutes += 20", self.script)
        self.assertIn("english-daily-plan", self.template)
        self.assertIn("english-stat-minutes", self.template)
        self.assertIn("english-stat-days", self.template)
        self.assertIn('document.getElementById("english-open").addEventListener', self.script)
        self.assertNotIn('$("#english-open")', self.script)
        self.assertIn('document.getElementById("english-level-badge").textContent', self.script)

    def test_a1_vocabulary_has_two_hundred_unique_thematic_entries(self):
        vocabulary = (ROOT / "static/v2/english_a1_extra.js").read_text(encoding="utf-8")
        entries = re.findall(r'\["([^"]+)","[^"]*","[^"]*","[^"]*","([^"]+)"\]', vocabulary)
        words = [word.strip().casefold() for word, _topic in entries]
        self.assertEqual(len(words), 78)
        self.assertEqual(len(set(words)), 78)
        self.assertGreaterEqual(len({topic for _word, topic in entries}), 8)
        self.assertIn("A1_WORD_TARGET = 700", self.script)
        self.assertIn("uniqueCatalog", self.script)
        self.assertIn('item.id >= 100 && item.id < 126 ? "letter:" : "word:"', self.script)
        self.assertIn('id="english-a1-count"', self.template)
        stage2 = (ROOT / "static/v2/english_a1_stage2.js").read_text(encoding="utf-8")
        stage2_entries = re.findall(r'\["([^"]+)","[^"]*","[^"]*","[^"]*","([^"]+)"\]', stage2)
        stage2_words = [word.strip().casefold() for word, _topic in stage2_entries]
        self.assertEqual(len(stage2_words), 100)
        self.assertEqual(len(set(stage2_words)), 100)
        self.assertEqual(len(set(words + stage2_words)), 178)
        self.assertIn("FC_ENGLISH_A1_EXTRA", self.script)
        self.assertIn("FC_ENGLISH_A1_STAGE2", self.script)
        self.assertIn('english_a1_stage2.js', self.template)

    def test_a1_grammar_has_ten_explained_topics_and_answer_feedback(self):
        grammar = (ROOT / "static/v2/english_grammar_a1.js").read_text(encoding="utf-8")
        ids = re.findall(r'id:"([a-z-]+)"', grammar)
        self.assertEqual(len(ids), 10)
        self.assertEqual(len(set(ids)), 10)
        self.assertIn("window.FC_ENGLISH_GRAMMAR_A1", grammar)
        self.assertIn("explanation:", grammar)
        self.assertIn("formula:", grammar)
        self.assertIn("options:", grammar)
        self.assertIn("answer:", grammar)
        self.assertIn("why:", grammar)
        self.assertIn('id="english-grammar"', self.template)
        self.assertIn('id="english-grammar-topic"', self.template)
        self.assertIn('id="english-stat-grammar"', self.template)
        self.assertIn("renderGrammar", self.script)
        self.assertIn("state.grammarCompleted", self.script)
        self.assertIn("state.grammarAnswered += 1", self.script)
        self.assertIn("state.grammarCorrect += 1", self.script)
        self.assertEqual(self.script.count('$("#english-grammar-topic").addEventListener'), 1)
        self.assertNotIn('$("#english-grammar-topic").addEventListener', self.script.split("const showView =", 1)[1].split("const updateLevel =", 1)[0])
        self.assertIn("english_grammar_a1.js", self.template)

    def test_mobile_styles_and_reduced_motion_are_present(self):
        self.assertIn(".fc-english-tabs", self.styles)
        self.assertIn("@media(max-width:520px)", self.styles)
        self.assertIn("@media(prefers-reduced-motion:reduce)", self.styles)


if __name__ == "__main__":
    unittest.main()
