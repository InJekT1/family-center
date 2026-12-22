"""Tests for legacy background worker registration."""
import unittest
from unittest.mock import patch

from fastapi import FastAPI

from app.legacy_background import register_legacy_background_jobs


class LegacyBackgroundRegistrationTests(unittest.IsolatedAsyncioTestCase):
    async def test_registers_push_and_backup_workers_at_startup(self):
        application = FastAPI()
        register_legacy_background_jobs(
            application,
            database=object(),
            models=object(),
            realtime=object(),
            push_service=None,
            can_user_see=lambda *_: True,
        )
        self.assertEqual(len(application.router.on_startup), 1)

        scheduled = []

        def capture_task(coroutine):
            scheduled.append(coroutine)
            return object()

        with patch("app.legacy_background.asyncio.create_task", side_effect=capture_task):
            await application.router.on_startup[0]()

        self.assertEqual(len(scheduled), 2)
        names = {coroutine.cr_code.co_name for coroutine in scheduled}
        self.assertEqual(names, {"push_scheduler_loop", "daily_database_backup_loop"})
        for coroutine in scheduled:
            coroutine.close()


if __name__ == "__main__":
    unittest.main()
