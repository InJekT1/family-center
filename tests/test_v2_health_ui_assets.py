import unittest
from pathlib import Path


class V2HealthUiAssetTests(unittest.TestCase):
    def test_growth_measurement_history_has_structured_inputs_and_list(self):
        root = Path(__file__).resolve().parents[1]
        template = (root / "templates/v2/today.html").read_text(encoding="utf-8")
        script = (root / "static/v2/health.js").read_text(encoding="utf-8")
        self.assertIn('id="growth-form"', template)
        self.assertIn('name="height_cm"', template)
        self.assertIn('name="weight_kg"', template)
        self.assertIn('id="growth-list"', template)
        self.assertIn("/api/v2/health/records/measurements", script)
        self.assertIn("Измерение сохранено.", script)
        self.assertIn("к предыдущему:", script)
        self.assertIn("fc-growth-latest-summary", script)
        self.assertIn("Последние измерения:", script)
        self.assertIn("не прогноз", script)
        self.assertIn("delta.toFixed(1)", script)
        self.assertIn('id="growth-filter-from"', template)
        self.assertIn('id="growth-filter-to"', template)
        self.assertIn('date_from', script)
        self.assertIn('growth-filter-reset', script)
        self.assertIn('name="measurement_id"', template)
        self.assertIn('method: measurementId ? "PATCH" : "POST"', script)
        self.assertIn('Сохранить изменения', script)


if __name__ == "__main__":
    unittest.main()
