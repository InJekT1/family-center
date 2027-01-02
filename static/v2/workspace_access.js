(() => {
  window.FCV2 = window.FCV2 || {};
  window.FCV2.initWorkspaceAccess = function ({ apiRequest, showDashboard, state }) {
  let workspaceOptionsLoaded = false;
  let workspaceListCache = null;
  const workspaceSwitch = document.getElementById("workspace-switch");
  const shoppingTabs = [...document.querySelectorAll("[data-shopping-tab]")].filter((node) => node.tagName === "BUTTON");
  const shoppingWorkspace = document.getElementById("shopping-workspace");
  const setShoppingTab = (tab) => window.FCV2?.setShoppingTab?.(tab);
  const loadWorkspaceOptions = async (force = false) => {
    if (!workspaceSwitch || (workspaceOptionsLoaded && !force)) return;
    const result = await apiRequest("/api/v2/workspaces");
    workspaceListCache = result;
    const options = [{ owner_id: null, label: "Личное пространство" }, ...(result.available || [])];
    const validOwners = new Set(options.filter((item) => item.workspace_ready !== false).map((item) => item.owner_id === null ? "" : String(item.owner_id)));
    if (state.selectedWorkspaceOwnerId && !validOwners.has(String(state.selectedWorkspaceOwnerId))) {
      state.selectedWorkspaceOwnerId = null;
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
    workspaceSwitch.value = state.selectedWorkspaceOwnerId ? String(state.selectedWorkspaceOwnerId) : "";
    workspaceSwitch.hidden = options.length < 2;
    const workspaceLabel = document.querySelector('label[for="workspace-switch"]');
    if (workspaceLabel) workspaceLabel.hidden = options.length < 2;
    workspaceOptionsLoaded = true;
  };

  const applyWorkspacePermissions = () => {
    const selected = state.selectedWorkspaceOwnerId
      ? (workspaceListCache?.available || []).find(item => Number(item.owner_id) === Number(state.selectedWorkspaceOwnerId))
      : null;
    const permissions = selected?.permissions || (state.selectedWorkspaceOwnerId ? {} : {
      can_shopping: true, can_recipes: true, can_finance: true, can_tasks: true,
      can_auto: true, can_home: true, can_health: true, can_chat: true
    });
    const allowed = (key) => Boolean(permissions[key]);
    const canManage = !state.selectedWorkspaceOwnerId && Boolean(workspaceListCache?.can_manage);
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
    setNodeAccess("family-status-card", !state.selectedWorkspaceOwnerId);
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
      family: !state.selectedWorkspaceOwnerId || allowed("can_tasks") || allowed("can_home") || allowed("can_auto") || allowed("can_chat"),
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
    if (!navAllowed[state.activeSection]) {
      state.activeSection = "today";
      try { window.localStorage.setItem("fc-v2-section", state.activeSection); } catch (_) {}
    }
  };

  workspaceSwitch?.addEventListener("change", async () => {
    const next = Number(workspaceSwitch.value);
    state.selectedWorkspaceOwnerId = Number.isInteger(next) && next > 0 ? next : null;
    try {
      if (state.selectedWorkspaceOwnerId) window.localStorage.setItem("fc-v2-workspace-owner", String(state.selectedWorkspaceOwnerId));
      else window.localStorage.removeItem("fc-v2-workspace-owner");
    } catch (_) {}
    // Apply cached ACL immediately so forbidden navigation and open panels
    // disappear in the same interaction, before the dashboard refresh awaits.
    applyWorkspacePermissions();
    try {
      await showDashboard();
      document.getElementById("dashboard-note").textContent = state.selectedWorkspaceOwnerId
        ? "Открыто пространство участника семьи." : "Открыто личное пространство.";
    } catch (error) {
      state.selectedWorkspaceOwnerId = null;
      workspaceSwitch.value = "";
      try { window.localStorage.removeItem("fc-v2-workspace-owner"); } catch (_) {}
      document.getElementById("dashboard-note").textContent = error.message;
      await showDashboard();
    }
  });

    return { workspaceSwitch, loadWorkspaceOptions, applyWorkspacePermissions, get workspaceOptionsLoaded() { return workspaceOptionsLoaded; }, set workspaceOptionsLoaded(value) { workspaceOptionsLoaded = Boolean(value); } };
  };
})();
