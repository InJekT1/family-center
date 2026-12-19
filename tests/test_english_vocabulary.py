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
    pattern = re.compile(r"""\[\s*(['"])(.{1,60}?)\1\s*,\s*(['"])(.{1,120}?)\3\s*,""")
    return [(match.group(2), match.group(4)) for match in pattern.finditer(source)]


class EnglishVocabularyCumulativeTests(unittest.TestCase):
    def test_registry_identity_is_stable_across_translations_and_preserves_merged_senses(self):
        registry = (ROOT / "static" / "english_vocabulary_registry.js").read_text(encoding="utf-8")
        srs = (ROOT / "static" / "english_srs.js").read_text(encoding="utf-8")
        self.assertIn("const sense=normalize(senseId)", registry)
        self.assertIn("::sense:", registry)
        self.assertIn("encodeURIComponent(lemma)+(sense?", registry)
        self.assertIn("if(!current.translations.includes(translation))current.translations.push(translation)", registry)
        self.assertIn("levelItems.set(level,registered)", registry)
        self.assertIn("return {...entry,...item,translations:entry.translations", registry)
        self.assertIn("function rekeyExisting()", srs)
        self.assertIn("previous.forEach(([oldId,record])=>{const id=idOf(record)||oldId;mergeRecord(id,{...record,id});})", srs)
        self.assertIn("old.attempts=Math.max", srs)
        self.assertIn("old.levels=[...new Set", srs)
        self.assertIn("senseId:word.senseId||''", srs)
        self.assertIn("old.senseId=word.senseId||old.senseId||''", srs)

    def setUp(self):
        self.course = (ROOT / "static" / "english_course.js").read_text(encoding="utf-8")
        self.expansion_source = (ROOT / "static" / "english_a1_expansion.js").read_text(encoding="utf-8")
        self.a2_expansion_source = (ROOT / "static" / "english_a2_expansion.js").read_text(encoding="utf-8")
        self.units = (ROOT / "static" / "english_units.js").read_text(encoding="utf-8")
        match = re.search(r"FamilyEnglishA1Expansion=(\[.*\]);", self.expansion_source, re.S)
        self.assertIsNotNone(match)
        self.expansion = json.loads(match.group(1))

    def test_a1_contains_700_unique_lexical_units_not_duplicate_rows(self):
        base_section = self.course.split("const words = [", 1)[1].split("\n  ];", 1)[0]
        base = extract_pairs(base_section)
        added = [(item[0], item[1]) for item in self.expansion]
        combined = base + added
        ids = [lexical_id(word, translation) for word, translation in combined]
        self.assertEqual(len(base), 369)
        self.assertEqual(len(added), 331)
        self.assertEqual(len(combined), 700)
        self.assertEqual(len(set(ids)), 700)
        self.assertTrue(all(word.strip() and translation.strip() for word, translation in combined))

    def test_cross_level_headword_reuse_is_deduplicated(self):
        added = {lexical_id(item[0], item[1]) for item in self.expansion}
        base_section = self.course.split("const words = [", 1)[1].split("\n  ];", 1)[0]
        base = {lexical_id(word, translation) for word, translation in extract_pairs(base_section)}
        higher = set()
        for level in ("a2", "b1", "b2", "c1", "c2"):
            source = (ROOT / "static" / ("english_"+level+".js")).read_text(encoding="utf-8")
            start = "const vocab=[" if level == "a2" else "themes=["
            end = "function allA2Words" if level == "a2" else "function allVocab"
            higher.update(lexical_id(word, translation) for word, translation in extract_pairs(source.split(start, 1)[1].split(end, 1)[0]))
        self.assertEqual(lexical_id("bank", "банк"), lexical_id("bank", "берег"),
                         "translations must not split one English headword into separate review identities")
        self.assertFalse(added.intersection(higher), "the 331 new A1 entries must not duplicate later levels")
        self.assertLess(len(base | higher), len(base) + len(higher),
                        "base-level cross-level repeats must be deduplicated in cumulative counts")

    def test_b1_expansion_has_402_unique_bilingual_contextual_units(self):
        source = (ROOT / "static" / "english_b1.js").read_text(encoding="utf-8")
        match = re.search(r"const extraVocab=(\[.*?\]);", source, re.S)
        self.assertIsNotNone(match)
        items = json.loads(match.group(1))
        self.assertEqual(len(items), 402)
        self.assertEqual(len({normalize(item[0]) for item in items}), 402)
        self.assertTrue(all(len(item) == 4 and all(str(value).strip() for value in item) for item in items[:230]))
        self.assertTrue(all(len(item) == 5 and all(str(value).strip() for value in item) for item in items[230:]))
        self.assertTrue(all(re.search(r"\b[A-Z][^.!?]*[.!?]", item[2]) for item in items), "each unit needs a contextual English sentence")
        self.assertTrue(all(item[4].strip() for item in items[230:]), "new B1 units need Russian example translations")
        b1_source = (ROOT / "static" / "english_b1.js").read_text(encoding="utf-8")
        self.assertIn("exampleRu:w[4]||''", b1_source)
        self.assertIn("w.exampleRu?'\\n'+w.exampleRu:''", b1_source)
        added_examples = [item[2] for item in items[230:]]
        self.assertEqual(len(set(added_examples)), 172, "new B1 units must not share one placeholder example")
        self.assertFalse(any("teacher explained the term" in example.lower() for example in added_examples))

    def test_b1_expansion_has_no_headword_collision_with_any_existing_level(self):
        source = (ROOT / "static" / "english_b1.js").read_text(encoding="utf-8")
        items = json.loads(re.search(r"const extraVocab=(\[.*?\]);", source, re.S).group(1))
        additions = {normalize(item[0]) for item in items[230:]}
        self.assertEqual(len(additions), 172)
        known = {normalize(item[0]) for item in items[:230]}
        for level in ("a1", "a2", "b1", "b2", "c1", "c2"):
            if level == "a1":
                course = (ROOT / "static" / "english_course.js").read_text(encoding="utf-8")
                base = extract_pairs(course.split("const words = [", 1)[1].split("\n  ];", 1)[0])
                expansion_source = (ROOT / "static" / "english_a1_expansion.js").read_text(encoding="utf-8")
                expansion = json.loads(re.search(r"FamilyEnglishA1Expansion=(\[.*\]);", expansion_source, re.S).group(1))
                known.update(normalize(word) for word, _ in base)
                known.update(normalize(item[0]) for item in expansion)
                continue
            level_source = (ROOT / "static" / ("english_"+level+".js")).read_text(encoding="utf-8")
            if level == "a2":
                known.update(normalize(word) for word, _ in extract_pairs(level_source.split("const vocab=[", 1)[1].split("function allA2Words", 1)[0]))
            else:
                themes = json.loads(re.search(r",themes=(\[.*?\]),readings=", level_source, re.S).group(1))
                known.update(normalize(word[0]) for theme in themes for word in theme[1])
            if level == "a2":
                expansion_source = (ROOT / "static" / "english_a2_expansion.js").read_text(encoding="utf-8")
                extra = json.loads(re.search(r"FamilyEnglishA2Expansion=(\[.*\]);", expansion_source, re.S).group(1))
                known.update(normalize(item[0]) for item in extra)
        self.assertFalse(additions.intersection(known))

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
        self.assertIn("700 слов и выражений", tab)
        self.assertIn("Выучено: 0 / 700", tab)
        self.assertIn("function a1VocabularyQuestions()", exams)
        self.assertIn("window.FamilyEnglishVocabulary?.words||[]", exams)
        self.assertIn("a1VocabularyQuestions()", exams)

    def test_all_levels_report_unique_headwords_and_cumulative_totals(self):
        course = (ROOT / "static" / "english_course.js").read_text(encoding="utf-8")
        expansion_source = (ROOT / "static" / "english_a1_expansion.js").read_text(encoding="utf-8")
        base_section = course.split("const words = [", 1)[1].split("\n  ];", 1)[0]
        base = [match.group(1) for match in re.finditer(r'\["([^"]+)","([^"]+)","([^"]+)","([^"]+)"\]', base_section)]
        expansion = json.loads(re.search(r"FamilyEnglishA1Expansion=(\[.*\]);", expansion_source, re.S).group(1))
        levels = {"a1": base + [item[0] for item in expansion]}
        for level in ("a2", "b1", "b2", "c1", "c2"):
            source = (ROOT / "static" / ("english_"+level+".js")).read_text(encoding="utf-8")
            start = "const vocab=[" if level == "a2" else "themes=["
            end = "function allA2Words" if level == "a2" else "function allVocab"
            if level == "a2":
                levels[level] = [word for word, _ in extract_pairs(source.split(start, 1)[1].split(end, 1)[0])]
                extra = json.loads(re.search(r"FamilyEnglishA2Expansion=(\[.*\]);", self.a2_expansion_source, re.S).group(1))
                levels[level].extend(item[0] for item in extra)
            else:
                themes = json.loads(re.search(r",themes=(\[.*?\]),readings=", source, re.S).group(1))
                levels[level] = [word[0] for theme in themes for word in theme[1]]
                if level in ("b1", "b2"):
                    extra_match = re.search(r"const extraVocab=(\[.*?\]);", source, re.S)
                    self.assertIsNotNone(extra_match)
                    levels[level].extend(item[0] for item in json.loads(extra_match.group(1)))
        expected = {
            "a1": (700, 700, 700),
            "a2": (581, 560, 1207),
            "b1": (852, 850, 2009),
            "b2": (800, 800, 2789),
            "c1": (352, 352, 3110),
            "c2": (300, 300, 3371),
        }
        seen = set()
        for level in ("a1", "a2", "b1", "b2", "c1", "c2"):
            unique = set(normalize(word) for word in levels[level])
            seen.update(unique)
            rows, within, cumulative = expected[level]
            self.assertEqual(len(levels[level]), rows, level)
            self.assertEqual(len(unique), within, level)
            self.assertEqual(len(seen), cumulative, level)





    def test_b2_expansion_has_380_unique_bilingual_contextual_items(self):
        source = (ROOT / "static" / "english_b2.js").read_text(encoding="utf-8")
        match = re.search(r"const extraVocab=(\[.*?\]);", source, re.S)
        self.assertIsNotNone(match)
        items = json.loads(match.group(1))
        self.assertEqual(len(items), 380)
        self.assertEqual(len({normalize(item[0]) for item in items}), 380)
        self.assertTrue(all(len(item) == 4 and all(str(value).strip() for value in item) for item in items))
        self.assertEqual(len({item[2] for item in items}), 380)
        self.assertTrue(all(len(item[2].split()) >= 8 for item in items))
        self.assertIn("concat(extraVocab.map((w,wi)=>({id:'v-extra-'+wi", source)
        self.assertIn("registerLevel('b2',allVocab())", source)

    def test_b2_expansion_russian_examples_match_each_new_headword(self):
        source = (ROOT / "static" / "english_b2.js").read_text(encoding="utf-8")
        items = json.loads(re.search(r"const extraVocab=(\[.*?\]);", source, re.S).group(1))
        additions = items[41:]
        self.assertEqual(len(additions), 339)
        self.assertEqual(len({item[2] for item in additions}), 339)
        for word, translation, example, example_ru in additions:
            self.assertGreaterEqual(len(example.split()), 8)
            self.assertGreaterEqual(len(example_ru.split()), 5)
            self.assertNotIn("the analyst used", example.lower())
            self.assertNotIn("использовал термин", example_ru.lower())
            self.assertNotIn(f"«{word}»", example_ru)

    def test_all_b2_vocabulary_examples_meet_minimum_context_quality(self):
        source = (ROOT / "static" / "english_b2.js").read_text(encoding="utf-8")
        items = re.findall(r'\["([^"]+)","([^"]+)","([^"]+)","([^"]+)"\]', source)
        self.assertEqual(len(items), 800)
        self.assertEqual(len({item[2] for item in items}), len(items))
        for word, translation, example, example_ru in items:
            self.assertGreaterEqual(len(example.split()), 6, word)
            self.assertGreaterEqual(len(example_ru.split()), 4, word)
    def test_b2_core_examples_do_not_reuse_the_generic_report_template(self):
        source = (ROOT / "static" / "english_b2.js").read_text(encoding="utf-8")
        self.assertNotIn("The report explains how", source)
        self.assertNotIn("can affect the final decision", source)
        self.assertNotIn("понятие «", source)
    def test_c1_vocabulary_examples_are_full_contextual_bilingual_sentences(self):
        source = (ROOT / "static" / "english_c1.js").read_text(encoding="utf-8")
        items = re.findall(r'\["([^"]+)","([^"]+)","([^"]+)","([^"]+)"\]', source)
        self.assertEqual(len(items), 352)
        self.assertEqual(len({item[2] for item in items}), len(items))
        for word, translation, example, example_ru in items:
            self.assertGreaterEqual(len(example.split()), 6, word)
            self.assertGreaterEqual(len(example_ru.split()), 4, word)

    def test_c2_vocabulary_examples_are_full_contextual_bilingual_sentences(self):
        source = (ROOT / "static" / "english_c2.js").read_text(encoding="utf-8")
        items = re.findall(r'\["([^"]+)","([^"]+)","([^"]+)","([^"]+)"\]', source)
        self.assertEqual(len(items), 102)
        self.assertEqual(len({item[2] for item in items}), len(items))
        for word, translation, example, example_ru in items:
            self.assertGreaterEqual(len(example.split()), 6, word)
            self.assertGreaterEqual(len(example_ru.split()), 4, word)
    def test_b2_new_words_do_not_duplicate_any_existing_level(self):
        source = (ROOT / "static" / "english_b2.js").read_text(encoding="utf-8")
        items = json.loads(re.search(r"const extraVocab=(\[.*?\]);", source, re.S).group(1))
        additions = {normalize(item[0]) for item in items}
        known = set()
        course = (ROOT / "static" / "english_course.js").read_text(encoding="utf-8")
        known.update(normalize(word) for word, _ in extract_pairs(course.split("const words = [", 1)[1].split("\n  ];", 1)[0]))
        a1 = (ROOT / "static" / "english_a1_expansion.js").read_text(encoding="utf-8")
        known.update(normalize(item[0]) for item in json.loads(re.search(r"FamilyEnglishA1Expansion=(\[.*\]);", a1, re.S).group(1)))
        a2 = (ROOT / "static" / "english_a2.js").read_text(encoding="utf-8")
        known.update(normalize(word) for word, _ in extract_pairs(a2.split("const vocab=[", 1)[1].split("function allA2Words", 1)[0]))
        a2x = (ROOT / "static" / "english_a2_expansion.js").read_text(encoding="utf-8")
        known.update(normalize(item[0]) for item in json.loads(re.search(r"FamilyEnglishA2Expansion=(\[.*\]);", a2x, re.S).group(1)))
        for level in ("b1", "b2", "c1", "c2"):
            level_source = (ROOT / "static" / ("english_"+level+".js")).read_text(encoding="utf-8")
            themes = json.loads(re.search(r",themes=(\[.*?\]),readings=", level_source, re.S).group(1))
            known.update(normalize(word[0]) for theme in themes for word in theme[1])
            if level == "b1":
                extra = json.loads(re.search(r"const extraVocab=(\[.*?\]);", level_source, re.S).group(1))
                known.update(normalize(item[0]) for item in extra)
        self.assertFalse(additions.intersection(known))

    def test_b2_expansion_adds_120_unique_contextual_items(self):
        source = (ROOT / "static" / "english_b2.js").read_text(encoding="utf-8")
        themes = json.loads(re.search(r",themes=(\[.*?\]),readings=", source, re.S).group(1))
        self.assertEqual(len(themes), 30)
        added = [word for theme in themes[20:] for word in theme[1]]
        self.assertEqual(len(added), 120)
        self.assertEqual(len({normalize(item[0]) for item in added}), 120)
        self.assertTrue(all(len(item) == 4 and all(str(value).strip() for value in item) for item in added))
        self.assertTrue(all(len(item[2].split()) >= 8 and len(item[3].strip()) > 10 for item in added))

class EnglishB1VocabularyIntegrationTests(unittest.TestCase):
    def test_expanded_words_are_registered_for_review_and_exams(self):
        source = (ROOT / "static" / "english_b1.js").read_text(encoding="utf-8")
        self.assertIn("concat(extraVocab.map((w,wi)=>({id:'v-extra-'+wi", source)
        self.assertIn("registerLevel('b1',allVocab())", source)
        self.assertIn("FamilyEnglishSRS?.importLegacy('b1',allVocab(),read(WORDS,{}))", source)
        self.assertIn("function uniqueVocab(){return window.FamilyEnglishWordRegistry?.uniqueWords(allVocab())||allVocab();}", source)
        self.assertIn("function reviewWords(){const all=allVocab()", source)
        self.assertIn("function vocabularyExamQuestions(count){const all=uniqueVocab()", source)

    def test_b1_expansion_preserves_stable_ids_for_the_original_92_units(self):
        source = (ROOT / "static" / "english_b1.js").read_text(encoding="utf-8")
        match = re.search(r"const extraVocab=(\[.*?\]);", source, re.S)
        items = json.loads(match.group(1))
        self.assertEqual(len(items), 402)
        self.assertEqual([item[0] for item in items[:92]][0], "approach")
        self.assertEqual([item[0] for item in items[:92]][-1], "commitment")
        self.assertEqual([item[0] for item in items[92:]][0], "abnormal")

class EnglishA2VocabularyExpansionTests(unittest.TestCase):
    def test_expansion_adds_71_distinct_a2_headwords(self):
        source = (ROOT / "static" / "english_a2_expansion.js").read_text(encoding="utf-8")
        match = re.search(r"FamilyEnglishA2Expansion=(\[.*\]);", source, re.S)
        self.assertIsNotNone(match)
        items = json.loads(match.group(1))
        self.assertEqual(len(items), 71)
        self.assertEqual(len({normalize(item[0]) for item in items}), 71)
        self.assertTrue(all(len(item) == 4 and all(str(value).strip() for value in item) for item in items))

    def test_a2_expansion_has_no_headword_collision_with_any_existing_level(self):
        source = (ROOT / "static" / "english_a2_expansion.js").read_text(encoding="utf-8")
        items = json.loads(re.search(r"FamilyEnglishA2Expansion=(\[.*\]);", source, re.S).group(1))
        expansion = {normalize(item[0]) for item in items}
        known = set()
        for level in ("a1", "a2", "b1", "b2", "c1", "c2"):
            if level == "a1":
                course = (ROOT / "static" / "english_course.js").read_text(encoding="utf-8")
                base = extract_pairs(course.split("const words = [", 1)[1].split("\n  ];", 1)[0])
                a1ext = json.loads(re.search(r"FamilyEnglishA1Expansion=(\[.*\]);", (ROOT / "static" / "english_a1_expansion.js").read_text(encoding="utf-8"), re.S).group(1))
                known.update(normalize(word) for word, _ in base)
                known.update(normalize(item[0]) for item in a1ext)
                continue
            source_level = (ROOT / "static" / ("english_"+level+".js")).read_text(encoding="utf-8")
            start = "const vocab=[" if level == "a2" else "themes=["
            end = "function allA2Words" if level == "a2" else "function allVocab"
            known.update(normalize(word) for word, _ in extract_pairs(source_level.split(start, 1)[1].split(end, 1)[0]))
        self.assertFalse(expansion.intersection(known))

    def test_bilingual_examples_are_used_in_vocab_cards_review_and_exam(self):
        a2 = (ROOT / "static" / "english_a2.js").read_text(encoding="utf-8")
        self.assertIn("exampleRu:word[3]||''", a2)
        self.assertIn("(x[3]?' · '+x[3]:'')", a2)
        self.assertIn("if(item.exampleRu)", a2)
        self.assertIn("word.exampleRu?' · '+word.exampleRu:''", a2)

    def test_a2_expansion_loads_before_module_and_is_included_in_review_registry(self):
        index = (ROOT / "templates" / "index.html").read_text(encoding="utf-8")
        a2 = (ROOT / "static" / "english_a2.js").read_text(encoding="utf-8")
        self.assertLess(index.index("english_a2_expansion.js"), index.index("english_a2.js"))
        self.assertIn("window.FamilyEnglishA2Expansion", a2)
        self.assertIn("registerLevel('a2',allA2Words())", a2)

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



class EnglishVocabularyExamDeduplicationTests(unittest.TestCase):
    def test_a2_and_advanced_exams_draw_vocabulary_from_unique_headwords(self):
        root = Path(__file__).resolve().parents[1]
        a2 = (root / "static" / "english_a2.js").read_text(encoding="utf-8")
        self.assertIn("function uniqueA2Words()", a2)
        self.assertIn("function buildA2Exam()", a2)
        self.assertIn("questions=shuffle(buildA2Exam())", a2)
        for level in ("b1", "b2", "c1", "c2"):
            source = (root / "static" / ("english_"+level+".js")).read_text(encoding="utf-8")
            self.assertIn("function uniqueVocab()", source)
            self.assertIn("function vocabularyExamQuestions(count)", source)
            self.assertIn("out.push(...vocabularyExamQuestions(", source)


class EnglishVocabularyStatisticsConsistencyTests(unittest.TestCase):
    def test_a1_and_a2_review_counters_use_unique_shared_srs_totals(self):
        root = Path(__file__).resolve().parents[1]
        course = (root / "static" / "english_course.js").read_text(encoding="utf-8")
        units = (root / "static" / "english_units.js").read_text(encoding="utf-8")
        a2 = (root / "static" / "english_a2.js").read_text(encoding="utf-8")
        self.assertIn("getLearnedCount:()=>window.FamilyEnglishSRS?.stats('a1').learned", course)
        self.assertIn("stats.learned+' из '+stats.total", units)
        self.assertIn("total=stats?.total??uniqueA2Words().length", a2)
