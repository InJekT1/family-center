(() => {
  window.FCV2 = window.FCV2 || {};
  window.FCV2.initDashboardRenderer = function ({
    apiRequest, showDashboard, todayLocalDate, setSection, loadShoppingFunds,
    updateShoppingSelectionControls, state
  }) {
  const renderDashboard = (snapshot) => {
    state.latestDashboardSnapshot = snapshot;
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
    renderTasks(snapshot);
    renderShopping(snapshot);
    renderMeals(snapshot);
    window.FCV2Birthdays.render(snapshot, { apiRequest, showDashboard });

    window.FamilyCenterCalendar?.render({ snapshot, apiRequest, refreshDashboard: showDashboard });
    window.FCV2.updateFamilyHubSummaries(snapshot);
    window.FCV2.observeFamilyHubSummarySources();
    setSection(state.activeSection);
  };

    const renderMeals = window.FCV2.initMealRenderer({ apiRequest, showDashboard, state, renderDashboard });
    const renderShopping = window.FCV2.initShoppingRenderer({ apiRequest, showDashboard, state, loadShoppingFunds, updateShoppingSelectionControls, renderDashboard });
    const renderTasks = window.FCV2.initTaskRenderer({ apiRequest, showDashboard, state, todayLocalDate });
    return renderDashboard;
  };
})();
