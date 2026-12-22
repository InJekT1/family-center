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

    def test_english_lesson_is_registered_in_dashboard(self):
        self.assertIn('id="english-card" data-section="development"', self.template)
        self.assertIn('/assets/v2/english.js', self.template)
        self.assertIn('id="english-course"', self.template)

    def test_alphabet_contains_26_distinct_letters(self):
        letters = re.findall(r'\["([A-Z])","[^"]+","[^"]+","[^"]+"\]', self.script)
        self.assertEqual(len(letters), 26)
        self.assertEqual(set(letters), set("ABCDEFGHIJKLMNOPQRSTUVWXYZ"))

    def test_lesson_has_russian_hints_and_audio_support(self):
        self.assertIn('data-letter-hint', self.template)
        self.assertIn('data-letter-translation', self.template)
        self.assertIn('SpeechSynthesisUtterance', self.script)
        self.assertIn('utterance.lang = "en-US"', self.script)

    def test_progress_is_validated_and_saved_locally(self):
        self.assertIn('fc-v2-english-alphabet', self.script)
        self.assertIn('Array.isArray(saved)', self.script)
        self.assertIn('localStorage.setItem(progressKey', self.script)

    def test_self_check_has_three_answer_choices_and_feedback(self):
        self.assertIn('data-english-quiz-area', self.template)
        self.assertIn('data-english-quiz', self.template)
        self.assertIn('setAttribute("role", "status")', self.script)
        self.assertIn('choices.append(button)', self.script)

    def test_mobile_and_reduced_motion_styles_exist(self):
        self.assertIn('.fc-english-card', self.styles)
        self.assertIn('@media(prefers-reduced-motion:reduce)', self.styles)


if __name__ == "__main__":
    unittest.main()
