(() => {
  const loginPanel = document.getElementById("login-panel");
  const authLoading = document.getElementById("fc-auth-loading");
  const authLoadingMessage = document.getElementById("fc-auth-loading-message");
  const dashboard = document.getElementById("dashboard-content");
  const loginForm = document.getElementById("login-form");
  const loginMessage = document.getElementById("login-message");
  const loginButton = document.getElementById("login-submit");
  const loginPassword = document.getElementById("login-password");
  const logoutButton = document.getElementById("logout-button");
  const refreshButton = document.getElementById("refresh-button");
  let lastSuccessfulRefreshAt = 0;


  let csrfToken = "";
  let selectedWorkspaceOwnerId = null;
  try { const savedOwner = Number(window.localStorage.getItem("fc-v2-workspace-owner")); if (Number.isInteger(savedOwner) && savedOwner > 0) selectedWorkspaceOwnerId = savedOwner; } catch (_) {}
  const sectionTargets = new Set(["today", "family", "shopping", "finance", "development"]);
  window.FCV2?.initThemeUI?.({ getCsrfToken: () => csrfToken, apiRequest: (url, options) => apiRequest(url, options) });

  window.FCV2?.initFamilyHubSummaries?.({ getSnapshot: () => latestDashboardSnapshot });
  window.FCV2?.initFamilyWorkspaces?.({ getSnapshot: () => latestDashboardSnapshot, updateSummaries: (snapshot) => window.FCV2.updateFamilyHubSummaries(snapshot) });
  window.FCV2?.initStatusUI?.({ getDashboard: () => dashboard, refresh: () => refresh() });

  let activeSection = "today";
  // Read the persisted section before the first dashboard render; otherwise
  // its initial refresh could overwrite the section restored on page reload.
  try {
    const savedSection = window.localStorage.getItem("fc-v2-section");
    if (sectionTargets.has(savedSection)) activeSection = savedSection;
  } catch (_) {}

  // Shopping stays a single section with three compact views. The existing
  // AJAX handlers and API endpoints remain the source of truth for all data.
  window.FCV2?.initShoppingWorkspace?.({ getSnapshot: () => latestDashboardSnapshot, renderDashboard: (snapshot) => renderDashboard(snapshot) });
  const sectionMeta = {
    today: { title: "Сегодня", eyebrow: "Семейная панель", description: "Самое важное — коротко и на одном экране.", label: "Главное за сегодня" },
    family: { title: "Семья и быт", eyebrow: "Совместные и бытовые дела", description: "Календарь, дни рождения, автомобиль и дом.", label: "Раздел семьи и быта" },
    shopping: { title: "Покупки", eyebrow: "Дом и продукты", description: "Списки, магазины, меню и история покупок.", label: "Раздел покупок" },
    finance: { title: "Финансы", eyebrow: "Семейный бюджет", description: "Доходы, расходы и состояние бюджета.", label: "Раздел финансов" },
    development: { title: "Сервисы", eyebrow: "Личное, общение и управление", description: "Английский, здоровье, чат, профиль и настройки.", label: "Раздел сервисов" }
  };
  const setSection = (section) => {
    if (!sectionTargets.has(section)) return;
    const targetButton = document.querySelector('[data-section-target="' + section + '"]');
    if (section !== "today" && targetButton?.hidden) section = "today";
    // Dashboard refreshes call setSection again to reapply visibility. Keep an
    // already-open family workspace during those refreshes; close it only when
    // the user actually switches to another top-level section.
    if (section !== activeSection) {
      document.querySelectorAll(".fc-family-workspace").forEach(ws => ws.hidden = true);
      document.documentElement.removeAttribute("data-fc-family-workspace");
    }
    activeSection = section;
    try { window.localStorage.setItem("fc-v2-section", section); } catch (_) {}
    document.querySelectorAll("[data-section]").forEach((panel) => {
      const hasWorkspaceAccess = panel.dataset.workspaceAccessHidden !== "true";
      const isActive = panel.dataset.section === section && hasWorkspaceAccess;
      panel.hidden = !isActive;
      if (isActive) panel.style.removeProperty("display");
      else panel.style.setProperty("display", "none", "important");
    });
    // Core Today cards must not inherit stale hidden/display state.
    if (section === "today") {
      ["today-priority-details", "today-fund-balances"].forEach((id) => {
        const card = document.getElementById(id);
        if (card) {
          card.hidden = false;
          card.style.removeProperty("display");
          card.classList.remove("fc-user-hidden");
        }
      });
      const quickAdd = document.querySelector(".fc-today-quick-add");
      if (quickAdd) {
        quickAdd.hidden = false;
        quickAdd.style.removeProperty("display");
        quickAdd.classList.remove("fc-user-hidden");
      }
    }
    // English launcher belongs exclusively to Services; keep it outside dashboard customization.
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
    if (heading) {
      if (section === "today") {
        const name = String(heading.dataset.displayName || "").trim();
        heading.textContent = name ? "Привет, " + name + "!" : "Добро пожаловать!";
        const dateLine = document.getElementById("today-date-line");
        const localToday = new Date();
        if (dateLine) dateLine.textContent = localToday.toLocaleDateString("ru-RU", { weekday:"long", day:"numeric", month:"long" }).replace(/^./, ch => ch.toLocaleUpperCase("ru-RU"));
      } else heading.textContent = meta.title;
    }
    if (eyebrow) eyebrow.textContent = meta.eyebrow;
    if (description && section !== "today") description.textContent = meta.description;
    if (grid) grid.setAttribute("aria-label", meta.label);
    document.documentElement.dataset.fcSection = section;
    document.title = meta.title + " · Family Center";
    const customizer = document.querySelector(".fc-dashboard-customizer");
    if (customizer) customizer.hidden = section !== "development";
    document.querySelectorAll("[data-section-target]").forEach((button) => {
      if (button.dataset.sectionTarget === section) button.setAttribute("aria-current", "page");
      else button.removeAttribute("aria-current");
    });
    // Keep the viewport stable during dashboard data refreshes.
  };
  document.getElementById("today-fund-balances")?.addEventListener("click", event => {
    const action = event.target.closest("[data-wallet-action]");
    if (action) {
      event.preventDefault();
      event.stopPropagation();
      window.FCV2.openTodayWalletAction(action.dataset.walletAction);
      return;
    }
    const opener = event.target.closest("[data-wallet-open]") || event.target.closest(".fc-wallet-card")?.querySelector("[data-wallet-open]");
    if (!opener) return;
    const target = opener.dataset.walletOpen;
    if (target === "shopping" || target === "finance") setSection(target);
    else if (target === "home") { setSection("family"); document.querySelector('[data-family-hub-tile="home"]')?.click(); }
    else if (target === "vehicle") {
      setSection("family");
      document.querySelector('[data-family-hub-tile="vehicle"]')?.click();
    }
  });
  window.FCV2SetSection = setSection;
  document.querySelectorAll("[data-section-target]").forEach((button) => {
    button.addEventListener("click", () => setSection(button.dataset.sectionTarget));
  });
  const setView = (authenticated, clearAuthFlag = !authenticated) => {
    clearDashboardNote();
    loginPanel.hidden = authenticated;
    if (authLoading) authLoading.hidden = true;
    dashboard.hidden = !authenticated;
    logoutButton.hidden = !authenticated;
    const bottomNav = document.querySelector(".fc-bottom-nav");
    if (bottomNav) bottomNav.hidden = !authenticated;
    try {
      if (authenticated) window.localStorage.setItem("fc-v2-was-authenticated", "1");
      else if (clearAuthFlag) window.localStorage.removeItem("fc-v2-was-authenticated");
    } catch (_) {}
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
    const workspaceHeader = selectedWorkspaceOwnerId
      ? { "X-Workspace-Owner-ID": String(selectedWorkspaceOwnerId) } : {};
    const response = await fetch(url, {
      credentials: "same-origin",
      ...options,
      headers: { ...workspaceHeader, ...(options.headers || {}), ...(options.method && options.method !== "GET" ? { "X-CSRF-Token": csrfToken } : {}) }
    });
    if (!response.ok) {
      let detail = "";
      try {
        const data = await response.json();
        detail = typeof data.detail === "string" ? data.detail : data.detail ? JSON.stringify(data.detail) : "";
      } catch (_) {
        detail = await response.text().catch(() => "");
      }
      const method = String(options.method || "GET").toUpperCase();
      const fallback = method === "GET" ? "Не удалось загрузить данные." : "Не удалось сохранить изменения.";
      throw new Error("HTTP " + response.status + (detail ? ": " + detail : ": " + fallback));
    }
    return response.status === 204 ? null : response.json();
  };



  const todayLocalDate = () => {
    if (latestDashboardSnapshot?.date) return latestDashboardSnapshot.date;
    const d = new Date();
    return d.getFullYear()+"-"+String(d.getMonth()+1).padStart(2,"0")+"-"+String(d.getDate()).padStart(2,"0");
  };

  let latestDashboardSnapshot = null;
  let showAllDashboardTasks = false;
  let showAllDatedMeals = false;

  let shoppingSearch = "";
  let shoppingStoreFilter = "";
  let showAllShoppingItems = false;
  let shoppingSelectionMode = false;
  let selectedShoppingIds = new Set();
  let showAllShoppingStores = false;
  let activeShoppingStoreGroup = "";
  const expandedShoppingStores = new Set();
  let shoppingAccordionInitialized = false;
  try { const savedStores = JSON.parse(localStorage.getItem("fc-v2-shopping-expanded-stores") || "[]"); if (Array.isArray(savedStores)) savedStores.forEach((name) => expandedShoppingStores.add(String(name))); } catch (_) {}

  const dashboardState = {
    get latestDashboardSnapshot() { return latestDashboardSnapshot; },
    set latestDashboardSnapshot(value) { latestDashboardSnapshot = value; },
    get showAllDashboardTasks() { return showAllDashboardTasks; },
    set showAllDashboardTasks(value) { showAllDashboardTasks = value; },
    get showAllDatedMeals() { return showAllDatedMeals; },
    set showAllDatedMeals(value) { showAllDatedMeals = value; },
    get shoppingSearch() { return shoppingSearch; },
    set shoppingSearch(value) { shoppingSearch = value; },
    get shoppingStoreFilter() { return shoppingStoreFilter; },
    set shoppingStoreFilter(value) { shoppingStoreFilter = value; },
    get showAllShoppingItems() { return showAllShoppingItems; },
    set showAllShoppingItems(value) { showAllShoppingItems = value; },
    get shoppingSelectionMode() { return shoppingSelectionMode; },
    set shoppingSelectionMode(value) { shoppingSelectionMode = value; },
    get selectedShoppingIds() { return selectedShoppingIds; },
    set selectedShoppingIds(value) { selectedShoppingIds = value; },
    get showAllShoppingStores() { return showAllShoppingStores; },
    set showAllShoppingStores(value) { showAllShoppingStores = value; },
    get expandedShoppingStores() { return expandedShoppingStores; },
    set expandedShoppingStores(value) { expandedShoppingStores = value; },
    get activeSection() { return activeSection; },
    set activeSection(value) { activeSection = value; },
    get shoppingAccordionInitialized() { return shoppingAccordionInitialized; },
    set shoppingAccordionInitialized(value) { shoppingAccordionInitialized = value; }
  };
  const renderDashboard = window.FCV2?.initDashboardRenderer?.({
    apiRequest,
    showDashboard: (...args) => showDashboard(...args),
    todayLocalDate,
    setSection,
    loadShoppingFunds: (...args) => loadShoppingFunds(...args),
    updateShoppingSelectionControls: (...args) => updateShoppingSelectionControls(...args),
    state: dashboardState
  }) || (() => {});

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
  let workspaceOptionsLoaded = false;
  let workspaceListCache = null;
  const workspaceSwitch = document.getElementById("workspace-switch");
  const loadWorkspaceOptions = async (force = false) => {
    if (!workspaceSwitch || (workspaceOptionsLoaded && !force)) return;
    const result = await apiRequest("/api/v2/workspaces");
    workspaceListCache = result;
    const options = [{ owner_id: null, label: "Личное пространство" }, ...(result.available || [])];
    const validOwners = new Set(options.filter((item) => item.workspace_ready !== false).map((item) => item.owner_id === null ? "" : String(item.owner_id)));
    if (selectedWorkspaceOwnerId && !validOwners.has(String(selectedWorkspaceOwnerId))) {
      selectedWorkspaceOwnerId = null;
      try { window.localStorage.removeItem("fc-v2-workspace-owner"); } catch (_) {}
    }
    workspaceSwitch.replaceChildren();
    options.forEach((item) => {
      const option = document.createElement("option");
      option.value = item.owner_id === null ? "" : String(item.owner_id);
      option.textContent = item.label + (item.username ? " · @" + item.username : "")
        + (item.workspace_ready === false ? " · доступ готовится" : "");
      option.disabled = item.workspace_ready === false;
      workspaceSwitch.append(option);
    });
    workspaceSwitch.value = selectedWorkspaceOwnerId ? String(selectedWorkspaceOwnerId) : "";
    workspaceSwitch.hidden = options.length < 2;
    const workspaceLabel = document.querySelector('label[for="workspace-switch"]');
    if (workspaceLabel) workspaceLabel.hidden = options.length < 2;
    workspaceOptionsLoaded = true;
  };

  const applyWorkspacePermissions = () => {
    const selected = selectedWorkspaceOwnerId
      ? (workspaceListCache?.available || []).find(item => Number(item.owner_id) === Number(selectedWorkspaceOwnerId))
      : null;
    const permissions = selected?.permissions || (selectedWorkspaceOwnerId ? {} : {
      can_shopping: true, can_recipes: true, can_finance: true, can_tasks: true,
      can_auto: true, can_home: true, can_health: true, can_chat: true
    });
    const allowed = (key) => Boolean(permissions[key]);
    const canManage = !selectedWorkspaceOwnerId && Boolean(workspaceListCache?.can_manage);
    const setNodeAccess = (id, canAccess) => {
      const node = document.getElementById(id);
      if (!node) return;
      node.dataset.workspaceAccessHidden = canAccess ? "false" : "true";
      node.hidden = !canAccess;
      if (canAccess) node.style.removeProperty("display");
      else {
        node.style.setProperty("display", "none", "important");
        if (node.tagName === "DIALOG" && node.open) node.close();
      }
    };
    const canShopping = allowed("can_shopping");
    const canRecipes = allowed("can_recipes");
    setNodeAccess("today-quick-add", allowed("can_tasks") || canShopping);
    setNodeAccess("today-todos-card", allowed("can_tasks"));
    setNodeAccess("today-quick-task", allowed("can_tasks"));
    setNodeAccess("today-quick-shopping", canShopping);
    setNodeAccess("calendar-card", allowed("can_tasks"));
    setNodeAccess("birthdays-card", allowed("can_home"));
    setNodeAccess("finance-card", allowed("can_finance"));
    setNodeAccess("shopping-workspace", canShopping || canRecipes);
    setNodeAccess("meals-card", canShopping || canRecipes);
    setNodeAccess("health-card", allowed("can_health"));
    setNodeAccess("medication-card", allowed("can_health"));
    setNodeAccess("storage-card", allowed("can_home"));
    setNodeAccess("vehicle-card", allowed("can_auto"));
    setNodeAccess("family-chat-card", allowed("can_chat"));
    setNodeAccess("family-status-card", !selectedWorkspaceOwnerId);
    setNodeAccess("workspace-access-details", canManage);

    setNodeAccess("shopping-funds", canShopping);
    setNodeAccess("shopping-entry", canShopping);
    setNodeAccess("shopping-card", canShopping);
    setNodeAccess("shopping-history-archive", canShopping);
    setNodeAccess("shopping-recipes-archive", canRecipes);
    ["shopping-trash-dialog", "shopping-stores-dialog", "shopping-receipt-dialog",
      "shopping-item-dialog", "shopping-fund-topup-dialog", "shopping-checkout-dialog",
      "weekly-ingredients-dialog"].forEach(id => setNodeAccess(id, canShopping));
    ["recipe-detail-dialog", "recipe-categories-dialog", "recipe-menu-choice-dialog",
      "recipe-menu-date-dialog"].forEach(id => setNodeAccess(id, canRecipes));
    setNodeAccess("recipe-editor-dialog", canRecipes);
    setNodeAccess("recipe-create-open", canRecipes);
    setNodeAccess("meal-recipe-select", canRecipes);
    setNodeAccess("meal-slot-recipe", canRecipes);
    [
      "meal-day-switch", "meal-week-summary", "meal-week-progress", "meal-week-list",
      "weekly-menu-ingredients-open", "dated-meal-tools", "dated-meals-archive",
      "quick-meal-form", "meal-slot-dialog"
    ].forEach(id => setNodeAccess(id, canShopping));

    shoppingTabs.forEach(button => {
      const tab = button.dataset.shoppingTab;
      button.hidden = tab === "list" || tab === "menu" ? !canShopping : !(canShopping || canRecipes);
    });
    const currentTab = shoppingWorkspace?.dataset.shoppingTab || "list";
    setShoppingTab(canShopping ? currentTab : (canRecipes ? "archive" : "list"));

    const navAllowed = {
      today: true,
      family: !selectedWorkspaceOwnerId || allowed("can_tasks") || allowed("can_home") || allowed("can_auto") || allowed("can_chat"),
      shopping: canShopping || canRecipes,
      finance: allowed("can_finance"),
      development: true
    };
    document.querySelectorAll("[data-section-target]").forEach(button => {
      const section = button.dataset.sectionTarget;
      const sectionCards = [...document.querySelectorAll('[data-section="' + section + '"]')];
      const allCardsDenied = sectionCards.length > 0 &&
        sectionCards.every(card => card.dataset.workspaceAccessHidden === "true");
      const canOpen = Boolean(navAllowed[section]) && !allCardsDenied;
      button.hidden = !canOpen;
      button.disabled = !canOpen;
    });
    if (!navAllowed[activeSection]) {
      activeSection = "today";
      try { window.localStorage.setItem("fc-v2-section", activeSection); } catch (_) {}
    }
  };

  workspaceSwitch?.addEventListener("change", async () => {
    const next = Number(workspaceSwitch.value);
    selectedWorkspaceOwnerId = Number.isInteger(next) && next > 0 ? next : null;
    try {
      if (selectedWorkspaceOwnerId) window.localStorage.setItem("fc-v2-workspace-owner", String(selectedWorkspaceOwnerId));
      else window.localStorage.removeItem("fc-v2-workspace-owner");
    } catch (_) {}
    // Apply cached ACL immediately so forbidden navigation and open panels
    // disappear in the same interaction, before the dashboard refresh awaits.
    applyWorkspacePermissions();
    try {
      await showDashboard();
      document.getElementById("dashboard-note").textContent = selectedWorkspaceOwnerId
        ? "Открыто пространство участника семьи." : "Открыто личное пространство.";
    } catch (error) {
      selectedWorkspaceOwnerId = null;
      workspaceSwitch.value = "";
      try { window.localStorage.removeItem("fc-v2-workspace-owner"); } catch (_) {}
      document.getElementById("dashboard-note").textContent = error.message;
      await showDashboard();
    }
  });

  const updateTodayGreetingAndWeather = (snapshot) => window.FCV2UpdateTodayGreetingAndWeather?.(snapshot);

  const showDashboard = async (preloadedSnapshot = null) => {
    await loadWorkspaceOptions(true);
    applyWorkspacePermissions();
    const workspaceHeader = selectedWorkspaceOwnerId
      ? { "X-Workspace-Owner-ID": String(selectedWorkspaceOwnerId) } : {};
    let snapshot;
    if (preloadedSnapshot && preloadedSnapshot.workspaceOwnerId === selectedWorkspaceOwnerId) {
      snapshot = preloadedSnapshot.data;
    } else {
      const response = await fetch("/api/v2/dashboard/snapshot", { credentials: "same-origin", headers: workspaceHeader });
      if (!response.ok) throw new Error("Сессия завершена. Войдите снова.");
      snapshot = await response.json();
    }
    const currentDate = snapshot.date || localDateString(new Date());
    updateTodayGreetingAndWeather(snapshot).catch(() => {});
    if (!selectedCalendarDate) selectedCalendarDate = currentDate;
    const calendarRange = window.FCV2TodayCalendar.buildAgendaQuery(selectedCalendarDate, calendarViewMode);
    const calendarDateInput = document.getElementById("calendar-date");
    const calendarView = document.getElementById("calendar-view-mode");
    if (calendarView) calendarView.value = calendarViewMode;
    if (calendarDateInput && calendarDateInput.value !== selectedCalendarDate) {
      calendarDateInput.value = selectedCalendarDate;
    }
    const agendaQuery = calendarRange.query;
    const priorityStart = new Date(currentDate + "T00:00:00");
    const priorityEnd = new Date(priorityStart); priorityEnd.setDate(priorityEnd.getDate() + 6); priorityEnd.setHours(23,59,59,999);
    const priorityAgendaQuery = "?from_at=" + encodeURIComponent(formatLocalDateTime(priorityStart)) + "&to_at=" + encodeURIComponent(formatLocalDateTime(priorityEnd)) + "&include_completed=true";
    snapshot = await window.FCV2TodayDataLoader.load({ apiRequest, snapshot, agendaQuery, priorityAgendaQuery });
    const title = document.getElementById("today-title");
    if (snapshot.family?.name) title.textContent = "Сегодня · " + snapshot.family.name;
    renderDashboard(snapshot);
    // Reassert section isolation after the complete data refresh.
    setSection(activeSection);
    if (settingsController) {
      await settingsController.load().catch(() => {
        // Settings are loaded in the background; unavailable legacy family endpoints
        // must not surface a false save-error message on the dashboard.
      });
    }
    if (dashboard.hidden) setView(true);
    lastSuccessfulRefreshAt = Date.now();
  };

  const refresh = async ({ quiet = false } = {}) => {
    if (refreshButton && !quiet) {
      refreshButton.disabled = true;
      refreshButton.classList.add("is-spinning");
    }
    try {
      await showDashboard();
      if (!quiet && window.FCV2.dashboardNote) window.FCV2.dashboardNote.textContent = "Данные обновлены.";
    } finally {
      if (refreshButton && !quiet) {
        refreshButton.disabled = false;
        refreshButton.classList.remove("is-spinning");
      }
    }
  };
  window.FCV2?.initTodayWalletActions?.({
    apiRequest,
    getSnapshot: () => latestDashboardSnapshot,
    getTodayDate: () => todayLocalDate(),
    refresh: () => showDashboard()
  });
  window.FCV2?.initQuickEntry?.({
    apiRequest,
    getSnapshot: () => latestDashboardSnapshot,
    getTodayDate: () => todayLocalDate(),
    refresh: () => showDashboard(),
    getWorkspaceOwnerId: () => selectedWorkspaceOwnerId
  });
  refreshButton?.addEventListener("click", () => {
    refresh().catch(error => { if (window.FCV2.dashboardNote) window.FCV2.dashboardNote.textContent = error.message; });
  });

  document.addEventListener("fc-workspace-access-changed", () => {
    workspaceOptionsLoaded = false;
    showDashboard().catch(error => {
      const note = document.getElementById("dashboard-note");
      if (note) note.textContent = error.message;
    });
  });
  document.addEventListener("visibilitychange", () => {
    if (document.visibilityState === "visible" && !dashboard.hidden && Date.now() - lastSuccessfulRefreshAt > 20000) {
      workspaceOptionsLoaded = false;
      refresh({ quiet: true }).catch(error => {
        if (window.FCV2.dashboardNote) window.FCV2.dashboardNote.textContent = error.message;
      });
    }
  });

  window.FCV2TodayCalendar.init({
    getDate: () => selectedCalendarDate,
    setDate: (value) => { selectedCalendarDate = value; },
    getViewMode: () => calendarViewMode,
    getTodayDate: () => localDateString(new Date()),
    setViewMode: (value) => { calendarViewMode = value; },
    refresh: () => showDashboard().catch((error) => {
      document.getElementById("dashboard-note").textContent = error.message;
    })
  });

  settingsController = window.FamilyCenterSettings?.init({
    apiRequest, refreshDashboard: showDashboard, root
  });

  (async () => {
    let wasAuthenticated = false;
    try { wasAuthenticated = window.localStorage.getItem("fc-v2-was-authenticated") === "1"; } catch (_) {}
    try {
      const initialWorkspaceOwnerId = selectedWorkspaceOwnerId;
      const initialWorkspaceHeader = initialWorkspaceOwnerId
        ? { "X-Workspace-Owner-ID": String(initialWorkspaceOwnerId) } : {};
      // Fetch the dashboard snapshot in parallel with CSRF setup. The snapshot
      // itself confirms authentication, so the extra /auth/me round-trip is removed.
      const [_, response] = await Promise.all([
        getCsrf(),
        fetch("/api/v2/dashboard/snapshot", {
          credentials: "same-origin", headers: initialWorkspaceHeader
        })
      ]);
      if (response.status === 401) {
        setView(false);
        return;
      }
      if (!response.ok) throw new Error("Не удалось загрузить семейное пространство (HTTP " + response.status + ").");
      const initialSnapshot = await response.json();
      await showDashboard({ data: initialSnapshot, workspaceOwnerId: initialWorkspaceOwnerId });
    } catch (error) {
      if (wasAuthenticated && authLoading) {
        authLoading.hidden = false;
        loginPanel.hidden = true;
        dashboard.hidden = true;
        const bottomNav = document.querySelector(".fc-bottom-nav");
        if (bottomNav) bottomNav.hidden = true;
        if (authLoadingMessage) authLoadingMessage.textContent = "Не удалось подключиться. Повторите открытие приложения. " + (error.message || "");
      } else {
        setView(false);
        loginMessage.textContent = error.message || "Не удалось подключиться.";
      }
    }
  })();

  window.FCV2?.initAuthForms?.({
    loginForm, loginMessage, loginButton, loginPassword, getCsrf,
    getCsrfToken: () => csrfToken, showDashboard, clearDashboardNote
  });
  window.FCV2?.initFinanceForms?.({ apiRequest, showDashboard });
  window.FCV2?.initQuickTaskEntry?.({
    apiRequest,
    getSnapshot: () => latestDashboardSnapshot,
    renderDashboard
  });
  const shoppingManagement = window.FCV2?.initShoppingManagement?.({
    apiRequest,
    showDashboard,
    getSnapshot: () => latestDashboardSnapshot,
    renderDashboard,
    shoppingState: {
      selectedIds: selectedShoppingIds,
      get selectionMode() { return shoppingSelectionMode; },
      set selectionMode(value) { shoppingSelectionMode = Boolean(value); }
    }
  });
  const loadShoppingReceipts = shoppingManagement?.loadShoppingReceipts || (() => {});
  const loadShoppingFunds = shoppingManagement?.loadShoppingFunds || (() => {});
  const renderShoppingStoreManager = shoppingManagement?.renderShoppingStoreManager || (() => {});
  const updateShoppingSelectionControls = shoppingManagement?.updateShoppingSelectionControls || (() => {});
  const quickShoppingForm = document.getElementById("quick-shopping-form");
  const shoppingEntry = window.FCV2?.initShoppingEntry?.({
    apiRequest,
    showDashboard,
    getSnapshot: () => latestDashboardSnapshot,
    renderShoppingStoreManager,
    quickShoppingForm
  });
  const quickStorePicker = shoppingEntry?.quickStorePicker || quickShoppingForm?.elements.store_name;
  const productInput = shoppingEntry?.productInput || quickShoppingForm?.elements.title;
  const clearProductEntry = shoppingEntry?.clearProductEntry || (() => { if (productInput) productInput.value = ""; });

  window.FCV2?.initMealPlanning?.({
    apiRequest,
    showDashboard,
    getSnapshot: () => latestDashboardSnapshot,
    setShoppingTab: (tab) => window.FCV2?.setShoppingTab?.(tab),
    quickShoppingForm
  });
  window.FCV2?.initCalendarEntryForms?.({ apiRequest, showDashboard });
  logoutButton?.addEventListener("click", async () => {
    logoutButton.disabled = true;
    try {
      await fetch("/api/v2/auth/logout", {
        method: "POST", credentials: "same-origin",
        headers: { "X-CSRF-Token": csrfToken }
      });
      clearDashboardNote();
      setView(false, true);
      loginMessage.textContent = "Вы вышли из аккаунта.";
    } catch (_) {
      loginMessage.textContent = "Не удалось завершить сеанс. Повторите попытку.";
    } finally {
      logoutButton.disabled = false;
    }
  });
  window.FCV2?.initRecipeManagement?.({
    apiRequest,
    showDashboard,
    getSnapshot: () => latestDashboardSnapshot,
    setShoppingTab: (tab) => window.FCV2?.setShoppingTab?.(tab)
  });
  window.FCV2?.initShoppingDialogs?.({
    apiRequest,
    showDashboard,
    getSnapshot: () => latestDashboardSnapshot,
    selectedShoppingIds,
    loadShoppingFunds,
    loadShoppingReceipts,
    updateShoppingSelectionControls
  });
})();