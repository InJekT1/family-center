(() => {
  window.FCV2 = window.FCV2 || {};
  window.FCV2.initTodayFeatureBootstrap = function ({
    loginForm, loginMessage, loginButton, loginPassword, logoutButton,
    getCsrf, getCsrfToken, showDashboard, setView, apiRequest,
    getSnapshot, renderDashboard, selectedShoppingIds, shoppingState
  }) {
    window.FCV2?.initAuthForms?.({
        loginForm, loginMessage, loginButton, loginPassword, getCsrf,
        getCsrfToken, showDashboard, clearDashboardNote: window.FCV2?.clearDashboardNote || (() => {})
      });
      window.FCV2?.initFinanceForms?.({ apiRequest, showDashboard });
      window.FCV2?.initQuickTaskEntry?.({
        apiRequest,
        getSnapshot,
        renderDashboard
      });
      const shoppingManagement = window.FCV2?.initShoppingManagement?.({
        apiRequest,
        showDashboard,
        getSnapshot,
        renderDashboard,
        shoppingState
      });
      const loadShoppingReceipts = shoppingManagement?.loadShoppingReceipts || (() => {});
      const loadShoppingFunds = shoppingManagement?.loadShoppingFunds || (() => {});
      const renderShoppingStoreManager = shoppingManagement?.renderShoppingStoreManager || (() => {});
      const updateShoppingSelectionControls = shoppingManagement?.updateShoppingSelectionControls || (() => {});
      const quickShoppingForm = document.getElementById("quick-shopping-form");
      const shoppingEntry = window.FCV2?.initShoppingEntry?.({
        apiRequest,
        showDashboard,
        getSnapshot,
        renderShoppingStoreManager,
        quickShoppingForm
      });
    
      window.FCV2?.initMealPlanning?.({
        apiRequest,
        showDashboard,
        getSnapshot,
        setShoppingTab: (tab) => window.FCV2?.setShoppingTab?.(tab),
        quickShoppingForm
      });
      window.FCV2?.initCalendarEntryForms?.({ apiRequest, showDashboard });
      window.FCV2?.initAuthSessionActions?.({
        logoutButton,
        getCsrfToken,
        clearDashboardNote: window.FCV2?.clearDashboardNote || (() => {}),
        setView,
        loginMessage
      });
    
      window.FCV2?.initRecipeManagement?.({
        apiRequest,
        showDashboard,
        getSnapshot,
        setShoppingTab: (tab) => window.FCV2?.setShoppingTab?.(tab)
      });
      window.FCV2?.initShoppingDialogs?.({
        apiRequest,
        showDashboard,
        getSnapshot,
        selectedShoppingIds,
        loadShoppingFunds,
        loadShoppingReceipts,
        updateShoppingSelectionControls
      });
      return { loadShoppingFunds, updateShoppingSelectionControls };
  };
})();
