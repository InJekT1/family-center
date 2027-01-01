(() => {
  const root = document.documentElement;
  const toggle = document.getElementById("theme-toggle");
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
  const dashboardNote = document.getElementById("dashboard-note");
  const offlineBanner = document.getElementById("offline-banner");
  let dashboardNoteTimer = null;
  let lastSuccessfulRefreshAt = 0;
  const clearDashboardNote = () => {
    if (dashboardNoteTimer) window.clearTimeout(dashboardNoteTimer);
    dashboardNoteTimer = null;
    if (dashboardNote) {
      dashboardNote.textContent = "";
      dashboardNote.hidden = true;
      dashboardNote.classList.remove("is-error");
    }
  };
  const displayDashboardNote = () => {
    if (!dashboardNote) return;
    if (dashboardNoteTimer) window.clearTimeout(dashboardNoteTimer);
    const message = dashboardNote.textContent.trim();
    if (!message) {
      dashboardNote.hidden = true;
      dashboardNote.classList.remove("is-error");
      dashboardNoteTimer = null;
      return;
    }
    const isError = /^(Ошибка|Не удалось)/i.test(message) || /HTTP [45]\d\d/i.test(message);
    dashboardNote.classList.toggle("is-error", isError);
    dashboardNote.hidden = false;
    dashboardNoteTimer = window.setTimeout(clearDashboardNote, isError ? 6000 : 4000);
  };
  if (dashboardNote) {
    new MutationObserver(displayDashboardNote).observe(dashboardNote, { childList: true, characterData: true, subtree: true });
  }
  const syncOfflineBanner = () => { if (offlineBanner) offlineBanner.hidden = navigator.onLine; };
  window.addEventListener("offline", () => { if (offlineBanner) offlineBanner.hidden = false; });
  window.addEventListener("online", () => {
    syncOfflineBanner();
    if (!dashboard.hidden) refresh().catch((error) => { if (dashboardNote) dashboardNote.textContent = error.message; });
  });
  syncOfflineBanner();

  // Protect native modal sheets from accidental backdrop taps and Escape on iPhone.
  document.querySelectorAll("dialog.fc-shopping-dialog").forEach((dialog) => {
    dialog.addEventListener("cancel", (event) => event.preventDefault());
    dialog.addEventListener("click", (event) => {
      if (event.target === dialog) event.preventDefault();
    });
  });

  // Keep the display awake while shopping or following a recipe.
  let wakeLockEnabled = false;
  let wakeLockSentinel = null;
  const wakeLockButtons = [...document.querySelectorAll("[data-wake-lock-toggle]")];
  const syncWakeLockButtons = () => wakeLockButtons.forEach((button) => {
    button.setAttribute("aria-pressed", String(wakeLockEnabled));
    button.textContent = wakeLockEnabled ? "☀ Экран не гаснет" : "☀ Не гасить экран";
  });
  const setWakeLockStatus = (message) => document.querySelectorAll("[data-wake-lock-status]").forEach((node) => {
    node.textContent = message;
  });
  const requestScreenWakeLock = async () => {
    if (!wakeLockEnabled || !("wakeLock" in navigator)) {
      if (wakeLockEnabled) setWakeLockStatus("Браузер не поддерживает удержание экрана.");
      return;
    }
    try {
      if (!wakeLockSentinel || wakeLockSentinel.released) {
        wakeLockSentinel = await navigator.wakeLock.request("screen");
        wakeLockSentinel.addEventListener("release", () => { wakeLockSentinel = null; });
      }
      setWakeLockStatus("Экран останется включённым, пока открыто приложение.");
    } catch (_) {
      setWakeLockStatus("Не удалось удержать экран. Проверьте режим энергосбережения.");
    }
  };
  wakeLockButtons.forEach((button) => button.addEventListener("click", async () => {
    wakeLockEnabled = !wakeLockEnabled;
    syncWakeLockButtons();
    if (wakeLockEnabled) await requestScreenWakeLock();
    else {
      if (wakeLockSentinel) await wakeLockSentinel.release().catch(() => {});
      wakeLockSentinel = null;
      setWakeLockStatus("");
    }
  }));
  document.addEventListener("visibilitychange", () => {
    if (document.visibilityState === "visible" && wakeLockEnabled) requestScreenWakeLock();
  });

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
  const syncThemeControl = () => {
    if (toggle) toggle.textContent = root.dataset.theme === "dark" ? "☼ Светлая тема" : "◐ Тёмная тема";
    const profileTheme = document.querySelector("#profile-form select[name=\"theme\"]");
    if (profileTheme) profileTheme.value = root.dataset.theme;
  };
  syncThemeControl();
  toggle?.addEventListener("click", () => {
    const next = root.dataset.theme === "dark" ? "light" : "dark";
    root.dataset.theme = next;
    syncThemeControl();
    try { window.localStorage.setItem("fc-v2-theme", next); } catch (_) {}
    if (csrfToken) apiRequest("/api/v2/profile", {
      method: "PATCH", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ theme: next })
    }).catch(() => {});
  });

  let csrfToken = "";
  let selectedWorkspaceOwnerId = null;
  try { const savedOwner = Number(window.localStorage.getItem("fc-v2-workspace-owner")); if (Number.isInteger(savedOwner) && savedOwner > 0) selectedWorkspaceOwnerId = savedOwner; } catch (_) {}
  const sectionTargets = new Set(["today", "family", "shopping", "finance", "development"]);

// Family & household: compact launcher tiles with dedicated full-screen workspaces.
(function initFamilyWorkspaces(){
  const grid=document.querySelector(".fc-grid"); if(!grid)return;
  const sourceIds=["calendar-card","birthdays-card","vehicle-card","storage-card","medication-card"];
  const cards=Object.fromEntries(sourceIds.map(id=>[id,document.getElementById(id)]));
  if(!cards["calendar-card"]||!cards["vehicle-card"]||!cards["storage-card"]||!cards["medication-card"])return;
  const section=grid.querySelector('[data-section="family"]')?.parentElement;
  const hub=document.createElement("section");hub.className="fc-family-hub-grid";hub.dataset.section="family";hub.setAttribute("aria-label","Семья и быт");
  const specs=[
    {key:"calendar",title:"Календарь и дни рождения",icon:"▦",summary:"Ближайшие события и даты",ids:["calendar-card","birthdays-card"]},
    {key:"vehicle",title:"Автомобиль",icon:"⌁",summary:"Пробег, масло и фонды",ids:["vehicle-card"]},
    {key:"home",title:"Дом и вещи",icon:"⌂",summary:"Каталог, гарантии и обслуживание",ids:["storage-card"]},
    {key:"medication",title:"Курсы лекарств",icon:"＋",summary:"Активные курсы на сегодня",ids:["medication-card"]},

  ];
  const workspaces={};
  specs.forEach(spec=>{
    const tile=document.createElement("button");tile.type="button";tile.className="fc-family-hub-tile";tile.dataset.familyHubTile=spec.key;
    tile.innerHTML='<span class="fc-family-tile-icon"></span><strong></strong><small></small><span class="fc-family-tile-open">Открыть ↗</span>';
    tile.querySelector(".fc-family-tile-icon").textContent=spec.icon;tile.querySelector("strong").textContent=spec.title;tile.querySelector("small").textContent=spec.summary;
    const ws=document.createElement("section");ws.className="fc-family-workspace";ws.hidden=true;ws.dataset.familyWorkspace=spec.key;
    const head=document.createElement("header");head.className="fc-family-workspace-head";
    const back=document.createElement("button");back.type="button";back.textContent="← Семья и быт";back.addEventListener("click",()=>{ws.hidden=true;ws.style.setProperty("display","none","important");hub.hidden=false;hub.style.removeProperty("display");document.documentElement.removeAttribute("data-fc-family-workspace");});
    const heading=document.createElement("strong");heading.textContent=spec.title;head.append(back,heading);ws.append(head);
    spec.ids.forEach(id=>{const card=cards[id];if(card){card.dataset.section="family";ws.append(card);}});
    workspaces[spec.key]=ws;tile.addEventListener("click",()=>{if(latestDashboardSnapshot)updateFamilyHubSummaries(latestDashboardSnapshot);hub.hidden=true;Object.values(workspaces).forEach(w=>{w.hidden=true;w.style.setProperty("display","none","important");});spec.ids.forEach(id=>{const panel=cards[id];if(panel){panel.hidden=false;panel.style.removeProperty("display");}});if(spec.key==="calendar"){const firstTab=ws.querySelector('[data-family-calendar-tab="calendar"]');if(firstTab)firstTab.click();}ws.hidden=false;ws.removeAttribute("hidden");ws.style.setProperty("display","block","important");document.documentElement.dataset.fcFamilyWorkspace=spec.key;window.scrollTo({top:0,behavior:"instant"});});
    hub.append(tile);document.body.append(ws);
  });
  // Cards were moved into their workspace above. Do not remove them again:
  // doing so detaches every workspace (including #tasks-list) from the document.
  grid.append(hub);
  // Calendar and birthdays share a single window, with explicit internal tabs.
  const cal=workspaces.calendar,birth=cards["birthdays-card"],calendar=cards["calendar-card"];
  if(cal&&birth&&calendar){
    const tabs=document.createElement("nav");tabs.className="fc-family-inner-tabs";
    [["calendar","События"],["birthdays","Дни рождения"]].forEach(([key,label])=>{const b=document.createElement("button");b.type="button";b.setAttribute("aria-pressed",String(key==="calendar"));b.textContent=label;b.dataset.familyCalendarTab=key;b.addEventListener("click",()=>{calendar.hidden=key!=="calendar";birth.hidden=key!=="birthdays";tabs.querySelectorAll("button").forEach(x=>x.setAttribute("aria-pressed",String(x===b)));});tabs.append(b);});
    cal.querySelector(".fc-family-workspace-head").after(tabs);calendar.hidden=false;birth.hidden=true;
    const tools=document.getElementById("calendar-task-tools");if(tools){const d=document.createElement("details");d.className="fc-family-filters";const summary=document.createElement("summary");summary.textContent="Фильтры";d.append(summary,tools);calendar.querySelector(".fc-calendar-head")?.after(d);}
    const date=document.getElementById("calendar-task-reschedule-date");if(date){date.hidden=true;const count=document.getElementById("calendar-task-selected-count");const update=()=>{date.hidden=!(count&&Number((count.textContent.match(/\d+/)||[])[0])>0);};new MutationObserver(update).observe(count||date,{childList:true,subtree:true,characterData:true});}
  }
  const homeSearch=document.getElementById("home-search");if(homeSearch)homeSearch.placeholder="Найти вещь или комнату...";
  const homeCard=cards["storage-card"];if(homeCard){const filters=[...homeCard.querySelectorAll(".fc-calendar-task-tools")];filters.forEach(node=>{if(node.closest("details"))return;const d=document.createElement("details");d.className="fc-family-filters";const summary=document.createElement("summary");summary.textContent="Фильтры";d.append(summary,node);homeCard.insertBefore(d,homeCard.querySelector("#home-list"));});}
  const vehicle=cards["vehicle-card"];if(vehicle){const form=document.getElementById("vehicle-form");if(form){const d=document.createElement("details");d.className="fc-family-filters fc-vehicle-settings";const summary=document.createElement("summary");summary.textContent="⚙ Параметры авто";d.append(summary,form);vehicle.querySelector("#vehicle-form-slot")?.append(d);}}
})();

  let activeSection = "today";
  // Read the persisted section before the first dashboard render; otherwise
  // its initial refresh could overwrite the section restored on page reload.
  try {
    const savedSection = window.localStorage.getItem("fc-v2-section");
    if (sectionTargets.has(savedSection)) activeSection = savedSection;
  } catch (_) {}

  // Shopping stays a single section with three compact views. The existing
  // AJAX handlers and API endpoints remain the source of truth for all data.
  const shoppingWorkspace = document.getElementById("shopping-workspace");
  const shoppingCard = document.getElementById("shopping-card");
  const mealsCard = document.getElementById("meals-card");
  const shoppingTabs = [...document.querySelectorAll("[data-shopping-tab]")].filter((node) => node.tagName === "BUTTON");
  const savedMealDay = Number(localStorage.getItem("fc-v2-meal-day"));
  let selectedWeekDay = Number.isInteger(savedMealDay) && savedMealDay >= 0 && savedMealDay <= 6
    ? savedMealDay : (new Date().getDay() + 6) % 7;
  const mealDayButtons = [...document.querySelectorAll("[data-meal-day]")];
  mealDayButtons.forEach((button) => button.addEventListener("click", async () => {
    selectedWeekDay = Number(button.dataset.mealDay);
    localStorage.setItem("fc-v2-meal-day", String(selectedWeekDay));
    mealDayButtons.forEach((node) => node.setAttribute("aria-pressed", String(node === button)));
    // Day selection is presentation state: reuse the already loaded snapshot.
    if (latestDashboardSnapshot) renderDashboard(latestDashboardSnapshot);
  }));
  const setShoppingTab = (tab) => {
    if (!shoppingWorkspace || !["list", "menu", "archive"].includes(tab)) return;
    shoppingWorkspace.dataset.shoppingTab = tab;
    const canAccess = (node) => Boolean(node) && node.dataset.workspaceAccessHidden !== "true";
    shoppingCard.hidden = tab !== "list" || !canAccess(shoppingCard);
    mealsCard.hidden = tab === "list" || !canAccess(mealsCard);
    const entry = document.getElementById("shopping-entry");
    if (entry) entry.hidden = tab !== "list" || !canAccess(entry);
    const archiveRecipes = document.getElementById("shopping-recipes-archive");
    const archiveHistory = document.getElementById("shopping-history-archive");
    const datedMenuTools = document.getElementById("dated-meal-tools");
    const datedMealsArchive = document.getElementById("dated-meals-archive");
    if (archiveRecipes) archiveRecipes.hidden = tab !== "archive" || !canAccess(archiveRecipes);
    if (archiveHistory) archiveHistory.hidden = tab !== "archive" || !canAccess(archiveHistory);
    if (datedMenuTools) datedMenuTools.hidden = tab !== "menu" || !canAccess(datedMenuTools);
    if (datedMealsArchive) datedMealsArchive.hidden = tab !== "menu" || !canAccess(datedMealsArchive);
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
      openTodayWalletAction(action.dataset.walletAction);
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
  const showTodayDialog = id => {
    const dialog=document.getElementById(id);
    if(dialog && typeof dialog.showModal==="function") dialog.showModal();
  };
  const setTodayFormError = (id,message="") => {
    const node=document.getElementById(id);if(node){node.textContent=message;node.hidden=!message;}
  };
  const todayFundAccount = name => {
    const funds=[...(latestDashboardSnapshot?.shopping_funds?.items||[]),...(latestDashboardSnapshot?.vehicle_funds?.items||[])];
    return funds.find(item=>item.name===name);
  };
  let todayVehicles=[];
  const openTodayWalletAction = async action => {
    if(action==="budget"){
      const form=document.getElementById("today-budget-form");
      form?.reset();
      if(form?.elements.income_date)form.elements.income_date.value=todayLocalDate();
      if(form?.elements.income_category)form.elements.income_category.value="Зарплата";
      const select=document.getElementById("today-transfer-fund");
      if(select){
        select.replaceChildren();
        const funds=[...(latestDashboardSnapshot?.shopping_funds?.items||[]),...(latestDashboardSnapshot?.vehicle_funds?.items||[])];
        ["Продукты","Дом и быт","Бензин","ТО и ремонт"].forEach(name=>{const fund=funds.find(item=>item.name===name);if(fund)select.add(new Option(name,String(fund.id)));});
      }
      setTodayBudgetMode("income");setTodayFormError("today-budget-error");showTodayDialog("today-budget-dialog");
    }else if(action==="fuel"){
      setTodayFormError("today-fuel-error");
      const form=document.getElementById("today-fuel-form");form?.reset();
      try{
        const cachedVehicles=latestDashboardSnapshot?.vehicles?.items||latestDashboardSnapshot?.vehicle?.items||[];
        if(Array.isArray(cachedVehicles)&&cachedVehicles.length){
          todayVehicles=cachedVehicles;
        }else{
          const result=await apiRequest("/api/v2/vehicles");
          todayVehicles=result.items||[];
        }
        const vehicle=todayVehicles[0];
        if(!vehicle)throw new Error("Автомобиль ещё не создан. Откройте «Семья и быт → Автомобиль» и сохраните автомобиль.");
        document.getElementById("today-fuel-price").value=vehicle.fuel_price||"";
        document.getElementById("today-fuel-mileage").value=vehicle.current_mileage??0;
        form.dataset.vehicleId=String(vehicle.id);
        showTodayDialog("today-fuel-dialog");
      }catch(error){setTodayFormError("today-fuel-error",error.message);const note=document.getElementById("dashboard-note");if(note)note.textContent=error.message;}
    }else if(action==="products"||action==="home"){
      const fund=todayFundAccount(action==="products"?"Продукты":"Дом и быт");
      if(!fund){const note=document.getElementById("dashboard-note");if(note)note.textContent="Не удалось загрузить нужный фонд. Обновите данные и попробуйте ещё раз.";return;}
      const id=action==="products"?"today-products":"today-home";
      document.getElementById(id+"-form")?.reset();setTodayFormError(id+"-error");showTodayDialog(id+"-dialog");
    }
  };
  const setTodayBudgetMode = mode => {
    const form=document.getElementById("today-budget-form");if(!form)return;
    form.querySelectorAll("[data-budget-mode]").forEach(button=>button.setAttribute("aria-pressed",String(button.dataset.budgetMode===mode)));
    form.querySelectorAll("[data-budget-panel]").forEach(panel=>{const inactive=panel.dataset.budgetPanel!==mode;panel.hidden=inactive;panel.querySelectorAll("input,select,textarea").forEach(control=>{control.disabled=inactive;});});
  };
  document.querySelectorAll("[data-dialog-close]").forEach(button=>button.addEventListener("click",()=>button.closest("dialog")?.close()));
  document.querySelectorAll("[data-budget-mode]").forEach(button=>button.addEventListener("click",()=>setTodayBudgetMode(button.dataset.budgetMode)));
  document.querySelectorAll("[data-income-category]").forEach(button=>button.addEventListener("click",()=>{const input=document.getElementById("today-income-category");if(input)input.value=button.dataset.incomeCategory;}));
  document.getElementById("today-budget-form")?.addEventListener("submit",async event=>{
    event.preventDefault();const form=event.currentTarget,values=new FormData(form);
    const mode=form.querySelector("[data-budget-mode][aria-pressed=true]")?.dataset.budgetMode||"income";
    const button=form.querySelector('button[type="submit"]');button.disabled=true;setTodayFormError("today-budget-error");
    try{
      if(mode==="transfer"){
        const accountId=Number(values.get("fund_account_id")),amount=Number(values.get("transfer_amount"));
        if(!accountId||!(amount>0))throw new Error("Выберите фонд и укажите сумму.");
        await apiRequest("/api/v2/finance/accounts/shopping-funds/"+accountId+"/topup",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({action:"add",amount,comment:"Быстрый перевод с главного экрана"})});
      }else{
        const income=mode==="income",amount=Number(values.get(income?"income_amount":"expense_amount"));
        const category=String(values.get(income?"income_category":"expense_category")||"").trim();
        if(!(amount>0)||!category)throw new Error("Укажите сумму и категорию.");
        const payload={entry_type:income?"income":"expense",category,amount,comment:String(values.get(income?"income_comment":"expense_comment")||""),occurred_on:income?(values.get("income_date")||todayLocalDate()):null,is_shared:Boolean(latestDashboardSnapshot?.family?.id || selectedWorkspaceOwnerId)};
        await apiRequest("/api/v2/finance/transactions",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(payload)});
      }
      document.getElementById("today-budget-dialog").close();await showDashboard();
    }catch(error){setTodayFormError("today-budget-error",error.message);}
    finally{button.disabled=false;}
  });
  const fuelLiters=document.getElementById("today-fuel-liters"),fuelPrice=document.getElementById("today-fuel-price"),fuelAmount=document.getElementById("today-fuel-amount");
  let fuelLastEdited="liters";
  fuelLiters?.addEventListener("input",()=>{const l=Number(fuelLiters.value),a=Number(fuelAmount.value),p=Number(fuelPrice.value);if(fuelLastEdited==="amount"&&l>0&&a>0)fuelPrice.value=(a/l).toFixed(2);else if(l>0&&p>0)fuelAmount.value=(l*p).toFixed(2);fuelLastEdited="liters";});
  fuelPrice?.addEventListener("input",()=>{const l=Number(fuelLiters.value),p=Number(fuelPrice.value);if(l>0&&p>0)fuelAmount.value=(l*p).toFixed(2);fuelLastEdited="price";});
  fuelAmount?.addEventListener("input",()=>{const l=Number(fuelLiters.value),a=Number(fuelAmount.value);if(l>0&&a>0)fuelPrice.value=(a/l).toFixed(2);fuelLastEdited="amount";});
  document.getElementById("today-fuel-form")?.addEventListener("submit",async event=>{
    event.preventDefault();const form=event.currentTarget,values=new FormData(form),button=form.querySelector('button[type="submit"]');
    const vehicleId=Number(form.dataset.vehicleId),amount=Number(values.get("amount")),mileage=Number(values.get("mileage")),liters=Number(values.get("liters"));
    setTodayFormError("today-fuel-error");button.disabled=true;
    try{
      if(!vehicleId||!(amount>0)||!Number.isFinite(mileage))throw new Error("Проверьте сумму и текущий пробег.");
      await apiRequest("/api/v2/vehicles/"+vehicleId+"/logs",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({log_type:"fuel",title:"Заправка",mileage,amount,liters:liters>0?liters:null,event_date:todayLocalDate(),notes:fuelPrice.value?"Цена за литр: "+Number(fuelPrice.value).toFixed(2)+" ₽":"",add_to_budget:true,fund_source:"fuel"})});
      document.getElementById("today-fuel-dialog").close();await showDashboard();
    }catch(error){setTodayFormError("today-fuel-error",error.message);}
    finally{button.disabled=false;}
  });
  const submitFundSpend=async(kind,values)=>{
    const fund=todayFundAccount(kind==="products"?"Продукты":"Дом и быт");
    if(!fund)throw new Error("Фонд недоступен.");
    const amount=Number(values.get("amount")),comment=String(values.get("comment")||"").trim();
    if(!(amount>0)||!comment&&kind==="home")throw new Error("Укажите сумму"+(kind==="home"?" и что купили.":"."));
    await apiRequest("/api/v2/finance/accounts/"+fund.id+"/spend",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({action:"subtract",amount,comment:kind==="products"?([String(values.get("store_name")||"").trim(),comment].filter(Boolean).join(" · ")||"Чек"):comment})});
  };
  for(const kind of ["products","home"]){
    document.getElementById("today-"+kind+"-form")?.addEventListener("submit",async event=>{
      event.preventDefault();const form=event.currentTarget,button=form.querySelector('button[type="submit"]');button.disabled=true;setTodayFormError("today-"+kind+"-error");
      try{await submitFundSpend(kind,new FormData(form));document.getElementById("today-"+kind+"-dialog").close();await showDashboard();}
      catch(error){setTodayFormError("today-"+kind+"-error",error.message);}finally{button.disabled=false;}
    });
  }
  const quickTodoInput=document.getElementById("today-quick-text");
  const quickTodoListMode=document.getElementById("today-todo-list-mode");
  const quickTodoCreateTimeToggle=document.getElementById("today-todo-create-time-toggle");
  const quickTodoCreateTime=document.getElementById("today-todo-create-time");
  const quickTodoOptions=document.getElementById("today-todo-quick-options");
  let quickTodoCreateTimeEnabled=false;
  quickTodoCreateTimeToggle?.addEventListener("click",()=>{
    quickTodoCreateTimeEnabled=!quickTodoCreateTimeEnabled;
    quickTodoCreateTimeToggle.setAttribute("aria-pressed",String(quickTodoCreateTimeEnabled));
    if(quickTodoOptions)quickTodoOptions.hidden=!(quickTodoCreateTimeEnabled||quickTodoListEnabled);
    if(quickTodoCreateTime)quickTodoCreateTime.hidden=!quickTodoCreateTimeEnabled;
    if(quickTodoCreateTimeEnabled)quickTodoCreateTime?.focus();
    renderQuickTodoPreview();
  });
  const quickTodoVoiceButton=document.getElementById("today-todo-voice");
  const quickTodoVoiceStop=document.getElementById("today-todo-voice-stop");
  const quickTodoVoicePanel=document.getElementById("today-todo-voice-panel");
  const quickTodoVoiceStatus=document.getElementById("today-todo-voice-status");
  let quickTodoRecognition=null,quickTodoListEnabled=false,quickTodoVoiceText="";
  quickTodoListMode?.addEventListener("click",()=>{
    quickTodoListEnabled=!quickTodoListEnabled;
    quickTodoListMode.setAttribute("aria-pressed",String(quickTodoListEnabled));
    quickTodoInput?.classList.toggle("is-list-mode",quickTodoListEnabled);
    if(quickTodoInput){quickTodoInput.rows=quickTodoListEnabled?4:1;quickTodoInput.placeholder=quickTodoListEnabled?"Каждое дело с новой строки…":"Новое дело…";fitQuickTodoInput();}
    if(quickTodoOptions)quickTodoOptions.hidden=!(quickTodoListEnabled||quickTodoCreateTimeEnabled);
    renderQuickTodoPreview();
  });
  const stopTodoRecognition=()=>{
    if(!quickTodoRecognition)return;
    const recognition=quickTodoRecognition;quickTodoRecognition=null;
    try{recognition.stop();}catch(_){}
    if(quickTodoVoicePanel)quickTodoVoicePanel.hidden=true;
    if(quickTodoVoiceButton)quickTodoVoiceButton.hidden=false;
    if(quickTodoVoiceStop)quickTodoVoiceStop.hidden=true;
  };
  quickTodoVoiceButton?.addEventListener("click",()=>{
    const SpeechAPI=window.SpeechRecognition||window.webkitSpeechRecognition;
    if(!SpeechAPI){if(quickTodoVoiceStatus)quickTodoVoiceStatus.textContent="Голосовой ввод не поддерживается. Введите дела текстом.";return;}
    const recognition=new SpeechAPI();quickTodoRecognition=recognition;quickTodoVoiceText="";
    recognition.lang="ru-RU";recognition.interimResults=true;recognition.continuous=true;recognition.maxAlternatives=1;
    recognition.onresult=event=>{
      let interim="";
      for(let index=event.resultIndex;index<event.results.length;index++){
        const result=event.results[index],transcript=result[0]?.transcript||"";
        if(result.isFinal)quickTodoVoiceText+=" "+transcript;else interim+=" "+transcript;
      }
      const text=(quickTodoVoiceText+" "+interim).trim();
      if(quickTodoInput&&text){quickTodoInput.value=text;quickTodoInput.dispatchEvent(new Event("input",{bubbles:true}));}
      if(quickTodoVoiceStatus)quickTodoVoiceStatus.textContent=text||"Слушаю вас…";
    };
    recognition.onerror=event=>{
      if(quickTodoVoiceStatus)quickTodoVoiceStatus.textContent=event.error==="not-allowed"?"Микрофон запрещён. Проверьте доступы устройства в настройках.":"Ошибка распознавания: "+event.error;
    };
    recognition.onend=()=>{
      if(quickTodoRecognition===recognition)quickTodoRecognition=null;
      if(quickTodoVoicePanel)quickTodoVoicePanel.hidden=true;
      if(quickTodoVoiceButton)quickTodoVoiceButton.hidden=false;
      if(quickTodoVoiceStop)quickTodoVoiceStop.hidden=true;
      if(quickTodoInput&&quickTodoVoiceText.trim())quickTodoInput.value=quickTodoVoiceText.trim();
    };
    if(quickTodoVoicePanel)quickTodoVoicePanel.hidden=false;
    if(quickTodoVoiceButton)quickTodoVoiceButton.hidden=true;
    if(quickTodoVoiceStop)quickTodoVoiceStop.hidden=false;
    if(quickTodoVoiceStatus)quickTodoVoiceStatus.textContent="Слушаю вас…";
    try{recognition.start();}catch(error){quickTodoRecognition=null;if(quickTodoVoicePanel)quickTodoVoicePanel.hidden=true;if(quickTodoVoiceButton)quickTodoVoiceButton.hidden=false;if(quickTodoVoiceStatus)quickTodoVoiceStatus.textContent="Не удалось запустить микрофон: "+error.message;}
  });
  quickTodoVoiceStop?.addEventListener("click",stopTodoRecognition);
  const parseQuickTodos=value=>(window.FCV2Todos?.parseTodoUtterance(String(value||""),{listMode:quickTodoListEnabled})||[])
    .map(item=>({title:item.title,due_at:item.time?todayLocalDate()+"T"+item.time+":00":null})).filter(item=>item.title);
  const quickTodoPreview=document.getElementById("today-todo-preview"),quickTodoCancel=document.getElementById("today-quick-cancel"),quickTodoSubmit=document.getElementById("today-quick-task");
  const renderQuickTodoPreview=()=>{
    const raw=quickTodoInput?.value.trim()||"",items=parseQuickTodos(raw);if(!quickTodoPreview)return;
    quickTodoPreview.replaceChildren();
    if(!raw){quickTodoPreview.hidden=true;if(quickTodoCancel)quickTodoCancel.hidden=true;return;}
    if(!quickTodoListEnabled&&items.length<=1){quickTodoPreview.hidden=true;if(quickTodoCancel)quickTodoCancel.hidden=true;return;}
    quickTodoPreview.hidden=false;if(quickTodoCancel)quickTodoCancel.hidden=false;
    const heading=document.createElement("strong");heading.textContent="Предварительный просмотр · "+items.length+" "+(items.length===1?"дело":items.length<5?"дела":"дел");quickTodoPreview.append(heading);
    const list=document.createElement("ol");
    items.forEach((item,index)=>{
      const li=document.createElement("li");const title=document.createElement("span");title.textContent=item.title;li.append(title);
      if(quickTodoListEnabled&&quickTodoCreateTimeEnabled&&items.length>1){
        const time=document.createElement("input");time.type="time";time.className="fc-todo-preview-time";time.setAttribute("aria-label","Время для дела "+(index+1));time.value=item.due_at?item.due_at.slice(11,16):"";
        li.append(time);
      }else{
        const timeLabel=document.createElement("small");timeLabel.textContent=item.due_at?" · "+item.due_at.slice(11,16):" · без времени";li.append(timeLabel);
      }
      list.append(li);
    });quickTodoPreview.append(list);
    // The add button remains a compact plus icon in all modes.
  };
  const fitQuickTodoInput=()=>{if(!quickTodoInput)return;quickTodoInput.style.height="auto";quickTodoInput.style.height=Math.max(40,quickTodoInput.scrollHeight)+"px";};
  quickTodoInput?.addEventListener("input",()=>{
    if(/\n/.test(quickTodoInput.value)&&!quickTodoListEnabled){
      quickTodoListEnabled=true;quickTodoListMode?.setAttribute("aria-pressed","true");
      quickTodoInput.classList.add("is-list-mode");quickTodoInput.rows=4;
      quickTodoInput.placeholder="Каждое дело с новой строки…";
      if(quickTodoOptions)quickTodoOptions.hidden=false;
      if(quickTodoCreateTime)quickTodoCreateTime.hidden=true;
    }
    fitQuickTodoInput();renderQuickTodoPreview();
  });
  fitQuickTodoInput();
  quickTodoCancel?.addEventListener("click",()=>{if(quickTodoInput)quickTodoInput.value="";renderQuickTodoPreview();quickTodoInput?.focus();});
  document.getElementById("today-quick-task")?.addEventListener("click",async()=>{
    const input=quickTodoInput,raw=input?.value.trim();if(!raw){input?.focus();return;}
    const todos=parseQuickTodos(raw);
    if(!todos.length){if(quickTodoVoiceStatus)quickTodoVoiceStatus.textContent="Не удалось распознать дела. Разделите их запятыми или строками.";return;}
    if(quickTodoListEnabled&&quickTodoCreateTimeEnabled&&todos.length>1){
      quickTodoPreview?.querySelectorAll(".fc-todo-preview-time").forEach((time,index)=>{if(todos[index])todos[index].due_at=time.value?todayLocalDate()+"T"+time.value+":00":null;});
    }else if(quickTodoCreateTimeEnabled&&quickTodoCreateTime?.value&&todos.length===1&&!todos[0].due_at){
      todos[0].due_at=todayLocalDate()+"T"+quickTodoCreateTime.value+":00";
    }
    const button=document.getElementById("today-quick-task");button.disabled=true;let added=0;
    try{
      await Promise.all(todos.map(item=>apiRequest("/api/v2/tasks",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({...item,repeat_interval:"once",is_shared:Boolean(latestDashboardSnapshot?.family?.id)})})));added=todos.length;
      input.value="";input.rows=1;input.classList.remove("is-list-mode");quickTodoListEnabled=false;quickTodoListMode?.setAttribute("aria-pressed","false");input.placeholder="Новое дело…";input.style.height="40px";quickTodoCreateTimeEnabled=false;quickTodoCreateTimeToggle?.setAttribute("aria-pressed","false");if(quickTodoOptions)quickTodoOptions.hidden=true;if(quickTodoCreateTime)quickTodoCreateTime.value="";renderQuickTodoPreview();fitQuickTodoInput();await showDashboard();
      const note=document.getElementById("dashboard-note");if(note&&todos.length>1)note.textContent="Добавлено дел: "+added+".";
    }catch(error){if(added)input.value=todos.slice(added).map(item=>item.due_at?item.title+" в "+item.due_at.slice(11,16):item.title).join(quickTodoListEnabled?"\n":", ");const note=document.getElementById("dashboard-note");if(note)note.textContent="Добавлено "+added+" из "+todos.length+". "+error.message;}
    finally{button.disabled=false;}
  });
  document.getElementById("today-quick-shopping")?.addEventListener("click",async()=>{
    const input=quickTodoInput,raw=input?.value.trim();if(!raw){input?.focus();return;}
    const products=(quickTodoListEnabled||/[,;\n]/.test(raw)?raw.split(/[,;\n]+/):[raw]).map(value=>value.trim()).filter(Boolean);
    const button=document.getElementById("today-quick-shopping");button.disabled=true;let added=0;
    try{
      for(const title of products){await apiRequest("/api/v2/shopping/items",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({title,quantity:"",store_name:"",notes:"",is_shared:Boolean(latestDashboardSnapshot?.family?.id)})});added++;}
      input.value="";await showDashboard();
      const note=document.getElementById("dashboard-note");if(note&&products.length>1)note.textContent="Добавлено покупок: "+added+".";
    }catch(error){if(added)input.value=products.slice(added).join(quickTodoListEnabled?"\n":", ");const note=document.getElementById("dashboard-note");if(note)note.textContent="Добавлено "+added+" из "+products.length+". "+error.message;}
    finally{button.disabled=false;}
  });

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
  let shoppingAccordionInitialized = false;
  try { const savedStores = JSON.parse(localStorage.getItem("fc-v2-shopping-expanded-stores") || "[]"); if (Array.isArray(savedStores)) savedStores.forEach((name) => expandedShoppingStores.add(String(name))); } catch (_) {}
  const updateFamilyHubSummaries = (snapshot) => {
    const setSummary = (key, value) => {
      const node = document.querySelector('[data-family-hub-tile="' + key + '"] small');
      if (node) node.textContent = value;
    };
    const number = value => Number(value || 0).toLocaleString("ru-RU");
    const tasks = snapshot.tasks?.items || [];
    const now = new Date();
    const inSevenDays = new Date(now.getFullYear(), now.getMonth(), now.getDate() + 7, 23, 59, 59, 999);
    const upcomingTasks = tasks.filter(task => {
      if (task.is_completed || !task.due_at) return false;
      const due = new Date(task.due_at);
      return Number.isFinite(due.getTime()) && due >= new Date(now.getFullYear(), now.getMonth(), now.getDate()) && due <= inSevenDays;
    }).length;
    const eventCount = Number(snapshot.calendar_agenda?.stats?.events_upcoming_7d || 0);
    const birthdayItems = (snapshot.birthdays?.items || []).filter(item => Number.isFinite(Number(item.days_until)) && Number(item.days_until) >= 0)
      .sort((a,b) => Number(a.days_until)-Number(b.days_until));
    const upcomingTotal = eventCount + upcomingTasks;
    if (upcomingTotal) {
      setSummary("calendar", "На 7 дней: " + number(eventCount) + " событий · " + number(upcomingTasks) + " дел");
    } else if (birthdayItems.length) {
      const birthday = birthdayItems[0];
      setSummary("calendar", "День рождения: " + (birthday.person_name || "скоро") +
        (Number(birthday.days_until) === 0 ? " · сегодня" : " · через " + number(birthday.days_until) + " дн."));
    } else {
      setSummary("calendar", "Ближайших событий нет");
    }

    const vehicleSummary = document.getElementById("vehicle-summary");
    const vehicleName = vehicleSummary?.querySelector(".fc-vehicle-overview strong")?.textContent?.trim();
    const mileage = vehicleSummary?.querySelector(".fc-vehicle-mileage")?.textContent?.trim();
    const oil = vehicleSummary?.querySelector(".fc-vehicle-oil")?.textContent?.trim();
    if (vehicleName) {
      setSummary("vehicle", [vehicleName, mileage, oil].filter(Boolean).join(" · "));
    } else if (vehicleSummary?.querySelector(".fc-vehicle-empty-intro")) {
      setSummary("vehicle", "Автомобиль пока не добавлен");
    } else {
      setSummary("vehicle", "Загружаем данные автомобиля…");
    }

    const homeItems = snapshot.home?.items || [];
    const homeReminderRows = document.querySelectorAll("#home-reminders .fc-home-reminder").length;
    const dateLimit = new Date(); dateLimit.setDate(dateLimit.getDate() + 30);
    const dateLimitIso = dateLimit.toLocaleDateString("sv-SE");
    const dataReminderCount = homeItems.filter(item =>
      [item.warranty_until, item.maintenance_date].some(value => value && value <= dateLimitIso)
    ).length;
    const reminderCount = homeReminderRows || dataReminderCount;
    if (homeItems.length) {
      setSummary("home", "Вещей: " + number(homeItems.length) + " · напоминаний: " + number(reminderCount));
    } else {
      setSummary("home", "Каталог пока пуст");
    }

    const today = new Date().toLocaleDateString("sv-SE");
    const medicationItems = snapshot.medication_courses?.items;
    const activeMedicationCount = Array.isArray(medicationItems)
      ? medicationItems.filter(course => Boolean(course.is_active) && (!course.end_date || course.end_date >= today)).length
      : document.querySelectorAll("#medication-course-list .fc-medication-course").length;
    setSummary("medication", activeMedicationCount
      ? "Активных курсов: " + number(activeMedicationCount)
      : "Активных курсов пока нет");

    const money = value => value !== null && value !== undefined && value !== "" && Number.isFinite(Number(value))
      ? Number(value).toLocaleString("ru-RU", {minimumFractionDigits:0, maximumFractionDigits:2}) + " ₽" : "—";
        const shoppingFunds = snapshot.shopping_funds?.items || [];
    const vehicleFunds = snapshot.vehicle_funds || {};
    const fundByName = name => shoppingFunds.find(item => item.name === name) ||
      (vehicleFunds.items || []).find(item => item.name === name);
    const balances = {
      "budget": vehicleFunds.general_budget_balance,
      "products": fundByName("Продукты")?.balance,
      "home": fundByName("Дом и быт")?.balance,
      "fuel": fundByName("Бензин")?.balance,
          };
    Object.entries(balances).forEach(([key,value]) => {
      const node = document.getElementById("today-fund-" + key);
      if (node) node.textContent = money(value);
    });
  };
  let familyHubSummaryObserver = null;
  const observeFamilyHubSummarySources = () => {
    if (familyHubSummaryObserver) return;
    familyHubSummaryObserver = new MutationObserver(() => {
      if (latestDashboardSnapshot) updateFamilyHubSummaries(latestDashboardSnapshot);
    });
    ["vehicle-summary","home-reminders","medication-course-list"].forEach(id => {
      const node = document.getElementById(id);
      if (node) familyHubSummaryObserver.observe(node, {childList:true,subtree:true,characterData:true});
    });
  };

  const renderDashboard = (snapshot) => {
    latestDashboardSnapshot = snapshot;
    window.FCV2Priorities.render(snapshot, { apiRequest, refresh: showDashboard });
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
    window.FCV2Finance.render(
      snapshot.finance || {},
      Boolean(snapshot.family?.is_admin || !snapshot.family?.id),
      { apiRequest, showDashboard }
    );
    const taskOpenCount = document.getElementById("task-open-count");
    if (taskOpenCount) taskOpenCount.textContent = snapshot.tasks?.open ?? 0;
    const taskDoneCount = document.getElementById("task-done-count");
    if (taskDoneCount) taskDoneCount.textContent = snapshot.tasks?.completed ?? 0;

    const tasksList = document.getElementById("tasks-list");
    const renderTaskRows = (items) => {
      // The task card may be absent in a reduced/permission-filtered layout.
      // Keep dashboard rendering alive instead of dereferencing a missing node.
      if (!tasksList) return;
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
        empty.textContent = "Для выбранного исполнителя открытых дел нет.";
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
      if (taskCount) taskCount.textContent = ordered.length ? "Совпадений: " + ordered.length + " · показано " + visibleTasks.length : "Дела не найдены";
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
        if (Number(snapshot.workspace_member_count || 0) > 1 && task.created_by_name) {
          const author = document.createElement("small");
          author.className = "fc-item-author";
          author.textContent = "Добавил: " + task.created_by_name;
          copy.append(author);
        }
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
    const renderTodayTodos=async(localTasks=null)=>{
      const list=document.getElementById("today-todos-list");
      const completedList=document.getElementById("today-todos-completed-list");
      const completedWrap=document.getElementById("today-todos-completed");
      if(!list||!completedList||!completedWrap)return;
      const todayKey=snapshot.date||todayLocalDate();
      let all=Array.isArray(localTasks)?localTasks:(snapshot.tasks?.items||[]);
      if(!Array.isArray(localTasks)){try{const fullTaskList=await apiRequest("/api/v2/tasks?include_completed=true");if(Array.isArray(fullTaskList.items))all=fullTaskList.items;}catch(_){}}
      const dayKey=value=>{
        if(!value)return "";
        const raw=String(value);
        if(/^\d{4}-\d{2}-\d{2}/.test(raw))return raw.slice(0,10);
        const d=new Date(value);return Number.isFinite(d.getTime())?[d.getFullYear(),String(d.getMonth()+1).padStart(2,"0"),String(d.getDate()).padStart(2,"0")].join("-"):"";
      };
      const active=all.filter(task=>!task.is_completed&&!task.is_archived);
      const done=all.filter(task=>task.is_completed&&!task.is_archived).sort((a,b)=>Number(b.id||0)-Number(a.id||0));
      const todayDate=new Date(todayKey+"T00:00:00");
      const horizon=new Date(todayDate);horizon.setDate(horizon.getDate()+90);
      const horizonKey=dayKey(horizon);
      const overdueTasks=active.filter(task=>task.due_at&&dayKey(task.due_at)<todayKey);
      const todayTasks=active.filter(task=>task.due_at&&dayKey(task.due_at)===todayKey);
      const futureTasks=active.filter(task=>task.due_at&&dayKey(task.due_at)>todayKey&&dayKey(task.due_at)<=horizonKey);
      const noDateTasks=active.filter(task=>!task.due_at);
      let activeCountValue=active.length,completedCountValue=done.length;
      window.FCV2TodayTaskCount=activeCountValue;
      const priorityCount=document.getElementById("today-priority-task-count");if(priorityCount)priorityCount.textContent=String(activeCountValue);
      const parseStamp=task=>{const d=task.due_at?new Date(task.due_at):null;return d&&Number.isFinite(d.getTime())?d.getTime():Number.MAX_SAFE_INTEGER;};
      const sortTasks=(a,b)=>parseStamp(a)-parseStamp(b)||String(a.title||"").localeCompare(String(b.title||""),"ru");
      [overdueTasks,todayTasks,futureTasks,noDateTasks].forEach(items=>items.sort(sortTasks));
      const makeRow=(task,isDone)=>{
        const row=document.createElement("div");row.className="fc-todo-row"+(isDone?" is-completed":"");
        const check=document.createElement("input");check.type="checkbox";check.checked=Boolean(task.is_completed);check.setAttribute("aria-label",isDone?"Вернуть дело в активные":"Отметить дело выполненным");
        check.addEventListener("change",async()=>{
          const next=check.checked,parent=row.parentElement,nextSibling=row.nextSibling;
          check.disabled=true;activeCountValue=Math.max(0,activeCountValue+(next?-1:1));completedCountValue=Math.max(0,completedCountValue+(next?1:-1));row.classList.toggle("is-completed",next);
          if(next){row.remove();completedList.append(row);completedWrap.hidden=false;}else{row.remove();list.append(row);}
          updateCounts();
          try{await apiRequest("/api/v2/tasks/"+task.id,{method:"PATCH",headers:{"Content-Type":"application/json"},body:JSON.stringify({is_completed:next})});await renderTodayTodos();}
          catch(error){activeCountValue=Math.max(0,activeCountValue+(next?1:-1));completedCountValue=Math.max(0,completedCountValue+(next?-1:1));check.checked=!next;check.disabled=false;row.classList.toggle("is-completed",!next);if(parent)parent.insertBefore(row,nextSibling);updateCounts();showTodoError(error);}
        });
        const title=document.createElement("button");title.type="button";title.className="fc-todo-title fc-todo-title-button";title.textContent=task.title||"Без названия";title.setAttribute("aria-label","Изменить дело: "+title.textContent);row.append(check,title);
        const dueDate=task.due_at?new Date(task.due_at):null;
        const validDue=dueDate&&Number.isFinite(dueDate.getTime());
        if(validDue){
          const badge=document.createElement("button");badge.type="button";badge.className="fc-todo-time-badge"+(dayKey(task.due_at)<todayKey||dueDate.getTime()<Date.now()?" is-overdue":"");
          badge.textContent=dayKey(task.due_at)===todayKey?dueDate.toLocaleTimeString("ru-RU",{hour:"2-digit",minute:"2-digit"}):dueDate.toLocaleString("ru-RU",{day:"2-digit",month:"short",hour:"2-digit",minute:"2-digit"});
          badge.setAttribute("aria-label","Изменить дату и время дела");row.append(badge);
        }
        if(!isDone){
          const editor=document.createElement("div");editor.className="fc-todo-inline-editor";editor.hidden=true;
          const nameInput=document.createElement("input");nameInput.type="text";nameInput.maxLength=500;nameInput.value=task.title||"";nameInput.className="fc-todo-edit-title";nameInput.setAttribute("aria-label","Текст дела");
          const saveTitle=document.createElement("button");saveTitle.type="button";saveTitle.textContent="✓";saveTitle.setAttribute("aria-label","Сохранить текст дела");
          const controls=document.createElement("div");controls.className="fc-todo-edit-actions";
          const dateInput=document.createElement("input");dateInput.type="date";dateInput.className="fc-todo-edit-date";dateInput.setAttribute("aria-label","Новая дата дела");dateInput.value=validDue?dayKey(task.due_at):todayKey;
          const time=document.createElement("input");time.type="time";time.className="fc-todo-time-input";time.setAttribute("aria-label","Время дела");if(validDue)time.value=String(dueDate.getHours()).padStart(2,"0")+":"+String(dueDate.getMinutes()).padStart(2,"0");
          const today=document.createElement("button");today.type="button";today.textContent="Сегодня";
          const tomorrow=document.createElement("button");tomorrow.type="button";tomorrow.textContent="Завтра";
          const clearDue=document.createElement("button");clearDue.type="button";clearDue.textContent="Без даты";
          const patch=async(payload)=>{
            editor.querySelectorAll("button,input").forEach(node=>node.disabled=true);
            const previous={};Object.keys(payload).forEach(key=>{previous[key]=task[key];task[key]=payload[key];});
            await renderTodayTodos(all);
            try{await apiRequest("/api/v2/tasks/"+task.id,{method:"PATCH",headers:{"Content-Type":"application/json"},body:JSON.stringify(payload)});await renderTodayTodos(all);}
            catch(error){Object.keys(previous).forEach(key=>{task[key]=previous[key];});await renderTodayTodos(all);showTodoError(error);}
          };
          const saveName=()=>{const value=nameInput.value.trim();if(!value){nameInput.focus();return;}patch({title:value});};
          const saveDate=()=>{if(!dateInput.value){dateInput.focus();return;}patch({due_at:dateInput.value+"T"+(time.value||"23:59")+":00"});};
          saveTitle.addEventListener("click",saveName);nameInput.addEventListener("keydown",event=>{if(event.key==="Enter"){event.preventDefault();saveName();}if(event.key==="Escape"){editor.hidden=true;nameInput.value=task.title||"";}});
          today.addEventListener("click",()=>{dateInput.value=todayKey;saveDate();});
          tomorrow.addEventListener("click",()=>{const d=new Date(todayKey+"T12:00:00");d.setDate(d.getDate()+1);dateInput.value=dayKey(d);saveDate();});
          dateInput.addEventListener("change",saveDate);time.addEventListener("change",saveDate);
          clearDue.addEventListener("click",()=>patch({due_at:null}));
          controls.append(dateInput,time,today,tomorrow,clearDue);editor.append(nameInput,saveTitle,controls);row.append(editor);
          const openTitleEditor=()=>{editor.hidden=false;controls.hidden=true;nameInput.hidden=false;saveTitle.hidden=false;nameInput.focus();nameInput.select();};
          const openDateEditor=()=>{editor.hidden=false;controls.hidden=false;nameInput.hidden=true;saveTitle.hidden=true;dateInput.focus();};
          title.addEventListener("click",openTitleEditor);row.querySelector(".fc-todo-time-badge")?.addEventListener("click",openDateEditor);
          if(overdueTasks.includes(task)){const reschedule=document.createElement("button");reschedule.type="button";reschedule.className="fc-todo-reschedule";reschedule.textContent="Перенести";reschedule.addEventListener("click",openDateEditor);row.append(reschedule);}
        }
        if(!isDone){const remove=document.createElement("button");remove.type="button";remove.className="fc-todo-delete";remove.textContent="×";remove.setAttribute("aria-label","Удалить дело: "+(task.title||"Без названия"));remove.title="Удалить дело";remove.addEventListener("click",async()=>{const parent=row.parentElement,next=row.nextSibling;row.remove();remove.disabled=true;activeCountValue=Math.max(0,activeCountValue-1);updateCounts();try{await apiRequest("/api/v2/tasks/"+task.id,{method:"DELETE"});await renderTodayTodos();}catch(error){if(parent)parent.insertBefore(row,next);activeCountValue++;remove.disabled=false;updateCounts();showTodoError(error);}});row.append(remove);}
        return row;
      };
      const showTodoError=error=>{const note=document.getElementById("dashboard-note");if(note)note.textContent=error?.message||"Не удалось сохранить задачу.";};
      const updateCounts=()=>{window.FCV2TodayTaskCount=activeCountValue;const priorityCount=document.getElementById("today-priority-task-count");if(priorityCount)priorityCount.textContent=String(activeCountValue);const activeCount=document.getElementById("today-todos-active-count");if(activeCount)activeCount.textContent="· "+activeCountValue;const count=document.getElementById("today-todos-completed-count");if(count)count.textContent=String(completedCountValue);};
      const renderGroup=(label,items,key,open=false)=>{
        if(!items.length)return;
        const section=document.createElement("details");section.className="fc-todo-group fc-todo-group-"+key;section.open=open;
        const summary=document.createElement("summary");summary.className="fc-todo-group-summary";
        const name=document.createElement("span");name.textContent=label;
        const count=document.createElement("span");count.className="fc-todo-group-count";count.textContent=String(items.length);
        const arrow=document.createElement("span");arrow.className="fc-todo-group-arrow";arrow.textContent="⌄";
        summary.append(name,count,arrow);section.append(summary);
        const body=document.createElement("div");body.className="fc-todo-group-items";items.forEach(task=>body.append(makeRow(task,false)));section.append(body);list.append(section);
      };
      list.replaceChildren();
      renderGroup("Просрочено",overdueTasks,"overdue",true);
      renderGroup("Сегодня",todayTasks,"today",true);
      renderGroup("Ближайшие 90 дней",futureTasks,"future",false);
      renderGroup("Без даты",noDateTasks,"no-date",false);
      if(!active.length){const empty=document.createElement("p");empty.className="fc-list-empty";empty.textContent="На сегодня пока нет активных дел.";list.append(empty);}
      completedList.replaceChildren();done.forEach(task=>completedList.append(makeRow(task,true)));
      completedWrap.hidden=!done.length;
      updateCounts();
    };
    renderTodayTodos();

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
            .catch((error) => { /* Background refresh/filter failures stay out of dashboard notes. */ });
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
        .catch((error) => { /* Background refresh/filter failures stay out of dashboard notes. */ });
    } else {
      renderTaskRows(snapshot.tasks?.items || []);
    }

    const shoppingList = document.getElementById("shopping-list");
    shoppingList.replaceChildren();
    const shoppingItems = snapshot.shopping?.items || [];
    const miniShoppingList=document.getElementById("today-shopping-mini-list");
    const miniShoppingCount=document.getElementById("today-shopping-mini-count");
    const pendingMiniShopping=shoppingItems.filter(item=>!item.is_purchased);
    if(miniShoppingCount)miniShoppingCount.textContent=String(pendingMiniShopping.length);
    if(miniShoppingList){
      miniShoppingList.replaceChildren();
      if(!pendingMiniShopping.length){const empty=document.createElement("div");empty.className="fc-today-shopping-empty";empty.textContent="Все куплено";const add=document.createElement("button");add.type="button";add.className="fc-today-shopping-open";add.textContent="Добавить покупки";add.addEventListener("click",()=>window.FCV2SetSection?.("shopping"));miniShoppingList.append(empty,add);}
      else pendingMiniShopping.slice(0,7).forEach(item=>{
        const row=document.createElement("label");row.className="fc-today-shopping-row";
        const checkbox=document.createElement("input");checkbox.type="checkbox";checkbox.checked=false;checkbox.setAttribute("aria-label","Отметить купленным: "+(item.title||"товар"));
        const title=document.createElement("span");title.className="fc-today-shopping-title";title.textContent=item.title||"Без названия";
        row.append(checkbox,title);
        if(item.quantity){const quantity=document.createElement("small");quantity.textContent=String(item.quantity);row.append(quantity);}
        checkbox.addEventListener("change",async()=>{checkbox.disabled=true;try{const updated=await apiRequest("/api/v2/shopping/items/"+item.id,{method:"PATCH",headers:{"Content-Type":"application/json"},body:JSON.stringify({is_purchased:true})});Object.assign(item,updated);snapshot.shopping.active_count=shoppingItems.filter(entry=>!entry.is_purchased).length;renderDashboard(snapshot);}catch(error){checkbox.checked=false;checkbox.disabled=false;const note=document.getElementById("dashboard-note");if(note)note.textContent=error.message||"Не удалось обновить покупку.";}});
        miniShoppingList.append(row);
      });
    }
    const miniShoppingOpen=document.getElementById("today-shopping-open");if(miniShoppingOpen&&!miniShoppingOpen.dataset.initialized){miniShoppingOpen.dataset.initialized="true";miniShoppingOpen.addEventListener("click",event=>{event.preventDefault();event.stopPropagation();window.FCV2SetSection?.("shopping");});}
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
        purchaseAllButton.addEventListener("click", async () => {
          await loadShoppingFunds();
          const checked = (latestDashboardSnapshot?.shopping?.items || []).filter((item) => item.is_purchased);
          if (!checked.length) return;
          const dialog = document.getElementById("shopping-checkout-dialog");
          const form = document.getElementById("shopping-checkout-form");
          document.getElementById("shopping-checkout-count").textContent = "В чеке будет " + checked.length + " отмеченных товаров.";
          form.elements.item_ids.value = JSON.stringify(checked.map((item) => item.id));
          form.elements.store_name.value = quickShoppingForm?.elements.store_name.value || checked[0]?.store_name || "";
          form.elements.receipt_total.value = "";
          // Budget recording is available in personal and shared workspaces alike.
          form.elements.add_to_budget.disabled = false;
          if (typeof dialog.showModal === "function") dialog.showModal();
        });
        purchaseAllButton.dataset.initialized = "true";
      }
    }
    const calendarStats = snapshot.calendar_agenda?.stats || {};
    const calendarStatsNode = document.getElementById("calendar-stats-summary");
    if (calendarStatsNode) calendarStatsNode.textContent = "Дел просрочено: " + Number(calendarStats.tasks_overdue || 0) + " · без срока: " + Number(calendarStats.tasks_undated || 0) + " · событий просрочено: " + Number(calendarStats.events_overdue || 0) + " · событий на 7 дней: " + Number(calendarStats.events_upcoming_7d || 0);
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
    if (!shoppingAccordionInitialized) {
      const availableStoreNames = new Set(orderedStoreGroups.map(([name]) => name));
      for (const savedName of [...expandedShoppingStores]) {
        if (!availableStoreNames.has(savedName)) expandedShoppingStores.delete(savedName);
      }
      if (orderedStoreGroups.length && !expandedShoppingStores.size) expandedShoppingStores.add(orderedStoreGroups[0][0]);
      shoppingAccordionInitialized = true;
      try { localStorage.setItem("fc-v2-shopping-expanded-stores", JSON.stringify([...expandedShoppingStores])); } catch (_) {}
    }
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
            const updated = await apiRequest("/api/v2/shopping/items/" + item.id, { method: "PATCH", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ is_purchased: checkbox.checked }) });
            // Patch the cached item and rerender from memory; avoid a 12-section snapshot fetch.
            const cached = latestDashboardSnapshot?.shopping?.items?.find((entry) => Number(entry.id) === Number(item.id));
            if (cached) Object.assign(cached, updated);
            if (latestDashboardSnapshot?.shopping) {
              latestDashboardSnapshot.shopping.active_count = latestDashboardSnapshot.shopping.items.filter((entry) => !entry.is_purchased).length;
              renderDashboard(latestDashboardSnapshot);
            }
          } catch (error) { checkbox.checked = !checkbox.checked; document.getElementById("dashboard-note").textContent = error.message; checkbox.disabled = false; }
        });
        const copy = document.createElement("span"); copy.className = "fc-shopping-copy";
        const title = document.createElement("strong"); title.textContent = item.title;
        copy.append(title);
        if (Number(snapshot.workspace_member_count || 0) > 1 && item.created_by_name) {
          const author = document.createElement("small");
          author.className = "fc-item-author";
          author.textContent = "Добавил: " + item.created_by_name;
          copy.append(author);
        }
        const edit = document.createElement("button"); edit.type = "button"; edit.className = "fc-text-button fc-shopping-edit"; edit.textContent = "✎"; edit.setAttribute("aria-label", "Редактировать: " + item.title);
        edit.addEventListener("click", () => {
          const dialog = document.getElementById("shopping-item-dialog"); const form = document.getElementById("shopping-item-edit-form");
          form.elements.item_id.value = String(item.id); form.elements.title.value = item.title || ""; form.elements.quantity.value = item.quantity || ""; form.elements.store_name.value = item.store_name || ""; form.elements.notes.value = item.notes || "";
          if (typeof dialog.showModal === "function") dialog.showModal(); else document.getElementById("dashboard-note").textContent = "Ваш браузер не поддерживает диалог редактирования.";
        });
        row.append(checkbox, copy);
        if (item.quantity) {
          const quantity = document.createElement("span");
          quantity.className = "fc-shopping-quantity-badge";
          quantity.textContent = item.quantity;
          row.append(quantity);
        }
        row.append(edit); rows.append(row);
      });
    });
    updateShoppingSelectionControls();

    const mealData = snapshot.meals || {};
    const dayNames = ["Понедельник", "Вторник", "Среда", "Четверг", "Пятница", "Суббота", "Воскресенье"];
    const mealLabels = { breakfast: "Завтрак", lunch: "Обед", dinner: "Ужин" };
    const weekList = document.getElementById("meal-week-list");
    weekList.replaceChildren();
    const weekItems = mealData.week || [];
    const filledSlots = weekItems.filter((item) => Boolean(item.recipe_title || item.custom_title)).length;
    const selectedDayFilled = weekItems.filter((item) => item.day_index === selectedWeekDay && Boolean(item.recipe_title || item.custom_title)).length;
    const mealSummary = document.getElementById("meal-week-summary");
    if (mealSummary) mealSummary.textContent = dayNames[selectedWeekDay] + " · заполнено " + selectedDayFilled + " из 3 приёмов пищи";
    const mealProgress = document.getElementById("meal-week-progress");
    if (mealProgress) mealProgress.textContent = "Меню недели: " + filledSlots + " из 21 · " + Math.round(filledSlots / 21 * 100) + "%";
    mealDayButtons.forEach((button) => {
      const dayIndex = Number(button.dataset.mealDay);
      const active = dayIndex === selectedWeekDay;
      const dayFilled = weekItems.filter((item) => item.day_index === dayIndex && Boolean(item.recipe_title || item.custom_title)).length;
      button.dataset.mealsFilled = String(dayFilled);
      button.setAttribute("aria-pressed", String(active));
      button.setAttribute("aria-label", dayNames[dayIndex] + ", " + dayFilled + " из 3 приёмов пищи заполнено");
      button.title = dayNames[dayIndex] + " · " + dayFilled + "/3";
    });
    const weeklyIngredientsButton = document.getElementById("weekly-menu-ingredients-open");
    const weeklyIngredientCount = (mealData.ingredients || []).length;
    if (weeklyIngredientsButton) {
      weeklyIngredientsButton.disabled = weeklyIngredientCount === 0;
      weeklyIngredientsButton.textContent = weeklyIngredientCount
        ? "В покупки · " + weeklyIngredientCount + " ингредиентов"
        : "Отправить ингредиенты недели в список покупок";
    }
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
        document.getElementById("meal-slot-is-shared").checked = Boolean(slot?.is_shared);
        hiddenForm.elements.day_index.value = String(selectedWeekDay);
        document.getElementById("meal-slot-day").value = String(selectedWeekDay);
        hiddenForm.elements.meal_type.value = mealType;
        document.getElementById("meal-slot-type").value = mealType;
        document.getElementById("meal-slot-title").textContent = mealLabels[mealType] + " · " + dayNames[selectedWeekDay];
        const mealError = document.getElementById("meal-slot-error");
        if (mealError) { mealError.hidden = true; mealError.textContent = ""; }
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
        control.addEventListener("change", applyRecipeFilters);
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
      row.className = "fc-data-row fc-recipe-row";
      row.dataset.recipeSearchText = recipeSearchText;
      row.dataset.recipeCategory = recipeCategoryText;
      const copy = document.createElement("span");
      copy.className = "fc-shopping-copy";
      const title = document.createElement("strong");
      title.textContent = recipe.title;
      const meta = document.createElement("small");
      meta.textContent = recipe.category || "Другое";
      copy.append(title, meta);
      const openRecipe = document.createElement("button");
      openRecipe.type = "button";
      openRecipe.className = "fc-small-button";
      openRecipe.textContent = "Открыть";
      openRecipe.addEventListener("click", () => {
        document.getElementById("recipe-detail-title").textContent = recipe.title;
        document.getElementById("recipe-detail-category").textContent = recipe.category || "Другое";
        document.getElementById("recipe-detail-ingredients").textContent = recipe.ingredients || "Ингредиенты не указаны.";
        const stepsView = document.getElementById("recipe-detail-instructions");
        stepsView.replaceChildren();
        const recipeSteps = String(recipe.instructions || "").replace(/\\n/g, "\n").split(/\r?\n/).map((step) => step.trim()).filter(Boolean);
        const progressKey = "fc-v2-recipe-step-progress:" + String(snapshot.current_user_id || "guest");
        const progressSignature = recipeSteps.join("\\n");
        let progressStore = {};
        try {
          const parsed = JSON.parse(window.localStorage.getItem(progressKey) || "{}");
          if (parsed && typeof parsed === "object" && !Array.isArray(parsed)) progressStore = parsed;
        } catch (_) {}
        const savedProgress = progressStore[String(recipe.id)];
        const completedSteps = savedProgress && savedProgress.signature === progressSignature
          && Array.isArray(savedProgress.completed)
          ? new Set(savedProgress.completed.filter((index) => Number.isInteger(index) && index >= 0 && index < recipeSteps.length))
          : new Set();
        const persistStepProgress = () => {
          progressStore[String(recipe.id)] = {
            signature: progressSignature,
            completed: [...completedSteps].sort((a, b) => a - b)
          };
          const entries = Object.entries(progressStore).slice(-100);
          try { window.localStorage.setItem(progressKey, JSON.stringify(Object.fromEntries(entries))); } catch (_) {}
        };
        if (!recipeSteps.length) { const empty = document.createElement("p"); empty.className = "fc-form-hint"; empty.textContent = "Приготовление не добавлено."; stepsView.append(empty); }
        recipeSteps.forEach((step, index) => {
          const card = document.createElement("button"); card.type = "button"; card.className = "fc-recipe-step-card";
          const done = completedSteps.has(index);
          card.classList.toggle("is-done", done);
          card.setAttribute("aria-pressed", String(done));
          card.setAttribute("aria-label", "Шаг " + (index + 1) + (done ? ", выполнен" : ", не выполнен"));
          const heading = document.createElement("strong"); heading.textContent = "Шаг " + (index + 1);
          const content = document.createElement("span"); content.textContent = step;
          const check = document.createElement("span"); check.className = "fc-recipe-step-check"; check.textContent = "✓";
          check.hidden = !done;
          card.append(heading, content, check);
          card.addEventListener("click", () => {
            const nextDone = !completedSteps.has(index);
            if (nextDone) completedSteps.add(index); else completedSteps.delete(index);
            card.classList.toggle("is-done", nextDone);
            card.setAttribute("aria-pressed", String(nextDone));
            card.setAttribute("aria-label", "Шаг " + (index + 1) + (nextDone ? ", выполнен" : ", не выполнен"));
            check.hidden = !nextDone;
            persistStepProgress();
          });
          stepsView.append(card);
        });
        const editButton = document.getElementById("recipe-detail-edit");
        editButton.hidden = recipe.owner_id !== snapshot.current_user_id;
        editButton.dataset.recipeId = String(recipe.id);
        const deleteButton = document.getElementById("recipe-detail-delete");
        deleteButton.hidden = recipe.owner_id !== snapshot.current_user_id;
        deleteButton.dataset.recipeId = String(recipe.id);
        document.getElementById("recipe-detail-shopping").dataset.recipeId = String(recipe.id);
        document.getElementById("recipe-detail-menu").dataset.recipeId = String(recipe.id);
        document.getElementById("recipe-detail-dialog").showModal();
      });
      row.append(copy, openRecipe);
      recipeList.append(row);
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
    const mealTypeLabels = { breakfast: "Завтрак", lunch: "Обед", dinner: "Ужин", holiday: "Праздничный стол" };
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
    updateFamilyHubSummaries(snapshot);
    observeFamilyHubSummarySources();
    setSection(activeSection);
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
    const priorityStart = new Date(currentDate + "T00:00:00");
    const priorityEnd = new Date(priorityStart); priorityEnd.setDate(priorityEnd.getDate() + 6); priorityEnd.setHours(23,59,59,999);
    const priorityAgendaQuery = "?from_at=" + encodeURIComponent(formatLocalDateTime(priorityStart)) + "&to_at=" + encodeURIComponent(formatLocalDateTime(priorityEnd)) + "&include_completed=true";
    const [financeSummary, financeAccounts, financeMandatory, financeRuns, calendarAgenda, financeCycle, financeMandatoryOverview, financeForecast, shoppingStores, shoppingFunds, vehicleFunds, medicationCourses, priorityAgenda, priorityBirthdays] = await Promise.all([
      apiRequest("/api/v2/finance/summary").catch(() => ({})),
      apiRequest("/api/v2/finance/accounts").catch(() => ({ items: [] })),
      apiRequest("/api/v2/finance/mandatory").catch(() => ({ items: [] })),
      apiRequest("/api/v2/finance/mandatory/runs").catch(() => ({ items: [] })),
      apiRequest("/api/v2/calendar/events/agenda" + agendaQuery).catch(() => null),
      apiRequest("/api/v2/finance/cycle").catch(() => ({})),
      apiRequest("/api/v2/finance/mandatory/overview").catch(() => ({})),
      apiRequest("/api/v2/finance/forecast").catch(() => ({})),
      apiRequest("/api/v2/shopping/items/stores/summary").catch(() => ({ items: [] })),
      apiRequest("/api/v2/finance/accounts/shopping-funds").catch(() => ({ items: [] })),
      apiRequest("/api/v2/vehicles/funds").catch(() => ({ items: [], general_budget_balance: null })),
      apiRequest("/api/v2/health/medication-courses").catch(() => ({ items: [] })),
      apiRequest("/api/v2/calendar/events/agenda" + priorityAgendaQuery).catch(() => ({events:[],tasks:[],items:[]})),
      apiRequest("/api/v2/birthdays").catch(() => ({items:snapshot.birthdays?.items||[]}))
    ]);
    snapshot.shopping.stores = shoppingStores.items || [];
    snapshot.shopping_funds = shoppingFunds;
    snapshot.vehicle_funds = vehicleFunds;
    snapshot.medication_courses = medicationCourses;
    snapshot.finance = { summary: financeSummary, accounts: financeAccounts,
      mandatory: financeMandatory, mandatoryRuns: financeRuns, cycle: financeCycle,
      mandatoryOverview: financeMandatoryOverview, forecast: financeForecast };
    snapshot.calendar_agenda = calendarAgenda;
    snapshot.priority_agenda = priorityAgenda;
    snapshot.priority_birthdays = priorityBirthdays.items || snapshot.birthdays?.items || [];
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
      if (!quiet && dashboardNote) dashboardNote.textContent = "Данные обновлены.";
    } finally {
      if (refreshButton && !quiet) {
        refreshButton.disabled = false;
        refreshButton.classList.remove("is-spinning");
      }
    }
  };
  refreshButton?.addEventListener("click", () => {
    refresh().catch(error => { if (dashboardNote) dashboardNote.textContent = error.message; });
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
        if (dashboardNote) dashboardNote.textContent = error.message;
      });
    }
  });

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
      clearDashboardNote();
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
        body: JSON.stringify({
          income_dates: incomeDates,
          close_day: Number(form.elements.close_day.value),
          cycle_mode: String(form.elements.cycle_mode.value)
        })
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
        document.getElementById("dashboard-note").textContent = "Для повторяющейся дела укажите срок.";
        return;
      }
      if (repeatInterval === "custom" && (!customNextAt || Date.parse(customNextAt) <= Date.parse(dueAt))) {
        customNextInput?.reportValidity();
        document.getElementById("dashboard-note").textContent = "Следующее выполнение должно быть позже текущего срока.";
        return;
      }
      button.disabled = true;
      try {
        const createdTask = await apiRequest("/api/v2/tasks", {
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
        // Keep task counters/list fresh from the POST response without refetching all modules.
        if (latestDashboardSnapshot?.tasks) {
          latestDashboardSnapshot.tasks.open = Number(latestDashboardSnapshot.tasks.open || 0) + 1;
          latestDashboardSnapshot.tasks.items = [createdTask, ...(latestDashboardSnapshot.tasks.items || [])].slice(0, 8);
          latestDashboardSnapshot.priority_items = [
            ...(latestDashboardSnapshot.priority_items || []),
            ...(createdTask.due_at ? [{ kind: "task", title: createdTask.title, detail: "Дело", starts_at: createdTask.due_at }] : [])
          ];
          renderDashboard(latestDashboardSnapshot);
        }
      } catch (error) {
        document.getElementById("dashboard-note").textContent = error.message;
      } finally {
        button.disabled = false;
      }
    });
  }

  const receiptsList = document.getElementById("shopping-receipts-archive-list");
  const receiptsClear = document.getElementById("shopping-receipts-clear");
  let receiptsLoaded = false;
  async function loadShoppingReceipts(force = false) {
    if (!receiptsList || (receiptsLoaded && !force)) return;
    receiptsList.replaceChildren();
    const loading = document.createElement("p");
    loading.className = "fc-list-empty"; loading.textContent = "Загружаем чеки…";
    receiptsList.append(loading);
    try {
      const result = await apiRequest("/api/v2/shopping/items/receipts?limit=50");
      receiptsList.replaceChildren();
      receiptsLoaded = true;
      if (!result.items.length) {
        const empty = document.createElement("p");
        empty.className = "fc-list-empty"; empty.textContent = "Закрытых чеков пока нет.";
        receiptsList.append(empty);
      }
      result.items.forEach((receipt) => {
        const row = document.createElement("div"); row.className = "fc-data-row fc-shopping-receipt-row";
        const copy = document.createElement("span"); copy.className = "fc-shopping-copy";
        const title = document.createElement("strong"); title.textContent = receipt.store_name || "Покупка без магазина";
        const meta = document.createElement("small");
        meta.textContent = new Date(receipt.purchased_at).toLocaleDateString("ru-RU") + " · " + receipt.item_count + " позиций";
        const total = document.createElement("strong"); total.className = "fc-shopping-receipt-amount";
        total.textContent = Number(receipt.total).toLocaleString("ru-RU", { minimumFractionDigits: 2, maximumFractionDigits: 2 }) + " ₽";
        const open = document.createElement("button"); open.type = "button"; open.className = "fc-small-button"; open.textContent = "Открыть чек";
        open.addEventListener("click", async () => {
          open.disabled = true;
          try {
            const detail = await apiRequest("/api/v2/shopping/items/receipts/" + receipt.id);
            document.getElementById("shopping-receipt-title").textContent = "Чек №" + detail.id;
            document.getElementById("shopping-receipt-meta").textContent = (detail.store_name || "Без магазина") + " · " + new Date(detail.purchased_at).toLocaleString("ru-RU");
            const items = document.getElementById("shopping-receipt-items"); items.replaceChildren();
            detail.items.forEach((entry) => {
              const line = document.createElement("p"); line.className = "fc-data-row";
              line.textContent = entry.title + (entry.quantity ? " · " + entry.quantity : ""); items.append(line);
            });
            document.getElementById("shopping-receipt-total").textContent = "Итого: " + Number(detail.total).toLocaleString("ru-RU", { minimumFractionDigits: 2, maximumFractionDigits: 2 }) + " ₽";
            document.getElementById("shopping-receipt-repeat").dataset.receiptId = String(detail.id);
            document.getElementById("shopping-receipt-dialog").showModal();
          } catch (error) { document.getElementById("dashboard-note").textContent = error.message; }
          finally { open.disabled = false; }
        });
        copy.append(title, meta); row.append(copy, total, open); receiptsList.append(row);
      });
      if (receiptsClear) receiptsClear.hidden = result.items.length === 0;
      if (result.total > result.items.length) {
        const more = document.createElement("p"); more.className = "fc-list-empty";
        more.textContent = "Показаны последние " + result.items.length + " из " + result.total + " чеков.";
        receiptsList.append(more);
      }
    } catch (error) {
      receiptsLoaded = false; receiptsList.replaceChildren();
      const failed = document.createElement("p"); failed.className = "fc-list-empty";
      failed.textContent = error.message; receiptsList.append(failed);
    }
  }
  document.querySelector('[data-shopping-tab="archive"]')?.addEventListener("click", () => loadShoppingReceipts());
  document.getElementById("shopping-receipt-repeat")?.addEventListener("click", async (event) => {
    const button = event.currentTarget; const receiptId = button.dataset.receiptId;
    if (!receiptId) return; button.disabled = true;
    try {
      const result = await apiRequest("/api/v2/shopping/items/receipts/" + receiptId + "/repeat", { method: "POST" });
      document.getElementById("shopping-receipt-dialog").close(); await showDashboard();
      document.getElementById("dashboard-note").textContent = "В список добавлено товаров из чека: " + result.created_count + ".";
    } catch (error) { document.getElementById("dashboard-note").textContent = error.message; }
    finally { button.disabled = false; }
  });
  receiptsClear?.addEventListener("click", async () => {
    if (!window.confirm("Очистить историю чеков? Список покупок и финансовые операции останутся без изменений.")) return;
    receiptsClear.disabled = true;
    try {
      const result = await apiRequest("/api/v2/shopping/items/receipts", { method: "DELETE" });
      receiptsLoaded = false; await loadShoppingReceipts(true);
      document.getElementById("dashboard-note").textContent = "История чеков очищена. Удалено: " + result.deleted_count + ".";
    } catch (error) { document.getElementById("dashboard-note").textContent = error.message; }
    finally { receiptsClear.disabled = false; }
  });

  let shoppingFundItems = [];
  let shoppingFundDays = 1;
  const moneyText = (value) => Number(value || 0).toLocaleString("ru-RU", { maximumFractionDigits: 0 }) + " ₽";
  async function loadShoppingFunds() {
    try {
      const result = await apiRequest("/api/v2/finance/accounts/shopping-funds");
      shoppingFundItems = result.items || [];
      shoppingFundDays = Math.max(1, Number(result.days_until_salary || 1));
      const ids = { "Продукты": "products", "Дом и быт": "home" };
      shoppingFundItems.forEach((fund) => {
        const key = ids[fund.name]; if (!key) return;
        const card = document.querySelector('.fc-shopping-fund[data-fund-name="' + fund.name + '"]');
        const balance = document.getElementById("shopping-fund-" + key + "-balance");
        const limit = document.getElementById("shopping-fund-" + key + "-limit");
        if (balance) balance.textContent = Number(fund.balance).toLocaleString("ru-RU", { minimumFractionDigits: 0, maximumFractionDigits: 2 }) + " ₽";
        if (limit) limit.textContent = "Лимит: ~" + moneyText(fund.daily_limit) + "/день · осталось " + shoppingFundDays + " дн.";
        card?.classList.toggle("is-empty", fund.status !== "ok");
      });
      const select = document.getElementById("shopping-checkout-fund");
      if (select) {
        const selected = select.value;
        select.replaceChildren(new Option("Общий бюджет", ""));
        shoppingFundItems.forEach((fund) => select.add(new Option(fund.name, String(fund.id))));
        select.value = selected && shoppingFundItems.some((fund) => String(fund.id) === selected)
          ? selected : String(shoppingFundItems.find((fund) => fund.name === "Продукты")?.id || "");
      }
    } catch (error) {
      document.querySelectorAll(".fc-shopping-fund-limit").forEach((node) => { node.textContent = error.message; });
    }
  }
  document.querySelectorAll("[data-fund-topup]").forEach((button) => {
    button.addEventListener("click", async () => {
      await loadShoppingFunds();
      const fund = shoppingFundItems.find((item) => item.name === button.dataset.fundTopup);
      if (!fund) { document.getElementById("dashboard-note").textContent = "Не удалось загрузить фонд."; return; }
      const form = document.getElementById("shopping-fund-topup-form");
      form.reset(); form.elements.account_id.value = String(fund.id);
      document.getElementById("shopping-fund-topup-title").textContent = "Пополнить · " + fund.name;
      const error = document.getElementById("shopping-fund-topup-error"); error.hidden = true;
      document.getElementById("shopping-fund-topup-dialog").showModal();
    });
  });
  document.getElementById("shopping-fund-topup-form")?.addEventListener("submit", async (event) => {
    event.preventDefault();
    const form = event.currentTarget, values = new FormData(form);
    const accountId = Number(values.get("account_id")), amount = Number(values.get("amount"));
    const button = form.querySelector('button[type="submit"]'), error = document.getElementById("shopping-fund-topup-error");
    if (!accountId || !Number.isFinite(amount) || amount <= 0) { error.textContent = "Укажите сумму больше нуля."; error.hidden = false; return; }
    button.disabled = true; error.hidden = true;
    try {
      await apiRequest("/api/v2/finance/accounts/shopping-funds/" + accountId + "/topup", {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ action: "add", amount: Number(amount.toFixed(2)), comment: "Пополнение фонда из общего бюджета" })
      });
      document.getElementById("shopping-fund-topup-dialog").close();
      await loadShoppingFunds();
    } catch (failure) { error.textContent = failure.message; error.hidden = false; }
    finally { button.disabled = false; }
  });
  loadShoppingFunds();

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
  const frequentProducts = document.getElementById("shopping-frequent-products");
  let productSuggestionSequence = 0;
  const parseShoppingQuantity = (rawTitle) => {
    const raw = String(rawTitle || "").trim().replace(/\s+/g, " ");
    const match = raw.match(/^(.*?)\s+(\d+(?:[.,]\d+)?)\s*(шт\.?|штук(?:а|и)?|кг|г|гр|грамм(?:а|ов)?|л|литр(?:а|ов)?|мл|уп\.?|упаковк(?:а|и)?)$/i);
    if (!match || !match[1].trim()) return { title: raw, quantity: "" };
    return { title: match[1].trim(), quantity: match[2].replace(",", ".") + " " + match[3].replace(/\.$/, "") };
  };
  const clearProductEntry = () => {
    if (productInput) productInput.value = "";
    if (productSuggestions) { productSuggestions.hidden = true; productSuggestions.replaceChildren(); }
    if (frequentProducts) { frequentProducts.hidden = true; frequentProducts.replaceChildren(); }
    productInput?.focus({ preventScroll: true });
  };
  const addShoppingProduct = async (title, quantity = "") => {
    const parsed = quantity ? { title: String(title || "").trim(), quantity } : parseShoppingQuantity(title);
    const storeName = quickStorePicker?.value === "__manage_stores__" ? "" : (quickStorePicker?.value || "");
    return apiRequest("/api/v2/shopping/items", {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ title: parsed.title, quantity: parsed.quantity, store_name: storeName })
    });
  };
  const renderFrequentShoppingProducts = () => {
    if (!frequentProducts || !latestDashboardSnapshot) return;
    const counts = new Map();
    (latestDashboardSnapshot.shopping?.items || []).forEach((item) => {
      const name = String(item.title || "").trim(); if (!name || item.is_purchased) return;
      const key = name.toLocaleLowerCase("ru-RU"), entry = counts.get(key) || { name, count: 0 };
      entry.count += 1; counts.set(key, entry);
    });
    const ranked = [...counts.values()].sort((a,b) => b.count-a.count).map(item => item.name);
    const catalog = ["Молоко","Хлеб","Яйца","Сметана","Сыр","Яблоки","Бананы","Картофель","Сахар","Курица"];
    const names = [...ranked,...catalog].filter((name,index,all) => all.findIndex(other => other.toLocaleLowerCase("ru-RU") === name.toLocaleLowerCase("ru-RU")) === index).slice(0,6);
    frequentProducts.replaceChildren();
    names.forEach((name) => {
      const chip = document.createElement("button"); chip.type = "button"; chip.textContent = name;
      chip.addEventListener("pointerdown", event => { if (event.pointerType === "mouse") event.preventDefault(); });
      chip.addEventListener("click", async () => {
        const selectedStore = quickStorePicker?.value || ""; chip.disabled = true;
        try { await addShoppingProduct(name); clearProductEntry(); await showDashboard(); if (quickStorePicker) quickStorePicker.value = selectedStore; productInput?.focus({preventScroll:true}); }
        catch (error) { document.getElementById("dashboard-note").textContent = error.message; }
        finally { chip.disabled = false; }
      });
      frequentProducts.append(chip);
    });
    frequentProducts.hidden = !names.length;
  };
  productInput?.addEventListener("focus", () => { if (!productInput.value.trim()) renderFrequentShoppingProducts(); });
  productInput?.addEventListener("input", async () => {
    const query = productInput.value.trim();
    const sequence = ++productSuggestionSequence;
    if (!query) { productSuggestions.hidden = true; productSuggestions.replaceChildren(); renderFrequentShoppingProducts(); return; }
    if (frequentProducts) frequentProducts.hidden = true;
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
            const selectedStore = quickStorePicker?.value || "";
            await addShoppingProduct(name);
            clearProductEntry();
            await showDashboard();
            if (quickStorePicker) quickStorePicker.value = selectedStore;
            productInput?.focus({ preventScroll: true });
          } catch (error) {
            document.getElementById("dashboard-note").textContent = "Не удалось добавить «" + name + "»: " + error.message;
          } finally { submit.disabled = false; }
        });
        productSuggestions.append(option);
      });
      productSuggestions.hidden = !(result.items || []).length;
      if (frequentProducts) frequentProducts.hidden = true;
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
    const splitAtConjunctions = (value) => value.split(/\s+и\s+/i).map((part) => part.trim()).filter(Boolean);
    const clean = (value) => value.trim().replace(/^\s*(?:и|а)\s+/i, "").replace(/\s+/g, " ");
    const adjectiveEndings = /(?:ая|яя|ое|ее|ый|ий|ой|ые|ие|ого|его|ому|ему|ую|юю)$/i;
    const units = new Set(["г", "гр", "грамм", "грамма", "граммов", "кг", "килограмм", "килограмма", "л", "литр", "литра", "литров", "мл", "миллилитр", "шт", "штук", "уп", "упаковка"]);
    const connectors = new Set(["без", "с", "со", "для", "из", "от", "до", "на", "в", "во", "к", "по", "под", "над", "при"]);
    const splitWordsSmartly = (part) => {
      const words = clean(part).split(/\s+/).filter(Boolean);
      const products = [];
      for (let index = 0; index < words.length;) {
        let item = words[index++];
        const lower = item.toLocaleLowerCase("ru-RU");
        if (/^\d+(?:[.,]\d+)?$/.test(item) && index < words.length && units.has(words[index].toLocaleLowerCase("ru-RU"))) {
          item += " " + words[index++];
          if (products.length) products[products.length - 1] += " " + item;
          else products.push(item);
          continue;
        } else if (adjectiveEndings.test(lower) && index < words.length) {
          item += " " + words[index++];
        } else if (connectors.has(lower) && index < words.length) {
          item += " " + words[index++];
        }
        products.push(clean(item));
      }
      return products.filter((item) => item.length > 1);
    };
    const explicitParts = normalized.split(/[,;\n]+/).flatMap(splitAtConjunctions).map(clean).filter(Boolean);
    return explicitParts.flatMap((part) => splitWordsSmartly(part));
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
    const selectedStore = quickStorePicker?.value || "";
    const submit = form.querySelector('button[type="submit"]');
    submit.disabled = true;
    try {
      await addShoppingProduct(title);
      clearProductEntry();
      await showDashboard();
      if (quickStorePicker) quickStorePicker.value = selectedStore;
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
        body: JSON.stringify({ title: values.get("title"), category: values.get("category") || "Завтраки",
          ingredients: values.get("ingredients"), instructions: [...form.querySelectorAll('textarea[name="recipe_step"]')].map((node) => node.value.trim()).filter(Boolean).join("\\n"), is_shared: values.get("is_shared") === "on" })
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
    const mealError = document.getElementById("meal-slot-error");
    if (mealError) { mealError.hidden = true; mealError.textContent = ""; }
    hiddenForm.elements.day_index.value = document.getElementById("meal-slot-day").value;
    hiddenForm.elements.meal_type.value = document.getElementById("meal-slot-type").value;
    const submit = event.currentTarget.querySelector('button[type="submit"]');
    submit.disabled = true;
    try {
      await apiRequest("/api/v2/meals/week/" + hiddenForm.elements.day_index.value + "/" + hiddenForm.elements.meal_type.value, {
        method: "PUT", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          recipe_id: recipeId ? Number(recipeId) : null, custom_title: customTitle,
          is_shared: document.getElementById("meal-slot-is-shared").checked
        })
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
      if (mealError) { mealError.textContent = "Не удалось сохранить меню: " + error.message; mealError.hidden = false; }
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
    } catch (error) {
      const mealError = document.getElementById("meal-slot-error");
      if (mealError) { mealError.textContent = "Не удалось удалить блюдо из меню: " + error.message; mealError.hidden = false; }
    } finally { button.disabled = false; }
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
    const form = document.getElementById("weekly-ingredients-form");
    form.elements.store_name.value = quickShoppingForm?.elements.store_name.value || "";
    const error = document.getElementById("weekly-ingredients-error"); if (error) { error.hidden = true; error.textContent = ""; }
    const toggle = document.getElementById("weekly-ingredients-toggle-all"); if (toggle) toggle.textContent = "Снять все отметки";
    document.getElementById("weekly-ingredients-dialog").showModal();
  });
  document.getElementById("weekly-ingredients-toggle-all")?.addEventListener("click", () => {
    const boxes = [...document.querySelectorAll('#weekly-ingredients-options input[name="ingredient"]')];
    const shouldCheck = boxes.some((box) => !box.checked);
    boxes.forEach((box) => { box.checked = shouldCheck; });
    document.getElementById("weekly-ingredients-toggle-all").textContent = shouldCheck ? "Снять все отметки" : "Выбрать все";
  });
  document.getElementById("weekly-ingredients-form")?.addEventListener("submit", async (event) => {
    event.preventDefault(); const form = event.currentTarget;
    const selected = [...form.querySelectorAll('input[name="ingredient"]:checked')].map((node) => node.value);
    const error = document.getElementById("weekly-ingredients-error");
    if (!selected.length) { if (error) { error.textContent = "Отметьте хотя бы один ингредиент."; error.hidden = false; } return; }
    if (error) { error.hidden = true; error.textContent = ""; }
    const submit = form.querySelector('button[type="submit"]'); submit.disabled = true;
    try {
      const result = await apiRequest("/api/v2/meals/week/add-to-shopping", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ store_name: form.elements.store_name.value || "", selected_ingredients: selected }) });
      document.getElementById("weekly-ingredients-dialog").close(); await showDashboard();
      document.getElementById("dashboard-note").textContent = "Из меню добавлено: " + result.created_count + ". Уже есть в списке: " + result.skipped_count + ".";
    } catch (failure) { if (error) { error.textContent = failure.message; error.hidden = false; } }
    finally { submit.disabled = false; }
  });

  document.getElementById("dated-menu-apply-form")?.addEventListener("submit", async (event) => {
    event.preventDefault();
    const form = event.currentTarget;
    const values = new FormData(form);
    const button = form.querySelector('button[type="submit"]');
    const note = document.getElementById("dated-menu-apply-note");
    button.disabled = true;
    note.textContent = "";
    try {
      const result = await apiRequest("/api/v2/meals/week/copy-to-dated", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          from_date: values.get("from_date"),
          days: Number(values.get("days")),
          replace_existing: values.get("replace_existing") === "on"
        })
      });
      note.textContent = "Создано: " + (result.created_count ?? 0)
        + ". Пропущено: " + (result.skipped_count ?? 0) + ".";
      await showDashboard();
    } catch (error) {
      note.textContent = error.message;
    } finally {
      button.disabled = false;
    }
  });

  const datedShoppingForm = document.getElementById("dated-menu-shopping-form");
  const datedShoppingOptions = document.getElementById("dated-menu-shopping-options");
  const loadDatedShoppingIngredients = async () => {
    if (!datedShoppingForm || !datedShoppingOptions) return;
    const fromDate = datedShoppingForm.elements.from_date.value;
    const toDate = datedShoppingForm.elements.to_date.value;
    datedShoppingOptions.replaceChildren();
    if (!fromDate || !toDate || toDate < fromDate) return;
    const status = document.getElementById("dated-menu-shopping-note");
    try {
      const query = new URLSearchParams({ from_date: fromDate, to_date: toDate });
      const result = await apiRequest("/api/v2/meals/dated/ingredients?" + query.toString());
      (result.items || []).forEach((ingredient) => {
        const label = document.createElement("label");
        label.className = "fc-check-line";
        const checkbox = document.createElement("input");
        checkbox.type = "checkbox";
        checkbox.name = "ingredient";
        checkbox.value = ingredient;
        checkbox.checked = true;
        label.append(checkbox, document.createTextNode(" " + ingredient));
        datedShoppingOptions.append(label);
      });
      if (status) status.textContent = result.items?.length
        ? "Выберите, что нужно купить."
        : "В выбранном периоде пока нет рецептов с ингредиентами.";
    } catch (error) {
      if (status) status.textContent = error.message;
    }
  };
  ["from_date", "to_date"].forEach((name) => {
    datedShoppingForm?.elements[name]?.addEventListener("change", loadDatedShoppingIngredients);
  });
  document.getElementById("dated-menu-shopping-toggle-all")?.addEventListener("click", () => {
    const boxes = [...(datedShoppingOptions?.querySelectorAll('input[name="ingredient"]') || [])];
    const shouldCheck = boxes.some((box) => !box.checked);
    boxes.forEach((box) => { box.checked = shouldCheck; });
    const toggle = document.getElementById("dated-menu-shopping-toggle-all");
    if (toggle) toggle.textContent = shouldCheck ? "Снять все отметки" : "Выбрать все";
  });
  datedShoppingForm?.addEventListener("submit", async (event) => {
    event.preventDefault();
    const form = event.currentTarget;
    const values = new FormData(form);
    const selected = [...form.querySelectorAll('input[name="ingredient"]:checked')].map((node) => node.value);
    const button = form.querySelector('button[type="submit"]');
    const note = document.getElementById("dated-menu-shopping-note");
    if (!selected.length) {
      if (note) note.textContent = "Отметьте хотя бы один ингредиент.";
      return;
    }
    button.disabled = true;
    try {
      const result = await apiRequest("/api/v2/meals/dated/add-to-shopping", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          from_date: values.get("from_date"),
          to_date: values.get("to_date"),
          store_name: values.get("store_name") || "",
          selected_ingredients: selected
        })
      });
      if (note) note.textContent = "В список добавлено: " + result.created_count
        + ". Уже было в списке: " + result.skipped_count + ".";
      await showDashboard();
    } catch (error) {
      if (note) note.textContent = error.message;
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
      clearDashboardNote();
      setView(false, true);
      loginMessage.textContent = "Вы вышли из аккаунта.";
    } catch (_) {
      loginMessage.textContent = "Не удалось завершить сеанс. Повторите попытку.";
    } finally {
      logoutButton.disabled = false;
    }
  });
  const defaultRecipeCategories = ["Завтраки","Салаты","Супы","Горячее","Гарниры","Выпечка и десерты","Напитки","Заготовки","Праздничное меню"];
  let recipeCategories = [...defaultRecipeCategories];
  const ensureRecipeCategories = async () => {
    const previous = document.getElementById("recipe-category-select")?.value || "";
    try {
      const result = await apiRequest("/api/v2/recipes/categories");
      recipeCategories = Array.isArray(result.categories) ? result.categories : [...defaultRecipeCategories];
      // One-time import of custom categories saved by the previous browser-only version.
      try {
        const legacyRaw = localStorage.getItem("fc-v2-recipe-categories");
        if (legacyRaw !== null) {
          const legacy = JSON.parse(legacyRaw);
          if (Array.isArray(legacy)) {
            for (const rawName of legacy) {
              const name = String(rawName || "").trim();
              if (!name || recipeCategories.some((item) => item.toLocaleLowerCase("ru-RU") === name.toLocaleLowerCase("ru-RU"))) continue;
              const added = await apiRequest("/api/v2/recipes/categories", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ name }) });
              if (added?.name) recipeCategories.push(added.name);
            }
          }
          localStorage.removeItem("fc-v2-recipe-categories");
        }
      } catch (migrationError) {
        document.getElementById("dashboard-note").textContent = "Не удалось перенести старые категории на сервер. Повторите позже: " + migrationError.message;
      }
    } catch (error) {
      document.getElementById("dashboard-note").textContent = "Не удалось загрузить категории рецептов: " + error.message;
    }
    const selects = [document.getElementById("recipe-category-select"), document.getElementById("recipe-category-filter")].filter(Boolean);
    selects.forEach((select) => {
      const selected = select.id === "recipe-category-select" ? previous : select.value;
      select.replaceChildren();
      if (select.id === "recipe-category-filter") {
        const all = document.createElement("option"); all.value = ""; all.textContent = "Все категории"; select.append(all);
      }
      recipeCategories.forEach((category) => { const option = document.createElement("option"); option.value = category; option.textContent = category; select.append(option); });
      if (recipeCategories.includes(selected)) select.value = selected;
    });
  };
  const renderRecipeCategoriesList = () => {
    const list = document.getElementById("recipe-categories-list"); if (!list) return; list.replaceChildren();
    recipeCategories.forEach((category) => {
      const row = document.createElement("div"); row.className = "fc-data-row";
      const label = document.createElement("strong"); label.textContent = category;
      row.append(label);
      {
        const rename = document.createElement("button"); rename.type = "button"; rename.className = "fc-small-button"; rename.textContent = "Переименовать";
        rename.addEventListener("click", async () => {
          const next = window.prompt("Новое название категории", category);
          if (!next || !next.trim() || next.trim() === category) return;
          rename.disabled = true;
          try {
            await apiRequest("/api/v2/recipes/categories/" + encodeURIComponent(category), { method: "PATCH", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ name: next.trim() }) });
            await ensureRecipeCategories(); renderRecipeCategoriesList(); await showDashboard();
          } catch (error) { document.getElementById("dashboard-note").textContent = error.message; rename.disabled = false; }
        });
        const remove = document.createElement("button"); remove.type = "button"; remove.className = "fc-text-button"; remove.textContent = "Удалить";
        remove.addEventListener("click", async () => {
          if (!window.confirm("Удалить категорию «" + category + "»? Рецепты сохранятся и будут перенесены в другую доступную категорию.")) return;
          remove.disabled = true;
          try {
            await apiRequest("/api/v2/recipes/categories/" + encodeURIComponent(category), { method: "DELETE" });
            await ensureRecipeCategories(); renderRecipeCategoriesList();
          } catch (error) { document.getElementById("dashboard-note").textContent = error.message; remove.disabled = false; }
        });
        row.append(rename, remove);
      }
      list.append(row);
    });
  };
  ensureRecipeCategories();
  document.getElementById("recipe-categories-manage")?.addEventListener("click", async () => { await ensureRecipeCategories(); renderRecipeCategoriesList(); document.getElementById("recipe-categories-dialog").showModal(); });
  document.getElementById("recipe-category-add-form")?.addEventListener("submit", async (event) => {
    event.preventDefault(); const form = event.currentTarget; const value = form.elements.category.value.trim(); if (!value) return;
    const submit = form.querySelector('button[type="submit"]'); if (submit) submit.disabled = true;
    try {
      await apiRequest("/api/v2/recipes/categories", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ name: value }) });
      form.reset(); await ensureRecipeCategories(); renderRecipeCategoriesList();
    } catch (error) { document.getElementById("dashboard-note").textContent = error.message; }
    finally { if (submit) submit.disabled = false; }
  });
  const recipeStepsEditor = document.getElementById("recipe-steps-editor");
  const refreshRecipeStepLabels = () => { [...recipeStepsEditor.querySelectorAll("label")].forEach((label,index) => { const textarea=label.querySelector("textarea"); const remove=label.querySelector("button"); label.firstChild.textContent="Шаг "+(index+1); remove.hidden=index===0; textarea.setAttribute("aria-label","Шаг "+(index+1)); }); };
  const addRecipeStep = (value="") => { const label=document.createElement("label"); label.append(document.createTextNode("Шаг "));
    const textarea=document.createElement("textarea"); textarea.name="recipe_step"; textarea.rows=2; textarea.maxLength=4000; textarea.placeholder="Опишите шаг приготовления"; textarea.value=value;
    const remove=document.createElement("button"); remove.type="button"; remove.className="fc-text-button fc-recipe-step-remove"; remove.textContent="✕"; remove.setAttribute("aria-label","Удалить шаг");
    remove.addEventListener("click",()=>{label.remove(); if(!recipeStepsEditor.querySelector("textarea")) addRecipeStep(); refreshRecipeStepLabels();});
    label.append(textarea,remove); recipeStepsEditor.append(label); refreshRecipeStepLabels(); };
  const setRecipeStepValues = (raw) => { recipeStepsEditor.replaceChildren(); const steps=String(raw||"").replace(/\\n/g,"\n").split(/\r?\n/).map(x=>x.trim()).filter(Boolean); (steps.length?steps:[""]).forEach(addRecipeStep); };
  document.getElementById("recipe-step-add")?.addEventListener("click",()=>addRecipeStep());
    document.getElementById("recipe-create-open")?.addEventListener("click", async () => {
    const form = document.getElementById("quick-recipe-form");
    const dialog = document.getElementById("recipe-editor-dialog");
    try {
      if (!form || !dialog) throw new Error("Форма создания рецепта не найдена. Обновите страницу.");
      form.reset();
      await ensureRecipeCategories(); setRecipeStepValues("");
      form.dataset.recipeId = "";
      const recipeError = document.getElementById("recipe-form-error");
      if (recipeError) { recipeError.hidden = true; recipeError.textContent = ""; }
      const hasSharedWorkspace = Boolean(latestDashboardSnapshot?.family?.id || latestDashboardSnapshot?.family?.name)
        || Number(latestDashboardSnapshot?.workspace_member_count || 1) > 1;
      form.elements.is_shared.disabled = false;
      form.elements.is_shared.checked = hasSharedWorkspace;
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
  document.getElementById("recipe-detail-shopping")?.addEventListener("click", async (event) => {
    const button = event.currentTarget;
    const recipeId = button.dataset.recipeId;
    if (!recipeId) return;
    button.disabled = true;
    try {
      const result = await apiRequest("/api/v2/recipes/" + recipeId + "/add-to-shopping", {
        method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({})
      });
      document.getElementById("recipe-detail-dialog").close();
      await showDashboard();
      document.getElementById("dashboard-note").textContent =
        "Добавлено в покупки: " + result.created_count + (result.skipped_count ? ", уже есть: " + result.skipped_count : "") + ".";
    } catch (error) {
      const note = document.getElementById("recipe-detail-category");
      if (note) note.textContent = error.message;
    } finally { button.disabled = false; }
  });
  document.getElementById("recipe-detail-delete")?.addEventListener("click", async (event) => {
    const button = event.currentTarget;
    const recipeId = button.dataset.recipeId;
    const recipe = (latestDashboardSnapshot?.meals?.recipes || []).find((item) => String(item.id) === recipeId);
    if (!recipe || recipe.owner_id !== latestDashboardSnapshot?.current_user_id) return;
    if (!window.confirm("Удалить рецепт «" + recipe.title + "»?")) return;
    button.disabled = true;
    try {
      await apiRequest("/api/v2/recipes/" + recipeId, { method: "DELETE" });
      document.getElementById("recipe-detail-dialog").close();
      await showDashboard();
    } catch (error) {
      document.getElementById("recipe-detail-category").textContent = error.message;
    } finally { button.disabled = false; }
  });
  document.getElementById("recipe-detail-edit")?.addEventListener("click", async () => {
    const recipeId = document.getElementById("recipe-detail-edit").dataset.recipeId;
    const recipe = (latestDashboardSnapshot?.meals?.recipes || []).find((item) => String(item.id) === recipeId);
    if (!recipe || recipe.owner_id !== latestDashboardSnapshot?.current_user_id) return;
    const form = document.getElementById("quick-recipe-form"); form.dataset.recipeId = String(recipe.id);
    const recipeError = document.getElementById("recipe-form-error");
    if (recipeError) { recipeError.hidden = true; recipeError.textContent = ""; }
    form.elements.title.value = recipe.title || ""; await ensureRecipeCategories(); form.elements.category.value = recipe.category || "Завтраки";
    form.elements.ingredients.value = recipe.ingredients || ""; setRecipeStepValues(recipe.instructions || "");
    form.elements.is_shared.checked = Boolean(recipe.is_shared);
    form.elements.is_shared.disabled = false;
    document.getElementById("recipe-editor-title").textContent = "Редактировать рецепт";
    form.querySelector('button[type="submit"]').textContent = "Сохранить изменения";
    document.getElementById("recipe-detail-dialog").close(); document.getElementById("recipe-editor-dialog").showModal();
  });
  document.getElementById("recipe-detail-menu")?.addEventListener("click", () => {
    document.getElementById("recipe-detail-dialog").close();
    document.getElementById("recipe-menu-choice-dialog").showModal();
  });
  document.getElementById("recipe-menu-weekly-choice")?.addEventListener("click", () => {
    const recipeId = document.getElementById("recipe-detail-menu").dataset.recipeId;
    const hiddenForm = document.getElementById("quick-meal-form");
    hiddenForm.elements.day_index.value = String(selectedWeekDay);
    document.getElementById("meal-slot-day").value = String(selectedWeekDay);
    hiddenForm.elements.meal_type.value = "breakfast";
    document.getElementById("meal-slot-recipe").value = recipeId;
    document.getElementById("meal-slot-custom-title").value = "";
    document.getElementById("meal-slot-type").value = "breakfast";
    document.getElementById("meal-slot-title").textContent = "Добавить рецепт · " + ["Понедельник","Вторник","Среда","Четверг","Пятница","Суббота","Воскресенье"][selectedWeekDay];
    const mealError = document.getElementById("meal-slot-error");
    if (mealError) { mealError.hidden = true; mealError.textContent = ""; }
    document.getElementById("recipe-menu-choice-dialog").close();
    setShoppingTab("menu"); document.getElementById("meal-slot-dialog").showModal();
  });
  document.getElementById("recipe-menu-date-choice")?.addEventListener("click", () => {
    const input = document.getElementById("recipe-plan-date");
    const now = new Date(); const today = new Date(now.getFullYear(), now.getMonth(), now.getDate());
    const limit = new Date(today); limit.setFullYear(limit.getFullYear() + 1);
    const iso = (date) => date.getFullYear() + "-" + String(date.getMonth()+1).padStart(2,"0") + "-" + String(date.getDate()).padStart(2,"0");
    input.min = iso(today); input.max = iso(limit); input.value = iso(today);
    document.getElementById("recipe-menu-choice-dialog").close(); document.getElementById("recipe-menu-date-dialog").showModal();
  });
  document.getElementById("recipe-menu-date-form")?.addEventListener("submit", async (event) => {
    event.preventDefault(); const form = event.currentTarget; const values = new FormData(form);
    const recipeId = document.getElementById("recipe-detail-menu").dataset.recipeId;
    const button = form.querySelector('button[type="submit"]'); const note = document.getElementById("recipe-menu-date-error");
    button.disabled = true; note.hidden = true;
    try {
      await apiRequest("/api/v2/meals/dated/" + values.get("plan_date") + "/" + values.get("meal_type"), {
        method: "PUT", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          recipe_id: Number(recipeId), custom_title: "",
          is_shared: Boolean((latestDashboardSnapshot?.meals?.recipes || []).find((item) => String(item.id) === String(recipeId))?.is_shared)
        })
      });
      document.getElementById("recipe-menu-date-dialog").close(); setShoppingTab("menu"); await showDashboard();
      document.getElementById("dashboard-note").textContent = "Рецепт добавлен в меню на " + values.get("plan_date") + ".";
    } catch (error) { note.textContent = error.message; note.hidden = false; }
    finally { button.disabled = false; }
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
    const addToBudget = Boolean(latestDashboardSnapshot?.family?.id || latestDashboardSnapshot?.family?.name);
    const submit = form.querySelector('button[type="submit"]');
    if (!amount || !Number.isFinite(Number(amount)) || Number(amount) <= 0) {
      document.getElementById("dashboard-note").textContent = "Укажите сумму чека больше нуля."; form.elements.receipt_total.focus(); return;
    }
    submit.disabled = true;
    try {
      const receipt = await apiRequest("/api/v2/shopping/items/checkout", { method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ store_name: store, receipt_total: Number(Number(amount).toFixed(2)), add_to_budget: addToBudget,
          fund_account_id: values.get("fund_account_id") ? Number(values.get("fund_account_id")) : null,
          item_ids: JSON.parse(values.get("item_ids") || "[]") }) });
      document.getElementById("shopping-checkout-dialog").close();
      (JSON.parse(values.get("item_ids") || "[]") || []).forEach((id) => selectedShoppingIds.delete(id));
      await showDashboard();
      await loadShoppingFunds();
      receiptsLoaded = false;
      if (document.getElementById("shopping-workspace")?.dataset.shoppingTab === "archive") await loadShoppingReceipts(true);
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