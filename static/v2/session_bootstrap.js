(() => {
  window.FCV2 = window.FCV2 || {};
  window.FCV2.initSessionBootstrap = function ({
    selectedWorkspaceOwnerId, getCsrf, setView, showDashboard,
    authLoading, authLoadingMessage, loginPanel, dashboard, loginMessage
  }) {
    return (async () => {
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
  };
})();
