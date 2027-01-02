(() => {
  window.FCV2 = window.FCV2 || {};
  window.FCV2.initFamilyHubSummaries = ({ getSnapshot }) => {
  const updateFamilyHubSummaries = (snapshot) => {
    const setSummary = (key, value) => {
      const node = document.querySelector('[data-family-hub-tile="' + key + '"] small');
      if (node) node.textContent = value;
    };
    const number = value => Number(value || 0).toLocaleString("ru-RU");
    const tasks = snapshot.tasks?.items || [];
    const now = new Date();
    const inSevenDays = new Date(now.getFullYear(), now.getMonth(), now.getDate() + 7, 23, 59, 59, 999);
    const upcomingTasks = tasks.filter(task => {
      if (task.is_completed || !task.due_at) return false;
      const due = new Date(task.due_at);
      return Number.isFinite(due.getTime()) && due >= new Date(now.getFullYear(), now.getMonth(), now.getDate()) && due <= inSevenDays;
    }).length;
    const eventCount = Number(snapshot.calendar_agenda?.stats?.events_upcoming_7d || 0);
    const birthdayItems = (snapshot.birthdays?.items || []).filter(item => Number.isFinite(Number(item.days_until)) && Number(item.days_until) >= 0)
      .sort((a,b) => Number(a.days_until)-Number(b.days_until));
    const upcomingTotal = eventCount + upcomingTasks;
    if (upcomingTotal) {
      setSummary("calendar", "На 7 дней: " + number(eventCount) + " событий · " + number(upcomingTasks) + " дел");
    } else if (birthdayItems.length) {
      const birthday = birthdayItems[0];
      setSummary("calendar", "День рождения: " + (birthday.person_name || "скоро") +
        (Number(birthday.days_until) === 0 ? " · сегодня" : " · через " + number(birthday.days_until) + " дн."));
    } else {
      setSummary("calendar", "Ближайших событий нет");
    }

    const vehicleSummary = document.getElementById("vehicle-summary");
    const vehicleName = vehicleSummary?.querySelector(".fc-vehicle-overview strong")?.textContent?.trim();
    const mileage = vehicleSummary?.querySelector(".fc-vehicle-mileage")?.textContent?.trim();
    const oil = vehicleSummary?.querySelector(".fc-vehicle-oil")?.textContent?.trim();
    if (vehicleName) {
      setSummary("vehicle", [vehicleName, mileage, oil].filter(Boolean).join(" · "));
    } else if (vehicleSummary?.querySelector(".fc-vehicle-empty-intro")) {
      setSummary("vehicle", "Автомобиль пока не добавлен");
    } else {
      setSummary("vehicle", "Загружаем данные автомобиля…");
    }

    const homeItems = snapshot.home?.items || [];
    const homeReminderRows = document.querySelectorAll("#home-reminders .fc-home-reminder").length;
    const dateLimit = new Date(); dateLimit.setDate(dateLimit.getDate() + 30);
    const dateLimitIso = dateLimit.toLocaleDateString("sv-SE");
    const dataReminderCount = homeItems.filter(item =>
      [item.warranty_until, item.maintenance_date].some(value => value && value <= dateLimitIso)
    ).length;
    const reminderCount = homeReminderRows || dataReminderCount;
    if (homeItems.length) {
      setSummary("home", "Вещей: " + number(homeItems.length) + " · напоминаний: " + number(reminderCount));
    } else {
      setSummary("home", "Каталог пока пуст");
    }

    const today = new Date().toLocaleDateString("sv-SE");
    const medicationItems = snapshot.medication_courses?.items;
    const activeMedicationCount = Array.isArray(medicationItems)
      ? medicationItems.filter(course => Boolean(course.is_active) && (!course.end_date || course.end_date >= today)).length
      : document.querySelectorAll("#medication-course-list .fc-medication-course").length;
    setSummary("medication", activeMedicationCount
      ? "Активных курсов: " + number(activeMedicationCount)
      : "Активных курсов пока нет");

    const money = value => value !== null && value !== undefined && value !== "" && Number.isFinite(Number(value))
      ? Number(value).toLocaleString("ru-RU", {minimumFractionDigits:0, maximumFractionDigits:2}) + " ₽" : "—";
        const shoppingFunds = snapshot.shopping_funds?.items || [];
    const vehicleFunds = snapshot.vehicle_funds || {};
    const fundByName = name => shoppingFunds.find(item => item.name === name) ||
      (vehicleFunds.items || []).find(item => item.name === name);
    const balances = {
      "budget": vehicleFunds.general_budget_balance,
      "products": fundByName("Продукты")?.balance,
      "home": fundByName("Дом и быт")?.balance,
      "fuel": fundByName("Бензин")?.balance,
          };
    Object.entries(balances).forEach(([key,value]) => {
      const node = document.getElementById("today-fund-" + key);
      if (node) node.textContent = money(value);
    });
  };
  let familyHubSummaryObserver = null;
  const observeFamilyHubSummarySources = () => {
    if (familyHubSummaryObserver) return;
    familyHubSummaryObserver = new MutationObserver(() => {
      if (getSnapshot()) updateFamilyHubSummaries(getSnapshot());
    });
    ["vehicle-summary","home-reminders","medication-course-list"].forEach(id => {
      const node = document.getElementById(id);
      if (node) familyHubSummaryObserver.observe(node, {childList:true,subtree:true,characterData:true});
    });
  };

    window.FCV2.updateFamilyHubSummaries = updateFamilyHubSummaries;
    window.FCV2.observeFamilyHubSummarySources = observeFamilyHubSummarySources;
  };
})();
