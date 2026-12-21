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

    def test_task_serialization_exposes_creator_for_ui_permissions(self):
        service = (self.root / "app/v2/modules/tasks/service.py").read_text(encoding="utf-8")
        self.assertIn('"created_by": task.created_by', service)


if __name__ == "__main__":
    unittest.main()
