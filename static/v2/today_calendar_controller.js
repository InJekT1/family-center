(() => {
  const formatLocalDateTime = (value) => {
    const pad = (part) => String(part).padStart(2, "0");
    return value.getFullYear() + "-" + pad(value.getMonth() + 1) + "-" +
      pad(value.getDate()) + "T" + pad(value.getHours()) + ":" + pad(value.getMinutes()) + ":" +
      pad(value.getSeconds());
  };

  const buildAgendaQuery = (selectedDate, viewMode) => {
    const start = new Date(selectedDate + "T00:00:00");
    const end = new Date(selectedDate + "T23:59:59");
    if (viewMode === "week") {
      const mondayOffset = (start.getDay() + 6) % 7;
      start.setDate(start.getDate() - mondayOffset);
      end.setTime(start.getTime());
      end.setDate(end.getDate() + 6);
      end.setHours(23, 59, 59, 999);
    }
    const query = "?from_at=" + encodeURIComponent(formatLocalDateTime(start)) +
      "&to_at=" + encodeURIComponent(formatLocalDateTime(end)) +
      "&include_undated=" + (viewMode === "week" ? "true" : "false");
    return { start, end, query };
  };

  const init = ({ getDate, setDate, getViewMode, setViewMode, getTodayDate, refresh }) => {
    document.getElementById("calendar-view-mode")?.addEventListener("change", (event) => {
      setViewMode(event.target.value === "week" ? "week" : "day");
      refresh();
    });
    document.getElementById("calendar-date")?.addEventListener("change", (event) => {
      if (!event.target.value) return;
      setDate(event.target.value);
      refresh();
    });
    document.getElementById("calendar-prev")?.addEventListener("click", () => shiftDate(-1));
    document.getElementById("calendar-next")?.addEventListener("click", () => shiftDate(1));
    document.getElementById("calendar-today")?.addEventListener("click", () => {
      setDate("");
      refresh();
    });
    const shiftDate = (amount) => {
      const current = getDate() || getTodayDate();
      const date = new Date(current + "T12:00:00");
      date.setDate(date.getDate() + amount * (getViewMode() === "week" ? 7 : 1));
      setDate(date.toLocaleDateString("en-CA"));
      refresh();
    };
  };

  window.FCV2TodayCalendar = { buildAgendaQuery, init };
})();
