(() => {
  const formatDate = (value) => new Date(value).toLocaleString("ru-RU", {
    day: "numeric", month: "short", hour: "2-digit", minute: "2-digit"
  });
  const formatDay = (value) => new Date(value).toLocaleDateString("ru-RU", {
    day: "numeric", month: "long", year: "numeric"
  });
  const isOverdue = (item) => {
    if (item.item_type !== "task" || item.is_completed || !item.starts_at) return false;
    const due = new Date(item.starts_at).getTime();
    return Number.isFinite(due) && due < Date.now();
  };

  let activeTaskFilter = "all";
  let activeItemTypeFilter = "all";
  let activeCalendarSearch = "";
  let activeCalendarSort = "soonest";
  const selectedBatchTaskIds = new Set();
  const selectedBatchEventIds = new Set();
  let latestRenderArgs = null;

  const render = (args) => {
    latestRenderArgs = args;
    const { snapshot, apiRequest, refreshDashboard } = args;
    const list = document.getElementById("calendar-list");
    if (!list) return;
    list.replaceChildren();
    const agendaItems = snapshot.calendar_agenda?.items ||
      (snapshot.calendar_events || []).map((event) => ({ ...event, item_type: "event" }));
    const datedMealItems = (snapshot.meals?.dated || []).map((meal) => ({
      id: "dated-meal-" + meal.id, item_type: "meal", title: meal.recipe_title || meal.custom_title || "Блюдо",
      notes: "Меню · " + ({ breakfast: "Завтрак", lunch: "Обед", dinner: "Ужин", holiday: "Праздничный стол" }[meal.meal_type] || "Приём пищи"),
      starts_at: meal.plan_date + "T12:00:00", all_day: true, meal_type: meal.meal_type
    }));
    const allItems = [...agendaItems, ...datedMealItems];
    const filter = document.getElementById("calendar-task-filter");
    if (filter) {
      if (!filter.dataset.initialized) {
        filter.value = activeTaskFilter;
        filter.addEventListener("change", () => {
          activeTaskFilter = filter.value;
          render(latestRenderArgs);
        });
        filter.dataset.initialized = "true";
      }
      const known = new Set(Array.from(filter.options, (option) => option.value));
      (snapshot.family?.members || []).forEach((member) => {
        const value = "member:" + member.id;
        if (!known.has(value)) {
          const option = document.createElement("option");
          option.value = value;
          option.textContent = "Исполнитель: " + member.display_name;
          filter.append(option);
        }
      });
      filter.value = activeTaskFilter;
    }
    const itemTypeFilter = document.getElementById("calendar-item-type-filter");
    if (itemTypeFilter) {
      if (!itemTypeFilter.dataset.initialized) {
        itemTypeFilter.value = activeItemTypeFilter;
        itemTypeFilter.addEventListener("change", () => {
          activeItemTypeFilter = itemTypeFilter.value;
          render(latestRenderArgs);
        });
        itemTypeFilter.dataset.initialized = "true";
      }
      itemTypeFilter.value = activeItemTypeFilter;
    }
    const searchInput = document.getElementById("calendar-search");
    if (searchInput && !searchInput.dataset.initialized) {
      searchInput.addEventListener("input", () => {
        activeCalendarSearch = searchInput.value.trim().toLocaleLowerCase("ru");
        render(latestRenderArgs);
      });
      searchInput.addEventListener("keydown", (event) => {
        if (event.key !== "Escape" || !searchInput.value) return;
        searchInput.value = "";
        activeCalendarSearch = "";
        render(latestRenderArgs);
      });
      searchInput.dataset.initialized = "true";
    }
    if (searchInput) searchInput.value = activeCalendarSearch;
    const searchTerm = activeCalendarSearch;
    const resetFilters = document.getElementById("calendar-filter-reset");
    if (resetFilters && !resetFilters.dataset.initialized) {
      resetFilters.addEventListener("click", () => {
        activeTaskFilter = "all";
        activeItemTypeFilter = "all";
        activeCalendarSearch = "";
        activeCalendarSort = "soonest";
        render(latestRenderArgs);
      });
      resetFilters.dataset.initialized = "true";
    }
    const sortControl = document.getElementById("calendar-sort");
    if (sortControl) {
      sortControl.value = activeCalendarSort;
      if (!sortControl.dataset.initialized) {
        sortControl.addEventListener("change", () => {
          activeCalendarSort = sortControl.value === "latest" ? "latest" : "soonest";
          render(latestRenderArgs);
        });
        sortControl.dataset.initialized = "true";
      }
    }
    const visibleItems = allItems.filter((item) => {
      const memberNames = (item.assigned_user_ids || []).map((id) =>
        (snapshot.family?.members || []).find((member) => Number(member.id) === Number(id))?.display_name || ""
      ).join(" ");
      const searchable = [item.title, item.notes, item.item_type, memberNames].join(" ").toLocaleLowerCase("ru");
      if (searchTerm && !searchable.includes(searchTerm)) return false;
      if (activeItemTypeFilter === "events" && !["event", "meal"].includes(item.item_type)) return false;
      if (activeItemTypeFilter === "tasks" && item.item_type !== "task") return false;
      if (item.item_type !== "task" || activeTaskFilter === "all") return true;
      if (activeTaskFilter === "open") return !item.is_completed;
      if (activeTaskFilter === "overdue") return !item.is_completed && isOverdue(item);
      if (activeTaskFilter === "completed") return Boolean(item.is_completed);
      if (activeTaskFilter === "mine") return Number(item.created_by) === Number(snapshot.current_user_id);
      if (activeTaskFilter === "assigned") return (item.assigned_user_ids || []).some(
        (id) => Number(id) === Number(snapshot.current_user_id));
      if (activeTaskFilter.startsWith("member:")) {
        const memberId = Number(activeTaskFilter.slice(7));
        return (item.assigned_user_ids || []).some((id) => Number(id) === memberId);
      }
      return true;
    }).sort((a, b) => {
      const aTime = new Date(a.starts_at || a.due_at || "").getTime();
      const bTime = new Date(b.starts_at || b.due_at || "").getTime();
      const latest = activeCalendarSort === "latest";
      const safeA = Number.isFinite(aTime) ? aTime : (latest ? Number.NEGATIVE_INFINITY : Number.POSITIVE_INFINITY);
      const safeB = Number.isFinite(bTime) ? bTime : (latest ? Number.NEGATIVE_INFINITY : Number.POSITIVE_INFINITY);
      const timeOrder = latest ? safeB - safeA : safeA - safeB;
      return timeOrder || String(a.title || "").localeCompare(String(b.title || ""), "ru") ||
        Number(a.id || 0) - Number(b.id || 0);
    });
    const completeSelected = document.getElementById("calendar-task-complete-selected");
    const archiveSelected = document.getElementById("calendar-task-archive-selected");
    const rescheduleSelected = document.getElementById("calendar-task-reschedule-selected");
    const rescheduleDate = document.getElementById("calendar-task-reschedule-date");
    const selectedCount = document.getElementById("calendar-task-selected-count");
    const completeEventsSelected = document.getElementById("calendar-event-complete-selected");
    const deleteEventsSelected = document.getElementById("calendar-event-delete-selected");
    const selectedEventCount = document.getElementById("calendar-event-selected-count");
    const updateBatchControls = () => {
      const available = Array.from(selectedBatchTaskIds).filter((id) =>
        visibleItems.some((item) => item.item_type === "task" && Number(item.id) === id && !item.is_completed));
      selectedBatchTaskIds.clear();
      available.forEach((id) => selectedBatchTaskIds.add(id));
      const availableEvents = Array.from(selectedBatchEventIds).filter((id) =>
        visibleItems.some((item) => item.item_type === "event" && Number(item.id) === id && !item.is_completed));
      selectedBatchEventIds.clear();
      availableEvents.forEach((id) => selectedBatchEventIds.add(id));
      if (completeSelected) completeSelected.disabled = available.length === 0;
      if (archiveSelected) archiveSelected.disabled = available.length === 0;
      if (rescheduleSelected) rescheduleSelected.disabled = available.length === 0;
      if (selectedCount) selectedCount.textContent = available.length ? "Задачи: " + available.length : "";
      if (completeEventsSelected) completeEventsSelected.disabled = availableEvents.length === 0;
      if (deleteEventsSelected) deleteEventsSelected.disabled = availableEvents.length === 0;
      if (selectedEventCount) selectedEventCount.textContent = availableEvents.length ? "События: " + availableEvents.length : "";
    };
    if (completeSelected && !completeSelected.dataset.initialized) {
      completeSelected.addEventListener("click", async () => {
        const ids = Array.from(selectedBatchTaskIds);
        if (!ids.length) return;
        completeSelected.disabled = true;
        try {
          await latestRenderArgs.apiRequest("/api/v2/tasks/complete-batch", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ task_ids: ids, completed: true })
          });
          selectedBatchTaskIds.clear();
          await latestRenderArgs.refreshDashboard();
        } catch (error) {
          document.getElementById("dashboard-note").textContent = error.message;
          completeSelected.disabled = false;
        }
      });
      completeSelected.dataset.initialized = "true";
    }
    if (rescheduleSelected && !rescheduleSelected.dataset.initialized) {
      rescheduleSelected.addEventListener("click", async () => {
        const ids = Array.from(selectedBatchTaskIds);
        if (!ids.length || !rescheduleDate?.value) {
          if (rescheduleDate) rescheduleDate.focus();
          return;
        }
        const dueAt = new Date(rescheduleDate.value);
        if (!Number.isFinite(dueAt.getTime())) {
          rescheduleDate.focus();
          return;
        }
        rescheduleSelected.disabled = true;
        try {
          await latestRenderArgs.apiRequest("/api/v2/tasks/reschedule-batch", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ task_ids: ids, due_at: dueAt.toISOString() })
          });
          selectedBatchTaskIds.clear();
          rescheduleDate.value = "";
          await latestRenderArgs.refreshDashboard();
        } catch (error) {
          document.getElementById("dashboard-note").textContent = error.message;
          rescheduleSelected.disabled = false;
        }
      });
      rescheduleSelected.dataset.initialized = "true";
    }
    if (archiveSelected && !archiveSelected.dataset.initialized) {
      archiveSelected.addEventListener("click", async () => {
        const ids = Array.from(selectedBatchTaskIds);
        if (!ids.length) return;
        archiveSelected.disabled = true;
        try {
          await latestRenderArgs.apiRequest("/api/v2/tasks/archive-batch", {
            method: "POST", headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ task_ids: ids })
          });
          selectedBatchTaskIds.clear();
          await latestRenderArgs.refreshDashboard();
        } catch (error) {
          document.getElementById("dashboard-note").textContent = error.message;
          archiveSelected.disabled = false;
        }
      });
      archiveSelected.dataset.initialized = "true";
    }
    if (completeEventsSelected && !completeEventsSelected.dataset.initialized) {
      completeEventsSelected.addEventListener("click", async () => {
        const ids = Array.from(selectedBatchEventIds);
        if (!ids.length) return;
        completeEventsSelected.disabled = true;
        try {
          await latestRenderArgs.apiRequest("/api/v2/calendar/events/complete-batch", {
            method: "POST", headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ event_ids: ids })
          });
          selectedBatchEventIds.clear();
          await latestRenderArgs.refreshDashboard();
        } catch (error) {
          document.getElementById("dashboard-note").textContent = error.message;
          completeEventsSelected.disabled = false;
        }
      });
      completeEventsSelected.dataset.initialized = "true";
    }
    if (deleteEventsSelected && !deleteEventsSelected.dataset.initialized) {
      deleteEventsSelected.addEventListener("click", async () => {
        const ids = Array.from(selectedBatchEventIds);
        if (!ids.length || !window.confirm("Удалить выбранные события? Это действие нельзя отменить.")) return;
        deleteEventsSelected.disabled = true;
        try {
          await latestRenderArgs.apiRequest("/api/v2/calendar/events/delete-batch", {
            method: "POST", headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ event_ids: ids })
          });
          selectedBatchEventIds.clear();
          await latestRenderArgs.refreshDashboard();
        } catch (error) {
          document.getElementById("dashboard-note").textContent = error.message;
          deleteEventsSelected.disabled = false;
        }
      });
      deleteEventsSelected.dataset.initialized = "true";
    }
    if (!visibleItems.length) {
      const empty = document.createElement("p");
      empty.className = "fc-list-empty";
      empty.textContent = "По этому фильтру задач нет.";
      list.append(empty);
      updateBatchControls();
      return;
    }

    let previousCalendarDay = null;
    visibleItems.forEach((item) => {
      const dayValue = item.starts_at || item.due_at;
      const calendarDay = dayValue ? new Date(dayValue).toLocaleDateString("ru-RU", {
        day: "numeric", month: "long", year: "numeric"
      }) : "Без даты";
      if (calendarDay !== previousCalendarDay) {
        const heading = document.createElement("div");
        heading.className = "fc-calendar-day-heading";
        heading.textContent = calendarDay;
        list.append(heading);
        previousCalendarDay = calendarDay;
      }
      const row = document.createElement("div");
      row.className = "fc-event-row" + (item.item_type === "task" ? " fc-agenda-task" : "");
      if (item.item_type === "task" && item.parent_task_id) row.classList.add("fc-agenda-subtask");
      const title = document.createElement("strong");
      const date = document.createElement("span");
      if (item.item_type === "task") {
        const overdue = isOverdue(item);
        if (overdue) row.classList.add("fc-agenda-overdue");
        title.textContent = item.title + (item.is_completed ? " · выполнено" : overdue ? " · просрочено" : " · задача");
        if (item.subtask_count) {
          title.textContent += " · Подзадачи " + item.completed_subtask_count + "/" + item.subtask_count;
        }
        date.textContent = (item.starts_at ? formatDate(item.starts_at) : "Без срока") +
          (item.repeat_interval !== "once" ? " · повторяется" : "");
        const memberNames = new Map((snapshot.family?.members || []).map((member) =>
          [Number(member.id), member.display_name]));
        const assignedNames = (item.assigned_user_ids || [])
          .map((id) => memberNames.get(Number(id))).filter(Boolean);
        if (assignedNames.length) date.textContent += " · Исполнители: " + assignedNames.join(", ");
        row.append(title, date);

        if (!item.is_completed) {
          const selectLabel = document.createElement("label");
          selectLabel.className = "fc-task-select";
          const selectTask = document.createElement("input");
          selectTask.type = "checkbox";
          selectTask.checked = selectedBatchTaskIds.has(Number(item.id));
          selectTask.setAttribute("aria-label", "Выбрать задачу " + item.title);
          selectTask.addEventListener("change", () => {
            if (selectTask.checked) selectedBatchTaskIds.add(Number(item.id));
            else selectedBatchTaskIds.delete(Number(item.id));
            updateBatchControls();
          });
          selectLabel.append(selectTask, document.createTextNode(" Выбрать"));
          row.append(selectLabel);
          const done = document.createElement("button");
          done.type = "button";
          done.className = "fc-text-button";
          done.textContent = "Готово";
          done.addEventListener("click", async () => {
            done.disabled = true;
            try {
              await apiRequest("/api/v2/tasks/" + item.id, {
                method: "PATCH",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ is_completed: true })
              });
              await refreshDashboard();
            } catch (error) {
              document.getElementById("dashboard-note").textContent = error.message;
              done.disabled = false;
            }
          });
          row.append(done);
        } else if (item.repeat_interval === "once") {
          const restore = document.createElement("button");
          restore.type = "button";
          restore.className = "fc-text-button";
          restore.textContent = "Вернуть";
          restore.setAttribute("aria-label", "Вернуть задачу в работу: " + item.title);
          restore.addEventListener("click", async () => {
            restore.disabled = true;
            try {
              await apiRequest("/api/v2/tasks/" + item.id, {
                method: "PATCH",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ is_completed: false })
              });
              await refreshDashboard();
            } catch (error) {
              document.getElementById("dashboard-note").textContent = error.message;
              restore.disabled = false;
            }
          });
          row.append(restore);
        }

        if (item.created_by === snapshot.current_user_id) {
          const duplicateTask = document.createElement("button");
          duplicateTask.type = "button";
          duplicateTask.className = "fc-text-button";
          duplicateTask.textContent = "Копировать";
          duplicateTask.setAttribute("aria-label", "Создать копию задачи: " + item.title);
          duplicateTask.addEventListener("click", async () => {
            duplicateTask.disabled = true;
            try {
              await apiRequest("/api/v2/tasks/" + item.id + "/duplicate", { method: "POST" });
              await refreshDashboard();
            } catch (error) {
              document.getElementById("dashboard-note").textContent = error.message;
              duplicateTask.disabled = false;
            }
          });
          row.append(duplicateTask);
        }

        if (item.parent_task_id) {
          const parentLabel = document.createElement("span");
          parentLabel.className = "fc-subtask-parent-label";
          parentLabel.textContent = "Подзадача";
          row.append(parentLabel);
        }
        if (!item.parent_task_id && (item.is_shared || item.created_by === snapshot.current_user_id)) {
          const addChild = document.createElement("button");
          addChild.type = "button";
          addChild.className = "fc-text-button";
          addChild.textContent = "＋ Подзадача";
          addChild.addEventListener("click", () => {
            const form = document.createElement("form");
            form.className = "fc-meal-form fc-subtask-form";
            const titleInput = document.createElement("input");
            titleInput.type = "text";
            titleInput.name = "title";
            titleInput.maxLength = 200;
            titleInput.required = true;
            titleInput.placeholder = "Название подзадачи";
            titleInput.setAttribute("aria-label", "Название подзадачи");
            const notesInput = document.createElement("textarea");
            notesInput.name = "notes";
            notesInput.rows = 2;
            notesInput.maxLength = 4000;
            notesInput.placeholder = "Описание (необязательно)";
            notesInput.setAttribute("aria-label", "Описание подзадачи");
            const dueInput = document.createElement("input");
            dueInput.type = "datetime-local";
            dueInput.name = "due_at";
            dueInput.setAttribute("aria-label", "Срок подзадачи");
            const saveChild = document.createElement("button");
            saveChild.type = "submit";
            saveChild.className = "fc-small-button";
            saveChild.textContent = "Добавить";
            form.append(titleInput, notesInput, dueInput, saveChild);
            addChild.replaceWith(form);
            titleInput.focus();
            form.addEventListener("submit", async (event) => {
              event.preventDefault();
              if (!titleInput.value.trim()) {
                titleInput.focus();
                return;
              }
              saveChild.disabled = true;
              try {
                await apiRequest("/api/v2/tasks", {
                  method: "POST",
                  headers: { "Content-Type": "application/json" },
                  body: JSON.stringify({
                    title: titleInput.value.trim(),
                    notes: notesInput.value,
                    due_at: dueInput.value || null,
                    is_shared: Boolean(item.is_shared),
                    parent_task_id: item.id
                  })
                });
                await refreshDashboard();
              } catch (error) {
                document.getElementById("dashboard-note").textContent = error.message;
                saveChild.disabled = false;
              }
            });
          });
          row.append(addChild);
        }

        if (item.created_by === snapshot.current_user_id || (item.is_shared && snapshot.family?.is_admin)) {
          const editor = document.createElement("details");
          editor.className = "fc-task-editor";
          const summary = document.createElement("summary");
          summary.textContent = "Изменить";
          const form = document.createElement("form");
          form.className = "fc-meal-form";
          const makeInput = (name, type, value, labelText) => {
            const input = document.createElement("input");
            input.name = name;
            input.type = type;
            input.value = value || "";
            input.setAttribute("aria-label", labelText);
            if (type === "text") input.maxLength = name === "title" ? 200 : 4000;
            return input;
          };
          const titleInput = makeInput("title", "text", item.title, "Название задачи");
          const notesInput = document.createElement("textarea");
          notesInput.name = "notes";
          notesInput.rows = 2;
          notesInput.maxLength = 4000;
          notesInput.value = item.notes || "";
          notesInput.placeholder = "Описание (необязательно)";
          const due = item.due_at ? new Date(item.due_at) : null;
          const dueValue = due ? new Date(due.getTime() - due.getTimezoneOffset() * 60000).toISOString().slice(0, 16) : "";
          const dueInput = makeInput("due_at", "datetime-local", dueValue, "Срок задачи");
          const repeat = document.createElement("select");
          repeat.name = "repeat_interval";
          repeat.setAttribute("aria-label", "Повторение задачи");
          [["once","Без повтора"],["daily","Каждый день"],["weekly","Каждую неделю"],
           ["monthly","Каждый месяц"],["3months","Раз в 3 месяца"],["6months","Раз в 6 месяцев"],
           ["yearly","Каждый год"],["custom","В свою дату"]].forEach(([value,label]) => {
            const option = document.createElement("option");
            option.value = value;
            option.textContent = label;
            repeat.append(option);
          });
          repeat.value = item.repeat_interval || "once";
          const custom = makeInput("custom_next_at", "datetime-local", item.custom_next_at ?
            new Date(new Date(item.custom_next_at).getTime() - new Date(item.custom_next_at).getTimezoneOffset() * 60000).toISOString().slice(0,16) : "",
            "Следующая дата произвольного повтора");
          const sharedLabel = document.createElement("label");
          sharedLabel.className = "fc-check-line";
          const shared = document.createElement("input");
          shared.type = "checkbox";
          shared.name = "is_shared";
          shared.checked = Boolean(item.is_shared);
          sharedLabel.append(shared, document.createTextNode(" Видно всей семье"));
          const assignees = document.createElement("fieldset");
          assignees.className = "fc-task-assignees";
          const assigneesLegend = document.createElement("legend");
          assigneesLegend.textContent = "Исполнители";
          assignees.append(assigneesLegend);
          const selectedAssignees = new Set((item.assigned_user_ids || []).map(Number));
          const syncAssigneeAvailability = () => {
            assignees.querySelectorAll('input[name="assigned_user_ids"]').forEach((input) => {
              input.disabled = !shared.checked && Number(input.value) !== Number(snapshot.current_user_id);
              if (input.disabled) input.checked = false;
            });
          };
          (snapshot.family?.members || []).forEach((member) => {
            const memberLabel = document.createElement("label");
            memberLabel.className = "fc-check-line";
            const checkbox = document.createElement("input");
            checkbox.type = "checkbox";
            checkbox.name = "assigned_user_ids";
            checkbox.value = String(member.id);
            checkbox.checked = selectedAssignees.has(Number(member.id));
            memberLabel.append(checkbox, document.createTextNode(" " + member.display_name));
            assignees.append(memberLabel);
          });
          const save = document.createElement("button");
          save.type = "submit";
          save.className = "fc-small-button";
          save.textContent = "Сохранить задачу";
          const archive = document.createElement("button");
          archive.type = "button";
          archive.className = "fc-small-button";
          archive.textContent = "В архив";
          archive.addEventListener("click", async () => {
            if (!window.confirm("Переместить задачу в архив?")) return;
            archive.disabled = true;
            try {
              await apiRequest("/api/v2/tasks/" + item.id, {
                method: "PATCH", headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ is_archived: true })
              });
              await refreshDashboard();
            } catch (error) {
              document.getElementById("dashboard-note").textContent = error.message;
              archive.disabled = false;
            }
          });
          const series = document.createElement("button");
          series.type = "button";
          series.className = "fc-small-button";
          series.textContent = "Архивировать открытые повторы";
          series.hidden = !item.recurrence_root_id && item.repeat_interval === "once";
          series.addEventListener("click", async () => {
            if (!window.confirm("Архивировать все незавершённые задачи этой серии? История выполнения сохранится.")) return;
            series.disabled = true;
            try {
              await apiRequest("/api/v2/tasks/" + item.id + "/series/archive", { method: "POST" });
              await refreshDashboard();
            } catch (error) {
              document.getElementById("dashboard-note").textContent = error.message;
              series.disabled = false;
            }
          });
          shared.addEventListener("change", syncAssigneeAvailability);
          syncAssigneeAvailability();
          form.append(titleInput, notesInput, dueInput, repeat, custom, sharedLabel, assignees, save, archive, series);
          form.addEventListener("submit", async (event) => {
            event.preventDefault();
            if (!titleInput.value.trim()) {
              titleInput.focus();
              return;
            }
            if (repeat.value !== "once" && !dueInput.value) {
              dueInput.focus();
              document.getElementById("dashboard-note").textContent = "Для повторяющейся задачи укажите срок.";
              return;
            }
            if (repeat.value === "custom" && !custom.value) {
              custom.focus();
              document.getElementById("dashboard-note").textContent = "Укажите следующую дату повтора.";
              return;
            }
            save.disabled = true;
            try {
              const payload = {
                title: titleInput.value.trim(),
                notes: notesInput.value,
                due_at: dueInput.value || null,
                repeat_interval: repeat.value,
                custom_next_at: repeat.value === "custom" ? custom.value : null,
                is_shared: shared.checked,
                assigned_user_ids: Array.from(form.querySelectorAll('input[name="assigned_user_ids"]:checked'))
                  .map((input) => Number(input.value))
              };
              await apiRequest("/api/v2/tasks/" + item.id, {
                method: "PATCH", headers: { "Content-Type": "application/json" },
                body: JSON.stringify(payload)
              });
              await refreshDashboard();
            } catch (error) {
              document.getElementById("dashboard-note").textContent = error.message;
              save.disabled = false;
            }
          });
          editor.append(summary, form);
          row.append(editor);
        }
        list.append(row);
        return;
      }

      title.textContent = item.title + (item.item_type === "meal" ? " · " + item.notes : item.is_completed ? " · выполнено" : "");
      date.textContent = item.all_day
        ? formatDay(item.starts_at) + (item.ends_at ? " — " + formatDay(item.ends_at) : " · весь день")
        : formatDate(item.starts_at) + (item.ends_at ? " — " + formatDate(item.ends_at) : "");
      if (item.repeat_interval !== "once") date.textContent += " · повторяется";
      row.append(title, date);
      if (item.item_type === "meal") { list.append(row); return; }
      const duplicateEvent = document.createElement("button");
      duplicateEvent.type = "button";
      duplicateEvent.className = "fc-text-button";
      duplicateEvent.textContent = "Дублировать";
      duplicateEvent.setAttribute("aria-label", "Дублировать событие: " + item.title);
      duplicateEvent.addEventListener("click", async () => {
        duplicateEvent.disabled = true;
        try {
          await apiRequest("/api/v2/calendar/events/" + item.id + "/duplicate", { method: "POST" });
          await refreshDashboard();
        } catch (error) {
          document.getElementById("dashboard-note").textContent = error.message;
          duplicateEvent.disabled = false;
        }
      });
      row.append(duplicateEvent);
      if (item.repeat_interval !== "once" || item.recurrence_root_id) {
        const history = document.createElement("details");
        const historySummary = document.createElement("summary");
        historySummary.textContent = "Серия и история";
        const historyList = document.createElement("div");
        history.append(historySummary, historyList);
        history.addEventListener("toggle", async () => {
          if (!history.open || history.dataset.loaded === "true") return;
          history.dataset.loaded = "true";
          try {
            const result = await apiRequest("/api/v2/calendar/events/" + item.id + "/series");
            (result.items || []).forEach(occurrence => {
              const line = document.createElement("p");
              line.textContent = formatDate(occurrence.starts_at) + " · " + occurrence.title +
                (occurrence.is_completed ? " · выполнено" : " · запланировано");
              historyList.append(line);
            });
          } catch (error) {
            history.dataset.loaded = "false";
            const line = document.createElement("p"); line.textContent = error.message; historyList.append(line);
          }
        });
        row.append(history);
      }
      if (!item.is_completed) {
        const selectLabel = document.createElement("label");
        selectLabel.className = "fc-task-select";
        const selectEvent = document.createElement("input");
        selectEvent.type = "checkbox";
        selectEvent.checked = selectedBatchEventIds.has(Number(item.id));
        selectEvent.setAttribute("aria-label", "Выбрать событие " + item.title);
        selectEvent.addEventListener("change", () => {
          if (selectEvent.checked) selectedBatchEventIds.add(Number(item.id));
          else selectedBatchEventIds.delete(Number(item.id));
          updateBatchControls();
        });
        selectLabel.append(selectEvent, document.createTextNode(" Выбрать"));
        row.append(selectLabel);
        const done = document.createElement("button");
        done.type = "button";
        done.className = "fc-text-button";
        done.textContent = "Готово";
        done.addEventListener("click", async () => {
          done.disabled = true;
          try {
            await apiRequest("/api/v2/calendar/events/" + item.id + "/complete", { method: "POST" });
            await refreshDashboard();
          } catch (error) {
            document.getElementById("dashboard-note").textContent = error.message;
            done.disabled = false;
          }
        });
        row.append(done);
      }
      if (item.created_by === snapshot.current_user_id) {
        const edit = document.createElement("button");
        edit.type = "button";
        edit.className = "fc-text-button";
        edit.textContent = "Изменить";
        edit.addEventListener("click", async () => {
          const nextTitle = window.prompt("Название события", item.title);
          if (nextTitle === null) return;
          const currentLocal = new Date(item.starts_at);
          const localValue = new Date(currentLocal.getTime() - currentLocal.getTimezoneOffset() * 60000)
            .toISOString().slice(0, 16);
          const nextDate = window.prompt("Дата и время (ГГГГ-ММ-ДДTчч:мм)", localValue);
          if (nextDate === null) return;
          let scope = "single";
          if (item.repeat_interval !== "once" || item.recurrence_root_id) {
            const choice = window.prompt("Применить изменения: 1 — только это событие, 2 — это и следующие, 3 — вся серия", "2");
            if (choice === null) return;
            scope = ({ "1": "single", "2": "following", "3": "all" })[choice];
            if (!scope) { document.getElementById("dashboard-note").textContent = "Выберите 1, 2 или 3."; return; }
          }
          edit.disabled = true;
          try {
            await apiRequest("/api/v2/calendar/events/" + item.id + "?scope=" + scope, {
              method: "PATCH",
              headers: { "Content-Type": "application/json" },
              body: JSON.stringify({ title: nextTitle, starts_at: nextDate })
            });
            await refreshDashboard();
          } catch (error) {
            document.getElementById("dashboard-note").textContent = error.message;
            edit.disabled = false;
          }
        });
        row.append(edit);

        const remove = document.createElement("button");
        remove.type = "button";
        remove.className = "fc-text-button";
        remove.textContent = "Удалить";
        remove.addEventListener("click", async () => {
          let scope = "single";
          if (item.repeat_interval !== "once" || item.recurrence_root_id) {
            const choice = window.prompt("Удалить: 1 — только это событие, 2 — это и следующие, 3 — всю серию", "1");
            if (choice === null) return;
            scope = ({ "1": "single", "2": "following", "3": "all" })[choice];
            if (!scope) { document.getElementById("dashboard-note").textContent = "Выберите 1, 2 или 3."; return; }
          } else if (!window.confirm("Удалить событие «" + item.title + "»?")) return;
          remove.disabled = true;
          try {
            await apiRequest("/api/v2/calendar/events/" + item.id + "?scope=" + scope, { method: "DELETE" });
            await refreshDashboard();
          } catch (error) {
            document.getElementById("dashboard-note").textContent = error.message;
            remove.disabled = false;
          }
        });
        row.append(remove);
      }
      list.append(row);
    });
    updateBatchControls();
  };

  window.FamilyCenterCalendar = { render };
})();
