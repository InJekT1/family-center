(() => {
  const formatDate = (value) => new Date(value).toLocaleString("ru-RU", {
    day: "numeric", month: "short", hour: "2-digit", minute: "2-digit"
  });

  const render = ({ snapshot, apiRequest, refreshDashboard }) => {
    const list = document.getElementById("calendar-list");
    if (!list) return;
    list.replaceChildren();
    const items = snapshot.calendar_agenda?.items ||
      (snapshot.calendar_events || []).map((event) => ({ ...event, item_type: "event" }));
    if (!items.length) {
      const empty = document.createElement("p");
      empty.className = "fc-list-empty";
      empty.textContent = "Ближайших событий и задач пока нет.";
      list.append(empty);
      return;
    }

    items.slice(0, 8).forEach((item) => {
      const row = document.createElement("div");
      row.className = "fc-event-row" + (item.item_type === "task" ? " fc-agenda-task" : "");
      const title = document.createElement("strong");
      const date = document.createElement("span");
      if (item.item_type === "task") {
        title.textContent = item.title + (item.is_completed ? " · выполнено" : " · задача");
        date.textContent = formatDate(item.starts_at);
        row.append(title, date);
        if (!item.is_completed) {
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
        }
        list.append(row);
        return;
      }

      title.textContent = item.title + (item.is_completed ? " · выполнено" : "");
      date.textContent = formatDate(item.starts_at) +
        (item.repeat_interval !== "once" ? " · повторяется" : "");
      row.append(title, date);
      if (!item.is_completed) {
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
          edit.disabled = true;
          try {
            await apiRequest("/api/v2/calendar/events/" + item.id, {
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
          if (!window.confirm("Удалить событие «" + item.title + "»?")) return;
          remove.disabled = true;
          try {
            await apiRequest("/api/v2/calendar/events/" + item.id, { method: "DELETE" });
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
  };

  window.FamilyCenterCalendar = { render };
})();
