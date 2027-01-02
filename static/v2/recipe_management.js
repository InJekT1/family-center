(() => {
  window.FCV2 = window.FCV2 || {};
  window.FCV2.initRecipeManagement = function ({
    apiRequest, showDashboard, getSnapshot, setShoppingTab
  }) {
  const defaultRecipeCategories = ["Завтраки","Салаты","Супы","Горячее","Гарниры","Выпечка и десерты","Напитки","Заготовки","Праздничное меню"];
  let recipeCategories = [...defaultRecipeCategories];
  const ensureRecipeCategories = async () => {
    const previous = document.getElementById("recipe-category-select")?.value || "";
    try {
      const result = await apiRequest("/api/v2/recipes/categories");
      recipeCategories = Array.isArray(result.categories) ? result.categories : [...defaultRecipeCategories];
      // One-time import of custom categories saved by the previous browser-only version.
      try {
        const legacyRaw = localStorage.getItem("fc-v2-recipe-categories");
        if (legacyRaw !== null) {
          const legacy = JSON.parse(legacyRaw);
          if (Array.isArray(legacy)) {
            for (const rawName of legacy) {
              const name = String(rawName || "").trim();
              if (!name || recipeCategories.some((item) => item.toLocaleLowerCase("ru-RU") === name.toLocaleLowerCase("ru-RU"))) continue;
              const added = await apiRequest("/api/v2/recipes/categories", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ name }) });
              if (added?.name) recipeCategories.push(added.name);
            }
          }
          localStorage.removeItem("fc-v2-recipe-categories");
        }
      } catch (migrationError) {
        document.getElementById("dashboard-note").textContent = "Не удалось перенести старые категории на сервер. Повторите позже: " + migrationError.message;
      }
    } catch (error) {
      document.getElementById("dashboard-note").textContent = "Не удалось загрузить категории рецептов: " + error.message;
    }
    const selects = [document.getElementById("recipe-category-select"), document.getElementById("recipe-category-filter")].filter(Boolean);
    selects.forEach((select) => {
      const selected = select.id === "recipe-category-select" ? previous : select.value;
      select.replaceChildren();
      if (select.id === "recipe-category-filter") {
        const all = document.createElement("option"); all.value = ""; all.textContent = "Все категории"; select.append(all);
      }
      recipeCategories.forEach((category) => { const option = document.createElement("option"); option.value = category; option.textContent = category; select.append(option); });
      if (recipeCategories.includes(selected)) select.value = selected;
    });
  };
  const renderRecipeCategoriesList = () => {
    const list = document.getElementById("recipe-categories-list"); if (!list) return; list.replaceChildren();
    recipeCategories.forEach((category) => {
      const row = document.createElement("div"); row.className = "fc-data-row";
      const label = document.createElement("strong"); label.textContent = category;
      row.append(label);
      {
        const rename = document.createElement("button"); rename.type = "button"; rename.className = "fc-small-button"; rename.textContent = "Переименовать";
        const editor = document.createElement("input"); editor.type = "text"; editor.maxLength = 80; editor.value = category; editor.setAttribute("aria-label", "Новое название категории"); editor.hidden = true;
        const save = document.createElement("button"); save.type = "button"; save.className = "fc-small-button"; save.textContent = "Сохранить"; save.hidden = true;
        rename.addEventListener("click", () => { editor.hidden = false; save.hidden = false; rename.hidden = true; editor.focus(); editor.select(); });
        const saveRename = async () => {
          const next = editor.value.trim(); if (!next || next === category) { editor.hidden = true; save.hidden = true; rename.hidden = false; return; }
          save.disabled = true;
          try {
            await apiRequest("/api/v2/recipes/categories/" + encodeURIComponent(category), { method: "PATCH", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ name: next }) });
            await ensureRecipeCategories(); renderRecipeCategoriesList(); await showDashboard();
          } catch (error) { document.getElementById("dashboard-note").textContent = error.message; save.disabled = false; }
        };
        save.addEventListener("click", saveRename);
        editor.addEventListener("keydown", (event) => { if (event.key === "Enter") { event.preventDefault(); saveRename(); } if (event.key === "Escape") { editor.hidden = true; save.hidden = true; rename.hidden = false; } });
        const remove = document.createElement("button"); remove.type = "button"; remove.className = "fc-text-button"; remove.textContent = "Удалить";
        remove.addEventListener("click", async () => {
          if (!window.confirm("Удалить категорию «" + category + "»? Рецепты сохранятся и будут перенесены в другую доступную категорию.")) return;
          remove.disabled = true;
          try {
            await apiRequest("/api/v2/recipes/categories/" + encodeURIComponent(category), { method: "DELETE" });
            await ensureRecipeCategories(); renderRecipeCategoriesList();
          } catch (error) { document.getElementById("dashboard-note").textContent = error.message; remove.disabled = false; }
        });
        row.append(rename, editor, save, remove);
      }
      list.append(row);
    });
  };
  ensureRecipeCategories();
  document.getElementById("recipe-categories-manage")?.addEventListener("click", async () => { await ensureRecipeCategories(); renderRecipeCategoriesList(); document.getElementById("recipe-categories-dialog").showModal(); });
  document.getElementById("recipe-category-add-form")?.addEventListener("submit", async (event) => {
    event.preventDefault(); const form = event.currentTarget; const value = form.elements.category.value.trim(); if (!value) return;
    const submit = form.querySelector('button[type="submit"]'); if (submit) submit.disabled = true;
    try {
      await apiRequest("/api/v2/recipes/categories", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ name: value }) });
      form.reset(); await ensureRecipeCategories(); renderRecipeCategoriesList();
    } catch (error) { document.getElementById("dashboard-note").textContent = error.message; }
    finally { if (submit) submit.disabled = false; }
  });
  const recipeStepsEditor = document.getElementById("recipe-steps-editor");
  const refreshRecipeStepLabels = () => { [...recipeStepsEditor.querySelectorAll("label")].forEach((label,index) => { const textarea=label.querySelector("textarea"); const remove=label.querySelector("button"); label.firstChild.textContent="Шаг "+(index+1); remove.hidden=index===0; textarea.setAttribute("aria-label","Шаг "+(index+1)); }); };
  const addRecipeStep = (value="") => { const label=document.createElement("label"); label.append(document.createTextNode("Шаг "));
    const textarea=document.createElement("textarea"); textarea.name="recipe_step"; textarea.rows=2; textarea.maxLength=4000; textarea.placeholder="Опишите шаг приготовления"; textarea.value=value;
    const remove=document.createElement("button"); remove.type="button"; remove.className="fc-text-button fc-recipe-step-remove"; remove.textContent="✕"; remove.setAttribute("aria-label","Удалить шаг");
    remove.addEventListener("click",()=>{label.remove(); if(!recipeStepsEditor.querySelector("textarea")) addRecipeStep(); refreshRecipeStepLabels();});
    label.append(textarea,remove); recipeStepsEditor.append(label); refreshRecipeStepLabels(); };
  const openRecipeDialog = (dialog) => {
    if (!dialog) throw new Error("Диалог рецепта не найден.");
    if (dialog.parentElement !== document.body) document.body.append(dialog);
    try {
      if (typeof dialog.showModal === "function") dialog.showModal();
      else throw new Error("Native dialog API is unavailable");
    } catch (_) {
      dialog.setAttribute("open", "");
      dialog.style.display = "block";
      dialog.style.position = "fixed";
      dialog.style.zIndex = "1000";
      dialog.style.inset = "auto 12px 12px auto";
    }
  };
  const setRecipeStepValues = (raw) => { recipeStepsEditor.replaceChildren(); const steps=String(raw||"").replace(/\\n/g,"\n").split(/\r?\n/).map(x=>x.trim()).filter(Boolean); (steps.length?steps:[""]).forEach(addRecipeStep); };
  document.getElementById("recipe-step-add")?.addEventListener("click",()=>addRecipeStep());
    document.getElementById("recipe-create-open")?.addEventListener("click", async () => {
    const form = document.getElementById("quick-recipe-form");
    const dialog = document.getElementById("recipe-editor-dialog");
    try {
      if (!form || !dialog) throw new Error("Форма создания рецепта не найдена. Обновите страницу.");
      form.reset();
      await ensureRecipeCategories(); setRecipeStepValues("");
      form.dataset.recipeId = "";
      const recipeError = document.getElementById("recipe-form-error");
      if (recipeError) { recipeError.hidden = true; recipeError.textContent = ""; }
      const hasSharedWorkspace = Boolean(getSnapshot()?.family?.id || getSnapshot()?.family?.name)
        || Number(getSnapshot()?.workspace_member_count || 1) > 1;
      form.elements.is_shared.disabled = false;
      form.elements.is_shared.checked = hasSharedWorkspace;
      const title = document.getElementById("recipe-editor-title");
      if (title) title.textContent = "Новый рецепт";
      const submit = form.querySelector('button[type="submit"]');
      if (submit) { submit.disabled = false; submit.textContent = "Сохранить рецепт"; }
      if (dialog.parentElement !== document.body) document.body.append(dialog);
      try {
        if (typeof dialog.showModal === "function") dialog.showModal();
        else throw new Error("Native dialog API is unavailable");
      } catch (_) {
        dialog.setAttribute("open", "");
        dialog.style.display = "block";
        dialog.style.position = "fixed";
        dialog.style.zIndex = "1000";
        dialog.style.inset = "auto 12px 12px auto";
      }
    } catch (error) {
      const note = document.getElementById("dashboard-note");
      if (note) note.textContent = error.message || "Не удалось открыть форму рецепта.";
      const recipeError = document.getElementById("recipe-form-error");
      if (recipeError) { recipeError.textContent = error.message; recipeError.hidden = false; }
    }
  });
  document.getElementById("recipe-detail-shopping")?.addEventListener("click", async (event) => {
    const button = event.currentTarget;
    const recipeId = button.dataset.recipeId;
    if (!recipeId) return;
    button.disabled = true;
    try {
      const result = await apiRequest("/api/v2/recipes/" + recipeId + "/add-to-shopping", {
        method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({})
      });
      document.getElementById("recipe-detail-dialog").close();
      await showDashboard();
      document.getElementById("dashboard-note").textContent =
        "Добавлено в покупки: " + result.created_count + (result.skipped_count ? ", уже есть: " + result.skipped_count : "") + ".";
    } catch (error) {
      const note = document.getElementById("recipe-detail-category");
      if (note) note.textContent = error.message;
    } finally { button.disabled = false; }
  });
  document.getElementById("recipe-detail-delete")?.addEventListener("click", async (event) => {
    const button = event.currentTarget;
    const recipeId = button.dataset.recipeId;
    const recipe = (getSnapshot()?.meals?.recipes || []).find((item) => String(item.id) === recipeId);
    if (!recipe || recipe.owner_id !== getSnapshot()?.current_user_id) return;
    if (!window.confirm("Удалить рецепт «" + recipe.title + "»?")) return;
    button.disabled = true;
    try {
      await apiRequest("/api/v2/recipes/" + recipeId, { method: "DELETE" });
      document.getElementById("recipe-detail-dialog").close();
      await showDashboard();
    } catch (error) {
      document.getElementById("recipe-detail-category").textContent = error.message;
    } finally { button.disabled = false; }
  });
  document.getElementById("recipe-detail-edit")?.addEventListener("click", async () => {
    const recipeId = document.getElementById("recipe-detail-edit").dataset.recipeId;
    const recipe = (getSnapshot()?.meals?.recipes || []).find((item) => String(item.id) === recipeId);
    if (!recipe || recipe.owner_id !== getSnapshot()?.current_user_id) return;
    const form = document.getElementById("quick-recipe-form"); form.dataset.recipeId = String(recipe.id);
    const recipeError = document.getElementById("recipe-form-error");
    if (recipeError) { recipeError.hidden = true; recipeError.textContent = ""; }
    form.elements.title.value = recipe.title || ""; await ensureRecipeCategories(); form.elements.category.value = recipe.category || "Завтраки";
    form.elements.ingredients.value = recipe.ingredients || ""; setRecipeStepValues(recipe.instructions || "");
    form.elements.is_shared.checked = Boolean(recipe.is_shared);
    form.elements.is_shared.disabled = false;
    document.getElementById("recipe-editor-title").textContent = "Редактировать рецепт";
    form.querySelector('button[type="submit"]').textContent = "Сохранить изменения";
    document.getElementById("recipe-detail-dialog").close(); openRecipeDialog(document.getElementById("recipe-editor-dialog"));
  });
  document.getElementById("recipe-detail-menu")?.addEventListener("click", () => {
    document.getElementById("recipe-detail-dialog").close();
    document.getElementById("recipe-menu-choice-dialog").showModal();
  });
  document.getElementById("recipe-menu-weekly-choice")?.addEventListener("click", () => {
    const recipeId = document.getElementById("recipe-detail-menu").dataset.recipeId;
    const hiddenForm = document.getElementById("quick-meal-form");
    hiddenForm.elements.day_index.value = String(window.FCV2.selectedWeekDay);
    document.getElementById("meal-slot-day").value = String(window.FCV2.selectedWeekDay);
    hiddenForm.elements.meal_type.value = "breakfast";
    document.getElementById("meal-slot-recipe").value = recipeId;
    document.getElementById("meal-slot-custom-title").value = "";
    document.getElementById("meal-slot-type").value = "breakfast";
    document.getElementById("meal-slot-title").textContent = "Добавить рецепт · " + ["Понедельник","Вторник","Среда","Четверг","Пятница","Суббота","Воскресенье"][window.FCV2.selectedWeekDay];
    const mealError = document.getElementById("meal-slot-error");
    if (mealError) { mealError.hidden = true; mealError.textContent = ""; }
    document.getElementById("recipe-menu-choice-dialog").close();
    setShoppingTab("menu"); document.getElementById("meal-slot-dialog").showModal();
  });
  document.getElementById("recipe-menu-date-choice")?.addEventListener("click", () => {
    const input = document.getElementById("recipe-plan-date");
    const now = new Date(); const today = new Date(now.getFullYear(), now.getMonth(), now.getDate());
    const limit = new Date(today); limit.setFullYear(limit.getFullYear() + 1);
    const iso = (date) => date.getFullYear() + "-" + String(date.getMonth()+1).padStart(2,"0") + "-" + String(date.getDate()).padStart(2,"0");
    input.min = iso(today); input.max = iso(limit); input.value = iso(today);
    document.getElementById("recipe-menu-choice-dialog").close(); document.getElementById("recipe-menu-date-dialog").showModal();
  });
  document.getElementById("recipe-menu-date-form")?.addEventListener("submit", async (event) => {
    event.preventDefault(); const form = event.currentTarget; const values = new FormData(form);
    const recipeId = document.getElementById("recipe-detail-menu").dataset.recipeId;
    const button = form.querySelector('button[type="submit"]'); const note = document.getElementById("recipe-menu-date-error");
    button.disabled = true; note.hidden = true;
    try {
      await apiRequest("/api/v2/meals/dated/" + values.get("plan_date") + "/" + values.get("meal_type"), {
        method: "PUT", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          recipe_id: Number(recipeId), custom_title: "",
          is_shared: Boolean((getSnapshot()?.meals?.recipes || []).find((item) => String(item.id) === String(recipeId))?.is_shared)
        })
      });
      document.getElementById("recipe-menu-date-dialog").close(); setShoppingTab("menu"); await showDashboard();
      document.getElementById("dashboard-note").textContent = "Рецепт добавлен в меню на " + values.get("plan_date") + ".";
    } catch (error) { note.textContent = error.message; note.hidden = false; }
    finally { button.disabled = false; }
  });
  };
})();
