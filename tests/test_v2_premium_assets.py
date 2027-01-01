"""Premium dashboard design regression checks."""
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


ROOT = Path(__file__).resolve().parents[1]


class PremiumDashboardAssetTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.css = _read_v2_styles(ROOT)
        cls.template = read_v2_template(ROOT)
        cls.script = _read_v2_scripts(ROOT)
        cls.customizer = (ROOT / "static/v2/dashboard_customizer.js").read_text(encoding="utf-8")
        cls.medication = (ROOT / "static/v2/medication.js").read_text(encoding="utf-8")

    def test_premium_styles_load_after_base_styles(self):
        base = self.template.index("/assets/v2/family-center.css")
        stylesheet_paths = [
            "/assets/v2/css/base.css", "/assets/v2/css/today.css",
            "/assets/v2/css/shopping.css", "/assets/v2/css/family_finance.css",
            "/assets/v2/css/english.css",
        ]
        positions = [self.template.index(path) for path in stylesheet_paths]
        self.assertLess(base, positions[0])
        self.assertEqual(positions, sorted(positions))

    def test_dark_and_light_theme_tokens_exist(self):
        self.assertIn("--fc-bg: #101318", self.css)
        self.assertIn(':root[data-theme="light"]', self.css)
        self.assertIn("--fc-surface-raised: #ffffff", self.css)

    def test_mobile_and_safe_area_support(self):
        self.assertIn("@media (max-width: 720px)", self.css)
        self.assertIn("env(safe-area-inset-bottom)", self.css)
        self.assertIn("@media (max-width: 360px)", self.css)

    def test_reduced_motion_support(self):
        self.assertIn("@media (prefers-reduced-motion: reduce)", self.css)

    def test_dashboard_feature_regions_exist(self):
        for element_id in ("today-priority-list", "today-todos-list", "shopping-list", "meal-week-list", "finance-income"):
            with self.subTest(element_id=element_id):
                self.assertIn(f'id="{element_id}"', self.template)

    def test_finance_breakdown_is_connected_to_the_current_period(self):
        finance = (ROOT / "static/v2/finance.js").read_text(encoding="utf-8")
        self.assertIn('id="finance-breakdown"', self.template)
        self.assertIn('"/api/v2/finance/breakdown?period_id="', finance)
        self.assertIn("Общий бюджет", finance)
        self.assertIn("Личные операции", finance)
        self.assertIn("По участникам", finance)

    def test_health_records_have_member_type_and_status_filters(self):
        health = (ROOT / "static/v2/health.js").read_text(encoding="utf-8")
        for control in ("health-filter-member", "health-filter-type", "health-filter-status", "health-filter-reset"):
            self.assertIn(f'id="{control}"', self.template)
        self.assertIn('"/api/v2/health/records"', health)
        self.assertIn('params.set("record_type", type)', health)
        self.assertIn('params.set("status", status)', health)

    def test_health_history_is_compact_and_date_ranges_are_validated(self):
        health = (ROOT / "static/v2/health.js").read_text(encoding="utf-8")
        self.assertIn("HEALTH_INITIAL_ROWS = 8", health)
        self.assertIn('id="health-show-all"', self.template)
        self.assertIn("dateFrom > dateTo", health)
        self.assertIn("growthDateFrom > growthDateTo", health)
        self.assertIn('event.key !== "Escape"', health)

    def test_medication_course_history_can_be_expanded(self):
        extended = self.medication
        self.assertIn("medicationCoursesExpanded", extended)
        self.assertIn('id="medication-courses-toggle"', self.template)
        self.assertIn("visibleCourses.slice(0,6)", extended)

    def test_home_inventory_filters_are_sent_to_the_api(self):
        home = (ROOT / "static/v2/home.js").read_text(encoding="utf-8")
        for control in ("home-category-filter", "home-room-filter", "home-shared-filter"):
            self.assertIn(f'id="{control}"', self.template)
        self.assertIn('params.set("category", category)', home)
        self.assertIn('params.set("room", room)', home)
        self.assertIn('params.set("shared", shared)', home)

    def test_shopping_store_summary_api_is_loaded_and_accordion_counts_pending_items(self):
        self.assertNotIn('id="shopping-store-summary"', self.template)
        self.assertIn('"/api/v2/shopping/items/stores/summary"', self.script)
        self.assertIn("snapshot.shopping.stores = shoppingStores.items || []", self.script)
        # The compact store-summary strip is intentionally hidden in the current
        # mobile-first layout; accordion counts are computed from the live list.
        self.assertIn('storeSummary.hidden = true', self.script)
        self.assertIn('const pendingCount = items.filter((item) => !item.is_purchased).length', self.script)
        self.assertIn('heading.textContent = storeName + " (" + pendingCount + ")"', self.script)

    def test_today_compact_headers_and_mini_shopping_checkout(self):
        self.assertIn('id="today-summary-tasks"', self.template)
        self.assertIn('id="today-summary-shopping"', self.template)
        self.assertNotIn('id="today-shopping-add"', self.template)
        self.assertIn('id="today-shopping-open"', self.template)
        self.assertIn('id="today-fund-budget"', self.template)
        self.assertIn('id="today-fund-products"', self.template)
        self.assertIn('id="today-fund-home"', self.template)
        self.assertIn('id="today-fund-fuel"', self.template)
        self.assertIn('#quick-shopping-form input[name=title]', self.script)
        self.assertNotIn('fc-today-summary-chips', self.template)
        self.assertIn('fc-priority-title-short', self.template)
        self.assertIn('grid-template-columns:repeat(4,minmax(0,1fr))', self.css)
        self.assertIn('fc-today-shopping-basket-title', self.script)
        self.assertIn('checkedMiniShopping=shoppingItems.filter(item=>Boolean(item.is_purchased))', self.script)
        self.assertIn('is_purchased:checkbox.checked', self.script)
        self.assertIn('Закрыть чек (', self.script)
        self.assertIn('"/api/v2/shopping/items/checkout"', self.script)
        self.assertIn('values.get("add_to_budget") !== null', self.script)
        self.assertIn('Чек закрыт: ', self.script)
        self.assertIn('minimumFractionDigits: 0, maximumFractionDigits: 2', self.script)
        self.assertIn('name="receipt_total"', self.template)
        self.assertIn('id="shopping-checkout-fund"', self.template)
        self.assertIn('input[name=receipt_total]{font-size:16px!important}', self.css)

    def test_calendar_can_show_only_events_or_only_tasks(self):
        calendar = (ROOT / "static/v2/calendar.js").read_text(encoding="utf-8")
        self.assertIn('id="calendar-item-type-filter"', self.template)
        self.assertIn('activeItemTypeFilter === "events"', calendar)
        self.assertIn('activeItemTypeFilter === "tasks"', calendar)
        self.assertIn('itemTypeFilter.addEventListener("change"', calendar)

    def test_active_sessions_can_be_reviewed_and_revoked(self):
        settings = (ROOT / "static/v2/settings.js").read_text(encoding="utf-8")
        self.assertIn('id="auth-sessions-list"', self.template)
        self.assertIn('id="auth-revoke-other-sessions"', self.template)
        self.assertIn('"/api/v2/auth/sessions"', settings)
        self.assertIn('"/api/v2/auth/sessions/revoke-others"', settings)
        self.assertIn("Текущий сеанс сохранён.", settings)

    def test_family_member_can_leave_without_exposing_admin_action(self):
        settings = (ROOT / "static/v2/settings.js").read_text(encoding="utf-8")
        self.assertIn('id="family-leave-button"', self.template)
        self.assertIn('"/api/v2/family/leave"', settings)
        self.assertIn("leaveButton.hidden = Boolean(family.is_admin)", settings)
        self.assertIn("Покинуть семейное пространство", settings)

    def test_english_progress_displays_server_unique_word_summary(self):
        english = (ROOT / "static/v2/english.js").read_text(encoding="utf-8")
        self.assertIn('id="english-server-progress"', self.template)
        self.assertIn('"/api/v2/english/progress/summary"', english)
        self.assertIn("summary.unique_words_learned", english)
        self.assertIn("summary.completed_lessons", english)

    def test_today_checklist_replaces_the_legacy_tasks_card(self):
        self.assertNotIn('id="tasks-card"', self.template)
        self.assertIn('id="today-todos-details"', self.template)
        self.assertIn('id="today-todos-list"', self.template)
        self.assertIn('id="today-todos-completed"', self.template)
        self.assertIn('id="today-todo-create-time-toggle"', self.template)
        self.assertIn('/api/v2/tasks?include_completed=true', self.script)
        self.assertIn('due_at: dueAt', self.script)

    def test_today_quick_composer_supports_voice_list_and_null_deadlines(self):
        self.assertIn('placeholder="Новое дело…"', self.template)
        self.assertIn('id="today-todo-list-mode"', self.template)
        self.assertIn('id="today-todo-voice"', self.template)
        self.assertIn('id="today-todo-voice-stop"', self.template)
        self.assertIn('parseTodoUtterance', self.script)
        self.assertIn('due_at:item.time?getTodayDate()+"T"+item.time+":00":null', self.script)

    def test_recipe_library_supports_search_and_category_filter(self):
        self.assertIn('id="recipe-search"', self.template)
        self.assertIn('id="recipe-category-filter"', self.template)
        self.assertIn("applyRecipeFilters", self.script)
        self.assertIn("recipe.ingredients", self.script)
        self.assertIn("recipe.instructions", self.script)

    def test_authenticated_app_starts_on_today_and_restores_section_on_reload(self):
        self.assertIn('window.sessionStorage.getItem("fc-v2-session-initialized")', self.script)
        self.assertIn('window.localStorage.getItem("fc-v2-section")', self.script)
        self.assertIn('setSection(preserveSection || initialized ? savedSection : "today")', self.script)
        self.assertIn('window.sessionStorage.setItem("fc-v2-session-initialized", "1")', self.script)
        self.assertIn('window.sessionStorage.removeItem("fc-v2-session-initialized")', self.script)

    def test_bottom_navigation_has_real_accessible_destinations(self):
        for section in ("today", "family", "shopping", "finance", "development"):
            with self.subTest(section=section):
                self.assertIn(f'data-section-target="{section}"', self.template)
                self.assertIn(f'data-section="{section}"', self.template)
        self.assertIn('type="button" data-section-target="today"', self.template)


    def test_quick_task_creation_supports_family_assignees(self):
        self.assertIn('taskAssigneeEditor = document.getElementById("quick-task-assignees")', self.script)
        self.assertIn('input[name="assigned_user_ids"]:checked', self.script)
        self.assertIn("assigned_user_ids: Array.from", self.script)

    def test_quick_task_creation_supports_all_server_recurrence_intervals(self):
        self.assertIn('form.elements.repeat_interval', self.script)
        self.assertIn('repeatInterval !== "once"', self.script)
        self.assertIn('repeatInterval === "custom"', self.script)
        self.assertIn('custom_next_at: repeatInterval === "custom" ? customNextAt : null', self.script)
        self.assertIn('task.repeat_interval !== "once"', self.script)

    def test_dashboard_can_filter_tasks_by_recurrence(self):
        self.assertIn('repeatFilterControl = document.getElementById("task-repeat-filter")', self.script)
        self.assertIn('repeatFilter === "recurring"', self.script)
        self.assertIn('repeatFilter === "once"', self.script)

    def test_shopping_search_includes_item_notes(self):
        self.assertIn("[item.title, item.quantity, item.store_name, item.notes]", self.script)

    def test_birthday_search_can_be_cleared_with_escape(self):
        birthdays = (ROOT / "static/v2/birthdays.js").read_text(encoding="utf-8")
        self.assertIn('event.key !== "Escape"', birthdays)
        self.assertIn('birthdaySearch = ""', birthdays)

    def test_removed_weekly_menu_copy_form_has_no_dead_frontend_handler(self):
        self.assertNotIn('id="weekly-menu-copy-form"', self.template)
        self.assertNotIn('weekly-menu-copy-form', self.script)

    def test_mandatory_payments_can_be_filtered_by_status(self):
        finance = (ROOT / "static/v2/finance.js").read_text(encoding="utf-8")
        self.assertIn('id="finance-mandatory-filter"', self.template)
        self.assertIn('mandatoryMode === "overdue"', finance)
        self.assertIn('mandatoryMode === "paid"', finance)

    def test_health_records_can_be_completed_from_the_list(self):
        health = (ROOT / "static/v2/health.js").read_text(encoding="utf-8")
        self.assertIn('textContent = "Завершить"', health)
        self.assertIn('status: "completed"', health)

    def test_home_reminders_can_be_filtered_by_due_state(self):
        home = (ROOT / "static/v2/home.js").read_text(encoding="utf-8")
        self.assertIn('id="home-reminder-filter"', self.template)
        self.assertIn('mode === "overdue"', home)
        self.assertIn('mode === "upcoming"', home)

    def test_task_rendering_does_not_reference_recipe_scope(self):
        task_renderer = self.script.split('const renderTaskRows = (items) => {', 1)[1].split(
            'const taskFilter =', 1
        )[0]
        self.assertNotIn("recipe.", task_renderer)
        recipe_renderer = self.script.split("recipes.forEach((recipe) => {", 1)[1].split(
            "});", 1
        )[0]
        self.assertIn("recipeSearchText", recipe_renderer)
        self.assertIn("recipeCategoryText", recipe_renderer)


    def test_first_visit_starts_with_compact_essential_dashboard(self):
        self.assertIn('localStorage.getItem(KEY) !== null', self.customizer)
        self.assertIn('state.compact = hasSavedLayout ? Boolean(state.compact) : true;', self.customizer)
        self.assertIn('state.layout = "essential"', self.customizer)
        self.assertIn('"today-todos-details", "finance-card", "shopping-card"', self.customizer)

    def test_dashboard_customizer_supports_search_by_card_content_and_accessible_presets(self):
        self.assertIn('card.textContent || ""', self.customizer)
        self.assertIn('button.setAttribute("aria-pressed", String(state.layout === button.dataset.layout))', self.customizer)
        self.assertIn('aria-pressed="false"', self.customizer)

    def test_dashboard_customizer_persists_layout_and_updates_collapse_labels(self):
        self.assertIn('apply(); renderOptions(); save(state);', self.customizer)
        self.assertIn('control.setAttribute("aria-label"', self.customizer)
        self.assertIn('state.collapsed = collapse ? cards().map(keyOf) : [];', self.customizer)

    def test_compact_customizer_controls_have_mobile_and_focus_styles(self):
        self.assertIn('.fc-user-hidden { display: none !important; }', self.css)
        self.assertIn('.fc-customizer-presets button:focus-visible', self.css)
        self.assertIn('@media (max-width: 600px)', self.css)


if __name__ == "__main__":
    unittest.main()
