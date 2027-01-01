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
        if (!options.quiet && refreshButton) refreshButton.disabled = true;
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
          await loadWorkspaceOptions();
          applyWorkspacePermissions();
          state.selectedWorkspaceOwnerId = ownerId;
          await renderDashboard(snapshot);
          updateTodayGreetingAndWeather(snapshot);
          state.lastSuccessfulRefreshAt = Date.now();
          if (dashboard) dashboard.hidden = false;
          setView(true);
          return snapshot;
        } finally {
          if (!options.quiet && refreshButton) refreshButton.disabled = false;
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
