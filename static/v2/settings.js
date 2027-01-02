(() => {
  window.FamilyCenterSettings = {
    init({ apiRequest, refreshDashboard, root }) {
  const loadAuthSessions = async () => {
    const list = document.getElementById("auth-sessions-list");
    const revoke = document.getElementById("auth-revoke-other-sessions");
    if (!list) return;
    try {
      const result = await apiRequest("/api/v2/auth/sessions");
      const sessions = result.items || [];
      list.replaceChildren();
      sessions.forEach((session) => {
        const row = document.createElement("div");
        row.className = "fc-finance-row";
        const copy = document.createElement("span");
        const title = document.createElement("strong");
        title.textContent = session.is_current ? "Это устройство · текущий сеанс" : "Другой сеанс";
        const meta = document.createElement("small");
        const created = new Date(session.created_at);
        const expires = new Date(session.expires_at);
        meta.textContent = "Вход: " + (Number.isNaN(created.getTime()) ? "—" : created.toLocaleString("ru-RU")) +
          " · истекает: " + (Number.isNaN(expires.getTime()) ? "—" : expires.toLocaleString("ru-RU"));
        copy.append(title, meta);
        row.append(copy);
        list.append(row);
      });
      if (!sessions.length) {
        const empty = document.createElement("p");
        empty.className = "fc-list-empty";
        empty.textContent = "Активных сеансов не найдено.";
        list.append(empty);
      }
      if (revoke) revoke.hidden = sessions.filter((item) => !item.is_current).length === 0;
    } catch (error) {
      list.replaceChildren();
      const note = document.createElement("p");
      note.className = "fc-list-empty";
      note.textContent = "Не удалось загрузить сеансы: " + error.message;
      list.append(note);
      if (revoke) revoke.hidden = true;
    }
  };


  document.getElementById("settings-period-archive")?.addEventListener("click", () => {
    window.dispatchEvent(new CustomEvent("fc-v2-open-period-archive"));
  });
  const workspacePermissionFields = [
    ["can_shopping", "Покупки"], ["can_recipes", "Рецепты"],
    ["can_finance", "Финансы"], ["can_tasks", "Дела и календарь"],
    ["can_auto", "Автомобиль"], ["can_home", "Дом и вещи"],
    ["can_health", "Здоровье"], ["can_chat", "Чат"]
  ];

  const loadWorkspaceAccess = async () => {
    const list = document.getElementById("workspace-access-members");
    if (!list) return;
    try {
      const result = await apiRequest("/api/v2/workspaces");
      const accessDetails = document.getElementById("workspace-access-details");
      if (accessDetails) {
        const deniedBySelectedWorkspace = accessDetails.dataset.workspaceAccessHidden === "true";
        accessDetails.hidden = result.can_manage === false || deniedBySelectedWorkspace;
      }
      list.replaceChildren();
      (result.members || []).forEach((member) => {
        const row = document.createElement("section");
        row.className = "fc-data-row";
        const heading = document.createElement("strong");
        heading.textContent = (member.display_name || member.username) + " · @" + member.username;
        row.append(heading);
        if (!member.is_active) {
          const status = document.createElement("p");
          status.className = "fc-form-hint";
          status.textContent = "Доступ отозван. Сохранение прав повторно откроет доступ этому участнику.";
          status.setAttribute("role", "status");
          row.append(status);
        }
        const permissions = document.createElement("div");
        permissions.className = "fc-settings-checks";
        workspacePermissionFields.forEach(([field, label]) => {
          const wrapper = document.createElement("label");
          wrapper.className = "fc-check-line";
          const checkbox = document.createElement("input");
          checkbox.type = "checkbox"; checkbox.name = field;
          checkbox.checked = Boolean(member[field]);
          wrapper.append(checkbox, document.createTextNode(label));
          permissions.append(wrapper);
        });
        row.append(permissions);
        const actions = document.createElement("div");
        actions.className = "fc-inline-actions";
        const save = document.createElement("button");
        save.type = "button"; save.className = "fc-small-button";
        save.textContent = member.is_active ? "Сохранить права" : "Сохранить и восстановить доступ";
        save.addEventListener("click", async () => {
          save.disabled = true;
          const payload = {};
          workspacePermissionFields.forEach(([field]) => {
            payload[field] = Boolean(permissions.querySelector('[name="' + field + '"]').checked);
          });
          try {
            await apiRequest("/api/v2/workspaces/access/" + member.member_id, {
              method: "PATCH", headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload)
            });
            document.getElementById("dashboard-note").textContent = workspacePermissionFields.some(([field]) => payload[field])
              ? "Права доступа обновлены."
              : "Доступ закрыт: все разделы отключены.";
            await loadWorkspaceAccess();
            document.dispatchEvent(new Event("fc-workspace-access-changed"));
          } catch (error) {
            document.getElementById("dashboard-note").textContent = error.message;
            save.disabled = false;
          }
        });
        const revoke = document.createElement("button");
        revoke.type = "button"; revoke.className = "fc-small-button"; revoke.textContent = "Отозвать доступ";
        revoke.hidden = !member.is_active;
        revoke.addEventListener("click", async () => {
          if (!window.confirm("Полностью отозвать доступ пользователя «" + member.username + "» к вашему пространству?")) return;
          revoke.disabled = true;
          try {
            await apiRequest("/api/v2/workspaces/access/" + member.member_id, { method: "DELETE" });
            await loadWorkspaceAccess();
            document.dispatchEvent(new Event("fc-workspace-access-changed"));
            document.getElementById("dashboard-note").textContent = "Доступ отозван.";
          } catch (error) {
            document.getElementById("dashboard-note").textContent = error.message;
            revoke.disabled = false;
          }
        });
        actions.append(save, revoke);
        row.append(actions);
        list.append(row);
      });
      if (!(result.members || []).length) {
        const empty = document.createElement("p");
        empty.className = "fc-list-empty";
        empty.textContent = "Пока никто не приглашён в ваше пространство.";
        list.append(empty);
      }
    } catch (error) {
      list.replaceChildren();
      const note = document.createElement("p");
      note.className = "fc-list-empty";
      note.textContent = "Не удалось загрузить доступы: " + error.message;
      list.append(note);
    }
  };

  const loadSettings = async () => {
    const profile = await apiRequest("/api/v2/profile");
    const profileForm = document.getElementById("profile-form");
    ["display_name", "birth_date", "gender", "theme"].forEach((key) => {
      if (profileForm.elements[key]) profileForm.elements[key].value = profile[key] || "";
    });
    if (profileForm.elements.weather_city) profileForm.elements.weather_city.value = profile.weather_city || "Москва";
    if (profileForm.elements.weather_lat) profileForm.elements.weather_lat.value = profile.weather_lat ?? "";
    if (profileForm.elements.weather_lon) profileForm.elements.weather_lon.value = profile.weather_lon ?? "";
    if (profileForm.elements.weather_alerts_enabled) profileForm.elements.weather_alerts_enabled.checked = profile.weather_alerts_enabled !== false;
    Object.entries(profile.module_visibility || {}).forEach(([key, value]) => {
      if (profileForm.elements[key]) profileForm.elements[key].checked = Boolean(value);
    });
    const sectionVisibility = {
      show_tasks: ["today-todos-card", "today-quick-task"],
      show_budget: "finance-card",
      show_shopping: "shopping-card",
      show_recipes: "meals-card",
      show_health: ["health-card", "medication-card"],
      show_bdays: "birthdays-card",
      show_storage: "storage-card",
      show_auto: "vehicle-card",
      show_chat: "family-chat-card",
      show_statuses: "family-status-card",
      show_english: "english-card"
    };
    Object.entries(sectionVisibility).forEach(([flag, id]) => {
      const ids = Array.isArray(id) ? id : [id];
      ids.forEach((sectionId) => {
        const section = document.getElementById(sectionId);
        if (section) section.hidden = !Boolean(profile.module_visibility?.[flag]);
      });
    });
    root.dataset.theme = profile.theme || "dark";
    try { window.localStorage.setItem("fc-v2-theme", root.dataset.theme); } catch (_) {}

    const notificationForm = document.getElementById("notification-form");
    notificationForm.elements.push_enabled.checked = Boolean(profile.notifications?.push_enabled);
    let muteMinutes = 0;
    if (profile.notifications?.mute_until) {
      const remaining = Math.ceil((Date.parse(profile.notifications.mute_until) - Date.now()) / 60000);
      if (remaining > 0) {
        muteMinutes = [30, 60, 180, 480, 1440].find((item) => item >= remaining) || 1440;
      }
    }
    notificationForm.elements.mute_minutes.value = String(muteMinutes);
    const categoryForm = document.getElementById("notification-categories-form");
    if (categoryForm) {
      try {
        const preferenceData = await apiRequest("/api/v2/profile/notification-preferences");
        Object.entries(preferenceData.categories || {}).forEach(([key, enabled]) => {
          if (categoryForm.elements[key]) categoryForm.elements[key].checked = Boolean(enabled);
        });
      } catch (error) {
        const categoryNote = document.getElementById("notification-categories-note");
        if (categoryNote) categoryNote.textContent = "Не удалось загрузить категории: " + error.message;
      }
    }

    const familyForm = document.getElementById("family-form");
    const joinForm = document.getElementById("family-join-form");
    const createForm = document.getElementById("family-create-form");
    const inviteAdmin = document.getElementById("family-invite-admin");
    const membersList = document.getElementById("family-members");
    const familyDetails = document.getElementById("family-settings-details");
    if (familyDetails) familyDetails.hidden = true;
    try {
      const family = await apiRequest("/api/v2/family");
      if (familyDetails) familyDetails.hidden = false;
      if (!family.has_family) {
        familyForm.hidden = true;
        inviteAdmin.hidden = true;
        const leaveButton = document.getElementById("family-leave-button");
        if (leaveButton) leaveButton.hidden = true;
        membersList.replaceChildren();
        joinForm.hidden = false;
        createForm.hidden = false;
      } else {
      familyForm.hidden = false;
      familyForm.elements.name.value = family.name || "";
      const leaveButton = document.getElementById("family-leave-button");
      if (leaveButton) leaveButton.hidden = Boolean(family.is_admin);
      familyForm.elements.name.disabled = !family.is_admin;
      document.getElementById("family-save-button").hidden = !family.is_admin;
      inviteAdmin.hidden = !family.is_admin;
      document.getElementById("family-invite-code").textContent = family.invite_code || "";
      const copyInvite = document.getElementById("family-invite-copy");
      if (copyInvite) copyInvite.hidden = !family.is_admin || !family.invite_code;
      joinForm.hidden = true;
      createForm.hidden = true;
      membersList.replaceChildren();
      (family.members || []).forEach((member) => {
        const row = document.createElement("div");
        row.className = "fc-finance-row";
        const name = document.createElement("span");
        name.textContent = member.display_name || "Участник";
        const role = document.createElement("small");
        role.textContent = member.is_admin ? "Администратор" : (member.role || "Участник");
        row.append(name, role);
        if (family.is_admin && member.id !== family.current_user_id) {
          const adminToggle = document.createElement("button");
          adminToggle.type = "button"; adminToggle.className = "fc-small-button";
          adminToggle.textContent = member.is_admin ? "Снять права" : "Сделать администратором";
          adminToggle.addEventListener("click", async () => {
            const action = member.is_admin ? "revoke" : "grant";
            if (!window.confirm(member.is_admin ? "Снять права администратора у «" + (member.display_name || "участника") + "»?" : "Добавить «" + (member.display_name || "участника") + "» в администраторы семьи?")) return;
            adminToggle.disabled = true;
            try {
              await apiRequest("/api/v2/family/admin/" + action, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ member_id: member.id }) });
              await loadSettings(); await refreshDashboard();
              document.getElementById("dashboard-note").textContent = member.is_admin ? "Права администратора сняты." : "Добавлен администратор семьи.";
            } catch (error) { document.getElementById("dashboard-note").textContent = error.message; adminToggle.disabled = false; }
          });
          row.append(adminToggle);
        }
        if (family.is_admin && !member.is_admin) {
          const transfer = document.createElement("button");
          transfer.type = "button";
          transfer.className = "fc-small-button";
          transfer.textContent = "Передать права";
          transfer.setAttribute("aria-label", "Передать права администратора: " + (member.display_name || "участнику"));
          transfer.addEventListener("click", async () => {
            if (!window.confirm("Передать права администратора участнику «" + (member.display_name || "участнику") + "»? Вы станете обычным участником семьи.")) return;
            transfer.disabled = true;
            try {
              await apiRequest("/api/v2/family/admin/transfer", {
                method: "POST", headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ member_id: member.id })
              });
              await loadSettings();
              await refreshDashboard();
              document.getElementById("dashboard-note").textContent = "Права администратора переданы.";
            } catch (error) {
              document.getElementById("dashboard-note").textContent = error.message;
              transfer.disabled = false;
            }
          });
          row.append(transfer);
        }
        if (family.is_admin && !member.is_admin) {
          const remove = document.createElement("button");
          remove.type = "button";
          remove.className = "fc-small-button";
          remove.textContent = "Исключить";
          remove.setAttribute("aria-label", "Исключить из семьи: " + (member.display_name || "участник"));
          remove.addEventListener("click", async () => {
            if (!window.confirm("Исключить «" + (member.display_name || "участника") + "» из семьи? Его личные данные не удалятся.")) return;
            remove.disabled = true;
            try {
              await apiRequest("/api/v2/family/members/" + member.id, { method: "DELETE" });
              await loadSettings();
              await refreshDashboard();
              document.getElementById("dashboard-note").textContent = "Участник исключён из семейного пространства.";
            } catch (error) {
              document.getElementById("dashboard-note").textContent = error.message;
              remove.disabled = false;
            }
          });
          row.append(remove);
        }
        membersList.append(row);
      });
      if (!(family.members || []).length) {
        const empty = document.createElement("p");
        empty.className = "fc-list-empty";
        empty.textContent = "Пока нет участников.";
        membersList.append(empty);
      }
      }
    } catch (error) {
      if (familyDetails) familyDetails.hidden = true;
      familyForm.hidden = true;
      inviteAdmin.hidden = true;
      const leaveButton = document.getElementById("family-leave-button");
      if (leaveButton) leaveButton.hidden = true;
      membersList.replaceChildren();
      joinForm.hidden = true;
      createForm.hidden = true;
      const note = document.getElementById("dashboard-note");
      if (note) note.textContent = "Не удалось загрузить семейные настройки: " + error.message;
    }
    await loadWorkspaceAccess();
    await loadAuthSessions();
  };


  document.getElementById("workspace-access-form")?.addEventListener("submit", async (event) => {
    event.preventDefault();
    const form = event.currentTarget;
    const values = new FormData(form);
    const payload = { username: String(values.get("username") || "").trim() };
    workspacePermissionFields.forEach(([field]) => { payload[field] = values.get(field) === "on"; });
    if (!workspacePermissionFields.some(([field]) => payload[field])) {
      document.getElementById("dashboard-note").textContent =
        "Выберите хотя бы один раздел. Чтобы полностью закрыть доступ, используйте кнопку «Отозвать доступ».";
      return;
    }
    const button = form.querySelector('button[type="submit"]');
    button.disabled = true;
    try {
      await apiRequest("/api/v2/workspaces/access", {
        method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload)
      });
      form.reset();
      await loadWorkspaceAccess();
      document.dispatchEvent(new Event("fc-workspace-access-changed"));
      document.getElementById("dashboard-note").textContent = "Доступ к пространству выдан.";
    } catch (error) {
      document.getElementById("dashboard-note").textContent = error.message;
    } finally { button.disabled = false; }
  });

  document.getElementById("profile-form")?.addEventListener("submit", async (event) => {
    event.preventDefault();
    const form = event.currentTarget;
    const values = new FormData(form);
    const payload = {
      display_name: values.get("display_name"),
      birth_date: values.get("birth_date") || "",
      gender: values.get("gender"),
      theme: values.get("theme")
    };
    payload.weather_city = String(values.get("weather_city") || "").trim();
    payload.weather_alerts_enabled = values.get("weather_alerts_enabled") === "on";
    ["show_budget", "show_shopping", "show_tasks", "show_auto", "show_english",
      "show_chat", "show_health", "show_recipes", "show_bdays", "show_storage",
      "show_statuses"].forEach((key) => { payload[key] = values.get(key) === "on"; });
    const button = form.querySelector("button");
    button.disabled = true;
    try {
      if (!payload.weather_city) throw new Error("Укажите город для прогноза погоды.");
      const geoResponse = await fetch("https://geocoding-api.open-meteo.com/v1/search?name=" + encodeURIComponent(payload.weather_city) + "&count=1&language=ru&format=json");
      if (!geoResponse.ok) throw new Error("Сервис поиска города временно недоступен.");
      const geoData = await geoResponse.json();
      const cityResult = geoData.results?.[0];
      if (!cityResult) throw new Error("Не удалось найти указанный город.");
      payload.weather_city = String(cityResult.name || payload.weather_city).slice(0, 120);
      payload.weather_lat = Number(cityResult.latitude);
      payload.weather_lon = Number(cityResult.longitude);
      const updated = await apiRequest("/api/v2/profile", {
        method: "PATCH", headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload)
      });
      root.dataset.theme = updated.theme;
      try { window.localStorage.setItem("fc-v2-theme", updated.theme); } catch (_) {}
      window.dispatchEvent(new Event("fc-v2-profile-updated"));
      document.getElementById("dashboard-note").textContent = "Профиль сохранён.";
    } catch (error) {
      document.getElementById("dashboard-note").textContent = error.message;
    } finally { button.disabled = false; }
  });

  document.getElementById("notification-form")?.addEventListener("submit", async (event) => {
    event.preventDefault();
    const form = event.currentTarget;
    const values = new FormData(form);
    const button = form.querySelector("button");
    button.disabled = true;
    try {
      await apiRequest("/api/v2/profile/notifications", {
        method: "PATCH", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          push_enabled: values.get("push_enabled") === "on",
          mute_minutes: Number(values.get("mute_minutes") || 0)
        })
      });
      document.getElementById("dashboard-note").textContent = "Настройки уведомлений сохранены.";
    } catch (error) {
      document.getElementById("dashboard-note").textContent = error.message;
    } finally { button.disabled = false; }
  });

  const notificationCategoriesForm = document.getElementById("notification-categories-form");
  notificationCategoriesForm?.addEventListener("submit", async (event) => {
    event.preventDefault();
    const form = event.currentTarget;
    const categories = {};
    ["tasks", "calendar", "birthdays", "shopping", "health", "chat", "finance"].forEach((key) => {
      categories[key] = Boolean(form.elements[key]?.checked);
    });
    const button = form.querySelector('button[type="submit"]');
    const note = document.getElementById("notification-categories-note");
    if (button) button.disabled = true;
    try {
      await apiRequest("/api/v2/profile/notification-preferences", {
        method: "PATCH", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ categories })
      });
      if (note) note.textContent = "Категории уведомлений сохранены.";
    } catch (error) {
      if (note) note.textContent = "Не удалось сохранить категории: " + error.message;
    } finally {
      if (button) button.disabled = false;
    }
  });
  document.getElementById("notification-categories-all")?.addEventListener("click", () => {
    notificationCategoriesForm?.querySelectorAll('input[type="checkbox"]').forEach((input) => { input.checked = true; });
  });
  document.getElementById("notification-categories-none")?.addEventListener("click", () => {
    notificationCategoriesForm?.querySelectorAll('input[type="checkbox"]').forEach((input) => { input.checked = false; });
  });

  document.getElementById("password-form")?.addEventListener("submit", async (event) => {
    event.preventDefault();
    const form = event.currentTarget;
    const values = new FormData(form);
    const button = form.querySelector("button");
    button.disabled = true;
    try {
      await apiRequest("/api/v2/profile/password", {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          current_password: values.get("current_password"),
          new_password: values.get("new_password")
        })
      });
      form.reset();
      document.getElementById("dashboard-note").textContent =
        "Пароль изменён. Остальные активные сеансы завершены.";
    } catch (error) {
      document.getElementById("dashboard-note").textContent = error.message;
    } finally { button.disabled = false; }
  });

  document.getElementById("family-form")?.addEventListener("submit", async (event) => {
    event.preventDefault();
    const form = event.currentTarget;
    const button = form.querySelector("button");
    button.disabled = true;
    try {
      await apiRequest("/api/v2/family", {
        method: "PATCH", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ name: form.elements.name.value })
      });
      await loadSettings();
      document.getElementById("dashboard-note").textContent = "Название семьи сохранено.";
    } catch (error) {
      document.getElementById("dashboard-note").textContent = error.message;
    } finally { button.disabled = false; }
  });

  document.getElementById("family-invite-copy")?.addEventListener("click", async (event) => {
    const button = event.currentTarget;
    const code = document.getElementById("family-invite-code")?.textContent?.trim();
    if (!code) return;
    button.disabled = true;
    try {
      if (!navigator.clipboard?.writeText) throw new Error("Копирование недоступно в этом браузере.");
      await navigator.clipboard.writeText(code);
      document.getElementById("dashboard-note").textContent = "Код приглашения скопирован.";
    } catch (error) {
      document.getElementById("dashboard-note").textContent = error.message || "Не удалось скопировать код. Выделите его вручную.";
    } finally { button.disabled = false; }
  });

  document.getElementById("family-invite-rotate")?.addEventListener("click", async (event) => {
    const button = event.currentTarget;
    button.disabled = true;
    try {
      const family = await apiRequest("/api/v2/family/invite/rotate", { method: "POST" });
      document.getElementById("family-invite-code").textContent = family.invite_code || "";
      const copyInvite = document.getElementById("family-invite-copy");
      if (copyInvite) copyInvite.hidden = !family.invite_code;
      document.getElementById("dashboard-note").textContent =
        "Код обновлён. Старый код больше не действует.";
    } catch (error) {
      document.getElementById("dashboard-note").textContent = error.message;
    } finally { button.disabled = false; }
  });

  document.getElementById("family-leave-button")?.addEventListener("click", async (event) => {
    const button = event.currentTarget;
    if (!window.confirm("Покинуть семейное пространство? Доступ к общим данным семьи будет прекращён. Ваш личный профиль сохранится.")) return;
    button.disabled = true;
    try {
      await apiRequest("/api/v2/family/leave", { method: "POST" });
      await refreshDashboard();
      document.getElementById("dashboard-note").textContent = "Вы покинули семейное пространство. Личный профиль сохранён.";
    } catch (error) {
      document.getElementById("dashboard-note").textContent = error.message;
      button.disabled = false;
    }
  });

  document.getElementById("auth-revoke-other-sessions")?.addEventListener("click", async (event) => {
    const button = event.currentTarget;
    if (!window.confirm("Завершить все остальные сеансы? Текущий сеанс на этом устройстве останется активным.")) return;
    button.disabled = true;
    try {
      const result = await apiRequest("/api/v2/auth/sessions/revoke-others", { method: "POST" });
      await loadAuthSessions();
      document.getElementById("dashboard-note").textContent =
        "Завершено других сеансов: " + result.revoked + ". Текущий сеанс сохранён.";
    } catch (error) {
      document.getElementById("dashboard-note").textContent = error.message;
    } finally { button.disabled = false; }
  });

  document.getElementById("family-create-form")?.addEventListener("submit", async (event) => {
    event.preventDefault();
    const form = event.currentTarget;
    const button = form.querySelector("button");
    button.disabled = true;
    try {
      await apiRequest("/api/v2/family", {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ name: form.elements.name.value })
      });
      form.reset();
      await refreshDashboard();
      document.getElementById("dashboard-note").textContent = "Семья создана. Теперь можно приглашать участников.";
    } catch (error) {
      document.getElementById("dashboard-note").textContent = error.message;
    } finally { button.disabled = false; }
  });

  document.getElementById("family-join-form")?.addEventListener("submit", async (event) => {
    event.preventDefault();
    const form = event.currentTarget;
    const button = form.querySelector("button");
    button.disabled = true;
    try {
      await apiRequest("/api/v2/family/join", {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ invite_code: form.elements.invite_code.value })
      });
      form.reset();
      await refreshDashboard();
      document.getElementById("dashboard-note").textContent = "Вы присоединились к семье.";
    } catch (error) {
      document.getElementById("dashboard-note").textContent = error.message;
    } finally { button.disabled = false; }
  });

      return { load: loadSettings };
    }
  };
})();
