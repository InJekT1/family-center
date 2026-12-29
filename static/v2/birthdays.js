(() => {
  let showAllBirthdays = false;
  let birthdaySearch = "";
  let birthdayHorizon = "30";
  let lastSnapshot = null;
  let lastContext = null;
  const renderBirthdays = (snapshot, context = {}) => {
    lastSnapshot = snapshot;
    lastContext = context;
    const { apiRequest, showDashboard } = context;
    const birthdaysList = document.getElementById("birthdays-list");
    // The birthdays renderer may be invoked on a page/layout where the widget is absent.
    // Do not let an optional dashboard section interrupt the rest of app initialization.
    if (!birthdaysList) return;
    birthdaysList.replaceChildren();
    const birthdays = snapshot.birthdays?.items || [];
    const search = document.getElementById("birthdays-search");
    if (search && !search.dataset.initialized) {
      search.addEventListener("input", () => {
        birthdaySearch = search.value.trim().toLocaleLowerCase("ru");
        showAllBirthdays = true;
        renderBirthdays(lastSnapshot, lastContext);
      });
      search.addEventListener("keydown", (event) => {
        if (event.key !== "Escape" || !search.value) return;
        search.value = "";
        birthdaySearch = "";
        showAllBirthdays = false;
        renderBirthdays(lastSnapshot, lastContext);
      });
      search.dataset.initialized = "true";
    }
    if (search) search.value = birthdaySearch;
    const horizon = document.getElementById("birthdays-horizon");
    if (horizon && !horizon.dataset.initialized) {
      horizon.value = birthdayHorizon;
      horizon.addEventListener("change", () => { birthdayHorizon = horizon.value; showAllBirthdays = false; renderBirthdays(lastSnapshot, lastContext); });
      horizon.dataset.initialized = "true";
    }
    if (horizon) horizon.value = birthdayHorizon;
    const resetFilters = document.getElementById("birthdays-filter-reset");
    if (resetFilters && !resetFilters.dataset.initialized) {
      resetFilters.addEventListener("click", () => {
        birthdaySearch = "";
        birthdayHorizon = "30";
        showAllBirthdays = false;
        if (search) search.value = "";
        if (horizon) horizon.value = birthdayHorizon;
        renderBirthdays(lastSnapshot, lastContext);
      });
      resetFilters.dataset.initialized = "true";
    }
    const filteredBirthdays = birthdays.filter((item) =>
      [item.person_name, item.gift_ideas].join(" ").toLocaleLowerCase("ru").includes(birthdaySearch) &&
      (birthdayHorizon === "all" || Number(item.days_until) <= Number(birthdayHorizon)))
      .sort((a, b) => Number(a.days_until) - Number(b.days_until) ||
        String(a.person_name || "").localeCompare(String(b.person_name || ""), "ru"));
    if (!filteredBirthdays.length) {
      const empty = document.createElement("p");
      empty.className = "fc-list-empty";
      empty.textContent = birthdaySearch ? "Совпадений не найдено." : (birthdayHorizon === "all" ? "Пока нет дней рождения." : "В выбранный период дней рождения нет.");
      birthdaysList.append(empty);
    }
    const toggle = document.getElementById("birthdays-toggle");
    if (toggle) {
      toggle.hidden = filteredBirthdays.length <= 8;
      toggle.textContent = showAllBirthdays ? "Свернуть список" : "Показать все (" + filteredBirthdays.length + ")";
      if (!toggle.dataset.initialized) {
        toggle.addEventListener("click", () => {
          showAllBirthdays = !showAllBirthdays;
          renderBirthdays(lastSnapshot, lastContext);
        });
        toggle.dataset.initialized = "true";
      }
    }
    (showAllBirthdays ? filteredBirthdays : filteredBirthdays.slice(0, 8)).forEach((item) => {
      const row = document.createElement("div");
      row.className = "fc-birthday-row";
      const copy = document.createElement("div");
      copy.className = "fc-birthday-copy";
      const name = document.createElement("strong");
      name.textContent = item.person_name;
      const date = document.createElement("small");
      date.textContent = new Date(item.next_date + "T12:00:00").toLocaleDateString("ru-RU", {
        day: "numeric", month: "long"
      });
      copy.append(name, date);
      if (item.gift_ideas) {
        const gifts = document.createElement("small");
        gifts.textContent = "Идеи подарков: " + item.gift_ideas;
        copy.append(gifts);
      }
      const actions = document.createElement("div");
      actions.className = "fc-birthday-actions";
      if (item.is_owner || snapshot.family?.is_admin) {
        const edit = document.createElement("button");
        edit.type = "button";
        edit.className = "fc-small-button";
        edit.textContent = "Изменить";
        edit.addEventListener("click", () => {
          const form = document.getElementById("birthday-form");
          form.elements.birthday_id.value = item.id;
          form.elements.person_name.value = item.person_name;
          form.elements.birth_date.value = item.birth_date;
          form.elements.gift_ideas.value = item.gift_ideas || "";
          form.elements.is_shared.checked = Boolean(item.is_shared);
          form.closest("details").open = true;
          form.querySelector("button[type=submit]").textContent = "Сохранить изменения";
        });
        const remove = document.createElement("button");
        remove.type = "button";
        remove.className = "fc-small-button";
        remove.textContent = "Удалить";
        remove.addEventListener("click", async () => {
          remove.disabled = true;
          try {
            await apiRequest("/api/v2/birthdays/" + item.id, { method: "DELETE" });
            await showDashboard();
          } catch (error) {
            document.getElementById("dashboard-note").textContent = error.message;
            remove.disabled = false;
          }
        });
        actions.append(edit, remove);
      }
      const countdown = document.createElement("span");
      countdown.className = "fc-birthday-count";
      countdown.textContent = item.days_until === 0 ? "Сегодня" : "через " + item.days_until + " дн.";
      row.append(copy, countdown, actions);
      birthdaysList.append(row);
    });
  };
  window.FCV2Birthdays = { render: renderBirthdays };
})();
