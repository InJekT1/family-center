(() => {
  const labels = { appointment: "Приём", medication: "Лекарства", vaccination: "Прививка", measurement: "Измерение", note: "Заметка" };
  const statuses = { planned: "Запланировано", active: "Активно", completed: "Завершено", cancelled: "Отменено" };
  const form = document.getElementById("health-form");
  const list = document.getElementById("health-list");
  if (!form || !list) return;
  const formatDate = (value) => value ? value.split("-").reverse().join(".") : "";
  let activeContext = null;
  let filterSequence = 0;
  let filterTimer = null;
  let latestHealthItems = [];
  let growthInitialized = false;
  let growthSequence = 0;
  let growthDateFrom = "";
  let growthDateTo = "";
  let showAllHealthRecords = false;
  const HEALTH_INITIAL_ROWS = 8;
  const renderGrowth = async (context) => {
    const target = document.getElementById("growth-list");
    const growthForm = document.getElementById("growth-form");
    if (!target || !context?.apiRequest) return;
    if (!growthInitialized && growthForm) {
      growthInitialized = true;
      growthForm.elements.measured_on.value = new Date().toISOString().slice(0, 10);
      ["growth-filter-from", "growth-filter-to"].forEach((id) => {
        const control = document.getElementById(id);
        if (!control) return;
        control.addEventListener("change", () => {
          growthDateFrom = document.getElementById("growth-filter-from")?.value || "";
          growthDateTo = document.getElementById("growth-filter-to")?.value || "";
          renderGrowth(context);
        });
      });
      document.getElementById("growth-filter-reset")?.addEventListener("click", () => {
        growthDateFrom = ""; growthDateTo = "";
        const from = document.getElementById("growth-filter-from"), to = document.getElementById("growth-filter-to");
        if (from) from.value = ""; if (to) to.value = "";
        renderGrowth(context);
      });
      growthForm.addEventListener("submit", async (event) => {
        event.preventDefault();
        const button = growthForm.querySelector('button[type="submit"]');
        button.disabled = true;
        const values = Object.fromEntries(new FormData(growthForm).entries());
        values.height_cm = values.height_cm ? Number(values.height_cm) : null;
        values.weight_kg = values.weight_kg ? Number(values.weight_kg) : null;
        values.is_shared = growthForm.elements.is_shared.checked;
        const measurementId = values.measurement_id;
        delete values.measurement_id;
        try {
          await context.apiRequest("/api/v2/health/records/measurements" + (measurementId ? "/" + measurementId : ""), {
            method: measurementId ? "PATCH" : "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(values)
          });
          growthForm.reset();
          growthForm.querySelector("button[type=submit]").textContent = "Сохранить измерение";
          growthForm.elements.measured_on.value = new Date().toISOString().slice(0, 10);
          growthForm.elements.is_shared.checked = true;
          await renderGrowth(context);
          document.getElementById("dashboard-note").textContent = "Измерение сохранено.";
        } catch (error) {
          document.getElementById("dashboard-note").textContent = error.message;
        } finally { button.disabled = false; }
      });
    }
    const sequence = ++growthSequence;
    try {
      const growthParams = new URLSearchParams();
      if (growthDateFrom && growthDateTo && growthDateFrom > growthDateTo) {
        target.textContent = "Начальная дата измерений не может быть позже конечной.";
        return;
      }
      if (growthDateFrom) growthParams.set("date_from", growthDateFrom);
      if (growthDateTo) growthParams.set("date_to", growthDateTo);
      const growthQuery = growthParams.toString();
      const result = await context.apiRequest("/api/v2/health/records/measurements" + (growthQuery ? "?" + growthQuery : ""));
      if (sequence !== growthSequence) return;
      target.replaceChildren();
      if (!(result.items || []).length) {
        const empty = document.createElement("p");
        empty.className = "fc-list-empty";
        empty.textContent = "Измерений пока нет. Добавьте первое, чтобы отслеживать динамику.";
        target.append(empty);
        return;
      }
      const grouped = new Map();
      result.items.forEach((item) => {
        if (!grouped.has(item.member_name)) grouped.set(item.member_name, []);
        grouped.get(item.member_name).push(item);
      });
      grouped.forEach((items, member) => {
        items.sort((a, b) => String(b.measured_on).localeCompare(String(a.measured_on)) || Number(b.id) - Number(a.id));
        const heading = document.createElement("strong");
        heading.textContent = member;
        target.append(heading);
        const latestHeight = items.find((item) => item.height_cm != null);
        const latestWeight = items.find((item) => item.weight_kg != null);
        if (latestHeight || latestWeight) {
          const summary = document.createElement("p");
          summary.className = "fc-form-hint fc-growth-latest-summary";
          const parts = [];
          if (latestHeight) parts.push("рост " + latestHeight.height_cm + " см" +
            (latestHeight.height_delta_cm == null ? "" : " (" + (latestHeight.height_delta_cm > 0 ? "+" : "") + Number(latestHeight.height_delta_cm).toFixed(1) + " см)"));
          if (latestWeight) parts.push("вес " + latestWeight.weight_kg + " кг" +
            (latestWeight.weight_delta_kg == null ? "" : " (" + (latestWeight.weight_delta_kg > 0 ? "+" : "") + Number(latestWeight.weight_delta_kg).toFixed(2) + " кг)"));
          summary.textContent = "Последние измерения: " + parts.join(" · ") + ". Изменение — относительно предыдущей записи, не прогноз.";
          target.append(summary);
        }
        items.forEach((item) => {
          const row = document.createElement("article");
          row.className = "fc-health-row";
          const copy = document.createElement("div");
          copy.className = "fc-health-copy";
          const title = document.createElement("strong");
          title.textContent = [
            item.height_cm != null ? item.height_cm + " см" : "",
            item.weight_kg != null ? item.weight_kg + " кг" : ""
          ].filter(Boolean).join(" · ");
          const meta = document.createElement("small");
          const deltas = [];
          if (item.height_delta_cm != null) {
            const delta = Number(item.height_delta_cm);
            deltas.push((delta > 0 ? "+" : "") + delta.toFixed(1) + " см");
          }
          if (item.weight_delta_kg != null) {
            const delta = Number(item.weight_delta_kg);
            deltas.push((delta > 0 ? "+" : "") + delta.toFixed(2) + " кг");
          }
          meta.textContent = item.measured_on.split("-").reverse().join(".") +
            (deltas.length ? " · к предыдущему: " + deltas.join(" / ") : "");
          copy.append(title, meta);
          if (item.notes) {
            const note = document.createElement("p");
            note.textContent = item.notes;
            copy.append(note);
          }
          row.append(copy);
          if (item.is_owner || context.isAdmin) {
            const edit = document.createElement("button");
            edit.type = "button"; edit.className = "fc-small-button"; edit.textContent = "Изменить";
            edit.addEventListener("click", () => {
              const growthForm = document.getElementById("growth-form");
              growthForm.elements.measurement_id.value = String(item.id);
              growthForm.elements.member_name.value = item.member_name;
              growthForm.elements.measured_on.value = item.measured_on;
              growthForm.elements.height_cm.value = item.height_cm ?? "";
              growthForm.elements.weight_kg.value = item.weight_kg ?? "";
              growthForm.elements.notes.value = item.notes || "";
              growthForm.elements.is_shared.checked = Boolean(item.is_shared);
              growthForm.querySelector("button[type=submit]").textContent = "Сохранить изменения";
              growthForm.scrollIntoView({ behavior: "smooth", block: "center" });
            });
            row.append(edit);
            const remove = document.createElement("button");
            remove.type = "button";
            remove.className = "fc-small-button";
            remove.textContent = "Удалить";
            remove.addEventListener("click", async () => {
              remove.disabled = true;
              try {
                await context.apiRequest("/api/v2/health/records/measurements/" + item.id, { method: "DELETE" });
                await renderGrowth(context);
              } catch (error) {
                document.getElementById("dashboard-note").textContent = error.message;
                remove.disabled = false;
              }
            });
            row.append(remove);
          }
          target.append(row);
        });
      });
    } catch (error) {
      target.textContent = error.message;
    }
  };
  let activeHealthSearch = "";
  let activeHealthHorizon = "all";
  const applyHealthFilters = async () => {
    if (!activeContext?.apiRequest) return;
    const params = new URLSearchParams();
    const member = document.getElementById("health-filter-member")?.value.trim();
    const type = document.getElementById("health-filter-type")?.value;
    const status = document.getElementById("health-filter-status")?.value;
    const dateFrom = document.getElementById("health-filter-from")?.value;
    const dateTo = document.getElementById("health-filter-to")?.value;
    if (member) params.set("member", member);
    if (type) params.set("record_type", type);
    if (status) params.set("status", status);
    if (dateFrom && dateTo && dateFrom > dateTo) {
      document.getElementById("health-filter-summary").textContent = "Начальная дата не может быть позже конечной.";
      return;
    }
    if (dateFrom) params.set("date_from", dateFrom);
    if (dateTo) params.set("date_to", dateTo);
    showAllHealthRecords = false;
    const sequence = ++filterSequence;
    try {
      const result = await activeContext.apiRequest("/api/v2/health/records" +
        (params.size ? "?" + params.toString() : ""));
      if (sequence === filterSequence) render(result.items || [], activeContext);
    } catch (error) {
      if (sequence === filterSequence) {
        document.getElementById("dashboard-note").textContent = error.message;
      }
    }
  };
  const render = (items, context) => {
    activeContext = context || activeContext;
    renderGrowth(activeContext);
    latestHealthItems = items;
    const searchInput = document.getElementById("health-filter-search");
    if (searchInput && !searchInput.dataset.initialized) {
      searchInput.addEventListener("input", () => {
        activeHealthSearch = searchInput.value.trim().toLocaleLowerCase("ru");
        showAllHealthRecords = false;
        render(latestHealthItems, activeContext);
      });
      searchInput.addEventListener("keydown", (event) => {
        if (event.key !== "Escape" || !searchInput.value) return;
        searchInput.value = "";
        activeHealthSearch = "";
        showAllHealthRecords = false;
        render(latestHealthItems, activeContext);
      });
      searchInput.dataset.initialized = "true";
    }
    if (searchInput) searchInput.value = activeHealthSearch;
    const searchTerm = activeHealthSearch;
    const horizonFilter = document.getElementById("health-reminder-horizon");
    if (horizonFilter && !horizonFilter.dataset.initialized) {
      horizonFilter.value = activeHealthHorizon;
      horizonFilter.addEventListener("change", () => { activeHealthHorizon = horizonFilter.value; showAllHealthRecords = false; render(latestHealthItems, activeContext); });
      horizonFilter.dataset.initialized = "true";
    }
    if (horizonFilter) horizonFilter.value = activeHealthHorizon;
    const today = new Date(); today.setHours(0, 0, 0, 0);
    const visibleItems = items.filter((item) => {
      const matchesSearch = !searchTerm || [item.title, item.details, item.member_name].join(" ").toLocaleLowerCase("ru").includes(searchTerm);
      if (!matchesSearch || activeHealthHorizon === "all") return matchesSearch;
      if (!item.reminder_date || !["planned", "active"].includes(item.status)) return false;
      const reminder = new Date(item.reminder_date + "T00:00:00");
      const days = Math.floor((reminder.getTime() - today.getTime()) / 86400000);
      return days <= Number(activeHealthHorizon);
    });
    const memberFilter = document.getElementById("health-filter-member");
    const typeFilter = document.getElementById("health-filter-type");
    const statusFilter = document.getElementById("health-filter-status");
    if (memberFilter && !memberFilter.dataset.initialized) {
      memberFilter.addEventListener("input", () => {
        clearTimeout(filterTimer);
        filterTimer = setTimeout(applyHealthFilters, 250);
      });
      [typeFilter, statusFilter, document.getElementById("health-filter-from"),
        document.getElementById("health-filter-to")].forEach((control) => control?.addEventListener("change", applyHealthFilters));
      document.getElementById("health-filter-reset")?.addEventListener("click", () => {
        clearTimeout(filterTimer);
        filterSequence += 1;
        memberFilter.value = "";
        typeFilter.value = "";
        statusFilter.value = "";
        const dateFrom = document.getElementById("health-filter-from");
        const dateTo = document.getElementById("health-filter-to");
        if (dateFrom) dateFrom.value = "";
        if (dateTo) dateTo.value = "";
        activeHealthHorizon = "all";
        const horizon = document.getElementById("health-reminder-horizon");
        if (horizon) horizon.value = "all";
        activeHealthSearch = "";
        if (searchInput) searchInput.value = "";
        applyHealthFilters();
      });
      memberFilter.dataset.initialized = "true";
    }
    const healthCount = document.getElementById("health-visible-count");
    const healthToggle = document.getElementById("health-show-all");
    const displayedItems = showAllHealthRecords ? visibleItems : visibleItems.slice(0, HEALTH_INITIAL_ROWS);
    if (healthCount) healthCount.textContent = visibleItems.length
      ? "Записей: " + visibleItems.length + " · показано " + displayedItems.length
      : "Записей не найдено";
    if (healthToggle) {
      healthToggle.hidden = visibleItems.length <= HEALTH_INITIAL_ROWS;
      healthToggle.textContent = showAllHealthRecords ? "Свернуть записи" : "Показать все (" + visibleItems.length + ")";
      healthToggle.setAttribute("aria-expanded", String(showAllHealthRecords));
    }
    list.replaceChildren();
    if (!visibleItems.length) {
      const empty = document.createElement("p");
      empty.className = "fc-list-empty";
      empty.textContent = "Пока нет записей. Добавьте визит, курс или напоминание.";
      list.append(empty);
    }
    displayedItems.sort((a, b) => {
      const rawA = a.reminder_date ? new Date(a.reminder_date + "T00:00:00").getTime() : Number.POSITIVE_INFINITY;
      const rawB = b.reminder_date ? new Date(b.reminder_date + "T00:00:00").getTime() : Number.POSITIVE_INFINITY;
      const aReminder = Number.isFinite(rawA) ? rawA : Number.POSITIVE_INFINITY;
      const bReminder = Number.isFinite(rawB) ? rawB : Number.POSITIVE_INFINITY;
      return aReminder - bReminder ||
        String(a.member_name || "").localeCompare(String(b.member_name || ""), "ru") ||
        String(a.title || "").localeCompare(String(b.title || ""), "ru") ||
        Number(a.id || 0) - Number(b.id || 0);
    }).forEach((item) => {
      const row = document.createElement("article");
      row.className = "fc-health-row";
      const copy = document.createElement("div");
      copy.className = "fc-health-copy";
      const title = document.createElement("strong");
      title.textContent = item.title;
      const meta = document.createElement("small");
      const reminderDate = item.reminder_date ? new Date(item.reminder_date + "T00:00:00") : null;
      const reminderDays = reminderDate ? Math.floor((reminderDate.getTime() - today.getTime()) / 86400000) : null;
      const reminderLabel = item.reminder_date && (reminderDays < 0
        ? "Просрочено на " + Math.abs(reminderDays) + " дн. · " + formatDate(item.reminder_date)
        : "Напомнить " + formatDate(item.reminder_date));
      meta.textContent = [item.member_name, labels[item.record_type] || "Запись", item.event_date && formatDate(item.event_date), reminderLabel, statuses[item.status]].filter(Boolean).join(" · ");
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
        if (item.status === "planned" || item.status === "active") {
          const complete = document.createElement("button");
          complete.type = "button";
          complete.className = "fc-small-button";
          complete.textContent = "Завершить";
          complete.addEventListener("click", async () => {
            complete.disabled = true;
            try {
              await context.apiRequest("/api/v2/health/records/" + item.id, {
                method: "PATCH",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({
                  member_name: item.member_name, record_type: item.record_type,
                  title: item.title, details: item.details || "",
                  event_date: item.event_date || "", reminder_date: item.reminder_date || "",
                  status: "completed", is_shared: Boolean(item.is_shared)
                })
              });
              await context.refresh();
              document.getElementById("dashboard-note").textContent = "Запись отмечена завершённой.";
            } catch (error) {
              document.getElementById("dashboard-note").textContent = error.message;
              complete.disabled = false;
            }
          });
          actions.append(complete);
        }
        actions.append(edit, remove);
      }
      row.append(copy, actions);
      list.append(row);
    });
  };
  document.getElementById("health-show-all")?.addEventListener("click", () => {
    showAllHealthRecords = !showAllHealthRecords;
    render(latestHealthItems, activeContext);
  });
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
