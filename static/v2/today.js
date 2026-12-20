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

  const renderFinance = (finance) => {
    const summary = finance?.summary || {};
    document.getElementById("finance-income").textContent = money(summary.income);
    document.getElementById("finance-expense").textContent = money(summary.expense);
    document.getElementById("finance-balance").textContent = money(summary.balance);
    document.getElementById("finance-personal").textContent = money(summary.personal_expense);
    const period = summary.period || {};
    document.getElementById("finance-period").textContent =
      (period.start_date || "—") + " — " + (period.end_date || "—") +
      (period.status === "closed" ? " · закрыт" : " · открыт");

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

  const renderDashboard = (snapshot) => {
    renderFinance(snapshot.finance || {});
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

    const calendarList = document.getElementById("calendar-list");
    calendarList.replaceChildren();
    const events = snapshot.calendar_events || [];
    if (!events.length) {
      const empty = document.createElement("p");
      empty.className = "fc-list-empty";
      empty.textContent = "Ближайших событий пока нет.";
      calendarList.append(empty);
    }
    events.slice(0, 6).forEach((item) => {
      const row = document.createElement("div");
      row.className = "fc-event-row";
      const title = document.createElement("strong");
      title.textContent = item.title;
      const date = document.createElement("span");
      date.textContent = new Date(item.starts_at).toLocaleString("ru-RU", {
        day: "numeric", month: "short", hour: "2-digit", minute: "2-digit"
      });
      row.append(title, date);
      calendarList.append(row);
    });
  };

  const loadSettings = async () => {
    const profile = await apiRequest("/api/v2/profile");
    const profileForm = document.getElementById("profile-form");
    ["display_name", "birth_date", "gender", "theme"].forEach((key) => {
      if (profileForm.elements[key]) profileForm.elements[key].value = profile[key] || "";
    });
    Object.entries(profile.module_visibility || {}).forEach(([key, value]) => {
      if (profileForm.elements[key]) profileForm.elements[key].checked = Boolean(value);
    });
    const sectionVisibility = {
      show_tasks: "tasks-card",
      show_budget: "finance-card",
      show_shopping: "shopping-card",
      show_recipes: "meals-card",
      show_health: "health-card",
      show_storage: "storage-card"
    };
    Object.entries(sectionVisibility).forEach(([flag, id]) => {
      const section = document.getElementById(id);
      if (section) section.hidden = !Boolean(profile.module_visibility?.[flag]);
    });
    root.dataset.theme = profile.theme || "dark";
    try { window.localStorage.setItem("fc-v2-theme", root.dataset.theme); } catch (_) {}

    const notificationForm = document.getElementById("notification-form");
    notificationForm.elements.push_enabled.checked = Boolean(profile.notifications?.push_enabled);
    let muteMinutes = 0;
    if (profile.notifications?.mute_until) {
      const remaining = Math.ceil((Date.parse(profile.notifications.mute_until) - Date.now()) / 60000);
      if (remaining > 0) {
        muteMinutes = [30, 60, 180, 480, 1440].find((item) => item >= remaining) || 1440;
      }
    }
    notificationForm.elements.mute_minutes.value = String(muteMinutes);

    const familyForm = document.getElementById("family-form");
    const joinForm = document.getElementById("family-join-form");
    const inviteAdmin = document.getElementById("family-invite-admin");
    const membersList = document.getElementById("family-members");
    try {
      const family = await apiRequest("/api/v2/family");
      familyForm.hidden = false;
      familyForm.elements.name.value = family.name || "";
      familyForm.elements.name.disabled = !family.is_admin;
      document.getElementById("family-save-button").hidden = !family.is_admin;
      inviteAdmin.hidden = !family.is_admin;
      document.getElementById("family-invite-code").textContent = family.invite_code || "";
      joinForm.hidden = true;
      membersList.replaceChildren();
      (family.members || []).forEach((member) => {
        const row = document.createElement("div");
        row.className = "fc-finance-row";
        const name = document.createElement("span");
        name.textContent = member.display_name || "Участник";
        const role = document.createElement("small");
        role.textContent = member.role || "";
        row.append(name, role);
        membersList.append(row);
      });
      if (!(family.members || []).length) {
        const empty = document.createElement("p");
        empty.className = "fc-list-empty";
        empty.textContent = "Пока нет участников.";
        membersList.append(empty);
      }
    } catch (_) {
      familyForm.hidden = true;
      inviteAdmin.hidden = true;
      membersList.replaceChildren();
      joinForm.hidden = false;
    }
  };

  document.getElementById("profile-form")?.addEventListener("submit", async (event) => {
    event.preventDefault();
    const form = event.currentTarget;
    const values = new FormData(form);
    const payload = {
      display_name: values.get("display_name"),
      birth_date: values.get("birth_date") || "",
      gender: values.get("gender"),
      theme: values.get("theme")
    };
    ["show_budget", "show_shopping", "show_tasks", "show_auto", "show_english",
      "show_chat", "show_health", "show_recipes", "show_bdays", "show_storage",
      "show_statuses"].forEach((key) => { payload[key] = values.get(key) === "on"; });
    const button = form.querySelector("button");
    button.disabled = true;
    try {
      const updated = await apiRequest("/api/v2/profile", {
        method: "PATCH", headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload)
      });
      root.dataset.theme = updated.theme;
      try { window.localStorage.setItem("fc-v2-theme", updated.theme); } catch (_) {}
      document.getElementById("dashboard-note").textContent = "Профиль сохранён.";
    } catch (error) {
      document.getElementById("dashboard-note").textContent = error.message;
    } finally { button.disabled = false; }
  });

  document.getElementById("notification-form")?.addEventListener("submit", async (event) => {
    event.preventDefault();
    const form = event.currentTarget;
    const values = new FormData(form);
    const button = form.querySelector("button");
    button.disabled = true;
    try {
      await apiRequest("/api/v2/profile/notifications", {
        method: "PATCH", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          push_enabled: values.get("push_enabled") === "on",
          mute_minutes: Number(values.get("mute_minutes") || 0)
        })
      });
      document.getElementById("dashboard-note").textContent = "Настройки уведомлений сохранены.";
    } catch (error) {
      document.getElementById("dashboard-note").textContent = error.message;
    } finally { button.disabled = false; }
  });

  document.getElementById("password-form")?.addEventListener("submit", async (event) => {
    event.preventDefault();
    const form = event.currentTarget;
    const values = new FormData(form);
    const button = form.querySelector("button");
    button.disabled = true;
    try {
      await apiRequest("/api/v2/profile/password", {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          current_password: values.get("current_password"),
          new_password: values.get("new_password")
        })
      });
      form.reset();
      document.getElementById("dashboard-note").textContent =
        "Пароль изменён. Остальные активные сеансы завершены.";
    } catch (error) {
      document.getElementById("dashboard-note").textContent = error.message;
    } finally { button.disabled = false; }
  });

  document.getElementById("family-form")?.addEventListener("submit", async (event) => {
    event.preventDefault();
    const form = event.currentTarget;
    const button = form.querySelector("button");
    button.disabled = true;
    try {
      await apiRequest("/api/v2/family", {
        method: "PATCH", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ name: form.elements.name.value })
      });
      await loadSettings();
      document.getElementById("dashboard-note").textContent = "Название семьи сохранено.";
    } catch (error) {
      document.getElementById("dashboard-note").textContent = error.message;
    } finally { button.disabled = false; }
  });

  document.getElementById("family-invite-rotate")?.addEventListener("click", async (event) => {
    const button = event.currentTarget;
    button.disabled = true;
    try {
      const family = await apiRequest("/api/v2/family/invite/rotate", { method: "POST" });
      document.getElementById("family-invite-code").textContent = family.invite_code || "";
      document.getElementById("dashboard-note").textContent =
        "Код обновлён. Старый код больше не действует.";
    } catch (error) {
      document.getElementById("dashboard-note").textContent = error.message;
    } finally { button.disabled = false; }
  });

  document.getElementById("family-join-form")?.addEventListener("submit", async (event) => {
    event.preventDefault();
    const form = event.currentTarget;
    const button = form.querySelector("button");
    button.disabled = true;
    try {
      await apiRequest("/api/v2/family/join", {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ invite_code: form.elements.invite_code.value })
      });
      form.reset();
      await showDashboard();
      document.getElementById("dashboard-note").textContent = "Вы присоединились к семье.";
    } catch (error) {
      document.getElementById("dashboard-note").textContent = error.message;
    } finally { button.disabled = false; }
  });

  const showDashboard = async () => {
    const response = await fetch("/api/v2/dashboard/snapshot", { credentials: "same-origin" });
    if (!response.ok) throw new Error("Сессия завершена. Войдите снова.");
    const snapshot = await response.json();
    const [financeSummary, financeAccounts, financeMandatory, financeRuns] = await Promise.all([
      apiRequest("/api/v2/finance/summary").catch(() => ({})),
      apiRequest("/api/v2/finance/accounts").catch(() => ({ items: [] })),
      apiRequest("/api/v2/finance/mandatory").catch(() => ({ items: [] })),
      apiRequest("/api/v2/finance/mandatory/runs").catch(() => ({ items: [] }))
    ]);
    snapshot.finance = { summary: financeSummary, accounts: financeAccounts,
      mandatory: financeMandatory, mandatoryRuns: financeRuns };
    const title = document.getElementById("today-title");
    if (snapshot.family?.name) title.textContent = "Сегодня · " + snapshot.family.name;
    renderDashboard(snapshot);
    await loadSettings().catch((error) => {
      document.getElementById("dashboard-note").textContent = error.message;
    });
    setView(true);
  };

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
          starts_at: values.get("starts_at")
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