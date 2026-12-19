(() => {
  const root = document.documentElement;
  const toggle = document.getElementById("theme-toggle");
  if (!toggle) return;

  const allowed = new Set(["dark", "light"]);
  let saved = "dark";
  try {
    const candidate = window.localStorage.getItem("fc-v2-theme");
    if (allowed.has(candidate)) saved = candidate;
  } catch (_) {
    // Storage may be unavailable in private browsing; keep the dark default.
  }
  root.dataset.theme = saved;

  toggle.addEventListener("click", () => {
    const next = root.dataset.theme === "dark" ? "light" : "dark";
    root.dataset.theme = next;
    try {
      window.localStorage.setItem("fc-v2-theme", next);
    } catch (_) {
      // Theme still changes for the current page if persistence is unavailable.
    }
  });
})();
