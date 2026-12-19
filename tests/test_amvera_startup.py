import subprocess
import unittest
from pathlib import Path


class AmveraStartupConfigurationTests(unittest.TestCase):
    def test_amvera_disables_stale_dependency_cache_and_uses_repairing_entrypoint(self):
        root = Path(__file__).resolve().parents[1]
        config = (root / "amvera.yml").read_text(encoding="utf-8")
        requirements = (root / "requirements.txt").read_text(encoding="utf-8")
        startup = root / "start_amvera.sh"
        script = startup.read_text(encoding="utf-8")

        self.assertIn("requirementsPath: requirements.txt", config)
        self.assertIn("useCache: false", config)
        self.assertIn("command: sh start_amvera.sh", config)
        self.assertIn("uvicorn==0.34.0", requirements)
        self.assertIn("python -m pip install --no-cache-dir --no-compile -r requirements.txt", script)
        self.assertIn("exec python -m uvicorn app.main:app", script)

    def test_amvera_startup_script_has_valid_shell_syntax(self):
        root = Path(__file__).resolve().parents[1]
        result = subprocess.run(
            ["sh", "-n", str(root / "start_amvera.sh")],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)


if __name__ == "__main__":
    unittest.main()
