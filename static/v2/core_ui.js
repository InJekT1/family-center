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
})();
