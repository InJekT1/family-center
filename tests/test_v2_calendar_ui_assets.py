import unittest
from pathlib import Path


import re


def read_dashboard_template(root):
    template = (root / "templates/v2/today.html").read_text(encoding="utf-8")
    partial_names = (
        "section_today.html",
        "section_family.html",
        "section_finance.html",
        "section_shopping.html",
        "section_services.html",
        "section_family_home_vehicle.html",
        "section_services_communication.html",
        "section_family_medication.html",
        "section_services_settings.html",
        "today_action_dialogs.html",
    )
    for name in partial_names:
        marker = '{% include "partials/' + name + '" %}'
        partial = (root / "templates/v2/partials" / name).read_text(encoding="utf-8")
        template = template.replace(marker, partial)
    return template
def read_dashboard_scripts(root):
    return "\n".join(path.read_text(encoding="utf-8") for path in sorted((root / "static/v2").glob("*.js")))


class V2CalendarUiAssetTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(__file__).resolve().parents[1]

    def test_extracted_today_calendar_controller_is_loaded_before_orchestrator(self):
        template = read_dashboard_template(self.root)
        controller = (self.root / "static/v2/today_calendar_controller.js").read_text(encoding="utf-8")
        self.assertIn("today_calendar_controller.js", template)
        self.assertLess(template.index("today_calendar_controller.js"), template.index("today.js"))
        self.assertIn("window.FCV2TodayCalendar = { buildAgendaQuery, init }", controller)
        self.assertIn("getTodayDate()", controller)
        self.assertIn('getViewMode() === "week" ? 7 : 1', controller)

    def test_calendar_query_includes_undated_backlog_only_for_week_view(self):
        controller = (self.root / "static/v2/today_calendar_controller.js").read_text(encoding="utf-8")
        self.assertIn('const buildAgendaQuery = (selectedDate, viewMode)', controller)
        self.assertIn('"&include_undated=" + (viewMode === "week" ? "true" : "false")', controller)
        self.assertIn('start.setDate(start.getDate() - mondayOffset)', controller)
        self.assertIn('end.setHours(23, 59, 59, 999)', controller)

    def test_dashboard_data_loader_is_loaded_before_orchestrator_and_preserves_data_contract(self):
        template = read_dashboard_template(self.root)
        loader = (self.root / "static/v2/today_data_loader.js").read_text(encoding="utf-8")
        self.assertIn("today_data_loader.js", template)
        self.assertLess(template.index("today_data_loader.js"), template.index("today.js"))
        self.assertIn("window.FCV2TodayDataLoader = { load }", loader)
        for endpoint in (
            "/api/v2/finance/summary", "/api/v2/finance/accounts",
            "/api/v2/calendar/events/agenda", "/api/v2/shopping/items/stores/summary",
            "/api/v2/vehicles/funds", "/api/v2/health/medication-courses",
            "/api/v2/birthdays",
        ):
            self.assertIn(endpoint, loader)
        for field in ("snapshot.finance =", "snapshot.calendar_agenda =", "snapshot.priority_agenda =",
                      "snapshot.shopping_funds =", "snapshot.vehicle_funds ="):
            self.assertIn(field, loader)

    def test_calendar_events_can_be_duplicated_from_the_agenda(self):
        script = (self.root / "static/v2/calendar.js").read_text(encoding="utf-8")
        self.assertIn("/api/v2/calendar/events/", script)
        self.assertIn("/duplicate", script)
        self.assertIn("Дублировать", script)
        template = read_dashboard_template(self.root)
        self.assertIn('id="calendar-event-delete-selected"', template)
        self.assertIn("/api/v2/calendar/events/delete-batch", script)
        self.assertIn('"/api/v2/calendar/events/" + item.id + "/series"', script)
        self.assertIn('"?scope=" + scope', script)
        self.assertIn("Серия и история", script)

    def test_calendar_has_day_picker_and_previous_next_today_controls(self):
        template = read_dashboard_template(self.root)
        script = (self.root / "static/v2/today_calendar_controller.js").read_text(encoding="utf-8")
        for control in ("calendar-date", "calendar-prev", "calendar-next", "calendar-today"):
            self.assertIn(f'id="{control}"', template)
            self.assertIn(f'getElementById("{control}")', script)
        self.assertIn("setDate", script)
        self.assertIn("refresh()", script)

    def test_agenda_fetch_uses_selected_local_day_and_keeps_date_after_refresh(self):
        script = read_dashboard_scripts(self.root)
        controller = (self.root / "static/v2/today_calendar_controller.js").read_text(encoding="utf-8")
        self.assertIn('new Date(selectedDate + "T00:00:00")', controller)
        self.assertIn('new Date(selectedDate + "T23:59:59")', controller)
        self.assertIn("calendarDateInput.value = selectedCalendarDate", script)
        self.assertNotIn("agendaEnd.setDate(agendaEnd.getDate() + 30)", script)

    def test_calendar_supports_day_and_monday_to_sunday_week_views(self):
        template = read_dashboard_template(self.root)
        script = (self.root / "static/v2/today.js").read_text(encoding="utf-8")
        self.assertIn('id="calendar-view-mode"', template)
        self.assertIn('value="day">День', template)
        self.assertIn('value="week">Неделя', template)
        controller = (self.root / "static/v2/today_calendar_controller.js").read_text(encoding="utf-8")
        self.assertIn('getViewMode() === "week" ? 7 : 1', controller)
        self.assertIn('const mondayOffset = (start.getDay() + 6) % 7', controller)
        self.assertIn('end.setDate(end.getDate() + 6)', controller)

    def test_week_view_requests_undated_tasks_as_backlog_but_day_view_does_not(self):
        script = (self.root / "static/v2/today_calendar_controller.js").read_text(encoding="utf-8")
        controller = (self.root / "static/v2/today_calendar_controller.js").read_text(encoding="utf-8")
        self.assertIn('"&include_undated=" + (viewMode === "week" ? "true" : "false")', controller)

    def test_calendar_renders_undated_backlog_with_clear_labels(self):
        script = (self.root / "static/v2/calendar.js").read_text(encoding="utf-8")
        self.assertIn(': "Без даты"', script)
        self.assertIn('? formatDate(item.starts_at) : "Без срока"', script)

    def test_calendar_can_bulk_reschedule_selected_tasks(self):
        template = read_dashboard_template(self.root)
        script = (self.root / "static/v2/calendar.js").read_text(encoding="utf-8")
        self.assertIn('id="calendar-task-reschedule-date"', template)
        self.assertIn('id="calendar-task-reschedule-selected"', template)
        self.assertIn('"/api/v2/tasks/reschedule-batch"', script)
        self.assertIn('due_at: dueAt.toISOString()', script)

    def test_dated_menu_shopping_form_calls_bulk_add_api(self):
        template = read_dashboard_template(self.root)
        script = (self.root / "static/v2/today.js").read_text(encoding="utf-8")
        self.assertIn('id="dated-menu-shopping-form"', template)
        self.assertIn('type="date" name="from_date"', template)
        self.assertIn('type="date" name="to_date"', template)
        self.assertIn('getElementById("dated-menu-shopping-form")', script)
        self.assertIn('"/api/v2/meals/dated/add-to-shopping"', script)
        self.assertIn("result.created_count", script)
        self.assertIn("result.skipped_count", script)

    def test_weekly_menu_slots_are_directly_editable_from_the_day_view(self):
        template = read_dashboard_template(self.root)
        script = (self.root / "static/v2/today.js").read_text(encoding="utf-8")
        self.assertIn('id="quick-meal-form"', template)
        self.assertIn('item = document.createElement("button")', script)
        self.assertIn('hiddenForm.elements.day_index.value = String(window.FCV2.selectedWeekDay)', script)
        self.assertIn('hiddenForm.elements.meal_type.value = mealType', script)
        self.assertIn('recipeSelect.value = slot?.recipe_id ? String(slot.recipe_id) : ""', script)
        self.assertIn('document.getElementById("meal-slot-dialog").showModal()', script)

    def test_quick_todo_parser_creates_today_deadlines_from_spoken_time(self):
        template = read_dashboard_template(self.root)
        script = read_dashboard_scripts(self.root)
        parser = (self.root / "static/v2/family-center.js").read_text(encoding="utf-8")
        self.assertIn('id="today-todos-card"', template)
        self.assertIn('parseTodoUtterance', script)
        self.assertIn('due_at:item.time?getTodayDate()+"T"+item.time+":00":null', script)
        self.assertIn('утра|дня|вечера|ночи', parser)
        self.assertIn('return title ? [{ title, time: null }] : []', parser)

    def test_quick_shopping_item_accepts_quantity_and_store(self):
        template = read_dashboard_template(self.root)
        script = (self.root / "static/v2/today.js").read_text(encoding="utf-8")
        self.assertIn('name="quantity" maxlength="60"', template)
        self.assertIn('quantity: values.get("quantity") || ""', script)
        self.assertIn('store_name: values.get("store_name") || ""', script)

    def test_calendar_can_filter_overdue_and_restore_completed_one_off_tasks(self):
        template = read_dashboard_template(self.root)
        script = (self.root / "static/v2/calendar.js").read_text(encoding="utf-8")
        self.assertIn('<option value="overdue">Просроченные</option>', template)
        self.assertIn('activeTaskFilter === "overdue"', script)
        self.assertIn('body: JSON.stringify({ is_completed: false })', script)
        self.assertIn('restore.textContent = "Вернуть"', script)

    def test_agenda_renders_all_items_for_selected_day(self):
        script = (self.root / "static/v2/calendar.js").read_text(encoding="utf-8")
        self.assertIn("visibleItems.forEach((item) => {", script)
        self.assertNotIn("items.slice(0, 8)", script)


if __name__ == "__main__":
    unittest.main()


class V2DashboardFilterAndSummaryTests(unittest.TestCase):
    def test_today_checklist_and_calendar_stats_are_visible(self):
        root = Path(__file__).resolve().parents[1]
        template = read_dashboard_template(root)
        script = "\n".join(path.read_text(encoding="utf-8") for path in (root / "static/v2").glob("*.js"))
        self.assertNotIn('id="tasks-card"', template)
        self.assertIn('id="today-todos-card"', template)
        self.assertIn('id="today-todos-completed"', template)
        self.assertIn('id="today-todo-create-time-toggle"', template)
        self.assertIn('id="calendar-stats-summary"', template)
        self.assertIn('calendarStats.events_upcoming_7d', script)
        self.assertIn('due_at:dueAt', script)
