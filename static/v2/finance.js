(() => {
  const money = (amount) => new Intl.NumberFormat("ru-RU", {
    style: "currency", currency: "RUB", maximumFractionDigits: 2
  }).format(Number(amount || 0));

  let financeCycleForEditor = null;
  let financeBreakdownSequence = 0;
  const financeTrendCache = new Map();
  const financeBreakdownCache = new Map();
  let financeAnalyticsVersion = "";
  const invalidateFinanceAnalytics = () => { financeTrendCache.clear(); financeBreakdownCache.clear(); };
  let financeTransactionsRows = [];
  let financeTransactionsExpanded = false;
  const FINANCE_INITIAL_ROWS = 10;
  let financeApiRequest = null;
  let financeRefreshDashboard = null;

  const renderTransactionList = () => {
    const node = document.getElementById("finance-transactions");
    if (!node) return;
    const search = document.getElementById("finance-transaction-search")?.value.trim().toLocaleLowerCase("ru") || "";
    const type = document.getElementById("finance-transaction-type")?.value || "all";
    const rows = financeTransactionsRows.filter((item) => {
      const text = [item.category, item.comment].join(" ").toLocaleLowerCase("ru");
      return (!search || text.includes(search)) && (type === "all" || item.entry_type === type);
    }).sort((a, b) => {
      const aTime = Date.parse(a.occurred_at || "");
      const bTime = Date.parse(b.occurred_at || "");
      const safeA = Number.isFinite(aTime) ? aTime : Number.NEGATIVE_INFINITY;
      const safeB = Number.isFinite(bTime) ? bTime : Number.NEGATIVE_INFINITY;
      return safeB - safeA || Number(b.id || 0) - Number(a.id || 0);
    });
    node.replaceChildren();
    const income = rows.filter((item) => item.entry_type === "income").reduce((sum, item) => sum + Number(item.amount || 0), 0);
    const expense = rows.filter((item) => item.entry_type === "expense").reduce((sum, item) => sum + Number(item.amount || 0), 0);
    const expenseCategories = new Map();
    rows.filter((item) => item.entry_type === "expense").forEach((item) => {
      const category = String(item.category || "Без категории");
      expenseCategories.set(category, (expenseCategories.get(category) || 0) + Number(item.amount || 0));
    });
    const topExpense = [...expenseCategories.entries()].sort((a, b) => b[1] - a[1])[0];
    const average = rows.length ? rows.reduce((sum, item) => sum + Number(item.amount || 0), 0) / rows.length : 0;
    const summary = document.getElementById("finance-filter-summary");
    if (summary) {
      summary.textContent = rows.length + " операций · доходы " + money(income) + " · расходы " + money(expense) + " · баланс " + money(income - expense);
      summary.title = "Средняя операция: " + money(average) + (topExpense ? " · крупнейшая категория расходов: " + topExpense[0] + " (" + money(topExpense[1]) + ")" : "");
    }
    const toggle = document.getElementById("finance-transactions-toggle");
    const visibleRows = financeTransactionsExpanded ? rows : rows.slice(0, FINANCE_INITIAL_ROWS);
    if (toggle) {
      toggle.hidden = rows.length <= FINANCE_INITIAL_ROWS;
      toggle.textContent = financeTransactionsExpanded ? "Свернуть операции" : "Показать ещё (" + (rows.length - FINANCE_INITIAL_ROWS) + ")";
      toggle.setAttribute("aria-expanded", String(financeTransactionsExpanded));
    }
    if (!rows.length) {
      const empty = document.createElement("p");
      empty.className = "fc-list-empty";
      empty.textContent = financeTransactionsRows.length ? "По фильтру операций нет." : "Операций пока нет.";
      node.append(empty);
    }
    visibleRows.forEach((item) => {
      const row = document.createElement("div");
      row.className = "fc-finance-row";
      const copy = document.createElement("span");
      copy.className = "fc-finance-row-copy";
      const label = document.createElement("span");
      label.textContent = item.category + (item.comment ? " · " + item.comment : "");
      const occurredAt = item.occurred_at ? new Date(item.occurred_at) : null;
      if (occurredAt && Number.isFinite(occurredAt.getTime())) {
        const date = document.createElement("small");
        date.className = "fc-finance-row-date";
        date.textContent = new Intl.DateTimeFormat("ru-RU", { day: "numeric", month: "short", year: "numeric" }).format(occurredAt);
        copy.append(label, date);
      } else {
        copy.append(label);
      }
      const amount = document.createElement("strong");
      amount.textContent = (item.entry_type === "income" ? "+" : "−") + money(item.amount);
      amount.className = item.entry_type === "income" ? "is-income" : "is-expense";
      row.append(copy, amount);
      const edit = document.createElement("button");
      edit.type = "button";
      edit.className = "fc-text-button";
      edit.textContent = "Изменить";
      edit.setAttribute("aria-label", "Изменить операцию: " + item.category);
      edit.addEventListener("click", () => {
        if (!financeApiRequest || row.querySelector(".fc-finance-edit-form")) return;
        const form = document.createElement("form");
        form.className = "fc-finance-edit-form";
        const categoryInput = document.createElement("input");
        categoryInput.type = "text"; categoryInput.required = true; categoryInput.maxLength = 80;
        categoryInput.value = item.category; categoryInput.setAttribute("aria-label", "Категория");
        const amountInput = document.createElement("input");
        amountInput.type = "text"; amountInput.inputMode = "decimal"; amountInput.required = true;
        amountInput.value = String(item.amount); amountInput.setAttribute("aria-label", "Сумма");
        const commentInput = document.createElement("input");
        commentInput.type = "text"; commentInput.maxLength = 500; commentInput.value = item.comment || "";
        commentInput.setAttribute("aria-label", "Комментарий");
        const errorNode = document.createElement("p"); errorNode.className = "fc-list-empty"; errorNode.hidden = true;
        const save = document.createElement("button"); save.type = "submit"; save.className = "fc-text-button"; save.textContent = "Сохранить";
        const cancel = document.createElement("button"); cancel.type = "button"; cancel.className = "fc-text-button"; cancel.textContent = "Отмена";
        cancel.addEventListener("click", () => form.remove());
        form.append(categoryInput, amountInput, commentInput, save, cancel, errorNode);
        row.append(form);
        form.addEventListener("submit", async (event) => {
          event.preventDefault();
          const rawAmount = amountInput.value.trim();
          if (!/^\d+([.,]\d{1,2})?$/.test(rawAmount)) {
            errorNode.textContent = "Введите положительную сумму с точностью до копеек."; errorNode.hidden = false; return;
          }
          const nextAmount = Number(rawAmount.replace(",", "."));
          if (!Number.isFinite(nextAmount) || nextAmount <= 0) {
            errorNode.textContent = "Сумма должна быть больше нуля."; errorNode.hidden = false; return;
          }
          if (!categoryInput.value.trim()) {
            errorNode.textContent = "Укажите категорию."; errorNode.hidden = false; return;
          }
          save.disabled = true; cancel.disabled = true; errorNode.hidden = true;
          try {
            await financeApiRequest("/api/v2/finance/transactions/" + item.id, {
              method: "PATCH", headers: { "Content-Type": "application/json" },
              body: JSON.stringify({ category: categoryInput.value.trim(), amount: nextAmount, comment: commentInput.value.trim() })
            });
            invalidateFinanceAnalytics();
            await financeRefreshDashboard?.();
          } catch (error) {
            errorNode.textContent = error.message || "Не удалось сохранить операцию."; errorNode.hidden = false;
            save.disabled = false; cancel.disabled = false;
          }
        });
        categoryInput.focus();
      });
      row.append(edit);
      const remove = document.createElement("button");
      remove.type = "button"; remove.className = "fc-text-button"; remove.textContent = "Удалить";
      remove.setAttribute("aria-label", "Удалить операцию: " + item.category);
      let removeConfirmTimer = null;
      const resetRemoveConfirmation = () => {
        if (removeConfirmTimer !== null) window.clearTimeout(removeConfirmTimer);
        removeConfirmTimer = null;
        remove.dataset.confirm = "no";
        remove.textContent = "Удалить";
        remove.setAttribute("aria-label", "Удалить операцию: " + item.category);
      };
      remove.addEventListener("click", async () => {
        if (!financeApiRequest) return;
        if (remove.dataset.confirm !== "yes") {
          remove.dataset.confirm = "yes"; remove.textContent = "Точно?";
          remove.setAttribute("aria-label", "Подтвердить удаление операции");
          removeConfirmTimer = window.setTimeout(resetRemoveConfirmation, 4000);
          return;
        }
        if (removeConfirmTimer !== null) window.clearTimeout(removeConfirmTimer);
        removeConfirmTimer = null;
        remove.disabled = true;
        try {
          await financeApiRequest("/api/v2/finance/transactions/" + item.id, { method: "DELETE" });
          invalidateFinanceAnalytics();
          await financeRefreshDashboard?.();
        } catch (error) {
          const note = document.getElementById("dashboard-note");
          if (note) note.textContent = error.message || "Не удалось архивировать операцию.";
          remove.disabled = false; resetRemoveConfirmation();
        }
      });
      row.append(remove);
      node.append(row);
    });
  };

  const loadFinanceBreakdown = async (periodId, apiRequest) => {
    const node = document.getElementById("finance-breakdown");
    if (!node || !apiRequest || !periodId) return;
    const cacheKey = String(periodId) + ":" + financeAnalyticsVersion;
    if (financeBreakdownCache.has(cacheKey)) {
      node.replaceChildren();
      node.append(financeBreakdownCache.get(cacheKey).cloneNode(true));
      return;
    }
    const sequence = ++financeBreakdownSequence;
    node.replaceChildren();
    const loading = document.createElement("p");
    loading.className = "fc-list-empty";
    loading.textContent = "Загружаем аналитику периода…";
    node.append(loading);
    try {
      const data = await apiRequest("/api/v2/finance/breakdown?period_id=" + encodeURIComponent(periodId));
      if (sequence !== financeBreakdownSequence) return;
      node.replaceChildren();
      [["shared", "Общий бюджет"], ["personal", "Личные операции"]].forEach(([key, title]) => {
        const scope = data[key] || {};
        const heading = document.createElement("strong");
        heading.textContent = title;
        const totals = document.createElement("p");
        totals.textContent = "Доходы " + money(scope.income) + " · расходы " +
          money(scope.expense) + " · остаток " + money(scope.balance);
        node.append(heading, totals);
        Object.entries(scope.by_category || {})
          .sort((a, b) => b[1].expense - a[1].expense)
          .forEach(([category, values]) => {
            const line = document.createElement("p");
            const share = Math.max(0, Math.min(100, Number(values.expense_share_percent || 0)));
            line.textContent = category + ": доход " + money(values.income) +
              " · расход " + money(values.expense) + " · " + share.toLocaleString("ru-RU") + "% расходов";
            const track = document.createElement("div");
            track.className = "fc-english-progress fc-finance-category-track";
            track.setAttribute("role", "progressbar");
            track.setAttribute("aria-label", "Доля расходов категории " + category);
            track.setAttribute("aria-valuemin", "0");
            track.setAttribute("aria-valuemax", "100");
            track.setAttribute("aria-valuenow", String(share));
            const progress = document.createElement("span");
            progress.style.width = share + "%";
            track.append(progress);
            node.append(line, track);
          });
      });
      if (data.comparison) {
        const heading = document.createElement("strong");
        heading.textContent = "Сравнение с предыдущим периодом";
        const range = document.createElement("p");
        range.textContent = "Предыдущий период: " + data.comparison.previous_start + " — " + data.comparison.previous_end;
        node.append(heading, range);
        [["shared", "Общий бюджет"], ["personal", "Личные операции"]].forEach(([key, title]) => {
          const previous = data.comparison[key] || {};
          const current = data[key] || {};
          const delta = Number(current.expense || 0) - Number(previous.expense || 0);
          const line = document.createElement("p");
          line.textContent = title + ": расходы " + money(current.expense) + " против " + money(previous.expense) +
            " (" + (delta > 0 ? "+" : "") + money(delta) + ")";
          node.append(line);
        });
      }
      const members = Object.values(data.by_member || {});
      if (members.length) {
        const heading = document.createElement("strong");
        heading.textContent = "По участникам";
        node.append(heading);
        members.forEach((member) => {
          const line = document.createElement("p");
          line.textContent = member.display_name + ": общий расход " +
            money(member.shared_expense) + " · личный расход " + money(member.personal_expense);
          node.append(line);
        });
      }
      if (!node.childElementCount) {
        const empty = document.createElement("p");
        empty.className = "fc-list-empty";
        empty.textContent = "За период пока нет операций.";
        node.append(empty);
      }
      financeBreakdownCache.set(cacheKey, node.cloneNode(true));
    } catch (error) {
      if (sequence !== financeBreakdownSequence) return;
      node.replaceChildren();
      const note = document.createElement("p");
      note.className = "fc-list-empty";
      note.textContent = "Не удалось загрузить аналитику: " + error.message;
      node.append(note);
    }
  };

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


  let financeClosePreviewAccounts = [];
  const bindFinanceCloseWizard = () => {
    const dialog = document.getElementById("finance-close-wizard-dialog");
    const form = document.getElementById("finance-close-wizard-form");
    const rowsNode = document.getElementById("finance-close-wizard-accounts");
    const submit = document.getElementById("finance-close-wizard-submit");
    if (!dialog || !form || !rowsNode || dialog.dataset.financeWizardBound) return;
    dialog.dataset.financeWizardBound = "true";
    const dismiss = () => dialog.close();
    document.getElementById("finance-close-wizard-dismiss")?.addEventListener("click", dismiss);
    document.getElementById("finance-close-wizard-cancel")?.addEventListener("click", dismiss);
    document.getElementById("finance-period-close")?.addEventListener("click", async event => {
      const button = event.currentTarget; button.disabled = true; rowsNode.replaceChildren();
      try {
        const preview = await financeApiRequest("/api/v2/finance/period/close-preview");
        const period = preview.period || {};
        const periodNode = document.getElementById("finance-close-wizard-period");
        if (periodNode) periodNode.textContent = "Период " + (period.start_date || "—") + " — " + (period.end_date || "—") + ". Распределение и архив будут выполнены одним действием.";
        const balanceNode = document.getElementById("finance-close-wizard-free-balance");
        if (balanceNode) balanceNode.textContent = "Свободный остаток общего бюджета: " + money(preview.free_budget_balance) + " · чистый остаток периода (доходы − расходы): " + money(preview.period_net_balance);
        const accounts = Array.isArray(preview.accounts) ? preview.accounts : [];
        financeClosePreviewAccounts = Array.isArray(preview.positive_accounts) ? preview.positive_accounts : accounts.filter(account => Number(account.balance || 0) > 0);
        const general = accounts.find(account => account.name === "Общий бюджет");
        const maintenance = accounts.find(account => account.name === "ТО и ремонт");
        const visible = financeClosePreviewAccounts.filter(account => account.name !== "Общий бюджет" && Number(account.balance || 0) > 0);
        if (!visible.length) { const empty=document.createElement("p");empty.className="fc-list-empty";empty.textContent="Положительных остатков фондов нет. Общий бюджет будет сохранён без перевода.";rowsNode.append(empty); }
        visible.forEach(account => {
          const row=document.createElement("div");row.className="fc-finance-close-allocation";row.dataset.sourceAccountId=String(account.id);
          const info=document.createElement("div");info.className="fc-finance-close-allocation-info";
          const name=document.createElement("strong");name.textContent=account.name;
          const balance=document.createElement("span");balance.textContent=money(account.balance);info.append(name,balance);
          const select=document.createElement("select");select.setAttribute("aria-label","Распределение остатка фонда "+account.name);
          const defaultMaintenance=account.name==="Бензин"&&maintenance&&Number(maintenance.id)!==Number(account.id);
          const addOption=(value,label,selected=false)=>{const option=document.createElement("option");option.value=value;option.textContent=label;option.selected=selected;select.append(option);};
          addOption("keep","Оставить в этом фонде",!defaultMaintenance);
          if(maintenance&&Number(maintenance.id)!==Number(account.id))addOption("to_auto_maintenance","Перевести в «ТО и ремонт»",Boolean(defaultMaintenance));
          if(general&&Number(general.id)!==Number(account.id))addOption("to_general","Вернуть в общий бюджет");
          accounts.filter(target=>Number(target.id)!==Number(account.id)&&target.name!=="Общий бюджет"&&Number(target.id)!==Number(maintenance?.id))
            .forEach(target=>addOption("to_account:"+target.id,"Перевести в «"+target.name+"»"));
          row.append(info,select);rowsNode.append(row);
        });
        if(typeof dialog.showModal==="function")dialog.showModal();else dialog.setAttribute("open","");
      } catch(error) { const note=document.getElementById("dashboard-note");if(note)note.textContent=error.message; }
      finally { button.disabled=false; }
    });
    form.addEventListener("submit",async event=>{
      event.preventDefault();if(!submit||!financeApiRequest)return;
      const allocations=[...rowsNode.querySelectorAll(".fc-finance-close-allocation")].map(row=>{
        const source_account_id=Number(row.dataset.sourceAccountId),selected=row.querySelector("select").value;
        if(selected.startsWith("to_account:"))return {source_account_id,action:"to_account",target_account_id:Number(selected.split(":")[1])};
        return {source_account_id,action:selected};
      });
      const mapped=new Set(allocations.map(item=>item.source_account_id));
      financeClosePreviewAccounts.forEach(account=>{if(!mapped.has(Number(account.id)))allocations.push({source_account_id:Number(account.id),action:"keep"});});
      submit.disabled=true;
      try {
        await financeApiRequest("/api/v2/finance/period/close",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({allocations})});
        dialog.close();await financeRefreshDashboard?.();
      } catch(error) {const note=document.getElementById("dashboard-note");if(note)note.textContent=error.message;}
      finally {submit.disabled=false;}
    });
  };

  const renderFinance = (finance, isAdmin = false, context = {}) => {
    const { apiRequest, showDashboard } = context;
    financeApiRequest = apiRequest;
    financeRefreshDashboard = showDashboard;
    bindFinanceCloseWizard();
    const summary = finance?.summary || finance || {};
    financeAnalyticsVersion = String(summary.period?.id || "") + ":" + (summary.transactions || []).map((item) =>
      [item.id, item.entry_type, item.category, item.amount, item.comment, item.occurred_at,
        item.is_archived, item.is_personal, item.is_shared, item.is_salary_contribution, item.user_id].join(":")
    ).join("|");
    document.getElementById("finance-income").textContent = money(summary.income);
    document.getElementById("finance-expense").textContent = money(summary.expense);
    document.getElementById("finance-balance").textContent = money(summary.balance);
    document.getElementById("finance-personal").textContent = money(summary.personal_expense);
    const forecast = finance?.forecast || {};
    const forecastNode = document.getElementById("finance-spending-forecast");
    if (forecastNode) {
      if (!forecast.period) {
        forecastNode.textContent = "Ориентир расходов появится после загрузки бюджета.";
      } else if (forecast.is_shortfall) {
        forecastNode.textContent = "После обязательных платежей не хватает " +
          money(Math.abs(Number(forecast.available_after_mandatory || 0))) +
          ". Проверьте предстоящие расходы и поступления.";
      } else {
        forecastNode.textContent = "После обязательных платежей доступно " +
          money(forecast.available_after_mandatory) + " на " +
          Number(forecast.days_remaining || 0) + " дн. · ориентир " +
          money(forecast.daily_spending_limit) + " в день. При текущем темпе расходов остаток к концу периода — " +
          money(forecast.projected_period_end_balance) + ". Расчёт по записанным операциям, без учёта будущих доходов.";
      }
    }

    let trendPanel = document.getElementById("finance-trend-panel");
    if (!trendPanel) {
      trendPanel = document.createElement("section");
      trendPanel.id = "finance-trend-panel";
      trendPanel.className = "fc-finance-trend";
      const heading = document.createElement("strong");
      heading.textContent = "Динамика семейного бюджета";
      const controls = document.createElement("div");
      controls.className = "fc-finance-trend-controls";
      const periodSelect = document.createElement("select");
      periodSelect.setAttribute("aria-label", "Период финансовой аналитики");
      [[6,"6 месяцев"],[12,"12 месяцев"],[24,"2 года"],[36,"3 года"]].forEach(([value,label]) => {
        const option = document.createElement("option"); option.value = String(value); option.textContent = label; periodSelect.append(option);
      });
      const result = document.createElement("div"); result.id = "finance-trend-results";
      controls.append(periodSelect); trendPanel.append(heading, controls, result);
      const anchor = document.getElementById("finance-spending-forecast");
      if (anchor?.parentNode) anchor.parentNode.insertBefore(trendPanel, anchor.nextSibling);
      else document.getElementById("finance-period")?.parentNode?.append(trendPanel);
      periodSelect.addEventListener("change", () => loadTrend(Number(periodSelect.value)));
    }
    function loadTrend(months = 12) {
      const result = document.getElementById("finance-trend-results");
      if (!result || !apiRequest) return;
      const cacheKey = String(months) + ":" + financeAnalyticsVersion;
      if (financeTrendCache.has(cacheKey)) {
        result.replaceChildren(financeTrendCache.get(cacheKey).cloneNode(true));
        return;
      }
      result.textContent = "Загружаем динамику…";
      apiRequest("/api/v2/finance/trend?months=" + months).then(data => {
        result.replaceChildren();
        (data.months || []).forEach(month => {
          const row = document.createElement("div"); row.className = "fc-finance-row";
          const label = document.createElement("span");
          const date = month.month.split("-");
          label.textContent = date[1] + "." + date[0];
          const values = document.createElement("small");
          values.textContent = "Доход " + money(month.income) + " · расходы " + money(month.expense) + " · итог " + money(month.balance);
          row.append(label, values); result.append(row);
        });
        if (!(data.months || []).length) {
          const empty = document.createElement("p"); empty.className = "fc-list-empty"; empty.textContent = "Пока нет операций за выбранный период."; result.append(empty);
        }
        const categories = data.category_expenses || [];
        if (categories.length) {
          const heading = document.createElement("strong"); heading.textContent = "Расходы по категориям за период"; result.append(heading);
          categories.slice(0, 8).forEach(item => {
            const row = document.createElement("div"); row.className = "fc-finance-row";
            const name = document.createElement("span"); name.textContent = item.category;
            const amount = document.createElement("strong"); amount.textContent = money(item.amount);
            row.append(name, amount); result.append(row);
          });
        }
        financeTrendCache.set(cacheKey, result.cloneNode(true));
      }).catch(error => { result.textContent = error.message; });
    }
    loadTrend(Number(trendPanel.querySelector("select")?.value || 12));

    const period = summary.period || {};
    loadFinanceBreakdown(period.id, apiRequest);
    const cycleInfoForPeriod = finance?.cycle || {};
    const periodDate = (value) => {
      const parts = String(value || "").split("-").map(Number);
      return parts.length === 3 && parts.every(Number.isFinite) ? new Date(parts[0], parts[1] - 1, parts[2]) : null;
    };
    const formatPeriodDay = (value) => {
      const parsed = periodDate(value);
      return parsed ? new Intl.DateTimeFormat("ru-RU", {day:"2-digit",month:"2-digit"}).format(parsed) : "—";
    };
    const expenseStart = periodDate(period.start_date);
    const expenseEnd = periodDate(period.end_date);
    const incomeStartValue = cycleInfoForPeriod.cycle_mode === "salary_overlap" && expenseStart
      ? new Date(expenseStart.getFullYear(), expenseStart.getMonth(), 1) : expenseStart;
    const incomeEndValue = cycleInfoForPeriod.cycle_mode === "salary_overlap" && expenseStart
      ? new Date(expenseStart.getFullYear(), expenseStart.getMonth() + 1, 0) : expenseEnd;
    const monthLabel = expenseStart ? new Intl.DateTimeFormat("ru-RU", {month:"long",year:"numeric"})
      .format(new Date(expenseStart.getFullYear(), expenseStart.getMonth(), 1)) : "—";
    const isoDay = (value) => value ? value.toLocaleDateString("sv-SE") : "";
    document.getElementById("finance-period").textContent =
      "Период: " + monthLabel + " · доходы " + formatPeriodDay(isoDay(incomeStartValue)) +
      "–" + formatPeriodDay(isoDay(incomeEndValue)) + ", расходы " +
      formatPeriodDay(period.start_date) + "–" + formatPeriodDay(period.end_date) +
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
    const closeDayInput = document.getElementById("finance-cycle-close-day");
    const cycleModeInput = document.getElementById("finance-cycle-mode");
    if (closeDayInput) closeDayInput.value = String(cycle.close_day || 10);
    if (cycleModeInput) cycleModeInput.value = cycle.cycle_mode || "salary_overlap";
    cycleSummary.replaceChildren();
    const closeDay = document.createElement("p");
    closeDay.textContent = "Закрытие расчётного месяца: " + (cycle.close_day || 10) +
      "-го числа. Правило: " + (cycle.cycle_mode === "calendar_shift" ? "сдвинутый период — доходы и расходы с " +
        (Number(cycle.close_day || 10) + 1) + "-го по " + (cycle.close_day || 10) + "-е следующего месяца."
        : "зарплатный цикл с перехлёстом — доходы за календарный месяц, расходы до дня закрытия следующего месяца.");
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
        hint.textContent = "Добавьте даты поступлений членов семьи. Если оставить список пустым, будет использоваться стандартный цикл до 10-го числа.";
        cycleRows.append(hint);
      }
    }
    cycleNote.textContent = "";

    financeTransactionsRows = summary.transactions || [];
    const transactionSearch = document.getElementById("finance-transaction-search");
    const transactionType = document.getElementById("finance-transaction-type");
    if (transactionSearch && !transactionSearch.dataset.initialized) {
      transactionSearch.addEventListener("input", () => { financeTransactionsExpanded = false; renderTransactionList(); });
      transactionSearch.addEventListener("keydown", (event) => {
        if (event.key !== "Escape" || !transactionSearch.value) return;
        transactionSearch.value = "";
        financeTransactionsExpanded = false;
        renderTransactionList();
      });
      transactionType?.addEventListener("change", () => { financeTransactionsExpanded = false; renderTransactionList(); });
      document.getElementById("finance-transactions-toggle")?.addEventListener("click", () => {
        financeTransactionsExpanded = !financeTransactionsExpanded;
        renderTransactionList();
      });
      document.getElementById("finance-transaction-reset")?.addEventListener("click", () => {
        if (transactionSearch) transactionSearch.value = "";
        if (transactionType) transactionType.value = "all";
        financeTransactionsExpanded = false;
        renderTransactionList();
      });
      transactionSearch.dataset.initialized = "true";
    }
    renderTransactionList();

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
      const block = document.createElement("div");
      block.className = "fc-finance-account-block";
      const row = document.createElement("div");
      row.className = "fc-finance-account-row";
      const name = document.createElement("strong");
      name.textContent = account.name;
      const balance = document.createElement("span");
      balance.textContent = money(account.balance) + (account.target_amount ? " / " + money(account.target_amount) : "");
      const goal = document.createElement("div");
      goal.className = "fc-finance-goal-progress";
      if (account.target_amount > 0) {
        const progress = document.createElement("div");
        progress.className = "fc-finance-goal-track";
        progress.setAttribute("role", "progressbar");
        progress.setAttribute("aria-label", "Накоплено на цель «" + account.name + "»");
        progress.setAttribute("aria-valuemin", "0");
        progress.setAttribute("aria-valuemax", "100");
        progress.setAttribute("aria-valuenow", String(account.target_progress_percent || 0));
        const fill = document.createElement("span");
        fill.style.width = String(account.target_progress_percent || 0) + "%";
        progress.append(fill);
        const caption = document.createElement("small");
        caption.textContent = account.target_reached ? "Цель достигнута" :
          "Осталось " + money(account.target_remaining) + " · " + Number(account.target_progress_percent || 0) + "%";
        goal.append(progress, caption);
      }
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
      const historyButton = document.createElement("button");
      historyButton.type = "button";
      historyButton.className = "fc-text-button";
      historyButton.textContent = "История операций";
      historyButton.setAttribute("aria-expanded", "false");
      const history = document.createElement("div");
      history.className = "fc-finance-account-history";
      history.hidden = true;
      historyButton.addEventListener("click", async () => {
        const opening = history.hidden;
        history.hidden = !opening;
        historyButton.setAttribute("aria-expanded", String(opening));
        historyButton.textContent = opening ? "Скрыть историю" : "История операций";
        if (!opening) return;
        history.replaceChildren();
        const loading = document.createElement("p");
        loading.className = "fc-list-empty";
        loading.textContent = "Загружаем историю…";
        history.append(loading);
        historyButton.disabled = true;
        try {
          const result = await apiRequest("/api/v2/finance/accounts/" + account.id + "/history");
          history.replaceChildren();
          if (!(result.items || []).length) {
            const empty = document.createElement("p");
            empty.className = "fc-list-empty";
            empty.textContent = "Операций по счёту пока нет.";
            history.append(empty);
          }
          (result.items || []).slice(0, 10).forEach((entry) => {
            const line = document.createElement("div");
            line.className = "fc-finance-history-row";
            const detail = document.createElement("span");
            const actionLabel = entry.transfer_id
              ? (entry.action === "add" ? "Перевод · зачисление" : "Перевод · списание")
              : (entry.action === "add" ? "Пополнение" : "Списание");
            detail.textContent = actionLabel + (entry.comment ? " · " + entry.comment : "");
            const value = document.createElement("strong");
            value.textContent = (entry.action === "add" ? "+" : "−") + money(entry.amount);
            line.append(detail, value);
            history.append(line);
          });
        } catch (error) {
          history.replaceChildren();
          const note = document.createElement("p");
          note.className = "fc-list-empty";
          note.textContent = error.message || "Не удалось загрузить историю.";
          history.append(note);
        } finally {
          historyButton.disabled = false;
        }
      });
      block.append(row);
      if (account.target_amount > 0) block.append(goal);
      block.append(historyButton, history);
      accounts.append(block);
    });

    const transferForm = document.getElementById("finance-account-transfer-form");
    if (transferForm) {
      const sourceSelect = transferForm.elements.source_account_id;
      const destinationSelect = transferForm.elements.destination_account_id;
      const previousSource = sourceSelect.value;
      const previousDestination = destinationSelect.value;
      [sourceSelect, destinationSelect].forEach((select) => select.replaceChildren());
      accountItems.forEach((account) => {
        [sourceSelect, destinationSelect].forEach((select) => {
          const option = document.createElement("option");
          option.value = String(account.id);
          option.textContent = account.name + " · " + money(account.balance);
          select.append(option);
        });
      });
      const ids = accountItems.map((account) => String(account.id));
      sourceSelect.value = ids.includes(previousSource) ? previousSource : (ids[0] || "");
      destinationSelect.value = ids.includes(previousDestination) && previousDestination !== sourceSelect.value
        ? previousDestination : (ids.find((id) => id !== sourceSelect.value) || "");
      transferForm.hidden = accountItems.length < 2;
    }

    const mandatory = document.getElementById("finance-mandatory");
    mandatory.replaceChildren();
    const mandatoryFilter = document.getElementById("finance-mandatory-filter");
    if (mandatoryFilter && !mandatoryFilter.dataset.initialized) {
      mandatoryFilter.addEventListener("change", () => showDashboard?.());
      mandatoryFilter.dataset.initialized = "true";
    }
    const overview = finance?.mandatoryOverview || {};
    const mandatoryItems = overview.items || finance?.mandatory?.items || [];
    const paidIds = new Set((finance?.mandatoryRuns?.items || []).map((run) => run.mandatory_payment_id));
    if (mandatoryItems.length && Number.isFinite(Number(overview.total))) {
      const totals = document.createElement("p");
      totals.className = "fc-form-hint";
      totals.textContent = "Всего: " + money(overview.total) + " · оплачено: " +
        money(overview.paid_total) + " · осталось: " + money(overview.remaining_total) +
        (overview.overdue_count ? " · просрочено: " + overview.overdue_count : "");
      mandatory.append(totals);
    }
    const mandatoryMode = mandatoryFilter?.value || "all";
    const visibleMandatoryItems = mandatoryItems.filter((payment) => {
      const isPaid = payment.status === "paid" || paidIds.has(payment.id);
      const isOverdue = !isPaid && (payment.status === "overdue" ||
        (Number.isInteger(payment.days_until_due) && payment.days_until_due < 0));
      if (mandatoryMode === "paid") return isPaid;
      if (mandatoryMode === "overdue") return isOverdue;
      if (mandatoryMode === "unpaid") return !isPaid;
      return true;
    });
    if (!visibleMandatoryItems.length) {
      const empty = document.createElement("p");
      empty.className = "fc-list-empty";
      empty.textContent = mandatoryItems.length
        ? "По выбранному фильтру платежей нет."
        : "Обязательных платежей пока нет.";
      mandatory.append(empty);
    }
    visibleMandatoryItems.forEach((payment) => {
      const row = document.createElement("div");
      row.className = "fc-finance-row";
      const label = document.createElement("span");
      const due = payment.due_date
        ? new Date(payment.due_date + "T12:00:00").toLocaleDateString("ru-RU")
        : "день " + payment.due_day;
      const isPaid = payment.status === "paid" || paidIds.has(payment.id);
      const relativeDue = Number.isInteger(payment.days_until_due)
        ? payment.days_until_due < 0 ? " · просрочка " + Math.abs(payment.days_until_due) + " дн."
          : payment.days_until_due === 0 ? " · сегодня"
          : " · через " + payment.days_until_due + " дн."
        : "";
      const state = payment.status === "overdue" ? relativeDue || " · просрочено"
        : (isPaid ? " · оплачено" : relativeDue);
      label.textContent = payment.title + " · " + due + " · " +
        money(payment.expected_amount) + state;
      const button = document.createElement("button");
      button.type = "button";
      button.className = "fc-small-button";
      button.textContent = isPaid ? "Оплачено" :
        (payment.status === "overdue" ? "Оплатить сейчас" : "Оплатить");
      button.disabled = isPaid;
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
