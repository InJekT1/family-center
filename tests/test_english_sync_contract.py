from pathlib import Path
import re
import unittest


class EnglishSyncContractTests(unittest.TestCase):
    def test_sync_exposes_account_snapshot_readiness_on_success_and_failure(self):
        root = Path(__file__).resolve().parents[1]
        script = (root / "static" / "english_sync.js").read_text(encoding="utf-8")
        self.assertIn("window.FamilyEnglishSyncReady=true", script)
        self.assertIn("family-english-sync-ready", script)
        self.assertGreaterEqual(script.count("family-english-sync-ready"), 2)

    def test_client_sync_keys_match_server_allowlist_exactly(self):
        root = Path(__file__).resolve().parents[1]
        script = (root / "static" / "english_sync.js").read_text(encoding="utf-8")
        main = (root / "app" / "main.py").read_text(encoding="utf-8")
        client_block = script.split("const KEYS=[", 1)[1].split("];", 1)[0]
        server_block = main.split("ENGLISH_COURSE_PROGRESS_KEYS = {", 1)[1].split("}", 1)[0]
        client_keys = re.findall(r"'(familyCenterEnglish[^']+)'", client_block)
        server_keys = re.findall(r'"(familyCenterEnglish[^"]+)"', server_block)
        self.assertEqual(len(client_keys), len(set(client_keys)), "Client sync keys must be unique")
        self.assertEqual(len(server_keys), len(set(server_keys)), "Server allowlist keys must be unique")
        self.assertEqual(set(client_keys), set(server_keys))

    def test_sync_and_srs_assets_have_cache_busters(self):
        root = Path(__file__).resolve().parents[1]
        index = (root / "templates" / "index.html").read_text(encoding="utf-8")
        self.assertRegex(index, r'english_sync\.js\?v=\d+')
        self.assertRegex(index, r'english_srs\.js\?v=\d+')

    def test_srs_legacy_keys_are_account_scoped_and_server_allowlisted(self):
        root = Path(__file__).resolve().parents[1]
        sync = (root / "static" / "english_sync.js").read_text(encoding="utf-8")
        srs = (root / "static" / "english_srs.js").read_text(encoding="utf-8")
        main = (root / "app" / "main.py").read_text(encoding="utf-8")
        legacy_block = srs.split("const LEGACY_KEYS={", 1)[1].split("};", 1)[0]
        legacy_keys = set(re.findall(r"'(familyCenterEnglish[^']+)'", legacy_block))
        client_block = sync.split("const KEYS=[", 1)[1].split("];", 1)[0]
        client_keys = set(re.findall(r"'(familyCenterEnglish[^']+)'", client_block))
        server_block = main.split("ENGLISH_COURSE_PROGRESS_KEYS = {", 1)[1].split("}", 1)[0]
        server_keys = set(re.findall(r'"(familyCenterEnglish[^"]+)"', server_block))
        self.assertTrue(legacy_keys)
        self.assertTrue(legacy_keys.issubset(client_keys))
        self.assertTrue(legacy_keys.issubset(server_keys))

    def test_unscoped_legacy_progress_requires_explicit_confirmation(self):
        root = Path(__file__).resolve().parents[1]
        script = (root / "static" / "english_sync.js").read_text(encoding="utf-8")
        self.assertIn("window.FamilyEnglishLegacyImportPending=hasLegacyCandidate", script)
        self.assertIn("family-english-legacy-imported", script)
        self.assertIn("Импортировать в этот аккаунт", script)
        self.assertIn("Исходные записи останутся на устройстве", script)


if __name__ == "__main__":
    unittest.main()
