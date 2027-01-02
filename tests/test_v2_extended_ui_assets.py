from pathlib import Path
import unittest

from tests.v2_asset_helpers import read_v2_template, read_v2_styles

def _read_extended_scripts(root):
    names = (
        "extended.js", "vehicle.js", "communication.js", "medication.js",
        "archive.js", "notification_preferences.js", "microphone_access.js",
    )
    return "\n".join((root / "static/v2" / name).read_text(encoding="utf-8") for name in names)


def _read_v2_styles(root):
    css_dir = root / "static/v2/css"
    return "\n".join((css_dir / name).read_text(encoding="utf-8") for name in (
        "base.css", "today.css", "shopping.css", "family_finance.css", "english.css"
    ))



class V2ExtendedUiAssetTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(__file__).resolve().parents[1]
        self.template = read_v2_template(self.root)
        self.script = _read_extended_scripts(self.root)
        self.styles = read_v2_styles(self.root)

    def test_medication_courses_can_be_edited_and_dose_marks_undone(self):
        medication_router = (self.root / "app/v2/modules/extended/medication_router.py").read_text(encoding="utf-8")
        extended_router = (self.root / "app/v2/modules/extended/router.py").read_text(encoding="utf-8")
        self.assertIn('@router.patch("/api/v2/health/medication-courses/{course_id}")', medication_router)
        self.assertIn('@router.delete("/api/v2/health/medication-courses/{course_id}/doses/{dose_id}"', medication_router)
        self.assertIn("register_medication_routes(router, session_dependency, health_user)", extended_router)
        self.assertIn("form.dataset.editId", self.script)
        self.assertIn("can_delete", self.script)
        self.assertIn("Удалить отметку о приёме", self.script)

    def test_vehicle_profile_and_log_are_connected(self):
        for element_id in ("vehicle-card", "vehicle-form", "vehicle-log-form", "vehicle-summary", "vehicle-log-list"):
            self.assertIn(f'id="{element_id}"', self.template)
        self.assertIn('getContext().apiRequest("/api/v2/vehicles",{method:"POST"', self.script)
        self.assertNotIn('"/api/v2/vehicle/logs"', self.script)
        self.assertIn('if(!activeVehicleId)throw new Error("Сначала добавьте автомобиль.")', self.script)
        self.assertIn("last_oil_mileage", self.script)
        self.assertIn("oil_remaining_km", self.script)
        self.assertIn("oil_due_soon", self.script)
        self.assertIn("Скоро замена масла", self.script)
        self.assertIn("vehicle-cost-summary", self.template)
        self.assertIn("/logs/summary?date_from=", self.script)
        self.assertIn("result.budgeted_amount", self.script)
        self.assertIn("add_to_budget", self.script)
        self.assertIn('name="fund_source"', self.template)
        self.assertIn("data.add_to_budget=data.amount>0", self.script)
        self.assertIn("result.total_amount", self.script)
        self.assertIn("result.total_count", self.script)
        self.assertIn("result.cost_per_100km", self.script)
        self.assertIn("result.cost_per_km", self.script)
        self.assertIn("Обновить пробег", self.script)
        self.assertIn("/mileage", self.script)
        self.assertIn("До ТО осталось", self.script)
        self.assertIn("В список покупок", self.script)
        self.assertIn("Масло и фильтры (8 000 км / 12 мес)", self.script)
        self.assertIn("Смена резины (6 мес)", self.script)
        self.assertIn("Тормозные колодки (30 000 км)", self.script)
        self.assertIn("oil_warn_km", self.script)
        self.assertIn("osago_expires_on", self.script)
        self.assertIn("name=\"liters\"", self.template)
        self.assertIn("mileage_delta_km", self.script)
        self.assertIn("Последнее ТО:", self.script)
        self.assertIn("ТО и ремонт за 12 месяцев:", self.script)
        self.assertIn('/logs/summary?date_from=', self.script)
        self.assertIn('result.budgeted_amount', self.script)

    def test_vehicle_funds_and_calculators_are_integrated(self):
        for element_id in ("vehicle-funds", "vehicle-general-balance",
                           "vehicle-panel-journal", "vehicle-panel-monthly", "vehicle-panel-trip",
                           "vehicle-month-save-topup", "vehicle-trip-stops"):
            self.assertIn(f'id="{element_id}"', self.template)
        self.assertNotIn('id="vehicle-rollover-fuel"', self.template)
        self.assertNotIn('$("vehicle-rollover-fuel")', self.script)
        self.assertIn('row.addEventListener("click",openFundManage)', self.script)
        self.assertIn('fundSelect.value=item.name', self.script)
        self.assertIn('grid-template-columns:1fr 1fr!important', self.styles)
        router = (self.root / "app/v2/modules/extended/router.py").read_text(encoding="utf-8")
        models = (self.root / "app/v2/modules/extended/models.py").read_text(encoding="utf-8")
        finance = (self.root / "app/v2/modules/finance/account_service.py").read_text(encoding="utf-8")
        self.assertIn('@router.get("/api/v2/vehicles/funds")', router)
        self.assertIn('@router.post("/api/v2/vehicles/funds/topup")', router)
        self.assertIn('@router.post("/api/v2/vehicles/funds/rollover-fuel")', router)
        self.assertIn('VEHICLE_FUND_NAMES = ("Бензин", "ТО и ремонт")', (self.root / "app/v2/modules/finance/constants.py").read_text(encoding="utf-8"))
        self.assertIn('fund_name:"Бензин"', self.script)
        self.assertIn('fund_source', self.script)
        self.assertIn('transfer_between_accounts', router)
        self.assertIn('VEHICLE_FUND_NAMES', finance)
        for field in ("tank_volume", "avg_consumption", "fuel_price", "work_days_per_month",
                      "commute_one_way_km", "weekend_km_per_month"):
            self.assertIn(field, models)
            self.assertIn(f'name="{field}"', self.template)
        self.assertIn('days*commute*2+weekend', self.script)
        self.assertIn('base*1.1', self.script)
        self.assertIn('tank*.15', self.script)
        self.assertIn('tank*.85', self.script)

    def test_vehicle_initial_state_is_compact_and_vehicle_actions_have_no_native_dialogs(self):
        vehicle_region = self.script[
            self.script.index("function renderVehicle(data)"):
            self.script.index("function renderVehicleLogs()")
        ]
        self.assertNotIn("window.prompt", vehicle_region)
        self.assertNotIn("window.confirm", vehicle_region)
        self.assertIn('id="vehicle-workspace" hidden', self.template)
        self.assertIn('id="vehicle-filters-details"', self.template)
        self.assertIn('id="vehicle-edit-details"', self.template)
        self.assertIn('data-vehicle-tab="journal"', self.template)
        self.assertIn('data-vehicle-tab="monthly"', self.template)
        self.assertIn('data-vehicle-tab="trip"', self.template)
        self.assertIn('bindTwoStepDelete(remove', vehicle_region)

    def test_family_statuses_can_be_published_and_seen(self):
        self.assertIn('id="family-status-form"', self.template)
        self.assertIn('id="family-status-list"', self.template)
        self.assertIn('"/api/v2/family/status"', self.script)
        self.assertIn("duration_hours", self.script)
        self.assertIn("срок истёк", self.script)
        self.assertIn("remaining", self.script)

    def test_family_chat_supports_rooms_and_messages(self):
        for element_id in ("chat-room-form", "chat-room-list", "chat-message-form", "chat-message-list", "chat-load-older"):
            self.assertIn(f'id="{element_id}"', self.template)
        self.assertIn('"/api/v2/chat/rooms"', self.script)
        self.assertIn('"/api/v2/chat/rooms/"+roomId+"/messages"', self.script)
        self.assertIn('data.room_type==="direct"&&data.member_ids.length!==1', self.script)
        self.assertIn("textContent=msg.body", self.script)
        self.assertIn("loadOlderMessages", self.script)
        self.assertIn("before_id=", self.script)

    def test_medication_courses_and_dose_history_are_connected(self):
        for element_id in ("medication-course-form", "medication-course-list", "medication-dose-form", "medication-dose-list", "medication-dose-summary"):
            self.assertIn(f'id="{element_id}"', self.template)
        self.assertIn('"/api/v2/health/medication-courses"', self.script)
        self.assertIn('"/api/v2/health/medication-courses/"+id+"/doses"', self.script)
        self.assertIn("const taken=", self.script)

    def test_notification_categories_are_persisted_and_module_visibility_is_respected(self):
        self.assertIn('id="notification-categories-form"', self.template)
        self.assertIn('"/api/v2/profile/notification-preferences"', self.script)
        settings = (self.root / "static/v2/settings.js").read_text(encoding="utf-8")
        self.assertIn('show_auto: "vehicle-card"', settings)
        self.assertIn('show_chat: "family-chat-card"', settings)
        self.assertIn('show_statuses: "family-status-card"', settings)
        self.assertIn('["health-card", "medication-card"]', settings)

    def test_extended_script_is_loaded_and_connected_to_dashboard_refresh(self):
        self.assertIn('/assets/v2/extended.js', self.template)
        dashboard = (self.root / "static/v2/dashboard_renderer.js").read_text(encoding="utf-8")
        self.assertIn("window.FCV2Extended?.render(snapshot", dashboard)


if __name__ == "__main__":
    unittest.main()


class V2ProfileAndNotificationWorkflowTests(unittest.TestCase):
    def test_english_module_visibility_is_applied_from_profile_settings(self):
        settings = (Path(__file__).resolve().parents[1] / "static/v2/settings.js").read_text(encoding="utf-8")
        self.assertIn('show_english: "english-card"', settings)

    def test_notification_categories_have_all_and_none_shortcuts(self):
        root = Path(__file__).resolve().parents[1]
        template = read_v2_template(root)
        script = _read_extended_scripts(root)
        self.assertIn('id="notification-categories-all"', template)
        self.assertIn('id="notification-categories-none"', template)
        self.assertIn('$("notification-categories-all")?.addEventListener("click"', script)
        self.assertIn('$("notification-categories-none")?.addEventListener("click"', script)

    def test_english_lesson_has_slow_pronunciation_option(self):
        root = Path(__file__).resolve().parents[1]
        template = (root / "templates/v2/today.html").read_text(encoding="utf-8")
        script = (root / "static/v2/english.js").read_text(encoding="utf-8")
        self.assertIn('data-lesson-speak-slow', script)
        self.assertIn('button.dataset.lessonSpeakSlow ? 0.62 : 0.82', script)
        self.assertIn('textContent = "Медленно"', script)


class V2ExtendedFilteringWorkflowTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(__file__).resolve().parents[1]
        self.template = read_v2_template(self.root)
        self.script = _read_extended_scripts(self.root)

    def test_vehicle_picker_supports_multiple_profiles_and_scoped_logs(self):
        self.assertIn('"/api/v2/vehicles"', self.script)
        self.assertIn('"/api/v2/vehicles/"+selected.id+"/logs?"+params.toString()', self.script)
        self.assertIn('"/api/v2/vehicles/"+activeVehicleId+"/logs"', self.script)
        self.assertIn('Добавить автомобиль', self.script)
        self.assertIn('Выбрать автомобиль', self.script)

    def test_vehicle_journal_filters_by_type_without_truncating_history(self):
        self.assertIn('id="vehicle-log-filter"', self.template)
        self.assertIn('id="vehicle-log-count"', self.template)
        self.assertIn("loadVehicleLogPage", self.script)
        self.assertIn("date_from", self.script)
        self.assertIn("date_to", self.script)
        self.assertIn("vehicleLogOffset", self.script)
        self.assertIn('id="vehicle-log-from"', self.template)
        self.assertIn('id="vehicle-log-to"', self.template)
        self.assertIn('id="vehicle-log-next"', self.template)
        self.assertNotIn("slice(0,8)", self.script)

    def test_chat_search_filters_loaded_messages_and_reports_match_count(self):
        self.assertIn('id="chat-message-search"', self.template)
        self.assertIn('id="chat-message-search-count"', self.template)
        self.assertIn("applyChatMessageSearch", self.script)
        self.assertIn("загруженных сообщений", self.script)

    def test_medication_courses_filter_by_member_and_active_state(self):
        self.assertIn('id="medication-member-filter"', self.template)
        self.assertIn('id="medication-state-filter"', self.template)
        self.assertIn("visibleCourses", self.script)
        self.assertIn("course.is_active", self.script)
