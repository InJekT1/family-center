(() => {
  const app = document.getElementById("english-app");
  const learn = app && app.querySelector('[data-english-view="learn"]');
  const levelNode = document.getElementById("english-current-level");
  if (!learn || !levelNode || learn.dataset.levelPracticeReady === "true") return;
  learn.dataset.levelPracticeReady = "true";

  const panel = document.createElement("details");
  panel.className = "fc-english-grammar fc-english-practice";
  panel.hidden = true;
  panel.innerHTML = '<summary><span><strong>Практика уровня</strong><small>Чтение · аудирование · речь · письмо</small></span><span aria-hidden="true">⌄</span></summary><div class="fc-english-grammar-body"><p class="fc-form-hint" data-lp-progress></p><div class="fc-english-game-modes" role="group" aria-label="Навыки"><button type="button" class="fc-small-button" data-lp-mode="reading">Чтение</button><button type="button" class="fc-small-button" data-lp-mode="listening">Аудирование</button><button type="button" class="fc-small-button" data-lp-mode="speaking">Речь</button><button type="button" class="fc-small-button" data-lp-mode="writing">Письмо</button></div><h3 data-lp-title></h3><div class="fc-english-grammar-example" data-lp-content hidden></div><button type="button" class="fc-small-button" data-lp-play hidden>Прослушать</button><p data-lp-question></p><div class="fc-english-answer-list" data-lp-answers></div><p data-lp-feedback role="status" aria-live="polite"></p><div data-lp-writing hidden><label for="english-practice-draft">Мой ответ</label><textarea id="english-practice-draft" rows="6" maxlength="12000" placeholder="Напиши свой ответ на английском…"></textarea><p class="fc-form-hint" data-lp-word-count>0 слов</p><ul data-lp-criteria></ul><div data-lp-support></div><button type="button" class="fc-small-button" data-lp-save>Сохранить черновик</button></div><button type="button" class="fc-small-button" data-lp-next>Следующее задание</button></div>';
  const oldA2 = learn.querySelector(".fc-english-practice");
  if (oldA2) oldA2.insertAdjacentElement("afterend", panel);
  else {
    const grammar = learn.querySelector("#english-grammar");
    if (grammar) grammar.insertAdjacentElement("afterend", panel);
    else learn.append(panel);
  }
  const $ = (s) => panel.querySelector(s);
  const levels = ["B1","B2","C1","C2"];
  let level = "", mode = "reading", index = 0, qIndex = 0, answered = false, currentItem = null;
  let progress = {};
  let userKey = "fc-v2-english-practice-skills";
  let profilePromise = null;
  const getContent = () => (window.FC_ENGLISH_CONTENT || {})[level] || {};
  const pools = () => {
    const c = getContent();
    return {
      reading: Array.isArray(c.readings) ? c.readings : [],
      listening: Array.isArray(c.listening) ? c.listening : [],
      speaking: Array.isArray(c.speaking) ? c.speaking : [],
      writing: Array.isArray(c.writing) ? c.writing : []
    };
  };
  const saveProgress = () => {
    try { localStorage.setItem(userKey, JSON.stringify(progress)); } catch (_) {}
    const attempts = Object.keys(progress).filter((key) => key.endsWith(":attempts")).reduce((sum, key) => sum + (Number(progress[key]) || 0), 0);
    const correct = Object.keys(progress).filter((key) => key.endsWith(":correct")).reduce((sum, key) => sum + (Number(progress[key]) || 0), 0);
    const legacy = Object.keys(progress).filter((key) => /^(B1|B2|C1|C2):/.test(key) && !/:/.test(key.slice(3))).reduce((sum, key) => sum + (Number(progress[key]) || 0), 0);
    $("[data-lp-progress]").textContent = "Попыток: " + (attempts + legacy) + " · Верных: " + correct + " · уровень " + level;
  };
  const readQuestion = (item) => (Array.isArray(item.qs) ? item.qs : []);
  const clearAnswers = () => $("[data-lp-answers]").replaceChildren();
  const addChoice = (label, correct, explanation) => {
    const button = document.createElement("button");
    button.type = "button";
    button.className = "fc-small-button";
    button.textContent = label;
    button.addEventListener("click", () => {
      if (answered) return;
      answered = true;
      const key = level + ":" + mode;
      progress[key + ":attempts"] = (progress[key + ":attempts"] || 0) + 1;
      if (correct) progress[key + ":correct"] = (progress[key + ":correct"] || 0) + 1;
      $("[data-lp-answers]").querySelectorAll("button").forEach((el) => { el.disabled = true; });
      $("[data-lp-feedback]").textContent = (correct ? "Верно. " : "Попробуй ещё раз в следующем задании. ") + (explanation || "");
      saveProgress();
    });
    $("[data-lp-answers]").append(button);
  };
  const questionsFor = (item) => mode === "speaking"
    ? (item.turns || []).map((turn) => [turn[0] + (turn[1] ? " — " + turn[1] : ""), turn[2] || [], (turn[2] || [])[turn[3] || 0], turn[4] || ""])
    : readQuestion(item);
  const speak = (text) => {
    if (!("speechSynthesis" in window) || !("SpeechSynthesisUtterance" in window)) {
      $("[data-lp-feedback]").textContent = "Озвучивание не поддерживается этим браузером.";
      return;
    }
    window.speechSynthesis.cancel();
    const utterance = new SpeechSynthesisUtterance(text);
    utterance.lang = "en-GB";
    utterance.rate = 0.88;
    window.speechSynthesis.speak(utterance);
  };
  const updateWritingCount = () => {
    const value = $("#english-practice-draft").value.trim();
    const count = value ? value.split(/\s+/).length : 0;
    $("[data-lp-word-count]").textContent = count + " слов";
  };
  const render = () => {
    const list = pools()[mode] || [];
    index = list.length ? index % list.length : 0;
    currentItem = list[index];
    clearAnswers();
    $("[data-lp-feedback]").textContent = "";
    $("[data-lp-content]").hidden = true;
    $("[data-lp-play]").hidden = true;
    $("[data-lp-writing]").hidden = true;
    $("[data-lp-question]").textContent = "";
    answered = false;
    if (!currentItem) {
      $("[data-lp-title]").textContent = "Материалы этого навыка пока не добавлены";
      return;
    }
    $("[data-lp-title]").textContent = currentItem.title || "Практическое задание";
    if (mode === "reading") {
      $("[data-lp-content]").hidden = false;
      $("[data-lp-content]").textContent = currentItem.text || "";
    } else if (mode === "listening") {
      const lines = (currentItem.lines || []).map((line) => line[1] || "").filter(Boolean);
      $("[data-lp-play]").hidden = !lines.length;
      $("[data-lp-play]").onclick = () => speak(lines.join(" "));
      $("[data-lp-question]").textContent = "Сначала прослушай диалог, затем ответь на вопросы.";
    } else if (mode === "speaking") {
      $("[data-lp-content]").hidden = false;
      $("[data-lp-content]").textContent = currentItem.title || "";
    } else if (mode === "writing") {
      $("[data-lp-writing]").hidden = false;
      $("[data-lp-question]").textContent = currentItem.prompt || "Напиши ответ по теме.";
      $("#english-practice-draft").value = "";
      const criteria = $("[data-lp-criteria]");
      criteria.replaceChildren();
      (currentItem.criteria || []).forEach((criterion) => {
        const li = document.createElement("li"); li.textContent = criterion; criteria.append(li);
      });
      const support = $("[data-lp-support]");
      support.replaceChildren();
      if (Array.isArray(currentItem.phrases) && currentItem.phrases.length) {
        const phrases = document.createElement("p");
        phrases.textContent = "Полезные фразы: " + currentItem.phrases.join(" · ");
        support.append(phrases);
      }
      if (currentItem.sample) {
        const sample = document.createElement("details");
        const summary = document.createElement("summary"); summary.textContent = "Посмотреть пример ответа";
        const example = document.createElement("p"); example.textContent = currentItem.sample;
        sample.append(summary, example); support.append(sample);
      }
      const draftKey = userKey + ":" + level + ":" + index;
      try { $("#english-practice-draft").value = localStorage.getItem(draftKey) || ""; } catch (_) {}
      updateWritingCount();
    }
    const qs = questionsFor(currentItem);
    if (mode === "speaking" || mode === "reading" || mode === "listening") {
      if (!qs.length) {
        $("[data-lp-question]").textContent = mode === "listening" ? "Прослушай и устно перескажи главное." : "Прочитай и сформулируй главную мысль.";
      } else {
        qIndex = qIndex % qs.length;
        const q = qs[qIndex];
        $("[data-lp-question]").textContent = q[0] || "";
        (q[1] || []).forEach((choice) => addChoice(choice, choice === q[2], q[3]));
      }
    }
    $("[data-lp-next]").textContent = mode === "writing" ? "Следующая тема" : "Следующий вопрос";
  };
  const syncLevel = async () => {
    const match = levelNode.textContent.match(/Уровень (B1|B2|C1|C2)/);
    const next = match ? match[1] : "";
    panel.hidden = !next;
    if (!next || next === level) return;
    level = next;
    index = 0; qIndex = 0;
    userKey = "fc-v2-english-practice-skills";
    if (!profilePromise) {
      profilePromise = fetch("/api/v2/auth/me", { credentials: "same-origin" }).then((response) => response.ok ? response.json() : null).then((data) => {
        const userId = Number(data && data.user && data.user.id);
        return Number.isInteger(userId) && userId > 0 ? userId : null;
      }).catch(() => null);
    }
    const requestedLevel = next;
    const userId = await profilePromise;
    if (level !== requestedLevel) return;
    if (userId) userKey += ":" + userId;
    try { progress = JSON.parse(localStorage.getItem(userKey) || "{}") || {}; } catch (_) { progress = {}; }
    render(); saveProgress();
  };
  panel.querySelectorAll("[data-lp-mode]").forEach((button) => button.addEventListener("click", () => {
    mode = button.dataset.lpMode; index = 0; qIndex = 0;
    panel.querySelectorAll("[data-lp-mode]").forEach((b) => b.setAttribute("aria-pressed", String(b === button)));
    render();
  }));
  $("[data-lp-next]").addEventListener("click", () => {
    if (mode === "writing") {
      const value = $("#english-practice-draft").value.trim();
      if (!value) { $("[data-lp-feedback]").textContent = "Сначала напиши черновик."; return; }
      const count = value.split(/\\s+/).length;
      if (currentItem.min && count < currentItem.min) { $("[data-lp-feedback]").textContent = "Пока " + count + " слов. Нужно не менее " + currentItem.min + "."; return; }
      if (currentItem.max && count > currentItem.max) { $("[data-lp-feedback]").textContent = "Сейчас " + count + " слов. Сократи текст до " + currentItem.max + "."; return; }
      try { localStorage.setItem(userKey + ":" + level + ":" + index, value); } catch (_) {}
      progress[level + ":writing:attempts"] = (progress[level + ":writing:attempts"] || 0) + 1;
      saveProgress(); index += 1; render(); return;
    }
    const qs = currentItem ? questionsFor(currentItem) : [];
    if (qs.length && !answered) { $("[data-lp-feedback]").textContent = "Сначала выбери ответ."; return; }
    if (qs.length && qIndex + 1 < qs.length) qIndex += 1;
    else { index += 1; qIndex = 0; }
    render();
  });
  $("#english-practice-draft").addEventListener("input", updateWritingCount);
  $("[data-lp-save]").addEventListener("click", () => {
    const key = userKey + ":" + level + ":" + index;
    try { localStorage.setItem(key, $("#english-practice-draft").value); $("[data-lp-feedback]").textContent = "Черновик сохранён на этом устройстве."; }
    catch (_) { $("[data-lp-feedback]").textContent = "Не удалось сохранить черновик."; }
  });
  panel.querySelectorAll("[data-lp-mode]").forEach((button) => button.setAttribute("aria-pressed", String(button.dataset.lpMode === mode)));
  if ("MutationObserver" in window) new MutationObserver(syncLevel).observe(levelNode, { childList: true, characterData: true, subtree: true });
  syncLevel();
})();