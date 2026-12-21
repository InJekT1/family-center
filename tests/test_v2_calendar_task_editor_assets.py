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

    def test_task_editor_only_appears_for_task_creator(self):
        script = (self.root / "static/v2/calendar.js").read_text(encoding="utf-8")
        self.assertIn("item.created_by === snapshot.current_user_id", script)

    def test_task_serialization_exposes_creator_for_ui_permissions(self):
        service = (self.root / "app/v2/modules/tasks/service.py").read_text(encoding="utf-8")
        self.assertIn('"created_by": task.created_by', service)


if __name__ == "__main__":
    unittest.main()
