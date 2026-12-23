import json
import unittest

from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.v2.core.config import Settings
from app.v2.core.database import Base, build_engine, build_session_factory
from app.v2.core.passwords import hash_password
from app.v2.main import create_app
from app.v2.modules.family.models import Family
from app.v2.modules.identity.models import User


class V2EnglishProgressApiTests(unittest.TestCase):
    def setUp(self):
        self.engine = build_engine("sqlite://")
        Base.metadata.create_all(self.engine)
        self.factory = build_session_factory(self.engine)
        with Session(self.engine) as db:
            family = Family(name="Synthetic English family", invite_code="english-progress-family")
            db.add(family)
            db.flush()
            db.add_all([
                User(username="english-user", display_name="Learner", hashed_password=hash_password("english password long"), family_id=family.id),
                User(username="english-other", display_name="Other", hashed_password=hash_password("other password long"), family_id=family.id),
            ])
            db.commit()
        settings = Settings(session_secret="english-progress-secret-at-least-32-bytes", database_url="sqlite://", cookie_secure=False)
        self.app = create_app(settings, session_factory=self.factory)
        self.client = self._login("english-user", "english password long")
        self.other = self._login("english-other", "other password long")

    def _login(self, username, password):
        client = TestClient(self.app)
        csrf = client.get("/api/v2/auth/csrf").json()["csrf_token"]
        response = client.post("/api/v2/auth/login", json={"username": username, "password": password}, headers={"x-csrf-token": csrf})
        self.assertEqual(response.status_code, 200)
        return client

    def _csrf(self, client):
        return client.cookies.get("fc_v2_csrf")

    def tearDown(self):
        self.client.close()
        self.other.close()
        self.engine.dispose()

    def test_profile_scoped_round_trip_and_revision(self):
        payload = {"revision": 0, "records": {
            "fc-v2-english-progress-v3:1": '{"level":"A1","known":[1,2],"lessons":3}',
            "fc-v2-english-assessments:1": '{"attempts":2,"passed":1}',
        }}
        saved = self.client.put("/api/v2/english/progress", json=payload, headers={"x-csrf-token": self._csrf(self.client)})
        self.assertEqual(saved.status_code, 200, saved.text)
        self.assertEqual(saved.json()["revision"], 1)
        loaded = self.client.get("/api/v2/english/progress")
        self.assertEqual(loaded.json()["records"], payload["records"])
        self.assertEqual(self.other.get("/api/v2/english/progress").json()["records"], {})

    def test_stale_device_merge_keeps_unique_words_and_max_counters(self):
        headers = {"x-csrf-token": self._csrf(self.client)}
        first = self.client.put("/api/v2/english/progress", json={
            "revision": 0,
            "records": {"fc-v2-english-progress-v3:1": '{"known":[1,2],"lessons":4,"review":{"10":{"repetitions":2}}}'},
        }, headers=headers)
        self.assertEqual(first.status_code, 200)
        stale = self.client.put("/api/v2/english/progress", json={
            "revision": 0,
            "records": {"fc-v2-english-progress-v3:1": '{"known":[2,3],"lessons":3,"review":{"11":{"repetitions":1}}}'},
        }, headers=headers)
        self.assertEqual(stale.status_code, 200)
        merged = self.client.get("/api/v2/english/progress").json()
        import json
        record = json.loads(merged["records"]["fc-v2-english-progress-v3:1"])
        self.assertEqual(record["known"], [1, 2, 3])
        self.assertEqual(record["lessons"], 4)
        self.assertIn("10", record["review"])
        self.assertIn("11", record["review"])
        self.assertTrue(stale.json()["merged"])


    def test_summary_counts_unique_vocabulary_ids_not_duplicates(self):
        saved = self.client.put("/api/v2/english/progress", json={
            "revision": 0,
            "records": {"fc-v2-english-progress-v3:1": '{"level":"A2","known":[1,2,"2",3,1],"lessons":7}'},
        }, headers={"x-csrf-token": self._csrf(self.client)})
        self.assertEqual(saved.status_code, 200, saved.text)
        summary = self.client.get("/api/v2/english/progress/summary")
        self.assertEqual(summary.status_code, 200, summary.text)
        self.assertEqual(summary.json()["level"], "A2")
        self.assertEqual(summary.json()["unique_words_learned"], 3)
        self.assertEqual(summary.json()["completed_lessons"], 7)

    def test_server_summary_calculates_study_streak_from_completed_dates(self):
        from datetime import datetime, timedelta
        from zoneinfo import ZoneInfo
        today = datetime.now(ZoneInfo(self.app.state.settings.timezone_name)).date()
        dates = [(today - timedelta(days=offset)).isoformat() for offset in (0, 1, 2, 4)]
        saved = self.client.put("/api/v2/english/progress", json={
            "revision": 0,
            "records": {"fc-v2-english-progress-v3:1": json.dumps({
                "level": "B1", "known": [1, 2], "lessons": 5,
                "daily": {"completedDates": dates},
            })},
        }, headers={"x-csrf-token": self._csrf(self.client)})
        self.assertEqual(saved.status_code, 200, saved.text)
        summary = self.client.get("/api/v2/english/progress/summary")
        self.assertEqual(summary.status_code, 200, summary.text)
        self.assertEqual(summary.json()["study_days_total"], 4)
        self.assertEqual(summary.json()["current_streak"], 3)
        self.assertEqual(summary.json()["best_streak"], 3)
        self.assertEqual(summary.json()["last_study_date"], today.isoformat())
        self.assertEqual(summary.json()["study_days_last_7"], 3)
        self.assertEqual(len(summary.json()["last_7_days"]), 7)
        self.assertTrue(summary.json()["last_7_days"][-1]["studied"])

    def test_summary_exposes_due_reviews_and_mistake_queue(self):
        import json
        from datetime import datetime
        from zoneinfo import ZoneInfo
        now = datetime.now(ZoneInfo(self.app.state.settings.timezone_name)).timestamp() * 1000
        saved = self.client.put("/api/v2/english/progress", json={
            "revision": 0, "records": {"fc-v2-english-progress-v3:1": json.dumps({
                "known": [1, 2, 3],
                "review": {"1": {"dueAt": now - 1000}, "2": {"dueAt": now + 86400000}, "3": {"dueAt": now - 5000}},
                "mistakes": {"1": {"count": 2}, "2": {"count": 1}},
            })},
        }, headers={"x-csrf-token": self._csrf(self.client)})
        self.assertEqual(saved.status_code, 200, saved.text)
        summary = self.client.get("/api/v2/english/progress/summary").json()
        self.assertEqual(summary["review_due_count"], 2)
        self.assertEqual(summary["review_mistake_count"], 2)
        self.assertGreater(summary["next_review_at"], now)

    def test_records_cannot_be_written_under_another_profile_key(self):
        with Session(self.engine) as db:
            other_id = db.scalar(select(User.id).where(User.username == "english-other"))
        headers = {"x-csrf-token": self._csrf(self.client)}
        response = self.client.put("/api/v2/english/progress", json={
            "revision": 0,
            "records": {f"fc-v2-english-progress-v3:{other_id}": '{"level":"C2"}'},
        }, headers=headers)
        self.assertEqual(response.status_code, 422)
        self.assertEqual(self.client.get("/api/v2/english/progress").json()["records"], {})
        self.assertEqual(self.other.get("/api/v2/english/progress").json()["records"], {})

    def test_payload_limits_and_csrf(self):
        bad = self.client.put("/api/v2/english/progress", json={
            "revision": 0, "records": {"not-an-english-key": "x"},
        }, headers={"x-csrf-token": self._csrf(self.client)})
        self.assertEqual(bad.status_code, 422)
        too_large = self.client.put("/api/v2/english/progress", json={
            "revision": 0, "records": {"fc-v2-english-test": "x" * 16001},
        }, headers={"x-csrf-token": self._csrf(self.client)})
        self.assertEqual(too_large.status_code, 422)
        denied = self.client.put("/api/v2/english/progress", json={"revision": 0, "records": {}})
        self.assertEqual(denied.status_code, 403)


if __name__ == "__main__":
    unittest.main()
