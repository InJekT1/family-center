(() => {
  window.FCV2 = window.FCV2 || {};
  window.FCV2.initCalendarEntryForms = function ({ apiRequest, showDashboard }) {
  document.getElementById("birthday-form")?.addEventListener("submit", async (event) => {
    event.preventDefault();
    const form = event.currentTarget;
    const values = new FormData(form);
    const button = form.querySelector("button");
    const id = values.get("birthday_id");
    button.disabled = true;
    try {
      await apiRequest(id ? "/api/v2/birthdays/" + id : "/api/v2/birthdays", {
        method: id ? "PATCH" : "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          person_name: values.get("person_name"),
          birth_date: values.get("birth_date"),
          gift_ideas: values.get("gift_ideas") || "",
          is_shared: values.get("is_shared") === "on"
        })
      });
      form.reset();
      form.elements.birthday_id.value = "";
      form.elements.is_shared.checked = true;
      button.textContent = "Сохранить";
      await showDashboard();
    } catch (error) {
      document.getElementById("dashboard-note").textContent = error.message;
    } finally { button.disabled = false; }
  });

  document.getElementById("quick-event-form")?.addEventListener("submit", async (event) => {
    event.preventDefault();
    const form = event.currentTarget;
    const values = new FormData(form);
    const button = form.querySelector("button");
    button.disabled = true;
    try {
      await apiRequest("/api/v2/calendar/events", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          title: values.get("title"),
          starts_at: values.get("starts_at"),
          repeat_interval: values.get("repeat_interval") || "once",
          custom_next_at: values.get("custom_next_at") || null,
          is_shared: values.get("is_shared") === "on"
        })
      });
      form.reset();
      await showDashboard();
    } catch (error) {
      document.getElementById("dashboard-note").textContent = error.message;
    } finally {
      button.disabled = false;
    }
  });

  };
})();
