(() => {
  const app = document.getElementById("english-app");
  const learn = app && app.querySelector('[data-english-view="learn"]');
  if (!learn || learn.dataset.practiceReady === "true") return;
  learn.dataset.practiceReady = "true";

  const content = ((window.FC_ENGLISH_CONTENT || {}).A2 || {});
  const readings = Array.isArray(content.reading) ? content.reading : [];
  const dialogues = Array.isArray(content.dialogues) ? content.dialogues : [];
  const exam = Array.isArray(content.exam) ? content.exam : [];
  if (!readings.length && !dialogues.length && !exam.length) return;

  const panel = document.createElement("details");
  panel.className = "fc-english-grammar fc-english-practice";
  panel.open = false;
  panel.hidden = true;
  panel.innerHTML = '<summary><span><strong>Практика A2</strong><small>Чтение · диалоги · итоговая проверка</small></span><span aria-hidden="true">⌄</span></summary><div class="fc-english-grammar-body"><p class="fc-form-hint" data-practice-progress>Выполнено заданий: 0</p><div class="fc-english-game-modes" role="group" aria-label="Вид практики"><button type="button" class="fc-small-button" data-practice-mode="reading" aria-pressed="true">Чтение</button><button type="button" class="fc-small-button" data-practice-mode="dialogue" aria-pressed="false">Диалог</button><button type="button" class="fc-small-button" data-practice-mode="exam" aria-pressed="false">Экзамен</button></div><h3 data-practice-title></h3><div class="fc-english-grammar-example" data-practice-text hidden></div><p data-practice-question></p><div class="fc-english-answer-list" data-practice-answers></div><p role="status" aria-live="polite" data-practice-feedback></p><button type="button" class="fc-small-button" data-practice-next>Следующий вопрос</button></div>';
  const grammar = learn.querySelector("#english-grammar");
  if (grammar) grammar.insertAdjacentElement("afterend", panel);
  else learn.append(panel);

  const $ = (selector) => panel.querySelector(selector);
  const modes = ["reading", "dialogue", "exam"];
  let mode = "reading", itemIndex = 0, questionIndex = 0, answered = false;
  let stats = { completed: 0, correct: 0 };
  const setProgress = () => { $("[data-practice-progress]").textContent = "Выполнено заданий: " + stats.completed + " · Верных ответов: " + stats.correct; };
  const pool = () => mode === "reading" ? readings : mode === "dialogue" ? dialogues : exam;
  const questionsFor = (item) => mode === "reading" || mode === "dialogue" ? (item.qs || []) : [[item[1], item[2], item[3], item[4]]];
  const render = () => {
    const list = pool();
    if (!list.length) {
      $("[data-practice-title]").textContent = "Материалы пока не добавлены";
      $("[data-practice-question]").textContent = "";
      $("[data-practice-answers]").replaceChildren();
      return;
    }
    itemIndex = itemIndex % list.length;
    const item = list[itemIndex];
    const qs = questionsFor(item);
    questionIndex = questionIndex % Math.max(1, qs.length);
    const question = qs[questionIndex];
    $("[data-practice-title]").textContent = item.title || item[0] || "Проверка знаний";
    const text = $("[data-practice-text]");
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
    } else {
      text.hidden = true;
    }
    $("[data-practice-question]").textContent = question ? question[0] : "";
    $("[data-practice-feedback]").textContent = "";
    answered = false;
    const area = $("[data-practice-answers]");
    area.replaceChildren();
    (question && question[1] || []).forEach((option) => {
      const button = document.createElement("button");
      button.type = "button";
      button.className = "fc-small-button";
      button.textContent = option;
      button.addEventListener("click", () => {
        if (answered) return;
        answered = true;
        const correct = option === question[2];
        stats.completed += 1;
        if (correct) stats.correct += 1;
        area.querySelectorAll("button").forEach((choice) => {
          choice.disabled = true;
          if (choice.textContent === question[2]) choice.setAttribute("aria-current", "true");
        });
        $("[data-practice-feedback]").textContent = (correct ? "Верно. " : "Пока нет. Правильный ответ: " + question[2] + ". ") + (question[3] || "");
        setProgress();
        save();
      });
      area.append(button);
    });
    $("[data-practice-next]").textContent = questionIndex + 1 < qs.length ? "Следующий вопрос" : "Следующий материал";
  };
  const save = async () => {
    try {
      const response = await fetch("/api/v2/auth/me", { credentials: "same-origin" });
      if (!response.ok) return;
      const data = await response.json();
      const id = Number(data.user && data.user.id);
      if (Number.isInteger(id) && id > 0) localStorage.setItem("fc-v2-english-practice-v1:" + id, JSON.stringify(stats));
    } catch (_) {}
  };
  const restore = async () => {
    try {
      const response = await fetch("/api/v2/auth/me", { credentials: "same-origin" });
      if (!response.ok) return;
      const data = await response.json();
      const id = Number(data.user && data.user.id);
      if (!Number.isInteger(id) || id < 1) return;
      const saved = JSON.parse(localStorage.getItem("fc-v2-english-practice-v1:" + id) || "null");
      if (saved && Number.isSafeInteger(saved.completed) && Number.isSafeInteger(saved.correct)) {
        stats = { completed: Math.max(0, saved.completed), correct: Math.max(0, saved.correct) };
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
  $("[data-practice-next]").addEventListener("click", () => {
    if (!answered) {
      $("[data-practice-feedback]").textContent = "Сначала выбери ответ.";
      return;
    }
    const qs = questionsFor(pool()[itemIndex]);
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