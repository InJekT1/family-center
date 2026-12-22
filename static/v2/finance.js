(() => {
  const money = (amount) => new Intl.NumberFormat("ru-RU", {
    style: "currency", currency: "RUB", maximumFractionDigits: 2
  }).format(Number(amount || 0));

  let financeCycleForEditor = null;

  const appendFinanceIncomeRow = (container, contributors, entry = {}) => {
    if (!contributors.length) return;
    const row = document.createElement("div");
    row.className = "fc-finance-income-row";
    const member = document.createElement("select");
    member.name = "user_id";
    member.setAttribute("aria-label", "Участник семьи");
    contributors.forEach((person) => {
      const option = document.createElement("option");
      option.value = String(person.user_id);
      option.textContent = person.display_name;
      member.append(option);
    });
    member.value = String(entry.user_id ?? contributors[0].user_id);
    const day = document.createElement("input");
    day.type = "number";
    day.name = "day_of_month";
    day.min = "1";
    day.max = "31";
    day.required = true;
    day.value = entry.day_of_month ?? "";
    day.placeholder = "День";
    day.setAttribute("aria-label", "День поступления");
    const title = document.createElement("input");
    title.type = "text";
    title.name = "title";
    title.maxLength = 80;
    title.required = true;
    title.value = entry.title || "Поступление";
    title.placeholder = "Название";
    title.setAttribute("aria-label", "Название поступления");
    const remove = document.createElement("button");
    remove.type = "button";
    remove.className = "fc-small-button";
    remove.textContent = "Убрать";
    remove.addEventListener("click", () => row.remove());
    row.append(member, day, title, remove);
    container.append(row);
  };


  const renderFinance = (finance, isAdmin = false, context = {}) => {
    const { apiRequest, showDashboard } = context;
    const summary = finance?.summary || {};
    document.getElementById("finance-income").textContent = money(summary.income);
    document.getElementById("finance-expense").textContent = money(summary.expense);
    document.getElementById("finance-balance").textContent = money(summary.balance);
    document.getElementById("finance-personal").textContent = money(summary.personal_expense);
    const period = summary.period || {};
    document.getElementById("finance-period").textContent =
      (period.start_date || "—") + " — " + (period.end_date || "—") +
      (period.status === "closed" ? " · закрыт" : " · открыт");
    const closeButton = document.getElementById("finance-period-close");
    const reopenButton = document.getElementById("finance-period-reopen");
    closeButton.hidden = !isAdmin || period.status === "closed";
    reopenButton.hidden = !isAdmin || period.status !== "closed";
    const snapshotNode = document.getElementById("finance-close-snapshot");
    snapshotNode.replaceChildren();
    const snapshot = period.close_snapshot;
    snapshotNode.hidden = !snapshot;
    if (snapshot) {
      const heading = document.createElement("strong");
      heading.textContent = "Итоги последнего закрытия";
      const totals = document.createElement("p");
      totals.textContent = "Доходы: " + money(snapshot.income) + " · расходы: " +
        money(snapshot.expense) + " · остаток: " + money(snapshot.balance);
      snapshotNode.append(heading, totals);
      Object.entries(snapshot.category_totals || {}).forEach(([category, values]) => {
        const line = document.createElement("p");
        line.textContent = category + ": +" + money(values.income) + " / −" + money(values.expense);
        snapshotNode.append(line);
      });
      (snapshot.income_by_member || []).forEach((member) => {
        const line = document.createElement("p");
        line.textContent = member.display_name + ": доход " + money(member.amount);
        snapshotNode.append(line);
      });
      const count = document.createElement("small");
      count.textContent = "Учтено общих операций: " + Number(snapshot.transaction_count || 0);
      snapshotNode.append(count);
    }

    const cycle = finance?.cycle || {};
    financeCycleForEditor = cycle;
    const cycleSummary = document.getElementById("finance-cycle-summary");
    const cycleForm = document.getElementById("finance-cycle-form");
    const cycleRows = document.getElementById("finance-income-date-rows");
    const addIncomeDate = document.getElementById("finance-add-income-date");
    const cycleNote = document.getElementById("finance-cycle-note");
    const contributors = cycle.contributors || [];
    const configured = (cycle.income_dates || []).length;
    cycleSummary.replaceChildren();
    const closeDay = document.createElement("p");
    closeDay.textContent = "Период закрывается " + (cycle.close_day || 9) +
      "-го числа. Следующий цикл начинается на следующий день.";
    cycleSummary.append(closeDay);
    contributors.forEach((person) => {
      const line = document.createElement("p");
      const dates = (person.income_dates || []).map((item) =>
        item.day_of_month + " — " + item.title
      );
      line.textContent = person.display_name + ": " + (dates.length ? dates.join("; ") : "даты не заданы");
      cycleSummary.append(line);
    });
    cycleForm.hidden = !isAdmin;
    addIncomeDate.hidden = !isAdmin;
    cycleRows.replaceChildren();
    if (isAdmin) {
      (cycle.income_dates || []).forEach((item) =>
        appendFinanceIncomeRow(cycleRows, contributors, item)
      );
      if (!configured) {
        const hint = document.createElement("p");
        hint.className = "fc-form-hint";
        hint.textContent = "Добавьте даты поступлений членов семьи. Если оставить список пустым, будет использоваться стандартный цикл до 9-го числа.";
        cycleRows.append(hint);
      }
    }
    cycleNote.textContent = "";

    const transactions = document.getElementById("finance-transactions");
    transactions.replaceChildren();
    const rows = summary.transactions || [];
    if (!rows.length) {
      const empty = document.createElement("p");
      empty.className = "fc-list-empty";
      empty.textContent = "Операций пока нет.";
      transactions.append(empty);
    }
    rows.slice(0, 5).forEach((item) => {
      const row = document.createElement("div");
      row.className = "fc-finance-row";
      const label = document.createElement("span");
      label.textContent = item.category + (item.comment ? " · " + item.comment : "");
      const amount = document.createElement("strong");
      amount.textContent = (item.entry_type === "income" ? "+" : "−") + money(item.amount);
      amount.className = item.entry_type === "income" ? "is-income" : "is-expense";
      row.append(label, amount);
      transactions.append(row);
    });

    const accounts = document.getElementById("finance-accounts");
    accounts.replaceChildren();
    const accountItems = finance?.accounts?.items || [];
    if (!accountItems.length) {
      const empty = document.createElement("p");
      empty.className = "fc-list-empty";
      empty.textContent = "Фондов пока нет.";
      accounts.append(empty);
    }
    accountItems.forEach((account) => {
      const row = document.createElement("div");
      row.className = "fc-finance-account-row";
      const name = document.createElement("strong");
      name.textContent = account.name;
      const balance = document.createElement("span");
      balance.textContent = money(account.balance) + (account.target_amount ? " / " + money(account.target_amount) : "");
      const amount = document.createElement("input");
      amount.type = "number"; amount.min = "0.01"; amount.step = "0.01";
      amount.placeholder = "Сумма"; amount.setAttribute("aria-label", "Сумма для " + account.name);
      const add = document.createElement("button");
      add.type = "button"; add.textContent = "+";
      const subtract = document.createElement("button");
      subtract.type = "button"; subtract.textContent = "−";
      const adjust = async (action, button) => {
        if (!(Number(amount.value) > 0)) { amount.focus(); return; }
        button.disabled = true;
        try {
          await apiRequest("/api/v2/finance/accounts/" + account.id + "/adjust", {
            method: "POST", headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ action, amount: Number(amount.value), comment: "" })
          });
          await showDashboard();
        } catch (error) {
          document.getElementById("dashboard-note").textContent = error.message;
        } finally { button.disabled = false; }
      };
      add.addEventListener("click", () => adjust("add", add));
      subtract.addEventListener("click", () => adjust("subtract", subtract));
      row.append(name, balance, amount, add, subtract);
      accounts.append(row);
    });

    const mandatory = document.getElementById("finance-mandatory");
    mandatory.replaceChildren();
    const mandatoryItems = finance?.mandatory?.items || [];
    const paidIds = new Set((finance?.mandatoryRuns?.items || []).map((run) => run.mandatory_payment_id));
    if (!mandatoryItems.length) {
      const empty = document.createElement("p");
      empty.className = "fc-list-empty";
      empty.textContent = "Обязательных платежей пока нет.";
      mandatory.append(empty);
    }
    mandatoryItems.forEach((payment) => {
      const row = document.createElement("div");
      row.className = "fc-finance-row";
      const label = document.createElement("span");
      label.textContent = payment.title + " · до " + payment.due_day + " числа · " + money(payment.expected_amount);
      const button = document.createElement("button");
      button.type = "button";
      button.className = "fc-small-button";
      button.textContent = paidIds.has(payment.id) ? "Оплачено" : "Оплатить";
      button.disabled = paidIds.has(payment.id);
      button.addEventListener("click", async () => {
        button.disabled = true;
        try {
          await apiRequest("/api/v2/finance/mandatory/" + payment.id + "/pay", { method: "POST" });
          await showDashboard();
        } catch (error) {
          document.getElementById("dashboard-note").textContent = error.message;
          button.disabled = false;
        }
      });
      row.append(label, button);
      mandatory.append(row);
    });
  };

  const addIncomeDate = () => {
    const rows = document.getElementById("finance-income-date-rows");
    const contributors = financeCycleForEditor?.contributors || [];
    appendFinanceIncomeRow(rows, contributors);
    rows.querySelector(".fc-finance-income-row:last-child input[name='day_of_month']")?.focus();
  };

  window.FCV2Finance = { render: renderFinance, addIncomeDate };
})();
