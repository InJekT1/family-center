(() => {
 "use strict";
 window.FCV2 = window.FCV2 || {};
 window.FCV2.initShoppingWorkspace = function({ getSnapshot, renderDashboard }) {
  const shoppingWorkspace = document.getElementById("shopping-workspace");
  const shoppingCard = document.getElementById("shopping-card");
  const mealsCard = document.getElementById("meals-card");
  const shoppingTabs = [...document.querySelectorAll("[data-shopping-tab]")].filter((node) => node.tagName === "BUTTON");
  const savedMealDay = Number(localStorage.getItem("fc-v2-meal-day"));
  window.FCV2.selectedWeekDay = Number.isInteger(savedMealDay) && savedMealDay >= 0 && savedMealDay <= 6
    ? savedMealDay : (new Date().getDay() + 6) % 7;
  const mealDayButtons = [...document.querySelectorAll("[data-meal-day]")];
  mealDayButtons.forEach((button) => button.addEventListener("click", async () => {
    window.FCV2.selectedWeekDay = Number(button.dataset.mealDay);
    localStorage.setItem("fc-v2-meal-day", String(window.FCV2.selectedWeekDay));
    mealDayButtons.forEach((node) => node.setAttribute("aria-pressed", String(node === button)));
    // Day selection is presentation state: reuse the already loaded snapshot.
    const snapshot = getSnapshot(); if (snapshot) renderDashboard(snapshot);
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
  window.FCV2.setShoppingTab = setShoppingTab;
  shoppingTabs.forEach((button) => button.addEventListener("click", () => setShoppingTab(button.dataset.shoppingTab)));
  let initialShoppingTab = "list";
  try {
    const candidate = window.localStorage.getItem("fc-v2-shopping-tab");
    if (["list", "menu", "archive"].includes(candidate)) initialShoppingTab = candidate;
  } catch (_) {}
  setShoppingTab(initialShoppingTab);
 };
})();
