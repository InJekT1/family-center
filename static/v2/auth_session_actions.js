(() => {
  window.FCV2 = window.FCV2 || {};
  window.FCV2.initAuthSessionActions = function ({ logoutButton, getCsrfToken, clearDashboardNote, setView, loginMessage }) {
    logoutButton?.addEventListener("click", async () => {
    logoutButton.disabled = true;
    try {
      await fetch("/api/v2/auth/logout", {
        method: "POST", credentials: "same-origin",
        headers: { "X-CSRF-Token": getCsrfToken() }
      });
      clearDashboardNote();
      try { window.localStorage.removeItem("fc-v2-cached-snapshot"); } catch (_) {}
      setView(false, true);
      loginMessage.textContent = "Вы вышли из аккаунта.";
    } catch (_) {
      loginMessage.textContent = "Не удалось завершить сеанс. Повторите попытку.";
    } finally {
      logoutButton.disabled = false;
    }
  });
  };
})();
