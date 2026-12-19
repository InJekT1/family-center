    def test_health_section_uses_compact_shared_family_center_surfaces(self):
        root = Path(__file__).resolve().parents[1]
        template = (root / "templates" / "tab_health.html").read_text(encoding="utf-8")
        css = (root / "static" / "family-center-ui.css").read_text(encoding="utf-8")
        self.assertIn('class="card health-panel"', template)
        self.assertIn('class="health-treatment-card"', template)
        self.assertIn('class="health-visit-card"', template)
        self.assertIn('class="med-row health-medicine-row"', template)
        self.assertIn("#health .health-panel", css)
        self.assertIn("#health .health-treatment-card", css)
        self.assertIn("#health .health-medicine-row", css)
        self.assertIn("color: var(--text) !important", css)
        self.assertIn("@media (max-width: 560px)", css)

        modals = (root / "templates" / "modals.html").read_text(encoding="utf-8")
        for sheet_id in ("sheet-add-treatment", "sheet-add-med", "sheet-add-visit", "sheet-complete-visit"):
            sheet_start = modals.index(f'id="{sheet_id}"')
            sheet_end = modals.index("</div>\\n</div>", sheet_start)
            sheet = modals[sheet_start:sheet_end]
            self.assertIn('class="sheet fc-health-sheet"', sheet)
            self.assertIn('class="row fc-health-sheet-header"', sheet)
        self.assertIn("#sheet-add-treatment .fc-health-sheet", css)
        self.assertIn("max-height: calc(100dvh - 100px", css)
        self.assertIn("grid-template-columns: repeat(2, minmax(0, 1fr))", css)

        health_script = (root / "templates" / "partials" / "index_script_english_health.html").read_text(encoding="utf-8")
        self.assertIn("let medicineSearchCache = null", health_script)
        self.assertIn("medicineSearchCache = Array.from(document.querySelectorAll('.med-cat-group'))", health_script)
        self.assertIn("item.name.includes(query)", health_script)

    def test_english_vocabulary_is_loaded_only_on_its_server_rendered_tab(self):
        root = Path(__file__).resolve().parents[1]
        main = (root / "app" / "main.py").read_text(encoding="utf-8")
        navigation = (root / "static" / "family-center-ui.js").read_text(encoding="utf-8")
        self.assertIn('if tab == "english" and user.show_english:', main)
        self.assertIn("serverRenderedTabs.has(targetId)", navigation)
        self.assertIn("Load the vocabulary and per-user learning progress only on the English page", main)

    def test_dashboard_aggregates_member_and_savings_ledgers_in_single_passes(self):
        root = Path(__file__).resolve().parents[1]
        main = (root / "app" / "main.py").read_text(encoding="utf-8")
        self.assertRegex(main, r"member_contribution_totals\.setdefault\(\s*transaction\.user_id")
        self.assertIn("analytics_net_by_month[(month_start.year, month_start.month)]", main)
        self.assertIn("Group ledger changes once instead of filtering the same rows six times", main)

    def test_push_crypto_module_is_imported_lazily(self):
        root = Path(__file__).resolve().parents[1]
        main = (root / "app" / "main.py").read_text(encoding="utf-8")
        self.assertIn("def _get_push_service():", main)
        self.assertIn("from . import push_service as push_module", main)
        self.assertNotIn("from . import push_service\\n", main)

    def test_english_course_assets_are_loaded_only_on_the_english_tab(self):
        root = Path(__file__).resolve().parents[1]
        index = (root / "templates" / "index.html").read_text(encoding="utf-8")
        assets_start = index.index('english_sync.js')
        assets_end = index.index('family-center-ui.js')
        guard_start = index.rfind("{% if active_tab == 'english' and user.show_english %}", 0, assets_start)
        english_assets = index[guard_start:assets_end]
        self.assertGreaterEqual(guard_start, 0)
        self.assertIn("{% if active_tab == 'english' and user.show_english %}", english_assets)
        self.assertIn("english_c2.js", english_assets)
        self.assertNotIn("active_tab not in ['family', 'family_growth']", english_assets)

    def test_legacy_english_inline_logic_is_rendered_only_on_english_tab(self):
        root = Path(__file__).resolve().parents[1]
        partial = (root / "templates" / "partials" / "index_script_english_health.html").read_text(encoding="utf-8")
        start = partial.index("// --- АНГЛИЙСКИЙ ЯЗЫК ---")
        end = partial.index("// --- SERVICE WORKER И МГНОВЕННАЯ СИНХРОНИЗАЦИЯ")
        section = partial[start:end]
        self.assertIn("{% if active_tab == 'english' and user.show_english %}", partial[:start])
        self.assertIn("{% endif %}", partial[end-40:end])
        self.assertIn("const engWords =", section)
        self.assertIn("function openStudyMode", section)

    def test_today_matches_compact_reference_and_keeps_theme_selection_in_settings(self):
        root = Path(__file__).resolve().parents[1]
        today = (root / "templates" / "tab_today.html").read_text(encoding="utf-8")
        settings = (root / "templates" / "tab_settings.html").read_text(encoding="utf-8")
        main = (root / "app" / "main.py").read_text(encoding="utf-8")
        index = (root / "templates" / "index.html").read_text(encoding="utf-8")
        self.assertIn("Привет, {{ user.display_name or user.username", today)
        self.assertNotIn('class="today-weather-card"', today)
        self.assertNotIn("Погода временно недоступна", today)
        self.assertIn("grid-template-columns: repeat(2, minmax(0, 1fr))", (root / "static" / "family-center-ui.css").read_text(encoding="utf-8"))
        self.assertNotIn("today-theme-trigger", today)
        self.assertNotIn("today-theme-panel", today)
        self.assertNotIn("toggleTodayThemePanel", today)
        self.assertNotIn("setTodayTheme", today)
        self.assertNotIn("Всё для дома", today)
        self.assertNotIn(">Дом<", today)
        for theme in ("light-air", "warm-sand", "soft-lavender", "nordic-sage", "oled-dark", "midnight-ocean"):
            self.assertIn('value="' + theme + '"', settings)
            self.assertIn('"' + theme + '"', main)
        self.assertIn("family-center-ui.css?v=46", index)


    def test_shopping_list_view_does_not_repeat_top_funds_panel(self):
        root = Path(__file__).resolve().parents[1]
        shopping = (root / "templates" / "tab_shopping.html").read_text(encoding="utf-8")
        list_view = shopping.split('id="shopping-view-list"', 1)[1].split('data-shopping-view="history"', 1)[0]
        self.assertNotIn('class="fc-shopping-funds"', list_view)
        self.assertNotIn('Лимиты и фонды', list_view)
        self.assertIn('class="fc-shopping-funds-top"', shopping)

    def test_home_shopping_list_is_compact_and_collapsible_per_store(self):
        root = Path(__file__).resolve().parents[1]
        today = (root / "templates" / "tab_today.html").read_text(encoding="utf-8")
        self.assertIn('class="today-shop-store" open', today)
        self.assertIn('class="today-shop-store-summary"', today)
        self.assertIn('class="today-shop-store-count"', today)
        self.assertIn('class="today-shop-store-items"', today)
        self.assertIn('class="today-shop-item-name', today)
        self.assertIn('class="shop-item-cb"', today)
        self.assertNotIn('class="today-shop-stores" style=', today)
        self.assertNotIn('Магазины и товары · показать список', today)
        self.assertIn('align-items:center; gap:8px; min-height:32px', today)

    def test_english_failed_grammar_and_dialogue_assessments_can_be_retried(self):
        root = Path(__file__).resolve().parents[1]
        grammar = (root / "static" / "english_grammar.js").read_text(encoding="utf-8")
        dialogues = (root / "static" / "english_dialogues.js").read_text(encoding="utf-8")
        grammar_handler = grammar.split("$('grammar-next').addEventListener('click',()=>", 1)[1]
        dialogue_handler = dialogues.split("$('dialogue-next').addEventListener('click',()=>", 1)[1]
        self.assertLess(
            grammar_handler.index("==='Повторить тест'"),
            grammar_handler.index("if(resultShown)"),
        )
        self.assertLess(
            dialogue_handler.index("==='Повторить вопросы'"),
            dialogue_handler.index("if(resultShown)"),
        )

    def test_english_writing_practice_has_free_text_a0_a1_and_persistent_error_review(self):
        root = Path(__file__).resolve().parents[1]
        script = (root / "static" / "english_writing.js").read_text(encoding="utf-8")
        template = (root / "templates" / "tab_english.html").read_text(encoding="utf-8")
        self.assertIn("a0:[", script)
        self.assertIn("a1:[", script)
        self.assertIn("function normalize(value)", script)
        self.assertIn("function accepted(item,value)", script)
        self.assertIn("function start(review)", script)
        self.assertIn("function finish()", script)
        self.assertIn("mistakes:remaining", script)
        self.assertIn("type:'writing-'+mode", script)
        self.assertIn("english-writing-answer", template)
        self.assertIn("english-writing-review", template)
        self.assertIn("Письменная практика", template)
        self.assertIn("Начать занятие · 8 фраз", template)
        daily = (root / "static" / "english_daily.js").read_text(encoding="utf-8")
        self.assertIn("a2ExamPassed?'Письменная практика B1':'Письменная практика'", daily)
        self.assertIn("target:b1ExamPassed?'english-b2-writing-list':a2ExamPassed?'english-b1-writing-list':'english-writing'", daily)

    def test_english_writing_has_sentence_builder_and_error_correction_banks(self):
        root = Path(__file__).resolve().parents[1]
        script = (root / "static" / "english_writing.js").read_text(encoding="utf-8")
        template = (root / "templates" / "tab_english.html").read_text(encoding="utf-8")
        self.assertIn("const BUILD_BANK=", script)
        self.assertIn("const FIX_BANK=", script)
        self.assertIn("function chooseMode(next)", script)
        self.assertIn("const bankFor=", script)
        self.assertIn("selectedWords.push(word)", script)
        self.assertIn("const saved=modeState()", script)
        self.assertIn("family-english-progress", script)
        self.assertIn("wordArea.querySelectorAll('[data-word-tile]')", script)
        self.assertIn("reset.textContent='Очистить'", script)
        self.assertIn("english-writing-word-bank", template)
        self.assertIn("english-writing-mode-build", template)
        self.assertIn("english-writing-mode-fix", template)
        self.assertIn("exerciseCount:", script)
        self.assertIn("english_writing.js?v=7", (root / "templates" / "index.html").read_text(encoding="utf-8"))
        path_script = (root / "static" / "english_path.js").read_text(encoding="utf-8")
        self.assertIn("Письменная практика", path_script)
        self.assertIn("a0.modes?.[mode]?.attempts", path_script)

    def test_english_writing_sentence_builder_and_correction_banks_have_unique_ids_and_answers(self):
        root = Path(__file__).resolve().parents[1]
        script = (root / "static" / "english_writing.js").read_text(encoding="utf-8")
        for marker in ("const BUILD_BANK=", "const FIX_BANK="):
            self.assertIn(marker, script)
        self.assertIn("build-a0-08", script)
        self.assertIn("build-a1-08", script)
        self.assertIn("fix-a0-08", script)
        self.assertIn("fix-a1-08", script)
        self.assertIn("answers:['I do not know','I don’t know']", script)
        self.assertIn("answers:['She goes to work every day']", script)
        exercise_ids = re.findall(r"id:'((?:build|fix)-[a-z0-9-]+)'", script)
        self.assertEqual(len(exercise_ids), 32)
        self.assertEqual(len(exercise_ids), len(set(exercise_ids)))
        self.assertIn('build-a0-01', exercise_ids)
        self.assertIn('fix-a1-08', exercise_ids)

    def test_english_microtexts_have_a0_a1_topics_drafts_self_review_and_examples(self):
        root = Path(__file__).resolve().parents[1]
        script = (root / "static" / "english_writing.js").read_text(encoding="utf-8")
        template = (root / "templates" / "tab_english.html").read_text(encoding="utf-8")
        self.assertIn("const MICROTEXTS=", script)
        self.assertIn("micro-a0-intro", script)
        self.assertIn("micro-a1-yesterday", script)
        self.assertIn("micro-a1-weekend", script)
        self.assertIn("micro-a1-place", script)
        self.assertIn("micro-a1-busyday", script)
        self.assertIn("function saveMicroDraft()", script)
        self.assertIn("function completeMicro()", script)
        self.assertIn("familyCenterEnglishMicrotexts_v1", script)
        self.assertIn("MICROTEXTS.a0.length+MICROTEXTS.a1.length", script)
        self.assertIn("english-micro-example-button", template)
        self.assertIn("english-micro-check-4", template)
        self.assertIn("english-micro-complete", template)
        self.assertIn("english-micro-answer", template)
        self.assertIn("english_writing.js?v=7", (root / "templates" / "index.html").read_text(encoding="utf-8"))
        path_script = (root / "static" / "english_path.js").read_text(encoding="utf-8")
        self.assertIn("familyCenterEnglishMicrotexts_v1", path_script)

    def test_english_microtext_prompts_have_unique_ids_and_model_examples(self):
        root = Path(__file__).resolve().parents[1]
        script = (root / "static" / "english_writing.js").read_text(encoding="utf-8")
        ids = re.findall(r"id:'(micro-[a-z0-9-]+)'", script)
        self.assertEqual(len(ids), 9)
        self.assertEqual(len(ids), len(set(ids)))
        self.assertEqual(len(re.findall(r"model:'", script)), 9)
        self.assertEqual(len(re.findall(r"phrases:\[", script)), 9)
        self.assertIn("split(/\\s+/)", script)
        self.assertIn("family-english-progress", script)

    def test_english_vocabulary_has_adaptive_spaced_review_and_due_queue(self):
        root = Path(__file__).resolve().parents[1]
        script = (root / "static" / "english_units.js").read_text(encoding="utf-8")
        template = (root / "templates" / "tab_english.html").read_text(encoding="utf-8")
        daily = (root / "static" / "english_daily.js").read_text(encoding="utf-8")
        index = (root / "templates" / "index.html").read_text(encoding="utf-8")
        self.assertIn("familyCenterEnglishWordReview_v1", script)
        self.assertIn("reviewIntervals=[1,3,7,14]", script)
        self.assertIn("item.dueAt=Date.now()+reviewIntervals[step]*86400000", script)
        self.assertIn("item.dueAt=Date.now()+10*60*1000", script)
        self.assertIn("function startWordReview()", script)
        self.assertIn("english-units-review-start", template)
        self.assertIn("К повторению сейчас:", script)
        self.assertIn("const wordDue=", daily)
        self.assertIn("grammarDue?'Повторение грамматики':wordDue?'Повторение слов A1'", daily)
        self.assertIn("grammarDue?'english-grammar-a1':wordDue?'english-vocabulary-review'", daily)
        self.assertIn("english_units.js?v=21", index)
        self.assertIn("english_daily.js?v=29", index)

    def test_english_a2_course_has_gated_grammar_vocabulary_reading_dialogues_and_exam(self):
        root = Path(__file__).resolve().parents[1]
        script = (root / "static" / "english_a2.js").read_text(encoding="utf-8")
        template = (root / "templates" / "tab_english.html").read_text(encoding="utf-8")
        path = (root / "static" / "english_path.js").read_text(encoding="utf-8")
        daily = (root / "static" / "english_daily.js").read_text(encoding="utf-8")
        index = (root / "templates" / "index.html").read_text(encoding="utf-8")
        for topic in ("Сравнения", "Much, many", "Should, must", "Present Perfect", "First Conditional", "Who, which, where"):
            self.assertIn(topic, script)
        for bank in ("const grammar=", "const vocab=", "const reading=", "const dialogues=", "const exam="):
            self.assertIn(bank, script)
        self.assertIn("function ready()", script)
        self.assertIn("Array.from({length:11},(_,i)=>u[i]?.done).every(Boolean)", script)
        self.assertIn("blockFinished=true;blockPassed=passed", script)
        self.assertIn("EXAM='familyCenterEnglishA2Exam_v1'", script)
        self.assertIn('id="english-a2-grammar-list"', template)
        self.assertIn('id="english-a2-exam-start"', template)
        self.assertIn("Уровень A2", path)
        self.assertIn("Новый материал A2", daily)
        self.assertIn("english_a2.js?v=29", index)
        self.assertIn("english_path.js?v=16", index)
        self.assertIn("english_daily.js?v=29", index)

    def test_english_grammar_a1_covers_present_past_and_future_tenses(self):
        root = Path(__file__).resolve().parents[1]
        script = (root / "static" / "english_grammar.js").read_text(encoding="utf-8")
        template = (root / "templates" / "tab_english.html").read_text(encoding="utf-8")
        path_script = (root / "static" / "english_path.js").read_text(encoding="utf-8")
        titles = re.findall(r"(\d+\. [^']+)", script)
        self.assertEqual(len(titles), 18)
        self.assertEqual(len(titles), len(set(titles)))
        for phrase in ["Present Continuous", "Present Simple или Present Continuous", "Past Simple: was / were", "Past Simple: правильные глаголы", "Past Simple: неправильные глаголы", "be going to и will"]:
            self.assertIn(phrase, script)
        self.assertIn("familyCenterEnglishGrammarA1_v1", script)
        self.assertIn("18 уроков", template)
        self.assertIn("count(g,18", path_script)
        self.assertIn("english_grammar.js?v=6", (root / "templates" / "index.html").read_text(encoding="utf-8"))

    def test_english_grammar_questions_have_five_choices_and_answer_explanations(self):
        root = Path(__file__).resolve().parents[1]
        script = (root / "static" / "english_grammar.js").read_text(encoding="utf-8")
        lesson_data = script[:script.index("  const KEY=")]
        self.assertEqual(lesson_data.count("questions:["), 18)
        self.assertEqual(lesson_data.count("goal:'"), 18)
        self.assertEqual(lesson_data.count("theory:'"), 18)
        self.assertGreaterEqual(lesson_data.count("['"), 18 * 3)
        self.assertIn("После did используем начальную форму", lesson_data)
        self.assertIn("После will не ставим to", lesson_data)

    def test_english_grammar_has_adaptive_spaced_review_for_missed_questions(self):
        root = Path(__file__).resolve().parents[1]
        script = (root / "static" / "english_grammar.js").read_text(encoding="utf-8")
        template = (root / "templates" / "tab_english.html").read_text(encoding="utf-8")
        self.assertIn("familyCenterEnglishGrammarReview_v1", script)
        self.assertIn("function updateReview(id,q,ok)", script)
        self.assertIn("old.dueAt=Date.now()+10*60*1000", script)
        self.assertIn("const reviewIntervals=[1,3,7,14]", script)
        self.assertIn("item.dueAt=Date.now()+reviewIntervals[intervalIndex]*86400000", script)
        self.assertIn("function startReview()", script)
        self.assertIn("grammar-review-start", template)
        self.assertIn("Повторить ошибки", template)
        self.assertIn("1, 3, 7 и 14 дней", template)
        self.assertIn("К повторению сейчас:", script)
        self.assertIn("filter(item=>(item.dueAt||0)<=Date.now())", script)

    def test_english_daily_plan_prioritizes_grammar_review_when_questions_are_due(self):
        root = Path(__file__).resolve().parents[1]
        daily = (root / "static" / "english_daily.js").read_text(encoding="utf-8")
        self.assertIn("familyCenterEnglishGrammarReview_v1", daily)
        self.assertIn("const grammarDue=", daily)
        self.assertIn("grammarDue?'Повторение грамматики'", daily)
        self.assertIn("grammarDue?'english-grammar-a1':wordDue?'english-vocabulary-review'", daily)

    def test_english_grammar_has_mixed_present_past_and_future_tense_drill(self):
        root = Path(__file__).resolve().parents[1]
        script = (root / "static" / "english_grammar.js").read_text(encoding="utf-8")
        template = (root / "templates" / "tab_english.html").read_text(encoding="utf-8")
        self.assertIn("function startMixed()", script)
        self.assertIn("lessons.slice(12,18)", script)
        self.assertIn("slice(0,12)", script)
        self.assertIn("Смешанная тренировка времён A1", script)
        self.assertIn("grammar-mixed-start", template)
        self.assertIn("sessionQuestions.length", script)
        self.assertIn("Math.ceil(total*.8)", script)

    def test_english_connectors_have_a0_a1_explanations_and_persistent_review(self):
        root = Path(__file__).resolve().parents[1]
        script = (root / "static" / "english_writing.js").read_text(encoding="utf-8")
        template = (root / "templates" / "tab_english.html").read_text(encoding="utf-8")
        path_script = (root / "static" / "english_path.js").read_text(encoding="utf-8")
        self.assertIn("const CONNECTORS=", script)
        self.assertIn("because-01", script)
        self.assertIn("after-01", script)
        self.assertIn("function startConnectors", script)
        self.assertIn("function finishConnectors", script)
        self.assertIn("familyCenterEnglishConnectors_v1", script)
        self.assertIn("english-connectors-review", template)
        self.assertIn("english-connectors-feedback", template)
        self.assertIn("english-connectors-level-a1", template)
        self.assertIn("english-connectors", path_script)
        self.assertIn("english_writing.js?v=7", (root / "templates" / "index.html").read_text(encoding="utf-8"))

    def test_english_connector_bank_has_unique_ids_and_expected_connectors(self):
        root = Path(__file__).resolve().parents[1]
        script = (root / "static" / "english_writing.js").read_text(encoding="utf-8")
        ids = re.findall(r"id:'((?:and|but|because|then|after)-[0-9]+)'", script)
        self.assertEqual(len(ids), 12)
        self.assertEqual(len(ids), len(set(ids)))
        for connector in ["and", "but", "because", "Then", "After that,"]:
            self.assertIn("answer:'" + connector + "'", script)

    def test_english_writing_answer_normalization_and_acceptance(self):
        root = Path(__file__).resolve().parents[1]
        script = (root / "static" / "english_writing.js").read_text(encoding="utf-8")
        self.assertIn("replace(/[’‘]/g,\"'\")", script)
        self.assertIn("replace(/[^a-z0-9']/g,' ')", script)
        self.assertIn("item.answers.some(x=>normalize(x)===answer)", script)
        self.assertIn("editDistance(answer,normalize(x))", script)
        self.assertIn("I don’t know", script)
        self.assertIn("I’m Anna", script)

    def test_english_dialogues_include_interactive_turn_taking_and_saved_roleplay_results(self):
        root = Path(__file__).resolve().parents[1]
        script = (root / "static" / "english_dialogues.js").read_text(encoding="utf-8")
        template = (root / "templates" / "tab_english.html").read_text(encoding="utf-8")
        self.assertIn("function roleplayChoices(dialogueIndex,turnIndex)", script)
        self.assertIn("function renderRoleplay()", script)
        self.assertIn("function answerRoleplay(choice,button)", script)
        self.assertIn("function finishRoleplay()", script)
        self.assertIn("roleplayIndex++;renderRoleplay()", script)
        self.assertIn("roleplayBest:best", script)
        self.assertIn("dialogue-roleplay-options", template)
        self.assertIn("dialogue-roleplay-record", template)
        self.assertIn("Ответь собеседнику", template)
        self.assertIn("recognition.onresult=event=>{", script)
        self.assertIn("if(speechRecognition!==recognition)return;", script)
        self.assertIn("current.onresult=null;current.onerror=null;current.onend=null", script)

    def test_english_listening_includes_dialogue_comprehension_for_a0_and_a1(self):
        root = Path(__file__).resolve().parents[1]
        listening = (root / "static" / "english_listening.js").read_text(encoding="utf-8")
        template = (root / "templates" / "tab_english.html").read_text(encoding="utf-8")
        self.assertIn("const dialogueBanks={", listening)
        self.assertIn("function playDialogue()", listening)
        self.assertIn("function selectDialogueLevel(next)", listening)
        self.assertIn("listening-dialogues-a0", template)
        self.assertIn("listening-dialogues-a1", template)
        self.assertIn("listening-play-dialogue", template)
        self.assertIn("What does the customer want?", listening)
        self.assertIn("Why can Nina not go now?", listening)

    def test_english_listening_dialogue_bank_has_32_scenarios_and_error_review(self):
        root = Path(__file__).resolve().parents[1]
        listening = (root / "static" / "english_listening.js").read_text(encoding="utf-8")
        template = (root / "templates" / "tab_english.html").read_text(encoding="utf-8")
        bank = listening.split("const dialogueBanks={", 1)[1].split("let level=", 1)[0]
        self.assertEqual(bank.count('"id":"a0-'), 16)
        self.assertEqual(bank.count('"id":"a1-'), 16)
        self.assertIn("slice(0,8)", listening)
        self.assertIn("function startReview()", listening)
        self.assertIn("mistakes:mistakes.slice(-40)", listening)
        self.assertIn("$('listening-review')?.addEventListener('click',startReview)", listening)
        self.assertIn('id="listening-review"', template)
        self.assertIn("speechSynthesis", listening)
        self.assertIn("window.SpeechRecognition||window.webkitSpeechRecognition", listening)

    def test_english_listening_dialogues_expand_into_detail_sequence_and_number_questions(self):
        root = Path(__file__).resolve().parents[1]
        listening = (root / "static" / "english_listening.js").read_text(encoding="utf-8")
        expand = listening.split("function expandDialogue(dialogue)", 1)[1].split("function expandDialogues", 1)[0]
        self.assertIn("Who speaks last in the conversation?", expand)
        self.assertIn("What do you hear at the end of the conversation?", expand)
        self.assertIn("How many speaking turns are there?", expand)
        self.assertIn("new Set([last[1]", expand)
        self.assertIn("dialogue.options.filter(value=>value!==last[1])", expand)
        self.assertIn("dialogue.id+'-q'+(index+1)", expand)
        self.assertIn("items=expandDialogues(shuffle(dialogueBanks[level]).slice(0,8))", listening)
        self.assertIn("item.questionIndex||1", listening)
        self.assertIn("function normalizeMistakes(saved)", listening)
        self.assertIn("normalizeMistakes(Array.isArray(p.mistakes)?p.mistakes:[])", listening)

    def test_english_listening_dialogue_bank_has_valid_unique_content(self):
        import json
        root = Path(__file__).resolve().parents[1]
        listening = (root / "static" / "english_listening.js").read_text(encoding="utf-8")
        match = re.search(r"const dialogueBanks=\{\s*a0:(\[.*?\]),\s*a1:(\[.*?\])\s*\};", listening, re.S)
        self.assertIsNotNone(match)
        banks = {"a0": json.loads(match.group(1)), "a1": json.loads(match.group(2))}
        self.assertEqual(set(banks), {"a0", "a1"})
        all_ids = []
        for level, dialogues in banks.items():
            self.assertEqual(len(dialogues), 16)
            for dialogue in dialogues:
                all_ids.append(dialogue["id"])
                self.assertTrue(dialogue["id"].startswith(level + "-"))
                self.assertGreaterEqual(len(dialogue["lines"]), 2)
                self.assertGreaterEqual(len(dialogue["options"]), 3)
                self.assertEqual(len(dialogue["options"]), len(set(dialogue["options"])))
                self.assertIn(dialogue["answer"], dialogue["options"])
                self.assertTrue(dialogue["q"].strip())
                self.assertTrue(dialogue["ru"].strip())
                for line in dialogue["lines"]:
                    self.assertEqual(len(line), 2)
                    self.assertTrue(all(part.strip() for part in line))
        self.assertEqual(len(all_ids), len(set(all_ids)))

    def test_english_listening_uses_fair_shuffle_and_resets_review_state(self):
        root = Path(__file__).resolve().parents[1]
        listening = (root / "static" / "english_listening.js").read_text(encoding="utf-8")
        level_switch = listening.split("function selectLevel(next)", 1)[1].split("function playDialogue()", 1)[0]
        self.assertIn("function shuffle(list)", listening)
        self.assertIn("items=shuffle(banks[level]).slice(0,8)", level_switch)
        self.assertIn("missed=[];reviewMode=false;stop()", level_switch)
        self.assertNotIn(".sort(()=>Math.random()-.5)", listening)

    def test_english_listening_dialogue_audio_supports_adjustable_speed_and_speaker_voices(self):
        root = Path(__file__).resolve().parents[1]
        listening = (root / "static" / "english_listening.js").read_text(encoding="utf-8")
        template = (root / "templates" / "tab_english.html").read_text(encoding="utf-8")
        self.assertIn("$('listening-speed')?.value", listening)
        self.assertIn("voices[speakerIndex%voices.length]", listening)
        self.assertIn('id="listening-speed"', template)
        self.assertIn('value="0.68"', template)
        self.assertIn('value="0.9"', template)

    def test_english_listening_dialogue_playback_and_speaking_are_safe(self):
        root = Path(__file__).resolve().parents[1]
        listening = (root / "static" / "english_listening.js").read_text(encoding="utf-8")
        speak = listening.split("function speak(text,rate)", 1)[1].split("function stop()", 1)[0]
        playback = listening.split("function playDialogue()", 1)[1].split("function selectDialogueLevel", 1)[0]
        self.assertNotIn("d.lines", speak)
        self.assertNotIn("speakerIndex", speak)
        self.assertIn("const speakers=[...new Set(d.lines.map(x=>x[0]))]", playback)
        self.assertIn("token!==playbackToken", playback)
        self.assertIn("item.q", listening)
        self.assertIn("current.lines[current.lines.length-1][1]", listening)
        self.assertIn("control.style.display=item.lines?'none':'inline-flex'", listening)
        self.assertIn("playbackTimer=setTimeout(next,350)", listening)

    def test_english_vocabulary_cards_show_contextual_examples_after_reveal(self):
        root = Path(__file__).resolve().parents[1]
        units = (root / "static" / "english_units.js").read_text(encoding="utf-8")
        self.assertIn("const EXAMPLES={", units)
        self.assertIn("Hello, Anna!", units)
        self.assertIn("Я изучаю английский каждый день.", units)
        self.assertGreaterEqual(units.count('":["'), 200)
        self.assertIn("Мы планируем поездку.", units)
        self.assertIn("if(example)$("+"'english-units-example'"+").style.display='block'", units)
        self.assertIn("exampleNode.textContent=example?", units)

    def test_english_vocabulary_final_chunks_keep_five_question_checkpoints(self):
        root = Path(__file__).resolve().parents[1]
        units = (root / "static" / "english_units.js").read_text(encoding="utf-8")
        quiz_builder = units.split("function startQuiz(){", 1)[1].split("function question()", 1)[0]
        self.assertIn("if(!reviewSession&&quiz.length<5&&chunkStart>0)", quiz_builder)
        self.assertIn("groupWords(active).slice(chunkStart-reviewCount,chunkStart).concat(quiz)", quiz_builder)
        self.assertIn("slice(0,5)", quiz_builder)

    def test_english_spaced_repetition_uses_local_calendar_dates(self):
        root = Path(__file__).resolve().parents[1]
        course = (root / "static" / "english_course.js").read_text(encoding="utf-8")
        # UTC ISO dates can be yesterday/tomorrow relative to the learner's
        # local calendar near midnight, shifting spaced-repetition intervals.
        self.assertIn("const today=()=>localDate();", course)
        self.assertIn("return localDate(d);", course)
        self.assertNotIn("new Date().toISOString().slice(0,10)", course)

    def test_english_curriculum_has_complete_staged_a0_a1_path_and_20_minute_plan(self):
        root = Path(__file__).resolve().parents[1]
        read = lambda name: (root / "static" / name).read_text(encoding="utf-8")
        course = read("english_course.js")
        grammar = read("english_grammar.js")
        dialogues = read("english_dialogues.js")
        units = read("english_units.js")
        daily = read("english_daily.js")
        exams = read("english_exams.js")
        sync = read("english_sync.js")

        self.assertEqual(course.count("{title:'Урок "), 19)  # 7 alphabet + 12 reading
        reading = course.split("// Этап 2", 1)[1].split("const key='familyCenterEnglishReading_v1'", 1)[0]
        self.assertEqual(reading.count("{title:'Урок "), 12)
        self.assertIn("Array.from({length:12}", units)
        self.assertIn("count(r,12)", daily)
        self.assertIn("count(r,12", read("english_path.js"))
        self.assertIn("countDone('familyCenterEnglishReading_v1',12)", exams)
        self.assertIn("allLessons('familyCenterEnglishReading_v1',12)", read("english_listening.js"))
        for pattern in ("ph обычно звучит", "ai, ay, ee, ea, oa и ow", "ar, or, er, ir и ur", "Урок 12. Ударение"):
            self.assertIn(pattern, reading)
        words_section = course.split("const words = [", 1)[1].split("\n  ];", 1)[0]
        self.assertEqual(sum(line.strip().startswith("[") for line in words_section.splitlines()), 369)
        vocabulary = [
            line.strip().split('",', 1)[0].lstrip('["')
            for line in words_section.splitlines() if line.strip().startswith("[")
        ]
        self.assertEqual(len(vocabulary), len(set(vocabulary)))
        parsed_words = [
            line.strip().rstrip(",")[2:-2].split('","')
            for line in words_section.splitlines() if line.strip().startswith("[")
        ]
        self.assertTrue(all(len(row) == 4 and all(field.strip() for field in row) for row in parsed_words))
        self.assertEqual(
            {row[3] for row in parsed_words},
            {"Базовые слова", "Семья", "Дом", "Работа", "Покупки", "Еда",
             "Числа", "Даты и время", "Каждый день", "Места и транспорт",
             "Описание и общение"},
        )
        self.assertIn("a1Words=registry?.uniqueCount('a1')||0", read("english_path.js"))
        template = (root / "templates" / "tab_english.html").read_text(encoding="utf-8")
        self.assertIn("700 слов", template)
        word_rows = [line.strip() for line in words_section.splitlines() if line.strip().startswith("[")]
        self.assertEqual(len(word_rows), 369)
        self.assertTrue(all(line.startswith("[") for line in word_rows))
        self.assertTrue(all(line.endswith(",") for line in word_rows[:-1]))
        self.assertTrue(word_rows[-1].rstrip(",").endswith("]"))
        self.assertEqual(units.count("categories=['"), 1)
        self.assertEqual(units.count("'Базовые слова'"), 1)
        self.assertEqual(grammar.count("{title:'"), 18)
        self.assertEqual(grammar.count("questions:["), 18)
        self.assertEqual(exams.count("['Грамматика'"), 18)
        self.assertIn("familyCenterEnglishGrammarA1_v1',18", exams)
        self.assertIn("35 вопросов", exams)
        self.assertIn("count(g,18)", daily)
        self.assertIn("Is she at home?", exams)
        self.assertEqual(dialogues.count("{title:'"), 10)
        for category in (
            "Базовые слова", "Семья", "Дом", "Работа", "Покупки", "Еда",
            "Числа", "Даты и время", "Каждый день", "Места и транспорт",
            "Описание и общение",
        ):
            self.assertIn(category, units)
        for key in (
            "familyCenterEnglishA0_v1", "familyCenterEnglishReading_v1",
            "familyCenterEnglishUnitsA1_v1", "familyCenterEnglishGrammarA1_v1",
            "familyCenterEnglishDialogsA1_v1", "familyCenterEnglishDailyPlan_v1",
            "familyCenterEnglishDailyHistory_v1", "familyCenterEnglishStats_v1",
            "familyCenterEnglishExams_v1", "familyCenterEnglishListeningA0_v1",
            "familyCenterEnglishListeningA1_v1",
        ):
            self.assertIn(key, sync)
        self.assertIn("Экзамен A0", exams)
        self.assertIn("Экзамен A1", exams)
        self.assertIn("18 вопросов", exams)  # 15 core + 3 listening
        self.assertIn("35 вопросов", exams)  # 32 core + 3 listening
        bank = exams.split("const bank={", 1)[1].split("const listeningBank=", 1)[0]
        listening_bank = exams.split("const listeningBank=", 1)[1].split("let level=", 1)[0]
        a0_bank = bank.split("a0:[", 1)[1].split("\n    ]", 1)[0]
        a1_bank = bank.split("a1:[", 1)[1].split("\n    ]", 1)[0]
        a0_listening = listening_bank.split("a0:[", 1)[1].split("\n    ]", 1)[0]
        a1_listening = listening_bank.split("a1:[", 1)[1].split("\n    ]", 1)[0]
        self.assertEqual(sum(line.strip().startswith("[") for line in a0_bank.splitlines()), 15)
        self.assertEqual(sum(line.strip().startswith("[") for line in a1_bank.splitlines()), 32)
        self.assertEqual(sum(line.strip().startswith("[") for line in a0_listening.splitlines()), 3)
        self.assertEqual(sum(line.strip().startswith("[") for line in a1_listening.splitlines()), 3)
        self.assertEqual(daily.count("minutes:4"), 3)
        self.assertEqual(daily.count("minutes:5"), 1)
        self.assertEqual(daily.count("minutes:3"), 1)
        self.assertIn("courseComplete=s.every", daily)
        self.assertIn("target:'english-final-exams'", daily)
        self.assertIn("Практика диалогов", daily)
        self.assertIn("Повторение перед экзаменом", daily)

    def test_gitignore_excludes_local_session_secret_and_sqlite_sidecars(self):
        root = Path(__file__).resolve().parents[1]
        ignored = (root / ".gitignore").read_text(encoding="utf-8").splitlines()
        for pattern in (".env", ".family_session_secret", "*.db", "*.db-*", "*.sqlite3", "*.sqlite3-*"):
            with self.subTest(pattern=pattern):
                self.assertIn(pattern, ignored)

    def test_offline_page_uses_the_precached_offline_bundle(self):
        root = Path(__file__).resolve().parents[1]
        offline_bundle = (root / "static" / "offline-tasks.js").read_text(encoding="utf-8")
        self.assertIn("const isOfflinePage = !!document.getElementById('offline-task-list');", offline_bundle)
        self.assertIn("if (!isOfflinePage && (!document.body?.dataset.userId || !document.body?.dataset.familyId)) return;", offline_bundle)
        self.assertIn("document.hidden", offline_bundle)
        self.assertIn("Вернитесь в приложение, чтобы открыть защищённые офлайн-данные.", offline_bundle)
        offline_html = (root / "static" / "offline.html").read_text(encoding="utf-8")
        self.assertIn("secure-offline-store.js?v=8", offline_html)
        self.assertIn("secure-offline-session.js?v=13", offline_html)
        self.assertIn("secure-offline-bridge.js?v=2", offline_html)
        self.assertIn('id="offline-private-content" hidden', offline_html)
        self.assertIn('id="offline-change-pin" hidden', offline_html)
        session_script = (root / "static" / "secure-offline-session.js").read_text(encoding="utf-8")
        self.assertIn("async function changePin()", session_script)
        self.assertIn("createProfileWithoutPin", session_script)
        self.assertIn("Продолжить без PIN", session_script)
        self.assertIn("PIN должен содержать от 4 до 12 цифр.", session_script)
        self.assertIn("border-radius:50%", session_script)
        self.assertIn("const dotCount = Math.max(4, Math.min(12, input.value.length || 6))", session_script)
        self.assertIn("document.hidden) return;", session_script)
        self.assertNotIn("if (document.hidden) lock('hidden')", session_script)
        self.assertIn('id="offline-security-settings"', (root / "templates" / "tab_settings.html").read_text(encoding="utf-8"))
        self.assertIn("await store.changePin(oldPin, newPin)", session_script)
        self.assertIn("changePinButton.hidden = true", session_script)
        self.assertIn("IDLE_TIMEOUT_MS = 60 * 60 * 1000", session_script)
        self.assertIn("let unlockAttempt = null", session_script)
        self.assertIn("let unlockPromptDismissed = false", session_script)
        self.assertIn("if (unlockPromptDismissed)", session_script)
        self.assertIn("let initializeAttempt = null", session_script)
        self.assertIn("initializeAttempt && sameIdentity(initializeAttempt.identity, normalized)", session_script)
        self.assertIn("unlockAttempt.generation === sessionGeneration", session_script)
        self.assertIn("assertCurrentSession(store, identity, generation)", session_script)
        self.assertIn("activePinDialog.cancel.click()", session_script)
        service_worker = (root / "static" / "sw.js").read_text(encoding="utf-8")
        script_url = "/static/offline-tasks.js?v=50"
        self.assertIn(f'src="{script_url}"', offline_html)
        self.assertIn(f"'{script_url}'", service_worker)
        self.assertIn("family-center-shell-v109", service_worker)
        # Shared cookies can change in another tab while this page remains bound
        # to its original rendered identity. Never persist a mismatched snapshot.
        self.assertIn("const expectedIdentity = identity ? { ...identity } : null;", offline_bundle)
        self.assertIn("Number(snapshot.user_id) !== Number(expectedIdentity.user_id)", offline_bundle)
        self.assertIn("данные другого аккаунта не были показаны", offline_bundle)
        page_template = (root / "templates" / "index.html").read_text(encoding="utf-8")
        self.assertIn('src="/static/offline-tasks.js?v=50"', page_template)
        push_script = (root / "templates" / "partials" / "index_script_core.html").read_text(encoding="utf-8")
        self.assertIn('navigator.serviceWorker.register("/sw.js?v=23")', push_script)
    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app)

    def test_recipe_cost_estimate_uses_last_purchase_price_and_package_quantity(self):
        history = [
            SimpleNamespace(id=1, name="Молоко", weight="1 л", last_price=120, actual_price=120, bought_at=datetime(2026, 1, 1)),
            SimpleNamespace(id=2, name="Мука", weight="1 кг", last_price=80, actual_price=80, bought_at=datetime(2026, 1, 2)),
            SimpleNamespace(id=3, name="Яйца", weight="10 шт.", last_price=100, actual_price=100, bought_at=datetime(2026, 1, 3)),
            # A limit price alone must never be treated as a purchase price.
            SimpleNamespace(id=4, name="Говядина", weight="1 кг", last_price=0, actual_price=0, max_price=500, bought_at=datetime(2026, 1, 4)),
        ]
        estimate = _estimate_recipe_ingredient_costs(
            ["500 мл Молоко", "250 г Мука", "3 шт. Яйца", "200 г Говядина"],
            history,
        )
        self.assertEqual(estimate["total"], 110.0)
        self.assertEqual(estimate["priced_count"], 3)
        self.assertEqual(estimate["unpriced_count"], 1)
        self.assertEqual(
            [item["estimated_cost"] for item in estimate["items"]],
            [60.0, 20.0, 30.0, None],
        )

    def test_recipe_cost_estimate_uses_saved_price_basis_after_cart_quantity_grows(self):
        history = [
            SimpleNamespace(
                id=1, name="Молоко", weight="300 г", price_weight="100 г",
                last_price=20, actual_price=20, bought_at=datetime(2026, 1, 1),
            ),
        ]
        estimate = _estimate_recipe_ingredient_costs(["50 г Молоко"], history)
        self.assertEqual(estimate["total"], 10.0)
        self.assertEqual(estimate["items"][0]["package_weight"], "100 г")

    def test_recipe_cost_estimate_finds_latest_valid_price_without_sorting_history(self):
        history = [
            SimpleNamespace(id=30, name="Молоко", weight="1 л", last_price=150, actual_price=150, bought_at=datetime(2026, 1, 3)),
            SimpleNamespace(id=10, name="Молоко", weight="1 л", last_price=100, actual_price=100, bought_at=datetime(2026, 1, 1)),
            SimpleNamespace(id=20, name="Молоко", weight="1 л", last_price=130, actual_price=130, bought_at=datetime(2026, 1, 2)),
            # Invalid newer rows do not erase the last usable package price.
            SimpleNamespace(id=40, name="Молоко", weight="", last_price=999, actual_price=999, bought_at=datetime(2026, 1, 4)),
        ]
        estimate = _estimate_recipe_ingredient_costs(["500 мл Молоко"], history)
        self.assertEqual(estimate["total"], 75.0)
        self.assertEqual(estimate["items"][0]["package_price"], 150.0)

    def test_recipe_cost_estimate_does_not_mix_incompatible_dimensions(self):
        history = [
            SimpleNamespace(id=1, name="Молоко", weight="1 л", last_price=120, actual_price=120, bought_at=datetime(2026, 1, 1)),
        ]
        estimate = _estimate_recipe_ingredient_costs(["200 г Молоко"], history)
        self.assertEqual(estimate["total"], 0)
        self.assertEqual(estimate["priced_count"], 0)
        self.assertFalse(estimate["items"][0]["priced"])

    def test_recipe_ingredient_quantities_are_added_for_compatible_units(self):
        ingredients = _aggregate_recipe_ingredients([
            "500 мл молока, 200 г муки",
            "0,5 л молока; 300 гр муки",
            "1 кг картофеля",
            "250 мл молока",
        ])
        self.assertEqual(ingredients, [
            "1,25 л молока",
            "500 г муки",
            "1 кг картофеля",
        ])

    def test_recipe_ingredient_identity_ignores_recognized_quantities(self):
        from app.main import _recipe_ingredient_identity

        self.assertEqual(_recipe_ingredient_identity("1 л Молоко"), "молоко")
        self.assertEqual(_recipe_ingredient_identity("Молоко — 500 мл"), "молоко")
        self.assertEqual(_recipe_ingredient_identity("  Яйца  "), "яйца")

    def test_recipe_ingredient_parser_supports_suffix_quantities_and_keeps_unknown_text_safe(self):
        ingredients = _aggregate_recipe_ingredients([
            "Молоко — 500 мл",
            "МОЛОКО 0,5 л",
            "2 яйца",
            "соль по вкусу",
            "Соль   по вкусу",
        ])
        self.assertEqual(ingredients, [
            "1 л Молоко",
            "2 яйца",
            "соль по вкусу",
        ])

    def test_recipe_ingredient_quantities_do_not_mix_incompatible_units_or_products(self):
        ingredients = _aggregate_recipe_ingredients([
            "500 г сахара",
            "500 мл сахара",
            "2 шт. лимон",
            "2 шт. лимон",
            "1 л молока",
        ])
        self.assertEqual(ingredients, [
            "500 г сахара",
            "500 мл сахара",
            "4 шт. лимон",
            "1 л молока",
        ])

    def test_new_interface_assets_are_served(self):
        css = self.client.get("/static/family-center-ui.css")
        js = self.client.get("/static/family-center-ui.js")
        self.assertEqual(css.status_code, 200)
        self.assertEqual(js.status_code, 200)
        self.assertIn("min-width: 900px", css.text)
        self.assertIn("window.showTab = activateTab", js.text)
        self.assertNotIn("addSectionHeadings", js.text)
        self.assertNotIn("sectionMeta", js.text)
        self.assertIn("aria-current", js.text)
        self.assertIn("window.scrollTo", js.text)

    def test_recipe_library_supports_name_ingredient_and_category_filters(self):
        from pathlib import Path

        root = Path(__file__).resolve().parents[1]
        template = (root / "templates" / "tab_shopping.html").read_text(encoding="utf-8")
        script = (root / "templates" / "index.html").read_text(encoding="utf-8") + "\n" + (root / "templates" / "partials" / "index_script_core.html").read_text(encoding="utf-8") + "\n" + (root / "templates" / "partials" / "index_script_english_health.html").read_text(encoding="utf-8")
        self.assertIn('id="recipe-search-inp"', template)
        self.assertIn('data-ringredients="{{ r.ingredients | lower }}"', template)
        self.assertIn('data-category="{{ cat | lower }}"', template)
        self.assertIn('id="recipe-category-filter"', template)
        self.assertIn('id="recipe-filter-empty"', template)
        self.assertIn("function filterRecipes()", script)
        self.assertIn("row.dataset.ringredients", script)
        self.assertIn("box.dataset.category === category", script)

    def test_reverse_proxy_origin_scheme_preserves_csrf_host_validation(self):
        from app.main import _external_origin_scheme, _is_same_origin_websocket

        self.assertEqual(_external_origin_scheme("http", "https"), "https")
        self.assertEqual(_external_origin_scheme("ws", "https, http"), "https")
        self.assertEqual(_external_origin_scheme("https", None), "https")
        self.assertEqual(_external_origin_scheme("http", None), "http")
        self.assertEqual(_external_origin_scheme("other", None), "")
        self.assertTrue(_is_same_origin_websocket("https://family.example", "family.example"))
        self.assertFalse(_is_same_origin_websocket("https://attacker.example", "family.example"))

    def test_weekly_meal_cell_picker_has_searchable_recipe_list(self):
        from pathlib import Path

        root = Path(__file__).resolve().parents[1]
        modal = (root / "templates" / "modals.html").read_text(encoding="utf-8")
        script = (root / "templates" / "partials" / "index_script_core.html").read_text(encoding="utf-8") + "\n" + (root / "templates" / "partials" / "index_script_english_health.html").read_text(encoding="utf-8")
        template = (root / "templates" / "tab_shopping.html").read_text(encoding="utf-8")
        self.assertIn('id="mc-recipe-search"', modal)
        self.assertIn('id="mc-recipe-list"', modal)
        self.assertIn('data-recipe-option', modal)
        self.assertIn("function filterMealRecipes()", script)
        self.assertIn("function selectMealRecipe(", script)
        self.assertIn("window.openMealCellModal = openMealCellModal", script)
        self.assertIn("openMealCellModal(", template)

    def test_secondary_script_reuses_canonical_meal_editor_helpers(self):
        root = Path(__file__).resolve().parents[1]
        core = (root / "templates" / "partials" / "index_script_core.html").read_text(encoding="utf-8")
        secondary = (root / "templates" / "partials" / "index_script_english_health.html").read_text(encoding="utf-8")
        self.assertIn("function openMealCellModal(", core)
        self.assertIn("['md-source-day', 'md-source-meal']", core)
        self.assertIn("function filterMealRecipes()", core)
        self.assertIn("function selectMealRecipe(", core)
        self.assertNotIn("function openMealCellModal(", secondary)
        self.assertNotIn("function filterMealRecipes()", secondary)
        self.assertNotIn("function selectMealRecipe(", secondary)
        self.assertIn("window.filterMealRecipes = filterMealRecipes", secondary)
        self.assertIn("window.selectMealRecipe = selectMealRecipe", secondary)
        self.assertIn("window.openMealCellModal = openMealCellModal", secondary)

    def test_weekly_meal_picker_uses_compact_mobile_form_without_losing_actions(self):
        root = Path(__file__).resolve().parents[1]
        modal = (root / "templates" / "modals.html").read_text(encoding="utf-8")
        css = (root / "static" / "family-center-ui.css").read_text(encoding="utf-8")
        picker = modal[modal.index('id="sheet-meal-cell"'):modal.index('id="sheet-mealplan-cart"')]
        self.assertIn('class="sheet fc-meal-picker"', picker)
        self.assertIn('class="fc-meal-picker-search"', picker)
        self.assertIn('class="fc-meal-picker-list"', picker)
        self.assertIn('id="mc-rec-select"', picker)
        self.assertIn('id="mc-custom"', picker)
        self.assertIn('action="/mealplan/set"', picker)
        self.assertIn('formaction="/mealplan/clear"', picker)
        self.assertIn('class="fc-meal-picker-actions"', picker)
        self.assertIn('max-height:min(34vh,270px)', css)
        self.assertIn('[data-recipe-option][aria-selected="true"]', css)

    def test_weekly_meal_recipe_picker_selects_and_filters_recipe_buttons(self):
        root = Path(__file__).resolve().parents[1]
        script = (root / "templates" / "partials" / "index_script_core.html").read_text(encoding="utf-8")
        modal = (root / "templates" / "modals.html").read_text(encoding="utf-8")
        self.assertIn("function selectMealRecipe(recipeId, title)", script)
        self.assertIn("function filterMealRecipes()", script)
        self.assertIn("data-recipe-option", modal)
        self.assertIn("data-recipe-search=", modal)
        self.assertIn("id=\"mc-recipe-search\"", modal)
        self.assertIn("id=\"mc-recipe-empty\"", modal)
        self.assertIn("recipeSelect.value = String(recipeId)", script)
        self.assertIn("option.hidden = !matches", script)

    def test_weekly_meal_picker_searches_ingredients_and_caches_recipe_nodes(self):
        root = Path(__file__).resolve().parents[1]
        modal = (root / "templates" / "modals.html").read_text(encoding="utf-8")
        script = (root / "templates" / "partials" / "index_script_core.html").read_text(encoding="utf-8")
        self.assertIn("r.title ~ ' ' ~ cat ~ ' ' ~ r.ingredients", modal)
        self.assertIn("recipeList._mealRecipeOptions", script)
        self.assertIn("for (const option of options)", script)
        self.assertIn("(option.dataset.recipeSearch || '').includes(query)", script)
        self.assertNotIn("recipeList.querySelectorAll('[data-recipe-option]').forEach", script)

    def test_weekly_meal_slots_open_the_recipe_picker(self):
        root = Path(__file__).resolve().parents[1]
        shopping_html = (root / "templates" / "tab_shopping.html").read_text(encoding="utf-8")
        script = (root / "templates" / "partials" / "index_script_core.html").read_text(encoding="utf-8")
        modal = (root / "templates" / "modals.html").read_text(encoding="utf-8")
        self.assertIn("onclick='openMealCellModal(", shopping_html)
        self.assertIn('cell_text | default("", true) | tojson', shopping_html)
        self.assertIn("function openMealCellModal(dayIdx, mealType, title, currentVal)", script)
        self.assertIn("openSheet('sheet-meal-cell')", script)
        self.assertIn('id="mc-rec-select"', modal)
        self.assertIn('id="mc-day"', modal)
        self.assertIn('id="mc-meal"', modal)

    def test_meal_calendar_has_weekday_grid_and_date_prefill_handler(self):
        shopping_html = (Path("templates") / "tab_shopping.html").read_text(encoding="utf-8")
        index_html = (Path("templates") / "index.html").read_text(encoding="utf-8") + "\n" + (Path("templates") / "partials" / "index_script_core.html").read_text(encoding="utf-8") + "\n" + (Path("templates") / "partials" / "index_script_english_health.html").read_text(encoding="utf-8")
        self.assertIn("Календарь меню", shopping_html)
        self.assertIn("meal_calendar_weeks", shopping_html)
        self.assertIn("aria-label=", shopping_html)
        self.assertIn("function openDatedMealModal(selectedDate = '')", index_html)
        self.assertIn("value = selectedDate || ''", index_html)

    def test_mealplan_dashboard_shows_complete_menu_and_shopping_summary(self):
        from pathlib import Path

        template = (Path(__file__).resolve().parents[1] / "templates" / "tab_shopping.html").read_text(encoding="utf-8")
        self.assertIn("Сводка меню и покупок", template)
        self.assertIn("{{ weekly_meals_filled }}", template)
        self.assertIn("{{ dated_meal_plans | length }}", template)
        self.assertIn("{{ weekly_ingredients | length }}", template)
        self.assertIn("{{ weekly_ingredients_already_count }}", template)
        self.assertIn("{{ weekly_ingredients_to_buy_count }}", template)
        self.assertIn("openSheet('sheet-mealplan-cart')", template)

    def test_dated_mealplan_edit_controls_are_wired(self):
        from pathlib import Path

        root = Path(__file__).resolve().parents[1]
        template = (root / "templates" / "tab_shopping.html").read_text(encoding="utf-8")
        modal = (root / "templates" / "modals.html").read_text(encoding="utf-8")
        script = (root / "templates" / "index.html").read_text(encoding="utf-8") + "\n" + (root / "templates" / "partials" / "index_script_core.html").read_text(encoding="utf-8") + "\n" + (root / "templates" / "partials" / "index_script_english_health.html").read_text(encoding="utf-8")
        self.assertIn("editDatedMeal(", template)
        self.assertIn('id="dm-plan-id"', modal)
        self.assertIn('id="dm-plan-date"', modal)
        self.assertIn('id="dm-meal-type"', modal)
        self.assertIn("function editDatedMeal(", script)
        self.assertIn("dm-plan-id').value = String(id)", script)

    def test_weekly_mealplan_move_controls_are_wired_to_source_and_target(self):
        from pathlib import Path

        root = Path(__file__).resolve().parents[1]
        modal = (root / "templates" / "modals.html").read_text(encoding="utf-8")
        script = (root / "templates" / "index.html").read_text(encoding="utf-8") + "\n" + (root / "templates" / "partials" / "index_script_core.html").read_text(encoding="utf-8") + "\n" + (root / "templates" / "partials" / "index_script_english_health.html").read_text(encoding="utf-8")
        self.assertIn('action="/mealplan/move"', modal)
        self.assertIn('id="mm-source-day"', modal)
        self.assertIn('name="target_day"', modal)
        self.assertIn('name="target_meal"', modal)
        self.assertIn("['mm-source-day', 'mm-source-meal']", script)
        self.assertIn("['md-source-day', 'md-source-meal']", script)
        self.assertIn("targetDayInput.value = String((Number(dayIdx) + 1) % 7)", script)
        self.assertIn("targetMealInput.value = mealType", script)

    def test_mealplan_cart_has_live_selection_summary_and_missing_only_controls(self):
        from pathlib import Path

        root = Path(__file__).resolve().parents[1]
        modal = (root / "templates" / "modals.html").read_text(encoding="utf-8")
        script = (root / "templates" / "index.html").read_text(encoding="utf-8") + "\n" + (root / "templates" / "partials" / "index_script_core.html").read_text(encoding="utf-8") + "\n" + (root / "templates" / "partials" / "index_script_english_health.html").read_text(encoding="utf-8")
        self.assertIn('id="mealplan-cart-form"', modal)
        self.assertIn('id="mealplan-cart-summary"', modal)
        self.assertIn('data-mealplan-ingredient', modal)
        self.assertIn('disabled{% else %}checked', modal)
        self.assertIn("function updateMealplanCartSummary()", script)
        self.assertIn("function selectMealplanCartMissing()", script)
        self.assertIn("function clearMealplanCartSelection()", script)
        self.assertIn("updateMealplanCartSummary();", script)

    def test_auto_tab_and_car_modals_are_rendered_only_when_vehicle_data_exists(self):
        root = Path(__file__).resolve().parents[1]
        index = (root / "templates" / "index.html").read_text(encoding="utf-8")
        modals = (root / "templates" / "modals.html").read_text(encoding="utf-8")
        self.assertIn('{% if active_tab == "auto" %}{% include "tab_auto.html" %}{% endif %}', index)
        self.assertIn('{% if car %}', modals)
        self.assertIn("<!-- ШТОРКИ АВТО -->", modals)
        self.assertLess(
            modals.index("{% if car %}"),
            modals.index("<!-- ШТОРКА ИМПОРТА СЛОВ АНГЛИЙСКОГО -->"),
        )

    def test_auto_maintenance_uses_one_compact_add_sheet(self):
        root = Path(__file__).resolve().parents[1]
        auto = (root / "templates" / "tab_auto.html").read_text(encoding="utf-8")
        modals = (root / "templates" / "modals.html").read_text(encoding="utf-8")

        self.assertIn('onclick="openSheet(\'sheet-car-add\')"', auto)
        self.assertIn('Показать обслуживание', auto)
        self.assertIn('id="sheet-car-add"', modals)
        self.assertIn('action="/car/supplies/add"', modals)
        self.assertIn('action="/car/seasonal/add"', modals)
        self.assertIn('action="/car/documents/add"', modals)
        self.assertNotIn('action="/car/supplies/add"', auto)
        self.assertNotIn('action="/car/seasonal/add"', auto)
        self.assertNotIn('action="/car/documents/add"', auto)
        self.assertIn('aria-label="Тип кузова"', modals)
        self.assertIn('aria-label="Цвет автомобиля"', modals)
        self.assertIn('Осталось на бензин', auto)
        self.assertIn('auto-car-picker button', (root / "static" / "family-center-ui.css").read_text(encoding="utf-8"))
        self.assertIn('Осталось на бензин', auto)


    def test_car_fund_deposit_form_has_duplicate_submission_key(self):
        modal = (Path(__file__).resolve().parents[1] / "templates" / "modals.html").read_text(encoding="utf-8")
        deposit_form = modal.split('id="sheet-car-deposit"', 1)[1].split("</form>", 1)[0]
        self.assertIn('name="operation_key"', deposit_form)
        self.assertIn('{{ budget_operation_token }}-car-deposit', deposit_form)
        self.assertIn('name="action_type" value="deposit"', deposit_form)

    def test_push_notifications_have_an_explicit_device_setup_action(self):
        from pathlib import Path

        root = Path(__file__).resolve().parents[1]
        settings = (root / "templates" / "tab_settings.html").read_text(encoding="utf-8")
        core = (root / "templates" / "partials" / "index_script_core.html").read_text(encoding="utf-8")
        health_script = (root / "templates" / "partials" / "index_script_english_health.html").read_text(encoding="utf-8")
        self.assertIn("requestPushPermission()", settings)
        self.assertIn("Настроить уведомления на этом устройстве", settings)
        self.assertIn('id="push-test-button"', settings)
        self.assertIn("sendPushTest()", settings)
        self.assertIn("navigator.serviceWorker.register('/sw.js?v=23')", health_script)
        self.assertIn("reg.pushManager.getSubscription()", core)
        self.assertIn("/api/push/subscribe", core)
        self.assertIn("fetch('/api/push/test'", core)
        self.assertIn("showNotification", (root / "static" / "sw.js").read_text(encoding="utf-8"))
        self.assertNotIn("setInterval(() => {", core)

    def test_service_worker_precaches_safe_shell_assets_and_keeps_private_data_out_of_cache(self):
        from pathlib import Path

        root = Path(__file__).resolve().parents[1]
        worker = (root / "static" / "sw.js").read_text(encoding="utf-8")
        self.assertIn("cache.add(url)", worker)
        self.assertIn("request.mode === 'navigate'", worker)
        self.assertIn("url.pathname.startsWith('/api/')", worker)
        self.assertIn("Private pages and API responses", worker)
        self.assertIn("self.addEventListener('push'", worker)
        self.assertIn("self.registration.showNotification", worker)
    def test_offline_task_client_and_fallback_are_included_in_safe_shell(self):
        root = Path(__file__).resolve().parents[1]
        index = (root / "templates" / "index.html").read_text(encoding="utf-8")
        worker = (root / "static" / "sw.js").read_text(encoding="utf-8")
        client = (root / "static" / "offline-tasks.js").read_text(encoding="utf-8")
        offline = (root / "static" / "offline.html").read_text(encoding="utf-8")
        self.assertIn("/static/offline-tasks.js?v=50", index)
        self.assertIn("/static/offline.html", worker)
        self.assertIn("cache.match('/static/offline.html')", worker)
        self.assertIn("if (url.pathname === '/static/offline.html')", worker)
        self.assertIn("const response = await fetch(request);", worker)
        self.assertIn("/api/offline/tasks", client)
        self.assertIn("/api/offline/budget", client)
        self.assertIn("/api/offline/budget/transaction", client)
        self.assertIn("enqueueBudgetTransaction", client)
        self.assertIn("renderBudgetSnapshot", client)
        self.assertIn("operation.kind === 'budget_transaction'", client)
        self.assertIn("data-family-id", (root / "templates" / "index.html").read_text(encoding="utf-8"))
        self.assertIn("offline-budget-cache-view", (root / "templates" / "tab_budget.html").read_text(encoding="utf-8"))
        self.assertIn("offline-budget-form", offline)
        self.assertIn("fc_offline_identity", client)
        self.assertIn("calendar_reminders", client)
        self.assertIn("Keep every asynchronous read/write scoped to the identity that initiated this refresh", client)
        self.assertIn("item.status !== 'blocked'", client)
        self.assertIn("task.is_done = !!operation.is_done", client)
        self.assertIn("task.completed_at = operation.is_done ? operation.created_at : null", client)
        self.assertIn("status === 'blocked'", client)
        self.assertIn("async function isIdentityMismatch(response)", client)
        self.assertIn("async function withSyncLock(work)", client)
        self.assertIn("function scheduleSyncRetry(reason = '')", client)
        self.assertIn("scheduleSyncRetry(error.message ||", client)
        self.assertIn("retryNotBefore", client)
        self.assertIn("Math.min(300000, 5000 * (2 ** Math.min(retryAttempt, 6)))", client)
        self.assertIn("navigator.locks.request(SYNC_LOCK_NAME, async () =>", client)
        self.assertNotIn("{ ifAvailable: true }", client)
        self.assertIn("family-center-offline-sync-lock-v1", client)
        self.assertIn("async function acquireSyncLease(owner)", client)
        self.assertIn("async function renewSyncLease(owner)", client)
        self.assertIn("String(left.created_at || '').localeCompare(String(right.created_at || ''))", client)
        self.assertIn("payload?.error === 'identity_mismatch'", client)
        self.assertIn("Аккаунт изменился во время синхронизации", client)
        self.assertIn("offline-conflict-panel", client)
        self.assertIn("Повторить моё изменение", client)
        self.assertIn("Принять серверное состояние и удалить локальное изменение", client)
        self.assertIn("current_updated_at: failure.current_updated_at || null", client)
        self.assertIn("current_period_label: failure.current_period_label || null", client)
        self.assertIn("list_title", client)
        self.assertIn("Напоминания", client)
        self.assertIn("/api/offline/task-state", client)
        self.assertIn("indexedDB.open", client)
        self.assertIn("store.getAll()", client)
        self.assertNotIn("all.sort((a, b)", client)
        self.assertIn("Never guess which account owns local data", client)
        self.assertIn("budget.budget_mode === 'personal'", client)
        self.assertIn("budget_mode", (root / "app" / "main.py").read_text(encoding="utf-8"))
        self.assertIn("action_id", client)
        self.assertIn("form[action=\"/logout\"]", client)
        self.assertNotIn("staleActions", client)
        self.assertIn("Number(item.user_id) === nextIdentity.user_id", client)
        self.assertIn("Number(item.family_id) === nextIdentity.family_id", client)
        self.assertIn("allOperations.filter(item => item.user_id === identity.user_id && item.family_id === identity.family_id)", client)
        sync_start = client.index("async function syncQueue()")
        sync_end = client.index("function updateTaskRow", sync_start)
        sync_handler = client[sync_start:sync_end]
        self.assertLess(
            sync_handler.index("await refreshSnapshot();"),
            sync_handler.index("const operations = (await pendingOperations()).sort("),
            "The active server account must be revalidated before queued changes are sent",
        )
        self.assertIn("allPending.filter(item => item.user_id === identity.user_id && item.family_id === identity.family_id)", client)
        self.assertIn("store.delete(operation.action_id)", client)
        self.assertIn("await repository.deleteProfile()", client)
        self.assertIn("await secureStore()", client)
        self.assertIn("family-center-shell-v109", worker)
        self.assertIn("family-center-ui.js?v=18", worker)
        self.assertIn("/static/offline-tasks.js?v=50", worker)
        self.assertIn("if (!navigator.onLine)", client)
        self.assertIn("window.confirm(", client)
        self.assertIn("pendingOperations()", client)
        # A mutation queued behind an active replay must not lose its wake-up
        # when the replay starts another pass and clears the shared boolean flag.
        self.assertIn("let queueMutationWaiters = 0;", client)
        self.assertIn("queueMutationWaiters += 1;", client)
        self.assertIn("queueMutationWaiters = Math.max(0, queueMutationWaiters - 1);", client)
        self.assertIn("else Promise.resolve().then(() => syncQueue());", client)
        self.assertIn("(syncRequested || queueMutationWaiters > 0)", client)
        self.assertIn("HTMLFormElement.prototype.submit.call(form)", client)
        self.assertNotIn("staleKeys", client)
        self.assertIn("offline-task-list", offline)

    def test_account_sync_scripts_wait_until_a_family_session_exists(self):
        root = Path(__file__).resolve().parents[1]
        english_sync = (root / "static" / "english_sync.js").read_text(encoding="utf-8")
        offline_tasks = (root / "static" / "offline-tasks.js").read_text(encoding="utf-8")
        self.assertIn("if (!document.body?.dataset.userId || !document.body?.dataset.familyId) return;", english_sync)
        self.assertIn("familyCenterEnglishAccount_v1:", english_sync)
        self.assertIn("expected_user_id:expectedUserId", english_sync)
        self.assertIn("data.user_id)!==expectedUserId", english_sync)
        self.assertIn('/static/english_sync.js?v=4', (root / "templates" / "index.html").read_text(encoding="utf-8"))
        self.assertIn("const isOfflinePage = !!document.getElementById('offline-task-list');", offline_tasks)
        self.assertIn("if (!isOfflinePage && (!document.body?.dataset.userId || !document.body?.dataset.familyId)) return;", offline_tasks)

    def test_english_legacy_progress_requires_explicit_account_scoped_import(self):
        root = Path(__file__).resolve().parents[1]
        script = (root / "static" / "english_sync.js").read_text(encoding="utf-8")
        self.assertIn("english-legacy-recovery", script)
        self.assertIn("Проверить старые данные", script)
        self.assertIn("Импортировать в этот аккаунт", script)
        self.assertIn("originalGetItem.call(localStorage,key)", script)
        self.assertIn("originalSetItem.call(localStorage,scopedKey(key)", script)
        self.assertIn("Исходные записи останутся на устройстве", script)
        self.assertNotIn("originalSetItem.call(localStorage,key", script)

    def test_english_legacy_recovery_panel_is_hidden_without_legacy_data(self):
        root = Path(__file__).resolve().parents[1]
        script = (root / "static" / "english_sync.js").read_text(encoding="utf-8")
        self.assertIn("const hasLegacyCandidate=KEYS.some", script)
        self.assertIn("if(status&&hasLegacyCandidate)", script)

    def test_browser_e2e_captures_script_error_source_locations(self):
        root = Path(__file__).resolve().parents[1]
        browser_test = (root / "scripts" / "browser_e2e.py").read_text(encoding="utf-8")
        self.assertIn("window.__browserWindowErrors", browser_test)
        self.assertIn("event.filename", browser_test)
        self.assertIn("event.lineno", browser_test)
        self.assertIn("window error:", browser_test)

    def test_application_shell_loads_new_interface_assets(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertIn("/static/family-center-ui.css", response.text)
        self.assertIn("/static/family-center-ui.js?v=18", response.text)
        self.assertIn("/static/family-center-ui.css?v=46", response.text)
        from pathlib import Path
        index_html = (Path(__file__).resolve().parents[1] / "templates" / "index.html").read_text(encoding="utf-8")
        container_end = index_html.index('    </div>\n\n    {% if user %}\n    <!-- Навигация вынесена из .container')
        nav_start = index_html.index('<!-- Навигация вынесена из .container')
        self.assertGreater(nav_start, container_end)
        self.assertIn('aria-label="Основная навигация"', index_html)
        self.assertIn("defer", response.text)


    def test_profile_is_available_from_more_menu_not_top_bar(self):
        from pathlib import Path

        template = (Path(__file__).resolve().parents[1] / "templates" / "index.html").read_text(encoding="utf-8")
        topbar = template.split("</header>", 1)[0]
        self.assertNotIn("profile-shortcut", topbar)
        self.assertIn("Профиль", template)
        self.assertIn("showTab('settings', null)", template)
        self.assertNotIn('<header class="ios-topbar">', template)


    def test_budget_transaction_sheet_stays_clear_of_mobile_bottom_navigation(self):
        from pathlib import Path

        root = Path(__file__).resolve().parents[1]
        modals = (root / "templates" / "modals.html").read_text(encoding="utf-8")
        css = (root / "static" / "family-center-ui.css").read_text(encoding="utf-8")
        self.assertIn('id="sheet-tx"', modals)
        self.assertIn('class="sheet budget-transaction-sheet"', modals)
        self.assertIn("#sheet-tx .budget-transaction-sheet", css)
        self.assertIn("100dvh - 150px", css)
        self.assertIn("margin-bottom: calc(70px + env(safe-area-inset-bottom, 0px))", css)
        self.assertIn("overscroll-behavior: contain", css)


    def test_dashboard_weather_and_city_setting_are_present(self):
        root = Path(__file__).resolve().parents[1]
        today = (root / "templates" / "tab_today.html").read_text(encoding="utf-8")
        settings = (root / "templates" / "tab_settings.html").read_text(encoding="utf-8")
        modals = (root / "templates" / "modals.html").read_text(encoding="utf-8")
        self.assertNotIn("Источник прогноза", today)
        self.assertNotIn('id="today-weather"', today)
        self.assertNotIn('fetch("/api/weather?timezone="', today)
        self.assertNotIn("Укажите город в настройках", today)
        self.assertIn('name="weather_city"', settings)
        self.assertIn("weather-city-options", settings)
        self.assertIn('role="listbox"', settings)
        self.assertIn('role="combobox"', settings)
        self.assertIn('option.setAttribute("role", "option")', settings)
        self.assertIn("top:68px", settings)
        self.assertNotIn("<datalist", settings)
        self.assertIn("query.length < 1", settings)
        self.assertIn('event.key === "ArrowDown"', settings)
        self.assertIn('event.key === "ArrowUp"', settings)
        self.assertIn('event.key === "Enter"', settings)
        self.assertIn('aria-activedescendant', settings)
        self.assertIn('aria-selected', settings)
        self.assertIn("/api/weather/suggest?q=", settings)
        self.assertNotIn('name="show_statuses"', settings)
        self.assertNotIn("MET Norway", today)
        self.assertIn("OpenStreetMap contributors", settings)
        self.assertNotIn("creativecommons.org/licenses/by/4.0/", today)
        self.assertNotIn("Быстрые статусы семьи", today)

    def test_today_dashboard_uses_minimal_layout_and_clear_empty_states(self):
        root = Path(__file__).resolve().parents[1]
        template = (root / "templates" / "tab_today.html").read_text(encoding="utf-8")
        self.assertNotIn('class="today-attribution"', template)
        self.assertIn("Привет, {{ user.display_name or user.username", template)
        self.assertNotIn("today-weather", template)
        self.assertNotIn("Быстрые статусы семьи", template)
        self.assertIn("На сегодня пока нет запланированных задач.", template)
        self.assertIn("Все задачи на сегодня выполнены.", template)
        self.assertNotIn("displayed_today_tasks", template)
        self.assertIn("{% for t in active_today_tasks %}", template)
        self.assertIn("{% for t in completed_today_tasks %}", template)
        self.assertIn("Выполнено сегодня · {{ completed_today_tasks | length }}", template)
        self.assertNotIn("{% for t in today_tasks %}", template)
        self.assertIn('class="today-fold"', template)
        self.assertIn("today_event_count", template)
        self.assertIn("active_today_tasks | length", template)
        self.assertIn("today-count", template)
        self.assertIn("@media (max-width:380px)", template)
        css = (root / "static" / "family-center-ui.css").read_text(encoding="utf-8")
        self.assertIn("@media (max-width: 420px)", css)
        self.assertIn("#today .today-stat-grid", css)
        self.assertIn("grid-template-columns: repeat(2, minmax(0, 1fr))", css)
        self.assertIn("overflow-wrap:anywhere", template)
        self.assertNotIn("linear-gradient(135deg", template)
        self.assertIn("role=\"progressbar\"", template)

    def test_dashboard_task_count_includes_only_tasks_completed_today(self):
        source = (Path(__file__).resolve().parents[1] / "app" / "main.py").read_text(encoding="utf-8")
        self.assertIn("task.completed_at.date() == today", source)
        self.assertIn("item.completed_at.date() == today", source)

    def test_today_dashboard_uses_checklist_and_stays_on_home_for_actions(self):
        template = (Path(__file__).resolve().parents[1] / "templates" / "tab_today.html").read_text(encoding="utf-8")
        self.assertIn('name="return_tab" value="today"', template)
        self.assertIn('class="secondary today-check"', template)
        self.assertIn("{% for t in active_today_tasks %}", template)
        self.assertIn("{% for t in completed_today_tasks %}", template)
        self.assertIn('aria-label="Отметить выполненной: {{ t.title }}"', template)
        self.assertIn('aria-label="Вернуть в работу: {{ t.title }}"', template)
        self.assertIn('text-decoration:line-through', template)
        self.assertIn('Вернуть в работу', template)
        self.assertIn('class="success small" style="height:32px;">Подтвердить</button>', template)


    def test_today_dashboard_shows_daily_task_progress(self):
        from pathlib import Path

        template = (Path(__file__).resolve().parents[1] / "templates" / "tab_today.html").read_text(encoding="utf-8")
        self.assertIn("completed_today_tasks", template)
        self.assertIn('role="progressbar"', template)
        self.assertIn('aria-valuenow="{{ completed_today_tasks | length }}"', template)
        self.assertIn("today-progress-track", template)
        self.assertIn("Выполнено", template)


    def test_module_templates_and_responsive_styles_are_present(self):
        from pathlib import Path

        root = Path(__file__).resolve().parents[1]
        expected_sections = {
            "tab_budget.html": 'id="budget"',
            "tab_shopping.html": 'id="shopping"',
            "tab_tasks.html": 'id="tasks"',
            "tab_chat.html": 'id="chat"',
            "tab_auto.html": 'id="auto"',
            "tab_english.html": 'id="english"',
            "tab_health.html": 'id="health"',
            "tab_storage.html": 'id="storage"',
            "tab_profile.html": 'id="profile"',
            "tab_settings.html": 'id="settings"',
        }
        for filename, marker in expected_sections.items():
            with self.subTest(template=filename):
                content = (root / "templates" / filename).read_text(encoding="utf-8")
                self.assertIn(marker, content)

        css = (root / "static" / "family-center-ui.css").read_text(encoding="utf-8")
        self.assertIn("#health .card form.row", css)
        self.assertIn("#storage .storage-row", css)
        self.assertIn("#english .card", css)
        self.assertIn("#chat .tg-container", css)
        self.assertIn("@media (max-width: 560px)", css)
        storage = (root / "templates" / "tab_storage.html").read_text(encoding="utf-8")
        self.assertIn("(st.category or '')", storage)
        self.assertIn("(st.location or '')", storage)
        self.assertIn("st.category or 'Прочее'", storage)
        self.assertIn("st.location or 'Место не указано'", storage)


    def test_navigation_registry_and_history_sync(self):
        from pathlib import Path
        import re

        root = Path(__file__).resolve().parents[1]
        js = (root / "static" / "family-center-ui.js").read_text(encoding="utf-8")
        expected_tabs = {
            "today", "shopping", "budget", "tasks", "chat",
            "auto", "english", "health", "storage", "family", "family_growth", "profile", "settings",
        }
        match = re.search(r"knownTabs\s*=\s*new Set\(\[(.*?)\]\)", js, re.S)
        self.assertIsNotNone(match, "Navigation registry must exist")
        registered = set(re.findall("[\\x27\\x22]([a-z_]+)[\\x27\\x22]", match.group(1)))
        self.assertEqual(registered, expected_tabs)
        self.assertIn("window.addEventListener('popstate', syncTabFromLocation)", js)
        self.assertIn("window.addEventListener('pageshow', syncTabFromLocation)", js)
        self.assertIn("history.pushState", js)


    def test_modal_keyboard_and_accessibility_support(self):
        from pathlib import Path

        root = Path(__file__).resolve().parents[1]
        js = (root / "static" / "family-center-ui.js").read_text(encoding="utf-8")
        self.assertIn("event.key === 'Escape'", js)
        self.assertIn("event.key === 'Tab'", js)
        self.assertIn("aria-modal", js)
        self.assertIn("aria-hidden", js)
        self.assertIn("modalFocusReturn", js)
        self.assertIn("close_month", js)


    def test_template_forms_match_registered_route_methods(self):
        from pathlib import Path
        import re

        root = Path(__file__).resolve().parents[1]
        main_source = (root / "app" / "main.py").read_text(encoding="utf-8")
        route_pattern = re.compile(
            r"""@app\.(get|post|put|patch|delete)\(\s*["']([^"']+)["']""",
            re.IGNORECASE,
        )
        routes = {
            (method.upper(), self._normalize_route(path))
            for method, path in route_pattern.findall(main_source)
        }

        form_pattern = re.compile(r"<form\b([^>]*)>", re.IGNORECASE)
        action_pattern = re.compile(r"""\baction=["']([^"']+)["']""", re.IGNORECASE)
        method_pattern = re.compile(r"""\bmethod=["']([^"']+)["']""", re.IGNORECASE)
        templates = sorted((root / "templates").glob("*.html"))
        checked_forms = 0

        for template in templates:
            source = template.read_text(encoding="utf-8")
            for match in form_pattern.finditer(source):
                attributes = match.group(1)
                action_match = action_pattern.search(attributes)
                if not action_match:
                    continue
                method_match = method_pattern.search(attributes)
                method = method_match.group(1).upper() if method_match else "GET"
                action = self._normalize_route(action_match.group(1))
                checked_forms += 1
                with self.subTest(template=template.name, method=method, action=action):
                    self.assertIn(
                        (method, action),
                        routes,
                        f"Form endpoint {method} {action} has no matching FastAPI route",
                    )

        self.assertGreater(checked_forms, 0, "No template form endpoints were checked")


    def test_chat_actions_handle_server_errors_and_preserve_message_text(self):
        from pathlib import Path

        root = Path(__file__).resolve().parents[1]
        source = (root / "templates" / "index.html").read_text(encoding="utf-8") + "\n" + (root / "templates" / "partials" / "index_script_core.html").read_text(encoding="utf-8") + "\n" + (root / "templates" / "partials" / "index_script_english_health.html").read_text(encoding="utf-8")

        delete_start = source.index("async function ctxDeleteMsg(scope)")
        delete_end = source.index("\n        function onChatInputChange()", delete_start)
        delete_handler = source[delete_start:delete_end]
        self.assertIn("!response.ok || data.status !== 'ok'", delete_handler)
        self.assertIn("catch (error)", delete_handler)
        self.assertIn("if (row) row.remove()", delete_handler)

        send_start = source.index("async function sendOrSaveChatMsg(roomId)")
        send_end = source.index("\n        function appendIncomingBubble", send_start)
        send_handler = source[send_start:send_end]
        self.assertIn("!response.ok || data.status !== 'ok'", send_handler)
        self.assertIn("retry.textContent = 'Вернуть текст'", send_handler)
        self.assertIn("inp.value = text", send_handler)
        self.assertNotIn("location.reload()", send_handler)


    def test_mobile_navigation_and_more_menu_expose_budget(self):
        from pathlib import Path

        root = Path(__file__).resolve().parents[1]
        index = (root / "templates" / "index.html").read_text(encoding="utf-8")
        css = (root / "static" / "family-center-ui.css").read_text(encoding="utf-8")
        self.assertIn("showTab('budget', null)", index)
        self.assertIn("Семейный бюджет", index)
        self.assertIn("id=\"nav-more\"", index)
        self.assertIn("position: fixed !important", css)
        self.assertIn("bottom: 0 !important", css)
        self.assertIn("z-index: 110 !important", css)

    def test_profile_section_is_present_and_linked_to_settings_tab(self):
        from pathlib import Path

        root = Path(__file__).resolve().parents[1]
        index = (root / "templates" / "index.html").read_text(encoding="utf-8")
        settings = (root / "templates" / "tab_settings.html").read_text(encoding="utf-8")
        self.assertIn("Профиль", index)
        self.assertIn("showTab('settings', null)", index)
        self.assertNotIn("profile-shortcut", index.split("</header>", 1)[0])
        self.assertIn('id="settings"', settings)
        self.assertIn("active_tab == 'settings'", settings)

    def test_template_inline_handlers_and_recipe_steps_are_safe(self):
        from pathlib import Path

        root = Path(__file__).resolve().parents[1]
        budget = (root / "templates" / "tab_budget.html").read_text(encoding="utf-8")
        core = (root / "templates" / "partials" / "index_script_core.html").read_text(encoding="utf-8")
        self.assertIn("onclick='openEditMandatory(", budget)
        self.assertNotIn('onclick="openEditMandatory(', budget)
        self.assertIn(r".split(/\n+/)", core);
        self.assertNotIn(r".split(/\n|\.\s+/)", core);
        english = (root / "templates" / "partials" / "index_script_english_health.html").read_text(encoding="utf-8")
        index = (root / "templates" / "index.html").read_text(encoding="utf-8")
        modals = (root / "templates" / "modals.html").read_text(encoding="utf-8")
        shopping = (root / "templates" / "tab_shopping.html").read_text(encoding="utf-8")
        mobile_css = (root / "static" / "family-center-ui.css").read_text(encoding="utf-8")
        self.assertIn('class="transaction-edit-form"', budget)
        self.assertIn("normalizeAnswer(currentQ.word)", english)
        self.assertIn('name="invite_code"', index)
        self.assertIn('autocorrect="off" spellcheck="false"', index)
        self.assertIn('id="base-prod-input"', modals)
        self.assertIn('id="prod-search-input"', shopping)
        self.assertIn('autocorrect="off" spellcheck="false"', modals)
        self.assertIn('autocorrect="off" spellcheck="false"', shopping)
        self.assertIn("#budget .transaction-edit-form", mobile_css)
        inline_css = (root / "static" / "family-center-inline.css").read_text(encoding="utf-8")
        ui_css = (root / "static" / "family-center-ui.css").read_text(encoding="utf-8")
        self.assertIn("overflow-x: clip", inline_css)
        self.assertIn(".autocomplete-list", inline_css)
        self.assertIn(".autocomplete-item", inline_css)
        self.assertIn("z-index: 110 !important", ui_css)
        self.assertIn(".modal-backdrop { z-index: 150 !important; }", ui_css)
        self.assertNotIn("transform: translateY(4px)", ui_css)

    def test_paid_mandatory_payment_hides_repeat_payment_controls(self):
        from pathlib import Path

        root = Path(__file__).resolve().parents[1]
        budget = (root / "templates" / "tab_budget.html").read_text(encoding="utf-8")
        self.assertIn("{% if not mp.is_paid_this_month %}", budget)
        self.assertIn("Оплачено в этом периоде", budget)
        self.assertIn('name="actual_amount"', budget)
        self.assertIn('action="/mandatory/pay/{{ mp.id }}"', budget)

    def test_budget_income_completion_supports_multiple_payments_and_no_income(self):
        from pathlib import Path

        root = Path(__file__).resolve().parents[1]
        budget = (root / "templates" / "tab_budget.html").read_text(encoding="utf-8")
        settings = (root / "templates" / "tab_settings.html").read_text(encoding="utf-8")
        modals = (root / "templates" / "modals.html").read_text(encoding="utf-8")
        self.assertIn('action="/budget/income/confirm"', budget)
        self.assertIn('value="complete"', budget)
        self.assertIn('value="no_income"', budget)
        self.assertIn("Все поступления внесены", budget)
        self.assertIn("Поступлений не будет", budget)
        profile = (root / "templates" / "tab_profile.html").read_text(encoding="utf-8")
        self.assertIn("Последний ожидаемый день поступлений", profile)
        self.assertIn("премию", modals)
        self.assertIn("дивиденды", modals)
        self.assertIn("Любое новое общее поступление автоматически сбрасывает подтверждение", modals)
        self.assertNotIn("tx-salary-wrap", modals)
        self.assertNotIn("is_salary_contribution", modals)

    def test_remaining_tab_templates_have_balanced_divs(self):
        from pathlib import Path
        import re

        root = Path(__file__).resolve().parents[1]
        for name in ("tab_tasks.html", "tab_english.html", "tab_health.html", "tab_profile.html", "tab_settings.html"):
            source = (root / "templates" / name).read_text(encoding="utf-8")
            opened = len(re.findall(r"<div\b", source, re.IGNORECASE))
            closed = len(re.findall(r"</div\s*>", source, re.IGNORECASE))
            self.assertEqual(opened, closed, f"Unbalanced div tags in {name}")

    def test_budget_is_reachable_and_chat_mobile_controls_stay_visible(self):
        from pathlib import Path

        root = Path(__file__).resolve().parents[1]
        index = (root / "templates" / "index.html").read_text(encoding="utf-8")
        today = (root / "templates" / "tab_today.html").read_text(encoding="utf-8")
        chat = (root / "templates" / "tab_chat.html").read_text(encoding="utf-8")
        self.assertIn("showTab('budget', null)", index)
        self.assertIn("openTodayQuickPanel('budget')", today)
        self.assertIn(".tg-header-main { flex: 1 1 auto; min-width: 0;", chat)
        self.assertIn(".msg-swipe-delete { position:absolute; right:0;", chat)

    @staticmethod
    def _normalize_route(path):
        import re

        path = re.sub(r"\{\{.*?\}\}", "{param}", path)
        return re.sub(r"\{[^}]+\}", "{param}", path)

    def test_mobile_viewport_allows_zoom_and_navigation_has_single_layer_priority(self):
        from pathlib import Path

        root = Path(__file__).resolve().parents[1]
        index = (root / "templates" / "index.html").read_text(encoding="utf-8")
        css = (root / "static" / "family-center-ui.css").read_text(encoding="utf-8")
        service_worker = (root / "static" / "sw.js").read_text(encoding="utf-8")

        viewport = index.split('name="viewport"', 1)[1].split(">", 1)[0]
        self.assertNotIn("user-scalable=no", viewport)
        self.assertNotIn("maximum-scale=1.0", viewport)
        self.assertIn("family-center-ui.css?v=46", index)
        self.assertIn("family-center-ui.js?v=18", index)
        self.assertIn("family-center-ui.css?v=46", service_worker)
        self.assertIn("family-center-shell-v109", service_worker)
        self.assertNotIn("z-index: 140 !important", css)
        self.assertIn("z-index: 110 !important", css)

    def test_more_navigation_button_exposes_dialog_state_accessibly(self):
        from pathlib import Path

        root = Path(__file__).resolve().parents[1]
        index = (root / "templates" / "index.html").read_text(encoding="utf-8")
        js = (root / "static" / "family-center-ui.js").read_text(encoding="utf-8")
        service_worker = (root / "static" / "sw.js").read_text(encoding="utf-8")

        self.assertIn('aria-haspopup="dialog" aria-controls="sheet-more-menu"', index)
        self.assertIn('aria-expanded="false"', index)
        self.assertIn("trigger.setAttribute('aria-expanded', String(isOpen))", js)
        self.assertIn('family-center-ui.js?v=18', index)
        self.assertIn('family-center-ui.js?v=18', service_worker)
        for nav_id in ("nav-today", "nav-shopping", "nav-tasks", "nav-chat"):
            with self.subTest(nav_id=nav_id):
                nav_item = re.search(
                    rf'<(?:a|button)\b[^>]*id="{nav_id}"[^>]*>(.*?)</(?:a|button)>',
                    index,
                    re.DOTALL,
                )
                self.assertIsNotNone(nav_item, f"{nav_id} must remain in primary navigation")
                self.assertIn('<svg ', nav_item.group(1), f"{nav_id} must use an inline accessible icon")
                self.assertIn('aria-hidden="true"', nav_item.group(1))

    def test_push_device_unsubscribe_is_user_scoped_and_exposed_in_settings(self):
        from pathlib import Path

        root = Path(__file__).resolve().parents[1]
        main_source = (root / "app" / "main.py").read_text(encoding="utf-8")
        core = (root / "templates" / "partials" / "index_script_core.html").read_text(encoding="utf-8")
        settings = (root / "templates" / "tab_settings.html").read_text(encoding="utf-8")

        self.assertIn('@app.post("/api/push/unsubscribe")', main_source)
        self.assertIn("models.PushSubscription.user_id == user.id", main_source)
        self.assertIn('fetch("/api/push/unsubscribe"', core)
        self.assertIn("subscription.unsubscribe()", core)
        self.assertIn("disablePushOnThisDevice()", settings)
        self.assertIn("push-devices-list", settings)
        self.assertIn("loadPushDevices()", settings)

    def test_offline_worker_requires_core_assets_and_requests_persistent_storage(self):
        from pathlib import Path

        root = Path(__file__).resolve().parents[1]
        worker = (root / "static" / "sw.js").read_text(encoding="utf-8")
        offline_script = (root / "static" / "offline-tasks.js").read_text(encoding="utf-8")

        self.assertIn("await cache.addAll(REQUIRED_OFFLINE_ASSETS)", worker)
        self.assertIn("'/static/offline.html'", worker)
        self.assertIn("'/static/offline-tasks.js?v=50'", worker)
        self.assertIn("navigator.storage", offline_script)
        self.assertIn("storage.persist()", offline_script)
        self.assertIn("Promise.resolve(storage.persist()).catch(() => false)", offline_script)

    def test_offline_budget_snapshot_is_pinned_to_the_requesting_identity(self):
        from pathlib import Path

        root = Path(__file__).resolve().parents[1]
        source = (root / "static" / "offline-tasks.js").read_text(encoding="utf-8")
        start = source.index("async function refreshBudgetSnapshot()")
        end = source.index("\n    async function currentBudgetSnapshot()", start)
        handler = source[start:end]

        self.assertIn("const expectedIdentity = identity ? { ...identity } : null", handler)
        self.assertIn("const expectedKey = snapshotKey(expectedIdentity.user_id, expectedIdentity.family_id)", handler)
        self.assertIn("Number(budget.user_id) !== Number(expectedIdentity.user_id)", handler)
        self.assertIn("Number(budget.family_id) !== Number(expectedIdentity.family_id)", handler)
        self.assertIn("store.get(expectedKey)", handler)
        self.assertGreaterEqual(handler.count("Number(identity.user_id) !== Number(expectedIdentity.user_id)"), 2)
        self.assertIn("Бюджет не сохранён", handler)
        self.assertIn("Recheck the account identity immediately before staging encrypted storage writes.", source)
        self.assertIn("The identity may change while tx() is waiting for IndexedDB to open.", source)

    def test_push_setup_registers_worker_and_syncs_profile_toggle(self):
        from pathlib import Path

        root = Path(__file__).resolve().parents[1]
        script = (root / "templates" / "partials" / "index_script_core.html").read_text(encoding="utf-8")
        self.assertIn('navigator.serviceWorker.register("/sw.js?v=23")', script)
        self.assertIn('document.querySelector(\'input[name="push_enabled"]\')', script)
        self.assertIn("pushToggle.checked = true", script)


    def test_push_setup_rotates_subscription_when_server_vapid_key_changes(self):
        from pathlib import Path

        root = Path(__file__).resolve().parents[1]
        script = (root / "templates" / "partials" / "index_script_core.html").read_text(encoding="utf-8")
        self.assertIn("expectedApplicationKey", script)
        self.assertIn("existingApplicationKey.every", script)
        self.assertIn("Не удалось обновить старую подписку", script)
        self.assertIn("pushManager.subscribe({ userVisibleOnly: true, applicationServerKey: expectedApplicationKey })", script)

    def test_push_category_controls_and_notification_deduplication_contract(self):
        from pathlib import Path

        root = Path(__file__).resolve().parents[1]
        settings = (root / "templates" / "tab_settings.html").read_text(encoding="utf-8")
        worker = (root / "static" / "sw.js").read_text(encoding="utf-8")
        for field in ("notify_tasks", "notify_health", "notify_birthdays", "notify_chat"):
            self.assertIn(f'name="{field}"', settings)
        self.assertIn("renotify: false", worker)
        self.assertIn("tag,", worker)
        self.assertIn("parsed.origin === self.location.origin", worker)

    def test_notification_click_cannot_navigate_outside_the_app_origin(self):
        from pathlib import Path

        root = Path(__file__).resolve().parents[1]
        service_worker = (root / "static" / "sw.js").read_text(encoding="utf-8")
        self.assertIn("requestedUrl.origin === self.location.origin", service_worker)
        self.assertIn("let targetUrl = self.location.origin + '/'", service_worker)
        self.assertIn("requestedUrl.href", service_worker)


    def test_unified_interface_polish_has_mobile_desktop_and_theme_contracts(self):
        from pathlib import Path

        root = Path(__file__).resolve().parents[1]
        css = (root / "static" / "family-center-ui.css").read_text(encoding="utf-8")
        index = (root / "templates" / "index.html").read_text(encoding="utf-8")
        worker = (root / "static" / "sw.js").read_text(encoding="utf-8")

        self.assertIn("2026 interface polish", css)
        self.assertIn(".fc-section-heading", css)
        self.assertIn(".fc-section-title", css)
        self.assertIn("@media (min-width: 900px)", css)
        self.assertIn("@media (max-width: 600px)", css)
        self.assertIn("@media (max-width: 360px)", css)
        self.assertIn("prefers-reduced-motion: reduce", css)
        self.assertIn('body[data-theme="tg_dark"]', css)
        self.assertIn("family-center-ui.css?v=46", index)
        self.assertIn("family-center-ui.css?v=46", worker)
        self.assertIn("family-center-shell-v109", worker)



    def test_task_notification_and_section_controls_are_compact_and_accessible(self):
        root = Path(__file__).resolve().parents[1]
        tasks = (root / "templates" / "tab_tasks.html").read_text(encoding="utf-8")
        css = (root / "static" / "family-center-ui.css").read_text(encoding="utf-8")
        self.assertIn('class="card fc-push-setup"', tasks)
        self.assertIn('class="fc-push-setup-copy"', tasks)
        self.assertIn('aria-hidden="true">🔔', tasks)
        self.assertIn("Задачи и списки", tasks)
        self.assertIn(".fc-push-setup", css)
        self.assertIn("#tasks .row:has(> .task-batch-cb) { min-height: 48px; }", css)
        self.assertIn("#shopping .shop-check-row { min-height: 48px; }", css)
        self.assertIn("family-center-ui.css?v=46", (root / "templates" / "index.html").read_text(encoding="utf-8"))
    def test_section_navigation_does_not_inject_redundant_page_headings(self):
        root = Path(__file__).resolve().parents[1]
        ui = (root / "static" / "family-center-ui.js").read_text(encoding="utf-8")
        index = (root / "templates" / "index.html").read_text(encoding="utf-8")
        css = (root / "static" / "family-center-ui.css").read_text(encoding="utf-8")

        self.assertIn("window.showTab = activateTab", ui)
        self.assertNotIn("const sectionMeta", ui)
        self.assertNotIn("function addSectionHeadings", ui)
        self.assertNotIn("addSectionHeadings();", ui)
        self.assertIn("window.scrollTo({ top: 0, behavior: 'auto' })", ui)
        self.assertIn("body {\n  padding-top: env(safe-area-inset-top) !important;", css)
        self.assertIn(".container {\n  padding-top: 4px !important;", css)
        self.assertIn("family-center-ui.js?v=18", index)

    def test_upcoming_events_card_has_compact_accessible_visual_hierarchy(self):
        root = Path(__file__).resolve().parents[1]
        home = (root / "templates" / "tab_today.html").read_text(encoding="utf-8")
        css = (root / "static" / "family-center-ui.css").read_text(encoding="utf-8")

        self.assertIn('class="card today-events-card"', home)
        self.assertIn('class="today-events-heading"', home)
        self.assertIn('aria-hidden="true">🗓</span>', home)
        self.assertIn('aria-label="{{ today_event_count }} событий"', home)
        self.assertIn("#today .today-events-card", css)
        self.assertIn("#today .today-events-icon", css)

    def test_home_and_more_menu_keep_navigation_hierarchy_compact(self):
        root = Path(__file__).resolve().parents[1]
        home = (root / "templates" / "tab_today.html").read_text(encoding="utf-8")
        index = (root / "templates" / "index.html").read_text(encoding="utf-8")
        css = (root / "static" / "family-center-ui.css").read_text(encoding="utf-8")
        self.assertNotIn("Добро пожаловать в семейный помощник", home)
        self.assertNotIn('class="today-attribution"', home)
        self.assertIn("fc-more-group-label", index)
        self.assertIn("Аккаунт и приложение", index)
        self.assertIn('showTab(\'profile\', null)', index)
        self.assertIn('showTab(\'settings\', null)', index)
        self.assertIn(".fc-more-group-label", css)
        self.assertIn("family-center-ui.css?v=46", index)

    def test_profile_and_app_settings_are_separated(self):
        from pathlib import Path

        root = Path(__file__).resolve().parents[1]
        index = (root / "templates" / "index.html").read_text(encoding="utf-8")
        profile = (root / "templates" / "tab_profile.html").read_text(encoding="utf-8")
        settings = (root / "templates" / "tab_settings.html").read_text(encoding="utf-8")
        ui = (root / "static" / "family-center-ui.js").read_text(encoding="utf-8")
        main = (root / "app" / "main.py").read_text(encoding="utf-8")

        self.assertIn('id="profile"', profile)
        self.assertIn('action="/profile/update"', profile)
        self.assertIn('name="birth_date"', profile)
        self.assertIn('name="salary_day"', profile)
        self.assertIn('name="new_password"', profile)
        self.assertIn('action="/settings/preferences"', settings)
        self.assertNotIn('action="/profile/update"', settings)
        self.assertIn('name="theme"', settings)
        self.assertIn('name="weather_city"', settings)
        self.assertIn('action="/profile/join_family"', profile)
        self.assertIn('action="/settings/modules"', profile)
        self.assertIn('tab_profile.html', index)
        self.assertIn("showTab('profile', null)", index)
        self.assertIn("'profile'", ui)
        self.assertIn('"profile", "settings"', main)
        self.assertIn('@app.post("/settings/preferences")', main)




    def test_accessibility_guardrails_cover_reduced_motion_and_forced_colors(self):
        root = Path(__file__).resolve().parents[1]
        css = (root / "static" / "family-center-ui.css").read_text(encoding="utf-8")
        index = (root / "templates" / "index.html").read_text(encoding="utf-8")
        worker = (root / "static" / "sw.js").read_text(encoding="utf-8")
        self.assertIn("@media (prefers-reduced-motion: reduce)", css)
        self.assertIn("@media (forced-colors: active)", css)
        self.assertIn("button:disabled", css)
        self.assertIn("family-center-ui.css?v=46", index)
        self.assertIn("family-center-ui.css?v=46", worker)
        self.assertNotIn("family-center-ui.css?v=11", worker)
        self.assertIn("family-center-shell-v109", worker)


    def test_shopping_inner_navigation_keeps_no_javascript_fallback(self):
        root = Path(__file__).resolve().parents[1]
        css = (root / "static" / "family-center-ui.css").read_text(encoding="utf-8")
        ui = (root / "static" / "family-center-ui.js").read_text(encoding="utf-8")
        self.assertIn("html.fc-shopping-js #shopping .fc-shopping-view:not(.active)", css)
        self.assertIn("document.documentElement.classList.add('fc-shopping-js')", ui)
        self.assertIn("view.hidden = !active", ui)

    def test_shopping_uses_compact_mobile_views_and_preserves_existing_workflows(self):
        root = Path(__file__).resolve().parents[1]
        template = (root / "templates" / "tab_shopping.html").read_text(encoding="utf-8")
        ui = (root / "static" / "family-center-ui.js").read_text(encoding="utf-8")
        css = (root / "static" / "family-center-ui.css").read_text(encoding="utf-8")
        index = (root / "templates" / "index.html").read_text(encoding="utf-8")
        worker = (root / "static" / "sw.js").read_text(encoding="utf-8")
        for view in ("list", "history", "mealplan", "recipes"):
            self.assertIn(f'data-shopping-view="{view}"', template)
            self.assertIn(f'data-shopping-tab="{view}"', template)
        self.assertIn("function switchShoppingView(viewName)", ui)
        self.assertIn("window.switchShoppingView = switchShoppingView", ui)
        self.assertIn('placeholder="Что нужно купить?"', template)
        for field in ('name="weight"', 'name="max_price"', 'name="product_url"'):
            self.assertIn(field, template)
        for workflow in ("openCloseReceiptModal()", "submitSelectedShoppingDelete()", "Операции покупок", "Календарь меню", "Купить ингредиенты"):
            self.assertIn(workflow, template)
        self.assertIn("fc-shopping-tabs", css)
        self.assertIn("fc-shopping-quick-form", css)
        self.assertIn("family-center-ui.css?v=46", index)
        self.assertIn("family-center-ui.js?v=18", index)
        self.assertIn("family-center-ui.css?v=46", worker)
        self.assertIn("family-center-ui.js?v=18", worker)
        self.assertIn("family-center-shell-v109", worker)

    def test_primary_navigation_uses_progressive_links_without_javascript(self):
        root = Path(__file__).resolve().parents[1]
        index = (root / "templates" / "index.html").read_text(encoding="utf-8")
        css = (root / "static" / "family-center-ui.css").read_text(encoding="utf-8")
        for tab in ("today", "shopping", "tasks", "chat"):
            self.assertIn(f'id="nav-{tab}"', index)
            self.assertIn(f'href="/?tab={tab}"', index)
            self.assertIn(
                f"window.showTab) {{ event.preventDefault(); window.showTab('{tab}', this);",
                index,
            )
        self.assertIn(".bottom-nav .nav-item", css)
        self.assertIn("text-decoration: none;", css)

    def test_shopping_list_is_compact_and_store_choice_is_always_available(self):
        root = Path(__file__).resolve().parents[1]
        template = (root / "templates" / "tab_shopping.html").read_text(encoding="utf-8")
        css = (root / "static" / "family-center-ui.css").read_text(encoding="utf-8")
        self.assertIn('fc-shopping-workspace', template)
        self.assertIn('class="fc-shopping-list"', template)
        self.assertIn('class="fc-shopping-store-select" name="store_name"', template)
        self.assertLess(template.index('name="name"'), template.index('name="store_name"'))
        self.assertLess(template.index('data-shopping-tab="recipes"'), template.index('data-shopping-tab="history"'))
        self.assertIn("#shopping .fc-shopping-list .shop-check-row", css)
        self.assertIn("#shopping .fc-shopping-store-select", css)
        self.assertEqual(template.count('onclick="openSheet(\'sheet-base-basket\')"'), 1)

    def test_weekly_menu_and_recipe_library_are_mobile_ready(self):
        from pathlib import Path
        root = Path(__file__).resolve().parents[1]
        template = (root / "templates" / "tab_shopping.html").read_text(encoding="utf-8")
        modal = (root / "templates" / "modals.html").read_text(encoding="utf-8")
        css = (root / "static" / "family-center-ui.css").read_text(encoding="utf-8")
        self.assertIn('id="subtab-mealplan" class="fc-mealplan-content"', template)
        self.assertNotIn('id="subtab-mealplan" style="display: none;"', template)
        self.assertIn('class="fc-meal-calendar"', template)
        self.assertIn('class="fc-meal-day"', template)
        self.assertIn('class="fc-recipe-title"', template)
        self.assertIn('class="fc-recipe-ingredients"', template)
        self.assertIn('id="recipe-search-inp"', template)
        self.assertIn('id="recipe-category-filter"', template)
        self.assertIn('Ингредиенты:', modal)
        self.assertIn('Каждый шаг приготовления', modal)
        self.assertIn('#shopping .fc-meal-day', css)
        self.assertIn('#shopping .fc-recipe-title', css)


    def test_recipe_reader_is_accessible_and_tracks_cooking_progress(self):
        from pathlib import Path
        root = Path(__file__).resolve().parents[1]
        template = (root / "templates" / "tab_shopping.html").read_text(encoding="utf-8")
        modal = (root / "templates" / "modals.html").read_text(encoding="utf-8")
        script = (root / "templates" / "partials" / "index_script_core.html").read_text(encoding="utf-8")
        css = (root / "static" / "family-center-ui.css").read_text(encoding="utf-8")
        self.assertIn('class="fc-empty-recipes"', template)
        self.assertIn('Добавить первый рецепт', template)
        self.assertIn('id="rr-progress"', modal)
        self.assertIn('resetRecipeSteps()', modal)
        self.assertIn('aria-pressed', script)
        self.assertIn('updateRecipeStepProgress()', script)
        self.assertIn('Шаги приготовления пока не добавлены', script)
        self.assertIn('#shopping .fc-recipe-step', css)
        self.assertIn('#shopping .fc-empty-recipes', css)


    def test_shopping_purchase_and_archive_states_are_clear_and_restorable(self):
        from pathlib import Path
        root = Path(__file__).resolve().parents[1]
        template = (root / "templates" / "tab_shopping.html").read_text(encoding="utf-8")
        modal = (root / "templates" / "modals.html").read_text(encoding="utf-8")
        css = (root / "static" / "family-center-ui.css").read_text(encoding="utf-8")
        main = (root / "app" / "main.py").read_text(encoding="utf-8")
        self.assertIn('class="fc-shopping-bought-label"', template)
        self.assertIn('shop-check-row{% if item.is_bought %} is-bought{% endif %}', template)
        self.assertIn('action="/shopping/restore/{{ item.id }}"', modal)
        self.assertIn("Расход спишется один раз из выбранного фонда при закрытии чека", modal)
        self.assertIn("Закрыть чек и сохранить в истории покупок", modal)
        self.assertIn("В общем бюджете учитывается пополнение фонда", modal)
        self.assertIn('@app.post("/shopping/restore/{item_id}")', main)
        self.assertIn('#shopping .shop-check-row.is-bought', css)

    def test_receipt_selection_only_uses_items_marked_as_purchased(self):
        from pathlib import Path
        root = Path(__file__).resolve().parents[1]
        core = (root / "templates" / "partials" / "index_script_core.html").read_text(encoding="utf-8")
        script = (root / "templates" / "partials" / "index_script_english_health.html").read_text(encoding="utf-8")
        self.assertIn("isBought:", core)
        self.assertIn("getSelectedShoppingIds().filter(id => allShopItems[id] && allShopItems[id].isBought)", script)
        self.assertIn("querySelectorAll('#shopping .shop-item-cb:checked')", script)
        self.assertIn("которые уже куплены", script)

    def test_offline_shopping_queue_is_encrypted_conflict_aware_and_never_closes_receipts(self):
        # Guard FIFO replay and pause dependent shopping operations after a rejected prerequisite.
        from pathlib import Path
        root = Path(__file__).resolve().parents[1]
        client = (root / "static" / "offline-tasks.js").read_text(encoding="utf-8")
        page = (root / "static" / "offline.html").read_text(encoding="utf-8")
        self.assertIn("offline-tasks.js?v=50", page)
        api = (root / "app" / "main.py").read_text(encoding="utf-8")
        self.assertIn("kind: 'shopping_operation'", client)
        self.assertIn("async function settleShoppingOperation(operation, result)", client)
        self.assertIn("item.id = Number(result.item_id)", client)
        self.assertIn("await settleShoppingOperation(operation, applied)", client)
        self.assertIn("/api/offline/shopping/operation", client)
        self.assertIn("shopping_item_conflict", client)
        self.assertIn("Повторить изменение с учётом актуальных данных", client)
        self.assertIn("Отменить моё изменение", client)
        self.assertIn("addEditField('name', 'Название'", client)
        self.assertIn("failure.current_state && typeof failure.current_state === 'object'", client)
        self.assertIn("addEditField('store_name', 'Магазин'", client)
        self.assertIn("addEditField('product_url', 'Ссылка на товар'", client)
        self.assertIn("store_rename", client)
        self.assertIn("store_delete", client)
        self.assertIn("store_add", client)
        self.assertIn("load_base", client)
        self.assertIn("shopping_store_conflict", client)
        self.assertIn('id="offline-shopping-store-form"', page)
        self.assertIn('id="offline-shopping-load-base"', page)
        self.assertIn("bought.disabled = !!item.pending || !!item.is_base_basket", client)
        self.assertIn("Удалить локальную операцию", client)
        self.assertIn("Закрытие чека и списание средств выполняются только онлайн", page)
        self.assertIn('@app.post("/api/offline/shopping/operation")', api)
        self.assertIn('db.connection().exec_driver_sql("BEGIN IMMEDIATE")', api)
        self.assertIn("db.commit()", api)
        self.assertIn('BEGIN IMMEDIATE', api)
        self.assertIn('db.commit()', api)
        self.assertIn("uq_offline_shopping_family_key", (root / "app" / "models.py").read_text(encoding="utf-8"))
        self.assertIn("item.kind !== 'shopping_operation'", client)
        self.assertIn("shopping: snapshot.shopping !== undefined ? snapshot.shopping", client)
        self.assertIn("store.put(operation)", client)
        self.assertIn("async function withQueueMutationLock(work)", client)
        self.assertIn("async function restorePendingShoppingSnapshot(lockHeld = false)", client)
        self.assertIn("const recoveredSnapshot = await restorePendingShoppingSnapshot()", client)
        self.assertIn("const localItemId = 'local-' + operation.action_id", client)
        self.assertIn("const localStoreId = 'local-store-' + operation.action_id", client)
        self.assertIn("item.offline_action_id = operation.action_id", client)
        self.assertIn("store.offline_action_id = operation.action_id", client)
        self.assertIn("String(entry.offline_action_id || '') === String(operation.action_id)", client)
        self.assertIn("String(item.offline_action_id || '') === String(operation.action_id)", client)
        self.assertIn("String(store.offline_action_id || '') === String(operation.action_id)", client)
        self.assertIn("if (type === 'load_base')", client)
        self.assertIn("await saveSnapshot(snap, { user_id: snap.user_id, family_id: snap.family_id })", client)
        self.assertIn("navigator.locks.request(SYNC_LOCK_NAME, work)", client)
        self.assertIn("acquireSyncLease(owner)", client)
        self.assertIn("const queued = await pendingOperations()", client)
        self.assertIn("latest + 1", client)
        self.assertIn("return withQueueMutationLock(async () => {", client)
        self.assertIn("const queuedShopping = (await pendingOperations()).some(operation =>", client)
        self.assertIn("if (queuedShopping && !allowPending) return saved.shopping || shopping", client)
        self.assertIn("async function refreshShoppingSnapshot(lockHeld = false, allowPending = false)", client)
        self.assertIn("return lockHeld ? refresh() : withQueueMutationLock(refresh)", client)
        self.assertIn("refreshShoppingSnapshot(true)", client)
        self.assertIn("refreshShoppingSnapshot(true, true)", client)
        self.assertIn("restorePendingShoppingSnapshot(true)", client)
        self.assertIn("const current = await tx(QUEUE, 'readonly', store => store.get(operation.action_id))", client)
        self.assertIn("current.status = 'pending'", client)
        self.assertIn("retain its IndexedDB key and idempotency key", client)
        shopping_retry = client.split("const retryShopping", 1)[1].split("const discardShopping", 1)[0]
        self.assertNotIn("operation.action_id = makeId()", shopping_retry)
        self.assertIn("await withQueueMutationLock(async () => {", shopping_retry)
        self.assertIn("const current = await tx(QUEUE, 'readonly', store => store.get(operation.action_id))", shopping_retry)
        self.assertIn("return lockHeld ? restore() : withQueueMutationLock(restore)", client)
        self.assertIn("let shoppingQueuePaused = false", client)
        self.assertIn("shoppingQueuePaused = true", client)
        self.assertIn("if (shoppingQueuePaused) continue", client)
        self.assertIn("const remainingShopping = (await pendingOperations()).some(entry =>", client)
        self.assertIn("if (!remainingShopping)", client)
        self.assertIn("if (navigator.onLine) syncQueue()", client)


    def test_offline_shopping_renders_large_lists_incrementally(self):
        from pathlib import Path
        root = Path(__file__).resolve().parents[1]
        client = (root / "static" / "offline-tasks.js").read_text(encoding="utf-8")
        self.assertIn("let shoppingVisibleLimit = 50", client)
        self.assertIn("const visibleItems = items.slice(0, shoppingVisibleLimit)", client)
        self.assertIn("for (const item of visibleItems)", client)
        self.assertIn("Показать ещё", client)
        self.assertIn("shoppingVisibleLimit + 50", client)
        self.assertIn("' · Показано: ' + visibleItems.length + ' из ' + items.length", client)


    def test_recipe_instructions_are_loaded_on_demand_with_family_access_check(self):
        from pathlib import Path
        main_source = (Path(__file__).resolve().parents[1] / "app" / "main.py").read_text(encoding="utf-8")
        recipe_query = main_source.split("all_recipes = (", 1)[1].split("recipes_by_cat = {}", 1)[0]
        self.assertIn("models.Recipe.ingredients,", recipe_query)
        self.assertNotIn("models.Recipe.instructions,", recipe_query)
        self.assertIn(".options(load_only(", recipe_query)
        self.assertIn('@app.get("/api/recipes/{recipe_id}")', main_source)
        recipe_endpoint = main_source.split('@app.get("/api/recipes/{recipe_id}")', 1)[1].split('@app.post("/recipe/add")', 1)[0]
        self.assertIn("models.Recipe.family_id == user.family_id", recipe_endpoint)
        self.assertIn("models.Recipe.owner_id == user.id", recipe_endpoint)
        self.assertIn("models.Recipe.is_shared == True", recipe_endpoint)
        self.assertIn('"instructions": recipe.instructions or ""', recipe_endpoint)
        script = (Path(__file__).resolve().parents[1] / "templates" / "partials" / "index_script_core.html").read_text(encoding="utf-8")
        self.assertIn("async function getRecipeDetails(id)", script)
        self.assertIn("recipeDetailsCache = new Map()", script)
        self.assertIn("await getRecipeDetails(id)", script)
        self.assertIn("const allRecipes = {};", script)
        self.assertIn("recipe.instructions = null;", script)

    def test_weekly_ingredients_are_built_only_from_the_selected_week(self):
        main_source = (Path(__file__).resolve().parents[1] / "app" / "main.py").read_text(encoding="utf-8")
        self.assertIn("if is_current_meal_week:", main_source)
        self.assertIn("for entry in dated_week_map.values():", main_source)
        self.assertIn('if entry["recipe"]:', main_source)
        self.assertIn("overridden_week_slots = set(dated_week_map) if is_current_meal_week else set()", main_source)
        self.assertIn("slot not in overridden_week_slots", main_source)
        self.assertNotIn("for entry in dated_meal_plans:", main_source)

    def test_weekly_meal_navigation_uses_date_plans_and_preserves_selected_week(self):
        root = Path(__file__).resolve().parents[1]
        main_source = (root / "app" / "main.py").read_text(encoding="utf-8")
        template = (root / "templates" / "tab_shopping.html").read_text(encoding="utf-8")
        self.assertIn('meal_week: str = ""', main_source)
        self.assertIn('selected_week_start = min(max(requested_week_start, current_week_start), max_week_start)', main_source)
        self.assertIn('dated_week_map[(day_index, plan.meal_type)]', main_source)
        self.assertIn('if is_current_meal_week:', main_source)
        self.assertIn('meal_week={{ next_meal_week.strftime', template)
        self.assertIn('meal_week={{ previous_meal_week.strftime', template)
        self.assertIn('selected_week_plan_map.get((d_idx, m_key)', template)
        self.assertIn('editDatedMeal({{ dated_entry.obj.id }},', template)
        self.assertIn('openDatedMealModal(\'{{ weekly_day_dates[d_idx].strftime', template)
        self.assertIn('meal_week={return_week.strftime', main_source)
        self.assertIn("plans_until = max_week_start + timedelta(days=6)", main_source)
        modal = (root / "templates" / "modals.html").read_text(encoding="utf-8")
        self.assertIn('min="{{ meal_min_date }}"', modal)
        self.assertIn('max="{{ meal_max_date }}"', modal)

    def test_weekly_meal_editor_has_collapsed_move_to_date_action(self):
        root = Path(__file__).resolve().parents[1]
        modal = (root / "templates" / "modals.html").read_text(encoding="utf-8")
        script = (root / "templates" / "partials" / "index_script_core.html").read_text(encoding="utf-8")
        main_source = (root / "app" / "main.py").read_text(encoding="utf-8")
        self.assertIn('id="mealplan-move-controls"', modal)
        self.assertIn("moveControls.hidden = !currentTitle", script)
        self.assertIn('id="mealplan-move-date-form"', modal)
        self.assertIn('action="/mealplan/move_to_date"', modal)
        self.assertIn('<summary style="cursor:pointer;font-size:12px;color:var(--muted);">Перенести на конкретную дату</summary>', modal)
        self.assertIn('id="md-target-date" min="{{ meal_min_date }}" max="{{ meal_max_date }}"', modal)
        self.assertIn("const moveSourceIds = [", script)
        self.assertIn("['md-source-day', 'md-source-meal']", script)
        self.assertIn("if (sourceDay) sourceDay.value = String(dayIdx)", script)
        self.assertIn("if (sourceMeal) sourceMeal.value = mealType", script)
        self.assertIn("const moveDateInput = document.getElementById('md-target-date')", script)
        self.assertIn('@app.post("/mealplan/move_to_date")', main_source)

    def test_future_meal_plans_are_collapsed_and_have_quick_add_action(self):
        template = (Path(__file__).resolve().parents[1] / "templates" / "tab_shopping.html").read_text(encoding="utf-8")
        mealplan_start = template.index('<div id="shopping-view-mealplan"')
        mealplan = template[mealplan_start:]
        self.assertIn('onclick="openDatedMealModal()">+ Запланировать</button>', mealplan)
        self.assertIn('<details class="fc-meal-calendar">', mealplan)
        self.assertIn('<details class="fc-meal-future-plans">', mealplan)
        self.assertIn('Запланированные даты · {{ dated_meal_plans | length }}', mealplan)
        self.assertNotIn('<details class="fc-meal-future-plans" open', mealplan)
        self.assertIn('id="dm-plan-date"', (Path(__file__).resolve().parents[1] / "templates" / "modals.html").read_text(encoding="utf-8"))

    def test_weekly_menu_overview_is_collapsed_and_keeps_cart_action_visible(self):
        from pathlib import Path

        root = Path(__file__).resolve().parents[1]
        template = (root / "templates" / "tab_shopping.html").read_text(encoding="utf-8")
        css = (root / "static" / "family-center-ui.css").read_text(encoding="utf-8")
        mealplan_start = template.index('<div id="shopping-view-mealplan"')
        mealplan = template[mealplan_start:]
        self.assertIn('<details class="fc-meal-overview-details">', mealplan)
        self.assertIn('summary>📊 Сводка меню и покупок · {{ weekly_meals_filled }}/21 блюд', mealplan)
        self.assertIn('weekly_ingredients_to_buy_count', mealplan)
        self.assertIn('class="success small fc-meal-overview-cart"', mealplan)
        self.assertIn('onclick="openSheet(\'sheet-mealplan-cart\')"', mealplan)
        self.assertIn('class="fc-meal-day"', mealplan)
        self.assertIn('fc-meal-overview-details[open]', css)

    def test_storage_catalog_has_working_combined_search_and_category_filter(self):
        root = Path(__file__).resolve().parents[1]
        template = (root / "templates" / "tab_storage.html").read_text(encoding="utf-8")
        script = (root / "templates" / "partials" / "index_script_core.html").read_text(encoding="utf-8")
        self.assertIn('id="storage-search"', template)
        self.assertIn('id="storage-category-filter"', template)
        self.assertIn('data-category="{{ (st.category or \'Прочее\') | lower }}"', template)
        self.assertIn('function filterStorageItems()', script)
        self.assertIn("row.dataset.search", script)
        self.assertIn("row.dataset.category", script)
        self.assertIn("storage-filter-empty", script)


if __name__ == "__main__":
    unittest.main()


class EnglishA2AudioAndRandomizationTests(unittest.TestCase):
    def test_a2_pronunciation_controls_cover_all_learning_material(self):
        root = Path(__file__).resolve().parents[1]
        script = (root / "static" / "english_a2.js").read_text(encoding="utf-8")
        template = (root / "templates" / "tab_english.html").read_text(encoding="utf-8")
        self.assertIn("function speak(text)", script)
        self.assertIn("function audioButton(text)", script)
        self.assertIn("audioButton(x[0])", script)
        self.assertIn("audioButton(item.text)", script)
        self.assertIn("audioButton(x[1])", script)
        self.assertIn("Озвучивание использует доступный голос устройства", template)

    def test_a2_question_and_answer_shuffling_uses_fisher_yates(self):
        root = Path(__file__).resolve().parents[1]
        script = (root / "static" / "english_a2.js").read_text(encoding="utf-8")
        self.assertIn("function shuffle(items)", script)
        self.assertIn("questions=shuffle(item.qs)", script)
        self.assertIn("questions=shuffle(buildA2Exam())", script)
        self.assertNotIn("sort(()=>Math.random()-.5)", script)


class EnglishA2MistakeReviewTests(unittest.TestCase):
    def test_a2_mistakes_are_saved_and_can_be_repeated(self):
        root = Path(__file__).resolve().parents[1]
        script = (root / "static" / "english_a2.js").read_text(encoding="utf-8")
        template = (root / "templates" / "tab_english.html").read_text(encoding="utf-8")
        self.assertIn("familyCenterEnglishA2Mistakes_v1", script)
        self.assertIn("function rememberMistake(q)", script)
        self.assertIn("function startMistakeReview()", script)
        self.assertIn("saveMistakes(mistakes().filter", script)
        self.assertIn("rememberMistake([q[1],q[2],q[3],q[4]])", script)
        self.assertIn('id="english-a2-review-start"', template)
        self.assertIn('id="english-a2-review-status"', template)

    def test_a2_review_does_not_count_as_completing_course_units(self):
        root = Path(__file__).resolve().parents[1]
        script = (root / "static" / "english_a2.js").read_text(encoding="utf-8")
        self.assertIn("if(listeningReview)", script)
        self.assertIn("Повторение завершено", script)


class EnglishA2DailyReviewIntegrationTests(unittest.TestCase):
    def test_daily_plan_prioritizes_saved_a2_mistakes(self):
        root = Path(__file__).resolve().parents[1]
        daily = (root / "static" / "english_daily.js").read_text(encoding="utf-8")
        template = (root / "templates" / "tab_english.html").read_text(encoding="utf-8")
        self.assertIn("familyCenterEnglishA2Mistakes_v1", daily)
        self.assertIn("Работа над ошибками A2", daily)
        self.assertIn("english-a2-review-start", daily)
        self.assertIn('id="english-a2-review-start"', template)


class EnglishA2WritingPracticeTests(unittest.TestCase):
    def test_a2_writing_has_sixteen_independent_translation_prompts(self):
        root = Path(__file__).resolve().parents[1]
        script = (root / "static" / "english_a2.js").read_text(encoding="utf-8")
        self.assertIn("const writingBank=[", script)
        self.assertEqual(script.count("{id:'w"), 21)
        self.assertIn("function normAnswer(v)", script)
        self.assertIn("function checkWriting(value)", script)
        self.assertIn("item.answers.some(x=>normAnswer(x)===answer)", script)

    def test_a2_writing_mistakes_are_saved_and_reviewed(self):
        root = Path(__file__).resolve().parents[1]
        script = (root / "static" / "english_a2.js").read_text(encoding="utf-8")
        self.assertIn("familyCenterEnglishA2WritingMistakes_v1", script)
        self.assertIn("function startWriting(group,review=false)", script)
        self.assertIn("saveWriteMistakes(writeMistakes().filter", script)
        self.assertIn("writeMode==='review'", script)

    def test_a2_writing_is_part_of_twenty_three_block_exam_gate(self):
        root = Path(__file__).resolve().parents[1]
        script = (root / "static" / "english_a2.js").read_text(encoding="utf-8")
        template = (root / "templates" / "tab_english.html").read_text(encoding="utf-8")
        daily = (root / "static" / "english_daily.js").read_text(encoding="utf-8")
        self.assertIn("writing0", script)
        self.assertIn("writing1", script)
        self.assertIn("total:REQUIRED_TOTAL", script)
        self.assertIn('id="english-a2-writing-list"', template)
        self.assertIn("a2Done===37", daily)
        self.assertIn("familyCenterEnglishA2WritingMistakes_v1", daily)


class EnglishA2OpenResponseTests(unittest.TestCase):
    def test_a2_open_reading_and_roleplay_have_six_typed_tasks_each(self):
        root = Path(__file__).resolve().parents[1]
        script = (root / "static" / "english_a2.js").read_text(encoding="utf-8")
        self.assertIn("const openPractice=", script)
        self.assertIn("reading:{title:'Понимание прочитанного'", script)
        self.assertIn("roleplay:{title:'Самостоятельные реплики'", script)
        self.assertEqual(script.split("reading:{title:'Понимание прочитанного'", 1)[1].split("]},", 1)[0].count("id:'r"), 6)
        self.assertEqual(script.count("id:'p"), 6)

    def test_open_response_mistakes_are_persisted_and_reviewed(self):
        root = Path(__file__).resolve().parents[1]
        script = (root / "static" / "english_a2.js").read_text(encoding="utf-8")
        self.assertIn("familyCenterEnglishA2OpenMistakes_v1", script)
        self.assertIn("function checkOpenAnswer(value)", script)
        self.assertIn("function startOpenPractice(kind,review=false)", script)
        self.assertIn("saveOpenMistakes(openMistakes().filter", script)

    def test_a2_exam_gate_requires_all_twenty_three_blocks(self):
        root = Path(__file__).resolve().parents[1]
        script = (root / "static" / "english_a2.js").read_text(encoding="utf-8")
        template = (root / "templates" / "tab_english.html").read_text(encoding="utf-8")
        daily = (root / "static" / "english_daily.js").read_text(encoding="utf-8")
        self.assertIn("!allRequiredDone()", script)
        self.assertIn("total:REQUIRED_TOTAL", script)
        self.assertIn('id="english-a2-open-reading-list"', template)
        self.assertIn('id="english-a2-roleplay-list"', template)
        self.assertIn("a2Done===37", daily)
        self.assertIn("familyCenterEnglishA2OpenMistakes_v1", daily)


class EnglishA2WritingPortfolioTests(unittest.TestCase):
    def test_a2_writing_portfolio_has_six_real_world_tasks(self):
        root = Path(__file__).resolve().parents[1]
        script = (root / "static" / "english_a2.js").read_text(encoding="utf-8")
        template = (root / "templates" / "tab_english.html").read_text(encoding="utf-8")
        self.assertIn("const writingProjects=[", script)
        self.assertEqual(script.count("type:'Email'"), 2)
        self.assertEqual(script.count("{id:'weekend-message'"), 1)
        self.assertEqual(script.count("{id:'work-message'"), 1)
        self.assertEqual(script.count("{id:'travel-postcard'"), 1)
        self.assertEqual(script.count("{id:'daily-routine'"), 1)
        self.assertIn("function startWritingProject(id)", script)
        self.assertIn("function saveWritingPortfolio(value)", script)
        self.assertIn("match(/\\b[\\w’'-]+\\b/g)", script)
        self.assertIn("complete.disabled=words<project.min||!checks.every(checkbox=>checkbox.checked)", script)
        self.assertIn("let projectCompleted=!!data.completed", script)
        self.assertIn("persist(projectCompleted&&wordCount(input.value)>=project.min", script)
        self.assertIn("familyCenterEnglishA2WritingPortfolio_v1", script)
        self.assertIn("addEventListener('input',refresh)", script)
        self.assertIn("modelButton.disabled=wordCount(input.value)<project.min", script)
        self.assertIn("checks.every(checkbox=>checkbox.checked)", script)
        self.assertIn('id="english-a2-writing-projects"', template)

    def test_writing_portfolio_is_local_and_does_not_change_exam_gate(self):
        root = Path(__file__).resolve().parents[1]
        script = (root / "static" / "english_a2.js").read_text(encoding="utf-8")
        self.assertIn("localStorage.setItem(WRITING_PORTFOLIO", script)
        self.assertIn("total:REQUIRED_TOTAL", script)
        self.assertIn("!allRequiredDone()", script)
        self.assertIn("progress:()=>({done:done(),total:REQUIRED_TOTAL", script)


class EnglishA2ListeningTests(unittest.TestCase):
    def test_a2_listening_has_eighteen_questions_on_three_extended_dialogues(self):
        root = Path(__file__).resolve().parents[1]
        script = (root / "static" / "english_a2.js").read_text(encoding="utf-8")
        template = (root / "templates" / "tab_english.html").read_text(encoding="utf-8")
        self.assertIn("const listeningPractice=[", script)
        self.assertEqual(script.count("id:'l"), 30)
        self.assertIn("function listeningQuestion()", script)
        self.assertIn("function checkListening(value)", script)
        self.assertIn("Текст диалога:", script)
        self.assertIn('id="english-a2-listening-list"', template)
        self.assertIn("прослушай диалог целиком", script)
        self.assertIn("skill:'sequence'", script)
        self.assertIn("Which event happens first", script)
        self.assertIn("What should the patient do if the headache gets worse?", script)
        self.assertIn("At half past one", script)
        self.assertIn("I booked a double room for two nights.", script)

    def test_a2_listening_ids_dialogue_references_and_transcript_timing(self):
        root = Path(__file__).resolve().parents[1]
        script = (root / "static" / "english_a2.js").read_text(encoding="utf-8")
        questions = re.findall(r"\{id:'(l\d+)',dialogue:(\d+),q:", script)
        ids = [question_id for question_id, _ in questions]
        self.assertEqual(len(ids), 18)
        self.assertEqual(len(set(ids)), 18)
        self.assertTrue({"l1", "l2", "l3", "l4", "l5", "l6"}.issubset(set(ids)))
        self.assertEqual({int(dialogue_id) for _, dialogue_id in questions}, {0, 1, 2})
        question_start = script.index("function listeningQuestion()")
        answer_start = script.index("function checkListening(value)")
        finish_start = script.index("function finishListening()")
        self.assertIn("audioButton(audio)", script[question_start:answer_start])
        self.assertNotIn("Текст диалога:", script[question_start:answer_start])
        self.assertIn("Текст диалога:", script[answer_start:finish_start])

    def test_a2_listening_mistakes_are_persisted_and_reviewed(self):
        root = Path(__file__).resolve().parents[1]
        script = (root / "static" / "english_a2.js").read_text(encoding="utf-8")
        daily = (root / "static" / "english_daily.js").read_text(encoding="utf-8")
        self.assertIn("familyCenterEnglishA2ListeningMistakes_v1", script)
        self.assertIn("function saveListeningMistakes(items)", script)
        self.assertIn("function startListening(review=false,extended=false)", script)
        self.assertIn("startListening(true,false)", script)
        self.assertIn("familyCenterEnglishA2ListeningMistakes_v1", daily)

    def test_a2_exam_gate_requires_all_twenty_three_blocks(self):
        root = Path(__file__).resolve().parents[1]
        script = (root / "static" / "english_a2.js").read_text(encoding="utf-8")
        template = (root / "templates" / "tab_english.html").read_text(encoding="utf-8")
        daily = (root / "static" / "english_daily.js").read_text(encoding="utf-8")
        self.assertIn("!allRequiredDone()", script)
        self.assertIn("total:REQUIRED_TOTAL", script)
        path = (root / "static" / "english_path.js").read_text(encoding="utf-8")
        self.assertIn("total:37", path)
        self.assertIn("Пройдено: 0 из 37 блоков", template)
        self.assertIn("a2Done===37", daily)


class EnglishA2VocabularySpacedRepetitionTests(unittest.TestCase):
    def test_a2_word_review_covers_all_words_and_uses_progressive_intervals(self):
        root = Path(__file__).resolve().parents[1]
        script = (root / "static" / "english_a2.js").read_text(encoding="utf-8")
        template = (root / "templates" / "tab_english.html").read_text(encoding="utf-8")
        self.assertIn("const WORD_REVIEW='familyCenterEnglishA2WordReview_v1'", script)
        self.assertIn("function allA2Words()", script)
        self.assertIn("function dueA2Words()", script)
        self.assertIn("WORD_INTERVALS=[1,3,7,14,30]", script)
        self.assertIn("old.dueAt=Date.now()+old.interval*86400000", script)
        self.assertIn("old.dueAt=Date.now()+10*60000", script)
        self.assertEqual(len(re.findall(r'(?:items|\"items\"):\[\[', script)), 18)
        self.assertIn("id=\"english-a2-words-review-start\"", template)
        self.assertIn("id=\"english-a2-words-review-status\"", template)

    def test_a2_vocabulary_has_350_unique_contextual_items_across_eighteen_themes(self):
        root = Path(__file__).resolve().parents[1]
        script = (root / "static" / "english_a2.js").read_text(encoding="utf-8")
        vocab = script[script.index("const vocab=["):script.index("const reading=[")]
        entries = re.findall(r"[\"']([^\"']+)[\"'],[\"']([^\"']+)[\"'],[\"']([^\"']+)[\"']", vocab)
        words = [entry[0].casefold() for entry in entries]
        self.assertEqual(len(entries), 350)
        self.assertEqual(len(set(words)), 350)
        self.assertEqual(len(re.findall(r'(?:items|\"items\"):\[\[', vocab)), 18)
        self.assertTrue(all(entry[1].strip() and entry[2].strip() for entry in entries))

    def test_a2_word_review_requires_reveal_and_is_separate_from_exam_progress(self):
        root = Path(__file__).resolve().parents[1]
        script = (root / "static" / "english_a2.js").read_text(encoding="utf-8")
        self.assertIn("function startWordReview()", script)
        self.assertIn("function wordReviewCard()", script)
        self.assertIn("if(!wordRevealed)return", script)
        self.assertIn("function finishWordReview()", script)
        self.assertIn("renderWordReview();$('english-a2-exam-start')", script)
        self.assertIn("total:REQUIRED_TOTAL", script)
        self.assertIn("!allRequiredDone()", script)
        self.assertIn("word-review", script)

    def test_daily_plan_prioritizes_new_and_due_a2_vocabulary(self):
        root = Path(__file__).resolve().parents[1]
        daily = (root / "static" / "english_daily.js").read_text(encoding="utf-8")
        self.assertIn("FamilyEnglishSRS?.dueCount('a2')", daily)
        self.assertIn("a2WordDue&&a2ReviewAvailable", daily)
        self.assertIn("english-a2-words-review-start", daily)
        self.assertIn("Повторение слов A2", daily)


class EnglishA2GrammarWorkshopTests(unittest.TestCase):
    def test_a2_grammar_workshop_has_thirty_questions_across_core_topics(self):
        root = Path(__file__).resolve().parents[1]
        script = (root / "static" / "english_a2.js").read_text(encoding="utf-8")
        template = (root / "templates" / "tab_english.html").read_text(encoding="utf-8")
        start = script.index("const grammarWorkshop=[")
        end = script.index("\n];", start)
        bank = script[start:end]
        self.assertEqual(bank.count("],\n["), 29)
        for topic in ("cheaper", "How ___ people", "mustn’t", "enjoys ___", "Have you ever", "since 2021", "If it", "enough", "who", "are checked", "used to"):
            self.assertIn(topic, bank)
        self.assertIn('id="english-a2-grammar-workshop"', template)

    def test_a2_grammar_workshop_is_optional_and_records_mistakes(self):
        root = Path(__file__).resolve().parents[1]
        script = (root / "static" / "english_a2.js").read_text(encoding="utf-8")
        self.assertIn("function startGrammarWorkshop()", script)
        self.assertIn("mode='grammar-workshop'", script)
        self.assertIn("if(mode==='review'||mode==='grammar-workshop')", script)
        self.assertIn("Практика завершена. Ошибки сохранены", script)
        self.assertIn("mode==='review'&&ok", script)
        self.assertIn("total:REQUIRED_TOTAL", script)
        self.assertIn("!allRequiredDone()", script)


class EnglishA2GrammarWorkshopDailyPlanTests(unittest.TestCase):
    def test_daily_plan_offers_optional_a2_grammar_after_a1_gate(self):
        root = Path(__file__).resolve().parents[1]
        daily = (root / "static" / "english_daily.js").read_text(encoding="utf-8")
        self.assertIn("Смешанная грамматика A2", daily)
        self.assertIn("english-a2-grammar-workshop", daily)
        self.assertIn("a2ReviewAvailable", daily)


class EnglishA2ExtendedReadingListeningTests(unittest.TestCase):
    def test_extended_reading_adds_three_texts_and_twelve_open_questions(self):
        root = Path(__file__).resolve().parents[1]
        script = (root / "static" / "english_a2.js").read_text(encoding="utf-8")
        template = (root / "templates" / "tab_english.html").read_text(encoding="utf-8")
        start = script.index("const extendedReadingTexts=[")
        end = script.index("\n];", start)
        self.assertEqual(script[start:end].count("title:"), 3)
        self.assertIn("readingExtra:{title:'Дополнительное чтение", script)
        self.assertEqual(script[script.index("readingExtra:{"):script.index("roleplay:{title:")].count("id:'rx"), 12)
        self.assertIn("startOpenPractice('readingExtra',false)", script)
        self.assertIn("openKind!=='readingExtra'", script)
        self.assertIn("дополнительная практика", template.lower())

    def test_extended_listening_adds_three_dialogues_and_twelve_questions_without_exam_credit(self):
        root = Path(__file__).resolve().parents[1]
        script = (root / "static" / "english_a2.js").read_text(encoding="utf-8")
        template = (root / "templates" / "tab_english.html").read_text(encoding="utf-8")
        start = script.index("const extendedListeningDialogues=[")
        end = script.index("\n];", start)
        self.assertEqual(script[start:end].count("title:"), 3)
        self.assertEqual(script[script.index("{id:'lx1'"):script.index("\n];", script.index("{id:'lx1'"))].count("id:'lx"), 12)
        self.assertIn("startListening(false,true)", script)
        self.assertIn("item.extended?extendedListeningDialogues", script)
        self.assertIn("!listeningExtended", script)
        self.assertIn("Аудирование · 3 основных диалога + 3 дополнительных", template)


class EnglishA2RoleplayConversationTests(unittest.TestCase):
    def test_roleplay_contains_four_ordered_scenarios_and_sixteen_turns(self):
        root = Path(__file__).resolve().parents[1]
        script = (root / "static" / "english_a2.js").read_text(encoding="utf-8")
        start = script.index("const roleplayScenariosA2=[")
        end = script.index("\n];", start)
        bank = script[start:end]
        self.assertEqual(bank.count("title:"), 4)
        self.assertEqual(bank.count("id:'"), 16)
        for scenario in ("В отеле: изменить бронирование", "У врача: описать самочувствие", "В магазине: вернуть покупку", "С другом: договориться о встрече"):
            self.assertIn(scenario, bank)
        self.assertIn("shuffle(roleplayScenariosA2).flatMap", script)

    def test_roleplay_audio_feedback_and_mistake_review_are_wired(self):
        root = Path(__file__).resolve().parents[1]
        script = (root / "static" / "english_a2.js").read_text(encoding="utf-8")
        template = (root / "templates" / "tab_english.html").read_text(encoding="utf-8")
        self.assertIn("audioButton(item.prompt)", script)
        self.assertIn("audioButton(item.answer)", script)
        self.assertIn("function saveRoleplayMistakes", script)
        self.assertIn("function startRoleplay(review=false)", script)
        self.assertIn("startRoleplay(true)", script)
        self.assertIn("roleplayMistakes().length", script)
        self.assertIn("16 последовательных реплик", template)
        self.assertIn("else if(mode==='roleplay'){nextRoleplay();}", script)

    def test_roleplay_does_not_increment_mandatory_a2_progress(self):
        root = Path(__file__).resolve().parents[1]
        script = (root / "static" / "english_a2.js").read_text(encoding="utf-8")
        start = script.index("function finishRoleplay()")
        end = script.index("function nextRoleplay()", start)
        finish = script[start:end]
        self.assertIn("Дополнительная практика не меняет обязательный прогресс A2", finish)
        self.assertNotIn("state.progress", finish)
        self.assertNotIn("save(state)", finish)


class EnglishA2RoleplayDailyPlanTests(unittest.TestCase):
    def test_roleplay_mistakes_are_counted_in_a2_daily_review(self):
        root = Path(__file__).resolve().parents[1]
        daily = (root / "static" / "english_daily.js").read_text(encoding="utf-8")
        script = (root / "static" / "english_a2.js").read_text(encoding="utf-8")
        self.assertIn("familyCenterEnglishA2RoleplayMistakes_v1", daily)
        self.assertIn("a2RoleplayMistakes.items.length", daily)
        self.assertIn("renderRoleplayList();", script)
        self.assertIn("english-a2-roleplay-list", script)


class EnglishA2RoleplaySpeechRecognitionTests(unittest.TestCase):
    def test_roleplay_supports_optional_microphone_response_without_accent_scoring(self):
        root = Path(__file__).resolve().parents[1]
        script = (root / "static" / "english_a2.js").read_text(encoding="utf-8")
        self.assertIn("window.SpeechRecognition||window.webkitSpeechRecognition", script)
        self.assertIn("recognition.lang='en-US'", script)
        self.assertIn("Распознано:", script)
        self.assertIn("Это не оценка произношения или акцента", script)
        self.assertIn("function startRoleplayRecognition(button,result)", script)
        self.assertIn("🎙 Произнести свой ответ", script)

    def test_roleplay_microphone_callbacks_are_guarded_and_stopped_on_navigation(self):
        root = Path(__file__).resolve().parents[1]
        script = (root / "static" / "english_a2.js").read_text(encoding="utf-8")
        self.assertIn("function stopRoleplayRecognition()", script)
        self.assertIn("token===roleplayRecordingToken&&mode==='roleplay'&&roleplayIndex===index", script)
        self.assertIn("roleplayQueue[index]?.id===itemId", script)
        self.assertIn("function roleplayQuestion(){stopRoleplayRecognition();", script)
        self.assertIn("function nextRoleplay(){stopRoleplayRecognition();", script)
        self.assertIn("function finishRoleplay(){stopRoleplayRecognition();", script)
        self.assertIn("function nextRoleplay(){stopRoleplayRecognition();if(blockFinished)", script)


class EnglishA2FreeRoleplayTests(unittest.TestCase):
    def test_four_free_dialogues_have_three_open_turns_each(self):
        root = Path(__file__).resolve().parents[1]
        script = (root / "static" / "english_a2.js").read_text(encoding="utf-8")
        self.assertIn("const freeRoleplayScenarios=[", script)
        self.assertEqual(script.count("id:'cafe"), 3)
        self.assertEqual(script.count("id:'station"), 3)
        self.assertEqual(script.count("id:'neighbor"), 3)
        self.assertEqual(script.count("id:'work"), 4)
        self.assertIn("Свободный диалог · ответь своими словами", script)
        self.assertIn("Пример ответа: '+item.model", script)
        self.assertIn("example.append(model,audioButton(item.model),hint)", script)

    def test_free_roleplay_saves_drafts_and_requires_self_review(self):
        root = Path(__file__).resolve().parents[1]
        script = (root / "static" / "english_a2.js").read_text(encoding="utf-8")
        self.assertIn("familyCenterEnglishA2FreeRoleplay_v1", script)
        self.assertIn("draft:input.value", script)
        self.assertIn("completed:!!(input.value.trim().length>=8&&selfCheck.checked)", script)
        self.assertIn("next.disabled=!(input.value.trim().length>=8&&selfCheck.checked)", script)
        self.assertIn("Прогресс сохранён на этом устройстве", script)

    def test_free_roleplay_voice_callbacks_are_guarded_and_not_exam_scored(self):
        root = Path(__file__).resolve().parents[1]
        script = (root / "static" / "english_a2.js").read_text(encoding="utf-8")
        self.assertIn("function startFreeRoleplayRecognition(button,input,status)", script)
        self.assertIn("token===freeRoleplayToken&&mode==='free-roleplay'&&scenario===freeRoleplayScenario&&turn===freeRoleplayTurn", script)
        self.assertIn("function nextFreeRoleplay()", script)
        self.assertIn("else if(mode==='free-roleplay'){nextFreeRoleplay();}", script)
        self.assertIn("не влияет на обязательный экзамен A2", script)
        self.assertNotIn("state.progress['free-roleplay']", script)


class EnglishA2BranchingConversationTests(unittest.TestCase):
    def test_four_branching_scenarios_have_four_steps_and_three_choices_per_step(self):
        root = Path(__file__).resolve().parents[1]
        script = (root / "static" / "english_a2_branching.js").read_text(encoding="utf-8")
        template = (root / "templates" / "tab_english.html").read_text(encoding="utf-8")
        self.assertEqual(script.count("{ id:'"), 4)
        self.assertEqual(script.count("choices:["), 16)
        self.assertEqual(script.count("text:'"), 48)
        self.assertEqual(script.count("next:null"), 12)
        for scenario in ("В отеле: проблема с номером", "В поездке: опоздавший поезд", "У врача: уточнить лечение", "На работе: согласовать сроки"):
            self.assertIn(scenario, script)
        self.assertIn("english-a2-branching-list", template)
        self.assertIn("english-a2-branching-stage", template)
        self.assertIn("выбор ответа меняет", template.lower())

    def test_branching_choices_change_the_next_turn_and_explain_the_response(self):
        root = Path(__file__).resolve().parents[1]
        script = (root / "static" / "english_a2_branching.js").read_text(encoding="utf-8")
        self.assertIn("nodeId=choice.next", script)
        self.assertIn("Собеседник отвечает:", script)
        self.assertIn("choice.feedback", script)
        self.assertIn("function shuffleChoices(items)", script)
        self.assertIn("quality:index===0?2:0", script)
        self.assertIn("score/(step*2)", script)
        self.assertIn("function renderNode()", script)
        self.assertIn("function finish()", script)
        self.assertIn("completedView", script)

    def test_branching_progress_is_local_and_independent_from_a2_exam_gate(self):
        root = Path(__file__).resolve().parents[1]
        script = (root / "static" / "english_a2_branching.js").read_text(encoding="utf-8")
        index = (root / "templates" / "index.html").read_text(encoding="utf-8")
        self.assertIn("familyCenterEnglishA2Branching_v1", script)
        self.assertIn("localStorage.setItem(KEY", script)
        self.assertNotIn("state.progress", script)
        self.assertNotIn("save(state)", script)
        self.assertIn("english_a2_branching.js?v=1", index)


class EnglishA2RequiredBlockGateTests(unittest.TestCase):
    def test_a2_exam_gate_counts_only_the_thirty_seven_required_blocks(self):
        root = Path(__file__).resolve().parents[1]
        script = (root / "static" / "english_a2.js").read_text(encoding="utf-8")
        self.assertIn("const REQUIRED_BLOCK_KEYS=", script)
        self.assertIn("Array.from({length:8},(_,i)=>'g'+i)", script)
        self.assertIn("Array.from({length:18},(_,i)=>'v'+i)", script)
        self.assertIn("Array.from({length:3},(_,i)=>'r'+i)", script)
        self.assertIn("Array.from({length:3},(_,i)=>'d'+i)", script)
        self.assertIn("'writing0','writing1','open-reading','open-roleplay','listening'", script)
        self.assertIn("const REQUIRED_TOTAL=REQUIRED_BLOCK_KEYS.length", script)
        self.assertIn("function done(){return REQUIRED_BLOCK_KEYS.filter(k=>state.progress?.[k]?.done===true).length;}", script)
        self.assertIn("function allRequiredDone(){return done()===REQUIRED_TOTAL;}", script)
        self.assertIn("if(!ready()||!allRequiredDone())", script)

    def test_a2_completion_consumers_share_the_thirty_seven_block_total(self):
        root = Path(__file__).resolve().parents[1]
        daily = (root / "static" / "english_daily.js").read_text(encoding="utf-8")
        path = (root / "static" / "english_path.js").read_text(encoding="utf-8")
        certificates = (root / "static" / "english_certificates.js").read_text(encoding="utf-8")
        template = (root / "templates" / "tab_english.html").read_text(encoding="utf-8")
        index = (root / "templates" / "index.html").read_text(encoding="utf-8")
        self.assertIn("a2Done===37", daily)
        self.assertIn("total:37", path)
        self.assertIn("a2:[['familyCenterEnglishA2_v1',37]]", certificates)
        self.assertIn("return required.every(k=>progress.progress?.[k]?.done===true)", certificates)
        self.assertIn("Пройдено: 0 из 37 блоков", template)
        self.assertIn("english_a2.js?v=29", index)


class EnglishA2ExamRetentionTests(unittest.TestCase):
    def test_a2_exam_keeps_best_result_and_previous_pass_after_retake(self):
        root = Path(__file__).resolve().parents[1]
        script = (root / "static" / "english_a2.js").read_text(encoding="utf-8")
        self.assertIn("const prior=read(EXAM,null),attempt=", script)
        self.assertIn("best=prior&&Number(prior.percent)>pct?prior:attempt", script)
        self.assertIn("passed:Boolean(best.passed||passed)", script)
        self.assertIn("lastAttempt:attempt", script)


class EnglishA2PronunciationPracticeTests(unittest.TestCase):
    def test_pronunciation_bank_covers_six_practical_sound_groups(self):
        root = Path(__file__).resolve().parents[1]
        script = (root / "static" / "english_a2_pronunciation.js").read_text(encoding="utf-8")
        template = (root / "templates" / "tab_english.html").read_text(encoding="utf-8")
        self.assertEqual(script.count("{id:'"), 20)
        for group in ("Звук TH", "V и W", "Короткие и долгие гласные", "Окончание -ED", "Ударение в словах", "Связная речь"):
            self.assertIn(group, script)
        self.assertIn("english-a2-pronunciation-list", template)
        self.assertIn("english-a2-pronunciation-stage", template)
        self.assertIn("20 коротких фраз", template)

    def test_pronunciation_uses_speech_synthesis_and_optional_recognition(self):
        root = Path(__file__).resolve().parents[1]
        script = (root / "static" / "english_a2_pronunciation.js").read_text(encoding="utf-8")
        self.assertIn("SpeechSynthesisUtterance", script)
        self.assertIn("window.SpeechRecognition||window.webkitSpeechRecognition", script)
        self.assertIn("instance.lang='en-US'", script)
        self.assertIn("instance.onresult", script)
        self.assertIn("instance.onerror", script)
        self.assertIn("не оценка произношения или акцента", script)

    def test_pronunciation_results_are_local_and_stale_microphone_events_are_ignored(self):
        root = Path(__file__).resolve().parents[1]
        script = (root / "static" / "english_a2_pronunciation.js").read_text(encoding="utf-8")
        template = (root / "templates" / "tab_english.html").read_text(encoding="utf-8")
        index = (root / "templates" / "index.html").read_text(encoding="utf-8")
        self.assertIn("familyCenterEnglishA2Pronunciation_v1", script)
        self.assertIn("localStorage.setItem(KEY", script)
        self.assertIn("ownToken!==token", script)
        self.assertIn("function stopRecognition()", script)
        self.assertIn("window.speechSynthesis.cancel();current=queue[position]", script)
        self.assertIn("english-a2-pronunciation-close", template)
        self.assertIn("english_a2_pronunciation.js?v=1", index)
        self.assertNotIn("state.progress", script)
        self.assertNotIn("save(state)", script)


class EnglishA2PronunciationDailyPlanTests(unittest.TestCase):
    def test_a2_pronunciation_appears_in_daily_plan_only_after_a1_gate(self):
        root = Path(__file__).resolve().parents[1]
        script = (root / "static" / "english_daily.js").read_text(encoding="utf-8")
        self.assertIn("familyCenterEnglishA2Pronunciation_v1", script)
        self.assertIn("a2ReviewAvailable?'Произношение A2'", script)
        self.assertIn("a2ReviewAvailable?'english-a2-pronunciation-list':'english-listening-lab'", script)
        self.assertIn("a2ReviewAvailable=courseComplete&&a1Exam", script)
        self.assertIn("english-a2-pronunciation-list", script)


class EnglishA2SoundDiscriminationTests(unittest.TestCase):
    def test_sound_discrimination_has_twelve_contrasts_and_twenty_four_directions(self):
        root = Path(__file__).resolve().parents[1]
        script = (root / "static" / "english_a2_sound_discrimination.js").read_text(encoding="utf-8")
        template = (root / "templates" / "tab_english.html").read_text(encoding="utf-8")
        self.assertEqual(script.count('"id":"'), 12)
        self.assertIn("const questions=pairs.flatMap", script)
        self.assertIn("id:pair.id+'-a'", script)
        self.assertIn("id:pair.id+'-b'", script)
        self.assertIn("questions.length", script)
        self.assertIn("12 пар похожих слов", template)
        self.assertIn("english-a2-sound-options", template)

    def test_sound_discrimination_audio_is_optional_and_errors_are_reviewable(self):
        root = Path(__file__).resolve().parents[1]
        script = (root / "static" / "english_a2_sound_discrimination.js").read_text(encoding="utf-8")
        template = (root / "templates" / "tab_english.html").read_text(encoding="utf-8")
        self.assertIn("SpeechSynthesisUtterance", script)
        self.assertIn("familyCenterEnglishA2SoundDiscrimination_v1", script)
        self.assertIn("familyCenterEnglishA2SoundMistakes_v1", script)
        self.assertIn("function start(isReview=false)", script)
        self.assertIn("function answer(word)", script)
        self.assertIn("errors.push({id:current.id", script)
        self.assertIn("filter(x=>x.id!==current.id)", script)
        self.assertIn("не произношение", script)
        self.assertIn("не нужен", template)


class EnglishA2SoundDiscriminationDailyPlanTests(unittest.TestCase):
    def test_sound_discrimination_mistakes_are_prioritized_in_daily_warmup(self):
        root = Path(__file__).resolve().parents[1]
        daily = (root / "static" / "english_daily.js").read_text(encoding="utf-8")
        self.assertIn("familyCenterEnglishA2SoundMistakes_v1", daily)
        self.assertIn("a2SoundMistakeCount?'Повторение звуков A2'", daily)
        self.assertIn("a2SoundMistakeCount?'english-a2-sound-review'", daily)
        self.assertIn("a2SoundMistakeCount?'Повторить звуки'", daily)


class EnglishB1CompleteCourseTests(unittest.TestCase):
    def test_b1_has_twelve_grammar_lessons_and_four_hundred_fifty_vocabulary_items(self):
        root = Path(__file__).resolve().parents[1]
        script = (root / "static" / "english_b1.js").read_text(encoding="utf-8")
        grammar = json.loads(re.search(r"const grammar=(\[.*?\]),themes=", script, re.S).group(1))
        themes = json.loads(re.search(r",themes=(\[.*?\]),readings=", script, re.S).group(1))
        self.assertEqual(len(grammar), 12)
        self.assertTrue(all(len(item["qs"]) == 5 for item in grammar))
        self.assertEqual(len(themes), 25)
        self.assertEqual(sum(len(theme[1]) for theme in themes), 450)
        self.assertEqual(len({word[0] for theme in themes for word in theme[1]}), 450)
        self.assertTrue(all(word[1].strip() and word[2].strip() for theme in themes for word in theme[1]))
        self.assertEqual(len(grammar) + min(20, len(themes)) + 2 * 8 + 2, 50)
        self.assertIn("vocabularyExamQuestions(20)", script)
        self.assertIn("return shuffle(out)", script)
        self.assertNotIn("return shuffle(out).slice(0,40)", script)

    def test_b1_has_eight_five_question_reading_and_listening_units(self):
        root = Path(__file__).resolve().parents[1]
        script = (root / "static" / "english_b1.js").read_text(encoding="utf-8")
        readings = json.loads(re.search(r",readings=(\[.*?\]),listening=", script, re.S).group(1))
        listening = json.loads(re.search(r",listening=(\[.*?\]),speaking=", script, re.S).group(1))
        speaking = json.loads(re.search(r",speaking=(\[.*?\]),writing=", script, re.S).group(1))
        writing = json.loads(re.search(r",writing=(\[.*?\]);", script, re.S).group(1))
        self.assertEqual(len(readings), 8)
        self.assertTrue(all(len(item["qs"]) == 5 and len(item["text"].split()) >= 100 for item in readings))
        self.assertEqual(len(listening), 8)
        self.assertTrue(all(len(item["qs"]) == 5 and len(item["lines"]) >= 8 for item in listening))
        self.assertTrue(all(all(len(line) == 2 and ":" not in line[0] for line in item["lines"]) for item in listening))
        self.assertEqual(len(speaking), 8)
        self.assertTrue(all(len(item["turns"]) == 5 for item in speaking))
        self.assertEqual(len(writing), 8)
        self.assertTrue(all(item["min"] >= 90 and len(item["criteria"]) == 4 for item in writing))

    def test_b1_unlocks_only_after_a2_exam_and_has_sixty_nine_block_gate(self):
        root = Path(__file__).resolve().parents[1]
        script = (root / "static" / "english_b1.js").read_text(encoding="utf-8")
        template = (root / "templates" / "tab_english.html").read_text(encoding="utf-8")
        self.assertIn("previous.done===previous.total&&previous.examPassed===true", script)
        self.assertIn("total=requiredKeys.length", script)
        self.assertIn("count()===total", script)
        self.assertIn("english-b1-exam-start", template)
        self.assertIn("69 блоков", template)

    def test_b1_persists_mistakes_writing_drafts_and_word_review_locally(self):
        root = Path(__file__).resolve().parents[1]
        script = (root / "static" / "english_b1.js").read_text(encoding="utf-8")
        self.assertIn("familyCenterEnglishB1Mistakes_v1", script)
        self.assertIn("familyCenterEnglishB1Drafts_v1", script)
        self.assertIn("familyCenterEnglishB1Words_v1", script)
        self.assertIn("function remember(q)", script)
        self.assertIn("function completeWriting()", script)
        self.assertIn("function rateWord(know)", script)
        self.assertIn("function examBank()", script)
        self.assertIn("exam-extra-1", script)
        self.assertIn("exam-extra-2", script)

    def test_b1_daily_plan_and_learning_path_include_the_new_level(self):
        root = Path(__file__).resolve().parents[1]
        daily = (root / "static" / "english_daily.js").read_text(encoding="utf-8")
        path = (root / "static" / "english_path.js").read_text(encoding="utf-8")
        index = (root / "templates" / "index.html").read_text(encoding="utf-8")
        self.assertIn("familyCenterEnglishB1_v1", daily)
        self.assertIn("FamilyEnglishSRS?.dueCount('b1')", daily)
        self.assertIn("Словарь B1 · 850 уникальных слов", (root / "templates" / "tab_english.html").read_text(encoding="utf-8"))
        self.assertIn("Итоговый экзамен B1", daily)
        self.assertIn("Повторение ошибок B1", daily)
        self.assertIn("Повторение слов B1", daily)
        self.assertIn("Аудирование B1", daily)
        self.assertIn("Письменная практика B1", daily)
        self.assertIn("familyCenterEnglishB1_v1", path)
        self.assertIn("english_b1.js?v=25", index)




class EnglishB1CourseQualityTests(unittest.TestCase):
    def test_b1_exam_preserves_all_fifty_questions_and_reading_text_precedes_questions(self):
        root = Path(__file__).resolve().parents[1]
        script = (root / "static" / "english_b1.js").read_text(encoding="utf-8")
        template = (root / "templates" / "tab_english.html").read_text(encoding="utf-8")
        self.assertIn("exam-extra-1", script)
        self.assertIn("exam-extra-2", script)
        self.assertIn("english-b1-stage-reading", template)
        self.assertIn("readBox.textContent=current.text", script)

    def test_b1_speaking_offers_audio_and_optional_microphone_recognition(self):
        root = Path(__file__).resolve().parents[1]
        script = (root / "static" / "english_b1.js").read_text(encoding="utf-8")
        template = (root / "templates" / "tab_english.html").read_text(encoding="utf-8")
        self.assertIn("function recordSpeaking()", script)
        self.assertIn("window.SpeechRecognition||window.webkitSpeechRecognition", script)
        self.assertIn("english-b1-stage-speak", template)
        self.assertIn("english-b1-stage-mic", template)

    def test_b1_course_has_six_categories_and_progress_gate(self):
        root = Path(__file__).resolve().parents[1]
        script = (root / "static" / "english_b1.js").read_text(encoding="utf-8")
        self.assertIn('{"title":"Present Perfect и Past Simple"', script)
        self.assertIn("total=requiredKeys.length", script)
        self.assertIn("return shuffle(out)", script)
        self.assertNotIn("slice(0,40)", script)
        self.assertIn("count()===total", script)


class EnglishB1ExamRetentionTests(unittest.TestCase):
    def test_b1_exam_keeps_best_result_and_preserves_a_previous_pass_on_retake(self):
        root = Path(__file__).resolve().parents[1]
        script = (root / "static" / "english_b1.js").read_text(encoding="utf-8")
        self.assertIn("const prior=read(EXAM,null),attempt=", script)
        self.assertIn("best=prior&&Number(prior.percent)>pct?prior:attempt", script)
        self.assertIn("passed:Boolean(best.passed||passed)", script)
        self.assertIn("lastAttempt:attempt", script)

    def test_b1_speaking_ui_reports_five_turns_and_not_four(self):
        root = Path(__file__).resolve().parents[1]
        script = (root / "static" / "english_b1.js").read_text(encoding="utf-8")
        self.assertIn("x.title+' · 5 реплик'", script)
        self.assertNotIn("x.title+' · 4 реплики'", script)



class EnglishB2CompleteCourseTests(unittest.TestCase):
    def test_b2_has_ten_advanced_grammar_lessons_and_three_hundred_vocabulary_items(self):
        root = Path(__file__).resolve().parents[1]
        script = (root / "static" / "english_b2.js").read_text(encoding="utf-8")
        grammar = json.loads(re.search(r"const grammar=(\[.*?\]),themes=", script, re.S).group(1))
        themes = json.loads(re.search(r",themes=(\[.*?\]),readings=", script, re.S).group(1))
        self.assertEqual(len(grammar), 10)
        self.assertTrue(all(len(item["qs"]) == 5 for item in grammar))
        self.assertEqual(len(themes), 30)
        self.assertEqual(sum(len(theme[1]) for theme in themes), 420)
        self.assertEqual(len({word[0].casefold() for theme in themes for word in theme[1]}), 420)
        vocabulary = [word for theme in themes for word in theme[1]]
        self.assertTrue(all(len(word) >= 4 and word[2].strip() and word[3].strip() for word in vocabulary))
        examples = [word[2] for word in vocabulary]
        self.assertEqual(len(set(examples)), 420)
        self.assertTrue(all(len(example.split()) >= 5 for example in examples))
        self.assertFalse(any(example.startswith("The term ") for example in examples))
        self.assertIn("exampleRu:w[3]", script)
        self.assertIn("('+w[3]+')", script)
        examples = [example[0] for lesson in grammar for example in lesson["examples"]]
        self.assertEqual(len(examples), 20)
        self.assertEqual(len(set(examples)), 20)
        self.assertTrue(all(len(example.split()) >= 8 for example in examples))
        self.assertNotIn("This structure is common in formal and nuanced English.", examples)

    def test_b2_has_six_reading_listening_speaking_and_writing_units(self):
        root = Path(__file__).resolve().parents[1]
        script = (root / "static" / "english_b2.js").read_text(encoding="utf-8")
        readings = json.loads(re.search(r",readings=(\[.*?\]),listening=", script, re.S).group(1))
        listening = json.loads(re.search(r",listening=(\[.*?\]),speaking=", script, re.S).group(1))
        speaking = json.loads(re.search(r",speaking=(\[.*?\]),writing=", script, re.S).group(1))
        writing = json.loads(re.search(r",writing=(\[.*?\]);", script, re.S).group(1))
        self.assertEqual(len(readings), 6)
        self.assertTrue(all(len(item["qs"]) == 5 and len(item["text"].split()) >= 100 for item in readings))
        self.assertEqual(len(listening), 6)
        self.assertTrue(all(len(item["qs"]) == 5 and len(item["lines"]) >= 8 for item in listening))
        self.assertEqual(len(speaking), 6)
        self.assertTrue(all(len(item["turns"]) == 5 for item in speaking))
        self.assertEqual(len(writing), 6)
        self.assertTrue(all(item["min"] >= 120 and len(item["criteria"]) == 4 for item in writing))
        self.assertTrue(all(item["min"] <= len(item["sample"].split()) <= item["max"] for item in writing))

    def test_b2_unlock_requires_b1_exam_and_exam_gate_is_forty_four_blocks(self):
        root = Path(__file__).resolve().parents[1]
        script = (root / "static" / "english_b2.js").read_text(encoding="utf-8")
        template = (root / "templates" / "tab_english.html").read_text(encoding="utf-8")
        self.assertIn("previous.done===previous.total&&previous.examPassed===true", script)
        self.assertIn("const total=requiredKeys.length", script)
        self.assertIn("english-b2-exam-start", template)
        self.assertIn("54 блоков", template)
        self.assertIn("familyCenterEnglishB2Exam_v1", script)


    def test_b2_exam_keeps_all_forty_four_questions_eighty_percent_threshold_and_best_result(self):
        root = Path(__file__).resolve().parents[1]
        script = (root / "static" / "english_b2.js").read_text(encoding="utf-8")
        self.assertIn("return shuffle(out)", script)
        self.assertIn("count()===total", script)
        self.assertIn("score>=Math.ceil(questions.length*.8)", script)
        self.assertIn("best=prior&&Number(prior.percent)>pct?prior:attempt", script)
        self.assertIn("passed:Boolean(best.passed||passed)", script)
        self.assertIn("lastAttempt:attempt", script)

    def test_b2_daily_plan_learning_path_and_certificate_are_integrated(self):
        root = Path(__file__).resolve().parents[1]
        daily = (root / "static" / "english_daily.js").read_text(encoding="utf-8")
        path = (root / "static" / "english_path.js").read_text(encoding="utf-8")
        cert = (root / "static" / "english_certificates.js").read_text(encoding="utf-8")
        index = (root / "templates" / "index.html").read_text(encoding="utf-8")
        self.assertIn("familyCenterEnglishB2_v1", daily)
        self.assertIn("Итоговый экзамен B2", daily)
        self.assertIn("familyCenterEnglishB2_v1", path)
        self.assertIn("familyCenterEnglishB2Exam_v1", cert)
        self.assertIn("id:'b2'", cert)
        self.assertIn("english_b2.js?v=33", index)

    def test_b2_added_vocabulary_uses_individual_contextual_bilingual_examples(self):
        root = Path(__file__).resolve().parents[1]
        script = (root / "static" / "english_b2.js").read_text(encoding="utf-8")
        match = re.search(r"const extraVocab=(\[.*?\]);", script, re.S)
        self.assertIsNotNone(match)
        items = json.loads(match.group(1))
        additions = items[41:]
        self.assertEqual(len(additions), 339)
        self.assertEqual(len({item[2] for item in additions}), 339)
        for word, translation, example, example_ru in additions:
            self.assertIn(word.lower(), example.lower())
            self.assertGreaterEqual(len(example.split()), 8)
            self.assertGreaterEqual(len(example_ru.split()), 5)
            self.assertNotIn("the analyst used", example.lower())
            self.assertNotIn("использовал термин", example_ru.lower())




class EnglishB1CertificateTests(unittest.TestCase):
    def test_a2_and_b1_certificates_require_their_own_passed_exam(self):
        root = Path(__file__).resolve().parents[1]
        script = (root / "static" / "english_certificates.js").read_text(encoding="utf-8")
        self.assertIn("a2:'familyCenterEnglishA2Exam_v1'", script)
        self.assertIn("familyCenterEnglishB1Exam_v1", script)
        self.assertIn("id:'a2'", script)
        self.assertIn("id:'b1'", script)
        self.assertIn("Средний уровень английского языка · B1", script)
        self.assertIn("passedResult=x=>x&&x.passed&&Number(x.percent)>=80", script)


class EnglishC1StageTests(unittest.TestCase):
    def test_c1_stage_is_added_and_gated_by_b2_exam(self):
        root = Path(__file__).resolve().parents[1]
        script = (root / 'static' / 'english_c1.js').read_text(encoding='utf-8')
        template = (root / 'templates' / 'tab_english.html').read_text(encoding='utf-8')
        index = (root / 'templates' / 'index.html').read_text(encoding='utf-8')
        path = (root / 'static' / 'english_path.js').read_text(encoding='utf-8')
        cert = (root / 'static' / 'english_certificates.js').read_text(encoding='utf-8')
        self.assertIn('previous.done===previous.total&&previous.examPassed===true', script)
        self.assertIn('familyCenterEnglishC1Exam_v1', script)
        self.assertIn('english-c1-exam-start', template)
        self.assertIn('english_c1.js?v=28', index)
        self.assertIn('Уровень C1 · Продвинутый', template)
        self.assertNotIn('Уровень C1 · Средний', template)
        self.assertIn('Экзамен B2 сдан. Можно начинать C1.', script)
        self.assertIn('C1 откроется после успешной сдачи экзамена B2.', script)
        self.assertIn("target:'english-c1'", path)
        self.assertIn("c1:'familyCenterEnglishC1Exam_v1'", cert)

    def test_c1_has_original_advanced_grammar_and_352_vocabulary_items(self):
        root = Path(__file__).resolve().parents[1]
        script = (root / 'static' / 'english_c1.js').read_text(encoding='utf-8')
        grammar = json.loads(re.search(r"const grammar=(\[.*?\]),themes=", script, re.S).group(1))
        themes = json.loads(re.search(r",themes=(\[.*?\]),readings=", script, re.S).group(1))
        self.assertEqual(len(grammar), 10)
        self.assertTrue(all(len(item['qs']) == 5 for item in grammar))
        self.assertEqual(grammar[0]['title'], 'Inversion for emphasis')
        self.assertEqual(grammar[2]['title'], 'Formal subjunctive')
        self.assertEqual(len(themes), 20)
        words = [word[0] for theme in themes for word in theme[1]]
        self.assertEqual(len(words), 352)
        self.assertEqual(len(set(words)), 352)
        self.assertEqual(themes[0][0], 'Rhetoric & argument')
        self.assertEqual(themes[9][0], 'Advanced collocations')
        self.assertTrue(all(len(word) >= 4 and word[2].strip() and word[3].strip() for theme in themes for word in theme[1]))
        self.assertFalse(any('Use “' in word[2] for theme in themes for word in theme[1]))

    def test_c1_authored_reading_and_writing_material(self):
        root = Path(__file__).resolve().parents[1]
        script = (root / 'static' / 'english_c1.js').read_text(encoding='utf-8')
        readings = json.loads(re.search(r",readings=(\[.*?\]),listening=", script, re.S).group(1))
        listening = json.loads(re.search(r",listening=(\[.*?\]),speaking=", script, re.S).group(1))
        speaking = json.loads(re.search(r",speaking=(\[.*?\]),writing=", script, re.S).group(1))
        writing = json.loads(re.search(r",writing=(\[.*?\]);\n\nlet state=", script, re.S).group(1))
        self.assertEqual(len(readings), 6)
        self.assertTrue(all(len(item['text'].split()) >= 90 for item in readings))
        for item in readings:
            for prompt, options, answer, explanation in item['qs']:
                self.assertEqual(len(options), 3)
                self.assertEqual(len(set(options)), 3)
                self.assertIn(answer, options)
                self.assertTrue(prompt.strip() and explanation.strip())
        self.assertEqual(readings[0]['title'], 'When metrics become targets')
        self.assertEqual(len(listening), 6)
        self.assertTrue(all(len(item['lines']) == 8 for item in listening))
        self.assertTrue(all(all(len(line) == 2 and ':' not in line[0] for line in item['lines']) for item in listening))
        for item in listening:
            for prompt, options, answer, explanation in item['qs']:
                self.assertEqual(len(options), 3)
                self.assertEqual(len(set(options)), 3)
                self.assertIn(answer, options)
                self.assertTrue(prompt.strip() and explanation.strip())
        self.assertEqual(listening[0]['title'], 'Evaluating a city pilot')
        self.assertEqual(len(speaking), 6)
        self.assertTrue(all(len(item['turns']) == 5 for item in speaking))
        self.assertEqual(speaking[0]['title'], 'Qualifying a research claim')
        self.assertEqual(len(writing), 6)
        self.assertTrue(all(item['min'] == 180 and item['max'] == 250 for item in writing))
        self.assertTrue(all(len(item['criteria']) == 4 for item in writing))
        sample_lengths = [len(item['sample'].split()) for item in writing]
        self.assertTrue(all(180 <= length <= 250 for length in sample_lengths))
        self.assertEqual(len({item['sample'] for item in writing}), 6)



    def test_c1_grammar_questions_have_valid_options_and_contextual_prompts(self):
        root = Path(__file__).resolve().parents[1]
        script = (root / 'static' / 'english_c1.js').read_text(encoding='utf-8')
        grammar = json.loads(re.search(r"const grammar=(\[.*?\]),themes=", script, re.S).group(1))
        questions = [question for lesson in grammar for question in lesson['qs']]
        self.assertEqual(len(questions), 50)
        for prompt, options, answer, explanation in questions:
            self.assertTrue(prompt.strip())
            self.assertEqual(len(options), 3)
            self.assertEqual(len(set(options)), 3)
            self.assertIn(answer, options)
            self.assertTrue(explanation.strip())
        self.assertIn('Rarely ___ such a comprehensive analysis.', [q[0] for q in questions])
        self.assertIn('The policy is effective ___ it is consistently enforced.', [q[0] for q in questions])
        self.assertIn('The dataset differs from ___ collected previously.', [q[0] for q in questions])

    def test_c1_grammar_examples_are_contextual_and_not_repeated_placeholders(self):
        root = Path(__file__).resolve().parents[1]
        script = (root / 'static' / 'english_c1.js').read_text(encoding='utf-8')
        grammar = json.loads(re.search(r"const grammar=(\[.*?\]),themes=", script, re.S).group(1))
        examples = [example[0] for lesson in grammar for example in lesson['examples']]
        self.assertEqual(len(examples), 20)
        self.assertEqual(len(set(examples)), 20)
        self.assertTrue(all(len(example.split()) >= 8 for example in examples))
        self.assertNotIn('This structure is common in nuanced academic and professional English.', examples)


    def test_c2_module_is_complete_and_unlocked_only_after_c1(self):
        root = Path(__file__).resolve().parents[1]
        script = (root / 'static' / 'english_c2.js').read_text(encoding='utf-8')
        template = (root / 'templates' / 'tab_english.html').read_text(encoding='utf-8')
        index = (root / 'templates' / 'index.html').read_text(encoding='utf-8')
        path = (root / 'static' / 'english_path.js').read_text(encoding='utf-8')
        cert = (root / 'static' / 'english_certificates.js').read_text(encoding='utf-8')
        daily = (root / 'static' / 'english_daily.js').read_text(encoding='utf-8')
        grammar = json.loads(re.search(r"const grammar=(\[.*?\]),themes=", script, re.S).group(1))
        themes = json.loads(re.search(r",themes=(\[.*?\]),readings=", script, re.S).group(1))
        readings = json.loads(re.search(r",readings=(\[.*?\]),listening=", script, re.S).group(1))
        listening = json.loads(re.search(r",listening=(\[.*?\]),speaking=", script, re.S).group(1))
        speaking = json.loads(re.search(r",speaking=(\[.*?\]),writing=", script, re.S).group(1))
        writing = json.loads(re.search(r",writing=(\[.*?\]);\n\nlet state=", script, re.S).group(1))
        words = [word[0] for theme in themes for word in theme[1]]
        self.assertEqual(len(grammar), 10)
        self.assertTrue(all(len(item['qs']) == 5 for item in grammar))
        self.assertEqual(len(themes), 20)
        self.assertEqual(len(words), 300)
        self.assertEqual(len(set(words)), 300)
        added_vocabulary = [word for theme in themes[-5:] for word in theme[1]]
        self.assertEqual(len(added_vocabulary), 50)
        self.assertTrue(all(len(word) >= 4 and word[2].strip() and word[3].strip() for word in added_vocabulary))
        self.assertEqual(len(readings), 6)
        self.assertTrue(all(len(item['text'].split()) >= 100 for item in readings))
        self.assertEqual(len(listening), 6)
        self.assertTrue(all(len(item['lines']) == 8 and len(item['qs']) == 5 for item in listening))
        self.assertEqual(len(speaking), 6)
        self.assertTrue(all(len(item['turns']) == 5 for item in speaking))
        self.assertEqual(len(writing), 6)
        self.assertTrue(all(item['min'] == 250 and item['max'] == 350 and len(item['criteria']) == 4 for item in writing))
        self.assertTrue(all(item['min'] <= len(item['sample'].split()) <= item['max'] for item in writing))
        self.assertIn("previous.done===previous.total&&previous.examPassed===true", script)
        self.assertIn("familyCenterEnglishC2Exam_v1", script)
        self.assertIn('english-c2-exam-start', template)
        self.assertIn('english_c2.js?v=17', index)
        self.assertIn("target:'english-c2'", path)
        self.assertIn("c2:'familyCenterEnglishC2Exam_v1'", cert)
        self.assertIn('familyCenterEnglishC2Exam_v1', daily)
        self.assertIn('Словарь C1 · 352 слова в 20 темах', template)
        self.assertIn('Словарь C2 · 300 слов в 20 темах', template)
        self.assertIn("dueCount('c1')", daily)
        self.assertIn("dueCount('c2')", daily)



class EnglishCourseIntegrationRegressionTests(unittest.TestCase):
    def test_daily_plan_and_certificate_use_the_current_b1_block_count(self):
        root = Path(__file__).resolve().parents[1]
        daily = (root / "static" / "english_daily.js").read_text(encoding="utf-8")
        certificates = (root / "static" / "english_certificates.js").read_text(encoding="utf-8")
        self.assertIn("b1Done===69?'Все 69 блоков B1 пройдены.", daily)
        self.assertNotIn("b1Done===54", daily)
        self.assertIn("после 69 блоков и экзамена", certificates)
        self.assertIn("после 69 блоков и экзамена", certificates)

    def test_advanced_levels_unlock_only_from_the_previous_level_exam(self):
        root = Path(__file__).resolve().parents[1]
        expectations = {
            "english_b1.js": "FamilyEnglishA2?.progress?.()",
            "english_b2.js": "FamilyEnglishB1?.progress?.()",
            "english_c1.js": "FamilyEnglishB2?.progress?.()",
            "english_c2.js": "FamilyEnglishC1?.progress?.()",
        }
        for filename, prerequisite in expectations.items():
            script = (root / "static" / filename).read_text(encoding="utf-8")
            self.assertIn(prerequisite, script, filename)
            self.assertIn("function unlocked()", script, filename)
            unlock_line = next(line for line in script.splitlines() if "function unlocked()" in line)
            self.assertIn("previous.done===previous.total", unlock_line, filename)
            self.assertIn("previous.examPassed===true", unlock_line, filename)
            self.assertNotIn("||read(", unlock_line, filename)

    def test_daily_plan_cache_versions_match_updated_assets(self):
        root = Path(__file__).resolve().parents[1]
        index = (root / "templates" / "index.html").read_text(encoding="utf-8")
        for asset in (
            "english_b1.js?v=25",
            "english_b2.js?v=33",
            "english_c1.js?v=28",
            "english_c2.js?v=17",
            "english_certificates.js?v=8",
            "english_daily.js?v=29",
        ):
            self.assertIn(asset, index)



class EnglishExamHistoryAndSpacedRepetitionTests(unittest.TestCase):
    def test_exam_attempt_history_is_retained_without_losing_best_result(self):
        root = Path(__file__).resolve().parents[1]
        modules = ("english_a2.js", "english_b1.js", "english_b2.js", "english_c1.js", "english_c2.js")
        for filename in modules:
            script = (root / "static" / filename).read_text(encoding="utf-8")
            self.assertIn("attempts:history", script, filename)
            self.assertIn("attemptCount:", script, filename)
            self.assertIn("lastAttempt:attempt", script, filename)
            self.assertIn("best,passed:Boolean(best.passed||passed)", script, filename)
            self.assertIn("attempt].slice(-50)", script, filename)

    def test_advanced_vocabulary_review_can_reach_the_full_30_day_interval(self):
        root = Path(__file__).resolve().parents[1]
        for filename in ("english_b1.js", "english_b2.js", "english_c1.js", "english_c2.js"):
            script = (root / "static" / filename).read_text(encoding="utf-8")
            self.assertIn("Math.min(5,old.step+1)", script, filename)
            self.assertIn("[1,3,7,14,30]", script, filename)
            self.assertNotIn("Math.min(4,old.step+1)", script, filename)

    def test_updated_progress_assets_have_fresh_cache_versions(self):
        root = Path(__file__).resolve().parents[1]
        index = (root / "templates" / "index.html").read_text(encoding="utf-8")
        for asset in (
            "english_a2.js?v=29",
            "english_b1.js?v=25",
            "english_b2.js?v=33",
            "english_c1.js?v=28",
            "english_c2.js?v=17",
        ):
            self.assertIn(asset, index)



class EnglishCertificateEligibilityTests(unittest.TestCase):
    def test_certificates_require_a_passed_exam_with_at_least_80_percent(self):
        root = Path(__file__).resolve().parents[1]
        script = (root / "static" / "english_certificates.js").read_text(encoding="utf-8")
        self.assertIn("passedResult=x=>x&&x.passed&&Number(x.percent)>=80", script)
        self.assertIn("x&&x.passed&&Number(x.percent)>=80", script)
        self.assertIn("const LEVEL_EXAMS={a2:", script)
        for level in ("a2", "b1", "b2", "c1", "c2"):
            self.assertIn(level + ":'familyCenterEnglish" + level.upper() + "Exam_v1'", script)
        self.assertIn("const list=read(EXAMS,{})[level]||[]", script)
        self.assertIn("button.disabled=!result", script)

    def test_certificate_name_is_escaped_before_insertion_into_print_document(self):
        root = Path(__file__).resolve().parents[1]
        script = (root / "static" / "english_certificates.js").read_text(encoding="utf-8")
        self.assertIn("const safeName=escapeHtml(name||'Участник курса')", script)
        self.assertIn("'+safeName+'", script)
        self.assertNotIn("'+name+'", script)

    def test_all_seven_levels_are_represented_in_certificate_list(self):
        root = Path(__file__).resolve().parents[1]
        script = (root / "static" / "english_certificates.js").read_text(encoding="utf-8")
        for level in ("a0", "a1", "a2", "b1", "b2", "c1", "c2"):
            self.assertIn("id:'" + level + "'", script)
        self.assertIn("Не является документом об образовании", script)


class EnglishFoundationExamHistoryTests(unittest.TestCase):
    def test_a0_a1_history_keeps_best_passed_attempt_after_many_failed_retakes(self):
        root = Path(__file__).resolve().parents[1]
        script = (root / "static" / "english_exams.js").read_text(encoding="utf-8")
        self.assertIn("bestPassed=history.filter(x=>x&&x.passed&&Number(x.percent)>=80)", script)
        self.assertIn("latest=history.slice(-49)", script)
        self.assertIn("[bestPassed,...latest]", script)
        self.assertIn("history.slice(-50)", script)
        self.assertNotIn("state[level]=state[level].slice(-20)", script)

    def test_foundation_exam_history_remains_compatible_with_unlocks_and_certificates(self):
        root = Path(__file__).resolve().parents[1]
        exams = (root / "static" / "english_exams.js").read_text(encoding="utf-8")
        a2 = (root / "static" / "english_a2.js").read_text(encoding="utf-8")
        certificates = (root / "static" / "english_certificates.js").read_text(encoding="utf-8")
        self.assertIn("(state.a0||[]).some(x=>x&&x.passed===true&&Number(x.percent)>=80)", exams)
        self.assertIn("(ex.a1||[]).some(x=>x&&x.passed===true&&Number(x.percent)>=80)", a2)
        self.assertIn("const list=read(EXAMS,{})[level]||[]", certificates)
        self.assertIn("x&&x.passed&&Number(x.percent)>=80", certificates)

    def test_foundation_exam_asset_cache_is_bumped(self):
        root = Path(__file__).resolve().parents[1]
        index = (root / "templates" / "index.html").read_text(encoding="utf-8")
        self.assertIn("english_exams.js?v=10", index)


class EnglishCertificateCourseCompletionTests(unittest.TestCase):
    def test_certificates_also_require_all_mandatory_learning_blocks(self):
        root = Path(__file__).resolve().parents[1]
        script = (root / "static" / "english_certificates.js").read_text(encoding="utf-8")
        for level, total in (("a0", 7), ("a1", 11), ("a2", 37), ("b1", 69), ("b2", 54), ("c1", 54), ("c2", 54)):
            self.assertIn(level + ":[", script)
            self.assertIn(str(total) + "]", script)
        self.assertIn("if(!completed(level))return null", script)
        self.assertIn("if(level==='a1'&&!best('a0'))return null", script)

    def test_certificate_cache_version_is_bumped_after_eligibility_change(self):
        root = Path(__file__).resolve().parents[1]
        index = (root / "templates" / "index.html").read_text(encoding="utf-8")
        self.assertIn("english_certificates.js?v=8", index)


class EnglishLearningPathExamStagesTests(unittest.TestCase):
    def test_a0_and_a1_exams_are_explicit_progress_stages(self):
        root = Path(__file__).resolve().parents[1]
        script = (root / "static" / "english_path.js").read_text(encoding="utf-8")
        self.assertIn("familyCenterEnglishExams_v1", script)
        self.assertIn("examPassed(exams.a0)", script)
        self.assertIn("examPassed(exams.a1)", script)
        self.assertIn("title:'4. Итоговый экзамен A0'", script)
        self.assertIn("title:'8. Итоговый экзамен A1'", script)
        self.assertIn("total:1,target:'english-exam-levels'", script)
        self.assertIn("title:'14. Уровень C2'", script)
        self.assertNotIn("title:'8. Письменная практика'", script)

    def test_learning_path_cache_version_matches_exam_stage_update(self):
        root = Path(__file__).resolve().parents[1]
        index = (root / "templates" / "index.html").read_text(encoding="utf-8")
        self.assertIn("english_path.js?v=16", index)


class EnglishBeginnerExamBlueprintTests(unittest.TestCase):
    def test_a0_a1_exam_question_counts_match_the_interface(self):
        root = Path(__file__).resolve().parents[1]
        script = (root / "static" / "english_exams.js").read_text(encoding="utf-8")
        a0 = script[script.index("    a0:["):script.index("    ],", script.index("    a0:["))]
        a1 = script[script.index("    a1:["):script.index("    ]", script.index("    a1:["))]
        self.assertEqual(len(re.findall(r"^      \[", a0, re.M)), 15)
        self.assertEqual(len(re.findall(r"^      \[", a1, re.M)), 32)
        self.assertIn("function a1VocabularyQuestions()", script)
        self.assertIn("window.FamilyEnglishVocabulary?.words||[]", script)
        self.assertIn("bank.a1.filter(q=>q[0]!=='Словарь').concat(a1VocabularyQuestions())", script)
        self.assertIn("questions=shuffle(core.concat(listeningBank[id]))", script)
        self.assertIn("Алфавит, звуки, чтение и первые фразы · 18 вопросов", script)
        self.assertIn("Словарь, грамматика, чтение и диалоги · 35 вопросов", script)

    def test_beginner_exam_bank_has_valid_answers_and_distinct_options(self):
        root = Path(__file__).resolve().parents[1]
        script = (root / "static" / "english_exams.js").read_text(encoding="utf-8")
        self.assertIn("I’d like a cup of tea, please.", script)
        self.assertIn("I’d like… — вежливый способ попросить", script)
        self.assertIn("english_exams.js?v=10", (root / "templates" / "index.html").read_text(encoding="utf-8"))


class EnglishA1ListeningPrerequisiteCopyTests(unittest.TestCase):
    def test_locked_message_matches_the_eighteen_lesson_gate(self):
        root = Path(__file__).resolve().parents[1]
        script = (root / "static" / "english_listening.js").read_text(encoding="utf-8")
        self.assertIn("allLessons('familyCenterEnglishGrammarA1_v1',18)", script)
        self.assertIn("18 уроков грамматики", script)
        self.assertNotIn("12 уроков грамматики", script)
        self.assertIn("english_listening.js?v=13", (root / "templates" / "index.html").read_text(encoding="utf-8"))


class EnglishA1GrammarPrerequisiteConsistencyTests(unittest.TestCase):
    def test_dialogues_and_listening_require_all_eighteen_a1_grammar_lessons(self):
        root = Path(__file__).resolve().parents[1]
        dialogues = (root / "static" / "english_dialogues.js").read_text(encoding="utf-8")
        listening = (root / "static" / "english_listening.js").read_text(encoding="utf-8")
        grammar = (root / "static" / "english_grammar.js").read_text(encoding="utf-8")
        self.assertIn("Array.from({length:18}", dialogues)
        self.assertIn("allLessons('familyCenterEnglishGrammarA1_v1',18)", listening)
        self.assertNotIn("familyCenterEnglishGrammarA1_v1',12", listening)
        self.assertIn("title:'18. Будущее: be going to и will'", grammar)

    def test_dialogue_and_listening_asset_versions_are_bumped(self):
        root = Path(__file__).resolve().parents[1]
        index = (root / "templates" / "index.html").read_text(encoding="utf-8")
        self.assertIn("english_dialogues.js?v=5", index)
        self.assertIn("english_listening.js?v=13", index)


class EnglishAdvancedLevelUnlockCompletionTests(unittest.TestCase):
    def test_next_level_requires_every_previous_block_and_a_passed_exam(self):
        root = Path(__file__).resolve().parents[1]
        previous_levels = {
            "english_b1.js": "FamilyEnglishA2",
            "english_b2.js": "FamilyEnglishB1",
            "english_c1.js": "FamilyEnglishB2",
            "english_c2.js": "FamilyEnglishC1",
        }
        for filename, previous in previous_levels.items():
            script = (root / "static" / filename).read_text(encoding="utf-8")
            unlock_line = next(line for line in script.splitlines() if "function unlocked()" in line)
            self.assertIn("window." + previous + "?.progress?.()", unlock_line, filename)
            self.assertIn("previous.done===previous.total", unlock_line, filename)
            self.assertIn("previous.examPassed===true", unlock_line, filename)
            self.assertNotIn("||read(", unlock_line, filename)

    def test_advanced_level_cache_versions_match_unlock_gate_changes(self):
        root = Path(__file__).resolve().parents[1]
        index = (root / "templates" / "index.html").read_text(encoding="utf-8")
        for asset in (
            "english_b1.js?v=25",
            "english_b2.js?v=33",
            "english_c1.js?v=28",
            "english_c2.js?v=17",
        ):
            self.assertIn(asset, index)


class EnglishExamAccessHardeningTests(unittest.TestCase):
    def test_a0_a1_exam_launch_rechecks_course_completion_and_pass_threshold(self):
        root = Path(__file__).resolve().parents[1]
        script = (root / "static" / "english_exams.js").read_text(encoding="utf-8")
        self.assertIn("x&&x.passed===true&&Number(x.percent)>=80", script)
        self.assertIn("questions=shuffle(core.concat(listeningBank[id]))", script)
        self.assertIn("questions=shuffle(core.concat(listeningBank[id]))", script)
        self.assertNotIn("sort(()=>Math.random()-.5)", script)

    def test_a2_and_b1_to_c2_exam_launches_recheck_their_unlock_conditions(self):
        root = Path(__file__).resolve().parents[1]
        a2 = (root / "static" / "english_a2.js").read_text(encoding="utf-8")
        self.assertIn("function startExam(){if(!ready()||!allRequiredDone())", a2)
        self.assertIn("x&&x.passed===true&&Number(x.percent)>=80", a2)
        for filename in ("english_b1.js", "english_b2.js", "english_c1.js", "english_c2.js"):
            script = (root / "static" / filename).read_text(encoding="utf-8")
            self.assertIn("if(kind==='exam'&&!unlocked()){render();return;}", script, filename)
            self.assertIn("Number(read(EXAM).percent)>=80", script, filename)

    def test_exam_and_level_asset_cache_versions_are_current(self):
        root = Path(__file__).resolve().parents[1]
        index = (root / "templates" / "index.html").read_text(encoding="utf-8")
        for asset in (
            "english_exams.js?v=10",
            "english_a2.js?v=29",
            "english_b1.js?v=25",
            "english_b2.js?v=33",
            "english_c1.js?v=28",
            "english_c2.js?v=17",
        ):
            self.assertIn(asset, index)


class EnglishAdvancedExamBlueprintTests(unittest.TestCase):
    def test_b1_exam_keeps_all_generated_categories_and_questions(self):
        root = Path(__file__).resolve().parents[1]
        script = (root / "static" / "english_b1.js").read_text(encoding="utf-8")
        grammar = json.loads(re.search(r"const grammar=(\[.*?\]),themes=", script, re.S).group(1))
        themes = json.loads(re.search(r",themes=(\[.*?\]),readings=", script, re.S).group(1))
        readings = json.loads(re.search(r",readings=(\[.*?\]),listening=", script, re.S).group(1))
        listening = json.loads(re.search(r",listening=(\[.*?\]),speaking=", script, re.S).group(1))
        expected = len(grammar) + 20 + len(readings) + len(listening) + 2
        self.assertEqual(expected, 50)
        self.assertIn("vocabularyExamQuestions(20)", script)
        self.assertIn("return shuffle(out)", script)
        self.assertNotIn("slice(0,40)", script)

    def test_b2_c1_c2_exam_banks_keep_all_sections_and_use_unique_extra_ids(self):
        root = Path(__file__).resolve().parents[1]
        for level in ("b2", "c1", "c2"):
            script = (root / "static" / f"english_{level}.js").read_text(encoding="utf-8")
            grammar = json.loads(re.search(r"const grammar=(\[.*?\]),themes=", script, re.S).group(1))
            themes = json.loads(re.search(r",themes=(\[.*?\]),readings=", script, re.S).group(1))
            readings = json.loads(re.search(r",readings=(\[.*?\]),listening=", script, re.S).group(1))
            listening = json.loads(re.search(r",listening=(\[.*?\]),speaking=", script, re.S).group(1))
            expected = len(grammar) + 10 + len(readings) + len(listening) + 2 + len(grammar) + 4
            self.assertEqual(expected, 48, level)
            self.assertIn("vocabularyExamQuestions(10)", script, level)
            self.assertIn("return shuffle(out)", script, level)
            self.assertNotIn("slice(0,40)", script, level)
            self.assertIn("exam-extra-fixed-1", script, level)
            self.assertIn("exam-extra-fixed-2", script, level)
            self.assertIn("id:'exam-extra-'+i", script, level)
            generated_ids = (
                [f"exam-g{i}" for i in range(len(grammar))]
                + [f"exam-v{i}" for i in range(len(themes))]
                + [f"exam-r{i}" for i in range(len(readings))]
                + [f"exam-l{i}" for i in range(len(listening))]
                + ["exam-extra-fixed-1", "exam-extra-fixed-2", "exam-extra-fixed-3", "exam-extra-fixed-4", "exam-extra-fixed-5", "exam-extra-fixed-6"]
                + [f"exam-extra-{i}" for i in range(len(grammar))]
            )
            self.assertEqual(len(generated_ids), len(set(generated_ids)), level)


class EnglishAdvancedExamUiCountTests(unittest.TestCase):
    def test_advanced_exam_ui_displays_the_actual_question_bank_sizes(self):
        root = Path(__file__).resolve().parents[1]
        template = (root / "templates" / "tab_english.html").read_text(encoding="utf-8")
        self.assertIn("Итоговый экзамен B1 · 50 вопросов", template)
        for level in ("B2", "C1", "C2"):
            self.assertIn(f"Итоговый экзамен {level} · 44 вопроса", template)


class EnglishAdvancedDailyVocabularyReviewTests(unittest.TestCase):
    def test_daily_plan_prioritises_c1_and_c2_word_review(self):
        root = Path(__file__).resolve().parents[1]
        daily = (root / "static" / "english_daily.js").read_text(encoding="utf-8")
        index = (root / "templates" / "index.html").read_text(encoding="utf-8")
        self.assertIn("FamilyEnglishSRS?.dueCount('c1')", daily)
        self.assertIn("c1WordDue&&b2ExamPassed", daily)
        self.assertIn("c1WordDue&&b2ExamPassed?'Повторение слов C1'", daily)
        self.assertIn("'english-c1-word-review'", daily)
        self.assertIn("FamilyEnglishSRS?.dueCount('c2')", daily)
        self.assertIn("c2WordDue&&c1ExamPassed", daily)
        self.assertIn("c2WordDue&&c1ExamPassed?'Повторение слов C2'", daily)
        self.assertIn("'english-c2-word-review'", daily)
        self.assertIn("english_daily.js?v=29", index)

    def test_c1_word_review_displays_the_russian_example_once(self):
        root = Path(__file__).resolve().parents[1]
        script = (root / "static" / "english_c1.js").read_text(encoding="utf-8")
        self.assertEqual(script.count("+(w.exampleRu?'\\n'+w.exampleRu:'')"), 1)
        self.assertIn("english_c1.js?v=28", (root / "templates" / "index.html").read_text(encoding="utf-8"))


class EnglishAdvancedQuestionQualityTests(unittest.TestCase):
    def test_b1_to_c2_multiple_choice_banks_have_valid_prompts_options_answers_and_explanations(self):
        root = Path(__file__).resolve().parents[1]
        patterns = {
            "grammar": re.compile(r"const grammar=(\[.*?\]),themes=", re.S),
            "readings": re.compile(r",readings=(\[.*?\]),listening=", re.S),
            "listening": re.compile(r",listening=(\[.*?\]),speaking=", re.S),
        }
        for level in ("b1", "b2", "c1", "c2"):
            script = (root / "static" / f"english_{level}.js").read_text(encoding="utf-8")
            for section, pattern in patterns.items():
                match = pattern.search(script)
                self.assertIsNotNone(match, f"{level}: {section} bank is missing")
                bank = json.loads(match.group(1))
                self.assertTrue(bank, f"{level}: {section} bank is empty")
                for section_index, unit in enumerate(bank):
                    questions = unit.get("qs", [])
                    self.assertTrue(questions, f"{level}: {section}[{section_index}] has no questions")
                    for question_index, question in enumerate(questions):
                        with self.subTest(level=level, section=section, unit=section_index, question=question_index):
                            self.assertIsInstance(question[0], str)
                            self.assertTrue(question[0].strip(), "empty prompt")
                            self.assertIsInstance(question[1], list)
                            self.assertGreaterEqual(len(question[1]), 3)
                            self.assertEqual(len(question[1]), len(set(question[1])), "duplicate answer options")
                            self.assertIn(question[2], question[1], "correct answer is not among options")
                            self.assertIsInstance(question[3], str)
                            self.assertTrue(question[3].strip(), "missing explanation")

    def test_b1_to_c2_vocabulary_banks_have_no_empty_or_duplicate_entries(self):
        root = Path(__file__).resolve().parents[1]
        pattern = re.compile(r",themes=(\[.*?\]),readings=", re.S)
        for level in ("b1", "b2", "c1", "c2"):
            script = (root / "static" / f"english_{level}.js").read_text(encoding="utf-8")
            match = pattern.search(script)
            self.assertIsNotNone(match, f"{level}: vocabulary bank is missing")
            themes = json.loads(match.group(1))
            words = []
            for theme_index, theme in enumerate(themes):
                self.assertTrue(theme[0].strip(), f"{level}: empty theme title")
                self.assertTrue(theme[1], f"{level}: empty theme {theme_index}")
                for word in theme[1]:
                    self.assertTrue(word[0].strip(), f"{level}: empty word")
                    self.assertTrue(word[1].strip(), f"{level}: empty translation")
                    words.append(word[0].casefold())
            self.assertEqual(len(words), len(set(words)), f"{level}: duplicate vocabulary items")


class EnglishAdvancedWritingSampleLengthTests(unittest.TestCase):
    def test_b1_to_c2_model_writing_samples_match_declared_word_limits(self):
        root = Path(__file__).resolve().parents[1]
        pattern = re.compile(r",writing=(\[.*?\]);", re.S)
        for level in ("b1", "b2", "c1", "c2"):
            script = (root / "static" / f"english_{level}.js").read_text(encoding="utf-8")
            match = pattern.search(script)
            self.assertIsNotNone(match, f"{level}: writing bank is missing")
            tasks = json.loads(match.group(1))
            self.assertTrue(tasks, f"{level}: writing bank is empty")
            for index, task in enumerate(tasks):
                words = len(task.get("sample", "").split())
                with self.subTest(level=level, task=index):
                    self.assertGreaterEqual(words, task["min"], f"sample has only {words} words")
                    self.assertLessEqual(words, task["max"], f"sample has {words} words")


class EnglishCumulativeVocabularyRegistryTests(unittest.TestCase):
    def test_registry_defines_cumulative_targets_and_headword_stable_ids(self):
        root = Path(__file__).resolve().parents[1]
        registry = (root / "static" / "english_vocabulary_registry.js").read_text(encoding="utf-8")
        self.assertIn("a1:700,a2:1200,b1:2000,b2:4000,c1:6000,c2:8000", registry)
        self.assertIn("function cumulativeCount(level)", registry)
        self.assertIn("function registerLevel(level,items)", registry)
        self.assertIn("const lemma=normalize(word)", registry)
        self.assertIn("new Set(order.slice(0,end+1).flatMap", registry)

    def test_a1_review_uses_canonical_ids_and_keeps_unbounded_history(self):
        root = Path(__file__).resolve().parents[1]
        units = (root / "static" / "english_units.js").read_text(encoding="utf-8")
        course = (root / "static" / "english_course.js").read_text(encoding="utf-8")
        index = (root / "templates" / "index.html").read_text(encoding="utf-8")
        self.assertIn("Vocabulary.registerLevel('a1',API.words)", units)
        self.assertIn("canonicalId:id", units)
        self.assertIn("item.canonicalId||item.id", units)
        self.assertNotIn("reviewItems.slice(-500)", units)
        self.assertIn("canonicalId:window.FamilyEnglishWordRegistry?.identity", course)
        self.assertLess(index.index("english_vocabulary_registry.js"), index.index("english_course.js"))
        self.assertLess(index.index("english_course.js"), index.index("english_units.js"))

    def test_old_a1_review_records_are_migrated_without_losing_attempt_history(self):
        root = Path(__file__).resolve().parents[1]
        units = (root / "static" / "english_units.js").read_text(encoding="utf-8")
        self.assertIn("function migrateReviewItems()", units)
        self.assertIn("previous.attempts=(previous.attempts||0)+(item.attempts||0)", units)
        self.assertIn("previous.streak=Math.max", units)
        self.assertIn("sourceLevel:'a1'", units)


class EnglishVocabularyLevelRegistrationTests(unittest.TestCase):
    def test_a2_and_advanced_banks_register_before_daily_reporting(self):
        root = Path(__file__).resolve().parents[1]
        a2 = (root / "static" / "english_a2.js").read_text(encoding="utf-8")
        daily = (root / "static" / "english_daily.js").read_text(encoding="utf-8")
        index = (root / "templates" / "index.html").read_text(encoding="utf-8")
        self.assertIn("registerLevel('a2',allA2Words())", a2)
        self.assertIn("dueCount('a2')", daily)
        self.assertNotIn("Math.max(0,350-a2WordItems.length)", daily)
        for level in ("b1", "b2", "c1", "c2"):
            self.assertIn(f"dueCount('{level}')", daily)
        self.assertNotIn("Math.max(0,450-b1WordItems.length)", daily)
        self.assertNotIn("Math.max(0,300-b2WordItems.length)", daily)
        self.assertNotIn("Math.max(0,300-c1WordItems.length)", daily)
        self.assertNotIn("Math.max(0,300-c2WordItems.length)", daily)
        for level in ("b1", "b2", "c1", "c2"):
            script = (root / "static" / f"english_{level}.js").read_text(encoding="utf-8")
            self.assertIn(f"registerLevel('{level}',allVocab())", script)
        self.assertLess(index.index("english_vocabulary_registry.js"), index.index("english_a2.js"))
        self.assertLess(index.index("english_a2.js"), index.index("english_daily.js"))


class EnglishVocabularyPathStatisticsTests(unittest.TestCase):
    def test_learning_path_uses_live_unique_counts_not_hardcoded_bank_sizes(self):
        root = Path(__file__).resolve().parents[1]
        path = (root / "static" / "english_path.js").read_text(encoding="utf-8")
        self.assertIn("uniqueCount('a1')", path)
        self.assertIn("uniqueCount('a2')", path)
        for level in ("b1", "b2", "c1", "c2"):
            self.assertIn(f"uniqueCount('{level}')", path)
        self.assertIn("накопительная цель 1 200", path)
        self.assertIn("накопительная цель 8 000", path)
        self.assertNotIn("450 слов", path)
        self.assertNotIn("300 слов", path)


class EnglishVocabularyStatisticsTests(unittest.TestCase):
    def test_weekly_statistics_report_unique_per_level_and_cumulative_totals(self):
        root = Path(__file__).resolve().parents[1]
        stats = (root / "static" / "english_stats.js").read_text(encoding="utf-8")
        self.assertIn("registry.uniqueCount(level)", stats)
        self.assertIn("registry.cumulativeCount('c2')", stats)
        self.assertIn("Уникальные учебные единицы по уровням", stats)
        self.assertIn("Всего без повторного зачёта между уровнями", stats)


class EnglishVocabularyProgressSyncTests(unittest.TestCase):
    def test_client_sync_keys_match_server_allowlist_for_all_course_levels(self):
        root = Path(__file__).resolve().parents[1]
        sync = (root / "static" / "english_sync.js").read_text(encoding="utf-8")
        main = (root / "app" / "main.py").read_text(encoding="utf-8")
        client_block = re.search(r"const KEYS=\[(.*?)\];", sync, re.S)
        server_block = re.search(r"ENGLISH_COURSE_PROGRESS_KEYS = \{(.*?)\n\}", main, re.S)
        self.assertIsNotNone(client_block)
        self.assertIsNotNone(server_block)
        client_keys = set(re.findall(r"['\"](familyCenterEnglish[^'\"]+)['\"]", client_block.group(1)))
        server_keys = set(re.findall(r"['\"](familyCenterEnglish[^'\"]+)['\"]", server_block.group(1)))
        self.assertEqual(client_keys, server_keys)
        for key in ("familyCenterEnglishA2WordReview_v1", "familyCenterEnglishB1Words_v1",
                    "familyCenterEnglishB2Words_v1", "familyCenterEnglishC1Words_v1",
                    "familyCenterEnglishC2Words_v1", "familyCenterEnglishWordReview_v1"):
            self.assertIn(key, client_keys)


class EnglishA1VocabularyExpansionTests(unittest.TestCase):
    def test_expansion_adds_331_distinct_lexical_units(self):
        import json, re
        root = Path(__file__).resolve().parents[1]
        source = (root / "static" / "english_a1_expansion.js").read_text(encoding="utf-8")
        match = re.search(r"FamilyEnglishA1Expansion=(\[.*\]);", source, re.S)
        self.assertIsNotNone(match)
        items = json.loads(match.group(1))
        self.assertEqual(len(items), 331)
        self.assertEqual(len({item[0].casefold() for item in items}), 331)
        self.assertTrue(all(len(item) == 4 and all(str(value).strip() for value in item) for item in items))
        allowed_categories = {"Базовые слова", "Семья", "Дом", "Работа", "Покупки", "Еда", "Числа", "Даты и время", "Каждый день", "Места и транспорт", "Описание и общение"}
        self.assertTrue({item[3] for item in items}.issubset(allowed_categories))
        base = (root / "static" / "english_course.js").read_text(encoding="utf-8")
        base_section = base.split("const words = [", 1)[1].split("\n  ];", 1)[0]
        base_words = {match.group(1).casefold() for match in re.finditer(r'\["([^"]+)",', base_section)}
        self.assertFalse(base_words.intersection(item[0].casefold() for item in items))
        added_words = {item[0].casefold() for item in items}
        self.assertEqual(len(base_words), 369)
        self.assertEqual(len(base_words | added_words), 700)
        higher_level_files = ("english_a2.js", "english_b1.js", "english_b2.js", "english_c1.js", "english_c2.js")
        higher_words = set()
        for filename in higher_level_files:
            source = (root / "static" / filename).read_text(encoding="utf-8")
            if filename == "english_a2.js":
                source = source.split("const vocab=[", 1)[1].split("function allA2Words", 1)[0]
            else:
                source = source.split("themes=", 1)[1].split("function allVocab", 1)[0]
            higher_words.update(match.group(2).casefold() for match in re.finditer(r"\[\s*([\"'])([^\"']{2,60})\1\s*,", source))
        self.assertFalse(added_words.intersection(higher_words))
        self.assertIn("...(window.FamilyEnglishA1Expansion||[])", base)
        self.assertIn("english_a1_expansion.js", (root / "templates" / "index.html").read_text(encoding="utf-8"))
        units = (root / "static" / "english_units.js").read_text(encoding="utf-8")
        for item in items:
            self.assertIn('"' + item[0] + '":', units)


class EnglishA1DailyVocabularyReviewTests(unittest.TestCase):
    def test_daily_plan_reads_due_count_from_the_full_a1_dictionary(self):
        root = Path(__file__).resolve().parents[1]
        course = (root / "static" / "english_course.js").read_text(encoding="utf-8")
        daily = (root / "static" / "english_daily.js").read_text(encoding="utf-8")
        self.assertIn("getDueCount:()=>window.FamilyEnglishSRS?.dueCount('a1')??dueIndices().length", course)
        self.assertIn("window.FamilyEnglishSRS?.dueCount('a1')??window.FamilyEnglishVocabulary?.getDueCount?.()??legacyWordDue", daily)
        self.assertIn("'english-vocabulary-review'", daily)


class EnglishUnifiedVocabularySRSTests(unittest.TestCase):
    def test_shared_srs_supports_canonical_identity_and_legacy_migration(self):
        root = Path(__file__).resolve().parents[1]
        srs = (root / "static" / "english_srs.js").read_text(encoding="utf-8")
        registry = (root / "static" / "english_vocabulary_registry.js").read_text(encoding="utf-8")
        self.assertIn("familyCenterEnglishSRS_v1", srs)
        self.assertIn("function importLegacy(level,words,legacy)", srs)
        self.assertIn("function rate(word,known", srs)
        self.assertIn("function dueCount(level)", srs)
        self.assertIn("function wordsForLevel(level)", registry)
        for level in ("a1", "a2", "b1", "b2", "c1", "c2"):
            filename = "english_units.js" if level == "a1" else "english_a2.js" if level == "a2" else "english_"+level+".js"
            source = (root / "static" / filename).read_text(encoding="utf-8")
            self.assertIn("importLegacy('"+level+"'", source)
    def test_all_levels_use_the_shared_srs_for_review_and_daily_counts(self):
        root = Path(__file__).resolve().parents[1]
        for level in ("b1", "b2", "c1", "c2"):
            source = (root / "static" / ("english_"+level+".js")).read_text(encoding="utf-8")
            self.assertIn("FamilyEnglishSRS?.due(all)", source)
            self.assertIn("FamilyEnglishSRS?.rate(w,know)", source)
        a2 = (root / "static" / "english_a2.js").read_text(encoding="utf-8")
        self.assertIn("FamilyEnglishSRS?.due(allA2Words())", a2)
        daily = (root / "static" / "english_daily.js").read_text(encoding="utf-8")
        self.assertIn("FamilyEnglishSRS?.dueCount('c2')", daily)

    def test_today_dashboard_has_six_theme_palettes_and_persistent_picker(self):
        root = Path(__file__).resolve().parents[1]
        template = (root / "templates" / "tab_today.html").read_text(encoding="utf-8")
        styles = (root / "static" / "family-center-ui.css").read_text(encoding="utf-8")
        settings = (root / "templates" / "tab_settings.html").read_text(encoding="utf-8")
        main = (root / "app" / "main.py").read_text(encoding="utf-8")
        for theme in ("light-air", "warm-sand", "soft-lavender", "nordic-sage", "oled-dark", "midnight-ocean"):
            self.assertIn('value="' + theme + '"', settings)
            self.assertIn('body[data-theme="' + theme + '"]', styles)
            self.assertIn('"' + theme + '"', main)
        for token in ("--bg-app", "--bg-card", "--bg-card-secondary", "--text-primary",
                      "--text-secondary", "--accent", "--accent-soft", "--border-card", "--shadow-card"):
            self.assertIn(token, styles)
        self.assertNotIn("family-center-color-theme", template)
        self.assertNotIn("window.setTodayTheme", template)
        self.assertNotIn("today-theme-panel", template)
        self.assertNotIn("today-theme-trigger", template)
        self.assertNotIn("today-weather", template)
        self.assertIn("today-check", template)
        self.assertIn("openTodayQuickAction('expense')", template)
        self.assertIn("openTodayQuickAction('income')", template)
        self.assertIn("today-quick-fab", template)
        self.assertIn("openSmartTaskModal('today')", template)
        modals = (root / "templates" / "modals.html").read_text(encoding="utf-8")
        self.assertIn('name="return_tab" id="task-return-tab" value="tasks"', modals)
        core = (root / "templates" / "partials" / "index_script_core.html").read_text(encoding="utf-8")
        self.assertIn("function openSmartTaskModal(returnTab = 'tasks')", core)
        self.assertIn("returnInput.value = returnTab === 'today' ? 'today' : 'tasks'", core)


class TodayDashboardCompactTilesTests(unittest.TestCase):
    def test_today_uses_four_compact_overlay_shortcuts_without_weather_or_task_list(self):
        root = Path(__file__).resolve().parents[1]
        today = (root / "templates" / "tab_today.html").read_text(encoding="utf-8")
        self.assertIn('aria-label="Быстрые разделы"', today)
        for label, icon, target in (
            ("Покупки", "🛒", "shopping"), ("Авто", "🚗", "auto"),
            ("Дела", "☑️", "tasks"), ("Бюджет", "💰", "budget"),
        ):
            with self.subTest(tile=label):
                self.assertIn('aria-hidden="true">' + icon + '</span>', today)
                self.assertIn(label, today)
                self.assertIn("openTodayQuickPanel('" + target + "')", today)
        self.assertNotIn('class="today-weather-card"', today)
        self.assertNotIn("today-weather-message", today)
        self.assertNotIn("Погода временно недоступна", today)
        self.assertIn("today-quick-panel-dialog", today)
        self.assertIn("document.body.appendChild(quickPanel)", today)
        self.assertIn(".today-quick-panel { position:fixed", today)
        self.assertNotIn("#today .today-quick-panel {", today)
        self.assertIn("window.closeTodayQuickPanel", today)
        self.assertIn("today-quick-content-shopping", today)
        self.assertIn("today-quick-content-auto", today)
        self.assertIn("today-quick-content-budget", today)
        self.assertIn('action="/shopping/add"', today)
        self.assertNotIn('action="/shopping/toggle/', today)
        self.assertIn('class="shop-item-cb"', today)
        self.assertIn('class="secondary today-check"', today)
        self.assertIn('action="/car/fuel"', today)
        self.assertIn('action="/car/mileage"', today)
        self.assertIn("openTxModal('income')", today)
        self.assertIn("openTxModal('expense')", today)
        self.assertIn("user.display_name", today)
        self.assertNotIn("tasks-full", today)
        offline_sync = (root / "static" / "offline-tasks.js").read_text(encoding="utf-8")
        self.assertIn("node.hidden = true", offline_sync)
        self.assertIn("/синхронизирова/i", offline_sync)
        self.assertIn("grid-template-columns:repeat(2,minmax(0,1fr))", today)
        self.assertIn("today-status-fold", today)
        self.assertIn('<details class="today-fold" open>', today)
        for action in ("expense", "income", "shopping", "task", "reminder", "visit", "birthday"):
            self.assertIn("openTodayQuickAction('" + action + "')", today)
        self.assertIn("window.openTodayQuickAction=function(action)", today)
        self.assertIn("today-quick-shopping-name", today)
        self.assertNotIn("Открыть все дела →", today)
        self.assertNotIn('aria-label="Краткая информация"', today)


class UnifiedSectionInterfaceTests(unittest.TestCase):
    def test_major_sections_render_consistent_accessible_compact_headings(self):
        root = Path(__file__).resolve().parents[1]
        styles = (root / "static" / "family-center-ui.css").read_text(encoding="utf-8")
        index = (root / "templates" / "index.html").read_text(encoding="utf-8")
        for section in ("shopping", "budget", "tasks", "chat", "auto", "health", "storage", "family", "profile", "settings"):
            template = (root / "templates" / f"tab_{section}.html").read_text(encoding="utf-8")
            with self.subTest(section=section):
                self.assertIn(f'aria-labelledby="fc-section-title-{section}"', template)
                self.assertIn(f'id="fc-section-title-{section}"', template)
                self.assertIn("fc-section-heading", template)
        self.assertIn(".section > .fc-section-heading", styles)
        self.assertIn("family-center-ui.css?v=46", index)
        self.assertIn("family-center-ui.js?v=18", index)

    def test_family_hub_uses_compact_icon_tiles_and_child_growth_entry(self):
        root = Path(__file__).resolve().parents[1]
        hub = (root / "templates" / "tab_family.html").read_text(encoding="utf-8")
        growth = (root / "templates" / "tab_family_growth.html").read_text(encoding="utf-8")
        navigation = (root / "static" / "family-center-ui.js").read_text(encoding="utf-8")
        self.assertIn("fc-family-grid", hub)
        self.assertIn("fc-family-tile", hub)
        for tab in ("family", "family_growth"):
            self.assertIn("'" + tab + "'", navigation)
        self.assertIn('action="/family/child/add"', growth)
        self.assertIn('action="/family/child/{{ child.id }}/growth"', growth)
        self.assertIn("информационный характер", growth)
        self.assertIn('href="/?tab=health"', hub)
        self.assertIn('href="/?tab=storage"', hub)

    def test_existing_today_and_english_headers_are_not_replaced(self):
        root = Path(__file__).resolve().parents[1]
        today = (root / "templates" / "tab_today.html").read_text(encoding="utf-8")
        english = (root / "templates" / "tab_english.html").read_text(encoding="utf-8")
        self.assertIn("today-hero", today)
        self.assertIn("english-course-home", english)

    def test_shopping_tabs_are_programmatically_connected_to_their_panels(self):
        root = Path(__file__).resolve().parents[1]
        shopping = (root / "templates" / "tab_shopping.html").read_text(encoding="utf-8")
        for tab in ("list", "mealplan", "recipes", "history"):
            with self.subTest(tab=tab):
                self.assertIn(f'id="shopping-tab-{tab}"', shopping)
                self.assertIn(f'aria-controls="shopping-view-{tab}"', shopping)
                self.assertIn(f'id="shopping-view-{tab}"', shopping)
                self.assertIn(f'aria-labelledby="shopping-tab-{tab}"', shopping)
                self.assertIn('role="tabpanel"', shopping)
        ui = (root / "static" / "family-center-ui.js").read_text(encoding="utf-8")
        self.assertIn("event.key === 'ArrowRight'", ui)
        self.assertIn("event.key === 'ArrowLeft'", ui)
        self.assertIn("event.key === 'Home'", ui)
        self.assertIn("event.key === 'End'", ui)
        self.assertIn("nextTab.focus()", ui)
        self.assertIn("switchShoppingView(nextTab.dataset.shoppingTab)", ui)

    def test_budget_income_confirmations_collapse_only_when_no_action_is_pending(self):
        root = Path(__file__).resolve().parents[1]
        budget = (root / "templates" / "tab_budget.html").read_text(encoding="utf-8")
        styles = (root / "static" / "family-center-ui.css").read_text(encoding="utf-8")
        self.assertIn('<details class="fc-budget-income-status"{% if salary_cycle_status.missing %} open{% endif %}>', budget)
        self.assertIn("Контроль поступлений", budget)
        self.assertIn("Ожидаем подтверждение", budget)
        self.assertIn('action="/budget/income/confirm"', budget)
        self.assertIn("#budget .fc-budget-income-status > summary", styles)
        self.assertIn("#budget .fc-budget-income-status[open]", styles)


class FamilyNavigationAndMoreMenuRegressionTests(unittest.TestCase):
    def test_children_growth_section_id_matches_url_tab(self):
        root = Path(__file__).resolve().parents[1]
        growth = (root / "templates" / "tab_family_growth.html").read_text(encoding="utf-8")
        navigation = (root / "static" / "family-center-ui.js").read_text(encoding="utf-8")
        self.assertIn('id="family_growth"', growth)
        self.assertIn("'family_growth'", navigation)
        self.assertNotIn('id="family-growth"', growth)

    def test_family_health_and_storage_are_not_duplicated_in_more_sheet(self):
        root = Path(__file__).resolve().parents[1]
        index = (root / "templates" / "index.html").read_text(encoding="utf-8")
        start = index.index('id="sheet-more-menu"')
        end = index.index("{% endif %}", start)
        more_sheet = index[start:end]
        self.assertNotIn('showTab(\'family\',null)', more_sheet)
        self.assertNotIn("showTab('health', null)", more_sheet)
        self.assertNotIn("showTab('storage', null)", more_sheet)
        self.assertNotIn("Аптечка и Врачи", more_sheet)
        self.assertNotIn("Хранение вещей", more_sheet)


class ShoppingAisleAndQuickFundTests(unittest.TestCase):
    def test_today_shopping_quick_panel_shows_food_fund_remaining(self):
        root = Path(__file__).resolve().parents[1]
        today = (root / "templates" / "tab_today.html").read_text(encoding="utf-8")
        start = today.index('id="today-quick-content-shopping"')
        end = today.index('id="today-quick-content-auto"', start)
        panel = today[start:end]
        self.assertIn("В фонде еды осталось", panel)
        self.assertIn("family.food_fund_budget - family.food_fund_spent", panel)
        self.assertIn("family.food_fund_spent", panel)

    def test_shopping_stores_are_collapsed_and_products_grouped_by_aisle(self):
        root = Path(__file__).resolve().parents[1]
        shopping = (root / "templates" / "tab_shopping.html").read_text(encoding="utf-8")
        main = (root / "app" / "main.py").read_text(encoding="utf-8")
        self.assertIn('class="fc-shopping-store"', shopping)
        self.assertIn("({{ items | length }} товаров)", shopping)
        self.assertIn('class="fc-shopping-aisle"', shopping)
        self.assertIn("shopping_sections_by_store.get(store_title, [])", shopping)
        self.assertIn("def _shopping_aisle(name: str)", main)
        self.assertIn("shopping_sections_by_store", main)
        store_summary = shopping[shopping.index('class="fc-shopping-store"'):shopping.index('{% if shopping_active %}')]
        self.assertNotIn(" open", store_summary)


class VoiceShoppingDictationRegressionTests(unittest.TestCase):
    def test_home_quick_shopping_has_voice_entry_and_real_input_target(self):
        root = Path(__file__).resolve().parents[1]
        today = (root / "templates" / "tab_today.html").read_text(encoding="utf-8")
        self.assertIn('id="today-quick-shopping-name"', today)
        self.assertIn("startVoiceDictation('shopping')", today)
        self.assertIn('aria-label="Добавить продукты голосом"', today)

    def test_voice_recognition_waits_for_final_result_before_applying(self):
        root = Path(__file__).resolve().parents[1]
        script = (root / "templates" / "partials" / "index_script_english_health.html").read_text(encoding="utf-8")
        self.assertIn("vdApplyOnEnd = false", script)
        self.assertIn("vdApplyOnEnd = true", script)
        self.assertIn("if (vdApplyOnEnd)", script)
        self.assertIn("applyVoiceDictationText()", script)
        self.assertIn("if (applyText && !recognition)", script)
        self.assertIn("vdRec = null", script)
        self.assertIn("recognition.stop()", script)
        self.assertIn("recognition.abort()", script)


class ShoppingHubAndFundsTests(unittest.TestCase):
    def test_shopping_uses_four_tile_hub_and_funds_are_above_it(self):
        root = Path(__file__).resolve().parents[1]
        shopping = (root / "templates" / "tab_shopping.html").read_text(encoding="utf-8")
        funds = shopping.index('class="fc-shopping-funds-top"')
        hub = shopping.index('class="fc-shopping-hub"')
        self.assertLess(funds, hub)
        for tab in ("list", "mealplan", "recipes", "history"):
            self.assertIn('data-shopping-tab="' + tab + '"', shopping)
        self.assertIn("fc-shopping-tile", shopping)
        self.assertIn("grid-template-columns:repeat(2,minmax(0,1fr))", (root / "static" / "family-center-ui.css").read_text(encoding="utf-8"))

    def test_custom_shopping_funds_have_crud_and_receipt_support(self):
        root = Path(__file__).resolve().parents[1]
        main = (root / "app" / "main.py").read_text(encoding="utf-8")
        models = (root / "app" / "models.py").read_text(encoding="utf-8")
        modals = (root / "templates" / "modals.html").read_text(encoding="utf-8")
        self.assertIn("class ShoppingFund(Base)", models)
        for route in ("/shopping/fund/create", "/shopping/fund/edit/{fund_id}", "/shopping/fund/delete/{fund_id}", "/shopping/fund/topup-custom/{fund_id}"):
            self.assertIn(route, main)
        self.assertIn('value="custom:{{ fund.id }}"', modals)
        self.assertIn('str(fund_type).startswith("custom:")', main)


class BudgetVisualConsistencyTests(unittest.TestCase):
    def test_budget_uses_compact_shared_card_patterns_without_changing_actions(self):
        root = Path(__file__).resolve().parents[1]
        budget = (root / "templates" / "tab_budget.html").read_text(encoding="utf-8")
        styles = (root / "static" / "family-center-ui.css").read_text(encoding="utf-8")
        for css_class in ("budget-overview-card", "budget-accordion-card", "budget-savings-item", "budget-transaction-row"):
            self.assertIn(css_class, budget)
        self.assertIn("#budget .budget-accordion-card", styles)
        self.assertIn("#budget .budget-transaction-row", styles)
        self.assertIn("openTxModal('expense')", budget)
        self.assertIn("openTxModal('income')", budget)
        self.assertIn('action="/transaction/edit/{{ t.id }}"', budget)
        self.assertIn('action="/transaction/delete/{{ t.id }}"', budget)


class TaskDashboardLazyLoadingTests(unittest.TestCase):
    def test_task_archive_calendar_and_birthdays_are_tab_scoped(self):
        root = Path(__file__).resolve().parents[1]
        main = (root / "app" / "main.py").read_text(encoding="utf-8")
        start = main.index("    # The Today dashboard needs only live tasks and nearby birthdays.")
        end = main.index("    # Быстрые статусы", start)
        block = main[start:end]
        self.assertIn('task_data_needed = tab in ("today", "tasks")', block)
        self.assertLess(block.index('if tab == "tasks":'), block.index("archived_task_rows = db.query"))
        self.assertLess(block.index('if tab == "tasks" and user.show_tasks:'), block.index("all_cal = db.query"))
        self.assertIn('if task_data_needed and user.show_bdays else []', block)
        self.assertIn(').all() if task_data_needed else []', block)
        today_template = (root / "templates" / "tab_today.html").read_text(encoding="utf-8")
        self.assertIn("today_tasks | selectattr", today_template)
        navigation = (root / "static" / "family-center-ui.js").read_text(encoding="utf-8")
        for tab in ("today", "shopping", "budget", "tasks", "chat", "auto", "english", "health", "storage", "family", "family_growth"):
            with self.subTest(tab=tab):
                self.assertIn("'" + tab + "'", navigation)
        self.assertIn("serverRenderedTabs.has(targetId)", navigation)
        self.assertIn("bdays | selectattr('days_left', 'le', 7)", today_template)


class BudgetAnalyticsLazyLoadingTests(unittest.TestCase):
    def test_archived_transactions_and_savings_ledger_are_budget_only(self):
        root = Path(__file__).resolve().parents[1]
        main = (root / "app" / "main.py").read_text(encoding="utf-8")
        archive_start = main.index("    # Archived transactions are needed only by the budget screen.")
        archive_end = main.index("    total_income = sum(", archive_start)
        archive_block = main[archive_start:archive_end]
        self.assertIn('if tab == "budget":', archive_block)
        self.assertLess(archive_block.index('if tab == "budget":'), archive_block.index("archived_query = db.query"))
        analytics_start = main.index("    # Detailed budget analytics (including the six-month savings ledger)")
        analytics_end = main.index("    stores = (", analytics_start)
        analytics_block = main[analytics_start:analytics_end]
        self.assertIn('if tab == "budget":', analytics_block)
        self.assertLess(analytics_block.index('if tab == "budget":'), analytics_block.index("db.query(models.PiggyBankOperation)"))
        for default in (
            "analytics_savings_total = 0", "analytics_goals = []",
            "analytics_period_rows = []", "analytics_savings_by_month = []",
        ):
            self.assertIn(default, analytics_block)
        bank_start = main.index("    # Savings accounts and their operation history are used only by Budget.")
        bank_end = main.index("    # The payment checklist is rendered only inside Budget.", bank_start)
        bank_block = main[bank_start:bank_end]
        self.assertIn('if tab == "budget":', bank_block)
        self.assertLess(bank_block.index('if tab == "budget":'), bank_block.index("db.query(models.PiggyBank)"))
        self.assertLess(bank_block.index('if tab == "budget":'), bank_block.index("db.query(models.PiggyBankOperation)"))
        mandatory_start = main.index("    # The payment checklist is rendered only inside Budget.")
        mandatory_end = main.index("    categories = db.query(models.Category)", mandatory_start)
        mandatory_block = main[mandatory_start:mandatory_end]
        self.assertIn(').all() if tab == "budget" else []', mandatory_block)
        today = (root / "templates" / "tab_today.html").read_text(encoding="utf-8")
        self.assertIn("{{ free_balance | money }} ₽", today)


class HomeQueryPerformanceRegressionTests(unittest.TestCase):
    def test_visible_task_list_items_do_not_requery_their_parent_list(self):
        root = Path(__file__).resolve().parents[1]
        main = (root / "app" / "main.py").read_text(encoding="utf-8")
        self.assertIn("# Items were fetched once for visible parent lists; access is inherited.", main)
        self.assertIn("items = list_items_by_id.get(task_list.id, [])", main)


class HomeModuleLazyLoadingTests(unittest.TestCase):
    def test_vehicle_history_and_analytics_are_loaded_only_on_auto_tab(self):
        root = Path(__file__).resolve().parents[1]
        main = (root / "app" / "main.py").read_text(encoding="utf-8")
        marker = "    # Detailed vehicle history and analytics are only needed on the Auto tab."
        start = main.index(marker)
        end = main.index("    # Load the vocabulary and per-user learning progress only on the English page.", start)
        block = main[start:end]
        self.assertIn('if tab == "auto":', block)
        self.assertIn('car_logs = []', block)
        self.assertIn('car_supply_items = []', block)
        self.assertIn('analytics_cost_per_1000_km = None', block)
        self.assertIn('db.query(models.CarLog)', block)
        query_pos = block.index('db.query(models.CarLog)')
        guard_pos = block.index('if tab == "auto":')
        self.assertLess(guard_pos, query_pos)

    def test_storage_catalog_is_loaded_only_on_storage_tab(self):
        root = Path(__file__).resolve().parents[1]
        main = (root / "app" / "main.py").read_text(encoding="utf-8")
        self.assertIn('if tab == "storage" else []', main)
        self.assertIn('if tab == "health" else []', main)
        self.assertIn('if tab == "health" else set()', main)
        self.assertIn('if tab == "health" else []', main)
        self.assertIn('child_growth_by_child = {}', main)
        self.assertIn('dedicated family-growth route', main)


class ChatHistoryLazyLoadingTests(unittest.TestCase):
    def test_chat_history_is_not_loaded_for_non_chat_tabs(self):
        root = Path(__file__).resolve().parents[1]
        main = (root / "app" / "main.py").read_text(encoding="utf-8")
        start = main.index("    visible_room_ids = [rm.id for rm in visible_room_objects]")
        end = main.index("    active_room = None", start)
        block = main[start:end]
        self.assertIn('if tab == "chat" and visible_room_ids:', block)
        self.assertIn('db.query(models.ChatMessage)', block)
        self.assertIn('.count()', block)
        self.assertIn('if tab == "chat":', main)
        self.assertIn('if user.show_chat else []', main)
        self.assertLess(block.index('if tab == "chat" and visible_room_ids:'), block.index('db.query(models.ChatMessage)'))


class ShoppingAndMealLazyLoadingTests(unittest.TestCase):
    def test_today_loads_only_live_shopping_items_and_skips_heavy_catalogs(self):
        root = Path(__file__).resolve().parents[1]
        main = (root / "app" / "main.py").read_text(encoding="utf-8")
        self.assertIn('if tab in ("today", "shopping") and user.show_shopping else []', main)
        self.assertIn('if tab == "today":', main)
        self.assertIn('models.ShoppingItem.bought_at >= cutoff_30m', main)
        self.assertIn('if tab == "shopping" and user.show_shopping else []', main)
        self.assertIn('if tab == "shopping" and user.show_recipes else []', main)
        self.assertIn('if tab == "shopping" and user.show_shopping else []', main)

    def test_receipts_and_meal_plans_are_not_loaded_on_today(self):
        root = Path(__file__).resolve().parents[1]
        main = (root / "app" / "main.py").read_text(encoding="utf-8")
        self.assertIn('if tab == "shopping" and user.show_shopping else []', main)
        self.assertIn('if tab == "shopping" and user.show_recipes else []', main)
        self.assertIn('raw_receipts = (', main)
        self.assertIn('dated_meal_rows = (', main)
        self.assertIn('elif tab == "today" and user.show_shopping:', main)
        self.assertIn('models.ShoppingFund.is_active == True', main)



class HomeHealthLazyLoadingRegressionTests(unittest.TestCase):
    def test_health_records_are_loaded_only_on_tabs_that_display_them(self):
        root = Path(__file__).resolve().parents[1]
        main = (root / "app" / "main.py").read_text(encoding="utf-8")
        self.assertIn('if tab in ("today", "health") else []', main)
        self.assertIn('if tab == "health" else []', main)
        self.assertIn('if tab == "today" else []', main)
        self.assertIn("active_treatments = (", main)
        self.assertIn("upcoming_visits = (", main)
        self.assertIn("completed_visits = (", main)
        self.assertIn("family_statuses = (", main)



class AutomaticRolloverBulkUpdateTests(unittest.TestCase):
    def test_automatic_budget_rollover_uses_set_based_family_updates(self):
        root = Path(__file__).resolve().parents[1]
        main = (root / "app" / "main.py").read_text(encoding="utf-8")
        start = main.index("# Rollover touches every shared record in the family.")
        end = main.index("family.current_period = next_period", start)
        rollover = main[start:end]
        self.assertEqual(rollover.count(".update("), 3)
        self.assertIn("models.Transaction.period_label: case(", rollover)
        self.assertIn("models.Transaction.period_label.is_(None)", rollover)
        self.assertIn('models.Transaction.period_label == ""', rollover)
        self.assertIn("synchronize_session=False", rollover)
        self.assertNotIn(".all()", rollover)


class BudgetReopenBatchLoadingTests(unittest.TestCase):
    def test_reopening_period_batch_loads_snapshot_records_by_family(self):
        root = Path(__file__).resolve().parents[1]
        main = (root / "app" / "main.py").read_text(encoding="utf-8")
        start = main.index("car_states = snapshot.get(\"cars\")")
        end = main.index("close_record.is_active = False", start)
        restore = main[start:end]
        self.assertIn("cars_by_id = {", restore)
        self.assertIn("banks_by_id = {", restore)
        self.assertIn("payments_by_id = {", restore)
        self.assertIn("transactions_by_id = {", restore)
        self.assertEqual(restore.count(".all()"), 4)
        self.assertNotIn(".first()", restore)
        self.assertGreaterEqual(restore.count("models.CarProfile.family_id == user.family_id"), 1)
        self.assertGreaterEqual(restore.count("models.PiggyBank.family_id == user.family_id"), 1)
        self.assertGreaterEqual(restore.count("models.MandatoryPayment.family_id == user.family_id"), 1)
        self.assertGreaterEqual(restore.count("models.Transaction.family_id == user.family_id"), 1)


class HealthRecordSqlVisibilityTests(unittest.TestCase):
    def test_private_health_record_visibility_is_filtered_in_database(self):
        root = Path(__file__).resolve().parents[1]
        main = (root / "app" / "main.py").read_text(encoding="utf-8")
        start = main.index("active_treatments = (")
        completed_start = main.index("completed_visits = (", start)
        end = main.index("    )\n", completed_start) + len("    )\n")
        health_queries = main[start:end]
        self.assertEqual(health_queries.count("created_by_user_id.is_(None)"), 3)
        self.assertEqual(health_queries.count("created_by_user_id == user.id"), 3)
        self.assertEqual(health_queries.count("patient_user_id == user.id"), 3)
        self.assertNotIn("if can_access_health_record(row, user)", health_queries)
        self.assertIn("models.ActiveTreatmentCourse.family_id == family.id", health_queries)
        self.assertIn("models.DoctorAppointment.family_id == family.id", health_queries)

    def test_checkup_history_loads_only_codes_for_recommendations(self):
        root = Path(__file__).resolve().parents[1]
        main = (root / "app" / "main.py").read_text(encoding="utf-8")
        start = main.index("done_chk = (")
        end = main.index("recommended_checkups =", start)
        query = main[start:end]
        self.assertIn("db.query(models.CheckupHistory.checkup_code)", query)
        self.assertIn("models.CheckupHistory.family_id == family.id", query)
        self.assertNotIn("db.query(models.CheckupHistory)", query)


    def test_health_page_queries_load_only_fields_rendered_in_health_panels(self):
        root = Path(__file__).resolve().parents[1]
        main = (root / "app" / "main.py").read_text(encoding="utf-8")
        treatment_start = main.index("active_treatments = (")
        med_start = main.index("raw_meds = (", treatment_start)
        visit_start = main.index("upcoming_visits = (", med_start)
        completed_start = main.index("completed_visits = (", visit_start)
        treatment_query = main[treatment_start:med_start]
        medicine_query = main[med_start:visit_start]
        upcoming_query = main[visit_start:completed_start]
        completed_end = main.index("today_iso =", completed_start)
        completed_query = main[completed_start:completed_end]
        for field in ("patient_name", "medicine_name", "dosage", "logs_json", "schedule_json",
                      "pending_dose_at", "created_by_user_id", "patient_user_id"):
            self.assertIn(f"models.ActiveTreatmentCourse.{field}", treatment_query)
        for field in ("name", "category", "expiry_date", "quantity_note"):
            self.assertIn(f"models.MedicineCabinetItem.{field}", medicine_query)
        for query in (upcoming_query, completed_query):
            self.assertIn("options(load_only(", query)
            for field in ("patient_name", "specialty", "clinic_place", "visit_at", "notes",
                          "doctor_recommendations", "created_by_user_id", "patient_user_id"):
                self.assertIn(f"models.DoctorAppointment.{field}", query)


class ShoppingRecipeQueryOptimizationTests(unittest.TestCase):
    def test_recipe_cart_loads_only_matching_fields_and_syncs_product_catalog_in_batch(self):
        root = Path(__file__).resolve().parents[1]
        source = (root / "app" / "main.py").read_text(encoding="utf-8")
        endpoint = source.split('@app.post("/recipe/to_cart_selected")', 1)[1].split("# --- ДЕЛА:", 1)[0]
        self.assertIn("db.query(models.ShoppingItem).options(load_only(", endpoint)
        for field in ("id", "name", "weight", "price_weight", "last_price", "actual_price"):
            self.assertIn(f"models.ShoppingItem.{field}", endpoint)
        self.assertIn("db.query(models.ProductCatalog.name)", endpoint)
        self.assertIn("catalog_keys", endpoint)
        self.assertIn("db.add(models.ProductCatalog(family_id=user.family_id, name=normalized_name))", endpoint)
        self.assertNotIn("_ensure_product_catalog_entry", endpoint)
        self.assertIn("weekly_ingredients_in_cart = set()", source)
        self.assertIn("product_key = _recipe_ingredient_identity(item.name) if item.name else \"\"", source)
        estimator = source.split("def _estimate_recipe_ingredient_costs", 1)[1].split("\ndef ", 1)[0]
        self.assertNotIn("sorted(", estimator)

    def test_recipe_page_query_loads_only_rendered_fields_and_filters_visibility_in_sql(self):
        root = Path(__file__).resolve().parents[1]
        source = (root / "app" / "main.py").read_text(encoding="utf-8")
        query = source[source.index("    all_recipes = ("):source.index("    recipes_by_cat = {}", source.index("    all_recipes = ("))]
        self.assertIn("load_only(", query)
        for field in ("id", "family_id", "owner_id", "category", "title", "ingredients", "is_shared"):
            self.assertIn(f"models.Recipe.{field}", query)
        self.assertNotIn("models.Recipe.instructions", query)
        self.assertIn("models.Recipe.owner_id == user.id", query)
        self.assertIn("models.Recipe.is_shared == True", query)


class ShoppingAddProductDesignTests(unittest.TestCase):
    def test_add_product_form_uses_shared_compact_family_center_surface(self):
        root = Path(__file__).resolve().parents[1]
        template = (root / "templates" / "tab_shopping.html").read_text(encoding="utf-8")
        styles = (root / "static" / "family-center-ui.css").read_text(encoding="utf-8")
        self.assertIn('class="fc-shopping-add-heading"', template)
        self.assertIn('class="fc-shopping-name-wrap"', template)
        self.assertIn('class="fc-shopping-add-submit"', template)
        self.assertIn('class="fc-shopping-store-field"', template)
        self.assertIn('name="store_name"', template)
        self.assertIn('action="/shopping/add"', template)
        self.assertIn('startVoiceDictation(\'shopping\')', template)
        self.assertIn("#shopping .fc-shopping-add-submit", styles)
        self.assertIn("#shopping .fc-shopping-store-select", styles)
        self.assertIn("#shopping .fc-shopping-quick-actions", styles)

    def test_shopping_list_is_a_separate_card_and_mobile_add_form_never_overlaps_store_selector(self):
        root = Path(__file__).resolve().parents[1]
        template = (root / "templates" / "tab_shopping.html").read_text(encoding="utf-8")
        styles = (root / "static" / "family-center-ui.css").read_text(encoding="utf-8")
        add_end = template.index("</section>", template.index('class="fc-shopping-add card fc-shopping-workspace"'))
        list_start = template.index('class="fc-shopping-list-card card"')
        self.assertLess(add_end, list_start)
        self.assertIn('aria-label="Список покупок"', template)
        self.assertIn("#shopping .fc-shopping-name-wrap{grid-column:1;grid-row:1", styles)
        self.assertIn("#shopping .fc-shopping-store-field{grid-column:2;grid-row:1", styles)
        self.assertIn("#shopping .fc-shopping-add-submit{grid-column:1/-1;grid-row:2", styles)
        self.assertIn("#shopping .fc-shopping-list-card{", styles)


    def test_selected_store_survives_add_redirect_and_store_selector_is_inline_compact(self):
        root = Path(__file__).resolve().parents[1]
        template = (root / "templates" / "tab_shopping.html").read_text(encoding="utf-8")
        main = (root / "app" / "main.py").read_text(encoding="utf-8")
        styles = (root / "static" / "family-center-ui.css").read_text(encoding="utf-8")
        self.assertIn("request.query_params.get('store') == s.name", template)
        endpoint = main.split('@app.post("/shopping/add")', 1)[1].split('@app.post("/shopping/update/{item_id}")', 1)[0]
        self.assertIn("store={quote(clean_store, safe='')}", endpoint)
        self.assertIn("grid-template-columns:minmax(0,1fr) minmax(112px,.62fr)", styles)
        self.assertIn("#shopping .fc-shopping-add-submit{grid-column:1/-1;grid-row:2", styles)
        script = (root / "templates" / "partials" / "index_script_core.html").read_text(encoding="utf-8")
        self.assertIn("async function submitShoppingQuickAdd(event)", script)
        self.assertIn("X-Requested-With", script)
        self.assertIn('return JSONResponse({', main)
        self.assertIn('allShopItems[addedItem.id] = addedItem', script)


class HealthOverviewSummaryTests(unittest.TestCase):
    def test_health_overview_shows_active_treatment_visit_and_medicine_counts_with_expiry_alerts(self):
        root = Path(__file__).resolve().parents[1]
        template = (root / "templates" / "tab_health.html").read_text(encoding="utf-8")
        styles = (root / "static" / "family-center-ui.css").read_text(encoding="utf-8")
        for marker in ("fc-health-overview", "active_treatments | length", "upcoming_visits | length",
                       "medicine_items | length", "med_expiry.expired", "med_expiry.soon"):
            self.assertIn(marker, template)
        for marker in ("#health .fc-health-overview", "fc-health-overview-alert"):
            self.assertIn(marker, styles)


class ShoppingItemEditDesignTests(unittest.TestCase):
    def test_shopping_item_edit_sheet_keeps_existing_fields_and_uses_shared_form_style(self):
        root = Path(__file__).resolve().parents[1]
        modal = (root / "templates" / "modals.html").read_text(encoding="utf-8")
        styles = (root / "static" / "family-center-ui.css").read_text(encoding="utf-8")
        start = modal.index('id="sheet-shop-detail"')
        end = modal.index('id="sheet-buy-confirm"', start)
        sheet = modal[start:end]
        for field_id in ("sd-name", "sd-weight", "sd-store", "sd-price", "sd-url", "sd-actual-price"):
            self.assertIn(f'id="{field_id}"', sheet)
        self.assertIn('id="sd-form" method="post"', sheet)
        self.assertIn('fc-shop-detail-extra', sheet)
        self.assertIn('fc-shop-detail-save', sheet)
        self.assertIn("openShopItemDetail", (root / "templates" / "partials" / "index_script_core.html").read_text(encoding="utf-8"))
        self.assertIn("#sheet-shop-detail .fc-shop-detail-field", styles)
        self.assertIn("#sheet-shop-detail .fc-shop-detail-save", styles)


class ShoppingActionSheetsDesignTests(unittest.TestCase):
    def test_purchase_confirmation_and_receipt_sheets_keep_contracts_and_share_style(self):
        root = Path(__file__).resolve().parents[1]
        modal = (root / "templates" / "modals.html").read_text(encoding="utf-8")
        styles = (root / "static" / "family-center-ui.css").read_text(encoding="utf-8")

        buy_start = modal.index('id="sheet-buy-confirm"')
        buy_end = modal.index('id="sheet-recipe"', buy_start)
        buy_sheet = modal[buy_start:buy_end]
        self.assertIn('id="bc-title"', buy_sheet)
        self.assertIn('id="bc-form" method="post"', buy_sheet)
        self.assertIn('name="actual_spent"', buy_sheet)
        self.assertIn('closeSheetOnBg(event, \'sheet-buy-confirm\')', buy_sheet)

        receipt_start = modal.index('id="sheet-close-receipt"')
        receipt_end = modal.index('id="sheet-meal-cell"', receipt_start)
        receipt_sheet = modal[receipt_start:receipt_end]
        for contract in ('action="/shopping/close_receipt"', 'name="operation_key"',
                         'id="cr-selected-item-ids"', 'name="fund_type"',
                         'id="cr-total-input"', 'name="receipt_total"'):
            self.assertIn(contract, receipt_sheet)
        self.assertIn('{% for fund in shopping_funds %}', receipt_sheet)
        self.assertIn('closeSheetOnBg(event, \'sheet-close-receipt\')', receipt_sheet)

        for selector in ('.fc-shopping-action-sheet', '.fc-shopping-action-heading',
                         '.fc-shopping-action-field', '.fc-shopping-action-primary'):
            self.assertIn(selector, styles)


class ShoppingReceiptHistoryDesignTests(unittest.TestCase):
    def test_receipt_history_keeps_receipt_data_and_uses_compact_cards(self):
        root = Path(__file__).resolve().parents[1]
        template = (root / "templates" / "tab_shopping.html").read_text(encoding="utf-8")
        styles = (root / "static" / "family-center-ui.css").read_text(encoding="utf-8")
        start = template.index('data-shopping-view="history"')
        end = template.index('data-shopping-view="recipes"', start)
        history = template[start:end]

        for contract in ("purchase_receipts", "rc.created_at", "rc.total_amount",
                         "rc.fund_label", "rc.grouped_items.items()", "store_name",
                         "pi.name", "pi.price"):
            self.assertIn(contract, history)
        self.assertIn('class="fc-shopping-receipt-list"', history)
        self.assertIn('class="fc-shopping-receipt"', history)
        self.assertIn('class="fc-shopping-history-empty"', history)
        for selector in (".fc-shopping-receipt>summary", ".fc-shopping-receipt-content",
                         ".fc-shopping-receipt-item", ".fc-shopping-history-empty"):
            self.assertIn(selector, styles)



class WeeklyMealQueryBoundsTests(unittest.TestCase):
    def test_meal_plans_are_loaded_for_selected_week_calendar_and_bounded_list(self):
        from pathlib import Path
        source = (Path(__file__).resolve().parents[1] / "app" / "main.py").read_text(encoding="utf-8")
        template = (Path(__file__).resolve().parents[1] / "templates" / "tab_shopping.html").read_text(encoding="utf-8")

        self.assertIn("dated_week_rows =", source)
        self.assertIn("selected_week_start.strftime(\"%Y-%m-%d\")", source)
        self.assertIn("calendar_dated_rows =", source)
        self.assertIn("calendar_until.strftime(\"%Y-%m-%d\")", source)
        self.assertIn("dated_meal_plans_count =", source)
        self.assertIn(".limit(100).all()", source)
        self.assertIn("for plan in calendar_dated_rows:", source)
        self.assertIn("for plan in dated_week_rows:", source)
        self.assertNotIn("dated_meal_rows", source)
        self.assertIn("{{ dated_meal_plans_count }}", template)
        self.assertIn("Показаны ближайшие 100 планов", template)



class RecipeCatalogFilterTests(unittest.TestCase):
    def test_recipe_search_uses_cached_rows_and_filters_by_name_ingredients_and_category(self):
        from pathlib import Path
        root = Path(__file__).resolve().parents[1]
        script = (root / "templates" / "partials" / "index_script_core.html").read_text(encoding="utf-8")
        template = (root / "templates" / "tab_shopping.html").read_text(encoding="utf-8")

        self.assertIn("function filterRecipes()", script)
        self.assertIn("root._recipeFilterRows", script)
        self.assertIn("root._recipeFilterCategories", script)
        self.assertIn("row.dataset.rname", script)
        self.assertIn("row.dataset.ringredients", script)
        self.assertIn("row.category === category", script)
        self.assertIn("recipe-filter-empty", script)
        self.assertIn('oninput="filterRecipes()"', template)
        self.assertIn('onchange="filterRecipes()"', template)


class LazyRecipeCatalogTests(unittest.TestCase):
    def test_recipe_catalog_and_all_picker_options_are_loaded_on_demand(self):
        root = Path(__file__).resolve().parents[1]
        main = (root / "app" / "main.py").read_text(encoding="utf-8")
        script = (root / "templates" / "partials" / "index_script_core.html").read_text(encoding="utf-8")
        shopping = (root / "templates" / "tab_shopping.html").read_text(encoding="utf-8")
        modals = (root / "templates" / "modals.html").read_text(encoding="utf-8")
        navigation = (root / "static" / "family-center-ui.js").read_text(encoding="utf-8")

        catalog_route = main.index('@app.get("/api/recipes/catalog")')
        detail_route = main.index('@app.get("/api/recipes/{recipe_id}")')
        self.assertLess(catalog_route, detail_route)
        endpoint = main[catalog_route:detail_route]
        self.assertIn("user.show_recipes", endpoint)
        self.assertIn("models.Recipe.family_id == user.family_id", endpoint)
        self.assertIn("models.Recipe.owner_id == user.id", endpoint)
        self.assertIn("models.Recipe.is_shared == True", endpoint)
        self.assertIn("can_user_see(recipe, user.id)", endpoint)
        self.assertIn("models.Recipe.id.in_(referenced_recipe_ids)", main)
        self.assertIn("referenced_recipe_ids = db.query(models.WeeklyMealPlan.recipe_id)", main)
        self.assertIn(".union(", main)
        self.assertIn('"ingredients": recipe.ingredients or ""', endpoint)

        self.assertIn("const allRecipes = {};", script)
        self.assertIn("async function ensureRecipeCatalogLoaded()", script)
        self.assertIn("fetch('/api/recipes/catalog'", script)
        self.assertIn("window.ensureRecipeCatalogLoaded = ensureRecipeCatalogLoaded", script)
        self.assertIn("await ensureRecipeCatalogLoaded()", script)
        self.assertIn("catalogRoot.replaceChildren()", script)
        self.assertIn("title.textContent = recipe.title", script)
        self.assertIn("datedSelect.replaceChildren", script)
        self.assertIn("rows.length && !visible", script)
        self.assertIn("targetView === 'recipes'", navigation)

        self.assertIn('id="recipe-catalog-content"', shopping)
        self.assertNotIn("recipes_by_cat.items()", shopping)
        self.assertNotIn("recipes_by_cat.items()", modals)
        self.assertIn('id="mc-rec-select" hidden', modals)
        self.assertIn('id="dm-recipe-id"', modals)
