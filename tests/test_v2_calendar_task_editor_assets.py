import unittest
from pathlib import Path


class V2CalendarTaskEditorAssetTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(__file__).resolve().parents[1]

    def test_task_editor_exposes_supported_task_fields_and_safe_actions(self):
        script = (self.root / "static/v2/calendar.js").read_text(encoding="utf-8")
        for value in ("title", "notes", "due_at", "repeat_interval", "custom_next_at", "is_shared"):
            self.assertIn(value, script)
        self.assertIn('"/api/v2/tasks/" + item.id', script)
        self.assertIn('"/api/v2/tasks/" + item.id + "/series/archive"', script)
        self.assertIn('is_archived: true', script)
        self.assertIn("История выполнения сохранится", script)

    def test_task_editor_is_available_to_creator_and_family_admin_for_shared_tasks(self):
        script = (self.root / "static/v2/calendar.js").read_text(encoding="utf-8")
        self.assertIn("item.created_by === snapshot.current_user_id || (item.is_shared && snapshot.family?.is_admin)", script)

    def test_task_editor_supports_family_assignees_and_displays_their_names(self):
        script = (self.root / "static/v2/calendar.js").read_text(encoding="utf-8")
        self.assertIn("snapshot.family?.members", script)
        self.assertIn('checkbox.name = "assigned_user_ids"', script)
        self.assertIn("assigned_user_ids: Array.from", script)
        self.assertIn('" · Исполнители: " + assignedNames.join(", ")', script)
        self.assertIn("fc-task-assignees", script)

    def test_calendar_has_task_filters_and_batch_completion_controls(self):
        template = (self.root / "templates/v2/partials/section_family.html").read_text(encoding="utf-8")
        script = (self.root / "static/v2/calendar.js").read_text(encoding="utf-8")
        for value in ("calendar-task-filter", "calendar-task-complete-selected", "calendar-task-selected-count"):
            self.assertIn(value, template)
        self.assertIn('activeTaskFilter === "mine"', script)
        self.assertIn('activeTaskFilter === "assigned"', script)
        self.assertIn('activeTaskFilter === "open"', script)
        self.assertIn('activeTaskFilter === "completed"', script)
        self.assertIn('row.classList.add("fc-agenda-overdue")', script)
        self.assertIn('item.all_day', script)
        self.assertIn('formatDay(item.starts_at)', script)
        self.assertIn('<option value="open">Незавершённые</option>', template)
        self.assertIn('<option value="completed">Завершённые</option>', template)
        self.assertIn('activeTaskFilter.startsWith("member:")', script)
        self.assertIn('"/api/v2/tasks/complete-batch"', script)
        self.assertIn("selectedBatchTaskIds", script)
        self.assertIn("latestRenderArgs", script)
        self.assertIn("render(latestRenderArgs)", script)
        self.assertIn('" · Подпункты " + item.completed_subtask_count + "/" + item.subtask_count', script)

    def test_private_task_editor_does_not_allow_assigning_other_family_members(self):
        script = (self.root / "static/v2/calendar.js").read_text(encoding="utf-8")
        self.assertIn("input.disabled = !shared.checked && Number(input.value) !== Number(snapshot.current_user_id)", script)
        self.assertIn('shared.addEventListener("change", syncAssigneeAvailability)', script)

    def test_calendar_supports_creating_and_identifying_one_level_subtasks(self):
        script = (self.root / "static/v2/calendar.js").read_text(encoding="utf-8")
        self.assertIn('addChild.textContent = "＋ Подпункт"', script)
        self.assertIn('parent_task_id: item.id', script)
        self.assertIn('"/api/v2/tasks"', script)
        self.assertIn('item.parent_task_id', script)
        self.assertIn("fc-agenda-subtask", script)

    def test_task_serialization_exposes_creator_for_ui_permissions(self):
        service = (self.root / "app/v2/modules/tasks/service.py").read_text(encoding="utf-8")
        self.assertIn('"created_by": task.created_by', service)


if __name__ == "__main__":
    unittest.main()
