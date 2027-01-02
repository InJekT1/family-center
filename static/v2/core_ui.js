(() => {
  "use strict";
  // Protect native modal sheets from accidental backdrop taps and Escape on iPhone.
  document.querySelectorAll("dialog.fc-shopping-dialog").forEach((dialog) => {
    dialog.addEventListener("cancel", (event) => event.preventDefault());
    dialog.addEventListener("click", (event) => {
      if (event.target === dialog) event.preventDefault();
    });
  });

  // Keep the display awake while shopping or following a recipe.
  let wakeLockEnabled = false;
  let wakeLockSentinel = null;
  const wakeLockButtons = [...document.querySelectorAll("[data-wake-lock-toggle]")];
  const syncWakeLockButtons = () => wakeLockButtons.forEach((button) => {
    button.setAttribute("aria-pressed", String(wakeLockEnabled));
    button.textContent = wakeLockEnabled ? "☀ Экран не гаснет" : "☀ Не гасить экран";
  });
  const setWakeLockStatus = (message) => document.querySelectorAll("[data-wake-lock-status]").forEach((node) => {
    node.textContent = message;
  });
  const requestScreenWakeLock = async () => {
    if (!wakeLockEnabled || !("wakeLock" in navigator)) {
      if (wakeLockEnabled) setWakeLockStatus("Браузер не поддерживает удержание экрана.");
      return;
    }
    try {
      if (!wakeLockSentinel || wakeLockSentinel.released) {
        wakeLockSentinel = await navigator.wakeLock.request("screen");
        wakeLockSentinel.addEventListener("release", () => { wakeLockSentinel = null; });
      }
      setWakeLockStatus("Экран останется включённым, пока открыто приложение.");
    } catch (_) {
      setWakeLockStatus("Не удалось удержать экран. Проверьте режим энергосбережения.");
    }
  };
  wakeLockButtons.forEach((button) => button.addEventListener("click", async () => {
    wakeLockEnabled = !wakeLockEnabled;
    syncWakeLockButtons();
    if (wakeLockEnabled) await requestScreenWakeLock();
    else {
      if (wakeLockSentinel) await wakeLockSentinel.release().catch(() => {});
      wakeLockSentinel = null;
      setWakeLockStatus("");
    }
  }));
  document.addEventListener("visibilitychange", () => {
    if (document.visibilityState === "visible" && wakeLockEnabled) requestScreenWakeLock();
  });

  window.FCV2.confirmOnSecondClick = (button) => {
    if (!button) return false;
    const now = Date.now();
    const until = Number(button.dataset.fcConfirmUntil || 0);
    if (until >= now) {
      button.textContent = button.dataset.fcConfirmLabel || button.textContent;
      delete button.dataset.fcConfirmUntil;
      delete button.dataset.fcConfirmLabel;
      return true;
    }
    if (!button.dataset.fcConfirmLabel) button.dataset.fcConfirmLabel = button.textContent;
    button.dataset.fcConfirmUntil = String(now + 4000);
    button.textContent = "Точно?";
    window.setTimeout(() => {
      if (Number(button.dataset.fcConfirmUntil || 0) <= Date.now()) {
        button.textContent = button.dataset.fcConfirmLabel || button.textContent;
        delete button.dataset.fcConfirmUntil;
        delete button.dataset.fcConfirmLabel;
      }
    }, 4050);
    return false;
  };

  document.querySelectorAll("[data-password-toggle]").forEach((button) => {
    button.addEventListener("click", () => {
      const input = document.getElementById(button.dataset.passwordToggle);
      if (!input) return;
      const reveal = input.type === "password";
      input.type = reveal ? "text" : "password";
      button.textContent = reveal ? "Скрыть" : "Показать";
      button.setAttribute("aria-label", reveal ? "Скрыть пароль" : "Показать пароль");
      button.setAttribute("aria-pressed", String(reveal));
      input.focus({ preventScroll: true });
    });
  });
  window.FCV2.initStatusUI = function({ getDashboard, refresh }) {
    const dashboardNote = document.getElementById("dashboard-note");
    const offlineBanner = document.getElementById("offline-banner");
    window.FCV2.dashboardNote = dashboardNote;
    let dashboardNoteTimer = null;
    const clearDashboardNote = () => {
      if (dashboardNoteTimer) window.clearTimeout(dashboardNoteTimer);
      dashboardNoteTimer = null;
      if (dashboardNote) {
        dashboardNote.textContent = "";
        dashboardNote.hidden = true;
        dashboardNote.classList.remove("is-error");
      }
    };
    window.FCV2.clearDashboardNote = clearDashboardNote;
    const displayDashboardNote = () => {
      if (!dashboardNote) return;
      if (dashboardNoteTimer) window.clearTimeout(dashboardNoteTimer);
      const message = dashboardNote.textContent.trim();
      if (!message) {
        dashboardNote.hidden = true;
        dashboardNote.classList.remove("is-error");
        dashboardNoteTimer = null;
        return;
      }
      const isError = /^(Ошибка|Не удалось)/i.test(message) || /HTTP [45]\\d\\d/i.test(message);
      dashboardNote.classList.toggle("is-error", isError);
      dashboardNote.hidden = false;
      dashboardNoteTimer = window.setTimeout(clearDashboardNote, isError ? 6000 : 4000);
    };
    if (dashboardNote) new MutationObserver(displayDashboardNote).observe(dashboardNote, { childList: true, characterData: true, subtree: true });
    const syncOfflineBanner = () => { if (offlineBanner) offlineBanner.hidden = navigator.onLine; };
    window.addEventListener("offline", () => { if (offlineBanner) offlineBanner.hidden = false; });
    window.addEventListener("online", () => {
      syncOfflineBanner();
      if (!getDashboard()?.hidden) refresh().catch((error) => { if (dashboardNote) dashboardNote.textContent = error.message; });
    });
    syncOfflineBanner();
  };

  window.FCV2.initThemeUI = function({ getCsrfToken, apiRequest }) {
    const root = document.documentElement;
    const toggle = document.getElementById("theme-toggle");
    const allowed = new Set(["dark", "light"]);
    let saved = "dark";
    try {
      const candidate = window.localStorage.getItem("fc-v2-theme");
      if (allowed.has(candidate)) saved = candidate;
    } catch (_) {}
    root.dataset.theme = saved;
    const syncThemeControl = () => {
      if (toggle) toggle.textContent = root.dataset.theme === "dark" ? "☼ Светлая тема" : "◐ Тёмная тема";
      const profileTheme = document.querySelector("#profile-form select[name=\"theme\"]");
      if (profileTheme) profileTheme.value = root.dataset.theme;
    };
    syncThemeControl();
    toggle?.addEventListener("click", () => {
      const next = root.dataset.theme === "dark" ? "light" : "dark";
      root.dataset.theme = next;
      syncThemeControl();
      try { window.localStorage.setItem("fc-v2-theme", next); } catch (_) {}
      if (getCsrfToken()) apiRequest("/api/v2/profile", {
        method: "PATCH", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ theme: next })
      }).catch(() => {});
    });
  };

})();
