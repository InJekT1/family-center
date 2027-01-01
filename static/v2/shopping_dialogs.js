(() => {
  window.FCV2 = window.FCV2 || {};
  window.FCV2.initShoppingDialogs = function ({
    apiRequest, showDashboard, getSnapshot, selectedShoppingIds,
    loadShoppingFunds, loadShoppingReceipts, updateShoppingSelectionControls
  }) {
  document.querySelectorAll("[data-dialog-close]").forEach((button) => {
    button.addEventListener("click", () => {
      const dialog = document.getElementById(button.dataset.dialogClose);
      if (!dialog) return;
      if (typeof dialog.close === "function") dialog.close();
      else { dialog.removeAttribute("open"); dialog.style.display = ""; dialog.style.position = ""; dialog.style.zIndex = ""; dialog.style.inset = ""; }
    });
  });
  document.getElementById("shopping-item-edit-form")?.addEventListener("submit", async (event) => {
    event.preventDefault();
    const form = event.currentTarget;
    const values = new FormData(form);
    const id = Number(values.get("item_id"));
    const submit = form.querySelector('button[type="submit"]');
    submit.disabled = true;
    try {
      await apiRequest("/api/v2/shopping/items/" + id, { method: "PATCH", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ title: values.get("title"), quantity: values.get("quantity") || "", store_name: values.get("store_name") || "", notes: values.get("notes") || "" }) });
      document.getElementById("shopping-item-dialog").close();
      await showDashboard();
    } catch (error) { document.getElementById("dashboard-note").textContent = error.message; }
    finally { submit.disabled = false; }
  });
  document.getElementById("shopping-item-delete")?.addEventListener("click", async () => {
    const form = document.getElementById("shopping-item-edit-form");
    const id = Number(form.elements.item_id.value);
    const button = document.getElementById("shopping-item-delete");
    if (!id || !window.confirm("Удалить этот товар из списка?")) return;
    button.disabled = true;
    try { await apiRequest("/api/v2/shopping/items/" + id, { method: "DELETE" }); document.getElementById("shopping-item-dialog").close(); await showDashboard(); }
    catch (error) { document.getElementById("dashboard-note").textContent = error.message; }
    finally { button.disabled = false; }
  });
  document.getElementById("shopping-checkout-form")?.addEventListener("submit", async (event) => {
    event.preventDefault();
    const form = event.currentTarget;
    const values = new FormData(form);
    const amount = String(values.get("receipt_total") || "").trim();
    const itemIds = JSON.parse(values.get("item_ids") || "[]");
    if (!Array.isArray(itemIds) || !itemIds.length) {
      document.getElementById("dashboard-note").textContent = "Сначала отметьте купленные товары галочками.";
      return;
    }
    const store = String(values.get("store_name") || "").trim();
    const addToBudget = values.get("add_to_budget") !== null;
    const submit = form.querySelector('button[type="submit"]');
    if (!amount || !Number.isFinite(Number(amount)) || Number(amount) <= 0) {
      document.getElementById("dashboard-note").textContent = "Укажите сумму чека больше нуля."; form.elements.receipt_total.focus(); return;
    }
    submit.disabled = true;
    try {
      const receipt = await apiRequest("/api/v2/shopping/items/checkout", { method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ store_name: store, receipt_total: Number(Number(amount).toFixed(2)), add_to_budget: addToBudget,
          fund_account_id: values.get("fund_account_id") ? Number(values.get("fund_account_id")) : null,
          item_ids: JSON.parse(values.get("item_ids") || "[]") }) });
      document.getElementById("shopping-checkout-dialog").close();
      (JSON.parse(values.get("item_ids") || "[]") || []).forEach((id) => selectedShoppingIds.delete(id));
      await showDashboard();
      await loadShoppingFunds();
      if (document.getElementById("shopping-workspace")?.dataset.shoppingTab === "archive") await loadShoppingReceipts(true);
      updateShoppingSelectionControls();
      const count = itemIds.length;
      const countLabel = count % 10 === 1 && count % 100 !== 11 ? "товар" : (count % 10 >= 2 && count % 10 <= 4 && (count % 100 < 12 || count % 100 > 14) ? "товара" : "товаров");
      const formattedAmount = Number(amount).toLocaleString("ru-RU", { minimumFractionDigits: 0, maximumFractionDigits: 2 });
      document.getElementById("dashboard-note").textContent = "Чек закрыт: " + formattedAmount + " ₽ (" + count + " " + countLabel + ").";
    } catch (error) { document.getElementById("dashboard-note").textContent = error.message; }
    finally { submit.disabled = false; }
  });
  document.querySelectorAll(".fc-shopping-dialog").forEach((dialog) => {
    dialog.addEventListener("click", (event) => { if (event.target === dialog) dialog.close(); });
  });
  };
})();
