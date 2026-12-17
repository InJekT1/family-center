import json
import re
import unicodedata
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def normalize(value):
    value = unicodedata.normalize("NFKC", str(value)).lower()
    value = value.replace("’", "'").replace("‘", "'").replace("`", "'")
    value = re.sub(r"[‐‑‒–—]", "-", value)
    value = re.sub(r"[^\w' -]+", " ", value, flags=re.UNICODE)
    return re.sub(r"\s+", " ", value).strip()


def lexical_id(word, translation):
    return normalize(word)


def extract_pairs(source):
    pattern = re.compile(r"""\[\s*(['"])([^'"]{2,60})\1\s*,\s*(['"])([^'"]{2,120})\3\s*,""")
    return [(match.group(2), match.group(4)) for match in pattern.finditer(source)]


class EnglishVocabularyCumulativeTests(unittest.TestCase):
    def setUp(self):
        self.course = (ROOT / "static" / "english_course.js").read_text(encoding="utf-8")
        self.expansion_source = (ROOT / "static" / "english_a1_expansion.js").read_text(encoding="utf-8")
        self.units = (ROOT / "static" / "english_units.js").read_text(encoding="utf-8")
        match = re.search(r"FamilyEnglishA1Expansion=(\[.*\]);", self.expansion_source, re.S)
        self.assertIsNotNone(match)
        self.expansion = json.loads(match.group(1))

    def test_a1_contains_540_unique_lexical_units_not_duplicate_rows(self):
        base_section = self.course.split("const words = [", 1)[1].split("\n  ];", 1)[0]
        base = extract_pairs(base_section)
        added = [(item[0], item[1]) for item in self.expansion]
        combined = base + added
        ids = [lexical_id(word, translation) for word, translation in combined]
        self.assertEqual(len(base), 369)
        self.assertEqual(len(added), 171)
        self.assertEqual(len(combined), 540)
        self.assertEqual(len(set(ids)), 540)
        self.assertTrue(all(word.strip() and translation.strip() for word, translation in combined))

    def test_new_a1_units_do_not_duplicate_a2_to_c2_by_canonical_form(self):
        added = {lexical_id(item[0], item[1]) for item in self.expansion}
        sources = {
            "a2": (ROOT / "static" / "english_a2.js").read_text(encoding="utf-8"),
            "b1": (ROOT / "static" / "english_b1.js").read_text(encoding="utf-8"),
            "b2": (ROOT / "static" / "english_b2.js").read_text(encoding="utf-8"),
            "c1": (ROOT / "static" / "english_c1.js").read_text(encoding="utf-8"),
            "c2": (ROOT / "static" / "english_c2.js").read_text(encoding="utf-8"),
        }
        higher = set()
        for level, source in sources.items():
            start = "const vocab=[" if level == "a2" else "themes=["
            end = "function allA2Words" if level == "a2" else "function allVocab"
            section = source.split(start, 1)[1].split(end, 1)[0]
            higher.update(lexical_id(word, translation) for word, translation in extract_pairs(section))
        self.assertFalse(added.intersection(higher))

    def test_every_added_a1_unit_has_an_english_example_and_russian_translation(self):
        for word, translation, hint, category in self.expansion:
            self.assertTrue(hint.strip())
            self.assertTrue(category.strip())
            self.assertRegex(
                self.units,
                re.escape('"' + word + '":["') + r'[^"]+","[^"]+"\]',
                msg=f"Missing bilingual example for {word}",
            )

    def test_a1_counters_and_exam_use_the_live_expanded_dictionary(self):
        tab = (ROOT / "templates" / "tab_english.html").read_text(encoding="utf-8")
        exams = (ROOT / "static" / "english_exams.js").read_text(encoding="utf-8")
        self.assertIn("540 слов и выражений", tab)
        self.assertIn("Выучено: 0 / 540", tab)
        self.assertIn("function a1VocabularyQuestions()", exams)
        self.assertIn("window.FamilyEnglishVocabulary?.words||[]", exams)
        self.assertIn("a1VocabularyQuestions()", exams)

    def test_all_levels_report_unique_headwords_and_cumulative_totals(self):
        course = (ROOT / "static" / "english_course.js").read_text(encoding="utf-8")
        expansion_source = (ROOT / "static" / "english_a1_expansion.js").read_text(encoding="utf-8")
        base_section = course.split("const words = [", 1)[1].split("\\n  ];", 1)[0]
        base = [match.group(1) for match in re.finditer(r'\\["([^"]+)","([^"]+)","([^"]+)","([^"]+)"\\]', base_section)]
        expansion = json.loads(re.search(r"FamilyEnglishA1Expansion=(\\[.*\\]);", expansion_source, re.S).group(1))
        levels = {"a1": base + [item[0] for item in expansion]}
        for level in ("a2", "b1", "b2", "c1", "c2"):
            source = (ROOT / "static" / ("english_"+level+".js")).read_text(encoding="utf-8")
            start = "const vocab=[" if level == "a2" else "themes=["
            end = "function allA2Words" if level == "a2" else "function allVocab"
            levels[level] = [word for word, _ in extract_pairs(source.split(start, 1)[1].split(end, 1)[0])]
        expected = {
            "a1": (540, 540, 540),
            "a2": (468, 447, 926),
            "b1": (595, 594, 1465),
            "b2": (404, 404, 1851),
            "c1": (398, 388, 2146),
            "c2": (392, 392, 2499),
        }
        seen = set()
        for level in ("a1", "a2", "b1", "b2", "c1", "c2"):
            unique = set(normalize(word) for word in levels[level])
            seen.update(unique)
            rows, within, cumulative = expected[level]
            self.assertEqual(len(levels[level]), rows, level)
            self.assertEqual(len(unique), within, level)
            self.assertEqual(len(seen), cumulative, level)


class EnglishUnifiedSRSSourceTests(unittest.TestCase):
    def test_shared_srs_is_loaded_before_every_level(self):
        index = (ROOT / "templates" / "index.html").read_text(encoding="utf-8")
        registry = index.index("english_vocabulary_registry.js")
        srs = index.index("english_srs.js")
        course = index.index("english_course.js")
        units = index.index("english_units.js")
        a2 = index.index("english_a2.js")
        self.assertLess(registry, srs)
        self.assertLess(srs, course)
        self.assertLess(course, units)
        self.assertLess(units, a2)

    def test_srs_sync_key_is_allowlisted_on_client_and_server(self):
        client = (ROOT / "static" / "english_sync.js").read_text(encoding="utf-8")
        server = (ROOT / "app" / "main.py").read_text(encoding="utf-8")
        self.assertIn("familyCenterEnglishSRS_v1", client)
        self.assertIn('"familyCenterEnglishSRS_v1"', server)

