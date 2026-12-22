(() => {
  const renderTodayPriorities = (snapshot) => {
    const list = document.getElementById("today-priority-list");
    const count = document.getElementById("today-priority-count");
    if (!list || !count) return;
    list.replaceChildren();
    const items = Array.isArray(snapshot.priority_items) ? snapshot.priority_items : [];
    count.textContent = items.length ? items.length + " сегодня" : "На сегодня";
    if (!items.length) {
      const empty = document.createElement("div");
      empty.className = "fc-empty";
      const symbol = document.createElement("span");
      symbol.className = "fc-empty-symbol";
      symbol.textContent = "✓";
      const message = document.createElement("span");
      message.textContent = "На сегодня важных дел нет. Можно спокойно заниматься своими планами.";
      empty.append(symbol, message);
      list.append(empty);
      return;
    }
    items.slice(0, 6).forEach((item) => {
      const row = document.createElement("div");
      row.className = "fc-priority";
      const dot = document.createElement("span");
      dot.className = "fc-priority-dot";
      dot.setAttribute("aria-hidden", "true");
      const copy = document.createElement("div");
      copy.className = "fc-priority-copy";
      const title = document.createElement("div");
      title.className = "fc-priority-title";
      title.textContent = item.title;
      const meta = document.createElement("div");
      meta.className = "fc-priority-meta";
      const time = item.starts_at ? new Date(item.starts_at).toLocaleTimeString("ru-RU", {
        hour: "2-digit", minute: "2-digit"
      }) : "";
      meta.textContent = item.detail + (time ? " · " + time : "");
      copy.append(title, meta);
      row.append(dot, copy);
      list.append(row);
    });
    if (items.length > 6) {
      const more = document.createElement("p");
      more.className = "fc-list-empty";
      more.textContent = "И ещё " + (items.length - 6) + " событий в расписании.";
      list.append(more);
    }
  };
  window.FCV2Priorities = { render: renderTodayPriorities };
})();
