(() => {
  window.FCV2 = window.FCV2 || {};
  window.FCV2.initSessionView = function ({ clearDashboardNote, loginPanel, authLoading, dashboard, logoutButton, sectionTargets, setSection }) {
    const setView = (authenticated, clearAuthFlag = !authenticated, preserveSection = false) => {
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
      setSection(preserveSection || initialized ? savedSection : "today");
      try { window.sessionStorage.setItem("fc-v2-session-initialized", "1"); } catch (_) {}
    } else {
      try { window.sessionStorage.removeItem("fc-v2-session-initialized"); } catch (_) {}
    }
  };
    return { setView };
  };
})();
