from pathlib import Path
import unittest

from tests.v2_asset_helpers import read_v2_template

def _read_v2_scripts(root):
    return "\\n".join(path.read_text(encoding="utf-8") for path in sorted((root / "static/v2").glob("*.js")))


def _read_v2_styles(root):
    css_dir = root / "static/v2/css"
    return "\n".join((css_dir / name).read_text(encoding="utf-8") for name in (
        "base.css", "today.css", "shopping.css", "family_finance.css", "english.css"
    ))



class V2DashboardFilterAssetTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(__file__).resolve().parents[1]
        self.template = read_v2_template(self.root)

    def test_authenticated_app_defaults_to_today_and_restores_current_session(self):
        script = _read_v2_scripts(self.root)
        self.assertIn('setSection(initialized ? savedSection : "today")', script)
        self.assertIn('window.sessionStorage.getItem("fc-v2-session-initialized")', script)
        self.assertIn('window.localStorage.getItem("fc-v2-section")', script)

    def test_calendar_search_filters_tasks_events_and_assignees(self):
        script = (self.root / "static/v2/calendar.js").read_text(encoding="utf-8")
        self.assertIn('id="calendar-search"', self.template)
        self.assertIn("activeCalendarSearch", script)
        self.assertIn("searchable.includes(searchTerm)", script)
        self.assertIn('id="calendar-sort"', self.template)
        self.assertIn("activeCalendarSort", script)

    def test_health_search_filters_record_text_without_replacing_server_filters(self):
        script = (self.root / "static/v2/health.js").read_text(encoding="utf-8")
        self.assertIn('id="health-filter-search"', self.template)
        self.assertIn("activeHealthSearch", script)
        self.assertIn("item.details", script)
        self.assertIn("applyHealthFilters()", script)

    def test_home_reminders_can_be_filtered_by_due_kind(self):
        script = (self.root / "static/v2/home.js").read_text(encoding="utf-8")
        self.assertIn('id="home-reminder-kind-filter"', self.template)
        self.assertIn('item.kind === "Гарантия"', script)
        self.assertIn('item.kind === "Обслуживание"', script)

    def test_birthdays_can_expand_beyond_initial_eight(self):
        script = (self.root / "static/v2/birthdays.js").read_text(encoding="utf-8")
        self.assertIn('id="birthdays-toggle"', self.template)
        self.assertIn('id="birthdays-search"', self.template)
        self.assertIn("filteredBirthdays", script)
        self.assertIn("birthdaySearch", script)

    def test_finance_transactions_can_be_searched_and_filtered_by_type(self):
        script = (self.root / "static/v2/finance.js").read_text(encoding="utf-8")
        self.assertIn('id="finance-transaction-search"', self.template)
        self.assertIn('id="finance-transaction-type"', self.template)
        self.assertIn("financeTransactionsRows.filter", script)
        self.assertIn("visibleRows.forEach((item)", script)


    def test_finance_transactions_can_be_edited_from_the_list(self):
        script = (self.root / "static/v2/finance.js").read_text(encoding="utf-8")
        self.assertIn('textContent = "Изменить"', script)
        self.assertIn('"/api/v2/finance/transactions/" + item.id', script)
        self.assertIn('method: "PATCH"', script)

    def test_shopping_list_supports_batch_purchase(self):
        script = (self.root / "static/v2/today.js").read_text(encoding="utf-8")
        self.assertIn('id="shopping-purchase-all"', self.template)
        self.assertIn('/api/v2/shopping/items/checkout', script)
        self.assertIn('/api/v2/shopping/items/receipts?limit=50', script)
        self.assertIn('data-section="shopping"', self.template)
        self.assertIn('html[data-fc-section="shopping"] .fc-grid > [data-section]:not([data-section="shopping"])', _read_v2_styles(self.root))

    def test_dated_meal_preview_can_expand_and_labels_each_meal_type(self):
        script = (self.root / "static/v2/today.js").read_text(encoding="utf-8")
        self.assertIn('id="dated-meals-show-all"', self.template)
        self.assertIn("showAllDatedMeals ? datedMeals : datedMeals.slice(0, 8)", script)
        self.assertIn('breakfast: "Завтрак", lunch: "Обед", dinner: "Ужин"', script)
        self.assertIn('aria-expanded', script)

    def test_weekly_meal_slots_can_be_removed_from_the_week_view(self):
        script = (self.root / "static/v2/today.js").read_text(encoding="utf-8")
        self.assertIn('Убрать блюдо:', script)
        self.assertIn('"/api/v2/meals/week/" + day + "/" + mealType', script)
        self.assertIn('method: "DELETE"', script)

    def test_selected_tasks_can_be_archived_from_calendar(self):
        script = (self.root / "static/v2/calendar.js").read_text(encoding="utf-8")
        self.assertIn('id="calendar-task-archive-selected"', self.template)
        self.assertIn('/api/v2/tasks/archive-batch', script)

    def test_selected_calendar_events_can_be_completed_in_a_batch(self):
        script = (self.root / "static/v2/calendar.js").read_text(encoding="utf-8")
        self.assertIn('id="calendar-event-complete-selected"', self.template)
        self.assertIn('/api/v2/calendar/events/complete-batch', script)
        self.assertIn('selectedBatchEventIds', script)


class V2UrgencyAndGroupingEnhancementTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(__file__).resolve().parents[1]

    def test_birthdays_are_ordered_by_nearest_date_then_name(self):
        script = (self.root / "static/v2/birthdays.js").read_text(encoding="utf-8")
        self.assertIn("Number(a.days_until) - Number(b.days_until)", script)
        self.assertIn('localeCompare(String(b.person_name || ""), "ru")', script)

    def test_health_horizon_keeps_overdue_active_reminders_visible(self):
        script = (self.root / "static/v2/health.js").read_text(encoding="utf-8")
        self.assertIn("return days <= Number(activeHealthHorizon)", script)
        self.assertIn('"Просрочено на " + Math.abs(reminderDays)', script)
        self.assertIn("displayedItems.sort((a, b)", script)

    def test_home_inventory_reminders_are_sorted_by_urgency_and_due_date(self):
        script = (self.root / "static/v2/home.js").read_text(encoding="utf-8")
        self.assertIn("Number(Boolean(b.is_overdue)) - Number(Boolean(a.is_overdue))", script)
        self.assertIn("Number(a.days_until || 0) - Number(b.days_until || 0)", script)

    def test_finance_filtered_summary_shows_average_and_top_expense_category(self):
        script = (self.root / "static/v2/finance.js").read_text(encoding="utf-8")
        self.assertIn("const expenseCategories = new Map()", script)
        self.assertIn('summary.title = "Средняя операция: " + money(average)', script)
        self.assertIn("крупнейшая категория расходов:", script)

    def test_calendar_agenda_is_visually_grouped_by_local_day(self):
        script = (self.root / "static/v2/calendar.js").read_text(encoding="utf-8")
        self.assertIn("let previousCalendarDay = null", script)
        self.assertIn('heading.className = "fc-calendar-day-heading"', script)
        self.assertIn('heading.textContent = calendarDay', script)

    def test_calendar_search_can_be_cleared_with_escape(self):
        script = (self.root / "static/v2/calendar.js").read_text(encoding="utf-8")
        self.assertIn('event.key !== "Escape"', script)
        self.assertIn('activeCalendarSearch = ""', script)

    def test_home_inventory_search_can_be_cleared_without_waiting_for_debounce(self):
        script = (self.root / "static/v2/home.js").read_text(encoding="utf-8")
        self.assertIn('search?.addEventListener("keydown"', script)
        self.assertIn("clearTimeout(searchTimer);", script)
        self.assertIn("applyHomeFilters();", script)

    def test_medication_member_filter_can_be_cleared_with_escape(self):
        script = (self.root / "static/v2/extended.js").read_text(encoding="utf-8")
        self.assertIn('memberInput.dataset.escapeReady', script)
        self.assertIn('medicationMemberFilter=""', script)

    def test_recipe_search_and_category_filters_can_be_cleared_with_escape(self):
        script = (self.root / "static/v2/today.js").read_text(encoding="utf-8")
        self.assertIn('control.dataset.escapeReady', script)
        self.assertIn('control.value = ""', script)
        self.assertIn("applyRecipeFilters();", script)

    def test_browser_smoke_test_targets_the_actual_home_inventory_card(self):
        script = (self.root / "scripts/v2_browser_e2e.py").read_text(encoding="utf-8")
        self.assertIn('page.locator("#storage-card").wait_for(state="visible", timeout=10000)', script)
        self.assertNotIn('page.locator("#home-card").wait_for(state="visible"', script)
        template = (self.root / "templates/v2/today.html").read_text(encoding="utf-8")
        self.assertIn('id="storage-card" data-section="family"', template)


    def test_english_tile_is_visible_only_in_development_and_not_customizable_on_today(self):
        dashboard = (self.root / "static/v2/today.js").read_text(encoding="utf-8")
        customizer = (self.root / "static/v2/dashboard_customizer.js").read_text(encoding="utf-8")
        template = (self.root / "templates/v2/today.html").read_text(encoding="utf-8")
        self.assertIn('id="english-card" data-section="development"', template)
        self.assertIn('englishEntry.hidden = section !== "development"', dashboard)
        self.assertIn('englishEntry.classList.remove("fc-user-hidden")', dashboard)
        self.assertIn(':scope > article.fc-card:not(#english-card)', customizer)


if __name__ == "__main__":
    unittest.main()


class V2ShoppingAccordionAndVoiceRegressionTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(__file__).resolve().parents[1]
        self.template = (self.root / "templates/v2/today.html").read_text(encoding="utf-8")
        self.script = (self.root / "static/v2/today.js").read_text(encoding="utf-8")
        self.css = _read_v2_styles(self.root)

    def test_shopping_section_marker_exists_only_on_workspace_parent(self):
        self.assertIn('id="shopping-workspace" data-section="shopping"', self.template)
        self.assertIn('id="shopping-card"', self.template)
        self.assertIn('id="meals-card"', self.template)
        self.assertNotIn('id="shopping-card" data-section="shopping"', self.template)
        self.assertNotIn('id="meals-card" data-section="shopping"', self.template)

    def test_shopping_archive_controls_are_outside_active_list_card(self):
        shopping_card = self.template.split('id="shopping-card"', 1)[1].split('id="meals-card"', 1)[0]
        self.assertNotIn('id="shopping-store-summary"', shopping_card)
        self.assertNotIn('id="shopping-history-toggle"', shopping_card)
        self.assertNotIn('id="shopping-receipts-toggle"', shopping_card)
        self.assertNotIn('id="shopping-history-clear"', shopping_card)
        self.assertIn('id="shopping-receipts-clear"', self.template.split('id="shopping-history-archive"', 1)[1])

    def test_dashboard_renderer_has_no_orphaned_legacy_shopping_loop_tail(self):
        renderer = self.script.split("const renderDashboard = (snapshot) => {", 1)[1].split("const mealData = snapshot.meals || {};", 1)[0]
        self.assertIn("orderedStoreGroups.forEach", renderer)
        self.assertIn("updateShoppingSelectionControls();", renderer)
        renderer_tail = renderer.rsplit("updateShoppingSelectionControls();", 1)[1]
        self.assertNotIn("checkbox.disabled = true;", renderer_tail)
        self.assertNotIn("row.append(checkbox, copy, edit);", renderer_tail)

    def test_shopping_accordion_opens_first_store_by_default_and_persists_choice(self):
        self.assertIn("shoppingAccordionInitialized", self.script)
        self.assertIn("expandedShoppingStores.add(orderedStoreGroups[0][0])", self.script)
        self.assertIn('aria-expanded', self.script)
        self.assertIn('localStorage.setItem("fc-v2-shopping-expanded-stores"', self.script)
        self.assertIn('content:"▸"', self.css)
        self.assertIn('content:"▾"', self.css)

    def test_shopping_rows_are_compact_with_sixteen_pixel_product_names(self):
        self.assertIn("min-height: 38px !important", self.css)
        self.assertIn("padding: 6px 8px !important", self.css)
        self.assertIn("font-size: 16px !important", self.css)
        self.assertIn("font-size: 15px !important", self.css)
        self.assertIn("background: var(--fc-surface-soft) !important", self.css)
        self.assertIn("font-size:16px !important", self.css)

    def test_voice_parser_splits_unpunctuated_words_and_keeps_clear_phrases(self):
        self.assertIn("flatMap(splitAtConjunctions)", self.script)
        self.assertIn("adjectiveEndings", self.script)
        self.assertIn('units.has(words[index].toLocaleLowerCase("ru-RU"))', self.script)
        self.assertIn("normalized.split(/[,;\\n]+/)", self.script)
        self.assertIn("explicitParts.flatMap((part) => splitWordsSmartly(part))", self.script)

    def test_active_section_is_reapplied_after_dashboard_and_customizer_updates(self):
        root = Path(__file__).resolve().parents[1]
        script = _read_v2_scripts(root)
        customizer = (root / "static/v2/dashboard_customizer.js").read_text(encoding="utf-8")
        self.assertIn("window.FCV2SetSection = setSection", script)
        self.assertIn("setSection(activeSection);", script)
        self.assertIn("window.FCV2SetSection(activeSection)", customizer)
        self.assertIn("document.documentElement.dataset.fcSection", customizer)


class V2DashboardAdditionalWorkflowTests(unittest.TestCase):
    def test_task_dashboard_prioritizes_overdue_and_soon_due_items(self):
        script = (Path(__file__).resolve().parents[1] / "static/v2/today.js").read_text(encoding="utf-8")
        self.assertIn("const ordered = [...items].sort", script)
        self.assertIn("Просрочено", script)

    def test_home_reminders_show_urgent_counts(self):
        script = (Path(__file__).resolve().parents[1] / "static/v2/home.js").read_text(encoding="utf-8")
        self.assertIn("overdueCount", script)
        self.assertIn("dueSoonCount", script)

    def test_english_word_cards_offer_slow_pronunciation(self):
        root = Path(__file__).resolve().parents[1]
        template = read_v2_template(root)
        script = (root / "static/v2/english.js").read_text(encoding="utf-8")
        self.assertIn('id="english-word-speak-slow"', template)
        self.assertIn("speak(word.en, 0.62)", script)


class V2ShoppingAndMealsWorkflowTests(unittest.TestCase):
    def test_shopping_can_search_and_filter_all_items_by_store(self):
        root = Path(__file__).resolve().parents[1]
        template = (root / "templates/v2/today.html").read_text(encoding="utf-8")
        script = (root / "static/v2/today.js").read_text(encoding="utf-8")
        self.assertIn('id="shopping-search"', template)
        self.assertIn('id="shopping-store-filter"', template)
        self.assertIn("filteredShoppingItems", script)
        self.assertNotIn("shoppingItems.slice(0, 8)", script)

    def test_weekly_menu_shows_completion_ratio(self):
        root = Path(__file__).resolve().parents[1]
        template = (root / "templates/v2/today.html").read_text(encoding="utf-8")
        script = (root / "static/v2/today.js").read_text(encoding="utf-8")
        self.assertIn('id="meal-week-summary"', template)
        self.assertIn('id="meal-week-progress"', template)
        self.assertIn("filledSlots", script)
        self.assertIn('localStorage.setItem("fc-v2-meal-day"', script)
        self.assertIn('button.dataset.mealsFilled', script)
        self.assertIn("selectedDayFilled", script)
        self.assertIn('weeklyIngredientsButton.disabled = weeklyIngredientCount === 0', script)
        self.assertIn('id="weekly-ingredients-toggle-all"', template)
        self.assertIn('id="weekly-ingredients-error"', template)
        self.assertIn('weekly-ingredients-toggle-all")?.addEventListener("click"', script)
        self.assertIn('weekly-ingredients-error', script)


class V2ReminderHorizonWorkflowTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(__file__).resolve().parents[1]
        self.template = (self.root / "templates/v2/today.html").read_text(encoding="utf-8")

    def test_birthdays_support_upcoming_horizons(self):
        self.assertIn('id="birthdays-horizon"', self.template)
        script = (self.root / "static/v2/birthdays.js").read_text(encoding="utf-8")
        self.assertIn("birthdayHorizon", script)
        self.assertIn("item.days_until", script)

    def test_health_records_can_be_limited_to_upcoming_reminders(self):
        self.assertIn('id="health-reminder-horizon"', self.template)
        script = (self.root / "static/v2/health.js").read_text(encoding="utf-8")
        self.assertIn("activeHealthHorizon", script)
        self.assertIn('["planned", "active"]', script)

    def test_home_reminders_load_selected_horizon(self):
        self.assertIn('id="home-reminder-horizon"', self.template)
        script = (self.root / "static/v2/home.js").read_text(encoding="utf-8")
        self.assertIn("activeHomeReminderDays", script)
        self.assertIn("days_after=", script)


class V2DeterministicOrderingTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(__file__).resolve().parents[1]

    def test_finance_transactions_show_newest_first_with_stable_id_tiebreak(self):
        script = (self.root / "static/v2/finance.js").read_text(encoding="utf-8")
        self.assertIn('Date.parse(a.occurred_at || "")', script)
        self.assertIn("Number(b.id || 0) - Number(a.id || 0)", script)

    def test_calendar_invalid_dates_are_last_and_equal_dates_sort_by_title(self):
        script = (self.root / "static/v2/calendar.js").read_text(encoding="utf-8")
        self.assertIn("Number.POSITIVE_INFINITY", script)
        self.assertIn('localeCompare(String(b.title || ""), "ru")', script)

    def test_today_tasks_have_stable_title_order_for_equal_deadlines(self):
        script = (self.root / "static/v2/today.js").read_text(encoding="utf-8")
        self.assertIn('String(a.title || "").localeCompare(String(b.title || ""), "ru")', script)

    def test_vehicle_history_is_newest_date_then_mileage(self):
        script = (self.root / "static/v2/extended.js").read_text(encoding="utf-8")
        self.assertIn('String(b.event_date||"").localeCompare(String(a.event_date||""))', script)
        self.assertIn("Number(b.mileage||0)-Number(a.mileage||0)", script)

    def setUp(self):
        self.root = Path(__file__).resolve().parents[1]
        self.template = (self.root / "templates/v2/today.html").read_text(encoding="utf-8")

    def test_birthdays_filter_reset_restores_default_horizon_and_search(self):
        script = (self.root / "static/v2/birthdays.js").read_text(encoding="utf-8")
        self.assertIn('id="birthdays-filter-reset"', self.template)
        self.assertIn('birthdayHorizon = "30"', script)
        self.assertIn('birthdaySearch = ""', script)

    def test_home_inventory_filter_reset_clears_all_controls(self):
        script = (self.root / "static/v2/home.js").read_text(encoding="utf-8")
        self.assertIn('id="home-filter-reset"', self.template)
        self.assertIn('["home-category-filter", "home-room-filter", "home-shared-filter"]', script)
        self.assertIn("applyHomeFilters();", script)

    def test_shopping_filter_reset_clears_search_and_store(self):
        script = (self.root / "static/v2/today.js").read_text(encoding="utf-8")
        self.assertIn('id="shopping-filter-reset"', self.template)
        self.assertIn('shoppingSearch = ""', script)
        self.assertIn('shoppingStoreFilter = ""', script)

    def test_finance_filter_reset_restores_all_transactions(self):
        script = (self.root / "static/v2/finance.js").read_text(encoding="utf-8")
        self.assertIn('id="finance-transaction-reset"', self.template)
        self.assertIn('transactionType.value = "all"', script)
        self.assertIn("renderTransactionList();", script)

    def test_health_reminder_sort_handles_invalid_dates_and_stable_ties(self):
        script = (self.root / "static/v2/health.js").read_text(encoding="utf-8")
        self.assertIn("Number.isFinite(rawA) ? rawA : Number.POSITIVE_INFINITY", script)
        self.assertIn('String(a.title || "").localeCompare(String(b.title || ""), "ru")', script)


class V2FilterResetRegressionTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(__file__).resolve().parents[1]
        self.template = (self.root / "templates/v2/today.html").read_text(encoding="utf-8")

    def test_calendar_reset_restores_all_default_filters(self):
        script = (self.root / "static/v2/calendar.js").read_text(encoding="utf-8")
        self.assertIn('id="calendar-filter-reset"', self.template)
        for value in ['activeTaskFilter = "all"', 'activeItemTypeFilter = "all"', 'activeCalendarSearch = ""', 'activeCalendarSort = "soonest"']:
            self.assertIn(value, script)

    def test_today_checklist_timing_mode_is_one_tap(self):
        script = (self.root / "static/v2/today.js").read_text(encoding="utf-8")
        self.assertIn('id="today-todos-timing"', self.template)
        self.assertIn('timingToggle.setAttribute("aria-pressed",String(enabled))', script)
        self.assertIn('time.type="time"', script)

    def test_health_reset_invalidates_pending_debounced_filter_request(self):
        script = (self.root / "static/v2/health.js").read_text(encoding="utf-8")
        self.assertIn("clearTimeout(filterTimer);", script)
        self.assertIn("filterSequence += 1;", script)


class V2TaskListExpansionTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(__file__).resolve().parents[1]
        self.template = (self.root / "templates/v2/today.html").read_text(encoding="utf-8")
        self.script = (self.root / "static/v2/today.js").read_text(encoding="utf-8")

    def test_today_checklist_renders_all_open_items_without_old_preview_limit(self):
        self.assertIn('id="today-todos-list"', self.template)
        self.assertIn('active.forEach(task=>list.append(makeRow(task,false)))', self.script)
        self.assertIn('/api/v2/tasks?include_completed=true', self.script)

    def test_completed_items_are_grouped_in_a_collapsible_block(self):
        self.assertIn('id="today-todos-completed"', self.template)
        self.assertIn('id="today-todos-completed-count"', self.template)
        self.assertIn('done.forEach(task=>completedList.append(makeRow(task,true)))', self.script)
        self.assertIn('completedWrap.hidden=!done.length', self.script)
