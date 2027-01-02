(() => {
  window.FCV2 = window.FCV2 || {};
  window.FCV2.createTodayDashboardState = function () {
    let latestDashboardSnapshot = null;
    let showAllDashboardTasks = false;
    let showAllDatedMeals = false;
    let shoppingSearch = "";
    let shoppingStoreFilter = "";
    let showAllShoppingItems = false;
    let shoppingSelectionMode = false;
    let selectedShoppingIds = new Set();
    let showAllShoppingStores = false;
    const expandedShoppingStores = new Set();
    let shoppingAccordionInitialized = false;
    try {
      const savedStores = JSON.parse(localStorage.getItem("fc-v2-shopping-expanded-stores") || "[]");
      if (Array.isArray(savedStores)) savedStores.forEach((name) => expandedShoppingStores.add(String(name)));
    } catch (_) {}
    return {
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
      set shoppingSelectionMode(value) { shoppingSelectionMode = Boolean(value); },
      get selectedShoppingIds() { return selectedShoppingIds; },
      set selectedShoppingIds(value) { selectedShoppingIds = value instanceof Set ? value : new Set(); },
      get showAllShoppingStores() { return showAllShoppingStores; },
      set showAllShoppingStores(value) { showAllShoppingStores = value; },
      get expandedShoppingStores() { return expandedShoppingStores; },
      set expandedShoppingStores(value) { expandedShoppingStores.clear(); if (value && Symbol.iterator in Object(value)) for (const item of value) expandedShoppingStores.add(item); },
      get shoppingAccordionInitialized() { return shoppingAccordionInitialized; },
      set shoppingAccordionInitialized(value) { shoppingAccordionInitialized = Boolean(value); }
    };
  };
})();
