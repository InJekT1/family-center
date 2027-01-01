(() => {
  window.FCV2 = window.FCV2 || {};
  window.FCV2.initTodayLifecycle = function ({ refreshButton, refresh, showDashboard, dashboard, workspaceAccess, state }) {
    refreshButton?.addEventListener("click", () => {
        refresh().catch(error => { if (window.FCV2.dashboardNote) window.FCV2.dashboardNote.textContent = error.message; });
      });
    
      document.addEventListener("fc-workspace-access-changed", () => {
        workspaceAccess.workspaceOptionsLoaded = false;
        showDashboard().catch(error => {
          const note = document.getElementById("dashboard-note");
          if (note) note.textContent = error.message;
        });
      });
      document.addEventListener("visibilitychange", () => {
        if (document.visibilityState === "visible" && !dashboard.hidden && Date.now() - state.lastSuccessfulRefreshAt > 20000) {
          workspaceAccess.workspaceOptionsLoaded = false;
          refresh({ quiet: true, background: true }).catch(error => {
            if (window.FCV2.dashboardNote) window.FCV2.dashboardNote.textContent = error.message;
          });
        }
      });
  };
})();
