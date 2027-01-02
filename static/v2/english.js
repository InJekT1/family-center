(() => {
  const app = document.getElementById("english-app");
  if (!app) return;
  const $ = (selector) => app.querySelector(selector);
  const storagePrefix = "fc-v2-english-progress-v3";
  const levels = ["A0", "A1", "A2", "B1", "B2", "C1", "C2"];
  const placementLevels = ["A1", "A2", "B1", "B2"];
  const alphabet = [
    ["A","эй","apple","яблоко"],["B","би","book","книга"],["C","си","cat","кот"],["D","ди","dog","собака"],
    ["E","и","egg","яйцо"],["F","эф","fish","рыба"],["G","джи","girl","девочка"],["H","эйч","house","дом"],
    ["I","ай","ice","лёд"],["J","джей","juice","сок"],["K","кей","key","ключ"],["L","эл","lion","лев"],
    ["M","эм","mother","мама"],["N","эн","name","имя"],["O","оу","orange","апельсин"],["P","пи","pen","ручка"],
    ["Q","кью","queen","королева"],["R","ар","red","красный"],["S","эс","sun","солнце"],["T","ти","tree","дерево"],
    ["U","ю","umbrella","зонт"],["V","ви","van","фургон"],["W","дабл-ю","water","вода"],["X","экс","box","коробка"],
    ["Y","уай","yellow","жёлтый"],["Z","зэд","zebra","зебра"]
  ].map(([letter, pronunciation, example, translation], i) => ({
    id: 100 + i, en: letter, ru: "Буква " + letter, pronunciation,
    example: example + " — " + translation, level: "A1"
  }));
  const legacyLevelWords = [["because","потому что","бикоз","I smile because I am happy."],["usually","обычно","южуэли","I usually walk."],["although","хотя","олзоу","Although it rains, we go."],["environment","окружающая среда","инвайронмент","We protect the environment."],["achievement","достижение","эчивмент","It was a great achievement."],["reliable","надёжный","рилайэбл","This source is reliable."]].map(([en, ru, pronunciation, example], index) => ({
    id: 22 + index, en, ru, pronunciation, example, level: index < 2 ? "A2" : "B1"
  }));
  const importedVocabulary = () => {
    const content = window.FC_ENGLISH_CONTENT || {};
    const output = [];
    const append = (level, idBase, rows, topic) => {
      rows.forEach((row, index) => {
        if (!Array.isArray(row) || !row[0] || !row[1]) return;
        output.push({
          id: idBase + index, en: String(row[0]).trim(), ru: String(row[1]).trim(),
          pronunciation: "", example: String(row[2] || ""), exampleRu: String(row[3] || ""),
          topic: topic || "", level
        });
      });
    };
    const a2 = content.A2 || {};
    let a2Index = 0;
    (a2.vocab || []).forEach((group) => {
      append("A2", 20000 + a2Index, group.items || [], group.title || "");
      a2Index += (group.items || []).length;
    });
    (a2.a2VocabularyExtension || []).flat(2).forEach((row) => {
      if (!Array.isArray(row)) return;
      append("A2", 20000 + a2Index, [row], "Расширенная лексика");
      a2Index += 1;
    });
    append("A2", 20000 + a2Index, a2.expansion || [], "Дополнительная лексика");
    a2Index += (a2.expansion || []).length;
    [["B1", 30000], ["B2", 40000], ["C1", 50000], ["C2", 60000]].forEach(([level, idBase]) => {
      let index = 0;
      ((content[level] || {}).themes || []).forEach((theme) => {
        (theme[1] || []).forEach((row) => {
          append(level, idBase + index, [row], theme[0] || "");
          index += 1;
        });
      });
    });
    return output;
  };
  const buildWordCatalog = () => (window.FC_ENGLISH_A1_FULL || []).map(([id, en, ru, pronunciation, example, exampleRu, topic]) => ({
    id, en, ru, pronunciation, example, exampleRu, topic, level: "A1"
  })).concat(legacyLevelWords, importedVocabulary());
  let words = buildWordCatalog();
  // Deferred C1/C2 packs arrive after the initial workspace boot; rebuild the lesson catalog
  // so advanced-level lessons and SRS see the same vocabulary as exams and statistics.
  window.FCV2EnglishRefreshVocabulary = () => {
    words = buildWordCatalog();
    validIds = new Set([...alphabet, ...words].map((word) => word.id));
    canonicalIdById = buildCanonicalIdMap();
    state.known = canonicalizeWordIds(state.known);
    state.favorites = canonicalizeWordIds(state.favorites);
    state.review = remapVocabularyRecords(state.review);
    state.mistakes = remapVocabularyRecords(state.mistakes);
    registerVocabularyLevels();
    return words.length;
  };
  const questions = [
    ["A1","Choose the correct word: «яблоко»",["apple","apply","April"],0],
    ["A1","Complete: I ___ a student.",["am","is","are"],0],
    ["A1","What is the plural of «book»?",["books","bookes","book"],0],
    ["A1","Choose the opposite of «big».",["small","long","high"],0],
    ["A2","She ___ to work every day.",["go","goes","going"],1],
    ["A2","We have lived here ___ 2020.",["for","since","from"],1],
    ["A2","Choose the correct question.",["Where you live?","Where do you live?","Where does you live?"],1],
    ["A2","I was tired, ___ I went to bed early.",["so","because","although"],0],
    ["B1","If I ___ more time, I would travel.",["have","had","will have"],1],
    ["B1","She said she ___ busy.",["is","was","be"],1],
    ["B1","The report ___ yesterday.",["was written","wrote","has write"],0],
    ["B1","I look forward to ___ you.",["see","seeing","saw"],1],
    ["B2","Hardly ___ arrived when it started raining.",["we had","had we","we have"],1],
    ["B2","The proposal was rejected, ___ surprised nobody.",["that","what","which"],2],
    ["B2","You ___ have told me earlier; I could have helped.",["should","must","can"],0],
    ["B2","Choose the closest meaning to «meticulous».",["careless","very careful","quick"],1],
    ["C1","The findings are broadly ___ with previous research.",["consistent","consisting","consisted"],0],
    ["C1","Were it not for her help, we ___ failed.",["would have","will have","had"],0],
    ["C1","His argument is persuasive, albeit somewhat ___.",["flawed","flaw","flawing"],0],
    ["C1","Choose the best synonym for «ubiquitous».",["rare","found everywhere","temporary"],1],
    ["C2","The wording was deliberately ___, allowing two interpretations.",["equivocal","equivalent","equitable"],0],
    ["C2","Her response was so ___ that it revealed nothing.",["circumspect","candid","explicit"],0],
    ["C2","Choose the correct phrase.",["a foregone conclusion","a forgone conclude","a forego conclusion"],0],
    ["C2","«To gainsay» most nearly means:",["to deny or contradict","to praise","to postpone"],0]
  ];
  const placementQuestions = questions.filter(([level]) => placementLevels.includes(level));
  const emptyState = () => ({
    level: null, mode: "level", known: [], favorites: [], lessons: 0,
    correct: 0, answered: 0, placement: null, lessonCursor: 0, review: {}, mistakes: {},
    reviewStats: { attempts: 0, correct: 0, lapses: 0, todayDate: "", todayAttempts: 0, todayCorrect: 0 },
    grammarCompleted: [], grammarAnswered: 0, grammarCorrect: 0,
    daily: { date: "", step: 0, completedDates: [], totalMinutes: 0, sessions: 0 },
    completedLevels: [], completedLessons: [], readingDictionary: []
  });
  let state = emptyState();
  let storageKey = null;
  let loadedUserId = null;
  let lessonIndex = 0, wordIndex = 0, gameIndex = 0;
  let placementIndex = 0, placementScore = 0, placementCorrectByLevel = {};
  let selectedAnswer = null, currentWordId = null, gameMode = "translate";
  let grammarIndex = 0, grammarAnsweredCurrent = false;
  let currentLessonWords = [], lessonExerciseAnswers = {};
  let activeGameMode = "pairs", sprintTimer = null, sprintRemaining = 30, sprintScore = 0;
  let pairCards = [], pairOpen = [], pairMatched = new Set(), builderSentence = [], builderSelection = [];
  let currentBuilderWord = null, currentSprintWord = null;

  let validIds = new Set([...alphabet, ...words].map((word) => word.id));
  const persist = () => {
    if (storageKey) {
      try { localStorage.setItem(storageKey, JSON.stringify(state)); } catch (_) {}
    }
    updateStats();
  };
  const normalizeCompletedDates = (values) => {
    const valid = new Set();
    (Array.isArray(values) ? values : []).forEach((day) => {
      if (typeof day !== "string" || !/^\d{4}-\d{2}-\d{2}$/.test(day)) return;
      const parsed = new Date(day + "T00:00:00.000Z");
      if (Number.isFinite(parsed.getTime()) && parsed.toISOString().slice(0, 10) === day) valid.add(day);
    });
    return [...valid].sort().slice(-365);
  };
  const loadProgressForCurrentUser = async () => {
    const response = await fetch("/api/v2/auth/me", { credentials: "same-origin" });
    if (!response.ok) throw new Error("Не удалось определить пользователя. Войдите в аккаунт ещё раз.");
    const data = await response.json();
    const userId = Number(data.user?.id);
    if (!Number.isInteger(userId) || userId < 1) throw new Error("Не удалось определить профиль обучения.");
    if (loadedUserId === userId) return;
    loadedUserId = userId;
    storageKey = storagePrefix + ":" + userId;
    state = emptyState();
    try {
      const saved = JSON.parse(localStorage.getItem(storageKey) || "null");
      if (saved && typeof saved === "object" && !Array.isArray(saved)) {
        state = { ...emptyState(), ...saved };
        state.level = levels.includes(state.level) ? state.level : null;
        state.mode = ["zero", "placement", "level"].includes(state.mode) ? state.mode : "level";
        state.known = canonicalizeWordIds(Array.isArray(state.known) ? state.known.filter((id) => validIds.has(id) || isDeferredVocabularyId(id)) : []);
        state.favorites = canonicalizeWordIds(Array.isArray(state.favorites) ? state.favorites.filter((id) => validIds.has(id) || isDeferredVocabularyId(id)) : []);
        state.lessons = Number.isSafeInteger(state.lessons) && state.lessons >= 0 ? state.lessons : 0;
        state.correct = Number.isSafeInteger(state.correct) && state.correct >= 0 ? state.correct : 0;
        state.answered = Number.isSafeInteger(state.answered) && state.answered >= 0 ? state.answered : 0;
        state.lessonCursor = Number.isSafeInteger(state.lessonCursor) && state.lessonCursor >= 0 ? state.lessonCursor : 0;
        state.review = state.review && typeof state.review === "object" && !Array.isArray(state.review) ? state.review : {};
        state.mistakes = state.mistakes && typeof state.mistakes === "object" && !Array.isArray(state.mistakes) ? state.mistakes : {};
        state.completedLevels = Array.isArray(state.completedLevels) ? state.completedLevels.filter((level) => levels.includes(level)) : [];
        state.completedLessons = Array.isArray(state.completedLessons) ? state.completedLessons.filter((item) => typeof item === "string") : [];
        state.readingDictionary = Array.isArray(state.readingDictionary) ? state.readingDictionary.filter((item) => item && typeof item.en === "string" && typeof item.ru === "string") : [];
        state.reviewStats = state.reviewStats && typeof state.reviewStats === "object" && !Array.isArray(state.reviewStats)
          ? state.reviewStats : { attempts: 0, correct: 0, lapses: 0 };
        ["attempts", "correct", "lapses", "todayAttempts", "todayCorrect"].forEach((key) => {
          state.reviewStats[key] = Number.isSafeInteger(state.reviewStats[key]) && state.reviewStats[key] >= 0 ? state.reviewStats[key] : 0;
        });
        const reviewToday = new Date().toLocaleDateString("sv-SE");
        if (state.reviewStats.todayDate !== reviewToday) {
          state.reviewStats.todayDate = reviewToday;
          state.reviewStats.todayAttempts = 0;
          state.reviewStats.todayCorrect = 0;
        }
        Object.keys(state.review).forEach((id) => {
          if ((!validIds.has(Number(id)) && !isDeferredVocabularyId(id)) || !state.review[id] || !Number.isFinite(Number(state.review[id].dueAt))) delete state.review[id];
        });
        const canonicalReview = {};
        Object.entries(state.review).forEach(([rawId, item]) => {
          const id = canonicalIdById.get(Number(rawId)) || (isDeferredVocabularyId(rawId) ? Number(rawId) : null);
          if (!id || !item || !Number.isFinite(Number(item.dueAt))) return;
          const previous = canonicalReview[id];
          if (!previous || Number(item.dueAt) < Number(previous.dueAt)) {
            canonicalReview[id] = { ...item, repetitions: Math.max(Number(item.repetitions) || 0, Number(previous && previous.repetitions) || 0),
              lapses: Math.max(Number(item.lapses) || 0, Number(previous && previous.lapses) || 0) };
          }
        });
        state.review = canonicalReview;
        const canonicalMistakes = {};
        Object.entries(state.mistakes).forEach(([rawId, item]) => {
          const id = canonicalIdById.get(Number(rawId)) || (isDeferredVocabularyId(rawId) ? Number(rawId) : null);
          if (!id || !item || !Number.isSafeInteger(item.count) || item.count < 1) return;
          const previous = canonicalMistakes[id];
          canonicalMistakes[id] = {
            count: Math.max(item.count, previous ? previous.count : 0),
            correctStreak: Math.max(Number(item.correctStreak) || 0, Number(previous && previous.correctStreak) || 0),
            lastAt: Math.max(Number(item.lastAt) || 0, Number(previous && previous.lastAt) || 0)
          };
        });
        state.mistakes = canonicalMistakes;
        const availableGrammarIds = new Set([
          ...(window.FC_ENGLISH_GRAMMAR_A1 || []).map((unit) => unit.id),
          ...levels.flatMap((level) => (((window.FC_ENGLISH_CONTENT || {})[level] || {}).grammar || []).map((_, index) => level.toLowerCase() + "-" + index))
        ]);
        state.grammarCompleted = Array.isArray(state.grammarCompleted) ? [...new Set(state.grammarCompleted.filter((id) => availableGrammarIds.has(id)))] : [];
        state.grammarAnswered = Number.isSafeInteger(state.grammarAnswered) && state.grammarAnswered >= 0 ? state.grammarAnswered : 0;
        state.grammarCorrect = Number.isSafeInteger(state.grammarCorrect) && state.grammarCorrect >= 0 ? state.grammarCorrect : 0;
        const savedDaily = state.daily && typeof state.daily === "object" && !Array.isArray(state.daily) ? state.daily : {};
        state.daily = {
          date: typeof savedDaily.date === "string" ? savedDaily.date : "",
          step: Number.isInteger(savedDaily.step) ? Math.min(4, Math.max(0, savedDaily.step)) : 0,
          completedDates: normalizeCompletedDates(savedDaily.completedDates),
          totalMinutes: Number.isSafeInteger(savedDaily.totalMinutes) && savedDaily.totalMinutes >= 0 ? savedDaily.totalMinutes : 0,
          sessions: Number.isSafeInteger(savedDaily.sessions) && savedDaily.sessions >= 0 ? savedDaily.sessions : 0
        };
        ensureDailyDate();
        if (state.placement && (!Number.isInteger(state.placement.score) || !levels.includes(state.placement.level))) state.placement = null;
      }
    } catch (_) {
      state = emptyState();
    }
    updateStats();
  };
  const speak = (value, rate = 0.82) => {
    if (!("speechSynthesis" in window)) {
      $("#english-lesson-feedback").textContent = "Озвучивание не поддерживается этим браузером.";
      return;
    }
    speechSynthesis.cancel();
    const utterance = new SpeechSynthesisUtterance(value);
    utterance.lang = "en-US";
    utterance.rate = Math.min(1.05, Math.max(0.55, rate));
    speechSynthesis.speak(utterance);
  };
  const showView = (name) => {
    app.querySelectorAll("[data-english-view]").forEach((view) => {
      view.hidden = view.dataset.englishView !== name;
    });
    app.querySelectorAll("[data-english-tab]").forEach((button) => {
      if (button.dataset.englishTab === name) button.setAttribute("aria-current", "page");
      else button.removeAttribute("aria-current");
    });
    const tabs = app.querySelector(".fc-english-tabs");
    if (tabs) tabs.hidden = name === "hub";
    const hubBack = $("#english-hub-back");
    if (hubBack) hubBack.hidden = name === "hub";
    const hub = $("#english-hub");
    if (hub) hub.hidden = name !== "hub";
    if (name === "stats") updateStats();
  };
  const updateLevel = () => {
    $("#english-current-level").textContent = state.level ? "Уровень " + state.level : "Английский";
    document.getElementById("english-level-badge").textContent = state.level || "Не начат";
  };
  const loadServerProgressSummary = async () => {
    const node = document.getElementById("english-server-progress");
    if (!node) return;
    try {
      const response = await fetch("/api/v2/english/progress/summary", { credentials: "same-origin" });
      if (!response.ok) throw new Error("summary");
      const summary = await response.json();
      const updated = summary.updated_at ? new Date(summary.updated_at).toLocaleString("ru-RU") : "ещё не синхронизирован";
      node.textContent = "На сервере: " + summary.unique_words_learned +
        " уникальных слов · " + summary.completed_lessons + " уроков · уровень " +
        (summary.level || "A1") + " · серия " + Number(summary.current_streak || 0) +
        " дн. · рекорд " + Number(summary.best_streak || 0) + " дн. · дней занятий " +
        Number(summary.study_days_total || 0) + " · за 7 дней: " + Number(summary.study_days_last_7 || 0) + "/7 · к повторению: " +
         Number(summary.review_due_count || 0) + " · слов с ошибками: " +
         Number(summary.review_mistake_count || 0) + " · обновлено: " + updated + ".";
    } catch (_) {
      node.textContent = "Серверная сводка временно недоступна. Локальный прогресс продолжает сохраняться.";
    }
  };

  const updateStats = () => {
    const accuracy = state.answered ? Math.round((state.correct / state.answered) * 100) + "%" : "—";
    $("#english-stat-words").textContent = state.known.length;
    $("#english-stat-accuracy").textContent = accuracy;
    $("#english-stat-lessons").textContent = state.lessons;
    $("#english-stat-level").textContent = state.level || "—";
    $("#english-words-count").textContent = state.known.length + " изучено · " + state.favorites.length + " в избранном";
    const reviewCounts = getReviewCounts();
    $("#english-stat-due").textContent = reviewCounts.due;
    $("#english-stat-mistakes").textContent = reviewCounts.mistakes;
    $("#english-stat-streak").textContent = dailyStreak();
    const registry = window.FamilyEnglishWordRegistry;
    const cumulative = registry ? registry.cumulativeCount((state.level === "A0" ? "a1" : (state.level || "A1").toLowerCase())) : a1UniqueWordCount();
    $("#english-a1-count").textContent = "Словарь A1: " + a1UniqueWordCount() + " из " + A1_WORD_TARGET + " · накопительно до " + (state.level || "A1") + ": " + cumulative + " уникальных единиц";
    const extraPractice = supplementaryPracticeStats();
    const baseNote = state.placement
      ? "Входной тест: " + state.placement.score + " из 24, ориентир " + state.placement.level + ". "
      : "Уровень можно определить тестом или выбрать вручную. ";
    const weeklyNote = "За последние 7 дней: " + weeklyStudyDays() + "/7 дней занятий. ";
    const reviewToday = new Date().toLocaleDateString("sv-SE");
    if (state.reviewStats.todayDate !== reviewToday) {
      state.reviewStats.todayDate = reviewToday;
      state.reviewStats.todayAttempts = 0;
      state.reviewStats.todayCorrect = 0;
    }
    const todayAccuracy = state.reviewStats.todayAttempts
      ? Math.round(state.reviewStats.todayCorrect / state.reviewStats.todayAttempts * 100)
      : null;
    const reviewNote = "Повторено сегодня: " + state.reviewStats.todayAttempts + " · верно: " + state.reviewStats.todayCorrect +
      (todayAccuracy == null ? " · точность появится после ответа. " : " · точность " + todayAccuracy + "%. ");
    $("#english-stat-note").textContent = baseNote + weeklyNote + reviewNote + "Дополнительная практика A2–C2: " + extraPractice.attempts + " попыток, " + extraPractice.correct + " верных. Прогресс хранится отдельно для каждого профиля и синхронизируется с сервером между устройствами.";
    const skillLabels = { reading: "Чтение", listening: "Аудирование", speaking: "Речь", writing: "Письмо" };
    const skillSummary = Object.entries(extraPractice.skills).map(([skill, item]) => {
      const accuracy = skill !== "writing" && item.attempts ? " · " + Math.round(item.correct / item.attempts * 100) + "% верно" : "";
      const unit = skill === "writing" ? "черновиков" : "ответов";
      return skillLabels[skill] + ": " + item.attempts + " " + unit + accuracy;
    }).join(" · ");
    $("#english-stat-skills").textContent = "Навыки: " + skillSummary;
    updateLevel();
    const hubWords = $("#english-hub-words");
    const hubStreak = $("#english-hub-streak");
    const hubMistakes = $("#english-hub-mistakes");
    if (hubWords) hubWords.textContent = state.known.length;
    if (hubStreak) hubStreak.textContent = dailyStreak();
    if (hubMistakes) hubMistakes.textContent = Object.keys(state.mistakes || {}).length;
    renderDailyPlan();
    $("#english-stat-minutes").textContent = state.daily.totalMinutes;
    $("#english-stat-days").textContent = state.daily.completedDates.length;
    const currentGrammar = grammarCatalog();
    const completedGrammar = currentGrammar.filter((unit) => state.grammarCompleted.includes(unit.id)).length;
    $("#english-stat-grammar").textContent = completedGrammar + "/" + currentGrammar.length;
    const grammarHeading = $("#english-grammar-heading");
    if (grammarHeading) grammarHeading.textContent = "Грамматика " + (state.level || "A1");
    const grammarLabel = $("#english-stat-grammar-label");
    if (grammarLabel) grammarLabel.textContent = "Темы грамматики " + (state.level || "A1");
  };
  const normalizeTerm = (value) => String(value || "").trim().toLocaleLowerCase("en").replace(/\s+/g, " ");
  const isDeferredVocabularyId = (id) => {
    const value = Number(id);
    return Number.isSafeInteger(value) && value >= 50000 && value < 70000;
  };
  const buildCanonicalIdMap = () => {
    const firstByTerm = new Map();
    const byId = new Map();
    [...alphabet, ...words].forEach((word) => {
      const term = normalizeTerm(word.en);
      if (!firstByTerm.has(term)) firstByTerm.set(term, word.id);
      byId.set(word.id, firstByTerm.get(term));
    });
    return byId;
  };
  let canonicalIdById = buildCanonicalIdMap();
  const remapVocabularyRecords = (records) => {
    const output = {};
    Object.entries(records || {}).forEach(([rawId, item]) => {
      const numericId = Number(rawId);
      const id = canonicalIdById.get(numericId);
      if (!id || !validIds.has(numericId) || !item) return;
      const previous = output[id];
      if (!previous) { output[id] = { ...item }; return; }
      ["count", "repetitions", "lapses", "correctStreak"].forEach((key) => {
        if (key in item || key in previous) output[id][key] = Math.max(Number(item[key]) || 0, Number(previous[key]) || 0);
      });
      if ("dueAt" in item || "dueAt" in previous) {
        const dates = [Number(item.dueAt), Number(previous.dueAt)].filter(Number.isFinite);
        if (dates.length) output[id].dueAt = Math.min(...dates);
      }
      if ("lastAt" in item || "lastAt" in previous) output[id].lastAt = Math.max(Number(item.lastAt) || 0, Number(previous.lastAt) || 0);
      if (item.lastTranscript && !previous.lastTranscript) output[id].lastTranscript = item.lastTranscript;
    });
    return output;
  };
  const canonicalizeWordIds = (ids) => {
    const seen = new Set();
    return ids.map((id) => canonicalIdById.get(id) || id).filter((id) => {
      if (seen.has(id)) return false;
      seen.add(id);
      return true;
    });
  };
  const uniqueCatalog = (items) => {
    const seen = new Set();
    return items.filter((item) => {
      const key = (item.id >= 100 && item.id < 126 ? "letter:" : "word:") + normalizeTerm(item.en);
      if (seen.has(key)) return false;
      seen.add(key);
      return true;
    });
  };
  const registerVocabularyLevels = () => {
    const registry = window.FamilyEnglishWordRegistry;
    if (!registry) return;
    levels.forEach((level) => {
      const items = uniqueCatalog(words.filter((word) => word.level === level)).map((word) => ({
        word: word.en, translation: word.ru, example: word.example || "",
        exampleRu: word.exampleRu || "", canonicalId: registry.identity(word.en, word.ru)
      }));
      registry.registerLevel(level.toLowerCase(), items);
    });
  };
  registerVocabularyLevels();
  const A1_WORD_TARGET = 700;
  const dailySteps = [
    { title: "Новые слова", duration: 5, description: "Пройди несколько карточек, послушай произношение и прочитай примеры.", view: "learn" },
    { title: "Практика", duration: 7, description: "Найди пары английских слов и их переводов.", view: "games" },
    { title: "Повторение", duration: 5, description: "Открой карточки слов и повтори те, которые уже пора освежить.", view: "words" },
    { title: "Проверка", duration: 3, description: "Проверь себя в 30-секундном спринте.", view: "games" }
  ];
  const localDayKey = (date = new Date()) => {
    return [date.getFullYear(), String(date.getMonth() + 1).padStart(2, "0"), String(date.getDate()).padStart(2, "0")].join("-");
  };
  const weeklyStudyDays = () => {
    const completed = new Set(state.daily.completedDates || []);
    let count = 0;
    for (let offset = 0; offset < 7; offset += 1) {
      const day = new Date();
      day.setDate(day.getDate() - offset);
      if (completed.has(localDayKey(day))) count += 1;
    }
    return count;
  };
  const dailyStreak = () => {
    const completed = new Set(state.daily.completedDates || []);
    const cursor = new Date();
    if (!completed.has(localDayKey(cursor))) cursor.setDate(cursor.getDate() - 1);
    let streak = 0;
    while (completed.has(localDayKey(cursor)) && streak < 365) {
      streak += 1;
      cursor.setDate(cursor.getDate() - 1);
    }
    return streak;
  };
  const ensureDailyDate = () => {
    const today = localDayKey();
    if (state.daily.date !== today) {
      state.daily.date = today;
      state.daily.step = state.daily.completedDates.includes(today) ? 4 : 0;
    }
  };
  const renderDailyPlan = () => {
    const panel = $("#english-daily-plan");
    if (!panel) return;
    panel.hidden = !state.level;
    if (!state.level) return;
    ensureDailyDate();
    const step = dailySteps[state.daily.step] || null;
    $("#english-daily-progress").textContent = step
      ? "Шаг " + (state.daily.step + 1) + " из 4 · 20 минут"
      : "20 из 20 минут · план выполнен";
    $("#english-daily-bar").style.width = (state.daily.step >= 4 ? 100 : state.daily.step * 25) + "%";
    $("#english-daily-title").textContent = step ? step.title + " · " + step.duration + " мин" : "Отличная работа!";
    $("#english-daily-description").textContent = step
      ? step.description
      : "Сегодняшнее занятие завершено. Завтра появится новый план, а прогресс сохранится.";
    $("#english-daily-open").hidden = !step;
    $("#english-daily-complete").hidden = !step;
    $("#english-daily-complete").textContent = state.daily.step === 3 ? "Завершить занятие" : "Готово · следующий блок";
  };
  const a1UniqueWordCount = () => uniqueCatalog(words.filter((word) => word.level === "A1")).length;
  const lessonCatalog = () => {
    if (state.level === "A0" || state.mode === "zero") return alphabet;
    return uniqueCatalog(words.filter((word) => word.level === (state.level || "A1")));
  };
  const wordCatalog = () => {
    const catalog = uniqueCatalog(words.filter((word) => levels.indexOf(word.level) <= levels.indexOf(state.level || "A1")));
    return uniqueCatalog(state.mode === "zero" ? alphabet.concat(catalog) : catalog);
  };
  let reviewFilter = "all", wordRevealed = false;
  const getReviewCounts = () => {
    const catalog = wordCatalog();
    const now = Date.now();
    return {
      due: catalog.filter((word) => state.review[word.id] && Number(state.review[word.id].dueAt) <= now).length,
      mistakes: catalog.filter((word) => state.mistakes[word.id]).length,
      favorites: catalog.filter((word) => state.favorites.includes(word.id)).length
    };
  };
  const supplementaryPracticeStats = () => {
    const skills = {
      reading: { attempts: 0, correct: 0 },
      listening: { attempts: 0, correct: 0 },
      speaking: { attempts: 0, correct: 0 },
      writing: { attempts: 0, correct: 0 }
    };
    if (!loadedUserId) return { attempts: 0, correct: 0, skills };
    let attempts = 0, correct = 0;
    const add = (skill, count, hits) => {
      skills[skill].attempts += Math.max(0, Number(count) || 0);
      skills[skill].correct += Math.max(0, Number(hits) || 0);
    };
    try {
      const a2 = JSON.parse(localStorage.getItem("fc-v2-english-practice-v1:" + loadedUserId) || "null");
      if (a2) {
        attempts += Number(a2.completed) || 0;
        correct += Number(a2.correct) || 0;
        const byMode = a2.byMode || {};
        ["reading", "listening", "writing"].forEach((skill) => {
          add(skill, byMode[skill] && byMode[skill].attempts, byMode[skill] && byMode[skill].correct);
        });
        add("speaking", byMode.dialogue && byMode.dialogue.attempts, byMode.dialogue && byMode.dialogue.correct);
      }
    } catch (_) {}
    try {
      const advanced = JSON.parse(localStorage.getItem("fc-v2-english-practice-skills:" + loadedUserId) || "{}") || {};
      Object.entries(advanced).forEach(([key, value]) => {
        const match = key.match(/^(?:B1|B2|C1|C2):(reading|listening|speaking|writing):(attempts|correct)$/);
        if (!match) return;
        const skill = match[1], kind = match[2], amount = Math.max(0, Number(value) || 0);
        skills[skill][kind] += amount;
        if (kind === "attempts") attempts += amount;
        else correct += amount;
      });
    } catch (_) {}
    return { attempts, correct, skills };
  };
  const setLevel = (level, mode = "level") => {
    state.level = levels.includes(level) ? level : "A1";
    state.mode = mode;
    state.lessonCursor = 0;
    ensureDailyDate();
    persist();
    $("#english-onboarding").hidden = true;
    $("#english-daily-plan").hidden = false;
    $("#english-placement").hidden = true;
    $("#english-placement-result").hidden = true;
    $("#english-lesson").hidden = false;
    renderLesson();
    renderGrammar();
  };
  const renderLesson = () => {
    const catalog = lessonCatalog();
    const offset = Math.min(state.lessonCursor, catalog.length);
    currentLessonWords = catalog.slice(offset, offset + 5);
    lessonExerciseAnswers = {};
    const lessonNumber = Math.floor(offset / 5) + 1;
    const completed = Number(state.lessons || 0);
    $("#english-lesson-level").textContent = (state.level || "A1") + " · Урок " + lessonNumber;
    $("#english-lesson-progress").textContent = completed + " завершено · " + Math.min(5, currentLessonWords.length) + " слов в уроке";
    $("#english-lesson-bar").style.width = (catalog.length ? Math.min(100, offset / catalog.length * 100) : 100) + "%";
    const ruleCatalog = grammarCatalog();
    const rule = ruleCatalog.length ? ruleCatalog[(lessonNumber - 1) % ruleCatalog.length] : null;
    $("#english-lesson-rule-title").textContent = rule ? rule.title : "Порядок слов в английском предложении";
    $("#english-lesson-rule-text").textContent = rule ? rule.explanation : "В обычном утвердительном предложении сначала ставим подлежащее, затем сказуемое, затем дополнение.";
    $("#english-lesson-rule-formula").textContent = rule ? rule.formula : "Subject + Verb + Object";
    $("#english-lesson-rule-example").textContent = rule ? rule.example : "I read a book — Я читаю книгу.";
    const wordsArea = $("#english-lesson-words");
    wordsArea.replaceChildren();
    currentLessonWords.forEach((word, index) => {
      const row = document.createElement("article");
      row.className = "fc-english-lesson-word";
      row.dataset.wordId = String(word.id);
      const copy = document.createElement("div");
      const term = document.createElement("strong");
      term.textContent = (index + 1) + ". " + word.en;
      const translation = document.createElement("span");
      translation.textContent = word.ru + (word.pronunciation ? " · " + word.pronunciation : "");
      const example = document.createElement("small");
      example.textContent = word.example || "";
      copy.append(term, translation, example);
      const speakButton = document.createElement("button");
      speakButton.type = "button";
      speakButton.className = "fc-small-button";
      speakButton.textContent = "Аудио";
      speakButton.dataset.lessonSpeak = String(word.id);
      const slowButton = document.createElement("button");
      slowButton.type = "button";
      slowButton.className = "fc-small-button";
      slowButton.textContent = "Медленно";
      slowButton.dataset.lessonSpeakSlow = String(word.id);
      row.append(copy, speakButton, slowButton);
      wordsArea.append(row);
    });
    const exercises = $("#english-lesson-exercises");
    exercises.replaceChildren();
    currentLessonWords.forEach((word, index) => {
      const exercise = document.createElement("section");
      exercise.className = "fc-english-lesson-exercise";
      const prompt = document.createElement("strong");
      prompt.textContent = (index + 1) + ". Выбери перевод слова «" + word.en + "»";
      const choices = uniqueCatalog([word, ...catalog.filter((item) => item.id !== word.id).slice((index * 3) % Math.max(1, catalog.length - 1), (index * 3) % Math.max(1, catalog.length - 1) + 8)]).slice(0, 3);
      while (choices.length < 3 && catalog.length > choices.length) {
        const candidate = catalog.find((item) => !choices.some((choice) => choice.id === item.id));
        if (!candidate) break;
        choices.push(candidate);
      }
      const shuffled = choices.sort((a, b) => ((a.id * 17 + index) % 31) - ((b.id * 17 + index) % 31));
      const answerArea = document.createElement("div");
      answerArea.className = "fc-english-answer-list";
      shuffled.forEach((choice) => {
        const button = document.createElement("button");
        button.type = "button";
        button.className = "fc-small-button";
        button.textContent = choice.ru;
        button.dataset.lessonExercise = String(index);
        button.dataset.lessonAnswer = String(choice.id);
        answerArea.append(button);
      });
      const result = document.createElement("small");
      result.dataset.lessonResult = String(index);
      exercise.append(prompt, answerArea, result);
      exercises.append(exercise);
    });
    $("#english-lesson-feedback").textContent = currentLessonWords.length ? "Ответь на все пять вопросов, затем заверши урок." : "Этот уровень завершён. Можно перейти на следующий уровень или повторить материал.";
    $("#english-lesson-complete").hidden = !currentLessonWords.length;
    $("#english-lesson-complete").disabled = true;
    if (!currentLessonWords.length && state.level && !state.completedLevels.includes(state.level)) {
      state.completedLevels.push(state.level);
      persist();
    }
  };
  const scheduleReview = (wordId, quality) => {
    const previous = state.review[wordId] || { intervalDays: 0, repetitions: 0, lapses: 0, correctStreak: 0 };
    const now = Date.now();
    const reviewToday = new Date(now).toLocaleDateString("sv-SE");
    if (state.reviewStats.todayDate !== reviewToday) {
      state.reviewStats.todayDate = reviewToday;
      state.reviewStats.todayAttempts = 0;
      state.reviewStats.todayCorrect = 0;
    }
    state.reviewStats.todayAttempts += 1;
    let intervalDays = Number(previous.intervalDays) || 0;
    let repetitions = Number(previous.repetitions) || 0;
    let lapses = Number(previous.lapses) || 0;
    let correctStreak = Number(previous.correctStreak) || 0;
    let intervalMs;
    if (quality === "again") {
      intervalMs = 60 * 1000;
      intervalDays = 0;
      repetitions = 0;
      lapses += 1;
      correctStreak = 0;
      const mistake = state.mistakes[wordId] || { count: 0, correctStreak: 0 };
      state.mistakes[wordId] = { count: mistake.count + 1, correctStreak: 0, lastAt: now };
      state.reviewStats.lapses += 1;
    } else {
      const multiplier = quality === "easy" ? 2.5 : quality === "hard" ? 1.2 : 2;
      const firstInterval = quality === "easy" ? 4 : 1;
      intervalDays = repetitions === 0 ? firstInterval : Math.min(180, Math.max(firstInterval, intervalDays * multiplier));
      repetitions += 1;
      correctStreak += 1;
      intervalMs = intervalDays * 24 * 60 * 60 * 1000;
      state.reviewStats.correct += 1;
      state.reviewStats.todayCorrect += 1;
      if (!state.known.includes(wordId)) state.known.push(wordId);
      if (state.mistakes[wordId]) {
        state.mistakes[wordId].correctStreak = (state.mistakes[wordId].correctStreak || 0) + 1;
        if (state.mistakes[wordId].correctStreak >= 2) delete state.mistakes[wordId];
      }
    }
    state.review[wordId] = { dueAt: now + intervalMs, intervalDays, repetitions, lapses, correctStreak, quality, lastReviewedAt: now };
  };
  const renderWord = () => {
    const catalog = wordCatalog();
    if (!catalog.length) return;
    const now = Date.now();
    const due = catalog.filter((word) => state.review[word.id] && Number(state.review[word.id].dueAt) <= now)
      .sort((a, b) => Number(state.review[a.id].dueAt) - Number(state.review[b.id].dueAt));
    const mistakes = catalog.filter((word) => state.mistakes[word.id])
      .sort((a, b) => Number(state.mistakes[b.id].lastAt || 0) - Number(state.mistakes[a.id].lastAt || 0));
    const favorites = catalog.filter((word) => state.favorites.includes(word.id));
    const queue = reviewFilter === "due" ? due : reviewFilter === "mistakes" ? mistakes : reviewFilter === "favorites" ? favorites : (due.length ? due : catalog);
    const word = queue.length ? queue[wordIndex % queue.length] : null;
    wordRevealed = false;
    $("#english-word-translation").hidden = true;
    $("#english-word-rating").hidden = true;
    $("#english-word-reveal").hidden = !word;
    if (!word) {
      currentWordId = null;
      $("#english-word-term").textContent = reviewFilter === "due" ? "Повторение завершено" : reviewFilter === "mistakes" ? "Ошибок пока нет" : "Нет карточек";
      $("#english-word-translation").textContent = "";
      $("#english-word-pronunciation").textContent = "";
      $("#english-word-queue-status").textContent = "Выбери другой список или продолжи обучение.";
      $("#english-word-feedback").textContent = "";
      return;
    }
    currentWordId = word.id;
    $("#english-word-term").textContent = word.en;
    $("#english-word-translation").textContent = word.ru;
    $("#english-word-pronunciation").textContent = word.pronunciation || "";
    $("#english-word-favorite").textContent = state.favorites.includes(word.id) ? "★ В избранном" : "☆ В избранное";
    $("#english-word-queue-status").textContent = "К повторению: " + due.length + " · В работе над ошибками: " + mistakes.length + " · В избранном: " + favorites.length;
    const interval = state.review[word.id];
    $("#english-word-feedback").textContent = interval && interval.dueAt > now
      ? "Следующее повторение: " + new Date(interval.dueAt).toLocaleString()
      : state.mistakes[word.id] ? "Это слово было сложным. Повтори его внимательно." : "Сначала вспомни перевод, затем открой ответ.";
    app.querySelectorAll("[data-english-review-filter]").forEach((button) => {
      button.setAttribute("aria-pressed", String(button.dataset.englishReviewFilter === reviewFilter));
    });
  };
  const rateCurrentWord = (quality) => {
    if (currentWordId === null || !wordRevealed) return;
    state.reviewStats.attempts += 1;
    scheduleReview(currentWordId, quality);
    persist();
    const dueRemain = getReviewCounts().due;
    wordIndex = reviewFilter === "all" && dueRemain === 0 ? wordIndex + 1 : 0;
    renderWord();
  };
  const stopSprint = () => {
    if (sprintTimer) window.clearInterval(sprintTimer);
    sprintTimer = null;
  };
  const setGameMode = (mode) => {
    stopSprint();
    activeGameMode = mode;
    app.querySelectorAll("[data-english-game]").forEach((button) => {
      button.setAttribute("aria-pressed", String(button.dataset.englishGame === mode));
    });
    renderGame();
  };
  const renderPairsGame = () => {
    const catalog = wordCatalog().slice(0, 40);
    if (catalog.length < 4) return;
    const picked = catalog.slice((gameIndex * 4) % Math.max(1, catalog.length - 3), (gameIndex * 4) % Math.max(1, catalog.length - 3) + 4);
    pairCards = picked.flatMap((word) => [{ id: word.id, side: "en", value: word.en }, { id: word.id, side: "ru", value: word.ru }])
      .sort((a, b) => ((a.id * 13 + (a.side === "ru" ? 7 : 3)) % 37) - ((b.id * 13 + (b.side === "ru" ? 7 : 3)) % 37));
    pairOpen = []; pairMatched = new Set();
    const stage = $("#english-game-stage");
    stage.replaceChildren();
    const intro = document.createElement("p"); intro.textContent = "Открой две карточки и найди английское слово и его перевод. Поле 4 × 2.";
    const grid = document.createElement("div"); grid.className = "fc-english-pairs-grid"; grid.id = "english-pairs-grid";
    pairCards.forEach((card, index) => {
      const button = document.createElement("button");
      button.type = "button"; button.className = "fc-english-pair-card"; button.textContent = "？";
      button.dataset.pairIndex = String(index); grid.append(button);
    });
    const next = document.createElement("button"); next.type = "button"; next.className = "fc-small-button"; next.textContent = "Новая раскладка"; next.dataset.gameAction = "pairs-next";
    stage.append(intro, grid, next);
    $("#english-game-feedback").textContent = "Найдено пар: 0 из 4.";
  };
  const renderBuilderGame = () => {
    const catalog = wordCatalog();
    const word = catalog[(gameIndex * 5 + 2) % Math.max(1, catalog.length)];
    currentBuilderWord = word || null;
    let sentence = String(word && word.example || "I like learning English.");
    sentence = sentence.replace(/[.!?]+$/, "");
    builderSentence = sentence.split(/\s+/);
    builderSelection = [];
    const tokens = builderSentence.map((value, index) => ({ value, index })).sort((a, b) => ((a.index * 19 + 7) % 29) - ((b.index * 19 + 7) % 29));
    const stage = $("#english-game-stage"); stage.replaceChildren();
    const prompt = document.createElement("p"); prompt.textContent = "Собери предложение в правильном порядке:";
    const target = document.createElement("div"); target.className = "fc-english-builder-target"; target.id = "english-builder-target"; target.textContent = "Нажимай на слова ниже";
    const bank = document.createElement("div"); bank.className = "fc-english-answer-list";
    tokens.forEach((token) => {
      const button = document.createElement("button"); button.type = "button"; button.className = "fc-small-button";
      button.textContent = token.value; button.dataset.builderIndex = String(token.index); bank.append(button);
    });
    const check = document.createElement("button"); check.type = "button"; check.className = "fc-primary-button"; check.textContent = "Проверить"; check.dataset.gameAction = "builder-check";
    const reset = document.createElement("button"); reset.type = "button"; reset.className = "fc-small-button"; reset.textContent = "Заново"; reset.dataset.gameAction = "builder-reset";
    stage.append(prompt, target, bank, check, reset);
    $("#english-game-feedback").textContent = "Слова перемешаны. Составь фразу.";
  };
  const renderSprintGame = () => {
    const stage = $("#english-game-stage"); stage.replaceChildren();
    const title = document.createElement("h3"); title.textContent = "Спринт на 30 секунд";
    const timer = document.createElement("strong"); timer.id = "english-sprint-timer"; timer.textContent = String(sprintRemaining) + " сек.";
    const score = document.createElement("p"); score.id = "english-sprint-score"; score.textContent = "Верных ответов: " + sprintScore;
    const start = document.createElement("button"); start.type = "button"; start.className = "fc-primary-button"; start.textContent = sprintTimer ? "Спринт идёт" : "Начать спринт"; start.disabled = !!sprintTimer; start.dataset.gameAction = "sprint-start";
    const prompt = document.createElement("div"); prompt.id = "english-sprint-prompt"; prompt.className = "fc-english-word-card"; prompt.textContent = "Нажми «Начать спринт».";
    const answers = document.createElement("div"); answers.id = "english-sprint-answers"; answers.className = "fc-english-answer-list";
    stage.append(title, timer, score, start, prompt, answers);
    $("#english-game-feedback").textContent = "За 30 секунд ответь на как можно больше вопросов.";
  };
  const renderSprintQuestion = () => {
    const catalog = wordCatalog();
    if (!catalog.length) return;
    const word = catalog[Math.floor(Math.random() * catalog.length)];
    currentSprintWord = word;
    const prompt = $("#english-sprint-prompt"); prompt.textContent = word.en;
    const choices = [word, ...catalog.filter((item) => item.id !== word.id).sort(() => Math.random() - 0.5).slice(0, 3)].sort(() => Math.random() - 0.5);
    const area = $("#english-sprint-answers"); area.replaceChildren();
    choices.forEach((choice) => {
      const button = document.createElement("button"); button.type = "button"; button.className = "fc-small-button";
      button.textContent = choice.ru; button.dataset.sprintCorrect = String(choice.id === word.id); area.append(button);
    });
  };
  const startSprint = () => {
    stopSprint(); sprintRemaining = 30; sprintScore = 0;
    $("#english-sprint-timer").textContent = "30 сек.";
    $("#english-sprint-score").textContent = "Верных ответов: 0";
    $("#english-game-stage").querySelector('[data-game-action="sprint-start"]').disabled = true;
    renderSprintQuestion();
    const deadline = Date.now() + 30000;
    sprintTimer = window.setInterval(() => {
      sprintRemaining = Math.max(0, Math.ceil((deadline - Date.now()) / 1000));
      const timer = $("#english-sprint-timer"); if (timer) timer.textContent = sprintRemaining + " сек.";
      if (sprintRemaining <= 0) {
        stopSprint();
        $("#english-game-stage").querySelectorAll("#english-sprint-answers button").forEach((button) => { button.disabled = true; });
        const start = $("#english-game-stage").querySelector('[data-game-action="sprint-start"]'); if (start) { start.disabled = false; start.textContent = "Повторить спринт"; }
        $("#english-game-feedback").textContent = "Время! Верных ответов: " + sprintScore + ".";
      }
    }, 200);
  };
  const renderGame = () => {
    if (activeGameMode === "pairs") renderPairsGame();
    else if (activeGameMode === "builder") renderBuilderGame();
    else renderSprintGame();
  };
  const grammarCatalog = () => {
    if (!state.level || state.level === "A1") return Array.isArray(window.FC_ENGLISH_GRAMMAR_A1) ? window.FC_ENGLISH_GRAMMAR_A1 : [];
    const imported = ((window.FC_ENGLISH_CONTENT || {})[state.level] || {}).grammar || [];
    return imported.map((unit, index) => {
      const question = Array.isArray(unit.qs) ? unit.qs[0] : null;
      const options = question && Array.isArray(question[1]) ? question[1] : [];
      const correct = question ? options.indexOf(question[2]) : -1;
      const examples = Array.isArray(unit.examples) ? unit.examples : [];
      return {
        id: state.level.toLowerCase() + "-" + index,
        title: unit.title || "Грамматика",
        explanation: unit.theory || "",
        formula: unit.goal || "",
        example: examples.map((item) => item[0] + (item[1] ? " — " + item[1] : "")).join(" · "),
        question: question ? question[0] : "Повтори правило и примеры.",
        options, answer: correct >= 0 ? correct : 0,
        why: question ? question[3] || "" : ""
      };
    });
  };
  const renderGrammar = () => {
    const catalog = grammarCatalog();
    if (!catalog.length) return;
    grammarIndex = Math.min(grammarIndex, catalog.length - 1);
    const unit = catalog[grammarIndex];
    const select = $("#english-grammar-topic");
    select.replaceChildren();
    catalog.forEach((item, index) => {
      const option = document.createElement("option");
      option.value = String(index);
      option.textContent = (index + 1) + ". " + item.title;
      select.append(option);
    });
    select.value = String(grammarIndex);
    $("#english-grammar-title").textContent = unit.title;
    $("#english-grammar-explanation").textContent = unit.explanation;
    $("#english-grammar-formula").textContent = unit.formula;
    $("#english-grammar-example").textContent = unit.example;
    $("#english-grammar-progress").textContent = catalog.filter((item) => state.grammarCompleted.includes(item.id)).length + " из " + catalog.length + " тем изучено";
    $("#english-grammar-question").textContent = unit.question;
    $("#english-grammar-feedback").textContent = "";
    $("#english-grammar-next").textContent = grammarIndex === catalog.length - 1 ? "К первой теме" : "Следующая тема";
    grammarAnsweredCurrent = false;
    const answers = $("#english-grammar-answers");
    answers.replaceChildren();
    unit.options.forEach((answer, index) => {
      const button = document.createElement("button");
      button.type = "button";
      button.className = "fc-english-answer";
      button.textContent = answer;
      button.addEventListener("click", () => {
        if (grammarAnsweredCurrent) return;
        grammarAnsweredCurrent = true;
        answers.querySelectorAll("button").forEach((item) => { item.disabled = true; });
        state.grammarAnswered += 1;
        if (index === unit.answer) {
          state.grammarCorrect += 1;
          if (!state.grammarCompleted.includes(unit.id)) state.grammarCompleted.push(unit.id);
          button.dataset.correct = "true";
          $("#english-grammar-feedback").textContent = "Верно! " + unit.why;
        } else {
          answers.children[unit.answer].dataset.correct = "true";
          $("#english-grammar-feedback").textContent = "Пока ошибка. " + unit.why;
        }
        persist();
    $("#english-grammar-progress").textContent = catalog.filter((item) => state.grammarCompleted.includes(item.id)).length + " из " + catalog.length + " тем изучено";
      });
      answers.append(button);
    });
  };
  const finishPlacement = () => {
    let level = "A1";
    for (const candidate of placementLevels) {
      if ((placementCorrectByLevel[candidate] || 0) >= 2) level = candidate;
      else break;
    }
    state.placement = { score: placementScore, level };
    state.level = level;
    state.mode = "placement";
    state.lessonCursor = 0;
    state.completedLevels = Array.isArray(state.completedLevels) ? state.completedLevels : [];
    state.completedLessons = Array.isArray(state.completedLessons) ? state.completedLessons : [];
    const levelIndex = levels.indexOf(level);
    levels.slice(0, levelIndex).forEach((previousLevel) => {
      if (!state.completedLevels.includes(previousLevel)) state.completedLevels.push(previousLevel);
      state.completedLessons.push(previousLevel + ":placement-complete");
      const priorWords = previousLevel === "A0" ? alphabet : words.filter((word) => word.level === previousLevel);
      priorWords.forEach((word) => {
        if (!state.known.includes(word.id)) state.known.push(word.id);
      });
    });
    state.known = canonicalizeWordIds(state.known);
    persist();
    $("#english-placement").hidden = true;
    $("#english-placement-result").hidden = false;
    $("#english-result-title").textContent = "Предварительный уровень " + level;
    $("#english-result-description").textContent = "Результат " + placementScore + " из " + placementQuestions.length + ". Тест охватывает лексику и грамматику A1–B2. Начните с определённого уровня — его можно изменить позже.";
  };
  const renderQuestion = () => {
    const question = placementQuestions[placementIndex];
    selectedAnswer = null;
    $("#english-test-progress").textContent = "Вопрос " + (placementIndex + 1) + " из " + placementQuestions.length + " · " + question[0];
    $("#english-test-bar").style.width = (placementIndex / placementQuestions.length * 100) + "%";
    $("#english-question").textContent = question[1];
    $("#english-test-feedback").textContent = "";
    $("#english-test-next").hidden = true;
    const area = $("#english-answers");
    area.replaceChildren();
    question[2].forEach((answer, index) => {
      const button = document.createElement("button");
      button.type = "button";
      button.className = "fc-english-answer";
      button.textContent = answer;
      button.addEventListener("click", () => {
        if (selectedAnswer !== null) return;
        selectedAnswer = index;
        area.querySelectorAll("button").forEach((item) => { item.disabled = true; });
        state.answered += 1;
        if (index === question[3]) {
          placementScore += 1;
          state.correct += 1;
          placementCorrectByLevel[question[0]] = (placementCorrectByLevel[question[0]] || 0) + 1;
        }
        persist();
        $("#english-test-feedback").textContent = index === question[3] ? "Верно." : "Правильный ответ: " + question[2][question[3]] + ".";
        $("#english-test-next").hidden = false;
      });
      area.append(button);
    });
  };

  const openEnglishWorkspace = async () => {
    const openButton = document.getElementById("english-open");
    if (openButton.disabled) return;
    openButton.disabled = true;
    // Open the workspace immediately; profile loading must not make the tile appear dead.
    app.hidden = false;
    document.getElementById("english-card").hidden = true;
    showView(state.level ? "hub" : "learn");
    $("#english-onboarding").hidden = !!state.level;
    $("#english-daily-plan").hidden = !state.level;
    $("#english-lesson").hidden = !state.level;
    $("#english-placement").hidden = true;
    $("#english-placement-result").hidden = true;
    $("#english-sync-status").textContent = "Загружаем ваш прогресс…";
    try {
      await loadProgressForCurrentUser();
      await loadServerProgressSummary();
      if (state.level === "C1" || state.level === "C2") {
        await window.FCV2EnglishEnsureDeferred?.();
        window.FCV2EnglishRefreshVocabulary?.();
      }
      renderReadingDictionary();
      showView(state.level ? "hub" : "learn");
      $("#english-onboarding").hidden = !!state.level;
      $("#english-daily-plan").hidden = !state.level;
      $("#english-lesson").hidden = !state.level;
      updateStats();
      if (state.level) { renderLesson(); renderGrammar(); }
    } catch (error) {
      $("#english-sync-status").textContent = error.message || "Не удалось загрузить профиль. Проверьте вход и повторите попытку.";
    } finally {
      openButton.disabled = false;
    }
  };
  window.FCV2EnglishOpenWorkspace = openEnglishWorkspace;
  document.getElementById("english-open").addEventListener("click", openEnglishWorkspace);
  $("#english-close").addEventListener("click", () => {
    app.hidden = true;
    document.getElementById("english-card").hidden = false;
    stopSprint();
    if ("speechSynthesis" in window) speechSynthesis.cancel();
  });
  document.querySelectorAll("[data-section-target]").forEach((button) => {
    button.addEventListener("click", () => {
      if (button.dataset.sectionTarget !== "development") {
        app.hidden = true;
        // The section navigator owns tile visibility; never unhide English after it hides Today cards.
        stopSprint();
      }
    });
  });
  $("#english-hub-back").addEventListener("click", () => { showView("hub"); updateStats(); });
  app.querySelectorAll("[data-english-hub-target]").forEach((button) => {
    button.addEventListener("click", () => {
      const target = button.dataset.englishHubTarget;
      if (target === "mistakes") {
        reviewFilter = "mistakes";
        app.querySelectorAll("[data-english-review-filter]").forEach((filter) => {
          const active = filter.dataset.englishReviewFilter === "mistakes";
          filter.setAttribute("aria-pressed", String(active));
        });
        showView("words");
        renderWord();
      } else {
        showView(target);
        if (target === "words") renderWord();
        if (target === "games") renderGame();
        if (target === "learn" && state.level) { renderLesson(); renderGrammar(); }
        if (target === "stats") updateStats();
      }
    });
  });
  app.querySelectorAll("[data-read-word]").forEach((button) => {
    button.addEventListener("click", () => {
      $("#english-reading-term").textContent = button.dataset.readWord;
      $("#english-reading-translation").textContent = button.dataset.readTranslation;
      $("#english-reading-word-card").hidden = false;
      $("#english-reading-save").textContent = state.readingDictionary.some((item) => item.en.toLowerCase() === button.dataset.readWord.toLowerCase()) ? "Уже в словаре" : "Добавить в мой словарь";
    });
  });
  $("#english-reading-speak").addEventListener("click", () => speak($("#english-reading-term").textContent, 0.82));
  const renderReadingDictionary = () => {
    const area = $("#english-reading-dictionary-list");
    area.replaceChildren();
    if (!state.readingDictionary.length) {
      const empty = document.createElement("p"); empty.className = "fc-form-hint"; empty.textContent = "Здесь появятся сохранённые слова."; area.append(empty); return;
    }
    state.readingDictionary.forEach((item) => {
      const row = document.createElement("div"); row.className = "fc-english-dictionary-row";
      const label = document.createElement("span"); label.textContent = item.en + " — " + item.ru;
      const speakButton = document.createElement("button"); speakButton.type = "button"; speakButton.className = "fc-small-button"; speakButton.textContent = "Аудио";
      speakButton.addEventListener("click", () => speak(item.en, 0.82));
      row.append(label, speakButton); area.append(row);
    });
  };
  $("#english-reading-save").addEventListener("click", () => {
    const en = $("#english-reading-term").textContent.trim();
    const ru = $("#english-reading-translation").textContent.trim();
    if (!en || !ru) return;
    if (!state.readingDictionary.some((item) => item.en.toLowerCase() === en.toLowerCase())) {
      state.readingDictionary.push({ en, ru, savedAt: new Date().toISOString() });
      persist();
    }
    $("#english-reading-save").textContent = "Сохранено";
    renderReadingDictionary();
  });
  renderReadingDictionary();
  $("#english-grammar-topic").addEventListener("change", () => { grammarIndex = Number($("#english-grammar-topic").value) || 0; renderGrammar(); });
  $("#english-grammar-next").addEventListener("click", () => { grammarIndex = (grammarIndex + 1) % grammarCatalog().length; renderGrammar(); });
  app.querySelectorAll("[data-english-tab]").forEach((button) => {
    button.addEventListener("click", () => {
      showView(button.dataset.englishTab);
      if (button.dataset.englishTab === "words") renderWord();
      if (button.dataset.englishTab === "games") renderGame();
      if (button.dataset.englishTab === "learn" && state.level) renderGrammar();
      updateStats();
    });
  });
  $("#english-daily-open").addEventListener("click", () => {
    ensureDailyDate();
    const step = dailySteps[state.daily.step];
    if (!step) return;
    showView(step.view);
    if (step.view === "learn") {
      $("#english-onboarding").hidden = true;
      $("#english-lesson").hidden = false;
      renderLesson();
    } else if (step.view === "games") {
      setGameMode(state.daily.step === 3 ? "sprint" : "pairs");
    } else if (step.view === "words") {
      renderWord();
    }
  });
  $("#english-daily-complete").addEventListener("click", () => {
    ensureDailyDate();
    if (state.daily.step >= 4) return;
    state.daily.step += 1;
    if (state.daily.step === 4 && !state.daily.completedDates.includes(state.daily.date)) {
      state.daily.completedDates = normalizeCompletedDates([...state.daily.completedDates, state.daily.date]);
      state.daily.totalMinutes += 20;
      state.daily.sessions += 1;
    }
    persist();
    if (state.daily.step >= 4) showView("learn");
  });
  $("#english-start-zero").addEventListener("click", () => setLevel("A0", "zero"));
  $("#english-start-test").addEventListener("click", () => {
    placementIndex = 0;
    placementScore = 0;
    placementCorrectByLevel = {};
    $("#english-onboarding").hidden = true;
    $("#english-placement").hidden = false;
    renderQuestion();
  });
  $("#english-test-cancel").addEventListener("click", () => {
    $("#english-placement").hidden = true;
    $("#english-onboarding").hidden = false;
  });
  $("#english-test-next").addEventListener("click", () => {
    placementIndex += 1;
    if (placementIndex >= placementQuestions.length) finishPlacement();
    else renderQuestion();
  });
  $("#english-result-start").addEventListener("click", () => setLevel(state.level || "A1", "placement"));
  $("#english-set-level").addEventListener("click", () => setLevel($("#english-manual-level").value));
  $("#english-change-level").addEventListener("click", () => {
    state.level = null;
    state.mode = "level";
    $("#english-daily-plan").hidden = true;
    persist();
    showView("learn");
    $("#english-lesson").hidden = true;
    $("#english-onboarding").hidden = false;
  });
  $("#english-lesson-words").addEventListener("click", (event) => {
    const button = event.target.closest("[data-lesson-speak], [data-lesson-speak-slow]");
    if (!button) return;
    const wordId = button.dataset.lessonSpeak || button.dataset.lessonSpeakSlow;
    const word = currentLessonWords.find((item) => String(item.id) === wordId);
    if (word) speak(word.en, button.dataset.lessonSpeakSlow ? 0.62 : 0.82);
  });
  $("#english-lesson-exercises").addEventListener("click", (event) => {
    const button = event.target.closest("[data-lesson-exercise]");
    if (!button || button.disabled) return;
    const index = Number(button.dataset.lessonExercise);
    const word = currentLessonWords[index];
    if (!word) return;
    const correct = Number(button.dataset.lessonAnswer) === Number(word.id);
    lessonExerciseAnswers[index] = correct;
    const group = button.closest(".fc-english-lesson-exercise");
    group.querySelectorAll("button").forEach((item) => { item.disabled = true; });
    const result = group.querySelector("[data-lesson-result]");
    if (result) result.textContent = correct ? "Верно!" : "Правильный ответ: " + word.ru + ".";
    const answered = Object.keys(lessonExerciseAnswers).length;
    $("#english-lesson-feedback").textContent = "Выполнено упражнений: " + answered + " из " + currentLessonWords.length + ".";
    $("#english-lesson-complete").disabled = answered < currentLessonWords.length;
  });
  $("#english-lesson-complete").addEventListener("click", () => {
    if (Object.keys(lessonExerciseAnswers).length < currentLessonWords.length || !currentLessonWords.length) return;
    currentLessonWords.forEach((word, index) => {
      if (!state.known.includes(word.id)) state.known.push(word.id);
      scheduleReview(word.id, lessonExerciseAnswers[index] ? "good" : "again");
    });
    const lessonKey = state.level + ":" + Math.floor(state.lessonCursor / 5);
    if (!state.completedLessons.includes(lessonKey)) state.completedLessons.push(lessonKey);
    state.lessons += 1;
    state.lessonCursor += currentLessonWords.length;
    const catalog = lessonCatalog();
    if (state.lessonCursor >= catalog.length && !state.completedLevels.includes(state.level)) state.completedLevels.push(state.level);
    state.known = canonicalizeWordIds(state.known);
    persist();
    renderLesson();
    $("#english-lesson-feedback").textContent = "Урок сохранён. Правильных ответов: " + Object.values(lessonExerciseAnswers).filter(Boolean).length + " из 5.";
  });
  app.querySelectorAll("[data-english-review-filter]").forEach((button) => {
    button.addEventListener("click", () => {
      reviewFilter = button.dataset.englishReviewFilter;
      wordIndex = 0;
      renderWord();
    });
  });
  $("#english-words-next").addEventListener("click", () => { wordIndex += 1; renderWord(); });
  $("#english-word-reveal").addEventListener("click", () => {
    if (currentWordId === null) return;
    wordRevealed = true;
    $("#english-word-translation").hidden = false;
    $("#english-word-rating").hidden = false;
    $("#english-word-reveal").hidden = true;
  });
  $("#english-word-again").addEventListener("click", () => rateCurrentWord("again"));
  $("#english-word-hard").addEventListener("click", () => rateCurrentWord("hard"));
  $("#english-word-known").addEventListener("click", () => rateCurrentWord("good"));
  $("#english-word-easy").addEventListener("click", () => rateCurrentWord("easy"));
  $("#english-word-speak").addEventListener("click", () => {
    const word = wordCatalog().find((item) => item.id === currentWordId);
    if (word) speak(word.en, 0.82);
  });
  $("#english-word-speak-slow").addEventListener("click", () => {
    const word = wordCatalog().find((item) => item.id === currentWordId);
    if (word) speak(word.en, 0.62);
  });
  $("#english-word-favorite").addEventListener("click", () => {
    if (currentWordId === null) return;
    state.favorites = state.favorites.includes(currentWordId)
      ? state.favorites.filter((id) => id !== currentWordId)
      : [...state.favorites, currentWordId];
    persist();
    renderWord();
  });
  app.querySelectorAll("[data-english-game]").forEach((button) => {
    button.addEventListener("click", () => setGameMode(button.dataset.englishGame));
  });
  $("#english-game-stage").addEventListener("click", (event) => {
    const pair = event.target.closest("[data-pair-index]");
    if (pair && activeGameMode === "pairs") {
      const index = Number(pair.dataset.pairIndex);
      if (pairMatched.has(index) || pairOpen.includes(index) || pairOpen.length >= 2) return;
      pairOpen.push(index);
      pair.textContent = pairCards[index].value;
      if (pairOpen.length === 2) {
        const [left, right] = pairOpen;
        if (pairCards[left].id === pairCards[right].id && pairCards[left].side !== pairCards[right].side) {
          pairMatched.add(left); pairMatched.add(right);
          pairOpen = [];
          pairOpen.length = 0;
          pairMatched.forEach((matched) => { const node = $("#english-pairs-grid").querySelector('[data-pair-index="' + matched + '"]'); if (node) { node.disabled = true; node.classList.add("is-matched"); } });
          const pairs = pairMatched.size / 2;
          const matchedWord = wordCatalog().find((item) => item.id === pairCards[left].id);
          if (matchedWord) scheduleReview(matchedWord.id, "good");
          state.correct += 1; state.answered += 1; persist();
          $("#english-game-feedback").textContent = "Найдено пар: " + pairs + " из 4.";
          if (pairs === 4) $("#english-game-feedback").textContent = "Отлично! Все четыре пары найдены.";
        } else {
          const wrong = [...pairOpen]; pairOpen = [];
          wrong.forEach((item) => {
            const wrongWord = wordCatalog().find((entry) => entry.id === pairCards[item].id);
            if (wrongWord) scheduleReview(wrongWord.id, "again");
          });
          state.answered += 1; persist();
          window.setTimeout(() => wrong.forEach((item) => { const node = $("#english-pairs-grid")?.querySelector('[data-pair-index="' + item + '"]'); if (node && !pairMatched.has(item)) node.textContent = "？"; }), 650);
        }
      }
      return;
    }
    const action = event.target.closest("[data-game-action]")?.dataset.gameAction;
    if (action === "pairs-next") { gameIndex += 1; renderPairsGame(); return; }
    if (action === "builder-reset") { renderBuilderGame(); return; }
    if (action === "builder-check") {
      const correct = builderSelection.length === builderSentence.length && builderSelection.every((value, index) => value === index);
      $("#english-game-feedback").textContent = correct ? "Верно! Предложение собрано." : "Пока не совпадает. Попробуй изменить порядок.";
      state.answered += 1;
      if (currentBuilderWord) scheduleReview(currentBuilderWord.id, correct ? "good" : "again");
      if (correct) state.correct += 1;
      persist();
      return;
    }
    if (action === "sprint-start") { startSprint(); return; }
    const builder = event.target.closest("[data-builder-index]");
    if (builder && activeGameMode === "builder" && !builder.disabled) {
      const index = Number(builder.dataset.builderIndex);
      builderSelection.push(index); builder.disabled = true;
      $("#english-builder-target").textContent = builderSelection.map((item) => builderSentence[item]).join(" ");
      return;
    }
    const sprintAnswer = event.target.closest("[data-sprint-correct]");
    if (sprintAnswer && activeGameMode === "sprint" && sprintTimer) {
      const correct = sprintAnswer.dataset.sprintCorrect === "true";
      state.answered += 1;
      if (currentSprintWord) scheduleReview(currentSprintWord.id, correct ? "good" : "again");
      if (correct) { sprintScore += 1; state.correct += 1; }
      $("#english-sprint-score").textContent = "Верных ответов: " + sprintScore;
      renderSprintQuestion();
      persist();
    }
  });
  updateStats();
})();