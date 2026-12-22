(() => {
  const root = document.getElementById("english-course");
  if (!root) return;

  const alphabet = [
    ["A","эй","apple","яблоко"],["B","би","book","книга"],["C","си","cat","кот"],
    ["D","ди","dog","собака"],["E","и","egg","яйцо"],["F","эф","fish","рыба"],
    ["G","джи","girl","девочка"],["H","эйч","house","дом"],["I","ай","ice","лёд"],
    ["J","джей","juice","сок"],["K","кей","key","ключ"],["L","эл","lion","лев"],
    ["M","эм","mother","мама"],["N","эн","name","имя"],["O","оу","orange","апельсин"],
    ["P","пи","pen","ручка"],["Q","кью","queen","королева"],["R","ар","red","красный"],
    ["S","эс","sun","солнце"],["T","ти","tree","дерево"],["U","ю","umbrella","зонт"],
    ["V","ви"," van","фургон"],["W","дабл-ю","water","вода"],["X","экс","box","коробка"],
    ["Y","уай","yellow","жёлтый"],["Z","зэд","zebra","зебра"]
  ].map(([letter, hint, word, translation]) => ({letter, hint, word: word.trim(), translation}));

  const progressKey = "fc-v2-english-alphabet";
  let completed = new Set();
  try {
    const saved = JSON.parse(localStorage.getItem(progressKey) || "[]");
    if (Array.isArray(saved)) completed = new Set(saved.filter((x) => alphabet.some((item) => item.letter === x)));
  } catch (_) {}

  let current = 0;
  let questionIndex = 0;
  const card = root.querySelector("[data-english-card]");
  const count = document.querySelector("[data-english-count]");
  const progress = document.querySelector("[data-english-progress]");
  const answerArea = root.querySelector("[data-english-answer]");
  const speak = (text) => {
    if (!("speechSynthesis" in window)) {
      root.querySelector("[data-english-feedback]").textContent = "Озвучивание не поддерживается этим браузером.";
      return;
    }
    window.speechSynthesis.cancel();
    const utterance = new SpeechSynthesisUtterance(text);
    utterance.lang = "en-US";
    utterance.rate = 0.78;
    window.speechSynthesis.speak(utterance);
  };
  const save = () => {
    try { localStorage.setItem(progressKey, JSON.stringify([...completed])); } catch (_) {}
    count.textContent = completed.size + " из 26 букв";
    progress.style.width = (completed.size / alphabet.length * 100) + "%";
  };
  const render = () => {
    const item = alphabet[current];
    card.querySelector("[data-letter]").textContent = item.letter;
    card.querySelector("[data-letter-hint]").textContent = "Название буквы: " + item.hint;
    card.querySelector("[data-letter-word]").textContent = item.word;
    card.querySelector("[data-letter-translation]").textContent = item.translation;
    card.querySelector("[data-letter-status]").textContent = completed.has(item.letter) ? "Повторить" : "Новая буква";
    root.querySelector("[data-english-feedback]").textContent = "";
    root.querySelector("[data-english-index]").textContent = (current + 1) + " / 26";
    answerArea.hidden = true;
  };
  const finishLetter = () => {
    completed.add(alphabet[current].letter);
    save();
    root.querySelector("[data-english-feedback]").textContent = "Отлично! Буква отмечена изученной.";
    root.querySelector("[data-english-status]").textContent = "Урок продолжается — можно повторить или перейти дальше.";
  };

  root.querySelector("[data-english-listen-letter]").addEventListener("click", () => speak(alphabet[current].letter));
  root.querySelector("[data-english-listen-word]").addEventListener("click", () => speak(alphabet[current].word));
  root.querySelector("[data-english-reveal]").addEventListener("click", () => { answerArea.hidden = false; });
  root.querySelector("[data-english-learned]").addEventListener("click", finishLetter);
  root.querySelector("[data-english-prev]").addEventListener("click", () => { current = (current + 25) % 26; render(); });
  root.querySelector("[data-english-next]").addEventListener("click", () => { current = (current + 1) % 26; render(); });

  const quizButton = root.querySelector("[data-english-quiz]");
  const quiz = root.querySelector("[data-english-quiz-area]");
  quizButton.addEventListener("click", () => {
    questionIndex = (questionIndex + 7) % alphabet.length;
    const target = alphabet[questionIndex];
    const options = [target, alphabet[(questionIndex + 3) % 26], alphabet[(questionIndex + 11) % 26]]
      .sort((a, b) => a.letter.localeCompare(b.letter));
    quiz.replaceChildren();
    const prompt = document.createElement("p");
    prompt.textContent = "Какая буква произносится «" + target.hint + "»?";
    const choices = document.createElement("div");
    choices.className = "fc-english-choices";
    options.forEach((option) => {
      const button = document.createElement("button");
      button.type = "button";
      button.className = "fc-small-button";
      button.textContent = option.letter;
      button.addEventListener("click", () => {
        quiz.querySelectorAll("button").forEach((choice) => { choice.disabled = true; });
        const feedback = document.createElement("p");
        feedback.setAttribute("role", "status");
        if (option.letter === target.letter) {
          feedback.textContent = "Верно! " + target.letter + " — " + target.word + " (" + target.translation + ").";
          completed.add(target.letter);
          save();
        } else {
          feedback.textContent = "Пока нет. Правильный ответ: " + target.letter + ". Послушайте произношение и попробуйте ещё раз.";
        }
        quiz.append(feedback);
      });
      choices.append(button);
    });
    quiz.append(prompt, choices);
    quiz.hidden = false;
  });

  save();
  render();
})();
