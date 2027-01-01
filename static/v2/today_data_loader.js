(() => {
  const load = async ({ apiRequest, snapshot, agendaQuery, priorityAgendaQuery }) => {
        const [financeSummary, financeAccounts, financeMandatory, financeRuns, calendarAgenda, financeCycle, financeMandatoryOverview, financeForecast, shoppingStores, shoppingFunds, vehicleFunds, medicationCourses, priorityAgenda, priorityBirthdays] = await Promise.all([
          apiRequest("/api/v2/finance/summary").catch(() => ({})),
          apiRequest("/api/v2/finance/accounts").catch(() => ({ items: [] })),
          apiRequest("/api/v2/finance/mandatory").catch(() => ({ items: [] })),
          apiRequest("/api/v2/finance/mandatory/runs").catch(() => ({ items: [] })),
          apiRequest("/api/v2/calendar/events/agenda" + agendaQuery).catch(() => null),
          apiRequest("/api/v2/finance/cycle").catch(() => ({})),
          apiRequest("/api/v2/finance/mandatory/overview").catch(() => ({})),
          apiRequest("/api/v2/finance/forecast").catch(() => ({})),
          apiRequest("/api/v2/shopping/items/stores/summary").catch(() => ({ items: [] })),
          apiRequest("/api/v2/finance/accounts/shopping-funds").catch(() => ({ items: [] })),
          apiRequest("/api/v2/vehicles/funds").catch(() => ({ items: [], general_budget_balance: null })),
          apiRequest("/api/v2/health/medication-courses").catch(() => ({ items: [] })),
          apiRequest("/api/v2/calendar/events/agenda" + priorityAgendaQuery).catch(() => ({events:[],tasks:[],items:[]})),
          apiRequest("/api/v2/birthdays").catch(() => ({items:snapshot.birthdays?.items||[]}))
        ]);
        snapshot.shopping.stores = shoppingStores.items || [];
        snapshot.shopping_funds = shoppingFunds;
        snapshot.vehicle_funds = vehicleFunds;
        snapshot.medication_courses = medicationCourses;
        snapshot.finance = { summary: financeSummary, accounts: financeAccounts,
          mandatory: financeMandatory, mandatoryRuns: financeRuns, cycle: financeCycle,
          mandatoryOverview: financeMandatoryOverview, forecast: financeForecast };
        snapshot.calendar_agenda = calendarAgenda;
        snapshot.priority_agenda = priorityAgenda;
        snapshot.priority_birthdays = priorityBirthdays.items || snapshot.birthdays?.items || [];
    return snapshot;
  };
  window.FCV2TodayDataLoader = { load };
})();
