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
  let dashboardController = null;
  const showDashboard = (...args) => dashboardController?.showDashboard(...args) || Promise.resolve();
  const refresh = (...args) => dashboardController?.refresh(...args) || Promise.resolve();


  let selectedWorkspaceOwnerId = null;
  try { const savedOwner = Number(window.localStorage.getItem("fc-v2-workspace-owner")); if (Number.isInteger(savedOwner) && savedOwner > 0) selectedWorkspaceOwnerId = savedOwner; } catch (_) {}
  const sectionTargets = new Set(["today", "family", "shopping", "finance", "development"]);

  const dashboardState = window.FCV2.createTodayDashboardState();
  const selectedShoppingIds = dashboardState.selectedShoppingIds;
  const getDashboardSnapshot = () => dashboardState.latestDashboardSnapshot;

  window.FCV2?.initFamilyHubSummaries?.({ getSnapshot: getDashboardSnapshot });
  window.FCV2?.initFamilyWorkspaces?.({ getSnapshot: getDashboardSnapshot, updateSummaries: (snapshot) => window.FCV2.updateFamilyHubSummaries(snapshot) });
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
  window.FCV2?.initShoppingWorkspace?.({ getSnapshot: getDashboardSnapshot, renderDashboard: (snapshot) => renderDashboard(snapshot) });
  const navigationState = {
    get activeSection() { return activeSection; },
    set activeSection(value) { activeSection = value; }
  };
  const setSection = window.FCV2?.initSectionNavigation?.({
    sectionTargets,
    state: navigationState
  }) || (() => {});
  const sessionView = window.FCV2?.initSessionView?.({
    clearDashboardNote: window.FCV2?.clearDashboardNote || (() => {}), loginPanel, authLoading, dashboard, logoutButton, sectionTargets, setSection
  }) || {};
  const setView = sessionView.setView || (() => {});

  const apiRuntime = window.FCV2?.initApiRuntime?.({ state: {
    get selectedWorkspaceOwnerId() { return selectedWorkspaceOwnerId; }
  } }) || {};
  const getCsrf = apiRuntime.getCsrf || (async () => {});
  const apiRequest = apiRuntime.apiRequest || (async () => { throw new Error("API runtime не загружен."); });
  const getCsrfToken = apiRuntime.getCsrfToken || (() => "");
  window.FCV2?.initThemeUI?.({ getCsrfToken, apiRequest });



  const todayLocalDate = () => {
    if (dashboardState.latestDashboardSnapshot?.date) return dashboardState.latestDashboardSnapshot.date;
    const d = new Date();
    return d.getFullYear()+"-"+String(d.getMonth()+1).padStart(2,"0")+"-"+String(d.getDate()).padStart(2,"0");
  };


  const dashboardControllerState = {
    get selectedWorkspaceOwnerId() { return selectedWorkspaceOwnerId; },
    set selectedWorkspaceOwnerId(value) { selectedWorkspaceOwnerId = value; },
    get selectedCalendarDate() { return calendarState.selectedDate; },
    set selectedCalendarDate(value) { calendarState.selectedDate = value; },
    get calendarViewMode() { return calendarState.viewMode; },
    set calendarViewMode(value) { calendarState.viewMode = value; },
    get settingsController() { return settingsController; },
    set settingsController(value) { settingsController = value; },
    get lastSuccessfulRefreshAt() { return lastSuccessfulRefreshAt; },
    set lastSuccessfulRefreshAt(value) { lastSuccessfulRefreshAt = value; }
  };
  let loadShoppingFunds = () => {};
  let updateShoppingSelectionControls = () => {};
  const renderDashboard = window.FCV2?.initDashboardRenderer?.({
    apiRequest,
    showDashboard: (...args) => showDashboard(...args),
    todayLocalDate,
    setSection,
    loadShoppingFunds: (...args) => loadShoppingFunds(...args),
    updateShoppingSelectionControls: (...args) => updateShoppingSelectionControls(...args),
    state: dashboardState
  }) || (() => {});

  const calendarState = window.FCV2TodayCalendar.createState();
  const localDateString = calendarState.localDateString;

  let settingsController = null;
  const workspaceState = {
    get selectedWorkspaceOwnerId() { return selectedWorkspaceOwnerId; },
    set selectedWorkspaceOwnerId(value) { selectedWorkspaceOwnerId = value; },
    get activeSection() { return activeSection; },
    set activeSection(value) { activeSection = value; }
  };
  const workspaceAccess = window.FCV2?.initWorkspaceAccess?.({
    apiRequest,
    showDashboard: (...args) => showDashboard(...args),
    state: workspaceState
  }) || {};
  const workspaceSwitch = workspaceAccess.workspaceSwitch;
  const loadWorkspaceOptions = workspaceAccess.loadWorkspaceOptions || (async () => {});
  const applyWorkspacePermissions = workspaceAccess.applyWorkspacePermissions || (() => {});

  const updateTodayGreetingAndWeather = (snapshot) => window.FCV2UpdateTodayGreetingAndWeather?.(snapshot);

  dashboardController = window.FCV2?.initDashboardController?.({
    apiRequest,
    loadWorkspaceOptions,
    applyWorkspacePermissions,
    updateTodayGreetingAndWeather,
    localDateString,
    renderDashboard,
    setSection,
    setView,
    dashboard,
    refreshButton,
    state: dashboardControllerState
  }) || { showDashboard: async () => {}, refresh: async () => {} };

  const budgetBalance = document.getElementById("today-fund-budget");
  if (budgetBalance) {
    const budgetTile = budgetBalance.closest(".fc-wallet-budget-tile");
    const updateBudgetTone = () => {
      const rawAmount = String(budgetBalance.textContent || "").replace(/−/g, "-").replace(/[^0-9,.-]/g, "").replace(",", ".");
      const amount = Number(rawAmount);
      if (budgetTile) budgetTile.classList.toggle("is-negative", Number.isFinite(amount) && amount < 0);
    };
    updateBudgetTone();
    new MutationObserver(updateBudgetTone).observe(budgetBalance, { childList: true, characterData: true, subtree: true });
  }

  ["today-priority-details","today-budget-details","today-todos-details","today-shopping-details"].forEach((id)=>{
    const details=document.getElementById(id);if(!details)return;
    try{const saved=window.localStorage.getItem("fc-v2-disclosure-"+id);if(saved==="open"||saved==="closed")details.open=saved==="open";}catch(_){}
    const update=()=>{try{window.localStorage.setItem("fc-v2-disclosure-"+id,details.open?"open":"closed");}catch(_){}const indicator=details.querySelector(":scope > summary .fc-card-collapse");if(indicator)indicator.textContent=details.open?"−":"+";};
    details.addEventListener("toggle",update);update();
  });

  window.FCV2?.initTodayWalletActions?.({
    apiRequest,
    getSnapshot: getDashboardSnapshot,
    getTodayDate: () => todayLocalDate(),
    refresh: () => showDashboard()
  });
  window.FCV2?.initQuickEntry?.({
    apiRequest,
    getSnapshot: getDashboardSnapshot,
    getTodayDate: () => todayLocalDate(),
    refresh: () => showDashboard(),
    getWorkspaceOwnerId: () => selectedWorkspaceOwnerId
  });
  window.FCV2?.initTodayLifecycle?.({
    refreshButton,
    refresh,
    showDashboard,
    dashboard,
    workspaceAccess,
    state: {
      get lastSuccessfulRefreshAt() { return lastSuccessfulRefreshAt; }
    }
  });

  window.FCV2TodayCalendar.init({
    state: calendarState,
    refresh: () => showDashboard().catch((error) => {
      document.getElementById("dashboard-note").textContent = error.message;
    })
  });

  settingsController = window.FamilyCenterSettings?.init({
    apiRequest, refreshDashboard: showDashboard, root: document.documentElement
  });

  window.FCV2?.initSessionBootstrap?.({
    selectedWorkspaceOwnerId,
    getCsrf,
    setView,
    showDashboard,
    renderDashboard,
    authLoading,
    authLoadingMessage,
    loginPanel,
    dashboard,
    loginMessage
  });

  const featureBootstrap = window.FCV2?.initTodayFeatureBootstrap?.({
    loginForm,
    loginMessage,
    loginButton,
    loginPassword,
    logoutButton,
    getCsrf,
    getCsrfToken,
    showDashboard,
    setView,
    apiRequest,
    getSnapshot: getDashboardSnapshot,
    renderDashboard,
    selectedShoppingIds,
    shoppingState: {
      selectedIds: selectedShoppingIds,
      get selectionMode() { return dashboardState.shoppingSelectionMode; },
      set selectionMode(value) { dashboardState.shoppingSelectionMode = value; }
    }
  }) || {};
  loadShoppingFunds = featureBootstrap.loadShoppingFunds || loadShoppingFunds;
  updateShoppingSelectionControls = featureBootstrap.updateShoppingSelectionControls || updateShoppingSelectionControls;
})();