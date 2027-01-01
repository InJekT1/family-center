import json
import re
import unittest
from pathlib import Path

from tests.v2_asset_helpers import read_v2_template, read_v2_styles


ROOT = Path(__file__).resolve().parents[1]


class V2EnglishCourseAssetTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.template = read_v2_template(ROOT)
        cls.script = (ROOT / "static/v2/english.js").read_text(encoding="utf-8")
        cls.level_practice = (ROOT / "static/v2/english_practice_levels.js").read_text(encoding="utf-8")
        cls.styles = read_v2_styles(ROOT)
        cls.loader = (ROOT / "static/v2/english_loader.js").read_text(encoding="utf-8")

    def test_server_progress_summary_includes_due_review_and_mistake_counts(self):
        self.assertIn("summary.review_due_count", self.script)
        self.assertIn("summary.review_mistake_count", self.script)
        self.assertIn("к повторению:", self.script)

    def test_daily_review_statistics_show_accuracy_when_attempts_exist(self):
        self.assertIn("todayAccuracy", self.script)
        self.assertIn("точность появится после ответа", self.script)
        self.assertIn('" · точность " + todayAccuracy + "%. "', self.script)

    def test_statistics_include_a_rolling_seven_day_activity_count(self):
        self.assertIn("const weeklyStudyDays", self.script)
        self.assertIn("weeklyStudyDays()", self.script)
        self.assertIn("За последние 7 дней:", self.script)

    def test_study_plan_script_has_valid_date_regex_and_line_breaks(self):
        plan = (ROOT / "static/v2/english_study_plan.js").read_text(encoding="utf-8")
        self.assertIn(r"/^\d{4}-\d{2}-\d{2}$/", plan)
        self.assertNotIn(r");\n    $(\"[data-smart-plan-status]\")", plan)

    def test_personal_study_plan_shows_current_and_best_study_streak(self):
        plan = (ROOT / "static/v2/english_study_plan.js").read_text(encoding="utf-8")
        self.assertIn("const studyStreak", plan)
        self.assertIn("base.daily && base.daily.completedDates", plan)
        self.assertIn("серия ", plan)
        self.assertIn("рекорд ", plan)
        self.assertIn("weekDays", plan)
        self.assertIn("дней за неделю", plan)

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
        self.assertIn('if (state.level === "A0" || state.mode === "zero") return alphabet;', self.script)
        self.assertIn('word.level === (state.level || "A1")', self.script)

    def test_speech_words_games_and_per_user_progress_are_present(self):
        self.assertIn("SpeechSynthesisUtterance", self.script)
        self.assertIn('id="english-game-stage"', self.template)
        self.assertIn("english-word-favorite", self.template)
        self.assertIn("fc-v2-english-progress-v3", self.script)
        self.assertIn('storagePrefix + ":" + userId', self.script)
        self.assertIn("loadProgressForCurrentUser", self.script)
        self.assertIn("lessonCursor", self.script)
        self.assertIn("scheduleReview", self.script)
        self.assertIn("dueAt", self.script)
        for mode in ("pairs", "builder", "sprint"):
            self.assertIn(f'data-english-game="{mode}"', self.template)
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

    def test_english_course_assets_are_not_prefetched_before_user_opens_module(self):
        self.assertNotIn('requestIdleCallback', self.loader)
        self.assertNotIn('link.rel = "prefetch"', self.loader)
        self.assertIn("const versioned = (src)", self.loader)
        self.assertIn("script.src = versioned(src)", self.loader)

    def test_advanced_level_selection_replays_click_after_reenabling_button(self):
        click_index = self.loader.index("trigger.click();")
        reenable_index = self.loader.rfind("trigger.disabled = false;", 0, click_index)
        self.assertGreaterEqual(reenable_index, 0)
        self.assertLess(reenable_index, click_index)

    def test_expanded_levels_are_loaded_as_v2_data_modules(self):
        for level in ("a2", "b1", "b2", "c1", "c2"):
            asset = f"english_content_{level}.js"
            self.assertIn(asset, self.template)
            if level in ("a2", "b1", "b2"):
                self.assertLess(self.loader.index(asset), self.loader.index("/assets/v2/english.js"))
            else:
                self.assertIn(f"/assets/v2/{asset}", self.loader)
                self.assertLess(self.loader.index("/assets/v2/english.js"), self.loader.index(f"/assets/v2/{asset}"))
                self.assertIn(f'"/assets/v2/{asset}"', self.loader.split("const deferredSources = [", 1)[1].split("];", 1)[0])
            source = (ROOT / "static/v2" / asset).read_text(encoding="utf-8")
            self.assertIn(f"FC_ENGLISH_CONTENT.{level.upper()}", source)
            self.assertIn("window.FC_ENGLISH_CONTENT", source)
            self.assertNotIn("localStorage", source)
        self.assertIn("const importedVocabulary", self.script)
        self.assertIn("a2VocabularyExtension", self.script)
        self.assertIn('["B1", 30000]', self.script)
        self.assertIn('["B2", 40000]', self.script)
        self.assertIn('["C1", 50000]', self.script)
        self.assertIn('["C2", 60000]', self.script)
        self.assertIn("const availableGrammarIds", self.script)
        self.assertIn("state.level.toLowerCase() + \"-\" + index", self.script)

    def test_a2_restores_the_missing_176_contextual_vocabulary_entries(self):
        source = (ROOT / "static/v2/english_content_a2.js").read_text(encoding="utf-8")
        vocabulary = source.split("const vocab = [", 1)[1].split("const a2VocabularyExtension", 1)[0]
        words = re.findall(r"""\[\s*(['"])([^'"]+)\1\s*,\s*(['"])[А-Яа-яЁё]""", vocabulary)
        headwords = [row[1].casefold() for row in words]
        self.assertEqual(len(headwords), 224)
        self.assertEqual(len(set(headwords)), 224)
        for word in ("colleague", "wallet", "reservation", "traffic jam", "boarding pass",
                     "salary", "postpone", "lost property office"):
            self.assertIn(word, headwords)

    def test_a2_extension_and_pronunciation_practice_are_migrated_as_data(self):
        source = (ROOT / "static/v2/english_content_a2.js").read_text(encoding="utf-8")
        for marker in ("const expansion =", "const pronunciationDrills =", "const soundPairs =", "const branchingScenarios ="):
            self.assertIn(marker, source)
        self.assertIn("append(\"A2\", 20000 + a2Index, a2.expansion || []", self.script)
        self.assertNotIn("recoveredA2Expansion", source)
        self.assertIn("a2VocabularyExtension", source)
        self.assertIn("FamilyEnglishA2Expansion", (ROOT / "static/v2/imported/english_a2_expansion.js").read_text(encoding="utf-8"))

    def test_grammar_topics_refresh_when_switching_levels_with_equal_topic_counts(self):
        self.assertIn("select.replaceChildren();", self.script)
        self.assertIn("catalog.forEach((item, index) =>", self.script)
        self.assertNotIn("if (select.options.length !== catalog.length)", self.script)
        self.assertIn("const grammarCatalog = () =>", self.script)
        self.assertIn('if (!state.level || state.level === "A1")', self.script)

    def test_cumulative_vocabulary_registry_is_loaded_and_populated(self):
        registry = (ROOT / "static/v2/imported/english_vocabulary_registry.js").read_text(encoding="utf-8")
        for level, target in (("a1", 700), ("a2", 1200), ("b1", 2000),
                              ("b2", 4000), ("c1", 6000), ("c2", 8000)):
            self.assertIn(f"{level}:{target}", registry)
        self.assertIn("function cumulativeCount(level)", registry)
        self.assertIn("new Set(order.slice(0,end+1).flatMap", registry)
        self.assertIn("return {level,count:items.length,unique:new Set(ids).size};", registry)
        self.assertIn("return lemma?'lex:'+encodeURIComponent(lemma):'';", registry)

        registry = (ROOT / "static/v2/imported/english_vocabulary_registry.js").read_text(encoding="utf-8")
        self.assertIn("window.FamilyEnglishWordRegistry", registry)
        self.assertIn("cumulativeCount", registry)
        self.assertIn("registerLevel", registry)
        self.assertIn("english_vocabulary_registry.js", self.loader)
        self.assertLess(self.loader.index("english_vocabulary_registry.js"), self.loader.index("english_content_a2.js"))
        self.assertIn("registerVocabularyLevels", self.script)
        self.assertIn("registry.registerLevel(level.toLowerCase(), items)", self.script)
        self.assertIn('registry.cumulativeCount((state.level === "A0" ? "a1" : (state.level || "A1").toLowerCase()))', self.script)
        self.assertIn("canonicalId: registry.identity(word.en, word.ru)", self.script)

    def test_imported_vocabulary_is_level_scoped_and_deduplicated_in_priority_order(self):
        self.assertIn('const buildWordCatalog = () => (window.FC_ENGLISH_A1_FULL || [])', self.script)
        self.assertIn('concat(legacyLevelWords, importedVocabulary())', self.script)
        self.assertIn('const seen = new Set()', self.script)
        self.assertIn('if (seen.has(key)) return false;', self.script)
        self.assertIn('return imported.map((unit, index) =>', self.script)
        self.assertIn('id: state.level.toLowerCase() + "-" + index', self.script)
        self.assertIn('Грамматика " + (state.level || "A1")', self.script)
        self.assertIn('Темы грамматики " + (state.level || "A1")', self.script)

    def test_a1_vocabulary_has_seven_hundred_curated_unique_units(self):
        source = (ROOT / "static/v2/english_a1_full.js").read_text(encoding="utf-8")
        match = re.search(r"FC_ENGLISH_A1_FULL\s*=\s*(\[[\s\S]*\]);", source)
        self.assertIsNotNone(match)
        entries = json.loads(match.group(1))
        self.assertEqual(len(entries), 700)
        self.assertTrue(all(len(item) == 7 and all(str(value).strip() for value in item) for item in entries))
        self.assertEqual(len({item[0] for item in entries}), 700)
        self.assertEqual(len({item[1].strip().casefold() for item in entries}), 700)
        self.assertGreaterEqual(len({item[6] for item in entries}), 8)
        self.assertTrue(all(item[4] and item[5] for item in entries))
        terms = {item[1].strip().casefold() for item in entries}
        for required in ("he", "she", "it", "my", "your", "his", "her", "our", "their",
                         "this", "that", "who", "what", "why", "how", "book", "doctor",
                         "be", "do", "get", "see", "many", "much", "some", "any", "every"):
            self.assertIn(required, terms)
        self.assertIn("FC_ENGLISH_A1_FULL", self.script)
        self.assertIn("const legacyLevelWords = [[", self.script)
        self.assertIn('id="english-a1-count"', self.template)
        self.assertIn("english_a1_full.js", self.loader)
        self.assertLess(self.loader.index("english_a1_full.js"), self.loader.index("/assets/v2/english.js"))
        self.assertIn('id="english-lesson-rule-text"', self.template)
        self.assertIn('id="english-lesson-words"', self.template)
        self.assertIn('id="english-lesson-exercises"', self.template)
        self.assertIn('currentLessonWords = catalog.slice(offset, offset + 5)', self.script)
        self.assertIn('$("#english-lesson-complete").disabled = answered < currentLessonWords.length', self.script)
        self.assertNotIn("english_a1_extra.js", self.template)
        self.assertNotIn("english_a1_stage2.js", self.template)
        by_term = {item[1].strip().casefold(): item[0] for item in entries}
        base_terms = ("hello", "goodbye", "please", "thank you", "yes", "no", "water", "food",
                      "home", "family", "mother", "father", "child", "book", "friend", "work",
                      "school", "house", "car", "today", "tomorrow", "beautiful")
        for index, term in enumerate(base_terms):
            self.assertEqual(by_term[term], index)
        extra = json.loads((ROOT / "static/v2/english_a1_extra.js").read_text(encoding="utf-8").split("=", 1)[1].strip().rstrip(";"))
        stage2 = json.loads((ROOT / "static/v2/english_a1_stage2.js").read_text(encoding="utf-8").split("=", 1)[1].strip().rstrip(";"))
        for index, item in enumerate(extra):
            self.assertEqual(by_term[item[0].strip().casefold()], 1000 + index)
        for index, item in enumerate(stage2):
            self.assertEqual(by_term[item[0].strip().casefold()], 2000 + index)


    def test_daily_history_and_advanced_writing_word_count_use_whitespace_and_date_patterns(self):
        self.assertIn(r"/^\d{4}-\d{2}-\d{2}$/", self.script)
        self.assertNotIn(r"/^\\d{4}-", self.script)
        self.assertIn(r"value.split(/\s+/)", self.level_practice)
        self.assertNotIn(r"value.split(/\\s+/)", self.level_practice)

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
        self.assertIn("english_grammar_a1.js", self.loader)

    def test_a2_reading_dialogue_and_exam_practice_is_loaded(self):
        practice = (ROOT / "static/v2/english_practice.js").read_text(encoding="utf-8")
        for marker in ("content.reading", "content.dialogues", "content.exam",
                       "data-practice-mode", "data-practice-next", "fc-v2-english-practice-v1:",
                       "aria-live", "questionsFor"):
            self.assertIn(marker, practice)
        self.assertIn("english_practice.js", self.loader)
        self.assertLess(self.loader.index("english_content_a2.js"), self.loader.index("english_practice.js"))
        self.assertLess(self.loader.index("english_practice.js"), self.loader.index("/assets/v2/english.js"))
        self.assertIn('data-english-view="learn"', self.template)
        self.assertEqual(len(re.findall(r'data-english-tab="(learn|words|games|stats)"', self.template)), 4)

    def test_b1_to_c2_skill_practice_is_wired_for_all_four_skills(self):
        practice = (ROOT / "static/v2/english_practice_levels.js").read_text(encoding="utf-8")
        for marker in ("c.readings", "c.listening", "c.speaking", "c.writing",
                       "data-lp-mode", "data-lp-play", "speechSynthesis",
                       "english-practice-draft", "data-lp-criteria",
                       "fc-v2-english-practice-skills", "/api/v2/auth/me"):
            self.assertIn(marker, practice)
        self.assertIn("english_practice_levels.js", self.loader)
        self.assertLess(self.loader.index("english_practice_levels.js"), self.loader.index("/assets/v2/english.js"))
        deferred = self.loader.split("const deferredSources = [", 1)[1].split("];", 1)[0]
        self.assertIn('"/assets/v2/english_content_c1.js"', deferred)
        self.assertIn('"/assets/v2/english_content_c2.js"', deferred)
        self.assertIn("const getContent = () => (window.FC_ENGLISH_CONTENT || {})[level] || {};", practice)
        self.assertIn("B1|B2|C1|C2", practice)
        for level in ("B1", "B2", "C1", "C2"):
            source = (ROOT / f"static/v2/english_content_{level.lower()}.js").read_text(encoding="utf-8")
            for field in ("readings", "listening", "speaking", "writing"):
                self.assertIn(field, source)


    def test_a2_practice_covers_all_four_skills_and_validates_writing(self):
        practice = (ROOT / "static/v2/english_practice.js").read_text(encoding="utf-8")
        for marker in ("content.listeningPractice", "content.extendedListeningDialogues",
                       "content.writingProjects", "data-practice-play", "speechSynthesis",
                       "data-practice-requirements", "data-practice-model",
                       "fc-v2-english-writing-a2:", "item.min", "item.max"):
            self.assertIn(marker, practice)
        self.assertIn('data-practice-mode="listening"', practice)
        self.assertIn('data-practice-mode="writing"', practice)
        self.assertIn("english_practice.js", self.loader)

    def test_advanced_practice_uses_content_schemas_and_counts_attempts_separately(self):
        practice = (ROOT / "static/v2/english_practice_levels.js").read_text(encoding="utf-8")
        for marker in ("currentItem.lines", "turn[2]", "currentItem.criteria",
                       "currentItem.phrases", "currentItem.sample", ":attempts",
                       ":correct", "profilePromise", "requestedLevel"):
            self.assertIn(marker, practice)
        for level in ("b1", "b2", "c1", "c2"):
            source = (ROOT / f"static/v2/english_content_{level}.js").read_text(encoding="utf-8")
            self.assertIn('"lines"', source)
            self.assertIn('"turns"', source)
            self.assertIn('"criteria"', source)


    def test_spaced_repetition_queue_tracks_due_words_and_mistakes(self):
        for marker in ("state.mistakes", "state.reviewStats", "quality === \"again\"",
                       "intervalDays * multiplier", "correctStreak >= 2",
                       "rateCurrentWord", "getReviewCounts", "dailyStreak"):
            self.assertIn(marker, self.script)
        for marker in ("data-english-review-filter=\"due\"",
                       "data-english-review-filter=\"mistakes\"",
                       "english-word-reveal", "english-word-rating",
                       "english-word-again", "english-word-easy"):
            self.assertIn(marker, self.template)
        self.assertIn("Слов к повторению", self.template)
        self.assertIn("Слов в работе над ошибками", self.template)

    def test_practice_statistics_include_a2_and_advanced_skill_modules(self):
        self.assertIn("supplementaryPracticeStats", self.script)
        self.assertIn("fc-v2-english-practice-v1:", self.script)
        self.assertIn("fc-v2-english-practice-skills:", self.script)
        self.assertIn("extraPractice.attempts", self.script)
        self.assertIn("extraPractice.correct", self.script)
        self.assertIn('$("#english-stat-skills").textContent', self.script)
        self.assertIn('if (name === "stats") updateStats();', self.script)
        self.assertIn('id="english-stat-skills"', self.template)
        for skill in ("reading", "listening", "speaking", "writing"):
            self.assertIn('"' + skill + '"', self.script)
        self.assertIn('byMode.dialogue', self.script)


    def test_existing_progress_is_canonicalized_across_duplicate_level_words(self):
        self.assertIn("canonicalIdById", self.script)
        self.assertIn("canonicalizeWordIds", self.script)
        self.assertIn("const canonicalReview", self.script)
        self.assertIn("const canonicalMistakes", self.script)
        self.assertIn("const dueRemain = getReviewCounts().due", self.script)

    def test_level_exams_cover_vocabulary_grammar_and_error_recovery(self):
        assessment = (ROOT / "static/v2/english_assessment.js").read_text(encoding="utf-8")
        for marker in ("buildQuestionBank", "FC_ENGLISH_A1_FULL", "FC_ENGLISH_CONTENT",
                       "FC_ENGLISH_GRAMMAR_A1", "weakTopics", "retryWeakAreas",
                       "score >= 80", "slice(-30)", "fc-v2-english-assessments:",
                       "english-assessment-result", "loadProfile"):
            self.assertIn(marker, assessment)
        for marker in ("english-assessment-start", "english-assessment-retry",
                       "english-assessment-question", "english-assessment-next",
                       "english-assessment-review", "english-stat-exams",
                       "english-stat-best-exam", "english-stat-weak-topics"):
            self.assertIn(marker, self.template)
        self.assertIn("english_assessment.js", self.loader)
        self.assertLess(self.loader.index("/assets/v2/english.js"),
                        self.loader.index("english_assessment.js"))
        self.assertEqual(len(re.findall(r'data-english-tab="(learn|words|games|stats)"', self.template)), 4)

    def test_mobile_styles_and_reduced_motion_are_present(self):
        self.assertIn(".fc-english-tabs", self.styles)
        self.assertIn("@media(max-width:520px)", self.styles)
        self.assertIn("@media(prefers-reduced-motion:reduce)", self.styles)


    def test_english_is_a_development_tile_with_a_full_screen_six_part_hub(self):
        customizer = (ROOT / "static/v2/dashboard_customizer.js").read_text(encoding="utf-8")
        self.assertIn('id="english-card" data-section="development"', self.template)
        self.assertIn('id="english-open"', self.template)
        self.assertNotIn('id="english-card" data-section="today"', self.template)
        self.assertIn('id="english-hub" class="fc-english-hub"', self.template)
        for target in ("learn", "words", "mistakes", "games", "reading", "stats"):
            self.assertIn(f'data-english-hub-target="{target}"', self.template)
            self.assertIn(f'target === "{target}"', self.script) if target == "mistakes" else None
        self.assertIn('position:fixed!important;inset:0', self.styles)
        self.assertIn('state.level ? "hub" : "learn"', self.script)
        self.assertIn('data-english-hub-target', self.script)
        self.assertIn('state.hidden = Array.isArray(state.hidden) ? state.hidden.filter(id => id !== "english-card") : []', customizer)
        self.assertIn('card.dataset.section === "today"', customizer)

    def test_english_reading_and_it_glossary_are_available_from_the_hub(self):
        self.assertIn('data-english-view="reading"', self.template)
        for word in ("project", "developer", "code", "error", "documentation"):
            self.assertIn(f'data-read-word="{word}"', self.template)
        self.assertIn("english-reading-speak", self.template)
        self.assertIn("english-it-terms", self.template)
        self.assertIn('app.querySelectorAll("[data-read-word]")', self.script)


    def test_a0_beginner_mode_and_requested_srs_intervals(self):
        self.assertIn('const levels = ["A0", "A1", "A2", "B1", "B2", "C1", "C2"]', self.script)
        self.assertIn('setLevel("A0", "zero")', self.script)
        self.assertIn('const placementLevels = ["A1", "A2", "B1", "B2"]', self.script)
        self.assertIn('const placementQuestions = questions.filter(([level]) => placementLevels.includes(level))', self.script)
        self.assertIn('intervalMs = 60 * 1000;', self.script)
        self.assertIn('const firstInterval = quality === "easy" ? 4 : 1;', self.script)
        self.assertIn('Не помню · 1 мин', self.template)
        self.assertIn('16 вопросов по лексике и грамматике от A1 до B2', self.template)


    def test_english_workspace_opens_before_profile_loading_and_shows_auth_errors(self):
        open_handler = self.script.split("const openEnglishWorkspace = async () => {", 1)[1].split('$("#english-close")', 1)[0]
        self.assertLess(open_handler.index('app.hidden = false'), open_handler.index('await loadProgressForCurrentUser()'))
        self.assertIn('$("#english-sync-status").textContent = error.message', open_handler)
        self.assertIn("window.FCV2EnglishOpenWorkspace = openEnglishWorkspace", self.script)
        self.assertIn('document.getElementById("english-open").addEventListener("click", openEnglishWorkspace)', self.script)

    def test_browser_regression_uses_visible_english_hub_navigation(self):
        browser = (ROOT / "scripts/v2_browser_e2e.py").read_text(encoding="utf-8")
        for target in ("words", "games", "stats", "learn"):
            self.assertIn(f'data-english-hub-target="{target}"', browser)
        self.assertIn('page.locator("#english-hub-back").click()', browser)
        self.assertIn('second_page.locator(\'[data-english-hub-target="stats"]\').click()', browser)

    def test_browser_smoke_closes_fullscreen_english_workspace_before_dashboard_navigation(self):
        browser = (ROOT / "scripts/v2_browser_e2e.py").read_text(encoding="utf-8")
        self.assertIn('page.locator("#english-close").click()', browser)

    def test_deferred_advanced_packs_refresh_the_live_lesson_word_catalog(self):
        self.assertIn("const buildWordCatalog = () =>", self.script)
        self.assertIn("window.FCV2EnglishRefreshVocabulary = () =>", self.script)
        self.assertIn("window.FCV2EnglishRefreshVocabulary?.();", self.script)
        self.assertIn("window.FCV2EnglishRefreshVocabulary?.();", self.loader)

    def test_deferred_pack_completion_and_cached_manual_selection_refresh_vocabulary(self):
        self.assertIn('ensureDeferred().then(() => window.FCV2EnglishRefreshVocabulary?.())', self.loader)
        self.assertIn('if (deferredSources.every((src) => loaded.has(src))) {', self.loader)
        self.assertIn('window.FCV2EnglishRefreshVocabulary?.();', self.loader)

    def test_deferred_vocabulary_refresh_rebuilds_progress_indexes_and_registry(self):
        self.assertIn("validIds = new Set([...alphabet, ...words].map((word) => word.id))", self.script)
        self.assertIn("canonicalIdById = buildCanonicalIdMap()", self.script)
        self.assertIn("state.known = canonicalizeWordIds(state.known)", self.script)
        self.assertIn("state.review = remapVocabularyRecords(state.review)", self.script)
        self.assertIn("registerVocabularyLevels()", self.script)
        self.assertIn("isDeferredVocabularyId(id)", self.script)

    def test_returning_c1_c2_learners_wait_for_deferred_course_packs(self):
        self.assertIn('window.FCV2EnglishEnsureDeferred = ensureDeferred', self.loader)
        self.assertIn('if (state.level === "C1" || state.level === "C2")', self.script)
        self.assertIn('await window.FCV2EnglishEnsureDeferred?.()', self.script)

    def test_english_module_downloads_core_in_parallel_and_defers_large_advanced_packs(self):
        self.assertIn('Promise.all(sources.filter((src) => !loaded.has(src)).map(loadScript))', self.loader)
        self.assertIn('const deferredSources = [', self.loader)
        self.assertIn('await ensureLoaded()', self.loader)
        self.assertIn('ensureDeferred().then(() => window.FCV2EnglishRefreshVocabulary?.()).catch', self.loader)
        self.assertIn('deferredSources.every((src) => loaded.has(src))', self.loader)
        sources_block = self.loader.split('const sources = [', 1)[1].split('];', 1)[0]
        deferred_block = self.loader.split('const deferredSources = [', 1)[1].split('];', 1)[0]
        self.assertNotIn('english_content_c1.js', sources_block)
        self.assertNotIn('english_content_c2.js', sources_block)
        self.assertIn('english_content_c1.js', deferred_block)
        self.assertIn('english_content_c2.js', deferred_block)
        self.assertNotIn('link.rel = "prefetch"', self.loader)
        self.assertNotIn('requestIdleCallback(prefetch', self.loader)

    def test_lessons_have_five_words_rule_and_five_interactive_exercises(self):
        for marker in ('id="english-lesson-rule-title"', 'id="english-lesson-words"',
                       'id="english-lesson-exercises"', 'id="english-lesson-complete"'):
            self.assertIn(marker, self.template)
        self.assertIn('currentLessonWords.forEach((word, index)', self.script)
        self.assertIn('scheduleReview(word.id, lessonExerciseAnswers[index] ? "good" : "again")', self.script)

    def test_three_independent_games_are_implemented(self):
        for marker in ('data-english-game="pairs"', 'data-english-game="builder"',
                       'data-english-game="sprint"'):
            self.assertIn(marker, self.template)
        for marker in ('renderPairsGame', 'renderBuilderGame', 'startSprint',
                       'sprintRemaining = 30', 'fc-english-pairs-grid'):
            self.assertIn(marker, self.script)

    def test_reading_words_are_saved_to_profile_dictionary(self):
        self.assertIn('id="english-reading-save"', self.template)
        self.assertIn('id="english-reading-dictionary-list"', self.template)
        self.assertIn('state.readingDictionary.push({ en, ru, savedAt:', self.script)
        self.assertIn('state.readingDictionary = Array.isArray(state.readingDictionary)', self.script)

    def test_placement_marks_only_lower_levels_complete_and_starts_at_first_lesson(self):
        self.assertIn('state.lessonCursor = 0;', self.script)
        self.assertIn('levels.slice(0, levelIndex).forEach((previousLevel)', self.script)
        self.assertIn('state.completedLevels.push(previousLevel)', self.script)
        self.assertIn('const levelIndex = levels.indexOf(level);', self.script)

    def test_leaving_english_lets_section_navigation_control_tile_visibility(self):
        handler = self.script.split('document.querySelectorAll("[data-section-target]")', 1)[1].split('$("#english-hub-back")', 1)[0]
        self.assertIn("app.hidden = true", handler)
        self.assertNotIn('document.getElementById("english-card").hidden = false', handler)


if __name__ == "__main__":
    unittest.main()

    def test_server_summary_shows_last_seven_day_activity(self):
        self.assertIn("summary.study_days_last_7", self.script)
        self.assertIn("за 7 дней:", self.script)

    def test_server_progress_summary_displays_study_streak(self):
        self.assertIn("summary.current_streak", self.script)
        self.assertIn("summary.best_streak", self.script)
        self.assertIn("summary.study_days_total", self.script)
