(() => {
  window.FCV2 = window.FCV2 || {};
  window.FCV2.initFinanceForms = function ({ apiRequest, showDashboard }) {
  document.getElementById("finance-add-income-date")?.addEventListener("click", () => {
    window.FCV2Finance.addIncomeDate();
  });

  const changeFinancePeriod = async (action, confirmation, button) => {
    if (!window.confirm(confirmation)) return;
    button.disabled = true;
    try {
      await apiRequest("/api/v2/finance/period/" + action, { method: "POST" });
      await showDashboard();
    } catch (error) {
      document.getElementById("dashboard-note").textContent = error.message;
    } finally {
      button.disabled = false;
    }
  };
  document.getElementById("finance-period-reopen")?.addEventListener("click", (event) => {
    changeFinancePeriod("reopen", "Открыть закрытый период снова? Можно будет продолжить добавлять операции.", event.currentTarget);
  });

  document.getElementById("finance-cycle-form")?.addEventListener("submit", async (event) => {
    event.preventDefault();
    const form = event.currentTarget;
    const button = form.querySelector("button[type='submit']");
    const rows = [...form.querySelectorAll(".fc-finance-income-row")];
    const incomeDates = rows.map((row) => ({
      user_id: Number(row.querySelector("[name='user_id']").value),
      day_of_month: Number(row.querySelector("[name='day_of_month']").value),
      title: row.querySelector("[name='title']").value.trim()
    }));
    if (incomeDates.some((item) => !item.user_id || !item.day_of_month || !item.title)) {
      document.getElementById("finance-cycle-note").textContent = "Заполните участника, день и название каждого поступления.";
      return;
    }
    button.disabled = true;
    try {
      await apiRequest("/api/v2/finance/cycle", {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          income_dates: incomeDates,
          close_day: Number(form.elements.close_day.value),
          cycle_mode: String(form.elements.cycle_mode.value)
        })
      });
      document.getElementById("finance-cycle-note").textContent = "Даты сохранены.";
      await showDashboard();
    } catch (error) {
      document.getElementById("finance-cycle-note").textContent = error.message;
    } finally {
      button.disabled = false;
    }
  });

  document.getElementById("quick-finance-form")?.addEventListener("submit", async (event) => {
    event.preventDefault();
    const form = event.currentTarget;
    const values = new FormData(form);
    const button = form.querySelector("button");
    button.disabled = true;
    try {
      await apiRequest("/api/v2/finance/transactions", {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          entry_type: values.get("entry_type"), category: values.get("category"),
          amount: Number(values.get("amount")), comment: values.get("comment") || "",
          occurred_on: values.get("occurred_on") || null,
          is_personal: values.get("is_personal") === "on"
        })
      });
      form.reset();
      await showDashboard();
    } catch (error) {
      document.getElementById("dashboard-note").textContent = error.message;
    } finally { button.disabled = false; }
  });

  document.getElementById("quick-finance-account-form")?.addEventListener("submit", async (event) => {
    event.preventDefault();
    const form = event.currentTarget;
    const values = new FormData(form);
    const button = form.querySelector("button");
    button.disabled = true;
    try {
      await apiRequest("/api/v2/finance/accounts", {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          name: values.get("name"), target_amount: Number(values.get("target_amount") || 0),
          is_shared: values.get("is_shared") === "on"
        })
      });
      form.reset();
      await showDashboard();
    } catch (error) {
      document.getElementById("dashboard-note").textContent = error.message;
    } finally { button.disabled = false; }
  });

  document.getElementById("finance-account-transfer-form")?.addEventListener("submit", async (event) => {
    event.preventDefault();
    const form = event.currentTarget;
    const values = new FormData(form);
    const button = form.querySelector("button[type='submit']");
    const source = values.get("source_account_id");
    const destination = values.get("destination_account_id");
    const amount = Number(values.get("amount"));
    if (!source || !destination || source === destination) {
      document.getElementById("dashboard-note").textContent = "Выберите два разных счёта.";
      return;
    }
    if (!Number.isFinite(amount) || amount <= 0) {
      form.elements.amount.focus();
      return;
    }
    button.disabled = true;
    try {
      await apiRequest("/api/v2/finance/accounts/transfer", {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          source_account_id: Number(source), destination_account_id: Number(destination),
          amount, comment: values.get("comment") || ""
        })
      });
      form.elements.amount.value = "";
      form.elements.comment.value = "";
      await showDashboard();
      document.getElementById("dashboard-note").textContent = "Перевод между счетами выполнен.";
    } catch (error) {
      document.getElementById("dashboard-note").textContent = error.message;
    } finally { button.disabled = false; }
  });

  document.getElementById("quick-finance-mandatory-form")?.addEventListener("submit", async (event) => {
    event.preventDefault();
    const form = event.currentTarget;
    const values = new FormData(form);
    const button = form.querySelector("button");
    button.disabled = true;
    try {
      await apiRequest("/api/v2/finance/mandatory", {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          title: values.get("title"), expected_amount: Number(values.get("expected_amount")),
          due_day: Number(values.get("due_day") || 1), category: values.get("category") || "Обязательные платежи",
          is_shared: values.get("is_shared") === "on"
        })
      });
      form.reset();
      await showDashboard();
    } catch (error) {
      document.getElementById("dashboard-note").textContent = error.message;
    } finally { button.disabled = false; }
  });

  };
})();
