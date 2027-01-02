(() => {
  const app = document.getElementById("english-app");
  const learn = app && app.querySelector('[data-english-view="learn"]');
  if (!learn || learn.dataset.practiceReady === "true") return;
  learn.dataset.practiceReady = "true";

  const content = ((window.FC_ENGLISH_CONTENT || {}).A2 || {});
  const readings = Array.isArray(content.reading) ? content.reading : [];
  const dialogues = Array.isArray(content.dialogues) ? content.dialogues : [];
  const exam = Array.isArray(content.exam) ? content.exam : [];
  const listening = Array.isArray(content.listeningPractice) ? content.listeningPractice : [];
  const extendedDialogues = Array.isArray(content.extendedListeningDialogues) ? content.extendedListeningDialogues : [];
  const writing = Array.isArray(content.writingProjects) ? content.writingProjects : [];
  if (![readings, dialogues, exam, listening, writing].some((items) => items.length)) return;

  const panel = document.createElement("details");
  panel.className = "fc-english-grammar fc-english-practice";
  panel.open = false;
  panel.hidden = true;
  panel.innerHTML = '<summary><span><strong>Практика A2</strong><small>Чтение · аудирование · диалоги · письмо · экзамен</small></span><span aria-hidden="true">⌄</span></summary><div class="fc-english-grammar-body"><p class="fc-form-hint" data-practice-progress>Выполнено заданий: 0</p><div class="fc-english-game-modes" role="group" aria-label="Вид практики"><button type="button" class="fc-small-button" data-practice-mode="reading" aria-pressed="true">Чтение</button><button type="button" class="fc-small-button" data-practice-mode="listening" aria-pressed="false">Аудирование</button><button type="button" class="fc-small-button" data-practice-mode="dialogue" aria-pressed="false">Диалог</button><button type="button" class="fc-small-button" data-practice-mode="writing" aria-pressed="false">Письмо</button><button type="button" class="fc-small-button" data-practice-mode="exam" aria-pressed="false">Экзамен</button></div><h3 data-practice-title></h3><div class="fc-english-grammar-example" data-practice-text hidden></div><button type="button" class="fc-small-button" data-practice-play hidden>Прослушать</button><p data-practice-question></p><div class="fc-english-answer-list" data-practice-answers></div><div data-practice-writing hidden><label for="english-a2-writing-draft">Мой ответ</label><textarea id="english-a2-writing-draft" rows="6" maxlength="8000" placeholder="Напиши свой ответ на английском…"></textarea><p class="fc-form-hint" data-practice-word-count>0 слов</p><ul data-practice-requirements></ul><p data-practice-phrases></p><details data-practice-model hidden><summary>Посмотреть пример ответа</summary><pre data-practice-model-text></pre></details><button type="button" class="fc-small-button" data-practice-save>Сохранить черновик</button></div><p role="status" aria-live="polite" data-practice-feedback></p><button type="button" class="fc-small-button" data-practice-next>Следующий вопрос</button></div>';
  const grammar = learn.querySelector("#english-grammar");
  if (grammar) grammar.insertAdjacentElement("afterend", panel);
  else learn.append(panel);

  const $ = (selector) => panel.querySelector(selector);
  const modes = ["reading", "listening", "dialogue", "writing", "exam"];
  let mode = "reading", itemIndex = 0, questionIndex = 0, answered = false, profileId = null;
  const emptyModeStats = () => Object.fromEntries(modes.map((name) => [name, { attempts: 0, correct: 0 }]));
  let stats = { completed: 0, correct: 0, byMode: emptyModeStats() };
  const getProfileId = async () => {
    if (profileId !== null) return profileId;
    try {
      const response = await fetch("/api/v2/auth/me", { credentials: "same-origin" });
      if (response.ok) {
        const data = await response.json();
        const id = Number(data.user && data.user.id);
        if (Number.isInteger(id) && id > 0) profileId = id;
      }
    } catch (_) {}
    return profileId;
  };
  const statsKey = () => profileId ? "fc-v2-english-practice-v1:" + profileId : null;
  const draftKey = (item) => profileId ? "fc-v2-english-writing-a2:" + profileId + ":" + (item.id || itemIndex) : null;
  const setProgress = () => {
    $("[data-practice-progress]").textContent = "Выполнено заданий: " + stats.completed + " · Верных ответов: " + stats.correct;
  };
  const pool = () => mode === "reading" ? readings : mode === "dialogue" ? dialogues : mode === "listening" ? listening : mode === "writing" ? writing : exam;
  const questionsFor = (item) => {
    if (mode === "reading" || mode === "dialogue") return Array.isArray(item.qs) ? item.qs : [];
    if (mode === "listening") return [[item.q, item.options, item.answer, item.why]];
    if (mode === "exam") return [[item[1], item[2], item[3], item[4]]];
    return [];
  };
  const listeningDialogue = (item) => item && (item.extended ? extendedDialogues[item.dialogue] : dialogues[item.dialogue]);
  const speak = (value) => {
    if (!("speechSynthesis" in window) || !("SpeechSynthesisUtterance" in window)) {
      $("[data-practice-feedback]").textContent = "Озвучивание не поддерживается этим браузером.";
      return;
    }
    window.speechSynthesis.cancel();
    const utterance = new SpeechSynthesisUtterance(value);
    utterance.lang = "en-GB";
    utterance.rate = 0.88;
    window.speechSynthesis.speak(utterance);
  };
  const updateWordCount = () => {
    const value = $("#english-a2-writing-draft").value.trim();
    const count = value ? value.split(/\s+/).length : 0;
    const item = pool()[itemIndex];
    const range = item ? " · цель: " + item.min + "–" + item.max + " слов" : "";
    $("[data-practice-word-count]").textContent = count + " слов" + range;
  };
  const render = () => {
    const list = pool();
    itemIndex = list.length ? itemIndex % list.length : 0;
    const item = list[itemIndex];
    const qs = item ? questionsFor(item) : [];
    questionIndex = questionIndex % Math.max(1, qs.length);
    const question = qs[questionIndex];
    const text = $("[data-practice-text]");
    const writingArea = $("[data-practice-writing]");
    const play = $("[data-practice-play]");
    const model = $("[data-practice-model]");
    text.hidden = true;
    writingArea.hidden = true;
    play.hidden = true;
    model.hidden = true;
    $("[data-practice-title]").textContent = item ? (item.title || item[0] || "Практическое задание") : "Материалы пока не добавлены";
    $("[data-practice-question]").textContent = "";
    $("[data-practice-feedback]").textContent = "";
    $("[data-practice-answers]").replaceChildren();
    answered = false;
    if (!item) return;

    if (mode === "reading") {
      text.hidden = false;
      text.textContent = item.text || "";
    } else if (mode === "dialogue") {
      text.hidden = false;
      text.replaceChildren();
      (item.lines || []).forEach((line) => {
        const row = document.createElement("p");
        row.textContent = line[0] + " — " + line[1];
        text.append(row);
      });
    } else if (mode === "listening") {
      const dialogue = listeningDialogue(item);
      const lines = dialogue && Array.isArray(dialogue.lines) ? dialogue.lines.map((line) => line[0]).filter(Boolean) : [];
      play.hidden = !lines.length;
      play.onclick = () => speak(lines.join(" "));
      $("[data-practice-title]").textContent = dialogue ? dialogue.title : "Аудирование";
      $("[data-practice-question]").textContent = "Прослушай диалог и ответь на вопрос. Можно включить запись повторно.";
    } else if (mode === "writing") {
      writingArea.hidden = false;
      $("[data-practice-question]").textContent = item.prompt || "Напиши текст по теме.";
      $("#english-a2-writing-draft").value = "";
      const requirements = $("[data-practice-requirements]");
      requirements.replaceChildren();
      (item.requirements || []).forEach((requirement) => {
        const li = document.createElement("li");
        li.textContent = requirement;
        requirements.append(li);
      });
      $("[data-practice-phrases]").textContent = item.phrases && item.phrases.length ? "Полезные фразы: " + item.phrases.join(" · ") : "";
      if (item.model) {
        model.hidden = false;
        $("[data-practice-model-text]").textContent = item.model;
      }
      getProfileId().then(() => {
        const key = draftKey(item);
        if (key) {
          try { $("#english-a2-writing-draft").value = localStorage.getItem(key) || ""; } catch (_) {}
          updateWordCount();
        }
      });
      updateWordCount();
    } else {
      $("[data-practice-question]").textContent = question ? question[0] : "";
    }

    if (mode !== "writing" && question) {
      $("[data-practice-question]").textContent = question[0] || "";
      (question[1] || []).forEach((option) => {
        const button = document.createElement("button");
        button.type = "button";
        button.className = "fc-small-button";
        button.textContent = option;
        button.addEventListener("click", () => {
          if (answered) return;
          answered = true;
          const correct = option === question[2];
          stats.completed += 1;
          stats.byMode = stats.byMode || emptyModeStats();
          stats.byMode[mode] = stats.byMode[mode] || { attempts: 0, correct: 0 };
          stats.byMode[mode].attempts += 1;
          if (correct) {
            stats.correct += 1;
            stats.byMode[mode].correct += 1;
          }
          $("[data-practice-answers]").querySelectorAll("button").forEach((choice) => {
            choice.disabled = true;
            if (choice.textContent === question[2]) choice.setAttribute("aria-current", "true");
          });
          $("[data-practice-feedback]").textContent = (correct ? "Верно. " : "Пока нет. Правильный ответ: " + question[2] + ". ") + (question[3] || "");
          setProgress();
          saveStats();
        });
        $("[data-practice-answers]").append(button);
      });
    }
    $("[data-practice-next]").textContent = mode === "writing" ? "Следующая тема" : questionIndex + 1 < qs.length ? "Следующий вопрос" : "Следующий материал";
  };
  const saveStats = async () => {
    await getProfileId();
    const key = statsKey();
    if (!key) return;
    try { localStorage.setItem(key, JSON.stringify(stats)); } catch (_) {}
  };
  const restore = async () => {
    await getProfileId();
    const key = statsKey();
    if (!key) return;
    try {
      const saved = JSON.parse(localStorage.getItem(key) || "null");
      if (saved && Number.isSafeInteger(saved.completed) && Number.isSafeInteger(saved.correct)) {
        const byMode = emptyModeStats();
        modes.forEach((name) => {
          const savedMode = saved.byMode && saved.byMode[name] || {};
          byMode[name] = {
            attempts: Number.isSafeInteger(savedMode.attempts) && savedMode.attempts > 0 ? savedMode.attempts : 0,
            correct: Number.isSafeInteger(savedMode.correct) && savedMode.correct > 0 ? savedMode.correct : 0
          };
        });
        stats = { completed: Math.max(0, saved.completed), correct: Math.max(0, saved.correct), byMode };
        setProgress();
      }
    } catch (_) {}
  };
  panel.querySelectorAll("[data-practice-mode]").forEach((button) => {
    button.addEventListener("click", () => {
      mode = button.dataset.practiceMode;
      itemIndex = 0;
      questionIndex = 0;
      panel.querySelectorAll("[data-practice-mode]").forEach((tab) => tab.setAttribute("aria-pressed", String(tab === button)));
      render();
    });
  });
  $("#english-a2-writing-draft").addEventListener("input", updateWordCount);
  $("[data-practice-save]").addEventListener("click", async () => {
    await getProfileId();
    const key = draftKey(pool()[itemIndex]);
    if (!key) {
      $("[data-practice-feedback]").textContent = "Войди в профиль, чтобы сохранить черновик.";
      return;
    }
    try {
      localStorage.setItem(key, $("#english-a2-writing-draft").value);
      $("[data-practice-feedback]").textContent = "Черновик сохранён на этом устройстве.";
    } catch (_) {
      $("[data-practice-feedback]").textContent = "Не удалось сохранить черновик.";
    }
  });
  $("[data-practice-next]").addEventListener("click", async () => {
    const list = pool();
    const item = list[itemIndex];
    if (!item) return;
    if (mode === "writing") {
      const value = $("#english-a2-writing-draft").value.trim();
      const count = value ? value.split(/\s+/).length : 0;
      if (!value) {
        $("[data-practice-feedback]").textContent = "Сначала напиши черновик.";
        return;
      }
      if (item.min && count < item.min) {
        $("[data-practice-feedback]").textContent = "Пока " + count + " слов. Для этого задания нужно не менее " + item.min + ".";
        return;
      }
      if (item.max && count > item.max) {
        $("[data-practice-feedback]").textContent = "Сейчас " + count + " слов. Сократи текст до " + item.max + " слов.";
        return;
      }
      await getProfileId();
      const key = draftKey(item);
      if (key) {
        try { localStorage.setItem(key, value); } catch (_) {}
      }
      stats.completed += 1;
      stats.byMode = stats.byMode || emptyModeStats();
      stats.byMode[mode] = stats.byMode[mode] || { attempts: 0, correct: 0 };
      stats.byMode[mode].attempts += 1;
      setProgress();
      saveStats();
      itemIndex += 1;
      render();
      return;
    }
    const qs = questionsFor(item);
    if (!answered) {
      $("[data-practice-feedback]").textContent = "Сначала выбери ответ.";
      return;
    }
    if (questionIndex + 1 < qs.length) questionIndex += 1;
    else { itemIndex += 1; questionIndex = 0; }
    render();
  });
  const levelLabel = document.getElementById("english-current-level");
  const syncLevelVisibility = () => {
    const match = levelLabel && levelLabel.textContent.match(/Уровень (A[2]|B1|B2|C1|C2)/);
    panel.hidden = !match;
  };
  if (levelLabel && "MutationObserver" in window) {
    new MutationObserver(syncLevelVisibility).observe(levelLabel, { childList: true, characterData: true, subtree: true });
  }
  syncLevelVisibility();
  restore().then(render);
  setProgress();
})();
