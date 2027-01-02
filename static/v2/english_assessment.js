(() => {
  const app = document.getElementById("english-app");
  if (!app) return;
  const $ = (selector) => app.querySelector(selector);
  const levels = ["A1", "A2", "B1", "B2", "C1", "C2"];
  const storagePrefix = "fc-v2-english-assessments:";
  const emptyProgress = () => ({ attempts: 0, passed: 0, bestByLevel: {}, weakTopics: {}, mistakes: [], history: [] });
  let userId = null, storageKey = null, progress = emptyProgress();
  let activeLevel = "A1", session = null, answerLocked = false;
  const safeCount = (value) => Number.isSafeInteger(value) && value >= 0 ? value : 0;
  const shuffle = (items) => {
    const result = items.slice();
    for (let i = result.length - 1; i > 0; i -= 1) {
      const j = Math.floor(Math.random() * (i + 1));
      [result[i], result[j]] = [result[j], result[i]];
    }
    return result;
  };
  const normalize = (value) => String(value || "").trim().toLocaleLowerCase("en").replace(/\s+/g, " ");
  const currentLevel = () => {
    const text = document.getElementById("english-current-level")?.textContent || "";
    const match = text.match(/\b(A1|A2|B1|B2|C1|C2)\b/);
    return match ? match[1] : activeLevel;
  };
  const persist = () => {
    if (!storageKey) return;
    try { localStorage.setItem(storageKey, JSON.stringify(progress)); } catch (_) {}
    updateStats();
  };
  const loadProfile = async () => {
    try {
      const response = await fetch("/api/v2/auth/me", { credentials: "same-origin" });
      if (!response.ok) throw new Error("profile");
      const data = await response.json();
      const id = Number(data.user?.id);
      if (!Number.isInteger(id) || id < 1) throw new Error("profile");
      if (userId === id) return;
      userId = id;
      storageKey = storagePrefix + id;
      const saved = JSON.parse(localStorage.getItem(storageKey) || "null");
      if (saved && typeof saved === "object" && !Array.isArray(saved)) {
        progress = { ...emptyProgress(), ...saved };
        progress.attempts = safeCount(progress.attempts);
        progress.passed = safeCount(progress.passed);
        progress.bestByLevel = progress.bestByLevel && typeof progress.bestByLevel === "object" ? progress.bestByLevel : {};
        progress.weakTopics = progress.weakTopics && typeof progress.weakTopics === "object" ? progress.weakTopics : {};
        progress.mistakes = Array.isArray(progress.mistakes) ? progress.mistakes.filter((item) =>
          item && levels.includes(item.level) && typeof item.prompt === "string" &&
          Array.isArray(item.options) && Number.isInteger(item.correctIndex) &&
          item.correctIndex >= 0 && item.correctIndex < item.options.length).slice(-100) : [];
        progress.history = Array.isArray(progress.history) ? progress.history.slice(-30) : [];
      }
      activeLevel = currentLevel();
      updateStats();
      updateRetryButton();
    } catch (_) {
      $("#english-assessment-intro").textContent = "Не удалось загрузить профиль. Войдите в аккаунт и обновите страницу.";
      $("#english-assessment-start").disabled = true;
    }
  };
  const vocabularyFor = (level) => {
    const rank = levels.indexOf(level);
    const rows = [];
    (window.FC_ENGLISH_A1_FULL || []).forEach((row) => {
      if (Array.isArray(row) && row[1] && row[2]) rows.push({ en: String(row[1]), ru: String(row[2]), level: "A1", topic: String(row[6] || "Лексика") });
    });
    const content = window.FC_ENGLISH_CONTENT || {};
    levels.slice(1).forEach((name) => {
      const data = content[name] || {};
      const append = (row, topic) => {
        if (Array.isArray(row) && row[0] && row[1]) rows.push({ en: String(row[0]), ru: String(row[1]), level: name, topic: topic || "Лексика" });
      };
      if (name === "A2") {
        (data.vocab || []).forEach((group) => (group.items || []).forEach((row) => append(row, group.title)));
        (data.expansion || []).forEach((row) => append(row, "Расширенная лексика"));
        (data.a2VocabularyExtension || []).flat(2).forEach((row) => append(row, "Расширенная лексика"));
      } else {
        (data.themes || []).forEach((theme) => (theme[1] || []).forEach((row) => append(row, theme[0])));
      }
    });
    const seen = new Set();
    return rows.filter((item) => {
      if (levels.indexOf(item.level) > rank) return false;
      const key = normalize(item.en);
      if (!key || seen.has(key)) return false;
      seen.add(key);
      return true;
    });
  };
  const grammarFor = (level) => {
    if (level === "A1") return (window.FC_ENGLISH_GRAMMAR_A1 || []).map((unit) => ({ title: unit.title, qs: unit.qs || [{
      prompt: unit.question, options: unit.options, answer: unit.answer, explanation: unit.why
    }] }));
    const data = window.FC_ENGLISH_CONTENT || {};
    return (data[level]?.grammar || []).map((unit) => ({ ...unit, level }));
  };
  const grammarQuestions = (level) => {
    const selected = grammarFor(level);
    const result = [];
    selected.forEach((unit) => {
      (unit.qs || []).forEach((row) => {
        const prompt = Array.isArray(row) ? row[0] : row.prompt || row.question;
        const options = Array.isArray(row) ? row[1] : row.options;
        const answer = Array.isArray(row) ? row[2] : row.answer ?? row.correct;
        const explanation = Array.isArray(row) ? row[3] : row.explanation || row.why;
        if (!prompt || !Array.isArray(options) || options.length < 2) return;
        const correctIndex = Number.isInteger(answer) ? answer : options.findIndex((option) => normalize(option) === normalize(answer));
        if (correctIndex < 0 || correctIndex >= options.length) return;
        result.push({
          type: "Грамматика", topic: unit.title || "Грамматика", prompt: String(prompt),
          options: options.map(String), correctIndex, explanation: String(explanation || "")
        });
      });
    });
    return result;
  };
  const vocabularyQuestions = (level) => {
    const all = vocabularyFor(level);
    const exact = all.filter((item) => item.level === level);
    const source = exact.length >= 10 ? exact : all;
    return source.map((word) => {
      const distractors = shuffle(all.filter((other) => normalize(other.ru) !== normalize(word.ru))).slice(0, 3);
      if (distractors.length < 2) return null;
      const options = shuffle([word.ru, ...distractors.slice(0, 3).map((item) => item.ru)]);
      return {
        type: "Лексика", topic: word.topic, prompt: "Выбери перевод слова: " + word.en,
        options, correctIndex: options.findIndex((option) => normalize(option) === normalize(word.ru)),
        explanation: word.en + " — " + word.ru
      };
    }).filter(Boolean);
  };
  const buildQuestionBank = (level) => {
    const words = shuffle(vocabularyQuestions(level)).slice(0, 10);
    const grammar = shuffle(grammarQuestions(level)).slice(0, 10);
    return shuffle(words.concat(grammar));
  };
  const updateRetryButton = () => {
    const count = progress.mistakes.filter((item) => item.level === currentLevel()).length;
    $("#english-assessment-retry").disabled = !count;
    $("#english-assessment-retry").textContent = count ? "Работа над ошибками · " + count : "Работа над ошибками";
  };
  const updateStats = () => {
    const attempts = progress.attempts;
    const passed = progress.passed;
    const best = progress.bestByLevel[currentLevel()];
    const bestValue = best && Number.isFinite(best.score) ? best.score + "%" : "—";
    const weak = Object.entries(progress.weakTopics)
      .filter(([, item]) => item && item.count > 0)
      .sort((a, b) => b[1].count - a[1].count).slice(0, 5)
      .map(([topic, item]) => topic + " (" + item.count + ")").join(" · ");
    const attemptsNode = $("#english-stat-exams");
    if (attemptsNode) attemptsNode.textContent = passed;
    const bestNode = $("#english-stat-best-exam");
    if (bestNode) bestNode.textContent = bestValue;
    const weakNode = $("#english-stat-weak-topics");
    if (weakNode) weakNode.textContent = weak ? "Темы для повторения: " + weak : "Слабые темы появятся после экзамена.";
    const intro = $("#english-assessment-intro");
    if (intro) intro.textContent = "Уровень " + currentLevel() + " · 20 заданий по словам и грамматике. Для зачёта нужно набрать не менее 80%. Всего попыток: " + attempts + ".";
    updateRetryButton();
  };
  const renderQuestion = () => {
    const question = session.questions[session.index];
    answerLocked = false;
    $("#english-assessment-session").hidden = false;
    $("#english-assessment-result").hidden = true;
    $("#english-assessment-progress").textContent = "Вопрос " + (session.index + 1) + " из " + session.questions.length;
    $("#english-assessment-kind").textContent = question.type + " · " + question.topic;
    $("#english-assessment-question").textContent = question.prompt;
    $("#english-assessment-feedback").textContent = "";
    $("#english-assessment-next").disabled = true;
    $("#english-assessment-next").textContent = session.index === session.questions.length - 1 ? "Завершить экзамен" : "Следующий вопрос";
    const answers = $("#english-assessment-answers");
    answers.replaceChildren();
    question.options.forEach((option, index) => {
      const button = document.createElement("button");
      button.type = "button";
      button.className = "fc-small-button";
      button.textContent = option;
      button.addEventListener("click", () => chooseAnswer(index));
      answers.append(button);
    });
  };
  const chooseAnswer = (index) => {
    if (answerLocked || !session) return;
    answerLocked = true;
    const question = session.questions[session.index];
    const correct = index === question.correctIndex;
    if (correct) {
      session.correct += 1;
      const mistakeKey = (item) => item.level + ":" + item.type + ":" + item.topic + ":" + item.prompt;
      progress.mistakes = progress.mistakes.filter((item) => mistakeKey(item) !== mistakeKey({ ...question, level: session.level }));
      const weakKey = session.level + ":" + question.type + ":" + question.topic;
      if (progress.weakTopics[weakKey]) progress.weakTopics[weakKey].count = Math.max(0, progress.weakTopics[weakKey].count - 1);
    } else {
      session.wrong.push({ ...question, wrongAnswer: question.options[index], level: session.level, at: new Date().toISOString() });
    }
    persist();
    $("#english-assessment-answers").querySelectorAll("button").forEach((button, i) => {
      button.disabled = true;
      if (i === question.correctIndex) button.dataset.correct = "true";
      else if (i === index) button.dataset.incorrect = "true";
    });
    $("#english-assessment-feedback").textContent = correct
      ? "Верно. " + question.explanation
      : "Правильный ответ: " + question.options[question.correctIndex] + ". " + question.explanation;
    $("#english-assessment-next").disabled = false;
  };
  const renderResult = () => {
    const total = session.questions.length;
    const score = Math.round((session.correct / total) * 100);
    const passed = score >= 80;
    progress.attempts += 1;
    if (passed) progress.passed += 1;
    const previousBest = Number(progress.bestByLevel[session.level]?.score) || 0;
    progress.bestByLevel[session.level] = { score: Math.max(previousBest, score), at: new Date().toISOString() };
    session.wrong.forEach((item) => {
      const key = session.level + ":" + item.type + ":" + item.topic;
      progress.weakTopics[key] = progress.weakTopics[key] || { count: 0, lastAt: "" };
      progress.weakTopics[key].count += 1;
      progress.weakTopics[key].lastAt = item.at;
    });
    progress.mistakes = progress.mistakes.concat(session.wrong).slice(-100);
    progress.history = progress.history.concat([{
      level: session.level, score, correct: session.correct, total, passed, at: new Date().toISOString(), mode: session.mode
    }]).slice(-30);
    persist();
    $("#english-assessment-session").hidden = true;
    $("#english-assessment-result").hidden = false;
    $("#english-assessment-result-title").textContent = passed ? "Экзамен сдан!" : "Нужно ещё потренироваться";
    $("#english-assessment-result-summary").textContent = "Результат: " + session.correct + " из " + total + " (" + score + "%). Для зачёта нужно 80%.";
    const review = $("#english-assessment-review");
    review.replaceChildren();
    const wrong = session.wrong;
    if (!wrong.length) {
      const note = document.createElement("p");
      note.textContent = "Ошибок нет. Отличная работа!";
      review.append(note);
    } else {
      const heading = document.createElement("h4");
      heading.textContent = "Разбор ошибок";
      review.append(heading);
      wrong.forEach((item) => {
        const row = document.createElement("p");
        row.textContent = item.topic + ": " + item.prompt + " Правильно: " + item.options[item.correctIndex] + ". " + item.explanation;
        review.append(row);
      });
    }
    $("#english-assessment-start").hidden = false;
    $("#english-assessment-retry").hidden = false;
    updateStats();
  };
  const begin = (mode) => {
    activeLevel = currentLevel();
    let questions;
    if (mode === "weak") {
      const seen = new Set();
      questions = shuffle(progress.mistakes.filter((item) => item.level === activeLevel).filter((item) => {
        const key = item.type + ":" + item.topic + ":" + item.prompt;
        if (seen.has(key)) return false;
        seen.add(key);
        return true;
      })).slice(0, 10).map((item) => ({
        type: item.type, topic: item.topic, prompt: item.prompt, options: item.options,
        correctIndex: item.correctIndex, explanation: item.explanation
      }));
      if (!questions.length) {
        $("#english-assessment-intro").textContent = "Пока нет ошибок этого уровня. Сначала пройди экзамен.";
        return;
      }
    } else {
      questions = buildQuestionBank(activeLevel);
    }
    if (questions.length < 10) {
      $("#english-assessment-intro").textContent = "Для этого уровня пока недостаточно заданий. Проверь подключение учебных материалов.";
      return;
    }
    session = { level: activeLevel, mode, questions, index: 0, correct: 0, wrong: [] };
    $("#english-assessment-result").hidden = true;
    $("#english-assessment-start").hidden = true;
    $("#english-assessment-retry").hidden = true;
    renderQuestion();
  };
  const retryWeakAreas = () => begin("weak");
  $("#english-assessment-start").addEventListener("click", () => begin("exam"));
  $("#english-assessment-retry").addEventListener("click", retryWeakAreas);
  $("#english-assessment-again").addEventListener("click", () => begin("exam"));
  $("#english-assessment-next").addEventListener("click", () => {
    if (!session || !answerLocked) return;
    if (session.index + 1 >= session.questions.length) renderResult();
    else { session.index += 1; renderQuestion(); }
  });
  const levelNode = document.getElementById("english-current-level");
  if (levelNode && "MutationObserver" in window) {
    new MutationObserver(() => {
      activeLevel = currentLevel();
      updateStats();
      if (session && session.level !== activeLevel) {
        session = null;
        $("#english-assessment-session").hidden = true;
        $("#english-assessment-result").hidden = true;
        $("#english-assessment-start").hidden = false;
        $("#english-assessment-retry").hidden = false;
      }
    }).observe(levelNode, { childList: true, characterData: true, subtree: true });
  }
  loadProfile();
})();