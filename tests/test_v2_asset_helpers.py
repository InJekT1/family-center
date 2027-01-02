from pathlib import Path
import tempfile
import unittest

from tests.v2_asset_helpers import read_v2_styles, read_v2_template


class V2AssetHelperTests(unittest.TestCase):
    def test_template_helper_expands_all_dashboard_partials(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            partials = root / "templates/v2/partials"
            partials.mkdir(parents=True)
            (root / "templates/v2/today.html").write_text(
                '{% include "partials/section.html" %}', encoding="utf-8"
            )
            (partials / "section.html").write_text(
                '<section>{% include "nested.html" %}</section>', encoding="utf-8"
            )
            (partials / "nested.html").write_text('<input id="nested-control">', encoding="utf-8")

            rendered = read_v2_template(root)

            self.assertIn('<input id="nested-control">', rendered)
            self.assertNotIn("{% include", rendered)

    def test_template_helper_rejects_includes_outside_v2_directory(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            template_dir = root / "templates/v2"
            template_dir.mkdir(parents=True)
            (template_dir / "today.html").write_text(
                '{% include "../../outside.html" %}', encoding="utf-8"
            )
            (root / "outside.html").write_text("outside", encoding="utf-8")

            with self.assertRaises(ValueError):
                read_v2_template(root)

    def test_stylesheet_helper_joins_files_in_cascade_order(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            css_dir = root / "static/v2/css"
            css_dir.mkdir(parents=True)
            names = ("base.css", "today.css", "today_overrides.css", "shopping.css", "family_finance.css", "english.css")
            for name in names:
                (css_dir / name).write_text(name, encoding="utf-8")

            styles = read_v2_styles(root)

            self.assertEqual(styles, "\n".join(names))


if __name__ == "__main__":
    unittest.main()
