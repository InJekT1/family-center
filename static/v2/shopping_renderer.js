(() => {
  window.FCV2 = window.FCV2 || {};
  window.FCV2.initShoppingRenderer = function ({
    apiRequest, showDashboard, state, loadShoppingFunds,
    updateShoppingSelectionControls, renderDashboard
  }) {
    return function renderShopping(snapshot) {
          const shoppingList = document.getElementById("shopping-list");
          shoppingList.replaceChildren();
          const shoppingItems = snapshot.shopping?.items || [];
          const miniShoppingList=document.getElementById("today-shopping-mini-list");
          const miniShoppingCount=document.getElementById("today-shopping-mini-count");
          const pendingMiniShopping=shoppingItems.filter(item=>!item.is_purchased);
          const checkedMiniShopping=shoppingItems.filter(item=>Boolean(item.is_purchased));
          if(miniShoppingCount)miniShoppingCount.textContent=String(pendingMiniShopping.length);
          if(miniShoppingList){
            miniShoppingList.replaceChildren();
            const renderMiniRow=(item,purchased)=>{
              const row=document.createElement("label");row.className="fc-today-shopping-row"+(purchased?" is-purchased":"");
              const checkbox=document.createElement("input");checkbox.type="checkbox";checkbox.checked=purchased;checkbox.setAttribute("aria-label",(purchased?"Снять отметку покупки: ":"Отметить купленным: ")+(item.title||"товар"));
              const title=document.createElement("span");title.className="fc-today-shopping-title";title.textContent=item.title||"Без названия";
              row.append(checkbox,title);
              if(item.quantity){const quantity=document.createElement("small");quantity.className="fc-today-shopping-quantity";quantity.textContent=String(item.quantity);row.append(quantity);}
              checkbox.addEventListener("change",async()=>{
                checkbox.disabled=true;
                try{
                  const updated=await apiRequest("/api/v2/shopping/items/"+item.id,{method:"PATCH",headers:{"Content-Type":"application/json"},body:JSON.stringify({is_purchased:checkbox.checked})});
                  Object.assign(item,updated);snapshot.shopping.active_count=shoppingItems.filter(entry=>!entry.is_purchased).length;renderDashboard(snapshot);
                }catch(error){checkbox.checked=!checkbox.checked;checkbox.disabled=false;const note=document.getElementById("dashboard-note");if(note)note.textContent=error.message||"Не удалось обновить покупку.";}
              });
              miniShoppingList.append(row);
            };
            if(!pendingMiniShopping.length){const empty=document.createElement("div");empty.className="fc-today-shopping-empty";empty.textContent=shoppingItems.length?"Все товары отмечены":"Список покупок пуст";miniShoppingList.append(empty);}
            pendingMiniShopping.slice(0,7).forEach(item=>renderMiniRow(item,false));
            if(pendingMiniShopping.length>7){const more=document.createElement("button");more.type="button";more.className="fc-today-shopping-more";more.textContent="Ещё "+(pendingMiniShopping.length-7)+" товаров →";more.addEventListener("click",()=>window.FCV2SetSection?.("shopping"));miniShoppingList.append(more);}
            if(checkedMiniShopping.length){
              const basket=document.createElement("div");basket.className="fc-today-shopping-basket-title";basket.textContent="В корзине · "+checkedMiniShopping.length;miniShoppingList.append(basket);
              checkedMiniShopping.forEach(item=>renderMiniRow(item,true));
              const checkout=document.createElement("button");checkout.type="button";checkout.className="fc-today-shopping-checkout";checkout.textContent="Закрыть чек ("+checkedMiniShopping.length+")";
              checkout.addEventListener("click",async()=>{
                checkout.disabled=true;
                try{
                  await loadShoppingFunds();
                  const checked=(state.latestDashboardSnapshot?.shopping?.items||[]).filter(item=>item.is_purchased);
                  if(!checked.length)return;
                  const dialog=document.getElementById("shopping-checkout-dialog"),form=document.getElementById("shopping-checkout-form");
                  if(!dialog||!form)throw new Error("Окно закрытия чека недоступно.");
                  document.getElementById("shopping-checkout-count").textContent="В чеке будет "+checked.length+" отмеченных товаров.";
                  form.elements.item_ids.value=JSON.stringify(checked.map(item=>item.id));
                  form.elements.store_name.value=checked[0]?.store_name||"";
                  form.elements.receipt_total.value="";
                  form.elements.add_to_budget.checked=true;form.elements.add_to_budget.disabled=false;
                  const funds=document.getElementById("shopping-checkout-fund");
                  if(funds)funds.value=String([...funds.options].find(option=>option.textContent==="Продукты")?.value||"");
                  dialog.showModal();
                }catch(error){const note=document.getElementById("dashboard-note");if(note)note.textContent=error.message||"Не удалось открыть закрытие чека.";}
                finally{checkout.disabled=false;}
              });
              miniShoppingList.append(checkout);
            }else if(!pendingMiniShopping.length){
              const add=document.createElement("button");add.type="button";add.className="fc-today-shopping-open";add.textContent="Добавить покупки";add.addEventListener("click",()=>window.FCV2SetSection?.("shopping"));miniShoppingList.append(add);
            }
          }
          const miniShoppingOpen=document.getElementById("today-shopping-open");if(miniShoppingOpen&&!miniShoppingOpen.dataset.initialized){miniShoppingOpen.dataset.initialized="true";miniShoppingOpen.addEventListener("click",event=>{event.preventDefault();event.stopPropagation();window.FCV2SetSection?.("shopping");});}
          const miniShoppingAdd=document.getElementById("today-shopping-add");if(miniShoppingAdd&&!miniShoppingAdd.dataset.initialized){miniShoppingAdd.dataset.initialized="true";miniShoppingAdd.addEventListener("click",event=>{event.preventDefault();event.stopPropagation();window.FCV2SetSection?.("shopping");document.querySelector("#quick-shopping-form input[name=title]")?.focus({preventScroll:true});});}
          const shoppingSearchInput = document.getElementById("shopping-search");
          const shoppingStoreSelect = document.getElementById("shopping-store-filter");
          const stores = snapshot.shopping?.stores || [];
          if (shoppingSearchInput && !shoppingSearchInput.dataset.initialized) {
            shoppingSearchInput.addEventListener("input", () => {
              state.showAllShoppingItems = false;
              state.shoppingSearch = shoppingSearchInput.value.trim().toLocaleLowerCase("ru-RU");
              if (state.latestDashboardSnapshot) renderDashboard(state.latestDashboardSnapshot);
            });
            shoppingSearchInput.dataset.initialized = "true";
          }
          if (shoppingSearchInput && !shoppingSearchInput.dataset.escapeReady) {
            shoppingSearchInput.addEventListener("keydown", (event) => {
              if (event.key !== "Escape" || !shoppingSearchInput.value) return;
              shoppingSearchInput.value = "";
              shoppingSearchInput.dispatchEvent(new Event("input", { bubbles: true }));
            });
            shoppingSearchInput.dataset.escapeReady = "true";
          }
          if (shoppingStoreSelect && !shoppingStoreSelect.dataset.initialized) {
            shoppingStoreSelect.addEventListener("change", () => {
              state.showAllShoppingItems = false;
              state.shoppingStoreFilter = shoppingStoreSelect.value;
              if (state.latestDashboardSnapshot) renderDashboard(state.latestDashboardSnapshot);
            });
            shoppingStoreSelect.dataset.initialized = "true";
          }
          if (shoppingSearchInput) shoppingSearchInput.value = state.shoppingSearch;
          if (shoppingStoreSelect) {
            const knownStores = new Set(stores.map((store) => store.store_name).filter(Boolean));
            if (state.shoppingStoreFilter && !knownStores.has(state.shoppingStoreFilter)) state.shoppingStoreFilter = "";
            const current = state.shoppingStoreFilter;
            shoppingStoreSelect.replaceChildren();
            const all = document.createElement("option"); all.value = ""; all.textContent = "Все магазины"; shoppingStoreSelect.append(all);
            stores.forEach((store) => { if (!store.store_name || store.store_name === "Без магазина") return; const option = document.createElement("option"); option.value = store.store_name; option.textContent = store.store_name; shoppingStoreSelect.append(option); });
            shoppingStoreSelect.value = current;
          }
          const quickStoreSelect = document.querySelector('#quick-shopping-form select[name="store_name"]');
          if (quickStoreSelect) {
            const currentStore = quickStoreSelect.value;
            quickStoreSelect.replaceChildren();
            const emptyStore = document.createElement("option");
            emptyStore.value = ""; emptyStore.textContent = "Магазин";
            quickStoreSelect.append(emptyStore);
            stores.forEach((store) => {
              if (!store.store_name || store.store_name === "Без магазина") return;
              const option = document.createElement("option");
              option.value = store.store_name; option.textContent = store.store_name;
              quickStoreSelect.append(option);
            });
            const manageStoresOption = document.createElement("option");
            manageStoresOption.value = "__manage_stores__";
            manageStoresOption.textContent = "＋ Добавить / изменить магазины";
            quickStoreSelect.append(manageStoresOption);
            quickStoreSelect.value = currentStore === "__manage_stores__" ? "" : currentStore;
          }
          const shoppingReset = document.getElementById("shopping-filter-reset");
          if (shoppingReset && !shoppingReset.dataset.initialized) {
            shoppingReset.addEventListener("click", () => {
              state.shoppingSearch = "";
              state.shoppingStoreFilter = "";
              state.showAllShoppingItems = false;
              state.showAllShoppingStores = false;
              if (shoppingSearchInput) shoppingSearchInput.value = "";
              if (shoppingStoreSelect) shoppingStoreSelect.value = "";
              if (state.latestDashboardSnapshot) renderDashboard(state.latestDashboardSnapshot);
            });
            shoppingReset.dataset.initialized = "true";
          }
          const filteredShoppingItems = shoppingItems.slice().sort((a, b) => Number(Boolean(a.is_purchased)) - Number(Boolean(b.is_purchased))).filter((item) => {
            const text = [item.title, item.quantity, item.store_name, item.notes].join(" ").toLocaleLowerCase("ru-RU");
            return (!state.shoppingSearch || text.includes(state.shoppingSearch)) && (!state.shoppingStoreFilter || item.store_name === state.shoppingStoreFilter);
          });
          const shoppingFilterSummary = document.getElementById("shopping-filter-summary");
          if (shoppingFilterSummary) shoppingFilterSummary.textContent = "Показано " + filteredShoppingItems.length + " из " + shoppingItems.length + " товаров";
          const purchaseAllButton = document.getElementById("shopping-purchase-all");
          const checkedForCheckout = shoppingItems.filter((item) => item.is_purchased);
          if (purchaseAllButton) {
            purchaseAllButton.hidden = checkedForCheckout.length === 0;
            purchaseAllButton.textContent = "Закрыть покупку (" + checkedForCheckout.length + ")";
            purchaseAllButton.disabled = false;
            if (!purchaseAllButton.dataset.initialized) {
              purchaseAllButton.addEventListener("click", async () => {
                await loadShoppingFunds();
                const checked = (state.latestDashboardSnapshot?.shopping?.items || []).filter((item) => item.is_purchased);
                if (!checked.length) return;
                const dialog = document.getElementById("shopping-checkout-dialog");
                const form = document.getElementById("shopping-checkout-form");
                document.getElementById("shopping-checkout-count").textContent = "В чеке будет " + checked.length + " отмеченных товаров.";
                form.elements.item_ids.value = JSON.stringify(checked.map((item) => item.id));
                form.elements.store_name.value = quickShoppingForm?.elements.store_name.value || checked[0]?.store_name || "";
                form.elements.receipt_total.value = "";
                // Budget recording is available in personal and shared workspaces alike.
                form.elements.add_to_budget.disabled = false;
                if (typeof dialog.showModal === "function") dialog.showModal();
              });
              purchaseAllButton.dataset.initialized = "true";
            }
          }
          const calendarStats = snapshot.calendar_agenda?.stats || {};
          const calendarStatsNode = document.getElementById("calendar-stats-summary");
          if (calendarStatsNode) calendarStatsNode.textContent = "Дел просрочено: " + Number(calendarStats.tasks_overdue || 0) + " · без срока: " + Number(calendarStats.tasks_undated || 0) + " · событий просрочено: " + Number(calendarStats.events_overdue || 0) + " · событий на 7 дней: " + Number(calendarStats.events_upcoming_7d || 0);
          const shoppingCount = document.getElementById("shopping-count");
          if (shoppingCount) shoppingCount.hidden = true;
          const storeSummary = document.getElementById("shopping-store-summary");
          if (storeSummary) {
            storeSummary.replaceChildren();
            storeSummary.hidden = true;
          }
          const groupedStores = new Map();
          filteredShoppingItems.forEach((item) => {
            const storeName = (item.store_name || "").trim() || "Без магазина";
            if (!groupedStores.has(storeName)) groupedStores.set(storeName, []);
            groupedStores.get(storeName).push(item);
          });
          const orderedStoreGroups = [...groupedStores.entries()].sort((a, b) => b[1].length - a[1].length || a[0].localeCompare(b[0], "ru"));
          if (!state.shoppingAccordionInitialized) {
            const availableStoreNames = new Set(orderedStoreGroups.map(([name]) => name));
            for (const savedName of [...state.expandedShoppingStores]) {
              if (!availableStoreNames.has(savedName)) state.expandedShoppingStores.delete(savedName);
            }
            if (orderedStoreGroups.length && !state.expandedShoppingStores.size) state.expandedShoppingStores.add(orderedStoreGroups[0][0]);
            state.shoppingAccordionInitialized = true;
            try { localStorage.setItem("fc-v2-shopping-expanded-stores", JSON.stringify([...state.expandedShoppingStores])); } catch (_) {}
          }
          const visibleShoppingItems = orderedStoreGroups.flatMap(([, items]) => items);
          const shoppingItemsToggle = document.getElementById("shopping-items-toggle");
          if (shoppingItemsToggle) { shoppingItemsToggle.hidden = true; shoppingItemsToggle.setAttribute("aria-expanded", "true"); }
          if (!visibleShoppingItems.length) {
            const empty = document.createElement("p"); empty.className = "fc-list-empty"; empty.textContent = "Список пока пуст."; shoppingList.append(empty);
          }
          if (shoppingFilterSummary) { shoppingFilterSummary.textContent = ""; shoppingFilterSummary.hidden = true; }
          orderedStoreGroups.forEach(([storeName, items]) => {
            const section = document.createElement("section"); section.className = "fc-shopping-store-accordion";
            const expanded = state.expandedShoppingStores.has(storeName);
            const pendingCount = items.filter((item) => !item.is_purchased).length;
            const heading = document.createElement("button"); heading.type = "button";
            heading.className = "fc-shopping-store-group" + (expanded ? " is-expanded" : "");
            heading.setAttribute("aria-expanded", String(expanded)); heading.textContent = storeName + " (" + pendingCount + ")";
            const rows = document.createElement("div"); rows.className = "fc-shopping-store-items"; rows.hidden = !expanded;
            heading.addEventListener("click", () => {
              const open = !state.expandedShoppingStores.has(storeName);
              if (open) state.expandedShoppingStores.add(storeName); else state.expandedShoppingStores.delete(storeName);
              try { localStorage.setItem("fc-v2-shopping-expanded-stores", JSON.stringify([...state.expandedShoppingStores])); } catch (_) {}
              heading.setAttribute("aria-expanded", String(open)); heading.classList.toggle("is-expanded", open); rows.hidden = !open;
            });
            section.append(heading, rows); shoppingList.append(section);
            items.forEach((item) => {
              const row = document.createElement("div"); row.className = "fc-data-row fc-shopping-row" + (item.is_purchased ? " is-purchased" : "");
              const checkbox = document.createElement("input"); checkbox.type = "checkbox"; checkbox.className = "fc-shopping-select";
              checkbox.checked = state.shoppingSelectionMode ? state.selectedShoppingIds.has(item.id) : Boolean(item.is_purchased);
              checkbox.setAttribute("aria-label", state.shoppingSelectionMode ? "Выбрать для удаления: " + item.title : (item.is_purchased ? "Снять отметку покупки: " : "Отметить купленным: ") + item.title);
              checkbox.addEventListener("change", async () => {
                if (state.shoppingSelectionMode) { if (checkbox.checked) state.selectedShoppingIds.add(item.id); else state.selectedShoppingIds.delete(item.id); updateShoppingSelectionControls(); return; }
                checkbox.disabled = true;
                try {
                  const updated = await apiRequest("/api/v2/shopping/items/" + item.id, { method: "PATCH", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ is_purchased: checkbox.checked }) });
                  // Patch the cached item and rerender from memory; avoid a 12-section snapshot fetch.
                  const cached = state.latestDashboardSnapshot?.shopping?.items?.find((entry) => Number(entry.id) === Number(item.id));
                  if (cached) Object.assign(cached, updated);
                  if (state.latestDashboardSnapshot?.shopping) {
                    state.latestDashboardSnapshot.shopping.active_count = state.latestDashboardSnapshot.shopping.items.filter((entry) => !entry.is_purchased).length;
                    renderDashboard(state.latestDashboardSnapshot);
                  }
                } catch (error) { checkbox.checked = !checkbox.checked; document.getElementById("dashboard-note").textContent = error.message; checkbox.disabled = false; }
              });
              const copy = document.createElement("span"); copy.className = "fc-shopping-copy";
              const title = document.createElement("strong"); title.textContent = item.title;
              copy.append(title);
              if (Number(snapshot.workspace_member_count || 0) > 1 && item.created_by_name) {
                const author = document.createElement("small");
                author.className = "fc-item-author";
                author.textContent = "Добавил: " + item.created_by_name;
                copy.append(author);
              }
              const edit = document.createElement("button"); edit.type = "button"; edit.className = "fc-text-button fc-shopping-edit"; edit.textContent = "✎"; edit.setAttribute("aria-label", "Редактировать: " + item.title);
              edit.addEventListener("click", () => {
                const dialog = document.getElementById("shopping-item-dialog"); const form = document.getElementById("shopping-item-edit-form");
                form.elements.item_id.value = String(item.id); form.elements.title.value = item.title || ""; form.elements.quantity.value = item.quantity || ""; form.elements.store_name.value = item.store_name || ""; form.elements.notes.value = item.notes || "";
                if (typeof dialog.showModal === "function") dialog.showModal(); else document.getElementById("dashboard-note").textContent = "Ваш браузер не поддерживает диалог редактирования.";
              });
              row.append(checkbox, copy);
              if (item.quantity) {
                const quantity = document.createElement("span");
                quantity.className = "fc-shopping-quantity-badge";
                quantity.textContent = item.quantity;
                row.append(quantity);
              }
              row.append(edit); rows.append(row);
            });
          });
          updateShoppingSelectionControls();
      
    };
  };
})();
