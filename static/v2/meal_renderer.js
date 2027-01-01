(() => {
  window.FCV2 = window.FCV2 || {};
  window.FCV2.initMealRenderer = function ({ apiRequest, showDashboard, state, renderDashboard }) {
    return function renderMeals(snapshot) {
          const mealData = snapshot.meals || {};
          const dayNames = ["Понедельник", "Вторник", "Среда", "Четверг", "Пятница", "Суббота", "Воскресенье"];
          const mealLabels = { breakfast: "Завтрак", lunch: "Обед", dinner: "Ужин" };
          const weekList = document.getElementById("meal-week-list");
          weekList.replaceChildren();
          const weekItems = mealData.week || [];
          const filledSlots = weekItems.filter((item) => Boolean(item.recipe_title || item.custom_title)).length;
          const selectedDayFilled = weekItems.filter((item) => item.day_index === window.FCV2.selectedWeekDay && Boolean(item.recipe_title || item.custom_title)).length;
          const mealSummary = document.getElementById("meal-week-summary");
          if (mealSummary) mealSummary.textContent = dayNames[window.FCV2.selectedWeekDay] + " · заполнено " + selectedDayFilled + " из 3 приёмов пищи";
          const mealProgress = document.getElementById("meal-week-progress");
          if (mealProgress) mealProgress.textContent = "Меню недели: " + filledSlots + " из 21 · " + Math.round(filledSlots / 21 * 100) + "%";
          document.querySelectorAll("[data-meal-day]").forEach((button) => {
            const dayIndex = Number(button.dataset.mealDay);
            const active = dayIndex === window.FCV2.selectedWeekDay;
            const dayFilled = weekItems.filter((item) => item.day_index === dayIndex && Boolean(item.recipe_title || item.custom_title)).length;
            button.dataset.mealsFilled = String(dayFilled);
            button.setAttribute("aria-pressed", String(active));
            button.setAttribute("aria-label", dayNames[dayIndex] + ", " + dayFilled + " из 3 приёмов пищи заполнено");
            button.title = dayNames[dayIndex] + " · " + dayFilled + "/3";
          });
          const weeklyIngredientsButton = document.getElementById("weekly-menu-ingredients-open");
          const weeklyIngredientCount = (mealData.ingredients || []).length;
          if (weeklyIngredientsButton) {
            weeklyIngredientsButton.disabled = weeklyIngredientCount === 0;
            weeklyIngredientsButton.textContent = weeklyIngredientCount
              ? "В покупки · " + weeklyIngredientCount + " ингредиентов"
              : "Отправить ингредиенты недели в список покупок";
          }
          const recipeMap = new Map((mealData.recipes || []).map((recipe) => [String(recipe.id), recipe]));
          ["breakfast", "lunch", "dinner"].forEach((mealType) => {
            const slot = weekItems.find((item) => item.day_index === window.FCV2.selectedWeekDay && item.meal_type === mealType);
            const value = slot?.recipe_title || slot?.custom_title || "";
            const item = document.createElement("button");
            item.type = "button";
            item.className = "fc-meal-slot-card" + (value ? " is-filled" : "");
            const title = document.createElement("strong");
            title.textContent = mealLabels[mealType];
            const detail = document.createElement("span");
            detail.textContent = value || "＋ Добавить блюдо";
            item.append(title, detail);
            item.addEventListener("click", () => {
              const hiddenForm = document.getElementById("quick-meal-form");
              const recipeSelect = document.getElementById("meal-slot-recipe");
              const recipeOptions = [...(document.getElementById("meal-recipe-select")?.options || [])].map((option) => option.cloneNode(true));
              recipeSelect.replaceChildren(...recipeOptions);
              recipeSelect.value = slot?.recipe_id ? String(slot.recipe_id) : "";
              document.getElementById("meal-slot-custom-title").value = slot?.custom_title || "";
              document.getElementById("meal-slot-is-shared").checked = Boolean(slot?.is_shared);
              hiddenForm.elements.day_index.value = String(window.FCV2.selectedWeekDay);
              document.getElementById("meal-slot-day").value = String(window.FCV2.selectedWeekDay);
              hiddenForm.elements.meal_type.value = mealType;
              document.getElementById("meal-slot-type").value = mealType;
              document.getElementById("meal-slot-title").textContent = mealLabels[mealType] + " · " + dayNames[window.FCV2.selectedWeekDay];
              const mealError = document.getElementById("meal-slot-error");
              if (mealError) { mealError.hidden = true; mealError.textContent = ""; }
              document.getElementById("meal-slot-clear").hidden = !value;
              document.getElementById("meal-slot-clear").setAttribute("aria-label", "Убрать блюдо: " + mealLabels[mealType] + " · " + dayNames[window.FCV2.selectedWeekDay]);
              document.getElementById("meal-slot-dialog").showModal();
            });
            weekList.append(item);
          });
          const fillRecipeSelect = (selectId) => {
            const select = document.getElementById(selectId);
            const selected = select.value;
            select.replaceChildren();
            const empty = document.createElement("option");
            empty.value = "";
            empty.textContent = "Выбрать рецепт";
            select.append(empty);
            (mealData.recipes || []).forEach((recipe) => {
              const option = document.createElement("option");
              option.value = String(recipe.id);
              option.textContent = recipe.title;
              select.append(option);
            });
            if ([...select.options].some((option) => option.value === selected)) select.value = selected;
          };
          fillRecipeSelect("meal-recipe-select");
          const recipeList = document.getElementById("recipe-list");
          recipeList.replaceChildren();
          const recipeSearch = document.getElementById("recipe-search");
          const recipeCategoryFilter = document.getElementById("recipe-category-filter");
          const applyRecipeFilters = () => {
            const term = (recipeSearch?.value || "").trim().toLocaleLowerCase("ru-RU");
            const category = (recipeCategoryFilter?.value || "").trim().toLocaleLowerCase("ru-RU");
            let visible = 0;
            Array.from(recipeList.children).forEach((node) => {
              const searchText = node.dataset.recipeSearchText || "";
              const categoryText = node.dataset.recipeCategory || "";
              const hasRecipe = Boolean(node.dataset.recipeSearchText);
              const matches = hasRecipe
                ? (!term || searchText.includes(term)) && (!category || categoryText.includes(category))
                : !(term || category);
              node.hidden = !matches;
              if (matches && node.dataset.recipeSearchText) visible += 1;
            });
            const existing = recipeList.querySelector("[data-recipe-filter-empty]");
            if (existing) existing.remove();
            if ((term || category) && visible === 0) {
              const empty = document.createElement("p");
              empty.className = "fc-list-empty";
              empty.dataset.recipeFilterEmpty = "true";
              empty.textContent = "По заданным условиям рецепты не найдены.";
              recipeList.append(empty);
            }
          };
          [recipeSearch, recipeCategoryFilter].forEach((control) => {
            if (control && !control.dataset.initialized) {
              control.addEventListener("input", applyRecipeFilters);
              control.addEventListener("change", applyRecipeFilters);
              control.dataset.initialized = "true";
            }
          });
          [recipeSearch, recipeCategoryFilter].forEach((control) => {
            if (control && !control.dataset.escapeReady) {
              control.addEventListener("keydown", (event) => {
                if (event.key !== "Escape" || !control.value) return;
                control.value = "";
                applyRecipeFilters();
              });
              control.dataset.escapeReady = "true";
            }
          });
          const recipes = mealData.recipes || [];
          if (!recipes.length) {
            const empty = document.createElement("p");
            empty.className = "fc-list-empty";
            empty.textContent = "Рецептов пока нет.";
            recipeList.append(empty);
          }
          recipes.forEach((recipe) => {
            const recipeSearchText = [recipe.title, recipe.category, recipe.ingredients, recipe.instructions]
              .filter(Boolean).join(" ").toLocaleLowerCase("ru-RU");
            const recipeCategoryText = String(recipe.category || "").toLocaleLowerCase("ru-RU");
            const row = document.createElement("div");
            row.className = "fc-data-row fc-recipe-row";
            row.dataset.recipeSearchText = recipeSearchText;
            row.dataset.recipeCategory = recipeCategoryText;
            const copy = document.createElement("span");
            copy.className = "fc-shopping-copy";
            const title = document.createElement("strong");
            title.textContent = recipe.title;
            const meta = document.createElement("small");
            meta.textContent = recipe.category || "Другое";
            copy.append(title, meta);
            const openRecipe = document.createElement("button");
            openRecipe.type = "button";
            openRecipe.className = "fc-small-button";
            openRecipe.textContent = "Открыть";
            openRecipe.addEventListener("click", () => {
              document.getElementById("recipe-detail-title").textContent = recipe.title;
              document.getElementById("recipe-detail-category").textContent = recipe.category || "Другое";
              document.getElementById("recipe-detail-ingredients").textContent = recipe.ingredients || "Ингредиенты не указаны.";
              const stepsView = document.getElementById("recipe-detail-instructions");
              stepsView.replaceChildren();
              const recipeSteps = String(recipe.instructions || "").replace(/\\n/g, "\n").split(/\r?\n/).map((step) => step.trim()).filter(Boolean);
              const progressKey = "fc-v2-recipe-step-progress:" + String(snapshot.current_user_id || "guest");
              const progressSignature = recipeSteps.join("\\n");
              let progressStore = {};
              try {
                const parsed = JSON.parse(window.localStorage.getItem(progressKey) || "{}");
                if (parsed && typeof parsed === "object" && !Array.isArray(parsed)) progressStore = parsed;
              } catch (_) {}
              const savedProgress = progressStore[String(recipe.id)];
              const completedSteps = savedProgress && savedProgress.signature === progressSignature
                && Array.isArray(savedProgress.completed)
                ? new Set(savedProgress.completed.filter((index) => Number.isInteger(index) && index >= 0 && index < recipeSteps.length))
                : new Set();
              const persistStepProgress = () => {
                progressStore[String(recipe.id)] = {
                  signature: progressSignature,
                  completed: [...completedSteps].sort((a, b) => a - b)
                };
                const entries = Object.entries(progressStore).slice(-100);
                try { window.localStorage.setItem(progressKey, JSON.stringify(Object.fromEntries(entries))); } catch (_) {}
              };
              if (!recipeSteps.length) { const empty = document.createElement("p"); empty.className = "fc-form-hint"; empty.textContent = "Приготовление не добавлено."; stepsView.append(empty); }
              recipeSteps.forEach((step, index) => {
                const card = document.createElement("button"); card.type = "button"; card.className = "fc-recipe-step-card";
                const done = completedSteps.has(index);
                card.classList.toggle("is-done", done);
                card.setAttribute("aria-pressed", String(done));
                card.setAttribute("aria-label", "Шаг " + (index + 1) + (done ? ", выполнен" : ", не выполнен"));
                const heading = document.createElement("strong"); heading.textContent = "Шаг " + (index + 1);
                const content = document.createElement("span"); content.textContent = step;
                const check = document.createElement("span"); check.className = "fc-recipe-step-check"; check.textContent = "✓";
                check.hidden = !done;
                card.append(heading, content, check);
                card.addEventListener("click", () => {
                  const nextDone = !completedSteps.has(index);
                  if (nextDone) completedSteps.add(index); else completedSteps.delete(index);
                  card.classList.toggle("is-done", nextDone);
                  card.setAttribute("aria-pressed", String(nextDone));
                  card.setAttribute("aria-label", "Шаг " + (index + 1) + (nextDone ? ", выполнен" : ", не выполнен"));
                  check.hidden = !nextDone;
                  persistStepProgress();
                });
                stepsView.append(card);
              });
              const editButton = document.getElementById("recipe-detail-edit");
              editButton.hidden = recipe.owner_id !== snapshot.current_user_id;
              editButton.dataset.recipeId = String(recipe.id);
              const deleteButton = document.getElementById("recipe-detail-delete");
              deleteButton.hidden = recipe.owner_id !== snapshot.current_user_id;
              deleteButton.dataset.recipeId = String(recipe.id);
              document.getElementById("recipe-detail-shopping").dataset.recipeId = String(recipe.id);
              document.getElementById("recipe-detail-menu").dataset.recipeId = String(recipe.id);
              document.getElementById("recipe-detail-dialog").showModal();
            });
            row.append(copy, openRecipe);
            recipeList.append(row);
          });
          applyRecipeFilters();
          const datedList = document.getElementById("dated-meals-list");
          datedList.replaceChildren();
          const datedMeals = mealData.dated || [];
          const datedMealsToggle = document.getElementById("dated-meals-show-all");
          if (datedMealsToggle) {
            datedMealsToggle.hidden = datedMeals.length <= 8;
            datedMealsToggle.textContent = state.showAllDatedMeals ? "Свернуть список" : "Показать все (" + datedMeals.length + ")";
            datedMealsToggle.setAttribute("aria-expanded", String(state.showAllDatedMeals));
            if (!datedMealsToggle.dataset.initialized) {
              datedMealsToggle.addEventListener("click", () => {
                state.showAllDatedMeals = !state.showAllDatedMeals;
                if (state.latestDashboardSnapshot) renderDashboard(state.latestDashboardSnapshot);
              });
              datedMealsToggle.dataset.initialized = "true";
            }
          }
          const mealTypeLabels = { breakfast: "Завтрак", lunch: "Обед", dinner: "Ужин", holiday: "Праздничный стол" };
          const visibleDatedMeals = state.showAllDatedMeals ? datedMeals : datedMeals.slice(0, 8);
          visibleDatedMeals.forEach((item) => {
            const row = document.createElement("div");
            row.className = "fc-dated-meal-row";
            const date = document.createElement("span");
            date.textContent = new Date(item.plan_date + "T12:00:00").toLocaleDateString("ru-RU", { day: "numeric", month: "short" }) +
              " · " + (mealTypeLabels[item.meal_type] || "Приём пищи");
            const title = document.createElement("strong");
            title.textContent = item.recipe_title || item.custom_title || "Блюдо";
            const remove = document.createElement("button");
            remove.type = "button";
            remove.className = "fc-text-button";
            remove.textContent = "×";
            remove.setAttribute("aria-label", "Удалить блюдо: " + date.textContent + " — " + title.textContent);
            remove.addEventListener("click", async () => {
              remove.disabled = true;
              try {
                await apiRequest("/api/v2/meals/dated/" + item.plan_date + "/" + item.meal_type, { method: "DELETE" });
                await showDashboard();
              } catch (error) {
                document.getElementById("dashboard-note").textContent = error.message;
                remove.disabled = false;
              }
            });
            row.append(date, title, remove);
            datedList.append(row);
          });
      
    };
  };
})();
