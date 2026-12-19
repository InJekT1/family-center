from pathlib import Path
import unittest


class EnglishSyncContractTests(unittest.TestCase):
    def test_sync_exposes_account_snapshot_readiness_on_success_and_failure(self):
        root = Path(__file__).resolve().parents[1]
        script = (root / "static" / "english_sync.js").read_text(encoding="utf-8")
        self.assertIn("window.FamilyEnglishSyncReady=true", script)
        self.assertIn("family-english-sync-ready", script)
        self.assertGreaterEqual(script.count("family-english-sync-ready"), 2)

    def test_unscoped_legacy_progress_requires_explicit_confirmation(self):
        root = Path(__file__).resolve().parents[1]
        script = (root / "static" / "english_sync.js").read_text(encoding="utf-8")
        self.assertIn("window.FamilyEnglishLegacyImportPending=hasLegacyCandidate", script)
        self.assertIn("family-english-legacy-imported", script)
        self.assertIn("Импортировать в этот аккаунт", script)
        self.assertIn("Старые исходные записи останутся на устройстве", script)


if __name__ == "__main__":
    unittest.main()
