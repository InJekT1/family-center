(() => {
  const root = document.getElementById("dashboard-content");
  if (!root || window.FCV2Insights) return;
  window.FCV2Insights = { render };
  let requestToken = 0;
  const money = (value) => Number(value || 0).toLocaleString("ru-RU", { maximumFractionDigits: 2 }) + " ₽";
  const safeDate = (value) => {
    const date = new Date(value);
    return Number.isFinite(date.getTime()) ? date : null;
  };
  const dateLabel = (date) => date ? date.toLocaleDateString("ru-RU", { day: "numeric", month: "short" }) : "—";
  const sectionTarget = (section, cardId) => {
    const button = document.querySelector('[data-section-target="' + section + '"]');
    button?.click();
    document.getElementById(cardId)?.scrollIntoView({ behavior: "smooth", block: "start" });
  };
  function render(snapshot, context) {
    if (!context?.apiRequest) return;
    let panel = document.getElementById("fc-daily-insights");
    if (!panel) {
      panel = document.createElement("section");
      panel.id = "fc-daily-insights";
      panel.className = "fc-card fc-card-wide";
      panel.setAttribute("aria-label", "План действий по пяти направлениям");
      panel.dataset.section = "today";
      panel.hidden = document.querySelector('[data-section-target="today"][aria-current="page"]') == null;
      const style = document.createElement("style");
      style.textContent = ".fc-insights-list{display:grid;gap:0}.fc-insight-row{display:flex;align-items:center;justify-content:space-between;gap:12px;padding:12px 0;border-bottom:1px solid var(--fc-border,rgba(128,128,128,.2))}.fc-insight-row:last-child{border-bottom:0}.fc-insight-row>div{min-width:0}.fc-insight-row strong{display:block}.fc-insight-row p{margin:4px 0 0;font-size:.88rem;opacity:.8}.fc-insight-row button{flex:0 0 auto;max-width:45%;white-space:normal}@media(max-width:520px){.fc-insight-row{align-items:flex-start;flex-direction:column}.fc-insight-row button{max-width:100%}}";
      panel.append(style);
      const heading = document.createElement("div");
      heading.className = "fc-card-head";
      const title = document.createElement("div");
      title.className = "fc-card-title";
      title.textContent = "План на ближайшее время";
      heading.append(title);
      const list = document.createElement("div");
      list.id = "fc-daily-insights-list";
      list.className = "fc-insights-list";
      panel.append(heading, list);
      document.querySelector(".fc-heading")?.insertAdjacentElement("afterend", panel);
    }
    const token = ++requestToken;
    const list = document.getElementById("fc-daily-insights-list");
    list.replaceChildren();
    const status = document.createElement("p");
    status.className = "fc-form-hint";
    status.textContent = "Обновляем сводку…";
    list.append(status);
    Promise.allSettled([
      context.apiRequest("/api/v2/english/progress/summary"),
      context.apiRequest("/api/v2/tasks?include_completed=false&include_archived=false"),
      context.apiRequest("/api/v2/calendar/events/agenda?from_at=" + encodeURIComponent(snapshot.date + "T00:00:00") + "&to_at=" + encodeURIComponent(addDays(snapshot.date, 7) + "T23:59:59") + "&include_completed=false"),
      context.apiRequest("/api/v2/shopping/items/history?limit=100"),
    ]).then((results) => {
      if (token !== requestToken || !list.isConnected) return;
      list.replaceChildren();
      const english = results[0].status === "fulfilled" ? results[0].value : null;
      const tasks = results[1].status === "fulfilled" ? (results[1].value.items || []) : [];
      const agenda = results[2].status === "fulfilled" ? results[2].value : null;
      const history = results[3].status === "fulfilled" ? (results[3].value.items || []) : [];
      const rows = [
        {
          title: "Английский",
          detail: english ? english.level + " · " + (english.unique_words_learned || 0) + " уникальных слов · " + (english.completed_lessons || 0) + " уроков" : "Прогресс пока недоступен",
          action: "Продолжить обучение",
          run: () => sectionTarget("development", "english-app"),
        },
        {
          title: "Финансы",
          detail: financeDetail(snapshot.finance),
          action: "Открыть бюджет",
          run: () => sectionTarget("finance", "finance-card"),
        },
        {
          title: "Задачи",
          detail: taskDetail(tasks, snapshot.date),
          action: "К задачам",
          run: () => sectionTarget("today", "tasks-card"),
        },
        {
          title: "Календарь",
          detail: calendarDetail(agenda),
          action: "К календарю",
          run: () => { document.querySelectorAll("[data-section-target]").forEach((button) => { if (button.dataset.sectionTarget === "family") button.click(); }); document.getElementById("calendar-date")?.closest("article")?.scrollIntoView({ behavior: "smooth", block: "start" }); },
        },
        {
          title: "Покупки",
          detail: shoppingDetail(history),
          action: history.length ? "Повторить частую покупку" : "Открыть список",
          run: () => history.length ? repeatFrequent(history, context.apiRequest, context.refresh) : sectionTarget("shopping", "shopping-card"),
        },
      ];
      rows.forEach((item) => {
        const row = document.createElement("article");
        row.className = "fc-insight-row";
        const copy = document.createElement("div");
        const title = document.createElement("strong");
        title.textContent = item.title;
        const detail = document.createElement("p");
        detail.textContent = item.detail;
        copy.append(title, detail);
        const button = document.createElement("button");
        button.type = "button";
        button.className = "fc-small-button";
        button.textContent = item.action;
        button.addEventListener("click", () => Promise.resolve(item.run()).catch((error) => {
          const note = document.getElementById("dashboard-note");
          if (note) note.textContent = error.message || "Не удалось выполнить действие.";
        }));
        row.append(copy, button);
        list.append(row);
      });
    });
  }
  function addDays(day, amount) {
    const date = new Date(day + "T12:00:00");
    date.setDate(date.getDate() + amount);
    return date.getFullYear() + "-" + String(date.getMonth() + 1).padStart(2, "0") + "-" + String(date.getDate()).padStart(2, "0");
  }
  function financeDetail(finance) {
    const summary = finance?.summary;
    const cycle = finance?.cycle;
    const dates = (cycle?.income_dates || []).map((item) => {
      const now = new Date();
      const day = Math.min(Number(item.day_of_month) || 1, new Date(now.getFullYear(), now.getMonth() + 1, 0).getDate());
      let date = new Date(now.getFullYear(), now.getMonth(), day);
      if (date < new Date(now.getFullYear(), now.getMonth(), now.getDate())) {
        date = new Date(now.getFullYear(), now.getMonth() + 1, Math.min(Number(item.day_of_month) || 1, new Date(now.getFullYear(), now.getMonth() + 2, 0).getDate()));
      }
      return { date, title: item.title || "Поступление" };
    }).sort((a, b) => a.date - b.date);
    const balance = summary ? money(summary.balance) + " — остаток периода" : "Сводка бюджета недоступна";
    return balance + (dates.length ? " · ближайшее поступление: " + dates[0].title + " " + dateLabel(dates[0].date) : "");
  }
  function taskDetail(items, todayValue) {
    const start = safeDate(todayValue + "T00:00:00");
    const todayEnd = safeDate(todayValue + "T23:59:59");
    const weekEnd = safeDate(addDays(todayValue, 7) + "T23:59:59");
    const overdue = items.filter((item) => {
      const due = safeDate(item.due_at);
      return due && start && due < start;
    }).length;
    const next7 = items.filter((item) => {
      const due = safeDate(item.due_at);
      return due && start && todayEnd && due >= start && due <= todayEnd;
    }).length;
    const upcoming7 = items.filter((item) => {
      const due = safeDate(item.due_at);
      return due && start && weekEnd && due > todayEnd && due <= weekEnd;
    }).length;
    return items.length + " открытых · " + overdue + " просрочено · " + next7 + " на сегодня · " + upcoming7 + " на 7 дней";
  }
  function calendarDetail(data) {
    if (!data) return "Календарная повестка пока недоступна";
    const count = (data.items || []).length;
    const tasks = (data.tasks || []).length;
    const events = (data.events || []).length;
    return count + " пунктов на 7 дней · " + events + " событий · " + tasks + " задач";
  }
  function shoppingDetail(items) {
    if (!items.length) return "История покупок пуста — можно начать формировать список";
    const counts = new Map();
    items.forEach((item) => {
      const key = String(item.title || "").trim().toLocaleLowerCase("ru-RU");
      if (!key) return;
      const current = counts.get(key) || { count: 0, item };
      current.count += 1;
      counts.set(key, current);
    });
    const frequent = [...counts.values()].sort((a, b) =>
      b.count - a.count || String(a.item.title || "").localeCompare(String(b.item.title || ""), "ru"))[0];
    return frequent ? "Частый товар: " + frequent.item.title + " · встречался " + frequent.count + " раз в истории" : "История покупок загружена";
  }
  async function repeatFrequent(items, apiRequest, refresh) {
    const counts = new Map();
    items.forEach((item) => {
      const key = String(item.title || "").trim().toLocaleLowerCase("ru-RU");
      if (!key) return;
      const current = counts.get(key) || { count: 0, item };
      current.count += 1;
      counts.set(key, current);
    });
    const frequent = [...counts.values()].sort((a, b) =>
      b.count - a.count || String(a.item.title || "").localeCompare(String(b.item.title || ""), "ru"))[0]?.item;
    if (!frequent) return sectionTarget("shopping", "shopping-card");
    await apiRequest("/api/v2/shopping/items", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ title: frequent.title, quantity: frequent.quantity || "", store_name: frequent.store_name || "", notes: frequent.notes || "" }),
    });
    await refresh();
    sectionTarget("shopping", "shopping-card");
  }
})();