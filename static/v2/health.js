(() => {
  const labels = { appointment: "Приём", medication: "Лекарства", vaccination: "Прививка", measurement: "Измерение", note: "Заметка" };
  const statuses = { planned: "Запланировано", active: "Активно", completed: "Завершено", cancelled: "Отменено" };
  const form = document.getElementById("health-form");
  const list = document.getElementById("health-list");
  if (!form || !list) return;
  const formatDate = (value) => value ? value.split("-").reverse().join(".") : "";
  const render = (items, context) => {
    list.replaceChildren();
    if (!items.length) {
      const empty = document.createElement("p");
      empty.className = "fc-list-empty";
      empty.textContent = "Пока нет записей. Добавьте визит, курс или напоминание.";
      list.append(empty);
    }
    items.forEach((item) => {
      const row = document.createElement("article");
      row.className = "fc-health-row";
      const copy = document.createElement("div");
      copy.className = "fc-health-copy";
      const title = document.createElement("strong");
      title.textContent = item.title;
      const meta = document.createElement("small");
      meta.textContent = [item.member_name, labels[item.record_type] || "Запись", item.event_date && formatDate(item.event_date), item.reminder_date && "Напомнить " + formatDate(item.reminder_date), statuses[item.status]].filter(Boolean).join(" · ");
      copy.append(title, meta);
      if (item.details) {
        const details = document.createElement("p");
        details.textContent = item.details;
        copy.append(details);
      }
      const actions = document.createElement("div");
      actions.className = "fc-health-actions";
      if (item.is_owner || context.isAdmin) {
        const edit = document.createElement("button");
        edit.type = "button";
        edit.className = "fc-small-button";
        edit.textContent = "Изменить";
        edit.addEventListener("click", () => {
          form.elements.record_id.value = item.id;
          ["member_name", "record_type", "title", "details", "event_date", "reminder_date", "status", "is_shared"].forEach((key) => {
            if (form.elements[key].type === "checkbox") form.elements[key].checked = Boolean(item[key]);
            else form.elements[key].value = item[key] ?? "";
          });
          form.closest("details").open = true;
          form.querySelector("button[type=submit]").textContent = "Сохранить";
        });
        const remove = document.createElement("button");
        remove.type = "button";
        remove.className = "fc-small-button";
        remove.textContent = "Удалить";
        remove.addEventListener("click", async () => {
          remove.disabled = true;
          try {
            await context.apiRequest("/api/v2/health/records/" + item.id, { method: "DELETE" });
            await context.refresh();
          } catch (error) {
            document.getElementById("dashboard-note").textContent = error.message;
            remove.disabled = false;
          }
        });
        actions.append(edit, remove);
      }
      row.append(copy, actions);
      list.append(row);
    });
  };
  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    const button = form.querySelector("button[type=submit]");
    button.disabled = true;
    const values = Object.fromEntries(new FormData(form).entries());
    values.is_shared = form.elements.is_shared.checked;
    const recordId = form.elements.record_id.value;
    delete values.record_id;
    try {
      await window.FCV2HealthContext.apiRequest(
        recordId ? "/api/v2/health/records/" + recordId : "/api/v2/health/records",
        { method: recordId ? "PATCH" : "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(values) }
      );
      form.reset();
      form.elements.record_id.value = "";
      button.textContent = "Сохранить запись";
      await window.FCV2HealthContext.refresh();
      document.getElementById("dashboard-note").textContent = "Медицинская запись сохранена.";
    } catch (error) {
      document.getElementById("dashboard-note").textContent = error.message;
    } finally {
      button.disabled = false;
    }
  });
  window.FCV2Health = { render };
})();
