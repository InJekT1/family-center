import unittest
from datetime import date
from types import SimpleNamespace
from unittest.mock import patch

import httpx

from app.health_ai import get_recommended_checkups, ask_gigachat


def member(member_id=1, birth_date="2020-01-01", gender="M"):
    return SimpleNamespace(
        id=member_id,
        display_name=f"Участник {member_id}",
        birth_date=birth_date,
        gender=gender,
    )


class CheckupRecommendationTests(unittest.TestCase):
    def test_missing_or_invalid_birth_dates_are_skipped(self):
        items = [member(1, ""), member(2, "not-a-date"), member(3, None)]
        self.assertEqual(get_recommended_checkups(items, set(), date(2026, 12, 16)), [])

    def test_child_recommendations_include_age_label_and_yearly_checks(self):
        recommendations = get_recommended_checkups(
            [member(birth_date="2025-06-16")], set(), date(2026, 12, 16)
        )
        self.assertTrue(any("514n_ped" in item["code"] for item in recommendations))
        self.assertTrue(any("514n_dent" in item["code"] for item in recommendations))
        self.assertTrue(any("514n_blood" in item["code"] for item in recommendations))
        self.assertTrue(all(item["age_label"] == "18 мес." for item in recommendations))

    def test_child_age_milestones_add_specialists_and_endocrinologist(self):
        recommendations = get_recommended_checkups(
            [member(birth_date="2012-12-16")], set(), date(2026, 12, 16)
        )
        codes = {item["code"].rsplit("_", 1)[-1] for item in recommendations}
        for suffix in ("neuro", "oph", "ent", "surg", "endo"):
            self.assertIn(suffix, codes)

    def test_completed_checkups_are_filtered_per_member_and_year(self):
        recommendations = get_recommended_checkups(
            [member(7, "2020-01-01")], {"7_2026_514n_ped"}, date(2026, 12, 16)
        )
        self.assertFalse(any(item["code"] == "7_2026_514n_ped" for item in recommendations))
        self.assertTrue(any(item["code"] == "7_2026_514n_dent" for item in recommendations))

    def test_adult_woman_gets_gynecology_and_mammography_from_40(self):
        recommendations = get_recommended_checkups(
            [member(2, "1986-12-16", "F")], set(), date(2026, 12, 16)
        )
        codes = {item["code"] for item in recommendations}
        self.assertTrue(any(code.endswith("_404n_gyn") for code in codes))
        self.assertTrue(any(code.endswith("_404n_mammo") for code in codes))
        self.assertFalse(any(code.endswith("_404n_fgds") for code in codes))

    def test_fgds_starts_at_45_and_not_before(self):
        at_45 = get_recommended_checkups(
            [member(3, "1981-12-16")], set(), date(2026, 12, 16)
        )
        day_before = get_recommended_checkups(
            [member(3, "1981-12-17")], set(), date(2026, 12, 16)
        )
        self.assertTrue(any(item["code"].endswith("_404n_fgds") for item in at_45))
        self.assertFalse(any(item["code"].endswith("_404n_fgds") for item in day_before))

    def test_age_is_calculated_correctly_before_and_on_birthday(self):
        before = get_recommended_checkups(
            [member(4, "2000-12-17")], set(), date(2026, 12, 16)
        )
        on_day = get_recommended_checkups(
            [member(4, "2000-12-16")], set(), date(2026, 12, 16)
        )
        self.assertTrue(all(item["age_label"] == "25 лет" for item in before))
        self.assertTrue(all(item["age_label"] == "26 лет" for item in on_day))


class GigaChatTests(unittest.IsolatedAsyncioTestCase):
    async def test_missing_auth_key_returns_setup_guidance_without_network(self):
        with patch.dict("os.environ", {"GIGACHAT_AUTH_KEY": ""}):
            result = await ask_gigachat("Привет")
        self.assertIn("GIGACHAT_AUTH_KEY", result)

    async def test_successful_token_and_chat_return_assistant_text(self):
        class FakeResponse:
            def __init__(self, payload):
                self.payload = payload

            def raise_for_status(self):
                return None

            def json(self):
                return self.payload

        class FakeClient:
            async def __aenter__(self):
                return self

            async def __aexit__(self, *args):
                return False

            async def post(self, url, **kwargs):
                if url.endswith("/oauth"):
                    return FakeResponse({"access_token": "test-token"})
                self.chat_payload = kwargs["json"]
                return FakeResponse({"choices": [{"message": {"content": "Готово"}}]})

        with patch.dict("os.environ", {"GIGACHAT_AUTH_KEY": "test-key"}):
            with patch("app.health_ai.httpx.AsyncClient", return_value=FakeClient()):
                self.assertEqual(await ask_gigachat("Привет"), "Готово")

    async def test_missing_access_token_returns_clear_error(self):
        class FakeResponse:
            def raise_for_status(self):
                return None

            def json(self):
                return {}

        class FakeClient:
            async def __aenter__(self):
                return self

            async def __aexit__(self, *args):
                return False

            async def post(self, *args, **kwargs):
                return FakeResponse()

        with patch.dict("os.environ", {"GIGACHAT_AUTH_KEY": "test-key"}):
            with patch("app.health_ai.httpx.AsyncClient", return_value=FakeClient()):
                self.assertIn("Не удалось получить токен", await ask_gigachat("Привет"))

    async def test_http_error_is_reported_without_leaking_unbounded_body(self):
        response = httpx.Response(401, text="x" * 300, request=httpx.Request("POST", "https://example.test"))
        class FakeClient:
            async def __aenter__(self):
                return self

            async def __aexit__(self, *args):
                return False

            async def post(self, *args, **kwargs):
                return FakeResponse()

        class FakeResponse:
            status_code = 401
            text = "x" * 300

            def raise_for_status(self):
                raise httpx.HTTPStatusError("unauthorized", request=response.request, response=response)

        with patch.dict("os.environ", {"GIGACHAT_AUTH_KEY": "test-key"}):
            with patch("app.health_ai.httpx.AsyncClient", return_value=FakeClient()):
                result = await ask_gigachat("Привет")
        self.assertIn("401", result)
        self.assertLess(len(result), 220)


if __name__ == "__main__":
    unittest.main()
