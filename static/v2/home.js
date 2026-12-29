(() => {
  const form = document.getElementById("home-form");
  const list = document.getElementById("home-list");
  const search = document.getElementById("home-search");
  if (!form || !list || !search) return;
  const formatDate = (value) => value ? value.split("-").reverse().join(".") : "";
  const render = (items, context) => {
    list.replaceChildren();
    if (!items.length) {
      const empty = document.createElement("p");
      empty.className = "fc-list-empty";
      empty.textContent = search.value ? "Ничего не найдено." : "Каталог пока пуст. Добавьте первую вещь.";
      list.append(empty);
    }
    items.forEach((item) => {
      const row = document.createElement("article");
      row.className = "fc-home-row";
      const copy = document.createElement("div");
      copy.className = "fc-home-copy";
      const title = document.createElement("strong");
      title.textContent = item.item_name;
      const meta = document.createElement("small");
      meta.textContent = [item.category, item.room, item.storage_location, item.brand_model,
        item.serial_number && "№ " + item.serial_number].filter(Boolean).join(" · ");
      copy.append(title, meta);
      const dates = [item.purchase_date && "Куплено " + formatDate(item.purchase_date),
        item.warranty_until && "Гарантия до " + formatDate(item.warranty_until),
        item.maintenance_date && "Обслуживание " + formatDate(item.maintenance_date)].filter(Boolean);
      if (dates.length || item.notes) {
        const extra = document.createElement("p");
        extra.textContent = [...dates, item.notes].filter(Boolean).join(" · ");
        copy.append(extra);
      }
      const actions = document.createElement("div");
      actions.className = "fc-home-actions";
      if (item.is_owner || context.isAdmin) {
        const edit = document.createElement("button");
        edit.type = "button";
        edit.className = "fc-small-button";
        edit.textContent = "Изменить";
        edit.addEventListener("click", () => {
          form.elements.item_id.value = item.id;
          ["item_name", "category", "room", "storage_location", "brand_model", "serial_number", "purchase_date", "warranty_until", "maintenance_date", "notes", "is_shared"].forEach((key) => {
            if (form.elements[key].type === "checkbox") form.elements[key].checked = Boolean(item[key]);
            else form.elements[key].value = item[key] ?? "";
          });
          form.closest("details").open = true;
          form.querySelector("button[type=submit]").textContent = "Сохранить";
        });
        const remove = document.createElement("button");
        remove.type = "button";
        remove.className = "fc-small-button";
        remove.textContent = "Удалить";
        remove.addEventListener("click", async () => {
          remove.disabled = true;
          try {
            await context.apiRequest("/api/v2/home/items/" + item.id, { method: "DELETE" });
            await context.refresh();
          } catch (error) {
            document.getElementById("dashboard-note").textContent = error.message;
            remove.disabled = false;
          }
        });
        actions.append(edit, remove);
      }
      const expenseButton = document.createElement("button");
      expenseButton.type = "button";
      expenseButton.className = "fc-small-button";
      expenseButton.textContent = "Расходы";
      const expensePanel = document.createElement("div");
      expensePanel.className = "fc-home-expense-panel";
      expensePanel.hidden = true;
      let expenseLoaded = false;
      const loadExpenses = async () => {
        expensePanel.replaceChildren();
        const heading = document.createElement("strong");
        heading.textContent = "Финансовая история";
        expensePanel.append(heading);
        const loading = document.createElement("p");
        loading.className = "fc-form-hint";
        loading.textContent = "Загружаем записи…";
        expensePanel.append(loading);
        try {
          const data = await context.apiRequest("/api/v2/home/items/" + item.id + "/expenses");
          expensePanel.replaceChildren(heading);
          const entries = data.items || [];
          if (!entries.length) {
            const empty = document.createElement("p");
            empty.className = "fc-list-empty";
            empty.textContent = "Расходов пока нет.";
            expensePanel.append(empty);
          }
          entries.forEach(entry => {
            const line = document.createElement("div");
            line.className = "fc-finance-row";
            const copy = document.createElement("span");
            const title = document.createElement("strong");
            title.textContent = entry.title + " · " + Number(entry.amount).toLocaleString("ru-RU") + " ₽";
            const meta = document.createElement("small");
            meta.textContent = formatDate(entry.occurred_on) + " · " +
              ({purchase:"Покупка",repair:"Ремонт",maintenance:"Обслуживание",upgrade:"Модернизация",other:"Другое"}[entry.expense_type] || entry.expense_type) +
              (entry.notes ? " · " + entry.notes : "");
            copy.append(title, meta);
            line.append(copy);
            expensePanel.append(line);
          });
          const form = document.createElement("form");
          form.className = "fc-home-expense-form";
          const type = document.createElement("select");
          type.name = "expense_type";
          [["purchase","Покупка"],["repair","Ремонт"],["maintenance","Обслуживание"],["upgrade","Модернизация"],["other","Другое"]].forEach(([value,label]) => {
            const option = document.createElement("option"); option.value = value; option.textContent = label; type.append(option);
          });
          const title = document.createElement("input"); title.name = "title"; title.required = true; title.maxLength = 180; title.placeholder = "Название расхода";
          const amount = document.createElement("input"); amount.name = "amount"; amount.type = "number"; amount.min = "0.01"; amount.step = "0.01"; amount.required = true; amount.placeholder = "Сумма, ₽";
          const occurred = document.createElement("input"); occurred.name = "occurred_on"; occurred.type = "date"; occurred.required = true; occurred.value = new Date().toLocaleDateString("sv-SE");
          const notes = document.createElement("input"); notes.name = "notes"; notes.maxLength = 2000; notes.placeholder = "Примечание (необязательно)";
          const submit = document.createElement("button"); submit.type = "submit"; submit.className = "fc-small-button"; submit.textContent = "Добавить расход";
          form.append(type, title, amount, occurred, notes, submit);
          form.addEventListener("submit", async event => {
            event.preventDefault(); submit.disabled = true;
            const values = Object.fromEntries(new FormData(form));
            values.amount = String(values.amount);
            try {
              await context.apiRequest("/api/v2/home/items/" + item.id + "/expenses", {
                method: "POST", headers: {"Content-Type":"application/json"}, body: JSON.stringify(values)
              });
              await loadExpenses();
            } catch (error) {
              document.getElementById("dashboard-note").textContent = error.message;
              submit.disabled = false;
            }
          });
          expensePanel.append(form);
          expenseLoaded = true;
        } catch (error) {
          expensePanel.replaceChildren(heading);
          const message = document.createElement("p"); message.textContent = error.message; expensePanel.append(message);
        }
      };
      expenseButton.addEventListener("click", async () => {
        expensePanel.hidden = !expensePanel.hidden;
        if (!expensePanel.hidden && !expenseLoaded) await loadExpenses();
      });
      actions.append(expenseButton);
      row.append(copy, actions, expensePanel);
      list.append(row);
    });
  };
  const reminders = document.getElementById("home-reminders");
  const reminderFilter = document.getElementById("home-reminder-filter");
  const reminderKindFilter = document.getElementById("home-reminder-kind-filter");
  let reminderSequence = 0;
  let latestHomeReminders = [];
  let activeHomeReminderDays = 30;
  let activeHomeContext = null;
  const renderReminders = (items) => {
    if (!reminders) return;
    const mode = reminderFilter?.value || "all";
    const kind = reminderKindFilter?.value || "all";
    const visibleItems = items.filter((item) =>
      (mode === "overdue" ? item.is_overdue : mode === "upcoming" ? !item.is_overdue : true) &&
      (kind === "all" || (kind === "warranty" ? item.kind === "Гарантия" : item.kind === "Обслуживание")))
      .sort((a, b) => Number(Boolean(b.is_overdue)) - Number(Boolean(a.is_overdue)) ||
        Number(a.days_until || 0) - Number(b.days_until || 0) ||
        String(a.item_name || "").localeCompare(String(b.item_name || ""), "ru"));
    reminders.replaceChildren();
    const heading = document.createElement("strong");
    const overdueCount = items.filter((item) => item.is_overdue).length;
    const dueSoonCount = items.filter((item) => !item.is_overdue && Number(item.days_until) <= 7).length;
    heading.textContent = "Сроки и обслуживание · просрочено: " + overdueCount + " · на 7 дней: " + dueSoonCount;
    reminders.append(heading);
    if (!visibleItems.length) {
      const empty = document.createElement("p");
      empty.className = "fc-list-empty";
      empty.textContent = items.length
        ? "По выбранному фильтру сроков нет."
        : "На выбранный период нет сроков гарантии или обслуживания.";
      reminders.append(empty);
      return;
    }
    visibleItems.forEach((item) => {
      const row = document.createElement("div");
      row.className = "fc-home-reminder" + (item.is_overdue ? " is-overdue" : "");
      const title = document.createElement("span");
      title.textContent = item.item_name + " · " + item.kind.toLowerCase();
      const due = document.createElement("small");
      const dateLabel = formatDate(item.date);
      due.textContent = item.days_until < 0
        ? dateLabel + " · просрочено на " + Math.abs(item.days_until) + " дн."
        : item.days_until === 0 ? dateLabel + " · срок сегодня"
          : dateLabel + " · через " + item.days_until + " дн.";
      row.append(title, due);
      reminders.append(row);
    });
  };
  reminderFilter?.addEventListener("change", () => renderReminders(latestHomeReminders));
  reminderKindFilter?.addEventListener("change", () => renderReminders(latestHomeReminders));
  const reminderHorizon = document.getElementById("home-reminder-horizon");
  reminderHorizon?.addEventListener("change", () => {
    activeHomeReminderDays = Number(reminderHorizon.value) || 30;
    loadReminders(activeHomeContext);
  });
  const loadReminders = async (options) => {
    if (!reminders || !options?.apiRequest) return;
    activeHomeContext = options;
    const sequence = ++reminderSequence;
    try {
      const data = await options.apiRequest("/api/v2/home/items/reminders?days_before=30&days_after=" + activeHomeReminderDays);
      if (sequence === reminderSequence) {
        latestHomeReminders = data.items || [];
        renderReminders(latestHomeReminders);
      }
    } catch (_) {
      if (sequence === reminderSequence) {
        reminders.replaceChildren();
        const note = document.createElement("p");
        note.className = "fc-list-empty";
        note.textContent = "Не удалось загрузить сроки обслуживания.";
        reminders.append(note);
      }
    }
  };
  let context = null;
  let searchTimer = null;
  let searchSequence = 0;
  const applyHomeFilters = async () => {
    if (!window.FCV2HomeContext) return;
    const params = new URLSearchParams();
    if (search.value.trim()) params.set("q", search.value.trim());
    const category = document.getElementById("home-category-filter")?.value.trim();
    const room = document.getElementById("home-room-filter")?.value.trim();
    const shared = document.getElementById("home-shared-filter")?.value;
    if (category) params.set("category", category);
    if (room) params.set("room", room);
    if (shared !== "") params.set("shared", shared);
    const sequence = ++searchSequence;
    try {
      const data = await window.FCV2HomeContext.apiRequest("/api/v2/home/items" +
        (params.size ? "?" + params.toString() : ""));
      if (sequence !== searchSequence) return;
      render(data.items || [], { isAdmin: Boolean(context?.isAdmin), ...window.FCV2HomeContext });
    } catch (error) {
      if (sequence === searchSequence) { const status = document.getElementById("home-list"); if (status) { status.dataset.loadError = error.message; } }
    }
  };
  const scheduleHomeFilter = () => {
    clearTimeout(searchTimer);
    searchTimer = setTimeout(applyHomeFilters, 250);
  };
  [search, document.getElementById("home-category-filter"),
    document.getElementById("home-room-filter")].forEach((control) =>
      control?.addEventListener("input", scheduleHomeFilter));
  search?.addEventListener("keydown", (event) => {
    if (event.key !== "Escape" || !search.value) return;
    search.value = "";
    clearTimeout(searchTimer);
    applyHomeFilters();
  });
  document.getElementById("home-shared-filter")?.addEventListener("change", applyHomeFilters);
  document.getElementById("home-filter-reset")?.addEventListener("click", () => {
    search.value = "";
    ["home-category-filter", "home-room-filter", "home-shared-filter"].forEach((id) => {
      const control = document.getElementById(id);
      if (control) control.value = "";
    });
    clearTimeout(searchTimer);
    applyHomeFilters();
  });
  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    const button = form.querySelector("button[type=submit]");
    button.disabled = true;
    const values = Object.fromEntries(new FormData(form).entries());
    values.is_shared = form.elements.is_shared.checked;
    const itemId = form.elements.item_id.value;
    delete values.item_id;
    try {
      await window.FCV2HomeContext.apiRequest(
        itemId ? "/api/v2/home/items/" + itemId : "/api/v2/home/items",
        { method: itemId ? "PATCH" : "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(values) }
      );
      form.reset();
      form.elements.item_id.value = "";
      button.textContent = "Сохранить вещь";
      search.value = "";
      await window.FCV2HomeContext.refresh();
      document.getElementById("dashboard-note").textContent = "Вещь сохранена в каталоге.";
    } catch (error) {
      document.getElementById("dashboard-note").textContent = error.message;
    } finally {
      button.disabled = false;
    }
  });
  window.FCV2Home = {
    render(items, options) {
      context = options;
      render(items, options);
      loadReminders(options);
    }
  };
})();
