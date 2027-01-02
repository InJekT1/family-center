(() => {
  window.FCV2 = window.FCV2 || {};
  window.FCV2.initAuthForms = function ({
    loginForm, loginMessage, loginButton, loginPassword, getCsrf, getCsrfToken,
    showDashboard, clearDashboardNote
  }) {
  const registrationForm = document.getElementById("registration-form");
  const registrationMessage = document.getElementById("registration-message");
  document.getElementById("show-registration")?.addEventListener("click", () => {
    loginForm.hidden = true;
    document.getElementById("show-registration").hidden = true;
    registrationForm.hidden = false;
    document.getElementById("login-title").textContent = "Создать аккаунт";
    registrationMessage.textContent = "";
  });
  document.getElementById("show-login")?.addEventListener("click", () => {
    registrationForm.hidden = true;
    document.getElementById("show-registration").hidden = false;
    loginForm.hidden = false;
    document.getElementById("login-title").textContent = "Войти в Family Center";
    loginMessage.textContent = "";
  });
  registrationForm?.addEventListener("submit", async (event) => {
    event.preventDefault();
    const button = document.getElementById("register-submit");
    button.disabled = true;
    registrationMessage.textContent = "";
    try {
      if (!getCsrfToken()) await getCsrf();
      const values = new FormData(registrationForm);
      const response = await fetch("/api/v2/auth/register", {
        method: "POST",
        credentials: "same-origin",
        headers: { "Content-Type": "application/json", "X-CSRF-Token": getCsrfToken() },
        body: JSON.stringify({
          display_name: values.get("display_name"),
          username: values.get("username"),
          password: values.get("password")
        })
      });
      if (!response.ok) {
        const data = await response.json().catch(() => ({}));
        throw new Error(data.detail || "Не удалось создать аккаунт.");
      }
      registrationForm.reset();
      await showDashboard();
    } catch (error) {
      registrationMessage.textContent = error.message || "Не удалось создать аккаунт.";
    } finally { button.disabled = false; }
  });

  loginForm?.addEventListener("submit", async (event) => {
    event.preventDefault();
    loginButton.disabled = true;
    loginMessage.textContent = "";
    try {
      if (!getCsrfToken()) await getCsrf();
      const form = new FormData(loginForm);
      const response = await fetch("/api/v2/auth/login", {
        method: "POST",
        credentials: "same-origin",
        headers: { "Content-Type": "application/json", "X-CSRF-Token": getCsrfToken() },
        body: JSON.stringify({ username: form.get("username"), password: form.get("password") })
      });
      if (!response.ok) {
        const data = await response.json().catch(() => ({}));
        const failure = new Error(data.detail || "Неверный логин или пароль.");
        const retryAfter = Number(response.headers.get("Retry-After"));
        if (Number.isFinite(retryAfter) && retryAfter > 0) failure.retryAfter = retryAfter;
        throw failure;
      }
      loginForm.reset();
      clearDashboardNote();
      await showDashboard();
    } catch (error) {
      const invalidCredentials = error.message === "Неверный логин или пароль";
      const rateLimited = Number(error.retryAfter) > 0 || error.message.includes("Слишком много попыток");
      const waitMinutes = Math.ceil((Number(error.retryAfter) || 900) / 60);
      loginMessage.textContent = rateLimited
        ? "Слишком много попыток. Подождите примерно " + waitMinutes + " мин. и попробуйте снова."
        : (invalidCredentials
          ? "Неверный логин или пароль. Проверьте раскладку, регистр букв и пароль."
          : (error.message || "Не удалось выполнить вход."));
      // Keep both fields intact. On credential errors, put the cursor back in
      // the password field and select it so the user can correct it immediately.
      if (invalidCredentials) {
        loginPassword?.focus();
        loginPassword?.select();
      }
    } finally {
      loginButton.disabled = false;
    }
  });

  };
})();
