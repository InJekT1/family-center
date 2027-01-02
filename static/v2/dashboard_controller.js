(() => {
  window.FCV2 = window.FCV2 || {};
  window.FCV2.initDashboardController = function ({
    apiRequest, loadWorkspaceOptions, applyWorkspacePermissions,
    updateTodayGreetingAndWeather, localDateString, formatLocalDateTime,
    renderDashboard, setSection, setView, dashboard, refreshButton, state
  }) {
    let refreshInFlight = null;
    const showDashboard = async (options = {}) => {
      if (refreshInFlight && !options.data) return refreshInFlight;
      const run = async () => {
        const ownerId = options.workspaceOwnerId !== undefined
          ? options.workspaceOwnerId : state.selectedWorkspaceOwnerId;
        state.selectedWorkspaceOwnerId = ownerId;
        if (!options.quiet && refreshButton) refreshButton.disabled = true;
        if (options.background && refreshButton) refreshButton.classList.add("fc-refreshing");
        try {
          let snapshot = options.data;
          if (!snapshot) snapshot = await apiRequest("/api/v2/dashboard/snapshot");
          if (!snapshot || typeof snapshot !== "object") throw new Error("Сервер вернул некорректные данные.");
          const selectedDate = state.selectedCalendarDate || localDateString(new Date());
          const viewMode = state.calendarViewMode === "week" ? "week" : "day";
          const agenda = window.FCV2TodayCalendar?.buildAgendaQuery(selectedDate, viewMode);
          const priorityAgenda = window.FCV2TodayCalendar?.buildAgendaQuery(localDateString(new Date()), "week");
          if (window.FCV2TodayDataLoader?.load) {
            snapshot = await window.FCV2TodayDataLoader.load({
              apiRequest, snapshot,
              agendaQuery: agenda?.query || "",
              priorityAgendaQuery: priorityAgenda?.query || ""
            });
          }
          if (!options.cached) {
            await loadWorkspaceOptions();
            applyWorkspacePermissions();
          }
          if (!options.cached) {
            const cached = {
              snapshot,
              selectedWorkspaceOwnerId: ownerId,
              savedAt: Date.now()
            };
            try { window.localStorage.setItem("fc-v2-cached-snapshot", JSON.stringify(cached)); } catch (_) {}
          }
          const scrollY = options.background ? window.scrollY : null;
          const disclosureStates = options.background
            ? Array.from(document.querySelectorAll("#dashboard-content details[id]"))
                .map(item => [item.id, item.open]) : [];
          await renderDashboard(snapshot);
          if (options.background) {
            disclosureStates.forEach(([id, open]) => {
              const item = document.getElementById(id);
              if (item) item.open = open;
            });
            window.scrollTo(0, scrollY);
          }
          updateTodayGreetingAndWeather(snapshot);
          const offlineBanner = document.getElementById("offline-banner");
          if (offlineBanner) offlineBanner.hidden = true;
          state.lastSuccessfulRefreshAt = Date.now();
          if (dashboard) dashboard.hidden = false;
          setView(true);
          return snapshot;
        } catch (error) {
          const offlineBanner = document.getElementById("offline-banner");
          if (offlineBanner && options.background) {
            offlineBanner.textContent = "Офлайн-режим: показаны сохранённые данные";
            offlineBanner.hidden = false;
          }
          throw error;
        } finally {
          if (!options.quiet && refreshButton) refreshButton.disabled = false;
          if (options.background && refreshButton) refreshButton.classList.remove("fc-refreshing");
        }
      };
      refreshInFlight = run();
      try { return await refreshInFlight; }
      finally { refreshInFlight = null; }
    };
    const refresh = (options = {}) => showDashboard(options);
    return { showDashboard, refresh };
  };
})();
