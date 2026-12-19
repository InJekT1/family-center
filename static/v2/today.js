(() => {
  const root = document.documentElement;
  const toggle = document.getElementById("theme-toggle");
  const loginPanel = document.getElementById("login-panel");
  const dashboard = document.getElementById("dashboard-content");
  const loginForm = document.getElementById("login-form");
  const loginMessage = document.getElementById("login-message");
  const loginButton = document.getElementById("login-submit");
  const logoutButton = document.getElementById("logout-button");
  const allowed = new Set(["dark", "light"]);
  let saved = "dark";
  try {
    const candidate = window.localStorage.getItem("fc-v2-theme");
    if (allowed.has(candidate)) saved = candidate;
  } catch (_) {}
  root.dataset.theme = saved;
  toggle?.addEventListener("click", () => {
    const next = root.dataset.theme === "dark" ? "light" : "dark";
    root.dataset.theme = next;
    try { window.localStorage.setItem("fc-v2-theme", next); } catch (_) {}
  });

  let csrfToken = "";
  const setView = (authenticated) => {
    loginPanel.hidden = authenticated;
    dashboard.hidden = !authenticated;
    logoutButton.hidden = !authenticated;
  };
  const getCsrf = async () => {
    const response = await fetch("/api/v2/auth/csrf", { credentials: "same-origin" });
    if (!response.ok) throw new Error("Не удалось подготовить безопасное соединение.");
    const data = await response.json();
    csrfToken = data.csrf_token;
  };
  const showDashboard = async () => {
    const response = await fetch("/api/v2/dashboard/snapshot", { credentials: "same-origin" });
    if (!response.ok) throw new Error("Сессия завершена. Войдите снова.");
    const snapshot = await response.json();
    const title = document.getElementById("today-title");
    if (snapshot.family?.name) title.textContent = "Сегодня · " + snapshot.family.name;
    setView(true);
  };

  (async () => {
    try {
      await getCsrf();
      const response = await fetch("/api/v2/auth/me", { credentials: "same-origin" });
      if (response.ok) await showDashboard();
      else setView(false);
    } catch (error) {
      setView(false);
      loginMessage.textContent = error.message || "Не удалось подключиться.";
    }
  })();

  loginForm?.addEventListener("submit", async (event) => {
    event.preventDefault();
    loginButton.disabled = true;
    loginMessage.textContent = "";
    try {
      if (!csrfToken) await getCsrf();
      const form = new FormData(loginForm);
      const response = await fetch("/api/v2/auth/login", {
        method: "POST",
        credentials: "same-origin",
        headers: { "Content-Type": "application/json", "X-CSRF-Token": csrfToken },
        body: JSON.stringify({ username: form.get("username"), password: form.get("password") })
      });
      if (!response.ok) {
        const data = await response.json().catch(() => ({}));
        throw new Error(data.detail || "Неверный логин или пароль.");
      }
      loginForm.reset();
      await showDashboard();
    } catch (error) {
      loginMessage.textContent = error.message || "Не удалось выполнить вход.";
    } finally {
      loginButton.disabled = false;
    }
  });

  logoutButton?.addEventListener("click", async () => {
    logoutButton.disabled = true;
    try {
      await fetch("/api/v2/auth/logout", {
        method: "POST", credentials: "same-origin",
        headers: { "X-CSRF-Token": csrfToken }
      });
      setView(false);
      loginMessage.textContent = "Вы вышли из аккаунта.";
    } catch (_) {
      loginMessage.textContent = "Не удалось завершить сеанс. Повторите попытку.";
    } finally {
      logoutButton.disabled = false;
    }
  });
})();