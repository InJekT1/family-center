(() => {
  window.FCV2 = window.FCV2 || {};
  window.FCV2.initSessionBootstrap = function ({
    selectedWorkspaceOwnerId, getCsrf, setView, showDashboard, renderDashboard,
    authLoading, authLoadingMessage, loginPanel, dashboard, loginMessage
  }) {
    const cacheKey = "fc-v2-cached-snapshot";
    const offlineBanner = document.getElementById("offline-banner");
    const clearCache = () => { try { window.localStorage.removeItem(cacheKey); } catch (_) {} };
    const isUnauthorized = error => /HTTP 40[13]\b/.test(String(error?.message || ""));
    let cached = null;
    try {
      const parsed = JSON.parse(window.localStorage.getItem(cacheKey) || "null");
      if (parsed && parsed.snapshot && typeof parsed.snapshot === "object"
          && (parsed.selectedWorkspaceOwnerId ?? null) === (selectedWorkspaceOwnerId ?? null)) {
        cached = parsed;
      } else if (parsed) {
        clearCache();
      }
    } catch (_) { clearCache(); }

    if (cached) {
      // Paint the last authenticated snapshot synchronously before any network work.
      if (authLoading) authLoading.hidden = true;
      if (loginPanel) loginPanel.hidden = true;
      if (dashboard) dashboard.hidden = false;
      setView(true, false, true);
      renderDashboard(cached.snapshot);
      if (offlineBanner) offlineBanner.hidden = true;
    }

    (async () => {
      try {
        await getCsrf();
        const snapshot = await showDashboard({ quiet: Boolean(cached), background: Boolean(cached) });
        if (snapshot && offlineBanner) offlineBanner.hidden = true;
      } catch (error) {
        if (isUnauthorized(error)) {
          clearCache();
          if (offlineBanner) offlineBanner.hidden = true;
          setView(false);
          return;
        }
        if (cached) {
          if (offlineBanner) {
            offlineBanner.textContent = "Офлайн-режим: показаны сохранённые данные";
            offlineBanner.hidden = false;
          }
          return;
        }
        if (authLoading) {
          authLoading.hidden = false;
          if (authLoadingMessage) authLoadingMessage.textContent =
            "Не удалось подключиться. Повторите открытие приложения. " + (error.message || "");
        }
        if (loginMessage) loginMessage.textContent = error.message || "Не удалось подключиться.";
      }
    })();
  };
})();
