import unittest

from app.v2.core.config import Settings


class V2DeploymentConfigTests(unittest.TestCase):
    def test_development_defaults_remain_available_for_local_tests(self):
        Settings().validate_runtime()

    def test_staging_rejects_missing_or_weak_session_secret(self):
        settings = Settings(environment="staging", session_secret="too-short",
                            database_url="sqlite:////data/family-center-v2.db",
                            cookie_secure=True)
        with self.assertRaisesRegex(ValueError, "FC_SESSION_SECRET"):
            settings.validate_runtime()

    def test_staging_requires_secure_cookies(self):
        settings = Settings(environment="staging",
                            session_secret="a-secure-staging-secret-with-at-least-32-bytes",
                            database_url="sqlite:////data/family-center-v2.db",
                            cookie_secure=False)
        with self.assertRaisesRegex(ValueError, "FC_COOKIE_SECURE"):
            settings.validate_runtime()

    def test_staging_rejects_default_local_database(self):
        settings = Settings(environment="staging",
                            session_secret="a-secure-staging-secret-with-at-least-32-bytes",
                            database_url="sqlite:///./family-center-v2.db",
                            cookie_secure=True)
        with self.assertRaisesRegex(ValueError, "FC_DATABASE_URL"):
            settings.validate_runtime()

    def test_staging_accepts_explicit_isolated_persistent_configuration(self):
        settings = Settings(environment="staging",
                            session_secret="a-secure-staging-secret-with-at-least-32-bytes",
                            database_url="sqlite:////data/family-center-v2-staging.db",
                            cookie_secure=True)
        settings.validate_runtime()

    def test_amvera_branch_runs_v2_only_after_alembic_migrations(self):
        from pathlib import Path

        config = (Path(__file__).resolve().parents[1] / "amvera.yml").read_text(encoding="utf-8")
        self.assertIn("command: alembic upgrade head && uvicorn app.v2.main:app", config)
        self.assertIn("persistenceMount: /data", config)


if __name__ == "__main__":
    unittest.main()
