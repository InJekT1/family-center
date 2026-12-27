(() => {
  const root = document.documentElement;
  const toggle = document.getElementById("theme-toggle");
  const loginPanel = document.getElementById("login-panel");
  const dashboard = document.getElementById("dashboard-content");
  const loginForm = document.getElementById("login-form");
  const loginMessage = document.getElementById("login-message");
  const loginButton = document.getElementById("login-submit");
  const loginPassword = document.getElementById("login-password");
  const logoutButton = document.getElementById("logout-button");

  document.querySelectorAll("[data-password-toggle]").forEach((button) => {
    button.addEventListener("click", () => {
      const input = document.getElementById(button.dataset.passwordToggle);
      if (!input) return;
      const reveal = input.type === "password";
      input.type = reveal ? "text" : "password";
      button.textContent = reveal ? "Скрыть" : "Показать";
      button.setAttribute("aria-label", reveal ? "Скрыть пароль" : "Показать пароль");
      button.setAttribute("aria-pressed", String(reveal));
      input.focus({ preventScroll: true });
    });
  });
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
  const sectionTargets = new Set(["today", "family", "shopping", "finance", "development"]);
  let activeSection = "today";

  // Shopping stays a single section with three compact views. The existing
  // AJAX handlers and API endpoints remain the source of truth for all data.
  const shoppingWorkspace = document.getElementById("shopping-workspace");
  const shoppingCard = document.getElementById("shopping-card");
  const mealsCard = document.getElementById("meals-card");
  const shoppingTabs = [...document.querySelectorAll("[data-shopping-tab]")].filter((node) => node.tagName === "BUTTON");
  let selectedWeekDay = (new Date().getDay() + 6) % 7;
  const mealDayButtons = [...document.querySelectorAll("[data-meal-day]")];
  mealDayButtons.forEach((button) => button.addEventListener("click", async () => {
    selectedWeekDay = Number(button.dataset.mealDay);
    mealDayButtons.forEach((node) => node.setAttribute("aria-pressed", String(node === button)));
    await showDashboard();
  }));
  const setShoppingTab = (tab) => {
    if (!shoppingWorkspace || !["list", "menu", "archive"].includes(tab)) return;
    shoppingWorkspace.dataset.shoppingTab = tab;
    shoppingCard.hidden = tab !== "list";
    mealsCard.hidden = tab === "list";
    const entry = document.getElementById("shopping-entry");
    if (entry) entry.hidden = tab !== "list";
    const archiveRecipes = document.getElementById("shopping-recipes-archive");
    const archiveHistory = document.getElementById("shopping-history-archive");
    if (archiveRecipes) archiveRecipes.hidden = tab !== "archive";
    if (archiveHistory) archiveHistory.hidden = tab !== "archive";
    shoppingTabs.forEach((button) => {
      if (button.dataset.shoppingTab === tab) button.setAttribute("aria-current", "page");
      else button.removeAttribute("aria-current");
    });
    try { window.localStorage.setItem("fc-v2-shopping-tab", tab); } catch (_) {}
  };
  shoppingTabs.forEach((button) => button.addEventListener("click", () => setShoppingTab(button.dataset.shoppingTab)));
  let initialShoppingTab = "list";
  try {
    const candidate = window.localStorage.getItem("fc-v2-shopping-tab");
    if (["list", "menu", "archive"].includes(candidate)) initialShoppingTab = candidate;
  } catch (_) {}
  setShoppingTab(initialShoppingTab);
  const sectionMeta = {
    today: { title: "Сегодня", eyebrow: "Семейная панель", description: "Самое важное — коротко и на одном экране.", label: "Главное за сегодня" },
    family: { title: "Семья", eyebrow: "Близкие и дом", description: "Семейные события, автомобиль и общие настройки.", label: "Раздел семьи" },
    shopping: { title: "Покупки", eyebrow: "Дом и продукты", description: "Списки, магазины, меню и история покупок.", label: "Раздел покупок" },
    finance: { title: "Финансы", eyebrow: "Семейный бюджет", description: "Доходы, расходы и состояние бюджета.", label: "Раздел финансов" },
    development: { title: "Развитие и здоровье", eyebrow: "Забота о себе и семье", description: "Здоровье, лекарства и обучение.", label: "Раздел развития и здоровья" }
  };
  const setSection = (section) => {
    if (!sectionTargets.has(section)) return;
    activeSection = section;
    try { window.localStorage.setItem("fc-v2-section", section); } catch (_) {}
    document.querySelectorAll("[data-section]").forEach((panel) => {
      const isActive = panel.dataset.section === section;
      panel.hidden = !isActive;
      if (isActive) panel.style.removeProperty("display");
      else panel.style.setProperty("display", "none", "important");
    });
    // English belongs exclusively to Development; keep it outside dashboard customization.
    const englishEntry = document.getElementById("english-card");
    if (englishEntry) {
      englishEntry.hidden = section !== "development";
      if (section === "development") englishEntry.style.removeProperty("display");
      else englishEntry.style.setProperty("display", "none", "important");
      englishEntry.classList.remove("fc-user-hidden");
    }
    const meta = sectionMeta[section];
    const heading = document.getElementById("today-title");
    const eyebrow = document.querySelector(".fc-heading .fc-eyebrow");
    const description = document.querySelector(".fc-heading p");
    const grid = document.querySelector(".fc-grid");
    if (heading) heading.textContent = meta.title;
    if (eyebrow) eyebrow.textContent = meta.eyebrow;
    if (description) description.textContent = meta.description;
    if (grid) grid.setAttribute("aria-label", meta.label);
    document.documentElement.dataset.fcSection = section;
    document.title = meta.title + " · Family Center";
    const customizer = document.querySelector(".fc-dashboard-customizer");
    if (customizer) customizer.hidden = section !== "today";
    document.querySelectorAll("[data-section-target]").forEach((button) => {
      if (button.dataset.sectionTarget === section) button.setAttribute("aria-current", "page");
      else button.removeAttribute("aria-current");
    });
    // Keep the viewport stable during dashboard data refreshes.
  };
  document.querySelectorAll("[data-section-target]").forEach((button) => {
    button.addEventListener("click", () => setSection(button.dataset.sectionTarget));
  });
  const setView = (authenticated) => {
    loginPanel.hidden = authenticated;
    dashboard.hidden = !authenticated;
    logoutButton.hidden = !authenticated;
    const bottomNav = document.querySelector(".fc-bottom-nav");
    if (bottomNav) bottomNav.hidden = !authenticated;
    if (authenticated) {
      // Start a new authenticated browser session on Today, but preserve navigation on reload.
      let initialized = false;
      try { initialized = window.sessionStorage.getItem("fc-v2-session-initialized") === "1"; } catch (_) {}
      let savedSection = "today";
      try { savedSection = window.localStorage.getItem("fc-v2-section") || "today"; } catch (_) {}
      if (!sectionTargets.has(savedSection)) savedSection = "today";
      setSection(initialized ? savedSection : "today");
      try { window.sessionStorage.setItem("fc-v2-session-initialized", "1"); } catch (_) {}
    } else {
      try { window.sessionStorage.removeItem("fc-v2-session-initialized"); } catch (_) {}
    }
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


  let latestDashboardSnapshot = null;
  let showAllDashboardTasks = false;
  let showAllDatedMeals = false;

  let shoppingSearch = "";
  let shoppingStoreFilter = "";
  let showAllShoppingItems = false;
  let shoppingSelectionMode = false;
  const selectedShoppingIds = new Set();
  let showAllShoppingStores = false;
  let activeShoppingStoreGroup = "";
  const expandedShoppingStores = new Set();
  try { const savedStores = JSON.parse(localStorage.getItem("fc-v2-shopping-expanded-stores") || "[]"); if (Array.isArray(savedStores)) savedStores.forEach((name) => expandedShoppingStores.add(String(name))); } catch (_) {}
  const renderDashboard = (snapshot) => {
    latestDashboardSnapshot = snapshot;
    window.FCV2Priorities.render(snapshot);
    window.FCV2HealthContext = { apiRequest, refresh: showDashboard };
    window.FCV2HomeContext = { apiRequest, refresh: showDashboard };
    window.FCV2Extended?.render(snapshot, { apiRequest, refresh: showDashboard });
    if (window.FCV2Home) {
      window.FCV2Home.render(snapshot.home?.items || [], {
        isAdmin: Boolean(snapshot.family?.is_admin),
        apiRequest,
        refresh: showDashboard
      });
    }
    if (window.FCV2Health) {
      window.FCV2Health.render(snapshot.health?.items || [], {
        isAdmin: Boolean(snapshot.family?.is_admin),
        apiRequest,
        refresh: showDashboard
      });
    }
    window.FCV2Finance.render(snapshot.finance || {}, Boolean(snapshot.family?.is_admin), { apiRequest, showDashboard });
    window.FCV2Insights?.render(snapshot, { apiRequest, refresh: showDashboard });
    document.getElementById("task-open-count").textContent = snapshot.tasks?.open ?? 0;
    document.getElementById("task-done-count").textContent = snapshot.tasks?.completed ?? 0;

    const tasksList = document.getElementById("tasks-list");
    const renderTaskRows = (items) => {
      const dueFilter = document.getElementById("task-due-filter")?.value || "all";
      const repeatFilter = document.getElementById("task-repeat-filter")?.value || "all";
      const now = Date.now();
      const search = (document.getElementById("task-search-filter")?.value || "").trim().toLocaleLowerCase("ru-RU");
      items = items.filter((task) => {
        if (search && !String(task.title || "").toLocaleLowerCase("ru-RU").includes(search) &&
            !String(task.notes || "").toLocaleLowerCase("ru-RU").includes(search)) return false;
        const recurring = Boolean(task.repeat_interval && task.repeat_interval !== "once");
        if (repeatFilter === "recurring" && !recurring) return false;
        if (repeatFilter === "once" && recurring) return false;
        if (task.is_completed) return dueFilter === "all";
        const due = task.due_at ? new Date(task.due_at).getTime() : NaN;
        if (dueFilter === "undated") return !task.due_at;
        if (dueFilter === "overdue") return Number.isFinite(due) && due < now;
        if (dueFilter === "upcoming") return Number.isFinite(due) && due >= now;
        return true;
      });
      tasksList.replaceChildren();
      if (!items.length) {
        const empty = document.createElement("p");
        empty.className = "fc-list-empty";
        empty.textContent = "Для выбранного исполнителя открытых задач нет.";
        tasksList.append(empty);
      }
      const ordered = [...items].sort((a, b) => {
        const aDue = a.due_at ? new Date(a.due_at).getTime() : Number.POSITIVE_INFINITY;
        const bDue = b.due_at ? new Date(b.due_at).getTime() : Number.POSITIVE_INFINITY;
        const aOverdue = !a.is_completed && Number.isFinite(aDue) && aDue < Date.now();
        const bOverdue = !b.is_completed && Number.isFinite(bDue) && bDue < Date.now();
        if (aOverdue !== bOverdue) return aOverdue ? -1 : 1;
        return aDue - bDue || String(a.title || "").localeCompare(String(b.title || ""), "ru") ||
          Number(a.id || 0) - Number(b.id || 0);
      });
      const taskToggle = document.getElementById("tasks-show-all");
      const taskCount = document.getElementById("tasks-visible-count");
      const visibleTasks = showAllDashboardTasks ? ordered : ordered.slice(0, 5);
      if (taskToggle) {
        taskToggle.hidden = ordered.length <= 5;
        taskToggle.textContent = showAllDashboardTasks ? "Свернуть список" : "Показать все (" + ordered.length + ")";
        taskToggle.setAttribute("aria-expanded", String(showAllDashboardTasks));
      }
      if (taskCount) taskCount.textContent = ordered.length ? "Совпадений: " + ordered.length + " · показано " + visibleTasks.length : "Задачи не найдены";
      visibleTasks.forEach((task) => {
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
        const copy = document.createElement("span");
        const title = document.createElement("span");
        title.textContent = task.title;
        copy.append(title);
        const repeatLabels = { daily: "Каждый день", weekly: "Каждую неделю", monthly: "Каждый месяц", "3months": "Каждые 3 месяца", "6months": "Каждые 6 месяцев", yearly: "Каждый год", custom: "По своей дате" };
        if (task.repeat_interval && task.repeat_interval !== "once") {
          const repeat = document.createElement("small");
          repeat.className = "fc-task-repeat-label";
          repeat.textContent = "↻ " + (repeatLabels[task.repeat_interval] || "Повторяется");
          copy.append(repeat);
        }
        if (task.due_at) {
          const due = document.createElement("small");
          const dueDate = new Date(task.due_at);
          const overdue = !task.is_completed && Number.isFinite(dueDate.getTime()) && dueDate.getTime() < Date.now();
          due.textContent = (overdue ? "Просрочено · " : "Срок · ") + dueDate.toLocaleString("ru-RU", { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" });
          copy.append(due);
        }
        row.append(checkbox, copy);
        tasksList.append(row);
      });
    };
    const taskSearch = document.getElementById("task-search-filter");
    if (taskSearch && !taskSearch.dataset.initialized) {
      taskSearch.addEventListener("input", () => {
        showAllDashboardTasks = false;
        const selected = document.getElementById("task-assignee-filter")?.value;
        if (selected) document.getElementById("task-assignee-filter").dispatchEvent(new Event("change", { bubbles: true }));
        else renderTaskRows(latestDashboardSnapshot?.tasks?.items || []);
      });
      taskSearch.dataset.initialized = "true";
    }
    if (taskSearch && !taskSearch.dataset.escapeReady) {
      taskSearch.addEventListener("keydown", (event) => {
        if (event.key !== "Escape" || !taskSearch.value) return;
        taskSearch.value = "";
        taskSearch.dispatchEvent(new Event("input", { bubbles: true }));
      });
      taskSearch.dataset.escapeReady = "true";
    }
    const dueFilter = document.getElementById("task-due-filter");
    if (dueFilter && !dueFilter.dataset.initialized) {
      dueFilter.addEventListener("change", () => {
        showAllDashboardTasks = false;
        const selected = document.getElementById("task-assignee-filter")?.value;
        if (selected) document.getElementById("task-assignee-filter").dispatchEvent(new Event("change", { bubbles: true }));
        else renderTaskRows(latestDashboardSnapshot?.tasks?.items || []);
      });
      dueFilter.dataset.initialized = "true";
    }
    const repeatFilterControl = document.getElementById("task-repeat-filter");
    if (repeatFilterControl && !repeatFilterControl.dataset.initialized) {
      repeatFilterControl.addEventListener("change", () => {
        showAllDashboardTasks = false;
        const selected = document.getElementById("task-assignee-filter")?.value;
        if (selected) document.getElementById("task-assignee-filter").dispatchEvent(new Event("change", { bubbles: true }));
        else renderTaskRows(latestDashboardSnapshot?.tasks?.items || []);
      });
      repeatFilterControl.dataset.initialized = "true";
    }
    const tasksShowAll = document.getElementById("tasks-show-all");
    if (tasksShowAll && !tasksShowAll.dataset.initialized) {
      tasksShowAll.addEventListener("click", () => {
        showAllDashboardTasks = !showAllDashboardTasks;
        const selected = document.getElementById("task-assignee-filter")?.value;
        if (selected) {
          const sequence = (Number(document.getElementById("task-assignee-filter").dataset.sequence) || 0) + 1;
          document.getElementById("task-assignee-filter").dataset.sequence = String(sequence);
          apiRequest("/api/v2/tasks?include_completed=false&assignee_id=" + encodeURIComponent(selected))
            .then((result) => {
              if (document.getElementById("task-assignee-filter").dataset.sequence === String(sequence)) renderTaskRows(result.items || []);
            })
            .catch((error) => { document.getElementById("dashboard-note").textContent = error.message; });
        } else {
          renderTaskRows(latestDashboardSnapshot?.tasks?.items || []);
        }
      });
      tasksShowAll.dataset.initialized = "true";
    }
    const allTaskFiltersReset = document.getElementById("task-filters-reset");
    if (allTaskFiltersReset && !allTaskFiltersReset.dataset.initialized) {
      allTaskFiltersReset.addEventListener("click", () => {
        if (taskFilter) taskFilter.value = "";
        if (taskSearch) taskSearch.value = "";
        if (dueFilter) dueFilter.value = "all";
        if (repeatFilterControl) repeatFilterControl.value = "all";
        showAllDashboardTasks = false;
        if (taskFilter) taskFilter.dispatchEvent(new Event("change", { bubbles: true }));
        else renderTaskRows(latestDashboardSnapshot?.tasks?.items || []);
      });
      allTaskFiltersReset.dataset.initialized = "true";
    }
    const taskFilter = document.getElementById("task-assignee-filter");
    const taskFilterReset = document.getElementById("task-assignee-reset");
    if (taskFilterReset && !taskFilterReset.dataset.initialized) {
      taskFilterReset.addEventListener("click", () => {
        if (!taskFilter) return;
        taskFilter.value = "";
        taskFilter.dispatchEvent(new Event("change", { bubbles: true }));
      });
      taskFilterReset.dataset.initialized = "true";
    }
    if (taskFilter) {
      const selectedAssignee = taskFilter.value;
      taskFilter.replaceChildren();
      const allOption = document.createElement("option");
      allOption.value = "";
      allOption.textContent = "Все исполнители";
      taskFilter.append(allOption);
      (snapshot.family?.members || []).forEach((member) => {
        const option = document.createElement("option");
        option.value = String(member.id);
        option.textContent = member.display_name || "Участник";
        taskFilter.append(option);
      });
      taskFilter.value = selectedAssignee;
      if (!taskFilter.dataset.initialized) {
        taskFilter.addEventListener("change", async () => {
          const sequence = (Number(taskFilter.dataset.sequence) || 0) + 1;
          taskFilter.dataset.sequence = String(sequence);
          if (!taskFilter.value) {
            renderTaskRows(latestDashboardSnapshot?.tasks?.items || []);
            return;
          }
          taskFilter.disabled = true;
          try {
            const result = await apiRequest("/api/v2/tasks?include_completed=false&assignee_id=" +
              encodeURIComponent(taskFilter.value));
            if (taskFilter.dataset.sequence === String(sequence)) renderTaskRows(result.items || []);
          } catch (error) {
            document.getElementById("dashboard-note").textContent = error.message;
          } finally {
            taskFilter.disabled = false;
          }
        });
        taskFilter.dataset.initialized = "true";
      }
    }
    const taskAssigneeEditor = document.getElementById("quick-task-assignees");
    if (taskAssigneeEditor) {
      const selectedIds = new Set(Array.from(
        taskAssigneeEditor.querySelectorAll('input[name="assigned_user_ids"]:checked'),
        (input) => input.value
      ));
      taskAssigneeEditor.replaceChildren();
      const members = snapshot.family?.members || [];
      if (!members.length) {
        const empty = document.createElement("span");
        empty.className = "fc-form-hint";
        empty.textContent = "Сначала добавьте участников в семейное пространство.";
        taskAssigneeEditor.append(empty);
      }
      members.forEach((member) => {
        const label = document.createElement("label");
        label.className = "fc-check-line";
        const checkbox = document.createElement("input");
        checkbox.type = "checkbox";
        checkbox.name = "assigned_user_ids";
        checkbox.value = String(member.id);
        checkbox.checked = selectedIds.has(String(member.id));
        label.append(checkbox, document.createTextNode(member.display_name || "Участник"));
        taskAssigneeEditor.append(label);
      });
    }
    if (taskFilter?.value) {
      const sequence = (Number(taskFilter.dataset.sequence) || 0) + 1;
      taskFilter.dataset.sequence = String(sequence);
      apiRequest("/api/v2/tasks?include_completed=false&assignee_id=" + encodeURIComponent(taskFilter.value))
        .then((result) => {
          if (taskFilter.dataset.sequence === String(sequence)) renderTaskRows(result.items || []);
        })
        .catch((error) => { document.getElementById("dashboard-note").textContent = error.message; });
    } else {
      renderTaskRows(snapshot.tasks?.items || []);
    }

    const shoppingList = document.getElementById("shopping-list");
    shoppingList.replaceChildren();
    const shoppingItems = snapshot.shopping?.items || [];
    const shoppingSearchInput = document.getElementById("shopping-search");
    const shoppingStoreSelect = document.getElementById("shopping-store-filter");
    const stores = snapshot.shopping?.stores || [];
    if (shoppingSearchInput && !shoppingSearchInput.dataset.initialized) {
      shoppingSearchInput.addEventListener("input", () => {
        showAllShoppingItems = false;
        shoppingSearch = shoppingSearchInput.value.trim().toLocaleLowerCase("ru-RU");
        if (latestDashboardSnapshot) renderDashboard(latestDashboardSnapshot);
      });
      shoppingSearchInput.dataset.initialized = "true";
    }
    if (shoppingSearchInput && !shoppingSearchInput.dataset.escapeReady) {
      shoppingSearchInput.addEventListener("keydown", (event) => {
        if (event.key !== "Escape" || !shoppingSearchInput.value) return;
        shoppingSearchInput.value = "";
        shoppingSearchInput.dispatchEvent(new Event("input", { bubbles: true }));
      });
      shoppingSearchInput.dataset.escapeReady = "true";
    }
    if (shoppingStoreSelect && !shoppingStoreSelect.dataset.initialized) {
      shoppingStoreSelect.addEventListener("change", () => {
        showAllShoppingItems = false;
        shoppingStoreFilter = shoppingStoreSelect.value;
        if (latestDashboardSnapshot) renderDashboard(latestDashboardSnapshot);
      });
      shoppingStoreSelect.dataset.initialized = "true";
    }
    if (shoppingSearchInput) shoppingSearchInput.value = shoppingSearch;
    if (shoppingStoreSelect) {
      const knownStores = new Set(stores.map((store) => store.store_name).filter(Boolean));
      if (shoppingStoreFilter && !knownStores.has(shoppingStoreFilter)) shoppingStoreFilter = "";
      const current = shoppingStoreFilter;
      shoppingStoreSelect.replaceChildren();
      const all = document.createElement("option"); all.value = ""; all.textContent = "Все магазины"; shoppingStoreSelect.append(all);
      stores.forEach((store) => { if (!store.store_name || store.store_name === "Без магазина") return; const option = document.createElement("option"); option.value = store.store_name; option.textContent = store.store_name; shoppingStoreSelect.append(option); });
      shoppingStoreSelect.value = current;
    }
    const quickStoreSelect = document.querySelector('#quick-shopping-form select[name="store_name"]');
    if (quickStoreSelect) {
      const currentStore = quickStoreSelect.value;
      quickStoreSelect.replaceChildren();
      const emptyStore = document.createElement("option");
      emptyStore.value = ""; emptyStore.textContent = "Магазин";
      quickStoreSelect.append(emptyStore);
      stores.forEach((store) => {
        if (!store.store_name || store.store_name === "Без магазина") return;
        const option = document.createElement("option");
        option.value = store.store_name; option.textContent = store.store_name;
        quickStoreSelect.append(option);
      });
      const manageStoresOption = document.createElement("option");
      manageStoresOption.value = "__manage_stores__";
      manageStoresOption.textContent = "＋ Добавить / изменить магазины";
      quickStoreSelect.append(manageStoresOption);
      quickStoreSelect.value = currentStore === "__manage_stores__" ? "" : currentStore;
    }
    const shoppingReset = document.getElementById("shopping-filter-reset");
    if (shoppingReset && !shoppingReset.dataset.initialized) {
      shoppingReset.addEventListener("click", () => {
        shoppingSearch = "";
        shoppingStoreFilter = "";
        showAllShoppingItems = false;
        showAllShoppingStores = false;
        if (shoppingSearchInput) shoppingSearchInput.value = "";
        if (shoppingStoreSelect) shoppingStoreSelect.value = "";
        if (latestDashboardSnapshot) renderDashboard(latestDashboardSnapshot);
      });
      shoppingReset.dataset.initialized = "true";
    }
    const filteredShoppingItems = shoppingItems.slice().sort((a, b) => Number(Boolean(a.is_purchased)) - Number(Boolean(b.is_purchased))).filter((item) => {
      const text = [item.title, item.quantity, item.store_name, item.notes].join(" ").toLocaleLowerCase("ru-RU");
      return (!shoppingSearch || text.includes(shoppingSearch)) && (!shoppingStoreFilter || item.store_name === shoppingStoreFilter);
    });
    const shoppingFilterSummary = document.getElementById("shopping-filter-summary");
    if (shoppingFilterSummary) shoppingFilterSummary.textContent = "Показано " + filteredShoppingItems.length + " из " + shoppingItems.length + " товаров";
    const purchaseAllButton = document.getElementById("shopping-purchase-all");
    const checkedForCheckout = shoppingItems.filter((item) => item.is_purchased);
    if (purchaseAllButton) {
      purchaseAllButton.hidden = checkedForCheckout.length === 0;
      purchaseAllButton.textContent = "Закрыть покупку (" + checkedForCheckout.length + ")";
      purchaseAllButton.disabled = false;
      if (!purchaseAllButton.dataset.initialized) {
        purchaseAllButton.addEventListener("click", () => {
          const checked = (latestDashboardSnapshot?.shopping?.items || []).filter((item) => item.is_purchased);
          if (!checked.length) return;
          const dialog = document.getElementById("shopping-checkout-dialog");
          const form = document.getElementById("shopping-checkout-form");
          document.getElementById("shopping-checkout-count").textContent = "В чеке будет " + checked.length + " отмеченных товаров.";
          form.elements.item_ids.value = JSON.stringify(checked.map((item) => item.id));
          form.elements.store_name.value = quickShoppingForm?.elements.store_name.value || checked[0]?.store_name || "";
          form.elements.receipt_total.value = "";
          const hasFamilyBudget = Boolean(latestDashboardSnapshot?.family?.id || latestDashboardSnapshot?.family?.name);
          form.elements.add_to_budget.disabled = !hasFamilyBudget;
          form.elements.add_to_budget.checked = hasFamilyBudget;
          if (typeof dialog.showModal === "function") dialog.showModal();
        });
        purchaseAllButton.dataset.initialized = "true";
      }
    }
    const calendarStats = snapshot.calendar_agenda?.stats || {};
    const calendarStatsNode = document.getElementById("calendar-stats-summary");
    if (calendarStatsNode) calendarStatsNode.textContent = "Задач просрочено: " + Number(calendarStats.tasks_overdue || 0) + " · без срока: " + Number(calendarStats.tasks_undated || 0) + " · событий просрочено: " + Number(calendarStats.events_overdue || 0) + " · событий на 7 дней: " + Number(calendarStats.events_upcoming_7d || 0);
    const shoppingCount = document.getElementById("shopping-count");
    if (shoppingCount) shoppingCount.hidden = true;
    const storeSummary = document.getElementById("shopping-store-summary");
    if (storeSummary) {
      storeSummary.replaceChildren();
      storeSummary.hidden = true;
    }
    const groupedStores = new Map();
    filteredShoppingItems.forEach((item) => {
      const storeName = (item.store_name || "").trim() || "Без магазина";
      if (!groupedStores.has(storeName)) groupedStores.set(storeName, []);
      groupedStores.get(storeName).push(item);
    });
    const orderedStoreGroups = [...groupedStores.entries()].sort((a, b) => b[1].length - a[1].length || a[0].localeCompare(b[0], "ru"));
    const visibleShoppingItems = orderedStoreGroups.flatMap(([, items]) => items);
    const shoppingItemsToggle = document.getElementById("shopping-items-toggle");
    if (shoppingItemsToggle) { shoppingItemsToggle.hidden = true; shoppingItemsToggle.setAttribute("aria-expanded", "true"); }
    if (!visibleShoppingItems.length) {
      const empty = document.createElement("p"); empty.className = "fc-list-empty"; empty.textContent = "Список пока пуст."; shoppingList.append(empty);
    }
    if (shoppingFilterSummary) { shoppingFilterSummary.textContent = ""; shoppingFilterSummary.hidden = true; }
    orderedStoreGroups.forEach(([storeName, items]) => {
      const section = document.createElement("section"); section.className = "fc-shopping-store-accordion";
      const expanded = expandedShoppingStores.has(storeName);
      const pendingCount = items.filter((item) => !item.is_purchased).length;
      const heading = document.createElement("button"); heading.type = "button";
      heading.className = "fc-shopping-store-group" + (expanded ? " is-expanded" : "");
      heading.setAttribute("aria-expanded", String(expanded)); heading.textContent = storeName + " (" + pendingCount + ")";
      const rows = document.createElement("div"); rows.className = "fc-shopping-store-items"; rows.hidden = !expanded;
      heading.addEventListener("click", () => {
        const open = !expandedShoppingStores.has(storeName);
        if (open) expandedShoppingStores.add(storeName); else expandedShoppingStores.delete(storeName);
        try { localStorage.setItem("fc-v2-shopping-expanded-stores", JSON.stringify([...expandedShoppingStores])); } catch (_) {}
        heading.setAttribute("aria-expanded", String(open)); heading.classList.toggle("is-expanded", open); rows.hidden = !open;
      });
      section.append(heading, rows); shoppingList.append(section);
      items.forEach((item) => {
        const row = document.createElement("div"); row.className = "fc-data-row fc-shopping-row" + (item.is_purchased ? " is-purchased" : "");
        const checkbox = document.createElement("input"); checkbox.type = "checkbox"; checkbox.className = "fc-shopping-select";
        checkbox.checked = shoppingSelectionMode ? selectedShoppingIds.has(item.id) : Boolean(item.is_purchased);
        checkbox.setAttribute("aria-label", shoppingSelectionMode ? "Выбрать для удаления: " + item.title : (item.is_purchased ? "Снять отметку покупки: " : "Отметить купленным: ") + item.title);
        checkbox.addEventListener("change", async () => {
          if (shoppingSelectionMode) { if (checkbox.checked) selectedShoppingIds.add(item.id); else selectedShoppingIds.delete(item.id); updateShoppingSelectionControls(); return; }
          checkbox.disabled = true;
          try {
            await apiRequest("/api/v2/shopping/items/" + item.id, { method: "PATCH", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ is_purchased: checkbox.checked }) });
            await showDashboard();
          } catch (error) { checkbox.checked = !checkbox.checked; document.getElementById("dashboard-note").textContent = error.message; checkbox.disabled = false; }
        });
        const copy = document.createElement("span"); copy.className = "fc-shopping-copy";
        const title = document.createElement("strong"); title.textContent = item.title;
        const meta = document.createElement("small"); meta.textContent = [item.quantity, item.store_name].filter(Boolean).join(" · "); copy.append(title, meta);
        const edit = document.createElement("button"); edit.type = "button"; edit.className = "fc-text-button fc-shopping-edit"; edit.textContent = "✎"; edit.setAttribute("aria-label", "Редактировать: " + item.title);
        edit.addEventListener("click", () => {
          const dialog = document.getElementById("shopping-item-dialog"); const form = document.getElementById("shopping-item-edit-form");
          form.elements.item_id.value = String(item.id); form.elements.title.value = item.title || ""; form.elements.quantity.value = item.quantity || ""; form.elements.store_name.value = item.store_name || ""; form.elements.notes.value = item.notes || "";
          if (typeof dialog.showModal === "function") dialog.showModal(); else document.getElementById("dashboard-note").textContent = "Ваш браузер не поддерживает диалог редактирования.";
        });
        row.append(checkbox, copy, edit); rows.append(row);
      });
    });
    updateShoppingSelectionControls();
          return;
        }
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
      const edit = document.createElement("button");
      edit.type = "button";
      edit.className = "fc-text-button fc-shopping-edit";
      edit.textContent = "✎";
      edit.setAttribute("aria-label", "Редактировать: " + item.title);
      edit.addEventListener("click", () => {
        const dialog = document.getElementById("shopping-item-dialog");
        const form = document.getElementById("shopping-item-edit-form");
        form.elements.item_id.value = String(item.id);
        form.elements.title.value = item.title || "";
        form.elements.quantity.value = item.quantity || "";
        form.elements.store_name.value = item.store_name || "";
        form.elements.notes.value = item.notes || "";
        if (typeof dialog.showModal === "function") dialog.showModal();
        else document.getElementById("dashboard-note").textContent = "Ваш браузер не поддерживает диалог редактирования."; 
      });
      row.append(checkbox, copy, edit);
      shoppingList.append(row);
    });
    updateShoppingSelectionControls();

    const mealData = snapshot.meals || {};
    const dayNames = ["Понедельник", "Вторник", "Среда", "Четверг", "Пятница", "Суббота", "Воскресенье"];
    const mealLabels = { breakfast: "Завтрак", lunch: "Обед", dinner: "Ужин" };
    const weekList = document.getElementById("meal-week-list");
    weekList.replaceChildren();
    const weekItems = mealData.week || [];
    const filledSlots = weekItems.filter((item) => Boolean(item.recipe_title || item.custom_title)).length;
    const mealSummary = document.getElementById("meal-week-summary");
    if (mealSummary) mealSummary.textContent = dayNames[selectedWeekDay] + " · заполнено " + filledSlots + " из 21 приёма пищи за неделю";
    const mealProgress = document.getElementById("meal-week-progress");
    if (mealProgress) mealProgress.textContent = "Готовность меню: " + Math.round(filledSlots / 21 * 100) + "%";
    mealDayButtons.forEach((button) => {
      const active = Number(button.dataset.mealDay) === selectedWeekDay;
      button.setAttribute("aria-pressed", String(active));
    });
    const recipeMap = new Map((mealData.recipes || []).map((recipe) => [String(recipe.id), recipe]));
    ["breakfast", "lunch", "dinner"].forEach((mealType) => {
      const slot = weekItems.find((item) => item.day_index === selectedWeekDay && item.meal_type === mealType);
      const value = slot?.recipe_title || slot?.custom_title || "";
      const item = document.createElement("button");
      item.type = "button";
      item.className = "fc-meal-slot-card" + (value ? " is-filled" : "");
      const title = document.createElement("strong");
      title.textContent = mealLabels[mealType];
      const detail = document.createElement("span");
      detail.textContent = value || "＋ Добавить блюдо";
      item.append(title, detail);
      item.addEventListener("click", () => {
        const hiddenForm = document.getElementById("quick-meal-form");
        const recipeSelect = document.getElementById("meal-slot-recipe");
        const recipeOptions = [...(document.getElementById("meal-recipe-select")?.options || [])].map((option) => option.cloneNode(true));
        recipeSelect.replaceChildren(...recipeOptions);
        recipeSelect.value = slot?.recipe_id ? String(slot.recipe_id) : "";
        document.getElementById("meal-slot-custom-title").value = slot?.custom_title || "";
        hiddenForm.elements.day_index.value = String(selectedWeekDay);
        document.getElementById("meal-slot-day").value = String(selectedWeekDay);
        hiddenForm.elements.meal_type.value = mealType;
        document.getElementById("meal-slot-type").value = mealType;
        document.getElementById("meal-slot-title").textContent = mealLabels[mealType] + " · " + dayNames[selectedWeekDay];
        document.getElementById("meal-slot-clear").hidden = !value;
        document.getElementById("meal-slot-clear").setAttribute("aria-label", "Убрать блюдо: " + mealLabels[mealType] + " · " + dayNames[selectedWeekDay]);
        document.getElementById("meal-slot-dialog").showModal();
      });
      weekList.append(item);
    });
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
      if ([...select.options].some((option) => option.value === selected)) select.value = selected;
    };
    fillRecipeSelect("meal-recipe-select");
    const recipeList = document.getElementById("recipe-list");
    recipeList.replaceChildren();
    const recipeSearch = document.getElementById("recipe-search");
    const recipeCategoryFilter = document.getElementById("recipe-category-filter");
    const applyRecipeFilters = () => {
      const term = (recipeSearch?.value || "").trim().toLocaleLowerCase("ru-RU");
      const category = (recipeCategoryFilter?.value || "").trim().toLocaleLowerCase("ru-RU");
      let visible = 0;
      Array.from(recipeList.children).forEach((node) => {
        const searchText = node.dataset.recipeSearchText || "";
        const categoryText = node.dataset.recipeCategory || "";
        const hasRecipe = Boolean(node.dataset.recipeSearchText);
        const matches = hasRecipe
          ? (!term || searchText.includes(term)) && (!category || categoryText.includes(category))
          : !(term || category);
        node.hidden = !matches;
        if (matches && node.dataset.recipeSearchText) visible += 1;
      });
      const existing = recipeList.querySelector("[data-recipe-filter-empty]");
      if (existing) existing.remove();
      if ((term || category) && visible === 0) {
        const empty = document.createElement("p");
        empty.className = "fc-list-empty";
        empty.dataset.recipeFilterEmpty = "true";
        empty.textContent = "По заданным условиям рецепты не найдены.";
        recipeList.append(empty);
      }
    };
    [recipeSearch, recipeCategoryFilter].forEach((control) => {
      if (control && !control.dataset.initialized) {
        control.addEventListener("input", applyRecipeFilters);
        control.dataset.initialized = "true";
      }
    });
    [recipeSearch, recipeCategoryFilter].forEach((control) => {
      if (control && !control.dataset.escapeReady) {
        control.addEventListener("keydown", (event) => {
          if (event.key !== "Escape" || !control.value) return;
          control.value = "";
          applyRecipeFilters();
        });
        control.dataset.escapeReady = "true";
      }
    });
    const recipes = mealData.recipes || [];
    if (!recipes.length) {
      const empty = document.createElement("p");
      empty.className = "fc-list-empty";
      empty.textContent = "Рецептов пока нет.";
      recipeList.append(empty);
    }
    recipes.forEach((recipe) => {
      const recipeSearchText = [recipe.title, recipe.category, recipe.ingredients, recipe.instructions]
        .filter(Boolean).join(" ").toLocaleLowerCase("ru-RU");
      const recipeCategoryText = String(recipe.category || "").toLocaleLowerCase("ru-RU");
      const row = document.createElement("div");
      row.className = "fc-data-row";
      row.dataset.recipeSearchText = recipeSearchText;
      row.dataset.recipeCategory = recipeCategoryText;
      const copy = document.createElement("span");
      copy.className = "fc-shopping-copy";
      const title = document.createElement("strong");
      title.textContent = recipe.title;
      const meta = document.createElement("small");
      meta.textContent = [recipe.category, recipe.ingredients].filter(Boolean).join(" · ");
      copy.append(title, meta);
      const openRecipe = document.createElement("button");
      openRecipe.type = "button"; openRecipe.className = "fc-text-button"; openRecipe.textContent = "Открыть";
      openRecipe.addEventListener("click", () => {
        document.getElementById("recipe-detail-title").textContent = recipe.title;
        document.getElementById("recipe-detail-category").textContent = recipe.category || "Другое";
        document.getElementById("recipe-detail-ingredients").textContent = recipe.ingredients || "Ингредиенты не указаны.";
        document.getElementById("recipe-detail-instructions").textContent = recipe.instructions || "Приготовление не добавлено.";
        const editButton = document.getElementById("recipe-detail-edit"); editButton.hidden = recipe.owner_id !== snapshot.current_user_id; editButton.dataset.recipeId = String(recipe.id);
        document.getElementById("recipe-detail-menu").dataset.recipeId = String(recipe.id);
        document.getElementById("recipe-detail-dialog").showModal();
      });
      row.append(copy, openRecipe);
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
      const duplicate = document.createElement("button");
      duplicate.type = "button"; duplicate.className = "fc-text-button"; duplicate.textContent = "Копировать";
      duplicate.addEventListener("click", async () => {
        duplicate.disabled = true;
        try {
          await apiRequest("/api/v2/recipes/" + recipe.id + "/duplicate", { method: "POST" });
          await showDashboard();
          document.getElementById("dashboard-note").textContent = "Создана личная копия рецепта.";
        } catch (error) { document.getElementById("dashboard-note").textContent = error.message; duplicate.disabled = false; }
      });
      row.append(add, duplicate);
      recipeList.append(row);

      const ingredientTools = document.createElement("details");
      ingredientTools.className = "fc-recipe-select";
      ingredientTools.dataset.recipeSearchText = recipeSearchText;
      ingredientTools.dataset.recipeCategory = recipeCategoryText;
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
        tools.dataset.recipeSearchText = recipeSearchText;
        tools.dataset.recipeCategory = recipeCategoryText;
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
    applyRecipeFilters();
    const datedList = document.getElementById("dated-meals-list");
    datedList.replaceChildren();
    const datedMeals = mealData.dated || [];
    const datedMealsToggle = document.getElementById("dated-meals-show-all");
    if (datedMealsToggle) {
      datedMealsToggle.hidden = datedMeals.length <= 8;
      datedMealsToggle.textContent = showAllDatedMeals ? "Свернуть список" : "Показать все (" + datedMeals.length + ")";
      datedMealsToggle.setAttribute("aria-expanded", String(showAllDatedMeals));
      if (!datedMealsToggle.dataset.initialized) {
        datedMealsToggle.addEventListener("click", () => {
          showAllDatedMeals = !showAllDatedMeals;
          if (latestDashboardSnapshot) renderDashboard(latestDashboardSnapshot);
        });
        datedMealsToggle.dataset.initialized = "true";
      }
    }
    const mealTypeLabels = { breakfast: "Завтрак", lunch: "Обед", dinner: "Ужин" };
    const visibleDatedMeals = showAllDatedMeals ? datedMeals : datedMeals.slice(0, 8);
    visibleDatedMeals.forEach((item) => {
      const row = document.createElement("div");
      row.className = "fc-dated-meal-row";
      const date = document.createElement("span");
      date.textContent = new Date(item.plan_date + "T12:00:00").toLocaleDateString("ru-RU", { day: "numeric", month: "short" }) +
        " · " + (mealTypeLabels[item.meal_type] || "Приём пищи");
      const title = document.createElement("strong");
      title.textContent = item.recipe_title || item.custom_title || "Блюдо";
      const remove = document.createElement("button");
      remove.type = "button";
      remove.className = "fc-text-button";
      remove.textContent = "×";
      remove.setAttribute("aria-label", "Удалить блюдо: " + date.textContent + " — " + title.textContent);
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

    window.FCV2Birthdays.render(snapshot, { apiRequest, showDashboard });

    window.FamilyCenterCalendar?.render({ snapshot, apiRequest, refreshDashboard: showDashboard });
  };

  let selectedCalendarDate = "";
  let calendarViewMode = "day";
  const localDateString = (value) => {
    const pad = (part) => String(part).padStart(2, "0");
    return value.getFullYear() + "-" + pad(value.getMonth() + 1) + "-" + pad(value.getDate());
  };
  const shiftCalendarDate = (days) => {
    if (!selectedCalendarDate) selectedCalendarDate = localDateString(new Date());
    const next = new Date(selectedCalendarDate + "T12:00:00");
    next.setDate(next.getDate() + days * (calendarViewMode === "week" ? 7 : 1));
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
    if (calendarViewMode === "week") {
      const mondayOffset = (agendaStart.getDay() + 6) % 7;
      agendaStart.setDate(agendaStart.getDate() - mondayOffset);
      agendaEnd.setTime(agendaStart.getTime());
      agendaEnd.setDate(agendaEnd.getDate() + 6);
      agendaEnd.setHours(23, 59, 59, 999);
    }
    const calendarDateInput = document.getElementById("calendar-date");
    const calendarView = document.getElementById("calendar-view-mode");
    if (calendarView) calendarView.value = calendarViewMode;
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
      "&to_at=" + encodeURIComponent(formatLocalDateTime(agendaEnd)) +
      "&include_undated=" + (calendarViewMode === "week" ? "true" : "false");
    const [financeSummary, financeAccounts, financeMandatory, financeRuns, calendarAgenda, financeCycle, financeMandatoryOverview, financeForecast, shoppingStores] = await Promise.all([
      apiRequest("/api/v2/finance/summary").catch(() => ({})),
      apiRequest("/api/v2/finance/accounts").catch(() => ({ items: [] })),
      apiRequest("/api/v2/finance/mandatory").catch(() => ({ items: [] })),
      apiRequest("/api/v2/finance/mandatory/runs").catch(() => ({ items: [] })),
      apiRequest("/api/v2/calendar/events/agenda" + agendaQuery).catch(() => null),
      apiRequest("/api/v2/finance/cycle").catch(() => ({})),
      apiRequest("/api/v2/finance/mandatory/overview").catch(() => ({})),
      apiRequest("/api/v2/finance/forecast").catch(() => ({})),
      apiRequest("/api/v2/shopping/items/stores/summary").catch(() => ({ items: [] }))
    ]);
    snapshot.shopping.stores = shoppingStores.items || [];
    snapshot.finance = { summary: financeSummary, accounts: financeAccounts,
      mandatory: financeMandatory, mandatoryRuns: financeRuns, cycle: financeCycle,
      mandatoryOverview: financeMandatoryOverview, forecast: financeForecast };
    snapshot.calendar_agenda = calendarAgenda;
    const title = document.getElementById("today-title");
    if (snapshot.family?.name) title.textContent = "Сегодня · " + snapshot.family.name;
    renderDashboard(snapshot);
    if (settingsController) {
      await settingsController.load().catch((error) => {
        document.getElementById("dashboard-note").textContent = error.message;
      });
    }
    if (dashboard.hidden) setView(true);
  };

  document.getElementById("calendar-view-mode")?.addEventListener("change", (event) => {
    calendarViewMode = event.target.value === "week" ? "week" : "day";
    showDashboard().catch((error) => {
      document.getElementById("dashboard-note").textContent = error.message;
    });
  });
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
        const failure = new Error(data.detail || "Неверный логин или пароль.");
        const retryAfter = Number(response.headers.get("Retry-After"));
        if (Number.isFinite(retryAfter) && retryAfter > 0) failure.retryAfter = retryAfter;
        throw failure;
      }
      loginForm.reset();
      await showDashboard();
    } catch (error) {
      const invalidCredentials = error.message === "Неверный логин или пароль";
      const rateLimited = Number(error.retryAfter) > 0 || error.message.includes("Слишком много попыток");
      const waitMinutes = Math.ceil((Number(error.retryAfter) || 900) / 60);
      loginMessage.textContent = rateLimited
        ? "Слишком много попыток. Подождите примерно " + waitMinutes + " мин. и попробуйте снова."
        : (invalidCredentials
          ? "Неверный логин или пароль. Проверьте раскладку, регистр букв и пароль."
          : (error.message || "Не удалось выполнить вход."));
      // Keep both fields intact. On credential errors, put the cursor back in
      // the password field and select it so the user can correct it immediately.
      if (invalidCredentials) {
        loginPassword?.focus();
        loginPassword?.select();
      }
    } finally {
      loginButton.disabled = false;
    }
  });

  document.getElementById("finance-add-income-date")?.addEventListener("click", () => {
    window.FCV2Finance.addIncomeDate();
  });

  const changeFinancePeriod = async (action, confirmation, button) => {
    if (!window.confirm(confirmation)) return;
    button.disabled = true;
    try {
      await apiRequest("/api/v2/finance/period/" + action, { method: "POST" });
      await showDashboard();
    } catch (error) {
      document.getElementById("dashboard-note").textContent = error.message;
    } finally {
      button.disabled = false;
    }
  };
  document.getElementById("finance-period-close")?.addEventListener("click", (event) => {
    changeFinancePeriod("close", "Закрыть текущий финансовый период? Итоги будут сохранены.", event.currentTarget);
  });
  document.getElementById("finance-period-reopen")?.addEventListener("click", (event) => {
    changeFinancePeriod("reopen", "Открыть закрытый период снова? Можно будет продолжить добавлять операции.", event.currentTarget);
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
          occurred_on: values.get("occurred_on") || null,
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

  document.getElementById("finance-account-transfer-form")?.addEventListener("submit", async (event) => {
    event.preventDefault();
    const form = event.currentTarget;
    const values = new FormData(form);
    const button = form.querySelector("button[type='submit']");
    const source = values.get("source_account_id");
    const destination = values.get("destination_account_id");
    const amount = Number(values.get("amount"));
    if (!source || !destination || source === destination) {
      document.getElementById("dashboard-note").textContent = "Выберите два разных счёта.";
      return;
    }
    if (!Number.isFinite(amount) || amount <= 0) {
      form.elements.amount.focus();
      return;
    }
    button.disabled = true;
    try {
      await apiRequest("/api/v2/finance/accounts/transfer", {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          source_account_id: Number(source), destination_account_id: Number(destination),
          amount, comment: values.get("comment") || ""
        })
      });
      form.elements.amount.value = "";
      form.elements.comment.value = "";
      await showDashboard();
      document.getElementById("dashboard-note").textContent = "Перевод между счетами выполнен.";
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

  const quickTaskForm = document.getElementById("quick-task-form");
  if (quickTaskForm) {
    const repeatSelect = quickTaskForm.elements.repeat_interval;
    const dueInput = quickTaskForm.elements.due_at;
    const customNextInput = quickTaskForm.elements.custom_next_at;
    const customNextLabel = document.getElementById("quick-task-custom-next-wrap");
    const syncRepeatFields = () => {
      const recurring = repeatSelect?.value !== "once";
      if (dueInput) dueInput.required = recurring;
      const custom = repeatSelect?.value === "custom";
      if (customNextInput) {
        customNextInput.hidden = !custom;
        customNextInput.required = custom;
      }
      if (customNextLabel) customNextLabel.hidden = !custom;
    };
    repeatSelect?.addEventListener("change", syncRepeatFields);
    syncRepeatFields();
    quickTaskForm.addEventListener("submit", async (event) => {
      event.preventDefault();
      const form = event.currentTarget;
      const input = form.elements.title;
      const button = form.querySelector('button[type="submit"]');
      const repeatInterval = form.elements.repeat_interval?.value || "once";
      const dueAt = form.elements.due_at.value || null;
      const customNextAt = form.elements.custom_next_at?.value || null;
      if (repeatInterval !== "once" && !dueAt) {
        dueInput.reportValidity();
        document.getElementById("dashboard-note").textContent = "Для повторяющейся задачи укажите срок.";
        return;
      }
      if (repeatInterval === "custom" && (!customNextAt || Date.parse(customNextAt) <= Date.parse(dueAt))) {
        customNextInput?.reportValidity();
        document.getElementById("dashboard-note").textContent = "Следующее выполнение должно быть позже текущего срока.";
        return;
      }
      button.disabled = true;
      try {
        await apiRequest("/api/v2/tasks", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            title: input.value,
            due_at: dueAt,
            repeat_interval: repeatInterval,
            custom_next_at: repeatInterval === "custom" ? customNextAt : null,
            assigned_user_ids: Array.from(
              form.querySelectorAll('input[name="assigned_user_ids"]:checked'),
              (checkbox) => Number(checkbox.value)
            )
          })
        });
        form.reset();
        syncRepeatFields();
        await showDashboard();
      } catch (error) {
        document.getElementById("dashboard-note").textContent = error.message;
      } finally {
        button.disabled = false;
      }
    });
  }

  const historyToggle = document.getElementById("shopping-history-toggle");
  const historyList = document.getElementById("shopping-history-list");
  const selectedHistoryIds = new Set();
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
      if (!result.items.length) return;
      selectedHistoryIds.clear();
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
        const selectLabel = document.createElement("label");
        selectLabel.className = "fc-task-select";
        const selectItem = document.createElement("input");
        selectItem.type = "checkbox";
        selectItem.setAttribute("aria-label", "Выбрать покупку " + entry.title);
        selectItem.addEventListener("change", () => {
          if (selectItem.checked) selectedHistoryIds.add(Number(entry.id));
          else selectedHistoryIds.delete(Number(entry.id));
          bulkRepeat.textContent = "Повторить выбранные (" + selectedHistoryIds.size + ")";
          bulkRepeat.disabled = selectedHistoryIds.size === 0;
        });
        selectLabel.append(selectItem, document.createTextNode(" Выбрать"));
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
        const repeat = document.createElement("button");
        repeat.type = "button";
        repeat.className = "fc-small-button";
        repeat.textContent = "Повторить";
        repeat.setAttribute("aria-label", "Добавить копию в список: " + entry.title);
        repeat.addEventListener("click", async () => {
          repeat.disabled = true;
          try {
            const repeated = await apiRequest("/api/v2/shopping/items/history/repeat", {
              method: "POST", headers: { "Content-Type": "application/json" },
              body: JSON.stringify({ item_ids: [entry.id] })
            });
            historyList.hidden = true;
            historyToggle.setAttribute("aria-expanded", "false");
            historyToggle.textContent = "История покупок";
            await showDashboard();
            document.getElementById("dashboard-note").textContent =
              repeated.created_count === 1 ? "Копия добавлена в текущий список покупок." : "Покупки добавлены.";
          } catch (error) {
            document.getElementById("dashboard-note").textContent = error.message;
            repeat.disabled = false;
          }
        });
        row.append(selectLabel, copy, restore, repeat);
        historyList.append(row);
      });
      const bulkRepeat = document.createElement("button");
      bulkRepeat.type = "button";
      bulkRepeat.className = "fc-small-button";
      bulkRepeat.textContent = "Повторить выбранные (0)";
      bulkRepeat.disabled = true;
      bulkRepeat.addEventListener("click", async () => {
        if (!selectedHistoryIds.size) return;
        bulkRepeat.disabled = true;
        try {
          const repeated = await apiRequest("/api/v2/shopping/items/history/repeat", {
            method: "POST", headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ item_ids: [...selectedHistoryIds] })
          });
          selectedHistoryIds.clear();
          historyList.hidden = true;
          historyToggle.setAttribute("aria-expanded", "false");
          historyToggle.textContent = "История покупок";
          await showDashboard();
          document.getElementById("dashboard-note").textContent = "В список добавлено товаров: " + repeated.created_count + ".";
        } catch (error) {
          document.getElementById("dashboard-note").textContent = error.message;
          bulkRepeat.disabled = selectedHistoryIds.size === 0;
        }
      });
      historyList.prepend(bulkRepeat);
      const repeatableStores = [...new Set(result.items.map(entry => (entry.store_name || "").trim()).filter(Boolean))];
      if (repeatableStores.length) {
        const storeRepeat = document.createElement("div");
        storeRepeat.className = "fc-shopping-history-repeat-store";
        const storeSelect = document.createElement("select");
        storeSelect.setAttribute("aria-label", "Магазин для повторения покупок");
        repeatableStores.forEach(storeName => {
          const option = document.createElement("option");
          option.value = storeName;
          option.textContent = storeName;
          storeSelect.append(option);
        });
        const repeatStore = document.createElement("button");
        repeatStore.type = "button";
        repeatStore.className = "fc-small-button";
        repeatStore.textContent = "Повторить покупки магазина";
        repeatStore.addEventListener("click", async () => {
          repeatStore.disabled = true;
          try {
            const repeated = await apiRequest("/api/v2/shopping/items/history/repeat-store", {
              method: "POST", headers: { "Content-Type": "application/json" },
              body: JSON.stringify({ store_name: storeSelect.value })
            });
            historyList.hidden = true;
            historyToggle.setAttribute("aria-expanded", "false");
            historyToggle.textContent = "История покупок";
            await showDashboard();
            document.getElementById("dashboard-note").textContent =
              "Добавлено товаров из магазина «" + storeSelect.value + "»: " + repeated.created_count + ".";
          } catch (error) {
            document.getElementById("dashboard-note").textContent = error.message;
            repeatStore.disabled = false;
          }
        });
        storeRepeat.append(storeSelect, repeatStore);
        const repeatDateInput = document.createElement("input");
        repeatDateInput.type = "date";
        repeatDateInput.setAttribute("aria-label", "Дата чека для повторения");
        const repeatDate = document.createElement("button");
        repeatDate.type = "button";
        repeatDate.className = "fc-small-button";
        repeatDate.textContent = "Повторить чек за дату";
        repeatDate.addEventListener("click", async () => {
          if (!repeatDateInput.value) {
            document.getElementById("dashboard-note").textContent = "Выберите дату покупки.";
            repeatDateInput.focus();
            return;
          }
          repeatDate.disabled = true;
          try {
            const repeated = await apiRequest("/api/v2/shopping/items/history/repeat-date", {
              method: "POST", headers: { "Content-Type": "application/json" },
              body: JSON.stringify({ purchase_date: repeatDateInput.value, store_name: storeSelect.value })
            });
            historyList.hidden = true;
            historyToggle.setAttribute("aria-expanded", "false");
            historyToggle.textContent = "История покупок";
            await showDashboard();
            document.getElementById("dashboard-note").textContent =
              "Из чека «" + storeSelect.value + "» за " + repeatDateInput.value + " добавлено товаров: " + repeated.created_count + ".";
          } catch (error) {
            document.getElementById("dashboard-note").textContent = error.message;
            repeatDate.disabled = false;
          }
        });
        storeRepeat.append(repeatDateInput, repeatDate);
        historyList.append(storeRepeat);
        const repeatLatest = document.createElement("button");
        repeatLatest.type = "button";
        repeatLatest.className = "fc-small-button";
        repeatLatest.textContent = "Повторить последний чек";
        repeatLatest.addEventListener("click", async () => {
          repeatLatest.disabled = true;
          try {
            const repeated = await apiRequest("/api/v2/shopping/items/history/repeat-latest-store", {
              method: "POST", headers: { "Content-Type": "application/json" },
              body: JSON.stringify({ store_name: storeSelect.value })
            });
            historyList.hidden = true;
            historyToggle.setAttribute("aria-expanded", "false");
            historyToggle.textContent = "История покупок";
            await showDashboard();
            document.getElementById("dashboard-note").textContent =
              "Из последнего чека «" + storeSelect.value + "» добавлено товаров: " + repeated.created_count + ".";
          } catch (error) {
            document.getElementById("dashboard-note").textContent = error.message;
            repeatLatest.disabled = false;
          }
        });
        storeRepeat.append(repeatLatest);
      }
      const clearHistory = document.getElementById("shopping-history-clear");
      if (clearHistory) clearHistory.hidden = result.items.length === 0;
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

  const receiptsToggle = document.getElementById("shopping-receipts-toggle");
  const receiptsList = document.getElementById("shopping-receipts-list");
  receiptsToggle?.addEventListener("click", async () => {
    const opening = receiptsList.hidden; receiptsList.hidden = !opening;
    receiptsToggle.setAttribute("aria-expanded", String(opening)); receiptsToggle.textContent = opening ? "Скрыть историю чеков" : "История чеков";
    if (!opening) return;
    receiptsList.replaceChildren();
    try {
      const result = await apiRequest("/api/v2/shopping/items/receipts?limit=50");
      if (!result.items.length) return;
      result.items.forEach((receipt) => {
        const row = document.createElement("div"); row.className = "fc-data-row fc-shopping-receipt-row";
        const copy = document.createElement("span"); copy.className = "fc-shopping-copy";
        const title = document.createElement("strong"); title.textContent = receipt.store_name || "Покупка без магазина";
        const meta = document.createElement("small"); meta.textContent = new Date(receipt.purchased_at).toLocaleString("ru-RU") + " · " + receipt.item_count + " позиций";
        const total = document.createElement("strong"); total.className = "fc-shopping-receipt-amount"; total.textContent = Number(receipt.total).toLocaleString("ru-RU", { minimumFractionDigits: 2, maximumFractionDigits: 2 }) + " ₽";
        const open = document.createElement("button"); open.type = "button"; open.className = "fc-small-button"; open.textContent = "Чек";
        open.addEventListener("click", async () => {
          open.disabled = true;
          try {
            const detail = await apiRequest("/api/v2/shopping/items/receipts/" + receipt.id);
            document.getElementById("shopping-receipt-title").textContent = "Чек №" + detail.id;
            document.getElementById("shopping-receipt-meta").textContent = (detail.store_name || "Без магазина") + " · " + new Date(detail.purchased_at).toLocaleString("ru-RU");
            const items = document.getElementById("shopping-receipt-items"); items.replaceChildren();
            detail.items.forEach((entry) => { const line = document.createElement("p"); line.className = "fc-data-row"; line.textContent = entry.title + (entry.quantity ? " · " + entry.quantity : ""); items.append(line); });
            document.getElementById("shopping-receipt-total").textContent = "Итого: " + Number(detail.total).toLocaleString("ru-RU", { minimumFractionDigits: 2, maximumFractionDigits: 2 }) + " ₽";
            document.getElementById("shopping-receipt-repeat").dataset.receiptId = String(detail.id); document.getElementById("shopping-receipt-dialog").showModal();
          } catch (error) { document.getElementById("dashboard-note").textContent = error.message; }
          finally { open.disabled = false; }
        });
        copy.append(title, meta); row.append(copy, total, open); receiptsList.append(row);
      });
      if (result.total > result.items.length) { const more = document.createElement("p"); more.className = "fc-list-empty"; more.textContent = "Показаны последние " + result.items.length + " из " + result.total + " чеков."; receiptsList.append(more); }
    } catch (error) { const failed = document.createElement("p"); failed.className = "fc-list-empty"; failed.textContent = error.message; receiptsList.append(failed); }
  });
  document.querySelector('[data-shopping-tab="archive"]')?.addEventListener("click", () => {
    if (historyList && historyList.hidden) historyToggle?.click();
    if (receiptsList && receiptsList.hidden) receiptsToggle?.click();
  });
  const syncShoppingArchive = () => {
    const historyArchive = document.getElementById("shopping-history-archive-list");
    const receiptsArchive = document.getElementById("shopping-receipts-archive-list");
    if (historyArchive && historyList) historyArchive.replaceChildren(...[...historyList.children].map((node) => node.cloneNode(true)));
    if (receiptsArchive && receiptsList) receiptsArchive.replaceChildren(...[...receiptsList.children].map((node) => node.cloneNode(true)));
  };
  if (typeof MutationObserver !== "undefined") {
    if (historyList) new MutationObserver(syncShoppingArchive).observe(historyList, { childList: true, subtree: true });
    if (receiptsList) new MutationObserver(syncShoppingArchive).observe(receiptsList, { childList: true, subtree: true });
  }

  document.getElementById("shopping-receipt-repeat")?.addEventListener("click", async (event) => {
    const button = event.currentTarget; const receiptId = button.dataset.receiptId; if (!receiptId) return; button.disabled = true;
    try {
      const result = await apiRequest("/api/v2/shopping/items/receipts/" + receiptId + "/repeat", { method: "POST" });
      document.getElementById("shopping-receipt-dialog").close(); await showDashboard();
      document.getElementById("dashboard-note").textContent = "В список добавлено товаров из чека: " + result.created_count + ".";
    } catch (error) { document.getElementById("dashboard-note").textContent = error.message; }
    finally { button.disabled = false; }
  });

  document.getElementById("shopping-history-clear")?.addEventListener("click", async (event) => {
    const button = event.currentTarget;
    if (!window.confirm("Удалить всю историю купленных товаров этой семьи? Активный список не изменится.")) return;
    button.disabled = true;
    try {
      const result = await apiRequest("/api/v2/shopping/items/purchased", { method: "DELETE" });
      historyList.replaceChildren();
      const empty = document.createElement("p");
      empty.className = "fc-list-empty";
      empty.textContent = "История очищена. Удалено товаров: " + result.deleted_count + ".";
      historyList.append(empty);
      button.hidden = true;
      await showDashboard();
    } catch (error) {
      document.getElementById("dashboard-note").textContent = error.message;
    } finally {
      button.disabled = false;
    }
  });

  const shoppingStoreDialog = document.getElementById("shopping-stores-dialog");
  const shoppingStoreManagerList = document.getElementById("shopping-stores-manage-list");

  async function renderShoppingStoreManager() {
    if (!shoppingStoreManagerList) return;
    shoppingStoreManagerList.replaceChildren();
    try {
      const result = await apiRequest("/api/v2/shopping/items/stores");
      if (!result.items?.length) {
        const empty = document.createElement("p");
        empty.className = "fc-list-empty";
        empty.textContent = "Магазинов пока нет. Добавьте первый выше.";
        shoppingStoreManagerList.append(empty);
        return;
      }
      result.items.forEach((store) => {
        const row = document.createElement("div");
        row.className = "fc-shopping-store-row";
        const input = document.createElement("input");
        input.value = store.store_name;
        input.maxLength = 100;
        input.setAttribute("aria-label", "Название магазина " + store.store_name);
        const save = document.createElement("button");
        save.type = "button"; save.className = "fc-small-button"; save.textContent = "Сохранить";
        save.addEventListener("click", async () => {
          save.disabled = true;
          try {
            await apiRequest("/api/v2/shopping/items/stores/" + store.id, {
              method: "PATCH", headers: { "Content-Type": "application/json" },
              body: JSON.stringify({ name: input.value })
            });
            await renderShoppingStoreManager();
            await showDashboard();
          } catch (error) {
            document.getElementById("dashboard-note").textContent = error.message;
            save.disabled = false;
          }
        });
        const remove = document.createElement("button");
        remove.type = "button"; remove.className = "fc-text-button"; remove.textContent = "Удалить";
        remove.addEventListener("click", async () => {
          if (!window.confirm("Удалить магазин «" + store.store_name + "»? История чеков сохранится.")) return;
          remove.disabled = true;
          try {
            await apiRequest("/api/v2/shopping/items/stores/" + store.id, { method: "DELETE" });
            await renderShoppingStoreManager();
            await showDashboard();
          } catch (error) {
            document.getElementById("dashboard-note").textContent = error.message;
            remove.disabled = false;
          }
        });
        row.append(input, save, remove);
        shoppingStoreManagerList.append(row);
      });
    } catch (error) {
      shoppingStoreManagerList.textContent = error.message;
    }
  }

  document.getElementById("shopping-stores-manage")?.addEventListener("click", async () => {
    if (typeof shoppingStoreDialog?.showModal === "function") shoppingStoreDialog.showModal();
    await renderShoppingStoreManager();
  });

  document.getElementById("shopping-store-create-form")?.addEventListener("submit", async (event) => {
    event.preventDefault();
    const form = event.currentTarget;
    const input = form.elements.name;
    const button = form.querySelector('button[type="submit"]');
    button.disabled = true;
    try {
      await apiRequest("/api/v2/shopping/items/stores", {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ name: input.value })
      });
      form.reset();
      await renderShoppingStoreManager();
      await showDashboard();
    } catch (error) {
      document.getElementById("dashboard-note").textContent = error.message;
    } finally {
      button.disabled = false;
    }
  });

  const updateShoppingSelectionControls = () => {
    const count = selectedShoppingIds.size;
    const selectionBar = document.getElementById("shopping-selection-bar");
    if (selectionBar) selectionBar.hidden = !shoppingSelectionMode && count === 0;
    const selectionToggle = document.getElementById("shopping-selection-toggle");
    if (selectionToggle) {
      selectionToggle.textContent = shoppingSelectionMode || count ? "Готово" : "Выбрать";
      selectionToggle.setAttribute("aria-expanded", String(shoppingSelectionMode || count > 0));
    }

    const countNode = document.getElementById("shopping-selected-count");
    const deleteButton = document.getElementById("shopping-delete-selected");
    const selectAll = document.getElementById("shopping-select-all");
    if (countNode) countNode.textContent = "Выбрано: " + count;
    if (deleteButton) deleteButton.disabled = count === 0;
    const visible = latestDashboardSnapshot?.shopping?.items || [];
    if (selectAll) {
      selectAll.checked = visible.length > 0 && visible.every((item) => selectedShoppingIds.has(item.id));
      selectAll.indeterminate = count > 0 && !selectAll.checked;
    }
  };
  const shoppingTrashDialog = document.getElementById("shopping-trash-dialog");
  document.getElementById("shopping-trash-open")?.addEventListener("click", () => {
    if (typeof shoppingTrashDialog?.showModal === "function") shoppingTrashDialog.showModal();
  });
  document.getElementById("shopping-trash-select")?.addEventListener("click", () => {
    shoppingSelectionMode = true;
    shoppingTrashDialog?.close();
    if (latestDashboardSnapshot) renderDashboard(latestDashboardSnapshot);
    updateShoppingSelectionControls();
  });
  document.getElementById("shopping-selection-toggle")?.addEventListener("click", () => {
    shoppingSelectionMode = !shoppingSelectionMode;
    if (!shoppingSelectionMode) selectedShoppingIds.clear();
    if (latestDashboardSnapshot) renderDashboard(latestDashboardSnapshot);
    updateShoppingSelectionControls();
  });
  document.getElementById("shopping-select-all")?.addEventListener("change", (event) => {
    const items = latestDashboardSnapshot?.shopping?.items || [];
    if (event.currentTarget.checked) items.forEach((item) => selectedShoppingIds.add(item.id));
    else selectedShoppingIds.clear();
    if (latestDashboardSnapshot) renderDashboard(latestDashboardSnapshot);
    updateShoppingSelectionControls();
  });
  const deleteShoppingItems = async (ids) => {
    if (!ids.length) return;
    const button = document.getElementById("shopping-delete-selected");
    if (button) button.disabled = true;
    try {
      for (const id of ids) await apiRequest("/api/v2/shopping/items/" + id, { method: "DELETE" });
      ids.forEach((id) => selectedShoppingIds.delete(id));
      await showDashboard();
      updateShoppingSelectionControls();
    } catch (error) {
      document.getElementById("dashboard-note").textContent = "Удалено не всё: " + error.message;
      await showDashboard();
    } finally { if (button) button.disabled = selectedShoppingIds.size === 0; }
  };
  document.getElementById("shopping-delete-selected")?.addEventListener("click", () => {
    const ids = [...selectedShoppingIds];
    if (ids.length && window.confirm("Удалить выбранные товары (" + ids.length + ")?")) deleteShoppingItems(ids);
  });
  document.getElementById("shopping-trash-delete-all")?.addEventListener("click", () => {
    const ids = (latestDashboardSnapshot?.shopping?.items || []).map((item) => item.id);
    if (!ids.length) {
      document.getElementById("dashboard-note").textContent = "Корзина уже пуста.";
      shoppingTrashDialog?.close();
      return;
    }
    if (!window.confirm("Удалить всю корзину (" + ids.length + " товаров)? Это действие нельзя отменить.")) return;
    shoppingTrashDialog?.close();
    selectedShoppingIds.clear();
    shoppingSelectionMode = false;
    deleteShoppingItems(ids);
  });

  const quickShoppingForm = document.getElementById("quick-shopping-form");
  const quickStorePicker = quickShoppingForm?.elements.store_name;
  quickStorePicker?.addEventListener("change", async () => {
    if (quickStorePicker.value !== "__manage_stores__") {
      quickStorePicker.dataset.previousValue = quickStorePicker.value;
      return;
    }
    quickStorePicker.value = quickStorePicker.dataset.previousValue || "";
    const dialog = document.getElementById("shopping-stores-dialog");
    if (typeof dialog?.showModal === "function") dialog.showModal();
    await renderShoppingStoreManager();
  });
  const productInput = quickShoppingForm?.elements.title;
  const productSuggestions = document.getElementById("shopping-product-suggestions");
  let productSuggestionSequence = 0;
  const clearProductEntry = () => {
    if (productInput) productInput.value = "";
    if (productSuggestions) { productSuggestions.hidden = true; productSuggestions.replaceChildren(); }
    productInput?.focus({ preventScroll: true });
  };
  const addShoppingProduct = async (title, quantity = "") => {
    const storeName = quickStorePicker?.value === "__manage_stores__" ? "" : (quickStorePicker?.value || "");
    return apiRequest("/api/v2/shopping/items", {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ title: String(title || "").trim(), quantity, store_name: storeName })
    });
  };
  productInput?.addEventListener("input", async () => {
    const query = productInput.value.trim();
    const sequence = ++productSuggestionSequence;
    if (!query) { productSuggestions.hidden = true; productSuggestions.replaceChildren(); return; }
    try {
      const result = await apiRequest("/api/v2/shopping/items/suggestions?q=" + encodeURIComponent(query));
      if (sequence !== productSuggestionSequence || productInput.value.trim() !== query) return;
      productSuggestions.replaceChildren();
      (result.items || []).forEach((name) => {
        const option = document.createElement("button");
        option.type = "button";
        option.className = "fc-product-suggestion";
        option.setAttribute("role", "option");
        option.textContent = name;
        option.addEventListener("pointerdown", (event) => {
          if (event.pointerType === "mouse") event.preventDefault();
        });
        option.addEventListener("click", async (event) => {
          event.preventDefault();
          const submit = quickShoppingForm.querySelector('button[type="submit"]');
          submit.disabled = true;
          productSuggestions.hidden = true;
          try {
            await addShoppingProduct(name, "");
            clearProductEntry();
            await showDashboard();
            productInput?.focus({ preventScroll: true });
          } catch (error) {
            document.getElementById("dashboard-note").textContent = "Не удалось добавить «" + name + "»: " + error.message;
          } finally { submit.disabled = false; }
        });
        productSuggestions.append(option);
      });
      productSuggestions.hidden = !(result.items || []).length;
    } catch (_) { productSuggestions.hidden = true; }
  });

  const voiceButton = document.getElementById("shopping-voice-button");
  const voiceStopButton = document.getElementById("shopping-voice-stop");
  const voicePanel = document.getElementById("shopping-voice-panel");
  const voiceStatus = document.getElementById("shopping-voice-status");
  const voiceTranscript = document.getElementById("shopping-voice-transcript");
  const voiceMeter = document.getElementById("shopping-voice-meter");
  const SpeechRecognitionAPI = window.SpeechRecognition || window.webkitSpeechRecognition;
  let activeRecognition = null;
  let voiceFinalTranscript = "";
  let voiceStream = null;
  let voiceAudioContext = null;
  let voiceAnimationFrame = 0;
  let voiceFinalizing = false;
  const splitDictatedProducts = (phrase) => {
    const normalized = String(phrase || "").replace(/[.!?]+$/g, "").trim();
    if (!normalized) return [];
    const explicitParts = normalized.split(/[,;\n]+|\s+и\s+/i).map((part) => part.trim()).filter(Boolean);
    const splitWordsSmartly = (part) => {
      const words = part.replace(/^(?:и|а)\s+/i, "").split(/\s+/).filter(Boolean);
      if (words.length < 2) return words;
      const connectors = new Set(["без", "с", "со", "для", "из", "от", "до", "на", "в", "во", "к", "по", "под", "над", "при"]);
      const products = [];
      let pending = "";
      words.forEach((word) => {
        if (connectors.has(word.toLocaleLowerCase("ru-RU"))) {
          pending = pending ? pending + " " + word : word;
          return;
        }
        const item = pending ? pending + " " + word : word;
        products.push(item);
        pending = "";
      });
      if (pending && products.length) products[products.length - 1] += " " + pending;
      else if (pending) products.push(pending);
      return products;
    };
    return explicitParts.flatMap((part) => splitWordsSmartly(part))
      .map((item) => item.trim().replace(/\s+/g, " "))
      .filter((item) => item.length > 1);
  };
  const stopVoiceMeter = () => {
    if (voiceAnimationFrame) cancelAnimationFrame(voiceAnimationFrame);
    voiceAnimationFrame = 0;
    voiceStream?.getTracks().forEach((track) => track.stop());
    voiceStream = null;
    if (voiceAudioContext && voiceAudioContext.state !== "closed") voiceAudioContext.close().catch(() => {});
    voiceAudioContext = null;
    voiceMeter?.style.setProperty("--voice-level", "0.12");
  };
  const startVoiceMeter = async () => {
    if (!navigator.mediaDevices?.getUserMedia || !(window.AudioContext || window.webkitAudioContext)) return;
    try {
      voiceStream = await navigator.mediaDevices.getUserMedia({ audio: true });
      const AudioContextClass = window.AudioContext || window.webkitAudioContext;
      voiceAudioContext = new AudioContextClass();
      const source = voiceAudioContext.createMediaStreamSource(voiceStream);
      const analyser = voiceAudioContext.createAnalyser();
      analyser.fftSize = 128;
      source.connect(analyser);
      const samples = new Uint8Array(analyser.frequencyBinCount);
      const draw = () => {
        analyser.getByteTimeDomainData(samples);
        let energy = 0;
        for (const sample of samples) { const delta = (sample - 128) / 128; energy += delta * delta; }
        const level = Math.min(1, Math.max(0.08, Math.sqrt(energy / samples.length) * 4.5));
        voiceMeter?.style.setProperty("--voice-level", String(level));
        voiceAnimationFrame = requestAnimationFrame(draw);
      };
      draw();
    } catch (_) {
      // Speech recognition can still work even when the browser denies the separate meter stream.
    }
  };
  const finishVoiceCapture = async () => {
    if (voiceFinalizing) return;
    voiceFinalizing = true;
    stopVoiceMeter();
    const phrase = voiceFinalTranscript.trim();
    const products = splitDictatedProducts(phrase);
    if (voicePanel) voicePanel.hidden = true;
    if (voiceButton) voiceButton.hidden = false;
    if (voiceStopButton) voiceStopButton.hidden = true;
    if (!products.length) {
      if (voiceStatus) voiceStatus.textContent = phrase ? "Не удалось разделить диктовку на товары." : "Ничего не распознано. Попробуйте ещё раз.";
      voiceFinalizing = false;
      return;
    }
    let added = 0;
    try {
      for (const title of products) { await addShoppingProduct(title); added += 1; }
      if (voiceStatus) voiceStatus.textContent = "Добавлено отдельных товаров: " + added + ".";
      clearProductEntry();
      await showDashboard();
      productInput?.focus({ preventScroll: true });
    } catch (error) {
      if (voiceStatus) voiceStatus.textContent = "Добавлено " + added + " из " + products.length + ". " + error.message;
      await showDashboard();
    } finally { voiceFinalizing = false; }
  };
  voiceButton?.addEventListener("click", async () => {
    if (!SpeechRecognitionAPI) {
      if (voiceStatus) voiceStatus.textContent = "Голосовой ввод недоступен в этом браузере. Введите товары вручную.";
      return;
    }
    const recognition = new SpeechRecognitionAPI();
    activeRecognition = recognition;
    voiceFinalTranscript = "";
    voiceFinalizing = false;
    recognition.lang = "ru-RU";
    recognition.interimResults = true;
    recognition.continuous = true;
    recognition.maxAlternatives = 1;
    recognition.onresult = (event) => {
      let interim = "";
      for (let index = event.resultIndex; index < event.results.length; index += 1) {
        const result = event.results[index];
        const transcript = result[0]?.transcript || "";
        if (result.isFinal) voiceFinalTranscript += " " + transcript;
        else interim += transcript;
      }
      if (voiceTranscript) voiceTranscript.textContent = (voiceFinalTranscript + " " + interim).trim() || "Слушаю вас…";
      if (voiceStatus) voiceStatus.textContent = "Идёт запись голосового списка.";
    };
    recognition.onerror = (event) => {
      if (voiceStatus) voiceStatus.textContent = event.error === "not-allowed"
        ? "Разрешите доступ к микрофону в настройках браузера."
        : "Проблема распознавания: " + event.error;
    };
    recognition.onend = () => {
      activeRecognition = null;
      finishVoiceCapture();
    };
    if (voicePanel) voicePanel.hidden = false;
    if (voiceButton) voiceButton.hidden = true;
    if (voiceStopButton) voiceStopButton.hidden = false;
    if (voiceTranscript) voiceTranscript.textContent = "Слушаю вас…";
    if (voiceStatus) voiceStatus.textContent = "Идёт запись. Нажмите «Стоп», когда закончите.";
    startVoiceMeter();
    try { recognition.start(); }
    catch (_) {
      if (voiceStatus) voiceStatus.textContent = "Не удалось запустить микрофон. Повторите попытку.";
      if (voicePanel) voicePanel.hidden = true;
      if (voiceButton) voiceButton.hidden = false;
      if (voiceStopButton) voiceStopButton.hidden = true;
      stopVoiceMeter();
    }
  });
  voiceStopButton?.addEventListener("click", () => {
    if (activeRecognition) activeRecognition.stop();
  });

  productInput?.addEventListener("keydown", (event) => {
    if (event.key === "Escape") productSuggestions.hidden = true;
  });
  document.addEventListener("click", (event) => {
    if (!quickShoppingForm?.contains(event.target) && !productSuggestions?.contains(event.target)) {
      if (productSuggestions) productSuggestions.hidden = true;
    }
  });

  document.getElementById("quick-shopping-form")?.addEventListener("submit", async (event) => {
    event.preventDefault();
    const form = event.currentTarget;
    const title = String(form.elements.title.value || "").trim();
    if (!title) return;
    const submit = form.querySelector('button[type="submit"]');
    submit.disabled = true;
    try {
      await addShoppingProduct(title, "");
      clearProductEntry();
      await showDashboard();
      productInput?.focus({ preventScroll: true });
    } catch (error) {
      document.getElementById("dashboard-note").textContent = error.message;
    } finally { submit.disabled = false; }
  });

  document.getElementById("quick-recipe-form")?.addEventListener("submit", async (event) => {
    event.preventDefault();
    const form = event.currentTarget;
    const values = new FormData(form);
    const button = form.querySelector('button[type="submit"]');
    button.disabled = true;
    try {
      const recipeId = form.dataset.recipeId;
      await apiRequest(recipeId ? "/api/v2/recipes/" + recipeId : "/api/v2/recipes", {
        method: recipeId ? "PATCH" : "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ title: values.get("title"), category: values.get("category") || "Другое",
          ingredients: values.get("ingredients"), instructions: values.get("instructions") || "", is_shared: values.get("is_shared") === "on" })
      });
      form.reset(); form.dataset.recipeId = "";
      const editorDialog = document.getElementById("recipe-editor-dialog");
      if (editorDialog && typeof editorDialog.close === "function") editorDialog.close();
      else if (editorDialog) { editorDialog.removeAttribute("open"); editorDialog.style.display = ""; editorDialog.style.position = ""; editorDialog.style.zIndex = ""; editorDialog.style.inset = ""; }
      await showDashboard();
    } catch (error) {
      const recipeError = document.getElementById("recipe-form-error");
      if (recipeError) {
        recipeError.textContent = error.message || "Не удалось сохранить рецепт. Проверьте поля и повторите попытку.";
        recipeError.hidden = false;
      }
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

  document.getElementById("meal-slot-dialog-form")?.addEventListener("submit", async (event) => {
    event.preventDefault();
    const hiddenForm = document.getElementById("quick-meal-form");
    const recipeId = document.getElementById("meal-slot-recipe").value;
    const customTitle = document.getElementById("meal-slot-custom-title").value.trim();
    hiddenForm.elements.day_index.value = document.getElementById("meal-slot-day").value;
    hiddenForm.elements.meal_type.value = document.getElementById("meal-slot-type").value;
    const submit = event.currentTarget.querySelector('button[type="submit"]');
    submit.disabled = true;
    try {
      await apiRequest("/api/v2/meals/week/" + hiddenForm.elements.day_index.value + "/" + hiddenForm.elements.meal_type.value, {
        method: "PUT", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ recipe_id: recipeId ? Number(recipeId) : null, custom_title: customTitle })
      });
      document.getElementById("meal-slot-dialog").close();
      // Keep the user inside the Menu tab after a successful save and make the
      // server-confirmed result visible rather than appearing to reset the app.
      setShoppingTab("menu");
      await showDashboard();
      const savedDay = ["Понедельник","Вторник","Среда","Четверг","Пятница","Суббота","Воскресенье"][Number(hiddenForm.elements.day_index.value)];
      const savedMeal = { breakfast: "завтрак", lunch: "обед", dinner: "ужин" }[hiddenForm.elements.meal_type.value];
      document.getElementById("dashboard-note").textContent = "Сохранено в меню: " + savedDay + " · " + savedMeal + ".";
    } catch (error) {
      document.getElementById("dashboard-note").textContent = "Не удалось сохранить меню: " + error.message;
    } finally { submit.disabled = false; }
  });
  document.getElementById("meal-slot-clear")?.addEventListener("click", async () => {
    const form = document.getElementById("quick-meal-form");
    const button = document.getElementById("meal-slot-clear");
    const day = form.elements.day_index.value;
    const mealType = form.elements.meal_type.value;
    button.disabled = true;
    try {
      await apiRequest("/api/v2/meals/week/" + day + "/" + mealType, { method: "DELETE" });
      document.getElementById("meal-slot-dialog").close();
      await showDashboard();
    } catch (error) { document.getElementById("dashboard-note").textContent = error.message; }
    finally { button.disabled = false; }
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

  document.getElementById("weekly-menu-ingredients-open")?.addEventListener("click", () => {
    const ingredients = latestDashboardSnapshot?.meals?.ingredients || [];
    const options = document.getElementById("weekly-ingredients-options"); options.replaceChildren();
    if (!ingredients.length) { const empty = document.createElement("p"); empty.className = "fc-list-empty"; empty.textContent = "Сначала добавьте блюда в недельное меню."; options.append(empty); return; }
    ingredients.forEach((ingredient) => { const label = document.createElement("label"); label.className = "fc-check-line"; const checkbox = document.createElement("input"); checkbox.type = "checkbox"; checkbox.name = "ingredient"; checkbox.value = ingredient; checkbox.checked = true; label.append(checkbox, document.createTextNode(" " + ingredient)); options.append(label); });
    document.getElementById("weekly-ingredients-form").elements.store_name.value = quickShoppingForm?.elements.store_name.value || "";
    document.getElementById("weekly-ingredients-dialog").showModal();
  });
  document.getElementById("weekly-ingredients-form")?.addEventListener("submit", async (event) => {
    event.preventDefault(); const form = event.currentTarget;
    const selected = [...form.querySelectorAll('input[name="ingredient"]:checked')].map((node) => node.value);
    if (!selected.length) { document.getElementById("dashboard-note").textContent = "Отметьте хотя бы один ингредиент."; return; }
    const submit = form.querySelector('button[type="submit"]'); submit.disabled = true;
    try {
      const result = await apiRequest("/api/v2/meals/week/add-to-shopping", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ store_name: form.elements.store_name.value || "", selected_ingredients: selected }) });
      document.getElementById("weekly-ingredients-dialog").close(); await showDashboard();
      document.getElementById("dashboard-note").textContent = "Из меню добавлено: " + result.created_count + ". Уже есть в списке: " + result.skipped_count + ".";
    } catch (error) { document.getElementById("dashboard-note").textContent = error.message; }
    finally { submit.disabled = false; }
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
  document.getElementById("recipe-create-open")?.addEventListener("click", () => {
    const form = document.getElementById("quick-recipe-form");
    const dialog = document.getElementById("recipe-editor-dialog");
    try {
      if (!form || !dialog) throw new Error("Форма создания рецепта не найдена. Обновите страницу.");
      form.reset();
      form.dataset.recipeId = "";
      const recipeError = document.getElementById("recipe-form-error");
      if (recipeError) { recipeError.hidden = true; recipeError.textContent = ""; }
      const hasFamily = Boolean(latestDashboardSnapshot?.family?.id || latestDashboardSnapshot?.family?.name);
      form.elements.is_shared.disabled = !hasFamily;
      form.elements.is_shared.checked = hasFamily;
      const title = document.getElementById("recipe-editor-title");
      if (title) title.textContent = "Новый рецепт";
      const submit = form.querySelector('button[type="submit"]');
      if (submit) { submit.disabled = false; submit.textContent = "Сохранить рецепт"; }
      if (dialog.parentElement !== document.body) document.body.append(dialog);
      try {
        if (typeof dialog.showModal === "function") dialog.showModal();
        else throw new Error("Native dialog API is unavailable");
      } catch (_) {
        dialog.setAttribute("open", "");
        dialog.style.display = "block";
        dialog.style.position = "fixed";
        dialog.style.zIndex = "1000";
        dialog.style.inset = "auto 12px 12px auto";
      }
    } catch (error) {
      const note = document.getElementById("dashboard-note");
      if (note) note.textContent = error.message || "Не удалось открыть форму рецепта.";
      const recipeError = document.getElementById("recipe-form-error");
      if (recipeError) { recipeError.textContent = error.message; recipeError.hidden = false; }
    }
  });
  document.getElementById("recipe-detail-edit")?.addEventListener("click", () => {
    const recipeId = document.getElementById("recipe-detail-edit").dataset.recipeId;
    const recipe = (latestDashboardSnapshot?.meals?.recipes || []).find((item) => String(item.id) === recipeId);
    if (!recipe || recipe.owner_id !== latestDashboardSnapshot?.current_user_id) return;
    const form = document.getElementById("quick-recipe-form"); form.dataset.recipeId = String(recipe.id);
    const recipeError = document.getElementById("recipe-form-error");
    if (recipeError) { recipeError.hidden = true; recipeError.textContent = ""; }
    form.elements.title.value = recipe.title || ""; form.elements.category.value = recipe.category || "";
    form.elements.ingredients.value = recipe.ingredients || ""; form.elements.instructions.value = recipe.instructions || "";
    form.elements.is_shared.checked = Boolean(recipe.is_shared);
    form.elements.is_shared.disabled = !Boolean(latestDashboardSnapshot?.family?.id || latestDashboardSnapshot?.family?.name);
    document.getElementById("recipe-editor-title").textContent = "Редактировать рецепт";
    form.querySelector('button[type="submit"]').textContent = "Сохранить изменения";
    document.getElementById("recipe-detail-dialog").close(); document.getElementById("recipe-editor-dialog").showModal();
  });
  document.getElementById("recipe-detail-menu")?.addEventListener("click", () => {
    const recipeId = document.getElementById("recipe-detail-menu").dataset.recipeId;
    const hiddenForm = document.getElementById("quick-meal-form");
    hiddenForm.elements.day_index.value = String(selectedWeekDay);
    document.getElementById("meal-slot-day").value = String(selectedWeekDay);
    hiddenForm.elements.meal_type.value = "breakfast";
    document.getElementById("meal-slot-recipe").value = recipeId;
    document.getElementById("meal-slot-custom-title").value = "";
    document.getElementById("meal-slot-type").value = "breakfast";
    document.getElementById("meal-slot-title").textContent = "Добавить рецепт · " + ["Понедельник","Вторник","Среда","Четверг","Пятница","Суббота","Воскресенье"][selectedWeekDay];
    document.getElementById("recipe-detail-dialog").close();
    setShoppingTab("menu");
    document.getElementById("meal-slot-dialog").showModal();
  });
  document.querySelectorAll("[data-dialog-close]").forEach((button) => {
    button.addEventListener("click", () => {
      const dialog = document.getElementById(button.dataset.dialogClose);
      if (!dialog) return;
      if (typeof dialog.close === "function") dialog.close();
      else { dialog.removeAttribute("open"); dialog.style.display = ""; dialog.style.position = ""; dialog.style.zIndex = ""; dialog.style.inset = ""; }
    });
  });
  document.getElementById("shopping-item-edit-form")?.addEventListener("submit", async (event) => {
    event.preventDefault();
    const form = event.currentTarget;
    const values = new FormData(form);
    const id = Number(values.get("item_id"));
    const submit = form.querySelector('button[type="submit"]');
    submit.disabled = true;
    try {
      await apiRequest("/api/v2/shopping/items/" + id, { method: "PATCH", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ title: values.get("title"), quantity: values.get("quantity") || "", store_name: values.get("store_name") || "", notes: values.get("notes") || "" }) });
      document.getElementById("shopping-item-dialog").close();
      await showDashboard();
    } catch (error) { document.getElementById("dashboard-note").textContent = error.message; }
    finally { submit.disabled = false; }
  });
  document.getElementById("shopping-item-delete")?.addEventListener("click", async () => {
    const form = document.getElementById("shopping-item-edit-form");
    const id = Number(form.elements.item_id.value);
    const button = document.getElementById("shopping-item-delete");
    if (!id || !window.confirm("Удалить этот товар из списка?")) return;
    button.disabled = true;
    try { await apiRequest("/api/v2/shopping/items/" + id, { method: "DELETE" }); document.getElementById("shopping-item-dialog").close(); await showDashboard(); }
    catch (error) { document.getElementById("dashboard-note").textContent = error.message; }
    finally { button.disabled = false; }
  });
  document.getElementById("shopping-checkout-form")?.addEventListener("submit", async (event) => {
    event.preventDefault();
    const form = event.currentTarget;
    const values = new FormData(form);
    const amount = String(values.get("receipt_total") || "").trim();
    const itemIds = JSON.parse(values.get("item_ids") || "[]");
    if (!Array.isArray(itemIds) || !itemIds.length) {
      document.getElementById("dashboard-note").textContent = "Сначала отметьте купленные товары галочками.";
      return;
    }
    const store = String(values.get("store_name") || "").trim();
    const addToBudget = values.get("add_to_budget") === "on";
    const submit = form.querySelector('button[type="submit"]');
    if (!amount || !Number.isFinite(Number(amount)) || Number(amount) <= 0) {
      document.getElementById("dashboard-note").textContent = "Укажите сумму чека больше нуля."; form.elements.receipt_total.focus(); return;
    }
    submit.disabled = true;
    try {
      const receipt = await apiRequest("/api/v2/shopping/items/checkout", { method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ store_name: store, receipt_total: Number(Number(amount).toFixed(2)), add_to_budget: addToBudget,
          item_ids: JSON.parse(values.get("item_ids") || "[]") }) });
      document.getElementById("shopping-checkout-dialog").close();
      (JSON.parse(values.get("item_ids") || "[]") || []).forEach((id) => selectedShoppingIds.delete(id));
      await showDashboard();
      updateShoppingSelectionControls();
      document.getElementById("dashboard-note").textContent = addToBudget
        ? "Чек №" + receipt.id + " сохранён. Расход " + Number(amount).toFixed(2) + " ₽ записан в бюджет."
        : "Чек №" + receipt.id + " сохранён. Покупка закрыта без записи в бюджет.";
    } catch (error) { document.getElementById("dashboard-note").textContent = error.message; }
    finally { submit.disabled = false; }
  });
  document.querySelectorAll(".fc-shopping-dialog").forEach((dialog) => {
    dialog.addEventListener("click", (event) => { if (event.target === dialog) dialog.close(); });
  });
})();