(() => {
  const root = document.documentElement;
  const toggle = document.getElementById("theme-toggle");
  const loginPanel = document.getElementById("login-panel");
  const dashboard = document.getElementById("dashboard-content");
  const loginForm = document.getElementById("login-form");
  const loginMessage = document.getElementById("login-message");
  const loginButton = document.getElementById("login-submit");
  const logoutButton = document.getElementById("logout-button");
  const allowed = new Set(["dark", "light"]);
  let saved = "dark";
  try {
    const candidate = window.localStorage.getItem("fc-v2-theme");
    if (allowed.has(candidate)) saved = candidate;
  } catch (_) {}
  root.dataset.theme = saved;
  toggle?.addEventListener("click", () => {
    const next = root.dataset.theme === "dark" ? "light" : "dark";
    root.dataset.theme = next;
    try { window.localStorage.setItem("fc-v2-theme", next); } catch (_) {}
    if (csrfToken) apiRequest("/api/v2/profile", {
      method: "PATCH", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ theme: next })
    }).catch(() => {});
  });

  let csrfToken = "";
  const setView = (authenticated) => {
    loginPanel.hidden = authenticated;
    dashboard.hidden = !authenticated;
    logoutButton.hidden = !authenticated;
  };
  const getCsrf = async () => {
    const response = await fetch("/api/v2/auth/csrf", { credentials: "same-origin" });
    if (!response.ok) throw new Error("Не удалось подготовить безопасное соединение.");
    const data = await response.json();
    csrfToken = data.csrf_token;
  };
  const apiRequest = async (url, options = {}) => {
    const response = await fetch(url, {
      credentials: "same-origin",
      ...options,
      headers: { ...(options.headers || {}), ...(options.method && options.method !== "GET" ? { "X-CSRF-Token": csrfToken } : {}) }
    });
    if (!response.ok) {
      const data = await response.json().catch(() => ({}));
      throw new Error(data.detail || "Не удалось сохранить изменения.");
    }
    return response.status === 204 ? null : response.json();
  };

  const money = (amount) => new Intl.NumberFormat("ru-RU", {
    style: "currency", currency: "RUB", maximumFractionDigits: 2
  }).format(Number(amount || 0));

  let financeCycleForEditor = null;

  const appendFinanceIncomeRow = (container, contributors, entry = {}) => {
    if (!contributors.length) return;
    const row = document.createElement("div");
    row.className = "fc-finance-income-row";
    const member = document.createElement("select");
    member.name = "user_id";
    member.setAttribute("aria-label", "Участник семьи");
    contributors.forEach((person) => {
      const option = document.createElement("option");
      option.value = String(person.user_id);
      option.textContent = person.display_name;
      member.append(option);
    });
    member.value = String(entry.user_id ?? contributors[0].user_id);
    const day = document.createElement("input");
    day.type = "number";
    day.name = "day_of_month";
    day.min = "1";
    day.max = "31";
    day.required = true;
    day.value = entry.day_of_month ?? "";
    day.placeholder = "День";
    day.setAttribute("aria-label", "День поступления");
    const title = document.createElement("input");
    title.type = "text";
    title.name = "title";
    title.maxLength = 80;
    title.required = true;
    title.value = entry.title || "Поступление";
    title.placeholder = "Название";
    title.setAttribute("aria-label", "Название поступления");
    const remove = document.createElement("button");
    remove.type = "button";
    remove.className = "fc-small-button";
    remove.textContent = "Убрать";
    remove.addEventListener("click", () => row.remove());
    row.append(member, day, title, remove);
    container.append(row);
  };

  const renderFinance = (finance, isAdmin = false) => {
    const summary = finance?.summary || {};
    document.getElementById("finance-income").textContent = money(summary.income);
    document.getElementById("finance-expense").textContent = money(summary.expense);
    document.getElementById("finance-balance").textContent = money(summary.balance);
    document.getElementById("finance-personal").textContent = money(summary.personal_expense);
    const period = summary.period || {};
    document.getElementById("finance-period").textContent =
      (period.start_date || "—") + " — " + (period.end_date || "—") +
      (period.status === "closed" ? " · закрыт" : " · открыт");

    const cycle = finance?.cycle || {};
    financeCycleForEditor = cycle;
    const cycleSummary = document.getElementById("finance-cycle-summary");
    const cycleForm = document.getElementById("finance-cycle-form");
    const cycleRows = document.getElementById("finance-income-date-rows");
    const addIncomeDate = document.getElementById("finance-add-income-date");
    const cycleNote = document.getElementById("finance-cycle-note");
    const contributors = cycle.contributors || [];
    const configured = (cycle.income_dates || []).length;
    cycleSummary.replaceChildren();
    const closeDay = document.createElement("p");
    closeDay.textContent = "Период закрывается " + (cycle.close_day || 9) +
      "-го числа. Следующий цикл начинается на следующий день.";
    cycleSummary.append(closeDay);
    contributors.forEach((person) => {
      const line = document.createElement("p");
      const dates = (person.income_dates || []).map((item) =>
        item.day_of_month + " — " + item.title
      );
      line.textContent = person.display_name + ": " + (dates.length ? dates.join("; ") : "даты не заданы");
      cycleSummary.append(line);
    });
    cycleForm.hidden = !isAdmin;
    addIncomeDate.hidden = !isAdmin;
    cycleRows.replaceChildren();
    if (isAdmin) {
      (cycle.income_dates || []).forEach((item) =>
        appendFinanceIncomeRow(cycleRows, contributors, item)
      );
      if (!configured) {
        const hint = document.createElement("p");
        hint.className = "fc-form-hint";
        hint.textContent = "Добавьте даты поступлений членов семьи. Если оставить список пустым, будет использоваться стандартный цикл до 9-го числа.";
        cycleRows.append(hint);
      }
    }
    cycleNote.textContent = "";

    const transactions = document.getElementById("finance-transactions");
    transactions.replaceChildren();
    const rows = summary.transactions || [];
    if (!rows.length) {
      const empty = document.createElement("p");
      empty.className = "fc-list-empty";
      empty.textContent = "Операций пока нет.";
      transactions.append(empty);
    }
    rows.slice(0, 5).forEach((item) => {
      const row = document.createElement("div");
      row.className = "fc-finance-row";
      const label = document.createElement("span");
      label.textContent = item.category + (item.comment ? " · " + item.comment : "");
      const amount = document.createElement("strong");
      amount.textContent = (item.entry_type === "income" ? "+" : "−") + money(item.amount);
      amount.className = item.entry_type === "income" ? "is-income" : "is-expense";
      row.append(label, amount);
      transactions.append(row);
    });

    const accounts = document.getElementById("finance-accounts");
    accounts.replaceChildren();
    const accountItems = finance?.accounts?.items || [];
    if (!accountItems.length) {
      const empty = document.createElement("p");
      empty.className = "fc-list-empty";
      empty.textContent = "Фондов пока нет.";
      accounts.append(empty);
    }
    accountItems.forEach((account) => {
      const row = document.createElement("div");
      row.className = "fc-finance-account-row";
      const name = document.createElement("strong");
      name.textContent = account.name;
      const balance = document.createElement("span");
      balance.textContent = money(account.balance) + (account.target_amount ? " / " + money(account.target_amount) : "");
      const amount = document.createElement("input");
      amount.type = "number"; amount.min = "0.01"; amount.step = "0.01";
      amount.placeholder = "Сумма"; amount.setAttribute("aria-label", "Сумма для " + account.name);
      const add = document.createElement("button");
      add.type = "button"; add.textContent = "+";
      const subtract = document.createElement("button");
      subtract.type = "button"; subtract.textContent = "−";
      const adjust = async (action, button) => {
        if (!(Number(amount.value) > 0)) { amount.focus(); return; }
        button.disabled = true;
        try {
          await apiRequest("/api/v2/finance/accounts/" + account.id + "/adjust", {
            method: "POST", headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ action, amount: Number(amount.value), comment: "" })
          });
          await showDashboard();
        } catch (error) {
          document.getElementById("dashboard-note").textContent = error.message;
        } finally { button.disabled = false; }
      };
      add.addEventListener("click", () => adjust("add", add));
      subtract.addEventListener("click", () => adjust("subtract", subtract));
      row.append(name, balance, amount, add, subtract);
      accounts.append(row);
    });

    const mandatory = document.getElementById("finance-mandatory");
    mandatory.replaceChildren();
    const mandatoryItems = finance?.mandatory?.items || [];
    const paidIds = new Set((finance?.mandatoryRuns?.items || []).map((run) => run.mandatory_payment_id));
    if (!mandatoryItems.length) {
      const empty = document.createElement("p");
      empty.className = "fc-list-empty";
      empty.textContent = "Обязательных платежей пока нет.";
      mandatory.append(empty);
    }
    mandatoryItems.forEach((payment) => {
      const row = document.createElement("div");
      row.className = "fc-finance-row";
      const label = document.createElement("span");
      label.textContent = payment.title + " · до " + payment.due_day + " числа · " + money(payment.expected_amount);
      const button = document.createElement("button");
      button.type = "button";
      button.className = "fc-small-button";
      button.textContent = paidIds.has(payment.id) ? "Оплачено" : "Оплатить";
      button.disabled = paidIds.has(payment.id);
      button.addEventListener("click", async () => {
        button.disabled = true;
        try {
          await apiRequest("/api/v2/finance/mandatory/" + payment.id + "/pay", { method: "POST" });
          await showDashboard();
        } catch (error) {
          document.getElementById("dashboard-note").textContent = error.message;
          button.disabled = false;
        }
      });
      row.append(label, button);
      mandatory.append(row);
    });
  };

  const renderTodayPriorities = (snapshot) => {
    const list = document.getElementById("today-priority-list");
    const count = document.getElementById("today-priority-count");
    if (!list || !count) return;
    list.replaceChildren();
    const today = snapshot.date || "";
    const items = [];
    (snapshot.tasks?.items || []).forEach((task) => {
      if (!task.is_completed && String(task.starts_at || "").slice(0, 10) === today) {
        items.push({ kind: "task", title: task.title, detail: "Задача", time: task.starts_at || "" });
      }
    });
    (snapshot.calendar_events || []).forEach((event) => {
      if (String(event.starts_at || "").slice(0, 10) === today) {
        items.push({ kind: "event", title: event.title, detail: "Событие", time: event.starts_at || "" });
      }
    });
    (snapshot.birthdays?.items || []).forEach((birthday) => {
      if (Number(birthday.days_until) === 0) {
        items.push({ kind: "birthday", title: birthday.person_name, detail: "День рождения", time: "" });
      }
    });
    items.sort((a, b) => {
      if (!a.time) return b.time ? -1 : 0;
      if (!b.time) return 1;
      return a.time.localeCompare(b.time);
    });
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
      const time = item.time ? new Date(item.time).toLocaleTimeString("ru-RU", {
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

  const renderDashboard = (snapshot) => {
    renderTodayPriorities(snapshot);
    renderFinance(snapshot.finance || {}, Boolean(snapshot.family?.is_admin));
    document.getElementById("task-open-count").textContent = snapshot.tasks?.open ?? 0;
    document.getElementById("task-done-count").textContent = snapshot.tasks?.completed ?? 0;

    const tasksList = document.getElementById("tasks-list");
    tasksList.replaceChildren();
    const tasks = snapshot.tasks?.items || [];
    if (!tasks.length) {
      const empty = document.createElement("p");
      empty.className = "fc-list-empty";
      empty.textContent = "Открытых задач пока нет.";
      tasksList.append(empty);
    }
    tasks.slice(0, 8).forEach((task) => {
      const row = document.createElement("label");
      row.className = "fc-data-row";
      const checkbox = document.createElement("input");
      checkbox.type = "checkbox";
      checkbox.checked = Boolean(task.is_completed);
      checkbox.addEventListener("change", async () => {
        checkbox.disabled = true;
        try {
          await apiRequest("/api/v2/tasks/" + task.id, {
            method: "PATCH",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ is_completed: checkbox.checked })
          });
          await showDashboard();
        } catch (error) {
          checkbox.checked = !checkbox.checked;
          document.getElementById("dashboard-note").textContent = error.message;
          checkbox.disabled = false;
        }
      });
      const title = document.createElement("span");
      title.textContent = task.title;
      row.append(checkbox, title);
      tasksList.append(row);
    });

    const shoppingList = document.getElementById("shopping-list");
    shoppingList.replaceChildren();
    const shoppingItems = snapshot.shopping?.items || [];
    const shoppingCount = document.getElementById("shopping-count");
    shoppingCount.textContent = (snapshot.shopping?.active_count ?? 0) + " товаров";
    if (!shoppingItems.length) {
      const empty = document.createElement("p");
      empty.className = "fc-list-empty";
      empty.textContent = "Список пока пуст.";
      shoppingList.append(empty);
    }
    shoppingItems.slice(0, 8).forEach((item) => {
      const row = document.createElement("label");
      row.className = "fc-data-row fc-shopping-row";
      const checkbox = document.createElement("input");
      checkbox.type = "checkbox";
      checkbox.checked = Boolean(item.is_purchased);
      checkbox.addEventListener("change", async () => {
        checkbox.disabled = true;
        try {
          await apiRequest("/api/v2/shopping/items/" + item.id, {
            method: "PATCH",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ is_purchased: checkbox.checked })
          });
          await showDashboard();
        } catch (error) {
          checkbox.checked = !checkbox.checked;
          document.getElementById("dashboard-note").textContent = error.message;
          checkbox.disabled = false;
        }
      });
      const copy = document.createElement("span");
      copy.className = "fc-shopping-copy";
      const title = document.createElement("strong");
      title.textContent = item.title;
      const meta = document.createElement("small");
      meta.textContent = [item.quantity, item.store_name].filter(Boolean).join(" · ");
      copy.append(title, meta);
      row.append(checkbox, copy);
      shoppingList.append(row);
    });

    const mealData = snapshot.meals || {};
    const dayNames = ["Понедельник", "Вторник", "Среда", "Четверг", "Пятница", "Суббота", "Воскресенье"];
    const mealNames = { breakfast: "З", lunch: "О", dinner: "У" };
    const weekList = document.getElementById("meal-week-list");
    weekList.replaceChildren();
    const weekItems = mealData.week || [];
    const recipeMap = new Map((mealData.recipes || []).map((recipe) => [String(recipe.id), recipe]));
    for (let day = 0; day < 7; day += 1) {
      const row = document.createElement("div");
      row.className = "fc-meal-day";
      const dayTitle = document.createElement("strong");
      dayTitle.textContent = dayNames[day];
      const slots = document.createElement("div");
      slots.className = "fc-meal-day-slots";
      ["breakfast", "lunch", "dinner"].forEach((mealType) => {
        const slot = weekItems.find((item) => item.day_index === day && item.meal_type === mealType);
        const value = slot?.recipe_title || slot?.custom_title || "";
        const item = document.createElement("span");
        item.className = "fc-meal-slot" + (value ? " is-filled" : "");
        item.textContent = mealNames[mealType] + ": " + (value || "—");
        item.title = (mealType === "breakfast" ? "Завтрак" : mealType === "lunch" ? "Обед" : "Ужин") + (value ? ": " + value : ": не заполнено");
        slots.append(item);
      });
      row.append(dayTitle, slots);
      weekList.append(row);
    }
    const fillRecipeSelect = (selectId) => {
      const select = document.getElementById(selectId);
      const selected = select.value;
      select.replaceChildren();
      const empty = document.createElement("option");
      empty.value = "";
      empty.textContent = "Выбрать рецепт";
      select.append(empty);
      (mealData.recipes || []).forEach((recipe) => {
        const option = document.createElement("option");
        option.value = String(recipe.id);
        option.textContent = recipe.title;
        select.append(option);
      });
      if (recipeMap.has(selected)) select.value = selected;
    };
    fillRecipeSelect("meal-recipe-select");
    fillRecipeSelect("dated-recipe-select");
    const recipeList = document.getElementById("recipe-list");
    recipeList.replaceChildren();
    const recipes = mealData.recipes || [];
    if (!recipes.length) {
      const empty = document.createElement("p");
      empty.className = "fc-list-empty";
      empty.textContent = "Рецептов пока нет.";
      recipeList.append(empty);
    }
    recipes.forEach((recipe) => {
      const row = document.createElement("div");
      row.className = "fc-data-row";
      const copy = document.createElement("span");
      copy.className = "fc-shopping-copy";
      const title = document.createElement("strong");
      title.textContent = recipe.title;
      const meta = document.createElement("small");
      meta.textContent = [recipe.category, recipe.ingredients].filter(Boolean).join(" · ");
      copy.append(title, meta);
      const add = document.createElement("button");
      add.type = "button";
      add.className = "fc-text-button";
      add.textContent = "В покупки";
      add.addEventListener("click", async () => {
        add.disabled = true;
        try {
          const result = await apiRequest("/api/v2/recipes/" + recipe.id + "/add-to-shopping", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({})
          });
          const note = document.getElementById("dashboard-note");
          note.textContent = result.created_count
            ? "Добавлено в покупки: " + result.created_count + (result.skipped_count ? ", уже есть: " + result.skipped_count : "") + "."
            : "Все ингредиенты этого рецепта уже есть в списке покупок.";
          await showDashboard();
        } catch (error) {
          document.getElementById("dashboard-note").textContent = error.message;
        } finally {
          add.disabled = false;
        }
      });
      row.append(copy, add);
      recipeList.append(row);

      const ingredientTools = document.createElement("details");
      ingredientTools.className = "fc-recipe-select";
      const ingredientSummary = document.createElement("summary");
      ingredientSummary.textContent = "Выбрать ингредиенты";
      const ingredientForm = document.createElement("form");
      ingredientForm.className = "fc-recipe-ingredients";
      const ingredientNames = (recipe.ingredients || "").split(/[\n;,]+/).map((value) => value.trim()).filter(Boolean);
      const uniqueIngredients = [...new Map(ingredientNames.map((value) => [value.toLocaleLowerCase("ru-RU"), value])).values()];
      uniqueIngredients.forEach((ingredient) => {
        const label = document.createElement("label");
        label.className = "fc-check-line";
        const checkbox = document.createElement("input");
        checkbox.type = "checkbox";
        checkbox.name = "ingredient";
        checkbox.value = ingredient;
        checkbox.checked = true;
        label.append(checkbox, document.createTextNode(" " + ingredient));
        ingredientForm.append(label);
      });
      const storeInput = document.createElement("input");
      storeInput.name = "store_name";
      storeInput.maxLength = 100;
      storeInput.placeholder = "Магазин (необязательно)";
      ingredientForm.append(storeInput);
      const selectedButton = document.createElement("button");
      selectedButton.type = "submit";
      selectedButton.className = "fc-small-button";
      selectedButton.textContent = "Добавить выбранное";
      ingredientForm.append(selectedButton);
      ingredientForm.addEventListener("submit", async (event) => {
        event.preventDefault();
        const selected = [...ingredientForm.querySelectorAll('input[name="ingredient"]:checked')].map((input) => input.value);
        if (!selected.length) {
          document.getElementById("dashboard-note").textContent = "Выберите хотя бы один ингредиент.";
          return;
        }
        selectedButton.disabled = true;
        try {
          const result = await apiRequest("/api/v2/recipes/" + recipe.id + "/add-to-shopping", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ selected_ingredients: selected, store_name: storeInput.value })
          });
          document.getElementById("dashboard-note").textContent =
            "Добавлено: " + result.created_count + ", уже было в списке: " + result.skipped_count + ".";
          await showDashboard();
        } catch (error) {
          document.getElementById("dashboard-note").textContent = error.message;
        } finally {
          selectedButton.disabled = false;
        }
      });
      ingredientTools.append(ingredientSummary, ingredientForm);
      recipeList.append(ingredientTools);

      if (recipe.owner_id === snapshot.current_user_id) {
        const tools = document.createElement("details");
        tools.className = "fc-recipe-edit";
        const summary = document.createElement("summary");
        summary.textContent = "Изменить рецепт";
        const editForm = document.createElement("form");
        editForm.className = "fc-meal-form";
        const field = (name, value, placeholder, multiline = false) => {
          const control = document.createElement(multiline ? "textarea" : "input");
          control.name = name;
          control.value = value || "";
          control.placeholder = placeholder;
          if (multiline) control.rows = 3;
          else control.maxLength = name === "title" ? 200 : 80;
          return control;
        };
        const titleInput = field("title", recipe.title, "Название", false);
        titleInput.required = true;
        const categoryInput = field("category", recipe.category, "Категория", false);
        const ingredientsInput = field("ingredients", recipe.ingredients, "Ингредиенты", true);
        ingredientsInput.required = true;
        const instructionsInput = field("instructions", recipe.instructions, "Приготовление", true);
        const sharedLabel = document.createElement("label");
        sharedLabel.className = "fc-check-line";
        const sharedInput = document.createElement("input");
        sharedInput.type = "checkbox";
        sharedInput.name = "is_shared";
        sharedInput.checked = Boolean(recipe.is_shared);
        sharedLabel.append(sharedInput, document.createTextNode(" Общий рецепт семьи"));
        const actions = document.createElement("div");
        actions.className = "fc-recipe-actions";
        const save = document.createElement("button");
        save.type = "submit";
        save.className = "fc-small-button";
        save.textContent = "Сохранить";
        const remove = document.createElement("button");
        remove.type = "button";
        remove.className = "fc-text-button";
        remove.textContent = "Удалить";
        remove.setAttribute("aria-label", "Удалить рецепт " + recipe.title);
        actions.append(save, remove);
        editForm.append(titleInput, categoryInput, ingredientsInput, instructionsInput, sharedLabel, actions);
        editForm.addEventListener("submit", async (event) => {
          event.preventDefault();
          save.disabled = true;
          try {
            await apiRequest("/api/v2/recipes/" + recipe.id, {
              method: "PATCH",
              headers: { "Content-Type": "application/json" },
              body: JSON.stringify({
                title: titleInput.value,
                category: categoryInput.value || "Другое",
                ingredients: ingredientsInput.value,
                instructions: instructionsInput.value,
                is_shared: sharedInput.checked
              })
            });
            await showDashboard();
          } catch (error) {
            document.getElementById("dashboard-note").textContent = error.message;
          } finally {
            save.disabled = false;
          }
        });
        remove.addEventListener("click", async () => {
          if (!window.confirm("Удалить рецепт «" + recipe.title + "»?")) return;
          remove.disabled = true;
          try {
            await apiRequest("/api/v2/recipes/" + recipe.id, { method: "DELETE" });
            await showDashboard();
          } catch (error) {
            document.getElementById("dashboard-note").textContent = error.message;
            remove.disabled = false;
          }
        });
        tools.append(summary, editForm);
        recipeList.append(tools);
      }
    });
    const datedList = document.getElementById("dated-meals-list");
    datedList.replaceChildren();
    (mealData.dated || []).slice(0, 8).forEach((item) => {
      const row = document.createElement("div");
      row.className = "fc-dated-meal-row";
      const date = document.createElement("span");
      date.textContent = new Date(item.plan_date + "T12:00:00").toLocaleDateString("ru-RU", { day: "numeric", month: "short" });
      const title = document.createElement("strong");
      title.textContent = item.recipe_title || item.custom_title || "Блюдо";
      const remove = document.createElement("button");
      remove.type = "button";
      remove.className = "fc-text-button";
      remove.textContent = "×";
      remove.setAttribute("aria-label", "Удалить блюдо");
      remove.addEventListener("click", async () => {
        remove.disabled = true;
        try {
          await apiRequest("/api/v2/meals/dated/" + item.plan_date + "/" + item.meal_type, { method: "DELETE" });
          await showDashboard();
        } catch (error) {
          document.getElementById("dashboard-note").textContent = error.message;
          remove.disabled = false;
        }
      });
      row.append(date, title, remove);
      datedList.append(row);
    });

    const birthdaysList = document.getElementById("birthdays-list");
    birthdaysList.replaceChildren();
    const birthdays = snapshot.birthdays?.items || [];
    if (!birthdays.length) {
      const empty = document.createElement("p");
      empty.className = "fc-list-empty";
      empty.textContent = "Пока нет дней рождения.";
      birthdaysList.append(empty);
    }
    birthdays.slice(0, 8).forEach((item) => {
      const row = document.createElement("div");
      row.className = "fc-birthday-row";
      const copy = document.createElement("div");
      copy.className = "fc-birthday-copy";
      const name = document.createElement("strong");
      name.textContent = item.person_name;
      const date = document.createElement("small");
      date.textContent = new Date(item.next_date + "T12:00:00").toLocaleDateString("ru-RU", {
        day: "numeric", month: "long"
      });
      copy.append(name, date);
      if (item.gift_ideas) {
        const gifts = document.createElement("small");
        gifts.textContent = "Идеи подарков: " + item.gift_ideas;
        copy.append(gifts);
      }
      const actions = document.createElement("div");
      actions.className = "fc-birthday-actions";
      if (item.is_owner || snapshot.family?.is_admin) {
        const edit = document.createElement("button");
        edit.type = "button";
        edit.className = "fc-small-button";
        edit.textContent = "Изменить";
        edit.addEventListener("click", () => {
          const form = document.getElementById("birthday-form");
          form.elements.birthday_id.value = item.id;
          form.elements.person_name.value = item.person_name;
          form.elements.birth_date.value = item.birth_date;
          form.elements.gift_ideas.value = item.gift_ideas || "";
          form.elements.is_shared.checked = Boolean(item.is_shared);
          form.closest("details").open = true;
          form.querySelector("button[type=submit]").textContent = "Сохранить изменения";
        });
        const remove = document.createElement("button");
        remove.type = "button";
        remove.className = "fc-small-button";
        remove.textContent = "Удалить";
        remove.addEventListener("click", async () => {
          remove.disabled = true;
          try {
            await apiRequest("/api/v2/birthdays/" + item.id, { method: "DELETE" });
            await showDashboard();
          } catch (error) {
            document.getElementById("dashboard-note").textContent = error.message;
            remove.disabled = false;
          }
        });
        actions.append(edit, remove);
      }
      const countdown = document.createElement("span");
      countdown.className = "fc-birthday-count";
      countdown.textContent = item.days_until === 0 ? "Сегодня" : "через " + item.days_until + " дн.";
      row.append(copy, countdown, actions);
      birthdaysList.append(row);
    });

    window.FamilyCenterCalendar?.render({ snapshot, apiRequest, refreshDashboard: showDashboard });
  };

  let selectedCalendarDate = "";
  const localDateString = (value) => {
    const pad = (part) => String(part).padStart(2, "0");
    return value.getFullYear() + "-" + pad(value.getMonth() + 1) + "-" + pad(value.getDate());
  };
  const shiftCalendarDate = (days) => {
    if (!selectedCalendarDate) selectedCalendarDate = localDateString(new Date());
    const next = new Date(selectedCalendarDate + "T12:00:00");
    next.setDate(next.getDate() + days);
    selectedCalendarDate = localDateString(next);
    showDashboard().catch((error) => {
      document.getElementById("dashboard-note").textContent = error.message;
    });
  };

  let settingsController = null;

  const showDashboard = async () => {
    const response = await fetch("/api/v2/dashboard/snapshot", { credentials: "same-origin" });
    if (!response.ok) throw new Error("Сессия завершена. Войдите снова.");
    const snapshot = await response.json();
    const currentDate = snapshot.date || localDateString(new Date());
    if (!selectedCalendarDate) selectedCalendarDate = currentDate;
    const agendaStart = new Date(selectedCalendarDate + "T00:00:00");
    const agendaEnd = new Date(selectedCalendarDate + "T23:59:59");
    const calendarDateInput = document.getElementById("calendar-date");
    if (calendarDateInput && calendarDateInput.value !== selectedCalendarDate) {
      calendarDateInput.value = selectedCalendarDate;
    }
    const formatLocalDateTime = (value) => {
      const pad = (part) => String(part).padStart(2, "0");
      return value.getFullYear() + "-" + pad(value.getMonth() + 1) + "-" +
        pad(value.getDate()) + "T" + pad(value.getHours()) + ":" + pad(value.getMinutes()) + ":" +
        pad(value.getSeconds());
    };
    const agendaQuery = "?from_at=" + encodeURIComponent(formatLocalDateTime(agendaStart)) +
      "&to_at=" + encodeURIComponent(formatLocalDateTime(agendaEnd));
    const [financeSummary, financeAccounts, financeMandatory, financeRuns, calendarAgenda, financeCycle] = await Promise.all([
      apiRequest("/api/v2/finance/summary").catch(() => ({})),
      apiRequest("/api/v2/finance/accounts").catch(() => ({ items: [] })),
      apiRequest("/api/v2/finance/mandatory").catch(() => ({ items: [] })),
      apiRequest("/api/v2/finance/mandatory/runs").catch(() => ({ items: [] })),
      apiRequest("/api/v2/calendar/events/agenda" + agendaQuery).catch(() => null),
      apiRequest("/api/v2/finance/cycle").catch(() => ({}))
    ]);
    snapshot.finance = { summary: financeSummary, accounts: financeAccounts,
      mandatory: financeMandatory, mandatoryRuns: financeRuns, cycle: financeCycle };
    snapshot.calendar_agenda = calendarAgenda;
    const title = document.getElementById("today-title");
    if (snapshot.family?.name) title.textContent = "Сегодня · " + snapshot.family.name;
    renderDashboard(snapshot);
    if (settingsController) {
      await settingsController.load().catch((error) => {
        document.getElementById("dashboard-note").textContent = error.message;
      });
    }
    setView(true);
  };

  document.getElementById("calendar-date")?.addEventListener("change", (event) => {
    if (!event.target.value) return;
    selectedCalendarDate = event.target.value;
    showDashboard().catch((error) => {
      document.getElementById("dashboard-note").textContent = error.message;
    });
  });
  document.getElementById("calendar-prev")?.addEventListener("click", () => shiftCalendarDate(-1));
  document.getElementById("calendar-next")?.addEventListener("click", () => shiftCalendarDate(1));
  document.getElementById("calendar-today")?.addEventListener("click", () => {
    selectedCalendarDate = "";
    showDashboard().catch((error) => {
      document.getElementById("dashboard-note").textContent = error.message;
    });
  });

  settingsController = window.FamilyCenterSettings?.init({
    apiRequest, refreshDashboard: showDashboard, root
  });

  (async () => {
    try {
      await getCsrf();
      const response = await fetch("/api/v2/auth/me", { credentials: "same-origin" });
      if (response.ok) await showDashboard();
      else setView(false);
    } catch (error) {
      setView(false);
      loginMessage.textContent = error.message || "Не удалось подключиться.";
    }
  })();

  const registrationForm = document.getElementById("registration-form");
  const registrationMessage = document.getElementById("registration-message");
  document.getElementById("show-registration")?.addEventListener("click", () => {
    loginForm.hidden = true;
    document.getElementById("show-registration").hidden = true;
    registrationForm.hidden = false;
    document.getElementById("login-title").textContent = "Создать аккаунт";
    registrationMessage.textContent = "";
  });
  document.getElementById("show-login")?.addEventListener("click", () => {
    registrationForm.hidden = true;
    document.getElementById("show-registration").hidden = false;
    loginForm.hidden = false;
    document.getElementById("login-title").textContent = "Войти в Family Center";
    loginMessage.textContent = "";
  });
  registrationForm?.addEventListener("submit", async (event) => {
    event.preventDefault();
    const button = document.getElementById("register-submit");
    button.disabled = true;
    registrationMessage.textContent = "";
    try {
      if (!csrfToken) await getCsrf();
      const values = new FormData(registrationForm);
      const response = await fetch("/api/v2/auth/register", {
        method: "POST",
        credentials: "same-origin",
        headers: { "Content-Type": "application/json", "X-CSRF-Token": csrfToken },
        body: JSON.stringify({
          display_name: values.get("display_name"),
          username: values.get("username"),
          password: values.get("password")
        })
      });
      if (!response.ok) {
        const data = await response.json().catch(() => ({}));
        throw new Error(data.detail || "Не удалось создать аккаунт.");
      }
      registrationForm.reset();
      await showDashboard();
      document.getElementById("dashboard-note").textContent =
        "Аккаунт создан. Следующий шаг — создать семейное пространство или присоединиться по приглашению.";
    } catch (error) {
      registrationMessage.textContent = error.message || "Не удалось создать аккаунт.";
    } finally { button.disabled = false; }
  });

  loginForm?.addEventListener("submit", async (event) => {
    event.preventDefault();
    loginButton.disabled = true;
    loginMessage.textContent = "";
    try {
      if (!csrfToken) await getCsrf();
      const form = new FormData(loginForm);
      const response = await fetch("/api/v2/auth/login", {
        method: "POST",
        credentials: "same-origin",
        headers: { "Content-Type": "application/json", "X-CSRF-Token": csrfToken },
        body: JSON.stringify({ username: form.get("username"), password: form.get("password") })
      });
      if (!response.ok) {
        const data = await response.json().catch(() => ({}));
        throw new Error(data.detail || "Неверный логин или пароль.");
      }
      loginForm.reset();
      await showDashboard();
    } catch (error) {
      loginMessage.textContent = error.message || "Не удалось выполнить вход.";
    } finally {
      loginButton.disabled = false;
    }
  });

  document.getElementById("finance-add-income-date")?.addEventListener("click", () => {
    const rows = document.getElementById("finance-income-date-rows");
    const contributors = financeCycleForEditor?.contributors || [];
    appendFinanceIncomeRow(rows, contributors);
    rows.querySelector(".fc-finance-income-row:last-child input[name='day_of_month']")?.focus();
  });

  document.getElementById("finance-cycle-form")?.addEventListener("submit", async (event) => {
    event.preventDefault();
    const form = event.currentTarget;
    const button = form.querySelector("button[type='submit']");
    const rows = [...form.querySelectorAll(".fc-finance-income-row")];
    const incomeDates = rows.map((row) => ({
      user_id: Number(row.querySelector("[name='user_id']").value),
      day_of_month: Number(row.querySelector("[name='day_of_month']").value),
      title: row.querySelector("[name='title']").value.trim()
    }));
    if (incomeDates.some((item) => !item.user_id || !item.day_of_month || !item.title)) {
      document.getElementById("finance-cycle-note").textContent = "Заполните участника, день и название каждого поступления.";
      return;
    }
    button.disabled = true;
    try {
      await apiRequest("/api/v2/finance/cycle", {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ income_dates: incomeDates })
      });
      document.getElementById("finance-cycle-note").textContent = "Даты сохранены.";
      await showDashboard();
    } catch (error) {
      document.getElementById("finance-cycle-note").textContent = error.message;
    } finally {
      button.disabled = false;
    }
  });

  document.getElementById("quick-finance-form")?.addEventListener("submit", async (event) => {
    event.preventDefault();
    const form = event.currentTarget;
    const values = new FormData(form);
    const button = form.querySelector("button");
    button.disabled = true;
    try {
      await apiRequest("/api/v2/finance/transactions", {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          entry_type: values.get("entry_type"), category: values.get("category"),
          amount: Number(values.get("amount")), comment: values.get("comment") || "",
          is_personal: values.get("is_personal") === "on"
        })
      });
      form.reset();
      await showDashboard();
    } catch (error) {
      document.getElementById("dashboard-note").textContent = error.message;
    } finally { button.disabled = false; }
  });

  document.getElementById("quick-finance-account-form")?.addEventListener("submit", async (event) => {
    event.preventDefault();
    const form = event.currentTarget;
    const values = new FormData(form);
    const button = form.querySelector("button");
    button.disabled = true;
    try {
      await apiRequest("/api/v2/finance/accounts", {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          name: values.get("name"), target_amount: Number(values.get("target_amount") || 0),
          is_shared: values.get("is_shared") === "on"
        })
      });
      form.reset();
      await showDashboard();
    } catch (error) {
      document.getElementById("dashboard-note").textContent = error.message;
    } finally { button.disabled = false; }
  });

  document.getElementById("quick-finance-mandatory-form")?.addEventListener("submit", async (event) => {
    event.preventDefault();
    const form = event.currentTarget;
    const values = new FormData(form);
    const button = form.querySelector("button");
    button.disabled = true;
    try {
      await apiRequest("/api/v2/finance/mandatory", {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          title: values.get("title"), expected_amount: Number(values.get("expected_amount")),
          due_day: Number(values.get("due_day") || 1), category: values.get("category") || "Обязательные платежи",
          is_shared: values.get("is_shared") === "on"
        })
      });
      form.reset();
      await showDashboard();
    } catch (error) {
      document.getElementById("dashboard-note").textContent = error.message;
    } finally { button.disabled = false; }
  });

  document.getElementById("quick-task-form")?.addEventListener("submit", async (event) => {
    event.preventDefault();
    const form = event.currentTarget;
    const input = form.elements.title;
    const button = form.querySelector("button");
    button.disabled = true;
    try {
      await apiRequest("/api/v2/tasks", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ title: input.value })
      });
      form.reset();
      await showDashboard();
    } catch (error) {
      document.getElementById("dashboard-note").textContent = error.message;
    } finally {
      button.disabled = false;
    }
  });

  const historyToggle = document.getElementById("shopping-history-toggle");
  const historyList = document.getElementById("shopping-history-list");
  historyToggle?.addEventListener("click", async () => {
    const opening = historyList.hidden;
    historyList.hidden = !opening;
    historyToggle.setAttribute("aria-expanded", String(opening));
    historyToggle.textContent = opening ? "Скрыть историю покупок" : "История покупок";
    if (!opening) return;
    historyList.replaceChildren();
    const loading = document.createElement("p");
    loading.className = "fc-list-empty";
    loading.textContent = "Загружаем историю…";
    historyList.append(loading);
    try {
      const result = await apiRequest("/api/v2/shopping/items/history?limit=30");
      historyList.replaceChildren();
      if (!result.items.length) {
        const empty = document.createElement("p");
        empty.className = "fc-list-empty";
        empty.textContent = "Покупок пока нет.";
        historyList.append(empty);
        return;
      }
      result.items.forEach((entry) => {
        const row = document.createElement("div");
        row.className = "fc-data-row fc-shopping-history-row";
        const copy = document.createElement("span");
        copy.className = "fc-shopping-copy";
        const title = document.createElement("strong");
        title.textContent = entry.title;
        const meta = document.createElement("small");
        const purchasedDate = entry.purchased_at
          ? new Date(entry.purchased_at).toLocaleDateString("ru-RU")
          : "";
        meta.textContent = [entry.quantity, entry.store_name, purchasedDate].filter(Boolean).join(" · ");
        copy.append(title, meta);
        const restore = document.createElement("button");
        restore.type = "button";
        restore.className = "fc-small-button";
        restore.textContent = "Вернуть";
        restore.addEventListener("click", async () => {
          restore.disabled = true;
          try {
            await apiRequest("/api/v2/shopping/items/" + entry.id, {
              method: "PATCH",
              headers: { "Content-Type": "application/json" },
              body: JSON.stringify({ is_purchased: false })
            });
            historyList.hidden = true;
            historyToggle.click();
            await showDashboard();
          } catch (error) {
            document.getElementById("dashboard-note").textContent = error.message;
            restore.disabled = false;
          }
        });
        row.append(copy, restore);
        historyList.append(row);
      });
      if (result.total > result.items.length) {
        const more = document.createElement("p");
        more.className = "fc-list-empty";
        more.textContent = "Показаны последние 30 из " + result.total + " покупок.";
        historyList.append(more);
      }
    } catch (error) {
      historyList.replaceChildren();
      const failed = document.createElement("p");
      failed.className = "fc-list-empty";
      failed.textContent = error.message;
      historyList.append(failed);
    }
  });

  document.getElementById("quick-shopping-form")?.addEventListener("submit", async (event) => {
    event.preventDefault();
    const form = event.currentTarget;
    const values = new FormData(form);
    const button = form.querySelector("button");
    button.disabled = true;
    try {
      await apiRequest("/api/v2/shopping/items", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          title: values.get("title"),
          store_name: values.get("store_name") || ""
        })
      });
      form.reset();
      await showDashboard();
    } catch (error) {
      document.getElementById("dashboard-note").textContent = error.message;
    } finally {
      button.disabled = false;
    }
  });

  document.getElementById("quick-recipe-form")?.addEventListener("submit", async (event) => {
    event.preventDefault();
    const form = event.currentTarget;
    const values = new FormData(form);
    const button = form.querySelector("button");
    button.disabled = true;
    try {
      await apiRequest("/api/v2/recipes", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          title: values.get("title"),
          category: values.get("category") || "Другое",
          ingredients: values.get("ingredients"),
          instructions: values.get("instructions") || "",
          is_shared: values.get("is_shared") === "on"
        })
      });
      form.reset();
      await showDashboard();
    } catch (error) {
      document.getElementById("dashboard-note").textContent = error.message;
    } finally {
      button.disabled = false;
    }
  });

  document.getElementById("quick-meal-form")?.addEventListener("submit", async (event) => {
    event.preventDefault();
    const form = event.currentTarget;
    const values = new FormData(form);
    const button = form.querySelector("button");
    const recipeId = values.get("recipe_id");
    button.disabled = true;
    try {
      await apiRequest("/api/v2/meals/week/" + values.get("day_index") + "/" + values.get("meal_type"), {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          recipe_id: recipeId ? Number(recipeId) : null,
          custom_title: values.get("custom_title") || ""
        })
      });
      form.reset();
      await showDashboard();
    } catch (error) {
      document.getElementById("dashboard-note").textContent = error.message;
    } finally {
      button.disabled = false;
    }
  });

  document.getElementById("quick-dated-meal-form")?.addEventListener("submit", async (event) => {
    event.preventDefault();
    const form = event.currentTarget;
    const values = new FormData(form);
    const button = form.querySelector("button");
    const recipeId = values.get("recipe_id");
    button.disabled = true;
    try {
      await apiRequest("/api/v2/meals/dated/" + values.get("plan_date") + "/" + values.get("meal_type"), {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          recipe_id: recipeId ? Number(recipeId) : null,
          custom_title: values.get("custom_title") || ""
        })
      });
      form.reset();
      await showDashboard();
    } catch (error) {
      document.getElementById("dashboard-note").textContent = error.message;
    } finally {
      button.disabled = false;
    }
  });

  document.getElementById("weekly-menu-shopping-form")?.addEventListener("submit", async (event) => {
    event.preventDefault();
    const form = event.currentTarget;
    const values = new FormData(form);
    const button = form.querySelector('button[type="submit"]');
    button.disabled = true;
    try {
      const result = await apiRequest("/api/v2/meals/week/add-to-shopping", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ store_name: values.get("store_name") || "" })
      });
      document.getElementById("dashboard-note").textContent =
        "Из недельного меню добавлено: " + result.created_count
        + ". Уже было в списке: " + result.skipped_count + ".";
      await showDashboard();
    } catch (error) {
      document.getElementById("dashboard-note").textContent = error.message;
    } finally {
      button.disabled = false;
    }
  });

  document.getElementById("dated-menu-shopping-form")?.addEventListener("submit", async (event) => {
    event.preventDefault();
    const form = event.currentTarget;
    const values = new FormData(form);
    const button = form.querySelector('button[type="submit"]');
    button.disabled = true;
    try {
      const result = await apiRequest("/api/v2/meals/dated/add-to-shopping", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          from_date: values.get("from_date"),
          to_date: values.get("to_date"),
          store_name: values.get("store_name") || ""
        })
      });
      const note = document.getElementById("dashboard-note");
      note.textContent = "В список добавлено: " + result.created_count
        + ". Уже было в списке: " + result.skipped_count + ".";
      await showDashboard();
    } catch (error) {
      document.getElementById("dashboard-note").textContent = error.message;
    } finally {
      button.disabled = false;
    }
  });

  document.getElementById("birthday-form")?.addEventListener("submit", async (event) => {
    event.preventDefault();
    const form = event.currentTarget;
    const values = new FormData(form);
    const button = form.querySelector("button");
    const id = values.get("birthday_id");
    button.disabled = true;
    try {
      await apiRequest(id ? "/api/v2/birthdays/" + id : "/api/v2/birthdays", {
        method: id ? "PATCH" : "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          person_name: values.get("person_name"),
          birth_date: values.get("birth_date"),
          gift_ideas: values.get("gift_ideas") || "",
          is_shared: values.get("is_shared") === "on"
        })
      });
      form.reset();
      form.elements.birthday_id.value = "";
      form.elements.is_shared.checked = true;
      button.textContent = "Сохранить";
      await showDashboard();
    } catch (error) {
      document.getElementById("dashboard-note").textContent = error.message;
    } finally { button.disabled = false; }
  });

  document.getElementById("quick-event-form")?.addEventListener("submit", async (event) => {
    event.preventDefault();
    const form = event.currentTarget;
    const values = new FormData(form);
    const button = form.querySelector("button");
    button.disabled = true;
    try {
      await apiRequest("/api/v2/calendar/events", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          title: values.get("title"),
          starts_at: values.get("starts_at"),
          repeat_interval: values.get("repeat_interval") || "once",
          custom_next_at: values.get("custom_next_at") || null,
          is_shared: values.get("is_shared") === "on"
        })
      });
      form.reset();
      await showDashboard();
    } catch (error) {
      document.getElementById("dashboard-note").textContent = error.message;
    } finally {
      button.disabled = false;
    }
  });

  logoutButton?.addEventListener("click", async () => {
    logoutButton.disabled = true;
    try {
      await fetch("/api/v2/auth/logout", {
        method: "POST", credentials: "same-origin",
        headers: { "X-CSRF-Token": csrfToken }
      });
      setView(false);
      loginMessage.textContent = "Вы вышли из аккаунта.";
    } catch (_) {
      loginMessage.textContent = "Не удалось завершить сеанс. Повторите попытку.";
    } finally {
      logoutButton.disabled = false;
    }
  });
})();