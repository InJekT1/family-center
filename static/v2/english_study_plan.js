(() => {
  const app = document.getElementById("english-app");
  const learn = app && app.querySelector('[data-english-view="learn"]');
  const levelNode = document.getElementById("english-current-level");
  if (!app || !learn || !levelNode || learn.dataset.smartPlanReady === "true") return;
  learn.dataset.smartPlanReady = "true";
  const panel = document.createElement("section");
  panel.className = "fc-english-grammar fc-english-smart-plan";
  panel.hidden = true;
  panel.setAttribute("aria-labelledby", "english-smart-plan-title");
  panel.innerHTML = '<div class="fc-english-grammar-body"><div class="fc-eyebrow">Персональный маршрут</div><h3 id="english-smart-plan-title">Что лучше сделать сегодня</h3><p class="fc-form-hint" data-smart-plan-status>Подбираем занятие…</p><p data-smart-plan-reason></p><button type="button" class="fc-primary-button" data-smart-plan-open>Начать занятие</button><details><summary>Почему выбрано это задание?</summary><p data-smart-plan-details></p></details></div>';
  const daily = learn.querySelector("#english-daily-plan");
  if (daily) daily.insertAdjacentElement("afterend", panel); else learn.prepend(panel);
  const $ = (selector) => panel.querySelector(selector);
  const levels = ["A1", "A2", "B1", "B2", "C1", "C2"];
  let activeLevel = "", recommendation = null, requestToken = 0, profilePromise = null;
  const read = (key, fallback) => {
    try { const value = JSON.parse(localStorage.getItem(key) || "null"); return value && typeof value === "object" ? value : fallback; }
    catch (_) { return fallback; }
  };
  const safeNumber = (value) => Number.isFinite(Number(value)) && Number(value) > 0 ? Number(value) : 0;
  const getProfileId = () => {
    if (!profilePromise) profilePromise = fetch("/api/v2/auth/me", { credentials: "same-origin" })
      .then((response) => response.ok ? response.json() : null)
      .then((data) => { const id = Number(data && data.user && data.user.id); return Number.isSafeInteger(id) && id > 0 ? id : null; })
      .catch(() => null);
    return profilePromise;
  };
  const currentLevel = () => { const match = levelNode.textContent.match(/Уровень (A1|A2|B1|B2|C1|C2)/); return match ? match[1] : ""; };
  const chooseSkill = (level, skillsProgress, a2Progress) => {
    if (level === "A2") {
      const modes = ["listening", "writing", "reading", "dialogue", "exam"];
      const byMode = a2Progress.byMode || {};
      return modes.slice().sort((a, b) => {
        const aCount = safeNumber(byMode[a] && byMode[a].attempts);
        const bCount = safeNumber(byMode[b] && byMode[b].attempts);
        return aCount - bCount || modes.indexOf(a) - modes.indexOf(b);
      })[0];
    }
    if (levels.indexOf(level) >= levels.indexOf("B1")) {
      const modes = ["listening", "speaking", "writing", "reading"];
      return modes.slice().sort((a, b) => {
        const aCount = safeNumber(skillsProgress[level + ":" + a + ":attempts"]);
        const bCount = safeNumber(skillsProgress[level + ":" + b + ":attempts"]);
        return aCount - bCount || modes.indexOf(a) - modes.indexOf(b);
      })[0];
    }
    return "lesson";
  };
  const buildRecommendation = (level, base, exams, skills, a2Progress) => {
    const now = Date.now();
    const due = Object.values(base.review || {}).filter((item) => item && safeNumber(item.dueAt) && Number(item.dueAt) <= now).length;
    const wordMistakes = Object.keys(base.mistakes || {}).length;
    const examMistakes = (Array.isArray(exams.mistakes) ? exams.mistakes : []).filter((item) => item && item.level === level).length;
    const weakTopics = Object.entries(exams.weakTopics || {}).filter((entry) => safeNumber(entry[1]) > 0).sort((a, b) => safeNumber(b[1]) - safeNumber(a[1]));
    if (examMistakes) return { kind: "exam-errors", title: "Разобрать ошибки экзамена", reason: examMistakes + " вопросов ждут повторения.", detail: "Сначала закрепим темы, в которых были ошибки на последнем экзамене. После повторной тренировки исправленные ошибки уйдут из очереди.", level };
    if (due) return { kind: "due", title: "Повторить слова по расписанию", reason: due + " слов уже подошли для повторения.", detail: "Повторение в нужный момент помогает перенести слова в долговременную память.", level };
    if (wordMistakes) return { kind: "word-errors", title: "Вернуться к трудным словам", reason: wordMistakes + " слов отмечены как сложные.", detail: "Проверим перевод и произношение слов, которые раньше вызвали затруднения.", level };
    if (weakTopics.length) return { kind: "weak-topics", title: "Укрепить слабую тему", reason: "Чаще всего ошибки встречаются в теме «" + weakTopics[0][0] + "».", detail: "Рекомендация построена по накопленной статистике экзаменов, а не случайным выбором.", level };
    const skill = chooseSkill(level, skills, a2Progress);
    const labels = { listening: "Аудирование", writing: "Письмо", reading: "Чтение", dialogue: "Диалог", exam: "Короткий экзамен", speaking: "Речь", lesson: "Новый урок" };
    return { kind: "skill", skill, title: "Практика: " + (labels[skill] || skill),
      reason: level === "A2" ? "Выбран навык с наименьшим числом попыток, чтобы выровнять практику." :
        levels.indexOf(level) >= levels.indexOf("B1") ? "Выбран навык с наименьшим числом попыток на этом уровне." :
        "Продолжим последовательное обучение с базового материала.",
      detail: "План учитывает выбранный уровень и историю занятий текущего профиля. Рекомендуемая продолжительность — около 20 минут.", level };
  };
  const studyStreak = (values) => {
    const dates = [...new Set((Array.isArray(values) ? values : []).filter((value) =>
      typeof value === "string" && /^\d{4}-\d{2}-\d{2}$/.test(value)
    ))].sort();
    const dayKey = (date) => date.getFullYear() + "-" +
      String(date.getMonth() + 1).padStart(2, "0") + "-" +
      String(date.getDate()).padStart(2, "0");
    const today = new Date();
    const todayKey = dayKey(today);
    const yesterday = new Date(today.getFullYear(), today.getMonth(), today.getDate() - 1);
    const anchor = dates.includes(todayKey) ? today : yesterday;
    const set = new Set(dates);
    const weekStart = new Date(today.getFullYear(), today.getMonth(), today.getDate() - 6);
    const weekDays = dates.filter((value) => {
      const parsed = new Date(value + "T00:00:00");
      return parsed >= weekStart && parsed <= today;
    }).length;
    let current = 0;
    for (let cursor = new Date(anchor.getFullYear(), anchor.getMonth(), anchor.getDate());
      set.has(dayKey(cursor)); cursor.setDate(cursor.getDate() - 1)) current += 1;
    let best = 0, run = 0, previous = null;
    dates.forEach((value) => {
      const parsed = new Date(value + "T00:00:00");
      if (previous) {
        const gap = Math.round((parsed - previous) / 86400000);
        run = gap === 1 ? run + 1 : 1;
      } else run = 1;
      best = Math.max(best, run);
      previous = parsed;
    });
    return { current, best, weekDays };
  };
  const refresh = async () => {
    const level = currentLevel(); panel.hidden = !level; if (!level) return;
    activeLevel = level; const token = ++requestToken; const id = await getProfileId();
    if (token !== requestToken || activeLevel !== currentLevel()) return;
    if (!id) {
      recommendation = null;
      $("[data-smart-plan-status]").textContent = "Войди в профиль, чтобы составить персональный план.";
      $("[data-smart-plan-reason]").textContent = "";
      $("[data-smart-plan-details]").textContent = "Прогресс и рекомендации сохраняются отдельно для каждого профиля.";
      $("[data-smart-plan-open]").disabled = true; return;
    }
    const base = read("fc-v2-english-progress-v3:" + id, {});
    const exams = read("fc-v2-english-assessments:" + id, {});
    const skills = read("fc-v2-english-practice-skills:" + id, {});
    const a2Progress = read("fc-v2-english-practice-v1:" + id, {});
    recommendation = buildRecommendation(level, base, exams, skills, a2Progress);
    const streak = studyStreak(base.daily && base.daily.completedDates);
    $("[data-smart-plan-status]").textContent = "Уровень " + level + " · план на 20 минут · серия " + streak.current + " дн. · рекорд " + streak.best + " дн. · " + streak.weekDays + "/7 дней за неделю";
    $("[data-smart-plan-reason]").textContent = recommendation.title + ". " + recommendation.reason;
    $("[data-smart-plan-details]").textContent = recommendation.detail;
    $("[data-smart-plan-open]").disabled = false;
  };
  const clickTab = (name) => { const button = app.querySelector('[data-english-tab="' + name + '"]'); if (button) button.click(); };
  const openA2Practice = (mode) => {
    clickTab("learn"); const button = app.querySelector('[data-practice-mode="' + mode + '"]');
    if (button) { const details = button.closest("details"); if (details) details.open = true; button.click(); }
  };
  const openAdvancedPractice = (mode) => {
    clickTab("learn"); const button = app.querySelector('[data-lp-mode="' + mode + '"]');
    if (button) { const details = button.closest("details"); if (details) details.open = true; button.click(); }
  };
  const openRecommendation = () => {
    if (!recommendation) return;
    if (recommendation.kind === "exam-errors" || recommendation.kind === "weak-topics") {
      clickTab("learn"); const details = app.querySelector("#english-level-assessment"); if (details) details.open = true;
      const retry = app.querySelector("#english-assessment-retry"); if (retry && !retry.disabled) retry.click(); return;
    }
    if (recommendation.kind === "due" || recommendation.kind === "word-errors") {
      clickTab("words");
      const filter = app.querySelector('[data-english-review-filter="' + (recommendation.kind === "due" ? "due" : "mistakes") + '"]');
      if (filter) filter.click(); return;
    }
    if (recommendation.kind === "skill") {
      if (recommendation.level === "A2") openA2Practice(recommendation.skill);
      else if (levels.indexOf(recommendation.level) >= levels.indexOf("B1")) openAdvancedPractice(recommendation.skill);
      else { clickTab("learn"); const lesson = app.querySelector("#english-lesson"); if (lesson) lesson.scrollIntoView({ behavior: "smooth", block: "start" }); }
    }
  };
  $("[data-smart-plan-open]").addEventListener("click", openRecommendation);
  app.addEventListener("click", (event) => {
    if (event.target.closest(
      ".fc-english-practice, #english-assessment-next, #english-assessment-retry, " +
      "[data-english-review-filter], #english-lesson-known, #english-word-again, " +
      "#english-word-hard, #english-word-known, #english-word-easy, #english-daily-complete, " +
      "#english-start-zero, #english-start-test, #english-result-start, #english-set-level"
    )) window.setTimeout(refresh, 120);
  }, true);
  const observer = new MutationObserver(() => { const level = currentLevel(); if (level !== activeLevel) refresh(); });
  observer.observe(levelNode, { childList: true, characterData: true, subtree: true });
  refresh();
})();