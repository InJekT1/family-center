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
        self.assertIn("const questions = [", self.script)
        self.assertEqual(self.script.count('["A1",'), 4)
        self.assertEqual(self.script.count('["A2",'), 4)
        self.assertEqual(self.script.count('["B1",'), 4)
        self.assertEqual(self.script.count('["B2",'), 4)
        self.assertEqual(self.script.count('["C1",'), 4)
        self.assertEqual(self.script.count('["C2",'), 4)

    def test_zero_path_starts_with_full_alphabet(self):
        letters = re.findall(r'\["([A-Z])","[^"]+","[^"]+","[^"]+"\]', self.script)
        self.assertEqual(len(letters), 26)
        self.assertEqual(set(letters), set("ABCDEFGHIJKLMNOPQRSTUVWXYZ"))
        self.assertIn('state.mode==="zero"?alphabet.concat(list):list', self.script)

    def test_speech_words_games_and_progress_are_present(self):
        self.assertIn("SpeechSynthesisUtterance", self.script)
        self.assertIn("english-game-answers", self.template)
        self.assertIn("english-word-favorite", self.template)
        self.assertIn("fc-v2-english-progress-v2", self.script)
        self.assertIn("state.answered", self.script)
        self.assertIn("state.known", self.script)

    def test_mobile_styles_and_reduced_motion_are_present(self):
        self.assertIn(".fc-english-tabs", self.styles)
        self.assertIn("@media(max-width:520px)", self.styles)
        self.assertIn("@media(prefers-reduced-motion:reduce)", self.styles)


if __name__ == "__main__":
    unittest.main()
