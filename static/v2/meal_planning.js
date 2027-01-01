(() => {
  window.FCV2 = window.FCV2 || {};
  window.FCV2.initMealPlanning = function ({
    apiRequest, showDashboard, getSnapshot, setShoppingTab, quickShoppingForm
  }) {
  document.getElementById("quick-recipe-form")?.addEventListener("submit", async (event) => {
    event.preventDefault();
    const form = event.currentTarget;
    const values = new FormData(form);
    const button = form.querySelector('button[type="submit"]');
    button.disabled = true;
    try {
      const recipeId = form.dataset.recipeId;
      await apiRequest(recipeId ? "/api/v2/recipes/" + recipeId : "/api/v2/recipes", {
        method: recipeId ? "PATCH" : "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ title: values.get("title"), category: values.get("category") || "Завтраки",
          ingredients: values.get("ingredients"), instructions: [...form.querySelectorAll('textarea[name="recipe_step"]')].map((node) => node.value.trim()).filter(Boolean).join("\\n"), is_shared: values.get("is_shared") === "on" })
      });
      form.reset(); form.dataset.recipeId = "";
      const editorDialog = document.getElementById("recipe-editor-dialog");
      if (editorDialog && typeof editorDialog.close === "function") editorDialog.close();
      else if (editorDialog) { editorDialog.removeAttribute("open"); editorDialog.style.display = ""; editorDialog.style.position = ""; editorDialog.style.zIndex = ""; editorDialog.style.inset = ""; }
      await showDashboard();
    } catch (error) {
      const recipeError = document.getElementById("recipe-form-error");
      if (recipeError) {
        recipeError.textContent = error.message || "Не удалось сохранить рецепт. Проверьте поля и повторите попытку.";
        recipeError.hidden = false;
      }
    } finally {
      button.disabled = false;
    }
  });

  document.getElementById("quick-meal-form")?.addEventListener("submit", async (event) => {
    event.preventDefault();
    const form = event.currentTarget;
    const values = new FormData(form);
    const button = form.querySelector("button");
    const recipeId = values.get("recipe_id");
    button.disabled = true;
    try {
      await apiRequest("/api/v2/meals/week/" + values.get("day_index") + "/" + values.get("meal_type"), {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          recipe_id: recipeId ? Number(recipeId) : null,
          custom_title: values.get("custom_title") || ""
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

  document.getElementById("meal-slot-dialog-form")?.addEventListener("submit", async (event) => {
    event.preventDefault();
    const hiddenForm = document.getElementById("quick-meal-form");
    const recipeId = document.getElementById("meal-slot-recipe").value;
    const customTitle = document.getElementById("meal-slot-custom-title").value.trim();
    const mealError = document.getElementById("meal-slot-error");
    if (mealError) { mealError.hidden = true; mealError.textContent = ""; }
    hiddenForm.elements.day_index.value = document.getElementById("meal-slot-day").value;
    hiddenForm.elements.meal_type.value = document.getElementById("meal-slot-type").value;
    const submit = event.currentTarget.querySelector('button[type="submit"]');
    submit.disabled = true;
    try {
      await apiRequest("/api/v2/meals/week/" + hiddenForm.elements.day_index.value + "/" + hiddenForm.elements.meal_type.value, {
        method: "PUT", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          recipe_id: recipeId ? Number(recipeId) : null, custom_title: customTitle,
          is_shared: document.getElementById("meal-slot-is-shared").checked
        })
      });
      document.getElementById("meal-slot-dialog").close();
      // Keep the user inside the Menu tab after a successful save and make the
      // server-confirmed result visible rather than appearing to reset the app.
      setShoppingTab("menu");
      await showDashboard();
      const savedDay = ["Понедельник","Вторник","Среда","Четверг","Пятница","Суббота","Воскресенье"][Number(hiddenForm.elements.day_index.value)];
      const savedMeal = { breakfast: "завтрак", lunch: "обед", dinner: "ужин" }[hiddenForm.elements.meal_type.value];
      document.getElementById("dashboard-note").textContent = "Сохранено в меню: " + savedDay + " · " + savedMeal + ".";
    } catch (error) {
      if (mealError) { mealError.textContent = "Не удалось сохранить меню: " + error.message; mealError.hidden = false; }
    } finally { submit.disabled = false; }
  });
  document.getElementById("meal-slot-clear")?.addEventListener("click", async () => {
    const form = document.getElementById("quick-meal-form");
    const button = document.getElementById("meal-slot-clear");
    const day = form.elements.day_index.value;
    const mealType = form.elements.meal_type.value;
    button.disabled = true;
    try {
      await apiRequest("/api/v2/meals/week/" + day + "/" + mealType, { method: "DELETE" });
      document.getElementById("meal-slot-dialog").close();
      await showDashboard();
    } catch (error) {
      const mealError = document.getElementById("meal-slot-error");
      if (mealError) { mealError.textContent = "Не удалось удалить блюдо из меню: " + error.message; mealError.hidden = false; }
    } finally { button.disabled = false; }
  });

  document.getElementById("quick-dated-meal-form")?.addEventListener("submit", async (event) => {
    event.preventDefault();
    const form = event.currentTarget;
    const values = new FormData(form);
    const button = form.querySelector("button");
    const recipeId = values.get("recipe_id");
    button.disabled = true;
    try {
      await apiRequest("/api/v2/meals/dated/" + values.get("plan_date") + "/" + values.get("meal_type"), {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          recipe_id: recipeId ? Number(recipeId) : null,
          custom_title: values.get("custom_title") || ""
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

  document.getElementById("weekly-menu-ingredients-open")?.addEventListener("click", () => {
    const ingredients = getSnapshot()?.meals?.ingredients || [];
    const options = document.getElementById("weekly-ingredients-options"); options.replaceChildren();
    if (!ingredients.length) { const empty = document.createElement("p"); empty.className = "fc-list-empty"; empty.textContent = "Сначала добавьте блюда в недельное меню."; options.append(empty); return; }
    ingredients.forEach((ingredient) => { const label = document.createElement("label"); label.className = "fc-check-line"; const checkbox = document.createElement("input"); checkbox.type = "checkbox"; checkbox.name = "ingredient"; checkbox.value = ingredient; checkbox.checked = true; label.append(checkbox, document.createTextNode(" " + ingredient)); options.append(label); });
    const form = document.getElementById("weekly-ingredients-form");
    form.elements.store_name.value = quickShoppingForm?.elements.store_name.value || "";
    const error = document.getElementById("weekly-ingredients-error"); if (error) { error.hidden = true; error.textContent = ""; }
    const toggle = document.getElementById("weekly-ingredients-toggle-all"); if (toggle) toggle.textContent = "Снять все отметки";
    document.getElementById("weekly-ingredients-dialog").showModal();
  });
  document.getElementById("weekly-ingredients-toggle-all")?.addEventListener("click", () => {
    const boxes = [...document.querySelectorAll('#weekly-ingredients-options input[name="ingredient"]')];
    const shouldCheck = boxes.some((box) => !box.checked);
    boxes.forEach((box) => { box.checked = shouldCheck; });
    document.getElementById("weekly-ingredients-toggle-all").textContent = shouldCheck ? "Снять все отметки" : "Выбрать все";
  });
  document.getElementById("weekly-ingredients-form")?.addEventListener("submit", async (event) => {
    event.preventDefault(); const form = event.currentTarget;
    const selected = [...form.querySelectorAll('input[name="ingredient"]:checked')].map((node) => node.value);
    const error = document.getElementById("weekly-ingredients-error");
    if (!selected.length) { if (error) { error.textContent = "Отметьте хотя бы один ингредиент."; error.hidden = false; } return; }
    if (error) { error.hidden = true; error.textContent = ""; }
    const submit = form.querySelector('button[type="submit"]'); submit.disabled = true;
    try {
      const result = await apiRequest("/api/v2/meals/week/add-to-shopping", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ store_name: form.elements.store_name.value || "", selected_ingredients: selected }) });
      document.getElementById("weekly-ingredients-dialog").close(); await showDashboard();
      document.getElementById("dashboard-note").textContent = "Из меню добавлено: " + result.created_count + ". Уже есть в списке: " + result.skipped_count + ".";
    } catch (failure) { if (error) { error.textContent = failure.message; error.hidden = false; } }
    finally { submit.disabled = false; }
  });

  document.getElementById("dated-menu-apply-form")?.addEventListener("submit", async (event) => {
    event.preventDefault();
    const form = event.currentTarget;
    const values = new FormData(form);
    const button = form.querySelector('button[type="submit"]');
    const note = document.getElementById("dated-menu-apply-note");
    button.disabled = true;
    note.textContent = "";
    try {
      const result = await apiRequest("/api/v2/meals/week/copy-to-dated", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          from_date: values.get("from_date"),
          days: Number(values.get("days")),
          replace_existing: values.get("replace_existing") === "on"
        })
      });
      note.textContent = "Создано: " + (result.created_count ?? 0)
        + ". Пропущено: " + (result.skipped_count ?? 0) + ".";
      await showDashboard();
    } catch (error) {
      note.textContent = error.message;
    } finally {
      button.disabled = false;
    }
  });

  const datedShoppingForm = document.getElementById("dated-menu-shopping-form");
  const datedShoppingOptions = document.getElementById("dated-menu-shopping-options");
  const loadDatedShoppingIngredients = async () => {
    if (!datedShoppingForm || !datedShoppingOptions) return;
    const fromDate = datedShoppingForm.elements.from_date.value;
    const toDate = datedShoppingForm.elements.to_date.value;
    datedShoppingOptions.replaceChildren();
    if (!fromDate || !toDate || toDate < fromDate) return;
    const status = document.getElementById("dated-menu-shopping-note");
    try {
      const query = new URLSearchParams({ from_date: fromDate, to_date: toDate });
      const result = await apiRequest("/api/v2/meals/dated/ingredients?" + query.toString());
      (result.items || []).forEach((ingredient) => {
        const label = document.createElement("label");
        label.className = "fc-check-line";
        const checkbox = document.createElement("input");
        checkbox.type = "checkbox";
        checkbox.name = "ingredient";
        checkbox.value = ingredient;
        checkbox.checked = true;
        label.append(checkbox, document.createTextNode(" " + ingredient));
        datedShoppingOptions.append(label);
      });
      if (status) status.textContent = result.items?.length
        ? "Выберите, что нужно купить."
        : "В выбранном периоде пока нет рецептов с ингредиентами.";
    } catch (error) {
      if (status) status.textContent = error.message;
    }
  };
  ["from_date", "to_date"].forEach((name) => {
    datedShoppingForm?.elements[name]?.addEventListener("change", loadDatedShoppingIngredients);
  });
  document.getElementById("dated-menu-shopping-toggle-all")?.addEventListener("click", () => {
    const boxes = [...(datedShoppingOptions?.querySelectorAll('input[name="ingredient"]') || [])];
    const shouldCheck = boxes.some((box) => !box.checked);
    boxes.forEach((box) => { box.checked = shouldCheck; });
    const toggle = document.getElementById("dated-menu-shopping-toggle-all");
    if (toggle) toggle.textContent = shouldCheck ? "Снять все отметки" : "Выбрать все";
  });
  datedShoppingForm?.addEventListener("submit", async (event) => {
    event.preventDefault();
    const form = event.currentTarget;
    const values = new FormData(form);
    const selected = [...form.querySelectorAll('input[name="ingredient"]:checked')].map((node) => node.value);
    const button = form.querySelector('button[type="submit"]');
    const note = document.getElementById("dated-menu-shopping-note");
    if (!selected.length) {
      if (note) note.textContent = "Отметьте хотя бы один ингредиент.";
      return;
    }
    button.disabled = true;
    try {
      const result = await apiRequest("/api/v2/meals/dated/add-to-shopping", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          from_date: values.get("from_date"),
          to_date: values.get("to_date"),
          store_name: values.get("store_name") || "",
          selected_ingredients: selected
        })
      });
      if (note) note.textContent = "В список добавлено: " + result.created_count
        + ". Уже было в списке: " + result.skipped_count + ".";
      await showDashboard();
    } catch (error) {
      if (note) note.textContent = error.message;
    } finally {
      button.disabled = false;
    }
  });

  };
})();
