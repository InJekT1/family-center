(() => {
  window.FCV2 = window.FCV2 || {};
  window.FCV2.initShoppingManagement = function ({
    apiRequest, showDashboard, getSnapshot, renderDashboard, shoppingState
  }) {
    const receiptsList = document.getElementById("shopping-receipts-archive-list");
    const receiptsClear = document.getElementById("shopping-receipts-clear");
    let receiptsLoaded = false;
  async function loadShoppingReceipts(force = false) {
    if (!receiptsList || (receiptsLoaded && !force)) return;
    receiptsList.replaceChildren();
    const loading = document.createElement("p");
    loading.className = "fc-list-empty"; loading.textContent = "Загружаем чеки…";
    receiptsList.append(loading);
    try {
      const result = await apiRequest("/api/v2/shopping/items/receipts?limit=50");
      receiptsList.replaceChildren();
      receiptsLoaded = true;
      if (!result.items.length) {
        const empty = document.createElement("p");
        empty.className = "fc-list-empty"; empty.textContent = "Закрытых чеков пока нет.";
        receiptsList.append(empty);
      }
      result.items.forEach((receipt) => {
        const row = document.createElement("div"); row.className = "fc-data-row fc-shopping-receipt-row";
        const copy = document.createElement("span"); copy.className = "fc-shopping-copy";
        const title = document.createElement("strong"); title.textContent = receipt.store_name || "Покупка без магазина";
        const meta = document.createElement("small");
        meta.textContent = new Date(receipt.purchased_at).toLocaleDateString("ru-RU") + " · " + receipt.item_count + " позиций";
        const total = document.createElement("strong"); total.className = "fc-shopping-receipt-amount";
        total.textContent = Number(receipt.total).toLocaleString("ru-RU", { minimumFractionDigits: 2, maximumFractionDigits: 2 }) + " ₽";
        const open = document.createElement("button"); open.type = "button"; open.className = "fc-small-button"; open.textContent = "Открыть чек";
        open.addEventListener("click", async () => {
          open.disabled = true;
          try {
            const detail = await apiRequest("/api/v2/shopping/items/receipts/" + receipt.id);
            document.getElementById("shopping-receipt-title").textContent = "Чек №" + detail.id;
            document.getElementById("shopping-receipt-meta").textContent = (detail.store_name || "Без магазина") + " · " + new Date(detail.purchased_at).toLocaleString("ru-RU");
            const items = document.getElementById("shopping-receipt-items"); items.replaceChildren();
            detail.items.forEach((entry) => {
              const line = document.createElement("p"); line.className = "fc-data-row";
              line.textContent = entry.title + (entry.quantity ? " · " + entry.quantity : ""); items.append(line);
            });
            document.getElementById("shopping-receipt-total").textContent = "Итого: " + Number(detail.total).toLocaleString("ru-RU", { minimumFractionDigits: 2, maximumFractionDigits: 2 }) + " ₽";
            document.getElementById("shopping-receipt-repeat").dataset.receiptId = String(detail.id);
            document.getElementById("shopping-receipt-dialog").showModal();
          } catch (error) { document.getElementById("dashboard-note").textContent = error.message; }
          finally { open.disabled = false; }
        });
        copy.append(title, meta); row.append(copy, total, open); receiptsList.append(row);
      });
      if (receiptsClear) receiptsClear.hidden = result.items.length === 0;
      if (result.total > result.items.length) {
        const more = document.createElement("p"); more.className = "fc-list-empty";
        more.textContent = "Показаны последние " + result.items.length + " из " + result.total + " чеков.";
        receiptsList.append(more);
      }
    } catch (error) {
      receiptsLoaded = false; receiptsList.replaceChildren();
      const failed = document.createElement("p"); failed.className = "fc-list-empty";
      failed.textContent = error.message; receiptsList.append(failed);
    }
  }
  document.querySelector('[data-shopping-tab="archive"]')?.addEventListener("click", () => loadShoppingReceipts());
  document.getElementById("shopping-receipt-repeat")?.addEventListener("click", async (event) => {
    const button = event.currentTarget; const receiptId = button.dataset.receiptId;
    if (!receiptId) return; button.disabled = true;
    try {
      const result = await apiRequest("/api/v2/shopping/items/receipts/" + receiptId + "/repeat", { method: "POST" });
      document.getElementById("shopping-receipt-dialog").close(); await showDashboard();
      document.getElementById("dashboard-note").textContent = "В список добавлено товаров из чека: " + result.created_count + ".";
    } catch (error) { document.getElementById("dashboard-note").textContent = error.message; }
    finally { button.disabled = false; }
  });
  receiptsClear?.addEventListener("click", async () => {
    if (!window.confirm("Очистить историю чеков? Список покупок и финансовые операции останутся без изменений.")) return;
    receiptsClear.disabled = true;
    try {
      const result = await apiRequest("/api/v2/shopping/items/receipts", { method: "DELETE" });
      receiptsLoaded = false; await loadShoppingReceipts(true);
      document.getElementById("dashboard-note").textContent = "История чеков очищена. Удалено: " + result.deleted_count + ".";
    } catch (error) { document.getElementById("dashboard-note").textContent = error.message; }
    finally { receiptsClear.disabled = false; }
  });

  let shoppingFundItems = [];
  let shoppingFundDays = 1;
  const moneyText = (value) => Number(value || 0).toLocaleString("ru-RU", { maximumFractionDigits: 0 }) + " ₽";
  async function loadShoppingFunds() {
    try {
      const result = await apiRequest("/api/v2/finance/accounts/shopping-funds");
      shoppingFundItems = result.items || [];
      shoppingFundDays = Math.max(1, Number(result.days_until_salary || 1));
      const ids = { "Продукты": "products", "Дом и быт": "home" };
      shoppingFundItems.forEach((fund) => {
        const key = ids[fund.name]; if (!key) return;
        const card = document.querySelector('.fc-shopping-fund[data-fund-name="' + fund.name + '"]');
        const balance = document.getElementById("shopping-fund-" + key + "-balance");
        const limit = document.getElementById("shopping-fund-" + key + "-limit");
        if (balance) balance.textContent = Number(fund.balance).toLocaleString("ru-RU", { minimumFractionDigits: 0, maximumFractionDigits: 2 }) + " ₽";
        if (limit) limit.textContent = "Лимит: ~" + moneyText(fund.daily_limit) + "/день · осталось " + shoppingFundDays + " дн.";
        card?.classList.toggle("is-empty", fund.status !== "ok");
      });
      const select = document.getElementById("shopping-checkout-fund");
      if (select) {
        const selected = select.value;
        select.replaceChildren(new Option("Общий бюджет", ""));
        shoppingFundItems.forEach((fund) => select.add(new Option(fund.name, String(fund.id))));
        select.value = selected && shoppingFundItems.some((fund) => String(fund.id) === selected)
          ? selected : String(shoppingFundItems.find((fund) => fund.name === "Продукты")?.id || "");
      }
    } catch (error) {
      document.querySelectorAll(".fc-shopping-fund-limit").forEach((node) => { node.textContent = error.message; });
    }
  }
  document.querySelectorAll("[data-fund-topup]").forEach((button) => {
    button.addEventListener("click", async () => {
      await loadShoppingFunds();
      const fund = shoppingFundItems.find((item) => item.name === button.dataset.fundTopup);
      if (!fund) { document.getElementById("dashboard-note").textContent = "Не удалось загрузить фонд."; return; }
      const form = document.getElementById("shopping-fund-topup-form");
      form.reset(); form.elements.account_id.value = String(fund.id);
      document.getElementById("shopping-fund-topup-title").textContent = "Пополнить · " + fund.name;
      const error = document.getElementById("shopping-fund-topup-error"); error.hidden = true;
      document.getElementById("shopping-fund-topup-dialog").showModal();
    });
  });
  document.getElementById("shopping-fund-topup-form")?.addEventListener("submit", async (event) => {
    event.preventDefault();
    const form = event.currentTarget, values = new FormData(form);
    const accountId = Number(values.get("account_id")), amount = Number(values.get("amount"));
    const button = form.querySelector('button[type="submit"]'), error = document.getElementById("shopping-fund-topup-error");
    if (!accountId || !Number.isFinite(amount) || amount <= 0) { error.textContent = "Укажите сумму больше нуля."; error.hidden = false; return; }
    button.disabled = true; error.hidden = true;
    try {
      await apiRequest("/api/v2/finance/accounts/shopping-funds/" + accountId + "/topup", {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ action: "add", amount: Number(amount.toFixed(2)), comment: "Пополнение фонда из общего бюджета" })
      });
      document.getElementById("shopping-fund-topup-dialog").close();
      await loadShoppingFunds();
    } catch (failure) { error.textContent = failure.message; error.hidden = false; }
    finally { button.disabled = false; }
  });
  loadShoppingFunds();

  const shoppingStoreDialog = document.getElementById("shopping-stores-dialog");
  const shoppingStoreManagerList = document.getElementById("shopping-stores-manage-list");

  async function renderShoppingStoreManager() {
    if (!shoppingStoreManagerList) return;
    shoppingStoreManagerList.replaceChildren();
    try {
      const result = await apiRequest("/api/v2/shopping/items/stores");
      if (!result.items?.length) {
        const empty = document.createElement("p");
        empty.className = "fc-list-empty";
        empty.textContent = "Магазинов пока нет. Добавьте первый выше.";
        shoppingStoreManagerList.append(empty);
        return;
      }
      result.items.forEach((store) => {
        const row = document.createElement("div");
        row.className = "fc-shopping-store-row";
        const input = document.createElement("input");
        input.value = store.store_name;
        input.maxLength = 100;
        input.setAttribute("aria-label", "Название магазина " + store.store_name);
        const save = document.createElement("button");
        save.type = "button"; save.className = "fc-small-button"; save.textContent = "Сохранить";
        save.addEventListener("click", async () => {
          save.disabled = true;
          try {
            await apiRequest("/api/v2/shopping/items/stores/" + store.id, {
              method: "PATCH", headers: { "Content-Type": "application/json" },
              body: JSON.stringify({ name: input.value })
            });
            await renderShoppingStoreManager();
            await showDashboard();
          } catch (error) {
            document.getElementById("dashboard-note").textContent = error.message;
            save.disabled = false;
          }
        });
        const remove = document.createElement("button");
        remove.type = "button"; remove.className = "fc-text-button"; remove.textContent = "Удалить";
        remove.addEventListener("click", async () => {
          if (!window.confirm("Удалить магазин «" + store.store_name + "»? История чеков сохранится.")) return;
          remove.disabled = true;
          try {
            await apiRequest("/api/v2/shopping/items/stores/" + store.id, { method: "DELETE" });
            await renderShoppingStoreManager();
            await showDashboard();
          } catch (error) {
            document.getElementById("dashboard-note").textContent = error.message;
            remove.disabled = false;
          }
        });
        row.append(input, save, remove);
        shoppingStoreManagerList.append(row);
      });
    } catch (error) {
      shoppingStoreManagerList.textContent = error.message;
    }
  }

  document.getElementById("shopping-stores-manage")?.addEventListener("click", async () => {
    if (typeof shoppingStoreDialog?.showModal === "function") shoppingStoreDialog.showModal();
    await renderShoppingStoreManager();
  });

  document.getElementById("shopping-store-create-form")?.addEventListener("submit", async (event) => {
    event.preventDefault();
    const form = event.currentTarget;
    const input = form.elements.name;
    const button = form.querySelector('button[type="submit"]');
    button.disabled = true;
    try {
      await apiRequest("/api/v2/shopping/items/stores", {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ name: input.value })
      });
      form.reset();
      await renderShoppingStoreManager();
      await showDashboard();
    } catch (error) {
      document.getElementById("dashboard-note").textContent = error.message;
    } finally {
      button.disabled = false;
    }
  });

  const updateShoppingSelectionControls = () => {
    const count = shoppingState.selectedIds.size;
    const selectionBar = document.getElementById("shopping-selection-bar");
    if (selectionBar) selectionBar.hidden = !shoppingState.selectionMode && count === 0;
    const selectionToggle = document.getElementById("shopping-selection-toggle");
    if (selectionToggle) {
      selectionToggle.textContent = shoppingState.selectionMode || count ? "Готово" : "Выбрать";
      selectionToggle.setAttribute("aria-expanded", String(shoppingState.selectionMode || count > 0));
    }

    const countNode = document.getElementById("shopping-selected-count");
    const deleteButton = document.getElementById("shopping-delete-selected");
    const selectAll = document.getElementById("shopping-select-all");
    if (countNode) countNode.textContent = "Выбрано: " + count;
    if (deleteButton) deleteButton.disabled = count === 0;
    const visible = getSnapshot()?.shopping?.items || [];
    if (selectAll) {
      selectAll.checked = visible.length > 0 && visible.every((item) => shoppingState.selectedIds.has(item.id));
      selectAll.indeterminate = count > 0 && !selectAll.checked;
    }
  };
  const shoppingTrashDialog = document.getElementById("shopping-trash-dialog");
  document.getElementById("shopping-trash-open")?.addEventListener("click", () => {
    if (typeof shoppingTrashDialog?.showModal === "function") shoppingTrashDialog.showModal();
  });
  document.getElementById("shopping-trash-select")?.addEventListener("click", () => {
    shoppingState.selectionMode = true;
    shoppingTrashDialog?.close();
    if (getSnapshot()) renderDashboard(getSnapshot());
    updateShoppingSelectionControls();
  });
  document.getElementById("shopping-selection-toggle")?.addEventListener("click", () => {
    shoppingState.selectionMode = !shoppingState.selectionMode;
    if (!shoppingState.selectionMode) shoppingState.selectedIds.clear();
    if (getSnapshot()) renderDashboard(getSnapshot());
    updateShoppingSelectionControls();
  });
  document.getElementById("shopping-select-all")?.addEventListener("change", (event) => {
    const items = getSnapshot()?.shopping?.items || [];
    if (event.currentTarget.checked) items.forEach((item) => shoppingState.selectedIds.add(item.id));
    else shoppingState.selectedIds.clear();
    if (getSnapshot()) renderDashboard(getSnapshot());
    updateShoppingSelectionControls();
  });
  const deleteShoppingItems = async (ids) => {
    if (!ids.length) return;
    const button = document.getElementById("shopping-delete-selected");
    if (button) button.disabled = true;
    try {
      const results = await Promise.allSettled(ids.map((id) => apiRequest("/api/v2/shopping/items/" + id, { method: "DELETE" })));
      const failed = results.filter((result) => result.status === "rejected");
      if (failed.length) throw new Error("Не удалось удалить " + failed.length + " из " + ids.length + " товаров.");
      ids.forEach((id) => shoppingState.selectedIds.delete(id));
      await showDashboard();
      updateShoppingSelectionControls();
    } catch (error) {
      document.getElementById("dashboard-note").textContent = "Удалено не всё: " + error.message;
      await showDashboard();
    } finally { if (button) button.disabled = shoppingState.selectedIds.size === 0; }
  };
  document.getElementById("shopping-delete-selected")?.addEventListener("click", () => {
    const ids = [...shoppingState.selectedIds];
    if (ids.length && window.confirm("Удалить выбранные товары (" + ids.length + ")?")) deleteShoppingItems(ids);
  });
  document.getElementById("shopping-trash-delete-all")?.addEventListener("click", () => {
    const ids = (getSnapshot()?.shopping?.items || []).map((item) => item.id);
    if (!ids.length) {
      document.getElementById("dashboard-note").textContent = "Корзина уже пуста.";
      shoppingTrashDialog?.close();
      return;
    }
    if (!window.confirm("Удалить всю корзину (" + ids.length + " товаров)? Это действие нельзя отменить.")) return;
    shoppingTrashDialog?.close();
    shoppingState.selectedIds.clear();
    shoppingState.selectionMode = false;
    deleteShoppingItems(ids);
  });

    return {
      loadShoppingReceipts,
      loadShoppingFunds,
      renderShoppingStoreManager,
      updateShoppingSelectionControls
    };
  };
})();
