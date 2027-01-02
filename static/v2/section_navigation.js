(() => {
  window.FCV2 = window.FCV2 || {};
  window.FCV2.initSectionNavigation = function ({ sectionTargets, state }) {
  const sectionMeta = {
    today: { title: "Сегодня", eyebrow: "Семейная панель", description: "Самое важное — коротко и на одном экране.", label: "Главное за сегодня" },
    family: { title: "Семья и быт", eyebrow: "Совместные и бытовые дела", description: "Календарь, дни рождения, автомобиль и дом.", label: "Раздел семьи и быта" },
    shopping: { title: "Покупки", eyebrow: "Дом и продукты", description: "Списки, магазины, меню и история покупок.", label: "Раздел покупок" },
    finance: { title: "Финансы", eyebrow: "Семейный бюджет", description: "Доходы, расходы и состояние бюджета.", label: "Раздел финансов" },
    development: { title: "Сервисы", eyebrow: "Личное, общение и управление", description: "Английский, здоровье, чат, профиль и настройки.", label: "Раздел сервисов" }
  };
  const setSection = (section) => {
    if (!sectionTargets.has(section)) return;
    const targetButton = document.querySelector('[data-section-target="' + section + '"]');
    if (section !== "today" && targetButton?.hidden) section = "today";
    // Dashboard refreshes call setSection again to reapply visibility. Keep an
    // already-open family workspace during those refreshes; close it only when
    // the user actually switches to another top-level section.
    if (section !== state.activeSection) {
      document.querySelectorAll(".fc-family-workspace").forEach(ws => ws.hidden = true);
      document.documentElement.removeAttribute("data-fc-family-workspace");
    }
    state.activeSection = section;
    try { window.localStorage.setItem("fc-v2-section", section); } catch (_) {}
    document.querySelectorAll("[data-section]").forEach((panel) => {
      const hasWorkspaceAccess = panel.dataset.workspaceAccessHidden !== "true";
      const isActive = panel.dataset.section === section && hasWorkspaceAccess;
      panel.hidden = !isActive;
      if (isActive) panel.style.removeProperty("display");
      else panel.style.setProperty("display", "none", "important");
    });
    // Core Today cards must not inherit stale hidden/display state.
    if (section === "today") {
      ["today-priority-details", "today-budget-details", "today-todos-details"].forEach((id) => {
        const card = document.getElementById(id);
        if (card) {
          card.hidden = false;
          card.style.removeProperty("display");
          card.classList.remove("fc-user-hidden");
        }
      });
      const quickAdd = document.querySelector(".fc-today-quick-add");
      if (quickAdd) {
        quickAdd.hidden = false;
        quickAdd.style.removeProperty("display");
        quickAdd.classList.remove("fc-user-hidden");
      }
    }
    // English launcher belongs exclusively to Services; keep it outside dashboard customization.
    const englishEntry = document.getElementById("english-card");
    if (englishEntry) {
      englishEntry.hidden = section !== "development";
      if (section === "development") englishEntry.style.removeProperty("display");
      else englishEntry.style.setProperty("display", "none", "important");
      englishEntry.classList.remove("fc-user-hidden");
    }
    const meta = sectionMeta[section];
    const heading = document.getElementById("today-title");
    const eyebrow = document.querySelector(".fc-heading .fc-eyebrow");
    const description = document.querySelector(".fc-heading p");
    const grid = document.querySelector(".fc-grid");
    if (heading) {
      if (section === "today") {
        const name = String(heading.dataset.displayName || "").trim();
        heading.textContent = name ? "Привет, " + name + "!" : "Добро пожаловать!";
        const dateLine = document.getElementById("today-date-line");
        const localToday = new Date();
        if (dateLine) dateLine.textContent = localToday.toLocaleDateString("ru-RU", { weekday:"long", day:"numeric", month:"long" }).replace(/^./, ch => ch.toLocaleUpperCase("ru-RU"));
      } else heading.textContent = meta.title;
    }
    if (eyebrow) eyebrow.textContent = meta.eyebrow;
    if (description && section !== "today") description.textContent = meta.description;
    if (grid) grid.setAttribute("aria-label", meta.label);
    document.documentElement.dataset.fcSection = section;
    document.title = meta.title + " · Family Center";
    const customizer = document.querySelector(".fc-dashboard-customizer");
    if (customizer) customizer.hidden = section !== "development";
    document.querySelectorAll("[data-section-target]").forEach((button) => {
      if (button.dataset.sectionTarget === section) button.setAttribute("aria-current", "page");
      else button.removeAttribute("aria-current");
    });
    // Keep the viewport stable during dashboard data refreshes.
  };
  document.getElementById("today-fund-balances")?.addEventListener("click", event => {
    const action = event.target.closest("[data-wallet-action]");
    if (action) {
      event.preventDefault();
      event.stopPropagation();
      window.FCV2.openTodayWalletAction(action.dataset.walletAction);
      return;
    }
    const opener = event.target.closest("[data-wallet-open]") || event.target.closest(".fc-wallet-card")?.querySelector("[data-wallet-open]");
    if (!opener) return;
    const target = opener.dataset.walletOpen;
    if (target === "shopping" || target === "finance") setSection(target);
    else if (target === "home") { setSection("family"); document.querySelector('[data-family-hub-tile="home"]')?.click(); }
    else if (target === "vehicle") {
      setSection("family");
      document.querySelector('[data-family-hub-tile="vehicle"]')?.click();
    }
  });
  window.FCV2SetSection = setSection;
  document.querySelectorAll("[data-section-target]").forEach((button) => {
    button.addEventListener("click", () => setSection(button.dataset.sectionTarget));
  });

    return setSection;
  };
})();
