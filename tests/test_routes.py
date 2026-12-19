import os
import re
import tempfile
import unittest
from unittest.mock import AsyncMock, patch
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import unquote

os.environ.setdefault("SESSION_SECRET", "route-test-session-secret")
os.environ.setdefault("VOICE_UPLOAD_DIR", "/tmp/family-center-route-test-voice")

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from starlette.testclient import TestClient
from starlette.websockets import WebSocketDisconnect

from app import database, models, push_service, realtime
from app.main import app, make_session_cookie
import app.main as main_module


class RouteAuthorizationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.engine = create_engine(
            "sqlite://",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
        cls.TestSessionLocal = sessionmaker(
            autocommit=False, autoflush=False, bind=cls.engine
        )
        cls.original_session_local = database.SessionLocal
        database.SessionLocal = cls.TestSessionLocal
        app.dependency_overrides[database.get_db] = cls.override_get_db
        cls.client = TestClient(app)

    @classmethod
    def tearDownClass(cls):
        app.dependency_overrides.pop(database.get_db, None)
        database.SessionLocal = cls.original_session_local
        cls.engine.dispose()

    @classmethod
    def override_get_db(cls):
        db = cls.TestSessionLocal()
        try:
            yield db
        finally:
            db.close()

    def setUp(self):
        models.Base.metadata.drop_all(bind=self.engine)
        models.Base.metadata.create_all(bind=self.engine)
        with self.TestSessionLocal() as db:
            family_a = models.Family(name="Family A", invite_code="family-a")
            family_b = models.Family(name="Family B", invite_code="family-b")
            db.add_all([family_a, family_b])
            db.flush()
            self.family_a_id = family_a.id
            self.family_b_id = family_b.id

            self.user_a = models.User(
                username="user-a", display_name="User A",
                hashed_password="unused", family_id=family_a.id,
                show_chat=True, show_health=True,
            )
            self.user_b = models.User(
                username="user-b", display_name="User B",
                hashed_password="unused", family_id=family_a.id,
                show_chat=True, show_health=True,
            )
            self.user_foreign = models.User(
                username="user-foreign", display_name="Foreign User",
                hashed_password="unused", family_id=family_b.id,
                show_chat=True, show_health=True,
            )
            db.add_all([self.user_a, self.user_b, self.user_foreign])
            db.flush()
            self.user_a_id = self.user_a.id
            self.user_b_id = self.user_b.id
            self.user_foreign_id = self.user_foreign.id
            db.commit()

        self.client.cookies.clear()
        self.client.cookies.set("user_id", make_session_cookie(self.user_a_id))

    def test_https_origin_is_accepted_when_amvera_forwards_internal_http(self):
        response = self.client.post(
            "/logout",
            headers={
                "origin": "https://testserver",
                "x-forwarded-proto": "https",
            },
            follow_redirects=False,
        )
        self.assertEqual(response.status_code, 303)

        rejected = self.client.post(
            "/logout",
            headers={"origin": "https://testserver"},
            follow_redirects=False,
        )
        self.assertEqual(rejected.status_code, 403)
        self.assertEqual(rejected.json().get("error"), "cross_origin_request_rejected")

    def test_websocket_accepts_https_origin_behind_amvera_proxy(self):
        path = f"/ws/{self.family_a_id}/{self.user_a_id}"
        with self.client.websocket_connect(
            path,
            headers={
                "origin": "https://testserver",
                "x-forwarded-proto": "https",
            },
        ):
            self.assertIn(self.family_a_id, realtime.manager.active_connections)
        self.assertNotIn(self.family_a_id, realtime.manager.active_connections)

    def test_websocket_rejects_cross_origin_and_foreign_family_sessions(self):
        path = f"/ws/{self.family_a_id}/{self.user_a_id}"
        with self.assertRaises(WebSocketDisconnect):
            with self.client.websocket_connect(
                path, headers={"origin": "https://attacker.example"}
            ):
                pass

        with self.client.websocket_connect(
            path, headers={"origin": "http://testserver"}
        ):
            self.assertIn(self.family_a_id, realtime.manager.active_connections)
        self.assertNotIn(self.family_a_id, realtime.manager.active_connections)

        self.client.cookies.set("user_id", make_session_cookie(self.user_foreign_id))
        with self.assertRaises(WebSocketDisconnect):
            with self.client.websocket_connect(
                f"/ws/{self.family_a_id}/{self.user_foreign_id}",
                headers={"origin": "http://testserver"},
            ):
                pass

    def test_websocket_origin_validator_rejects_missing_malformed_and_mismatched_origins(self):
        validator = main_module._is_same_origin_websocket
        self.assertTrue(validator("https://family.example", "family.example"))
        self.assertTrue(validator("http://localhost:8000/", "localhost:8000"))
        self.assertFalse(validator(None, "family.example"))
        self.assertFalse(validator("null", "family.example"))
        self.assertFalse(validator("https://attacker.example", "family.example"))
        self.assertFalse(validator("https://family.example/path", "family.example"))
        self.assertFalse(validator("javascript://family.example", "family.example"))

    def test_unknown_tab_url_falls_back_to_a_visible_home_section(self):
        response = self.client.get("/?tab=main")
        self.assertEqual(response.status_code, 200)
        self.assertIn('id="today" class="section active"', response.text)
        self.assertIn('id="shopping"', response.text)
        self.assertIn('id="budget"', response.text)
        self.assertIn('id="tasks"', response.text)
        self.assertIn('id="nav-today"', response.text)
        self.assertIn('href="/?tab=today"', response.text)
        self.assertIn('href="/?tab=shopping"', response.text)
        self.assertIn('href="/?tab=tasks"', response.text)
        self.assertIn('href="/?tab=chat"', response.text)
        self.assertIn('В фонде еды осталось', response.text)
        self.assertIn('В фонде быта и детей осталось', response.text)
        self.assertRegex(response.text, r'/static/family-center-ui\.css\?v=\d+')
        self.assertRegex(response.text, r'/static/family-center-ui\.js\?v=\d+')

    def test_today_uses_sql_balance_aggregate_instead_of_loading_transaction_rows(self):
        from sqlalchemy import event

        with self.TestSessionLocal() as db:
            db.add_all([
                models.Transaction(
                    family_id=self.family_a_id, user_id=self.user_a_id,
                    type="income", category="Зарплата", amount=1000,
                    is_personal=False, is_archived=False, period_label="Текущий",
                ),
                models.Transaction(
                    family_id=self.family_a_id, user_id=self.user_a_id,
                    type="expense", category="Продукты", amount=250,
                    is_personal=False, is_archived=False, period_label="Текущий",
                ),
                models.Transaction(
                    family_id=self.family_a_id, user_id=self.user_a_id,
                    type="income", category="Личное", amount=500,
                    is_personal=True, is_archived=False, period_label="Текущий",
                ),
            ])
            db.commit()

        statements = []
        def capture_sql(conn, cursor, statement, parameters, context, executemany):
            normalized = statement.lower()
            if "transactions" in normalized:
                statements.append(normalized)

        event.listen(self.engine, "before_cursor_execute", capture_sql)
        try:
            response = self.client.get("/?tab=today&b_mode=shared")
        finally:
            event.remove(self.engine, "before_cursor_execute", capture_sql)

        self.assertEqual(response.status_code, 200)
        self.assertIn("750 ₽", response.text)
        self.assertEqual(len(statements), 1)
        self.assertIn("sum(", statements[0])
        self.assertIn("case", statements[0])
        self.assertNotIn("order by transactions.created_at", statements[0])

    def test_shopping_tab_skips_vehicle_and_member_collection_queries(self):
        from sqlalchemy import event

        statements = []
        def capture_sql(conn, cursor, statement, parameters, context, executemany):
            statements.append(statement.lower())

        event.listen(self.engine, "before_cursor_execute", capture_sql)
        try:
            response = self.client.get("/?tab=shopping")
        finally:
            event.remove(self.engine, "before_cursor_execute", capture_sql)

        self.assertEqual(response.status_code, 200)
        sql = "\\n".join(statements)
        self.assertNotIn("from car_profiles", sql)
        self.assertNotIn("from users where users.family_id", sql)
        self.assertNotIn("from quick_status_buttons", sql)
        self.assertNotIn("from user_notification_preferences", sql)

    def test_family_hub_skips_unrelated_module_queries(self):
        from sqlalchemy import event

        statements = []
        def capture_sql(conn, cursor, statement, parameters, context, executemany):
            statements.append(statement.lower())

        event.listen(self.engine, "before_cursor_execute", capture_sql)
        try:
            response = self.client.get("/?tab=family")
        finally:
            event.remove(self.engine, "before_cursor_execute", capture_sql)

        self.assertEqual(response.status_code, 200)
        self.assertIn('id="family" class="section active"', response.text)
        self.assertNotIn('id="today"', response.text)
        sql = "\\n".join(statements)
        select_count = sum(statement.lstrip().startswith("select") for statement in statements)
        self.assertLessEqual(select_count, 4, "Family hub should avoid all unrelated module reads")
        for unrelated_table in (
            "transactions", "chat_messages", "english_words",
            "shopping_items", "medicine_cabinet_items", "car_logs",
            "storage_items", "child_growth_records",
        ):
            self.assertNotIn("from " + unrelated_table, sql)

    def test_child_growth_page_batches_growth_records_and_skips_other_modules(self):
        from sqlalchemy import event

        with self.TestSessionLocal() as db:
            first = models.ChildProfile(family_id=self.family_a_id, name="Child A")
            second = models.ChildProfile(family_id=self.family_a_id, name="Child B")
            db.add_all([first, second])
            db.flush()
            db.add_all([
                models.ChildGrowthRecord(
                    family_id=self.family_a_id, child_id=first.id,
                    measured_at="2026-12-01", height_cm=100, weight_kg=15,
                ),
                models.ChildGrowthRecord(
                    family_id=self.family_a_id, child_id=second.id,
                    measured_at="2026-12-02", height_cm=90, weight_kg=13,
                ),
            ])
            db.commit()

        statements = []
        def capture_sql(conn, cursor, statement, parameters, context, executemany):
            statements.append(statement.lower())

        event.listen(self.engine, "before_cursor_execute", capture_sql)
        try:
            response = self.client.get("/?tab=family_growth")
        finally:
            event.remove(self.engine, "before_cursor_execute", capture_sql)

        self.assertEqual(response.status_code, 200)
        self.assertIn('id="family_growth" class="section active"', response.text)
        self.assertIn("Child A", response.text)
        self.assertIn("Child B", response.text)
        sql = "\\n".join(statements)
        select_count = sum(statement.lstrip().startswith("select") for statement in statements)
        self.assertLessEqual(select_count, 5, "Child growth page should batch all child measurements")
        self.assertEqual(sql.count("from child_growth_records"), 1)
        for unrelated_table in (
            "transactions", "chat_messages", "english_words",
            "shopping_items", "medicine_cabinet_items", "car_logs",
        ):
            self.assertNotIn("from " + unrelated_table, sql)

    def test_family_hub_and_child_growth_records_are_family_scoped(self):
        hub = self.client.get("/?tab=family")
        self.assertEqual(hub.status_code, 200)
        self.assertIn('id="family" class="section active"', hub.text)
        self.assertIn('href="/?tab=family_growth"', hub.text)
        self.assertIn("Вещи и хранение", hub.text)

        created = self.client.post(
            "/family/child/add",
            data={"name": "Даша", "birth_date": "2023-04-15", "gender": "F"},
            follow_redirects=False,
        )
        self.assertEqual(created.status_code, 303)
        self.assertIn("family_growth", created.headers["location"])
        with self.TestSessionLocal() as db:
            child = db.query(models.ChildProfile).filter_by(
                family_id=self.family_a_id, name="Даша"
            ).one()
            child_id = child.id

        growth = self.client.post(
            f"/family/child/{child_id}/growth",
            data={"measured_at": "2026-12-18", "height_cm": "98.5", "weight_kg": "15.2"},
            follow_redirects=False,
        )
        self.assertEqual(growth.status_code, 303)
        with self.TestSessionLocal() as db:
            record = db.query(models.ChildGrowthRecord).filter_by(
                family_id=self.family_a_id, child_id=child_id
            ).one()
            self.assertEqual(record.height_cm, 98.5)
            self.assertEqual(record.weight_kg, 15.2)

        foreign = self.client.post(
            f"/family/child/{child_id + 1000}/growth",
            data={"measured_at": "2026-12-18", "height_cm": "99"},
            follow_redirects=False,
        )
        self.assertIn("family_child_not_found", foreign.headers["location"])

    def test_weather_city_suggestions_allow_one_character(self):
        class FakeResponse:
            def raise_for_status(self):
                return None

            def json(self):
                return {"features": [{"properties": {
                    "name": "Moscow", "state": "Moscow", "county": "Central District", "country": "Russia"
                }}]}

        class FakeClient:
            async def __aenter__(self):
                return self

            async def __aexit__(self, *args):
                return False

            async def get(self, *args, **kwargs):
                return FakeResponse()

        with patch.object(main_module.httpx, "AsyncClient", return_value=FakeClient()):
            response = self.client.get("/api/weather/suggest?q=M")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["suggestions"][0]["value"], "Moscow, Central District, Russia")

    def test_weather_city_suggestions_require_authentication(self):
        self.client.cookies.clear()
        response = self.client.get("/api/weather/suggest?q=My")
        self.assertEqual(response.status_code, 401)
        self.client.cookies.set("user_id", make_session_cookie(self.user_a_id))

    def test_weather_location_requires_district_when_same_city_repeats_in_region(self):
        places = [
            {"name": "Springfield", "country": "United States", "admin1": "Illinois", "admin2": "Sangamon County", "population": 100000},
            {"name": "Springfield", "country": "United States", "admin1": "Illinois", "admin2": "McHenry County", "population": 90000},
        ]
        place, error = main_module._select_weather_place(places, "Springfield, Illinois, United States")
        self.assertIsNone(place)
        self.assertIn("Уточните район", error)
        place, error = main_module._select_weather_place(places, "Springfield, McHenry County, Illinois, United States")
        self.assertEqual(error, "")
        self.assertEqual(place["admin2"], "McHenry County")

    def test_weather_city_suggestions_reject_overlong_query(self):
        response = self.client.get("/api/weather/suggest?q=" + ("M" * 81))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["suggestions"], [])
        self.assertIn("80 символов", response.json()["message"])
    def test_weather_symbol_mapping_handles_met_norway_codes(self):
        self.assertEqual(main_module._met_symbol_description("partlycloudy_day"), "Переменная облачность")
        self.assertEqual(main_module._met_symbol_description("heavysnowshowers_night"), "Сильный снегопад")
        self.assertEqual(main_module._met_symbol_description("unknown_symbol"), "Погодные условия уточняются")

    def test_photon_places_normalize_coordinates_and_region(self):
        places = main_module._photon_places([{
            "geometry": {"coordinates": [37.73, 55.91]},
            "properties": {
                "name": "Mytishchi", "country": "Russia",
                "state": "Moscow Oblast", "countrycode": "ru",
            },
        }])
        self.assertEqual(len(places), 1)
        self.assertEqual(places[0]["latitude"], 55.91)
        self.assertEqual(places[0]["longitude"], 37.73)
        self.assertEqual(places[0]["admin1"], "Moscow Oblast")
        self.assertEqual(places[0]["country_code"], "RU")

    def test_weather_endpoint_requests_city_when_not_configured(self):
        response = self.client.get("/api/weather")
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.json()["configured"])
        self.assertIn("Укажите город", response.json()["message"])

    def test_weather_endpoint_uses_met_norway_forecast(self):
        class FakeResponse:
            def __init__(self, payload, headers=None):
                self.payload = payload
                self.headers = headers or {}
                self.status_code = 200

            def raise_for_status(self):
                return None

            def json(self):
                return self.payload

        class FakeClient:
            instances = []

            def __init__(self, *args, **kwargs):
                self.default_headers = kwargs.get("headers") or {}
                self.calls = []
                self.instances.append(self)

            async def __aenter__(self):
                return self

            async def __aexit__(self, *args):
                return False

            async def get(self, url, **kwargs):
                self.calls.append((url, kwargs))
                if "photon.komoot.io/api/" in url:
                    return FakeResponse({"features": [{
                        "type": "Feature",
                        "geometry": {"type": "Point", "coordinates": [37.73, 55.91]},
                        "properties": {
                            "name": "Mytishchi", "country": "Russia", "state": "Moscow Oblast",
                            "countrycode": "RU", "population": 200000,
                        },
                    }]})
                return FakeResponse({"properties": {"timeseries": [{
                    "time": (datetime.now(timezone.utc) + timedelta(hours=1)).isoformat(),
                    "data": {
                        "instant": {"details": {
                            "air_temperature": -2.4, "apparent_air_temperature": -6.1, "wind_speed": 2.0
                        }},
                        "next_1_hours": {
                            "summary": {"symbol_code": "snow"},
                            "details": {"precipitation_amount": 0.6},
                        },
                    },
                }]}}, {"Expires": "Wed, 31 Dec 2099 23:59:59 GMT", "Last-Modified": "Tue, 01 Dec 2026 10:00:00 GMT"})

        main_module._WEATHER_CACHE.pop("mytishchi, russia|UTC", None)
        with self.TestSessionLocal() as db:
            user = db.query(models.User).filter_by(id=self.user_a_id).one()
            user.weather_city = "Mytishchi, Russia"
            db.commit()

        with patch.object(main_module.httpx, "AsyncClient", side_effect=FakeClient) as client_factory:
            response = self.client.get("/api/weather")

        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertTrue(data["available"])
        self.assertEqual(data["temperature"], -2)
        self.assertEqual(data["feels_like"], -6)
        self.assertEqual(data["wind"], 7)
        self.assertEqual(data["alerts"][0]["kind"], "snow")
        fake_client = FakeClient.instances[-1]
        self.assertIn("api.met.no/weatherapi/locationforecast/2.0/compact", fake_client.calls[1][0])
        self.assertIn("FamilyCenter/1.0", client_factory.call_args.kwargs["headers"]["User-Agent"])
        main_module._WEATHER_CACHE.pop("mytishchi, russia|UTC", None)

    def test_weather_location_requires_region_for_ambiguous_city(self):
        places = [
            {"name": "Springfield", "country": "United States", "admin1": "Illinois", "population": 100000},
            {"name": "Springfield", "country": "United States", "admin1": "Missouri", "population": 90000},
        ]
        place, error = main_module._select_weather_place(places, "Springfield")
        self.assertIsNone(place)
        self.assertIn("Укажите регион или страну", error)

    def test_weather_location_does_not_ignore_mismatched_region(self):
        places = [
            {"name": "Mytishchi", "country": "Russia", "admin1": "Moscow Oblast", "population": 200000},
        ]
        place, error = main_module._select_weather_place(places, "Mytishchi, France")
        self.assertIsNone(place)
        self.assertIn("не удалось сопоставить", error.casefold())

    def test_weather_location_uses_region_and_country_together(self):
        places = [
            {"name": "Springfield", "country": "United States", "admin1": "Illinois", "population": 100000},
            {"name": "Springfield", "country": "United States", "admin1": "Missouri", "population": 900000},
        ]
        place, error = main_module._select_weather_place(places, "Springfield, Illinois, United States")
        self.assertEqual(error, "")
        self.assertEqual(place["admin1"], "Illinois")

    def test_weather_location_selects_city_with_matching_country(self):
        places = [
            {"name": "Mytishchi", "country": "Russia", "admin1": "Moscow Oblast", "population": 200000},
            {"name": "Mytishchi", "country": "Other", "admin1": "Other region", "population": 500000},
        ]
        place, error = main_module._select_weather_place(places, "Mytishchi, Russia")
        self.assertEqual(error, "")
        self.assertEqual(place["country"], "Russia")

    def test_profile_update_saves_weather_city(self):
        response = self.client.post("/profile/update", data={
            "display_name": "User A", "birth_date": "", "gender": "M",
            "theme": "light", "salary_day": "", "weather_city": "Мытищи, Россия",
        }, follow_redirects=False)
        self.assertEqual(response.status_code, 303)
        with self.TestSessionLocal() as db:
            user = db.query(models.User).filter_by(id=self.user_a_id).one()
            self.assertEqual(user.weather_city, "Мытищи, Россия")

    def test_profile_and_settings_render_as_separate_sections(self):
        profile_response = self.client.get("/?tab=profile")
        self.assertEqual(profile_response.status_code, 200)
        self.assertIn('id="profile" class="section active"', profile_response.text)
        self.assertIn('action="/profile/update"', profile_response.text)
        self.assertIn('Сохранить личные данные', profile_response.text)
        self.assertIn('name="birth_date"', profile_response.text)

        settings_response = self.client.get("/?tab=settings")
        self.assertEqual(settings_response.status_code, 200)
        self.assertIn('id="settings" class="section active"', settings_response.text)
        self.assertIn('action="/settings/preferences"', settings_response.text)
        self.assertIn('name="theme"', settings_response.text)

    def test_application_preferences_update_theme_and_weather_city(self):
        response = self.client.post("/settings/preferences", data={
            "theme": "graphite", "weather_city": "Мытищи, Россия",
        }, follow_redirects=False)
        self.assertEqual(response.status_code, 303)
        self.assertIn("/?tab=settings", response.headers["location"])
        with self.TestSessionLocal() as db:
            user = db.query(models.User).filter_by(id=self.user_a_id).one()
            self.assertEqual(user.theme, "graphite")
            self.assertEqual(user.weather_city, "Мытищи, Россия")


    def test_profile_update_without_app_preferences_preserves_theme_and_weather_city(self):
        with self.TestSessionLocal() as db:
            user = db.query(models.User).filter_by(id=self.user_a_id).one()
            user.theme = "emerald"
            user.weather_city = "Мытищи, Россия"
            db.commit()
        response = self.client.post("/profile/update", data={
            "display_name": "User A Updated", "birth_date": "1995-04-12",
            "gender": "M", "salary_day": "25",
        }, follow_redirects=False)
        self.assertEqual(response.status_code, 303)
        self.assertIn("/?tab=profile", response.headers["location"])
        with self.TestSessionLocal() as db:
            user = db.query(models.User).filter_by(id=self.user_a_id).one()
            self.assertEqual(user.theme, "emerald")
            self.assertEqual(user.weather_city, "Мытищи, Россия")
            self.assertEqual(user.salary_day, 25)
    def test_every_registered_tab_renders_as_the_active_section(self):
        enabled_flags = (
            "show_budget", "show_shopping", "show_auto", "show_english",
            "show_health", "show_storage", "show_chat", "show_tasks",
        )
        with self.TestSessionLocal() as db:
            user = db.query(models.User).filter_by(id=self.user_a_id).one()
            for flag in enabled_flags:
                if hasattr(user, flag):
                    setattr(user, flag, True)
            db.commit()

        for tab in (
            "today", "shopping", "budget", "tasks", "chat",
            "auto", "english", "health", "storage", "profile", "settings",
        ):
            with self.subTest(tab=tab):
                response = self.client.get(f"/?tab={tab}")
                self.assertEqual(response.status_code, 200)
                self.assertIn(f'id="{tab}" class="section active"', response.text)

    def test_pwa_manifest_and_service_worker_are_served_from_static_files(self):
        manifest_response = self.client.get("/static/manifest.json")
        self.assertEqual(manifest_response.status_code, 200)
        manifest = manifest_response.json()
        self.assertEqual(manifest.get("display"), "standalone")
        self.assertEqual(manifest.get("orientation"), "portrait")
        self.assertEqual(
            {item["src"] for item in manifest.get("icons", [])},
            {"/static/icon-192.png", "/static/icon-512.png"},
        )

        worker_response = self.client.get("/sw.js")
        self.assertEqual(worker_response.status_code, 200)
        self.assertEqual(worker_response.headers.get("service-worker-allowed"), "/")
        self.assertIn("javascript", worker_response.headers.get("content-type", ""))
        self.assertIn("icon: '/static/icon-192.png'", worker_response.text)
        self.assertIn("badge: '/static/icon-192.png'", worker_response.text)

        for icon_path in (
            "/static/icon-192.png",
            "/static/icon-512.png",
            "/static/apple-touch-icon.png",
        ):
            icon_response = self.client.get(icon_path)
            self.assertEqual(icon_response.status_code, 200)
            self.assertTrue(icon_response.content.startswith(b"\x89PNG\r\n\x1a\n"))

    def test_offline_page_discloses_shopping_is_read_only_and_recipes_are_unavailable(self):
        response = self.client.get("/static/offline.html")
        self.assertEqual(response.status_code, 200)
        self.assertIn("Изменения списка покупок сохраняются в зашифрованной очереди", response.text)
        self.assertIn("Закрытие чека и списание средств выполняются только онлайн", response.text)
        self.assertIn("Рецепты пока не сохраняются", response.text)
        self.assertIn("Добавить товар", response.text)

    def test_budget_modes_keep_personal_transactions_out_of_shared_views(self):
        with self.TestSessionLocal() as db:
            family = db.query(models.Family).filter_by(id=self.family_a_id).one()
            family.current_period = "10.12.2026 – 09.01.2027"
            db.add_all([
                models.Transaction(
                    family_id=self.family_a_id, user_id=self.user_a_id,
                    author_name="User A", type="income", category="Доход",
                    comment="SHARED_VIEW_MARKER", amount=1000,
                    is_personal=False, period_label=family.current_period,
                    is_archived=False,
                ),
                models.Transaction(
                    family_id=self.family_a_id, user_id=self.user_a_id,
                    author_name="User A", type="income", category="Доход",
                    comment="PERSONAL_A_MARKER", amount=200,
                    is_personal=True, period_label=family.current_period,
                    is_archived=False,
                ),
                models.Transaction(
                    family_id=self.family_a_id, user_id=self.user_b_id,
                    author_name="User B", type="income", category="Доход",
                    comment="PERSONAL_B_MARKER", amount=300,
                    is_personal=True, period_label=family.current_period,
                    is_archived=False,
                ),
            ])
            db.commit()

        shared_response = self.client.get("/?tab=budget&b_mode=shared")
        self.assertEqual(shared_response.status_code, 200)
        self.assertIn("SHARED_VIEW_MARKER", shared_response.text)
        self.assertNotIn("PERSONAL_A_MARKER", shared_response.text)
        self.assertNotIn("PERSONAL_B_MARKER", shared_response.text)

        personal_response = self.client.get("/?tab=budget&b_mode=personal")
        self.assertEqual(personal_response.status_code, 200)
        self.assertIn("PERSONAL_A_MARKER", personal_response.text)
        self.assertNotIn("SHARED_VIEW_MARKER", personal_response.text)
        self.assertNotIn("PERSONAL_B_MARKER", personal_response.text)

    def test_archived_budget_totals_are_scoped_to_shared_or_own_personal_mode(self):
        period = "10.11.2026 – 09.12.2026"
        with self.TestSessionLocal() as db:
            db.add_all([
                models.Transaction(
                    family_id=self.family_a_id, user_id=self.user_a_id,
                    author_name="User A", type="income", category="Общий доход",
                    comment="ARCHIVED_SHARED_MARKER", amount=1000,
                    is_personal=False, period_label=period, is_archived=True,
                ),
                models.Transaction(
                    family_id=self.family_a_id, user_id=self.user_a_id,
                    author_name="User A", type="income", category="Личный доход",
                    comment="ARCHIVED_PERSONAL_A_MARKER", amount=200,
                    is_personal=True, period_label=period, is_archived=True,
                ),
                models.Transaction(
                    family_id=self.family_a_id, user_id=self.user_b_id,
                    author_name="User B", type="income", category="Личный доход",
                    comment="ARCHIVED_PERSONAL_B_MARKER", amount=300,
                    is_personal=True, period_label=period, is_archived=True,
                ),
            ])
            db.commit()

        shared = self.client.get("/?tab=budget&b_mode=shared")
        self.assertEqual(shared.status_code, 200)
        self.assertNotIn("ARCHIVED_PERSONAL_A_MARKER", shared.text)
        self.assertNotIn("ARCHIVED_PERSONAL_B_MARKER", shared.text)
        self.assertIn("1 000", shared.text)

        personal = self.client.get("/?tab=budget&b_mode=personal")
        self.assertEqual(personal.status_code, 200)
        self.assertNotIn("ARCHIVED_SHARED_MARKER", personal.text)
        self.assertNotIn("ARCHIVED_PERSONAL_B_MARKER", personal.text)
        self.assertIn("200", personal.text)

        archive = self.client.get(
            "/",
            params={"tab": "budget", "b_mode": "shared", "edit_period": period},
        )
        self.assertEqual(archive.status_code, 200)
        self.assertIn("ARCHIVED_SHARED_MARKER", archive.text)
        self.assertNotIn("ARCHIVED_PERSONAL_A_MARKER", archive.text)
        self.assertNotIn("ARCHIVED_PERSONAL_B_MARKER", archive.text)

        with self.TestSessionLocal() as db:
            shared_tx = db.query(models.Transaction).filter_by(
                family_id=self.family_a_id,
                comment="ARCHIVED_SHARED_MARKER",
            ).one()
            shared_tx_id = shared_tx.id
        edited = self.client.post(
            f"/transaction/edit/{shared_tx_id}",
            data={
                "category": "Исправленный общий доход",
                "amount": "1500",
                "comment": "ARCHIVED_SHARED_EDITED",
                "operation_key": "archive-shared-edit-regression",
                "b_mode": "shared",
                "edit_period": period,
            },
            follow_redirects=False,
        )
        self.assertEqual(edited.status_code, 303)
        refreshed = self.client.get(
            "/",
            params={"tab": "budget", "b_mode": "shared", "edit_period": period},
        )
        self.assertIn("ARCHIVED_SHARED_EDITED", refreshed.text)
        self.assertIn("1 500", refreshed.text)
        self.assertNotIn("ARCHIVED_PERSONAL_A_MARKER", refreshed.text)

    def test_shared_salary_contributions_require_explicit_period_completion(self):
        period = "10.11.2026 – 09.12.2026"
        with self.TestSessionLocal() as db:
            family = db.query(models.Family).filter_by(id=self.family_a_id).one()
            family.current_period = period
            user_a = db.query(models.User).filter_by(id=self.user_a_id).one()
            user_b = db.query(models.User).filter_by(id=self.user_b_id).one()
            user_a.salary_day = 10
            user_b.salary_day = 5
            db.commit()

        for category, amount in (("Зарплата", "50000"), ("Премия", "12000")):
            response = self.client.post(
                "/transaction/add",
                data={"t_type": "income", "category": category, "amount": amount, "is_salary_contribution": "on"},
                follow_redirects=False,
            )
            self.assertEqual(response.status_code, 303)

        with self.TestSessionLocal() as db:
            transactions = db.query(models.Transaction).filter_by(family_id=self.family_a_id).all()
            self.assertEqual(len(transactions), 2)
            self.assertTrue(all(tx.is_salary_contribution for tx in transactions))
            status = main_module.get_salary_cycle_status(db, self.family_a_id, period)
            self.assertEqual({person.id for person in status["missing"]}, {self.user_a_id, self.user_b_id})

        response = self.client.post("/budget/income/confirm", data={"confirmation": "complete"}, follow_redirects=False)
        self.assertEqual(response.status_code, 303)
        with self.TestSessionLocal() as db:
            status = main_module.get_salary_cycle_status(db, self.family_a_id, period)
            self.assertEqual([person.id for person in status["missing"]], [self.user_b_id])
            self.assertEqual(status["status_by_user"][self.user_a_id], "complete")
            salary_id = db.query(models.Transaction).filter_by(
                family_id=self.family_a_id, user_id=self.user_a_id, category="Зарплата"
            ).one().id

        self.client.post(
            f"/transaction/edit/{salary_id}",
            data={"category": "Зарплата исправлена", "amount": "51000", "comment": "Уточнение суммы"},
            follow_redirects=False,
        )
        with self.TestSessionLocal() as db:
            status = main_module.get_salary_cycle_status(db, self.family_a_id, period)
            self.assertEqual({person.id for person in status["missing"]}, {self.user_a_id, self.user_b_id})

        self.client.post("/budget/income/confirm", data={"confirmation": "complete"}, follow_redirects=False)

        # A later dividend/bonus invalidates the completion mark, so it cannot be missed.
        response = self.client.post(
            "/transaction/add",
            data={"t_type": "income", "category": "Дивиденды", "amount": "8000", "is_salary_contribution": "on"},
            follow_redirects=False,
        )
        self.assertEqual(response.status_code, 303)
        with self.TestSessionLocal() as db:
            status = main_module.get_salary_cycle_status(db, self.family_a_id, period)
            self.assertEqual({person.id for person in status["missing"]}, {self.user_a_id, self.user_b_id})

        self.client.cookies.set("user_id", make_session_cookie(self.user_a_id))
        self.client.post("/budget/income/confirm", data={"confirmation": "complete"}, follow_redirects=False)
        self.client.cookies.set("user_id", make_session_cookie(self.user_b_id))
        response = self.client.post("/budget/income/confirm", data={"confirmation": "no_income"}, follow_redirects=False)
        self.assertEqual(response.status_code, 303)
        with self.TestSessionLocal() as db:
            status = main_module.get_salary_cycle_status(db, self.family_a_id, period)
            self.assertEqual(status["missing"], [])
            self.assertEqual(status["status_by_user"][self.user_b_id], "no_income")



    def test_shared_budget_shows_member_with_no_shared_income(self):
        with self.TestSessionLocal() as db:
            family = db.query(models.Family).filter_by(id=self.family_a_id).one()
            family.current_period = "10.12.2026 – 09.01.2027"
            user_a = db.query(models.User).filter_by(id=self.user_a_id).one()
            user_b = db.query(models.User).filter_by(id=self.user_b_id).one()
            user_a.display_name = "Получает доход"
            user_b.display_name = "Без поступлений"
            db.add(models.Transaction(
                family_id=self.family_a_id, user_id=self.user_a_id,
                author_name="Получает доход", type="income", category="Аванс",
                amount=1000, is_personal=False, period_label=family.current_period,
                is_archived=False,
            ))
            db.add(models.Transaction(
                family_id=self.family_a_id, user_id=self.user_b_id,
                author_name="Без поступлений", type="income", category="Личный доход",
                amount=9000, is_personal=True, period_label=family.current_period,
                is_archived=False,
            ))
            db.commit()

        response = self.client.get("/?tab=budget&b_mode=shared")
        self.assertEqual(response.status_code, 200)
        self.assertIn("Получает доход", response.text)
        self.assertIn("Без поступлений", response.text)
        self.assertIn("+0", response.text)

    def test_budget_contributions_keep_members_with_same_display_name_separate(self):
        with self.TestSessionLocal() as db:
            family = db.query(models.Family).filter_by(id=self.family_a_id).one()
            family.current_period = "10.12.2026 – 09.01.2027"
            user_a = db.query(models.User).filter_by(id=self.user_a_id).one()
            user_b = db.query(models.User).filter_by(id=self.user_b_id).one()
            user_a.display_name = "Родитель"
            user_b.display_name = "Родитель"
            db.add_all([
                models.Transaction(family_id=self.family_a_id, user_id=self.user_a_id, author_name="Родитель", type="income", category="Аванс", amount=1000, is_personal=False, period_label=family.current_period, is_archived=False),
                models.Transaction(family_id=self.family_a_id, user_id=self.user_b_id, author_name="Родитель", type="income", category="Зарплата", amount=2000, is_personal=False, period_label=family.current_period, is_archived=False),
            ])
            db.commit()

        response = self.client.get("/?tab=budget&b_mode=shared")
        self.assertEqual(response.status_code, 200)
        self.assertIn("Родитель (user-a)", response.text)
        self.assertIn("Родитель (user-b)", response.text)

    def test_separate_shared_income_and_expense_submissions_both_update_ledger(self):
        with self.TestSessionLocal() as db:
            family = db.query(models.Family).filter_by(id=self.family_a_id).one()
            family.current_period = "10.12.2026 – 09.01.2027"
            db.commit()

        income_one = self.client.post(
            "/transaction/add",
            data={
                "t_type": "income", "category": "Аванс",
                "amount": "30000", "operation_key": "income-advance-a",
            },
            follow_redirects=False,
        )
        income_two = self.client.post(
            "/transaction/add",
            data={
                "t_type": "income", "category": "Зарплата",
                "amount": "70000", "operation_key": "income-salary-b",
            },
            follow_redirects=False,
        )
        expense = self.client.post(
            "/transaction/add",
            data={
                "t_type": "expense", "category": "Покупки",
                "amount": "12500", "operation_key": "expense-shopping-c",
            },
            follow_redirects=False,
        )
        self.assertEqual(income_one.status_code, 303)
        self.assertEqual(income_two.status_code, 303)
        self.assertEqual(expense.status_code, 303)
        with self.TestSessionLocal() as db:
            txs = db.query(models.Transaction).filter_by(
                family_id=self.family_a_id, is_archived=False,
                is_personal=False,
            ).all()
            income_total = sum(tx.amount for tx in txs if tx.type == "income")
            expense_total = sum(tx.amount for tx in txs if tx.type == "expense")
            self.assertEqual(len(txs), 3)
            self.assertEqual(income_total, 100000)
            self.assertEqual(expense_total, 12500)
            self.assertEqual(income_total - expense_total, 87500)

    def test_add_transaction_rejects_overlong_category_and_comment(self):
        too_long_category = self.client.post(
            "/transaction/add",
            data={
                "t_type": "expense",
                "category": "К" * 121,
                "amount": "100",
                "operation_key": "long-category-rejected",
            },
            follow_redirects=False,
        )
        too_long_comment = self.client.post(
            "/transaction/add",
            data={
                "t_type": "expense",
                "category": "Покупки",
                "amount": "100",
                "comment": "К" * 501,
                "operation_key": "long-comment-rejected",
            },
            follow_redirects=False,
        )

        self.assertEqual(too_long_category.status_code, 303)
        self.assertIn("err=invalid_transaction", too_long_category.headers.get("location", ""))
        self.assertEqual(too_long_comment.status_code, 303)
        self.assertIn("err=invalid_transaction", too_long_comment.headers.get("location", ""))
        with self.TestSessionLocal() as db:
            self.assertEqual(
                db.query(models.Transaction).filter_by(family_id=self.family_a_id).count(),
                0,
            )

    def test_any_shared_income_add_edit_delete_invalidates_completion(self):
        period = "10.11.2026 – 09.12.2026"
        with self.TestSessionLocal() as db:
            family = db.query(models.Family).filter_by(id=self.family_a_id).one()
            family.current_period = period
            user = db.query(models.User).filter_by(id=self.user_a_id).one()
            user.salary_day = 10
            db.commit()

        self.client.post("/budget/income/confirm", data={"confirmation": "complete"}, follow_redirects=False)
        added = self.client.post(
            "/transaction/add",
            data={"t_type": "income", "category": "Возврат долга", "amount": "3500"},
            follow_redirects=False,
        )
        self.assertEqual(added.status_code, 303)
        with self.TestSessionLocal() as db:
            transaction = db.query(models.Transaction).filter_by(family_id=self.family_a_id).one()
            transaction_id = transaction.id
            self.assertTrue(transaction.is_salary_contribution)
            status = main_module.get_salary_cycle_status(db, self.family_a_id, period)
            self.assertEqual([person.id for person in status["missing"]], [self.user_a_id])

        self.client.post("/budget/income/confirm", data={"confirmation": "complete"}, follow_redirects=False)
        edited = self.client.post(
            f"/transaction/edit/{transaction_id}",
            data={"category": "Возврат долга", "amount": "3600", "comment": "Исправленная сумма"},
            follow_redirects=False,
        )
        self.assertEqual(edited.status_code, 303)
        with self.TestSessionLocal() as db:
            status = main_module.get_salary_cycle_status(db, self.family_a_id, period)
            self.assertEqual([person.id for person in status["missing"]], [self.user_a_id])

        self.client.post("/budget/income/confirm", data={"confirmation": "complete"}, follow_redirects=False)
        deleted = self.client.post(f"/transaction/delete/{transaction_id}", follow_redirects=False)
        self.assertEqual(deleted.status_code, 303)
        with self.TestSessionLocal() as db:
            status = main_module.get_salary_cycle_status(db, self.family_a_id, period)
            self.assertEqual([person.id for person in status["missing"]], [self.user_a_id])

    def test_personal_income_does_not_satisfy_shared_salary_cycle(self):
        period = "10.11.2026 – 09.12.2026"
        with self.TestSessionLocal() as db:
            family = db.query(models.Family).filter(
                models.Family.id == self.family_a_id
            ).one()
            family.current_period = period
            user_a = db.query(models.User).filter(models.User.id == self.user_a_id).one()
            user_a.salary_day = 10
            db.commit()

        response = self.client.post(
            "/transaction/add",
            data={
                "t_type": "income",
                "category": "Подработка",
                "amount": "7000",
                "is_personal": "on",
                "is_salary_contribution": "on",
            },
            follow_redirects=False,
        )
        self.assertEqual(response.status_code, 303)

        with self.TestSessionLocal() as db:
            transaction = db.query(models.Transaction).one()
            self.assertTrue(transaction.is_personal)
            self.assertFalse(transaction.is_salary_contribution)
            status = main_module.get_salary_cycle_status(db, self.family_a_id, period)
            self.assertEqual([member.id for member in status["missing"]], [self.user_a_id])

    def test_chat_send_rejects_room_from_another_family(self):
        with self.TestSessionLocal() as db:
            room = models.ChatRoom(
                family_id=self.family_b_id, title="Foreign room",
                chat_type="group", member_ids="",
            )
            db.add(room)
            db.commit()
            room_id = room.id

        response = self.client.post(
            "/api/chat/send",
            data={"room_id": room_id, "text": "Should not be delivered"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json().get("status"), "error")
        with self.TestSessionLocal() as db:
            self.assertEqual(db.query(models.ChatMessage).count(), 0)

    def test_chat_send_allows_family_wide_group_with_empty_members(self):
        with self.TestSessionLocal() as db:
            room = models.ChatRoom(
                family_id=self.family_a_id, title="Family room",
                chat_type="group", member_ids="",
            )
            db.add(room)
            db.commit()
            room_id = room.id

        response = self.client.post(
            "/api/chat/send",
            data={"room_id": room_id, "text": "Hello family"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json().get("status"), "ok")
        with self.TestSessionLocal() as db:
            message = db.query(models.ChatMessage).one()
            self.assertEqual(message.family_id, self.family_a_id)
            self.assertEqual(message.sender_id, self.user_a_id)
            self.assertEqual(message.text, "Hello family")

    def test_voice_send_accepts_family_wide_group_and_stores_private_file(self):
        with tempfile.TemporaryDirectory() as upload_dir:
            original_upload_dir = main_module.VOICE_UPLOAD_DIR
            main_module.VOICE_UPLOAD_DIR = upload_dir
            try:
                with self.TestSessionLocal() as db:
                    room = models.ChatRoom(
                        family_id=self.family_a_id, title="Family room",
                        chat_type="group", member_ids="",
                    )
                    db.add(room)
                    db.commit()
                    room_id = room.id

                response = self.client.post(
                    "/api/chat/voice",
                    data={"room_id": str(room_id), "duration": "3", "waveform": "[1,2]"},
                    files={"audio": ("voice.webm", b"test-audio", "audio/webm")},
                )
                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.json().get("status"), "ok")
                with self.TestSessionLocal() as db:
                    message = db.query(models.ChatMessage).one()
                    self.assertTrue(message.audio_path.startswith("/media/voice/"))
                    filename = Path(message.audio_path).name
                    self.assertTrue((Path(upload_dir) / filename).is_file())
            finally:
                main_module.VOICE_UPLOAD_DIR = original_upload_dir


    def test_chat_send_rejects_non_member_of_direct_room(self):
        with self.TestSessionLocal() as db:
            room = models.ChatRoom(
                family_id=self.family_a_id, title="Private room",
                chat_type="direct", member_ids=str(self.user_b_id),
            )
            db.add(room)
            db.commit()
            room_id = room.id

        response = self.client.post(
            "/api/chat/send",
            data={"room_id": room_id, "text": "Should not be delivered"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json().get("status"), "error")
        with self.TestSessionLocal() as db:
            self.assertEqual(db.query(models.ChatMessage).count(), 0)

    def test_private_voice_file_is_visible_only_to_room_member(self):
        with tempfile.TemporaryDirectory() as upload_dir:
            original_upload_dir = main_module.VOICE_UPLOAD_DIR
            main_module.VOICE_UPLOAD_DIR = upload_dir
            try:
                filename = f"voice_{self.family_a_id}_abcdef123456.webm"
                (Path(upload_dir) / filename).write_bytes(b"private-audio")
                with self.TestSessionLocal() as db:
                    room = models.ChatRoom(
                        family_id=self.family_a_id, title="Private room",
                        chat_type="direct", member_ids=str(self.user_b_id),
                    )
                    db.add(room)
                    db.flush()
                    db.add(models.ChatMessage(
                        room_id=room.id, family_id=self.family_a_id,
                        sender_id=self.user_b_id, sender_name="User B",
                        text="Voice", audio_path=f"/media/voice/{filename}",
                    ))
                    db.commit()

                denied = self.client.get(f"/media/voice/{filename}")
                self.assertEqual(denied.status_code, 404)

                self.client.cookies.set("user_id", make_session_cookie(self.user_b_id))
                allowed = self.client.get(f"/media/voice/{filename}")
                self.assertEqual(allowed.status_code, 200)
                self.assertEqual(allowed.content, b"private-audio")
            finally:
                main_module.VOICE_UPLOAD_DIR = original_upload_dir

    def test_checkup_cannot_be_completed_for_member_of_another_family(self):
        response = self.client.post(
            "/health/checkup/done",
            data={"member_id": self.user_foreign_id, "checkup_code": "TEST-001"},
            follow_redirects=False,
        )
        self.assertEqual(response.status_code, 303)
        with self.TestSessionLocal() as db:
            self.assertEqual(db.query(models.CheckupHistory).count(), 0)

    def test_checkup_can_be_completed_for_member_of_same_family(self):
        response = self.client.post(
            "/health/checkup/done",
            data={"member_id": self.user_b_id, "checkup_code": "TEST-002"},
            follow_redirects=False,
        )
        self.assertEqual(response.status_code, 303)
        with self.TestSessionLocal() as db:
            record = db.query(models.CheckupHistory).one()
            self.assertEqual(record.family_id, self.family_a_id)
            self.assertEqual(record.member_id, self.user_b_id)
            self.assertEqual(record.checkup_code, "TEST-002")

    def test_voice_send_rejects_non_member_of_direct_room_without_writing_file(self):
        with tempfile.TemporaryDirectory() as upload_dir:
            original_upload_dir = main_module.VOICE_UPLOAD_DIR
            main_module.VOICE_UPLOAD_DIR = upload_dir
            try:
                with self.TestSessionLocal() as db:
                    room = models.ChatRoom(
                        family_id=self.family_a_id, title="Private room",
                        chat_type="direct", member_ids=str(self.user_b_id),
                    )
                    db.add(room)
                    db.commit()
                    room_id = room.id

                response = self.client.post(
                    "/api/chat/voice",
                    data={"room_id": str(room_id), "duration": "2", "waveform": "[]"},
                    files={"audio": ("voice.webm", b"private-audio", "audio/webm")},
                )
                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.json().get("status"), "error")
                self.assertEqual(list(Path(upload_dir).iterdir()), [])
                with self.TestSessionLocal() as db:
                    self.assertEqual(db.query(models.ChatMessage).count(), 0)
            finally:
                main_module.VOICE_UPLOAD_DIR = original_upload_dir

    def test_voice_send_rejects_another_users_assistant_room(self):
        with tempfile.TemporaryDirectory() as upload_dir:
            original_upload_dir = main_module.VOICE_UPLOAD_DIR
            main_module.VOICE_UPLOAD_DIR = upload_dir
            try:
                with self.TestSessionLocal() as db:
                    room = models.ChatRoom(
                        family_id=self.family_a_id, title="Assistant",
                        chat_type="assistant", owner_id=self.user_b_id,
                    )
                    db.add(room)
                    db.commit()
                    room_id = room.id

                response = self.client.post(
                    "/api/chat/voice",
                    data={"room_id": str(room_id), "duration": "2", "waveform": "[]"},
                    files={"audio": ("voice.webm", b"private-audio", "audio/webm")},
                )
                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.json().get("status"), "error")
                self.assertEqual(list(Path(upload_dir).iterdir()), [])
                with self.TestSessionLocal() as db:
                    self.assertEqual(db.query(models.ChatMessage).count(), 0)
            finally:
                main_module.VOICE_UPLOAD_DIR = original_upload_dir

    def test_disabled_feature_modules_block_all_direct_mutation_routes(self):
        plan_date = (datetime.now() + timedelta(days=2)).strftime("%Y-%m-%d")
        visit_at = (datetime.now() + timedelta(days=2)).strftime("%Y-%m-%dT%H:%M")
        with self.TestSessionLocal() as db:
            actor = db.query(models.User).filter_by(id=self.user_a_id).one()
            for flag in (
                "show_auto", "show_bdays", "show_storage", "show_recipes",
                "show_chat", "show_statuses",
            ):
                setattr(actor, flag, False)
            car = models.CarProfile(
                family_id=self.family_a_id, car_name="Original car",
                current_mileage=12000, last_oil_mileage=10000,
                maintenance_fund=100, fuel_budget_month=200, fuel_spent_month=50,
            )
            birthday = models.Birthday(
                family_id=self.family_a_id, owner_id=self.user_a_id,
                person_name="Original birthday", birth_date="1990-01-01",
                gift_ideas="Original gifts", is_shared=True,
            )
            storage = models.StorageItem(
                family_id=self.family_a_id, title="Original box",
                category="Сезонное", location="Closet",
            )
            recipe = models.Recipe(
                family_id=self.family_a_id, owner_id=self.user_a_id,
                category="Супы", title="Original recipe",
                ingredients="Water", instructions="Boil", is_shared=True,
            )
            weekly = models.WeeklyMealPlan(
                family_id=self.family_a_id, day_index=0,
                meal_type="breakfast", custom_title="Original meal",
            )
            dated = models.DatedMealPlan(
                family_id=self.family_a_id, plan_date=plan_date,
                meal_type="dinner", custom_title="Original dated meal",
            )
            room = models.ChatRoom(
                family_id=self.family_a_id, title="Original room",
                chat_type="direct",
                member_ids=",".join(str(x) for x in sorted([self.user_a_id, self.user_b_id])),
            )
            db.add_all([car, birthday, storage, recipe, weekly, dated, room])
            db.commit()
            ids = {
                "birthday": birthday.id, "storage": storage.id,
                "recipe": recipe.id, "weekly": weekly.id,
                "dated": dated.id, "room": room.id,
            }

        requests = [
            ("/car/settings", {"car_name": "Tampered car", "current_mileage": 13000, "last_oil_mileage": 12000}),
            ("/car/mileage", {"new_mileage": 13000}),
            ("/car/fuel", {"price_per_liter": 50, "amount": 10, "new_mileage": 13000}),
            ("/car/transfer_remainder", {}),
            ("/car/maintenance", {"action_type": "deposit", "title": "Tampered deposit", "amount": 10}),
            ("/bday/add", {"person_name": "New birthday", "birth_date": "1991-02-03"}),
            (f"/bday/edit/{ids['birthday']}", {"person_name": "Tampered birthday", "birth_date": "1990-01-01"}),
            (f"/bday/delete/{ids['birthday']}", {}),
            (f"/bday/update_gifts/{ids['birthday']}", {"gift_ideas": "Tampered gifts"}),
            ("/storage/add", {"title": "New box", "location": "Attic"}),
            (f"/storage/edit/{ids['storage']}", {"title": "Tampered box", "location": "Attic"}),
            (f"/storage/delete/{ids['storage']}", {}),
            ("/recipe/add", {"category": "Супы", "title": "New recipe", "ingredients": "Water"}),
            (f"/recipe/edit/{ids['recipe']}", {"category": "Супы", "title": "Tampered recipe", "ingredients": "Salt"}),
            (f"/recipe/delete/{ids['recipe']}", {}),
            ("/recipe/to_cart_selected", {"selected_items": ["Bread"]}),
            ("/mealplan/set", {"day_index": 1, "meal_type": "lunch", "custom_title": "New meal"}),
            ("/mealplan/move", {"source_day": 0, "source_meal": "breakfast", "target_day": 1, "target_meal": "lunch"}),
            ("/mealplan/clear", {"day_index": 0, "meal_type": "breakfast"}),
            (f"/mealplan/date/delete/{ids['dated']}", {}),
            ("/mealplan/date/set", {"plan_date": plan_date, "meal_type": "dinner", "custom_title": "New dated meal"}),
            ("/chat/room/create", {"chat_type": "direct", "target_user_id": self.user_b_id}),
            (f"/chat/room/delete/{ids['room']}", {}),
            ("/status/send", {"status_text": "Tampered status"}),
            ("/status/button/add", {"label": "New status button"}),
        ]
        for endpoint, data in requests:
            with self.subTest(endpoint=endpoint):
                response = self.client.post(endpoint, data=data, follow_redirects=False)
                self.assertEqual(response.status_code, 303)
                location = unquote(response.headers.get("location", ""))
                self.assertTrue(
                    "module_access_disabled" in location
                    or "Доступ к разделу ограничен" in location,
                    location,
                )

        with self.TestSessionLocal() as db:
            saved_car = db.query(models.CarProfile).filter_by(family_id=self.family_a_id).one()
            self.assertEqual(saved_car.car_name, "Original car")
            self.assertEqual(saved_car.current_mileage, 12000)
            self.assertEqual(saved_car.maintenance_fund, 100)
            saved_birthday = db.query(models.Birthday).filter_by(id=ids["birthday"]).one()
            self.assertEqual(saved_birthday.person_name, "Original birthday")
            self.assertEqual(saved_birthday.gift_ideas, "Original gifts")
            self.assertEqual(db.query(models.Birthday).count(), 1)
            saved_storage = db.query(models.StorageItem).filter_by(id=ids["storage"]).one()
            self.assertEqual(saved_storage.title, "Original box")
            self.assertEqual(db.query(models.StorageItem).count(), 1)
            saved_recipe = db.query(models.Recipe).filter_by(id=ids["recipe"]).one()
            self.assertEqual(saved_recipe.title, "Original recipe")
            self.assertEqual(db.query(models.Recipe).count(), 1)
            saved_weekly = db.query(models.WeeklyMealPlan).filter_by(id=ids["weekly"]).one()
            self.assertEqual(saved_weekly.custom_title, "Original meal")
            self.assertEqual(db.query(models.WeeklyMealPlan).count(), 1)
            saved_dated = db.query(models.DatedMealPlan).filter_by(id=ids["dated"]).one()
            self.assertEqual(saved_dated.custom_title, "Original dated meal")
            self.assertEqual(db.query(models.DatedMealPlan).count(), 1)
            self.assertEqual(db.query(models.ChatRoom).count(), 1)
            self.assertEqual(db.query(models.QuickStatusButton).count(), 0)
            self.assertEqual(db.query(models.FamilyStatusLog).count(), 0)
            self.assertEqual(db.query(models.CarLog).count(), 0)

    def test_shopping_purchase_is_idempotent_and_family_scoped(self):
        with self.TestSessionLocal() as db:
            own_item = models.ShoppingItem(
                family_id=self.family_a_id,
                name="Milk",
                is_base_basket=False,
                is_bought=False,
            )
            foreign_item = models.ShoppingItem(
                family_id=self.family_b_id,
                name="Foreign item",
                is_base_basket=False,
                is_bought=False,
            )
            db.add_all([own_item, foreign_item])
            db.commit()
            own_id, foreign_id = own_item.id, foreign_item.id

        # A family member cannot mark or delete another family's shopping item.
        foreign_toggle = self.client.post(
            f"/shopping/toggle/{foreign_id}",
            data={"actual_spent": "75"},
            follow_redirects=False,
        )
        foreign_delete = self.client.post(
            f"/shopping/delete/{foreign_id}",
            follow_redirects=False,
        )
        self.assertEqual(foreign_toggle.status_code, 303)
        self.assertEqual(foreign_delete.status_code, 303)

        # A retry must not replace the first recorded item price or book a
        # separate expense before the receipt is closed.
        first = self.client.post(
            f"/shopping/toggle/{own_id}",
            data={"actual_spent": "75"},
            follow_redirects=False,
        )
        retry = self.client.post(
            f"/shopping/toggle/{own_id}",
            data={"actual_spent": "125"},
            follow_redirects=False,
        )
        self.assertEqual(first.status_code, 303)
        self.assertEqual(retry.status_code, 303)

        with self.TestSessionLocal() as db:
            own_saved = db.query(models.ShoppingItem).filter_by(id=own_id).one()
            foreign_saved = db.query(models.ShoppingItem).filter_by(id=foreign_id).one()
            self.assertTrue(own_saved.is_bought)
            self.assertEqual(own_saved.actual_price, 75)
            self.assertFalse(foreign_saved.is_bought)
            self.assertEqual(foreign_saved.name, "Foreign item")
            expenses = db.query(models.Transaction).filter_by(
                family_id=self.family_a_id,
                type="expense",
                category="Продукты",
            ).all()
            self.assertEqual(len(expenses), 0)
            self.assertEqual(
                db.query(models.Transaction).filter_by(family_id=self.family_b_id).count(),
                0,
            )

    def test_shopping_module_blocks_direct_cart_store_and_fund_mutations(self):
        with self.TestSessionLocal() as db:
            actor = db.query(models.User).filter_by(id=self.user_a_id).one()
            actor.show_shopping = False
            actor.show_chat = False
            family = db.query(models.Family).filter_by(id=self.family_a_id).one()
            family.food_fund_budget = 500
            store = models.Store(family_id=self.family_a_id, name="Original store")
            bought = models.ShoppingItem(
                family_id=self.family_a_id, name="Bought item", is_bought=True,
                actual_price=25, batch_id="batch-1",
            )
            pending = models.ShoppingItem(
                family_id=self.family_a_id, name="Pending item", is_bought=False,
                max_price=100, batch_id="batch-1",
            )
            base = models.ShoppingItem(
                family_id=self.family_a_id, name="Base item", is_base_basket=True,
            )
            assistant = models.ChatRoom(
                family_id=self.family_a_id, title="Assistant",
                chat_type="assistant", owner_id=self.user_a_id,
            )
            db.add_all([store, bought, pending, base, assistant])
            db.flush()
            message = models.ChatMessage(
                room_id=assistant.id, family_id=self.family_a_id,
                sender_id=self.user_a_id, sender_name="User A",
                text="Shopping list", shopping_batch_id="batch-1",
            )
            db.add(message)
            db.commit()
            ids = {"store": store.id, "bought": bought.id, "pending": pending.id, "base": base.id, "message": message.id}

        requests = [
            ("/store/add", {"name": "New store"}),
            (f"/store/delete/{ids['store']}", {}),
            ("/shopping/add", {"name": "New item", "max_price": 10}),
            (f"/shopping/update/{ids['pending']}", {"name": "Tampered item", "max_price": 20}),
            (f"/shopping/toggle/{ids['pending']}", {"actual_spent": 10}),
            ("/shopping/delete_batch", {"selected_item_ids": str(ids["bought"])}),
            (f"/shopping/delete/{ids['pending']}", {}),
            ("/shopping/load_base", {}),
            ("/shopping/send_to", {}),
            ("/shopping/fund/topup", {"fund_type": "food", "amount": 50}),
            ("/shopping/fund/transfer_rem", {"fund_type": "food", "target_bank_id": 0}),
            ("/shopping/close_receipt", {"fund_type": "food", "receipt_total": 25, "selected_item_ids": str(ids["bought"])}),
            (f"/shopping/import_from_chat/{ids['message']}", {}),
            (f"/chat/forward_list/{ids['message']}", {"target_user_id": self.user_b_id}),
            ("/recipe/to_cart_selected", {"selected_items": ["Bread"]}),
        ]
        for endpoint, data in requests:
            with self.subTest(endpoint=endpoint):
                response = self.client.post(endpoint, data=data, follow_redirects=False)
                self.assertEqual(response.status_code, 303)
                location = unquote(response.headers.get("location", ""))
                self.assertTrue(
                    "module_access_disabled" in location
                    or "Доступ к разделу ограничен" in location,
                    location,
                )

        with self.TestSessionLocal() as db:
            self.assertEqual(db.query(models.Store).count(), 1)
            saved_store = db.query(models.Store).filter_by(id=ids["store"]).one()
            self.assertEqual(saved_store.name, "Original store")
            self.assertEqual(db.query(models.ShoppingItem).count(), 3)
            self.assertEqual(db.query(models.ProductCatalog).count(), 0)
            saved_pending = db.query(models.ShoppingItem).filter_by(id=ids["pending"]).one()
            self.assertEqual(saved_pending.name, "Pending item")
            self.assertFalse(saved_pending.is_bought)
            saved_bought = db.query(models.ShoppingItem).filter_by(id=ids["bought"]).one()
            self.assertTrue(saved_bought.is_bought)
            family = db.query(models.Family).filter_by(id=self.family_a_id).one()
            self.assertEqual(family.food_fund_budget, 500)
            self.assertEqual(family.food_fund_spent, 0)
            self.assertEqual(db.query(models.PurchaseReceipt).count(), 0)
            self.assertEqual(db.query(models.ChatMessage).count(), 1)

    def test_all_health_mutations_are_blocked_when_health_module_is_disabled(self):
        visit_at = (datetime.now() + timedelta(days=1)).strftime("%Y-%m-%dT%H:%M")
        next_dose_at = datetime.now() + timedelta(hours=8)
        with self.TestSessionLocal() as db:
            actor = db.query(models.User).filter(models.User.id == self.user_a_id).one()
            actor.show_health = False
            treatment = models.ActiveTreatmentCourse(
                family_id=self.family_a_id, created_by_user_id=self.user_a_id,
                patient_user_id=self.user_a_id, patient_name="User A",
                medicine_name="Original medicine", dosage="1 tablet",
                interval_hours=8, next_dose_at=next_dose_at, is_active=True,
            )
            medicine = models.MedicineCabinetItem(
                family_id=self.family_a_id, name="Original cabinet item",
                category="Прочее", expiry_date="2027-01", quantity_note="1 pack",
            )
            visit = models.DoctorAppointment(
                family_id=self.family_a_id, created_by_user_id=self.user_a_id,
                patient_user_id=self.user_a_id, patient_name="User A",
                specialty="Therapist", visit_at=visit_at,
                clinic_place="Original clinic", notes="Original notes",
            )
            db.add_all([treatment, medicine, visit])
            db.commit()
            treatment_id, medicine_id, visit_id = treatment.id, medicine.id, visit.id

        requests = [
            ("/health/treatment/add", {"patient_name": "User A", "medicine_name": "New medicine", "dosage": "1 tablet"}),
            (f"/health/treatment/dose/{treatment_id}", {"temp": "37.2"}),
            (f"/health/treatment/stop/{treatment_id}", {}),
            ("/health/med/add", {"name": "New cabinet item"}),
            (f"/health/med/to_shop/{medicine_id}", {}),
            (f"/health/med/edit/{medicine_id}", {"name": "Tampered medicine"}),
            (f"/health/med/delete/{medicine_id}", {}),
            ("/health/visit/add", {"patient_name": "User A", "specialty": "Cardiologist", "visit_at": visit_at}),
            (f"/health/visit/complete/{visit_id}", {"doctor_recommendations": "Tampered recommendations"}),
            (f"/health/visit/edit/{visit_id}", {"patient_name": "User A", "specialty": "Tampered specialty", "visit_at": visit_at}),
            (f"/health/visit/delete/{visit_id}", {}),
            ("/health/checkup/done", {"member_id": str(self.user_a_id), "checkup_code": "TEST-003"}),
        ]
        for endpoint, data in requests:
            with self.subTest(endpoint=endpoint):
                response = self.client.post(endpoint, data=data, follow_redirects=False)
                self.assertEqual(response.status_code, 303)
                self.assertIn("err=", response.headers.get("location", ""))

        with self.TestSessionLocal() as db:
            self.assertEqual(db.query(models.ActiveTreatmentCourse).count(), 1)
            saved_treatment = db.query(models.ActiveTreatmentCourse).filter_by(id=treatment_id).one()
            self.assertTrue(saved_treatment.is_active)
            self.assertEqual(saved_treatment.next_dose_at, next_dose_at)
            self.assertEqual(saved_treatment.last_temp, "")
            self.assertEqual(db.query(models.MedicineCabinetItem).count(), 1)
            saved_medicine = db.query(models.MedicineCabinetItem).filter_by(id=medicine_id).one()
            self.assertEqual(saved_medicine.name, "Original cabinet item")
            self.assertEqual(db.query(models.DoctorAppointment).count(), 1)
            saved_visit = db.query(models.DoctorAppointment).filter_by(id=visit_id).one()
            self.assertEqual(saved_visit.specialty, "Therapist")
            self.assertEqual(saved_visit.notes, "Original notes")
            self.assertFalse(saved_visit.is_completed)
            self.assertEqual(db.query(models.CheckupHistory).count(), 0)
            self.assertEqual(db.query(models.ShoppingItem).count(), 0)

    def test_cross_origin_state_changes_are_rejected_but_same_origin_posts_work(self):
        rejected = self.client.post(
            "/profile/update",
            headers={"origin": "https://attacker.example"},
            data={"display_name": "Attacker changed this"},
            follow_redirects=False,
        )
        self.assertEqual(rejected.status_code, 403)
        self.assertEqual(rejected.json().get("error"), "cross_origin_request_rejected")
        scheme_mismatch = self.client.post(
            "/profile/update",
            headers={"origin": "https://testserver"},
            data={"display_name": "Wrong scheme"},
            follow_redirects=False,
        )
        self.assertEqual(scheme_mismatch.status_code, 403)
        with self.TestSessionLocal() as db:
            actor = db.query(models.User).filter(models.User.id == self.user_a_id).one()
            self.assertEqual(actor.display_name, "User A")

        accepted = self.client.post(
            "/profile/update",
            headers={"origin": "http://testserver"},
            data={"display_name": "Same Origin Update"},
            follow_redirects=False,
        )
        self.assertEqual(accepted.status_code, 303)
        with self.TestSessionLocal() as db:
            actor = db.query(models.User).filter(models.User.id == self.user_a_id).one()
            self.assertEqual(actor.display_name, "Same Origin Update")

    def test_chat_open_archives_old_completed_tasks_with_family_scope(self):
        old_time = datetime.now() - timedelta(days=2)
        with self.TestSessionLocal() as db:
            own_task = models.TaskItem(
                family_id=self.family_a_id, owner_id=self.user_a_id,
                title="Old completed", is_done=True, is_archived=False,
                completed_at=old_time,
            )
            foreign_task = models.TaskItem(
                family_id=self.family_b_id, owner_id=self.user_foreign_id,
                title="Foreign old completed", is_done=True, is_archived=False,
                completed_at=old_time,
            )
            db.add_all([own_task, foreign_task])
            db.commit()
            own_id, foreign_id = own_task.id, foreign_task.id

            main_module.ensure_default_chat_rooms(self.family_a_id, self.user_a_id, db)

            self.assertTrue(db.query(models.TaskItem).filter_by(id=own_id).one().is_archived)
            self.assertFalse(db.query(models.TaskItem).filter_by(id=foreign_id).one().is_archived)

    def test_opening_one_account_only_cleans_its_own_assistant_history(self):
        old_time = datetime.now() - timedelta(hours=3)
        with self.TestSessionLocal() as db:
            rooms = [
                models.ChatRoom(family_id=self.family_a_id, owner_id=self.user_a_id, title="A assistant", chat_type="assistant"),
                models.ChatRoom(family_id=self.family_a_id, owner_id=self.user_b_id, title="B assistant", chat_type="assistant"),
                models.ChatRoom(family_id=self.family_b_id, owner_id=self.user_foreign_id, title="Foreign assistant", chat_type="assistant"),
            ]
            db.add_all(rooms)
            db.flush()
            messages = [
                models.ChatMessage(
                    room_id=room.id, family_id=room.family_id, sender_id=owner_id,
                    sender_name="Assistant", text=f"Old private history {index}",
                    created_at=old_time,
                )
                for index, (room, owner_id) in enumerate(zip(
                    rooms, [self.user_a_id, self.user_b_id, self.user_foreign_id]
                ))
            ]
            db.add_all(messages)
            db.commit()
            message_ids = [message.id for message in messages]

            main_module.ensure_default_chat_rooms(self.family_a_id, self.user_a_id, db)

            saved = [db.query(models.ChatMessage).filter_by(id=message_id).one() for message_id in message_ids]
            self.assertIsNotNone(saved[0].deleted_at)
            self.assertIsNone(saved[1].deleted_at)
            self.assertIsNone(saved[2].deleted_at)

    def test_checkup_is_blocked_when_health_module_is_disabled(self):
        with self.TestSessionLocal() as db:
            actor = db.query(models.User).filter(models.User.id == self.user_a_id).one()
            actor.show_health = False
            db.commit()

        response = self.client.post(
            "/health/checkup/done",
            data={"member_id": self.user_b_id, "checkup_code": "TEST-003"},
            follow_redirects=False,
        )
        self.assertEqual(response.status_code, 303)
        self.assertIn("err=", response.headers.get("location", ""))
        with self.TestSessionLocal() as db:
            self.assertEqual(db.query(models.CheckupHistory).count(), 0)

    def test_user_cannot_pay_mandatory_payment_from_another_family(self):
        with self.TestSessionLocal() as db:
            payment = models.MandatoryPayment(
                family_id=self.family_b_id,
                owner_id=self.user_foreign_id,
                title="Foreign family bill",
                default_amount=125.0,
                remember_amount=True,
                is_paid_this_month=False,
                is_shared=True,
            )
            db.add(payment)
            db.commit()
            payment_id = payment.id

        response = self.client.post(
            f"/mandatory/pay/{payment_id}",
            data={"actual_amount": "125"},
            follow_redirects=False,
        )
        self.assertEqual(response.status_code, 303)
        with self.TestSessionLocal() as db:
            payment = db.query(models.MandatoryPayment).filter(
                models.MandatoryPayment.id == payment_id
            ).one()
            self.assertFalse(payment.is_paid_this_month)
            self.assertEqual(payment.default_amount, 125.0)
            self.assertEqual(db.query(models.Transaction).count(), 0)



    def test_car_settings_save_vehicle_illustration_type_and_color(self):
        with self.TestSessionLocal() as db:
            car = models.CarProfile(
                family_id=self.family_a_id, car_name="Семейный автомобиль",
                current_mileage=42000, last_oil_mileage=40000,
            )
            db.add(car)
            db.commit()
            car_id = car.id

        response = self.client.post("/car/settings", data={
            "car_id": str(car_id), "car_name": "Семейный кроссовер",
            "car_type": "suv", "car_color": "#2563eb",
            "current_mileage": "42000", "last_oil_mileage": "40000",
            "oil_interval": "7500", "work_days": "15",
            "work_dist_roundtrip": "75", "weekend_days": "15",
            "weekend_dist_per_day": "20", "avg_consumption": "10",
            "planned_fuel_price": "70", "buffer_percent": "10",
        }, follow_redirects=False)
        self.assertEqual(response.status_code, 303)
        with self.TestSessionLocal() as db:
            saved = db.query(models.CarProfile).filter_by(
                id=car_id, family_id=self.family_a_id
            ).one()
            self.assertEqual(saved.car_name, "Семейный кроссовер")
            self.assertEqual(saved.car_type, "suv")
            self.assertEqual(saved.car_color, "#2563eb")

    def test_car_settings_reject_unknown_vehicle_illustration_values(self):
        with self.TestSessionLocal() as db:
            car = models.CarProfile(
                family_id=self.family_a_id, car_name="Не менять",
                current_mileage=42000, last_oil_mileage=40000,
            )
            db.add(car)
            db.commit()
            car_id = car.id

        response = self.client.post("/car/settings", data={
            "car_id": str(car_id), "car_name": "Подмена",
            "car_type": "script", "car_color": "url(javascript:alert(1))",
            "current_mileage": "42000", "last_oil_mileage": "40000",
            "oil_interval": "7500", "work_days": "15",
            "work_dist_roundtrip": "75", "weekend_days": "15",
            "weekend_dist_per_day": "20", "avg_consumption": "10",
            "planned_fuel_price": "70", "buffer_percent": "10",
        }, follow_redirects=False)
        self.assertEqual(response.status_code, 303)
        with self.TestSessionLocal() as db:
            saved = db.query(models.CarProfile).filter_by(id=car_id).one()
            self.assertEqual(saved.car_name, "Не менять")
            self.assertEqual(saved.car_type, "sedan")
            self.assertEqual(saved.car_color, "#64748b")

    def test_car_settings_reject_non_finite_fuel_price(self):
        with self.TestSessionLocal() as db:
            db.add(models.CarProfile(
                family_id=self.family_a_id, car_name="Existing car",
                current_mileage=50000, planned_fuel_price=70.0,
                fuel_budget_month=12000.0,
            ))
            db.commit()

        response = self.client.post(
            "/car/settings",
            data={
                "car_name": "Changed car", "current_mileage": "51000",
                "last_oil_mileage": "48000", "oil_interval": "7500",
                "work_days": "15", "work_dist_roundtrip": "75",
                "weekend_days": "15", "weekend_dist_per_day": "20",
                "avg_consumption": "10", "planned_fuel_price": "nan",
                "buffer_percent": "10",
            },
            follow_redirects=False,
        )
        self.assertEqual(response.status_code, 303)
        with self.TestSessionLocal() as db:
            car = db.query(models.CarProfile).filter_by(family_id=self.family_a_id).one()
            self.assertEqual(car.car_name, "Existing car")
            self.assertEqual(car.current_mileage, 50000)
            self.assertEqual(car.planned_fuel_price, 70.0)
            self.assertEqual(car.fuel_budget_month, 12000.0)

    def test_car_settings_reject_last_oil_mileage_above_current_mileage(self):
        with self.TestSessionLocal() as db:
            car = models.CarProfile(
                family_id=self.family_a_id, car_name="Existing car",
                current_mileage=50000, last_oil_mileage=48000,
                planned_fuel_price=70.0, fuel_budget_month=12000.0,
            )
            db.add(car)
            db.commit()

        response = self.client.post("/car/settings", data={
            "car_name": "Invalid mileage", "current_mileage": "51000",
            "last_oil_mileage": "52000", "oil_interval": "7500",
            "work_days": "15", "work_dist_roundtrip": "75",
            "weekend_days": "15", "weekend_dist_per_day": "20",
            "avg_consumption": "10", "planned_fuel_price": "70",
            "buffer_percent": "10",
        }, follow_redirects=False)
        self.assertEqual(response.status_code, 303)
        with self.TestSessionLocal() as db:
            saved = db.query(models.CarProfile).filter_by(family_id=self.family_a_id).one()
            self.assertEqual(saved.current_mileage, 50000)
            self.assertEqual(saved.last_oil_mileage, 48000)


    def test_car_settings_cannot_roll_back_existing_odometer(self):
        with self.TestSessionLocal() as db:
            db.add(models.CarProfile(
                family_id=self.family_a_id, car_name="Existing car",
                current_mileage=50000, last_oil_mileage=48000,
                planned_fuel_price=70.0, fuel_budget_month=12000.0,
            ))
            db.commit()

        response = self.client.post("/car/settings", data={
            "car_name": "Changed car", "current_mileage": "49999",
            "last_oil_mileage": "48000", "oil_interval": "7500",
            "work_days": "15", "work_dist_roundtrip": "75",
            "weekend_days": "15", "weekend_dist_per_day": "20",
            "avg_consumption": "10", "planned_fuel_price": "70",
            "buffer_percent": "10",
        }, follow_redirects=False)
        self.assertEqual(response.status_code, 303)
        self.assertIn("mileage_error=lower_than_current", response.headers.get("location", ""))
        with self.TestSessionLocal() as db:
            saved = db.query(models.CarProfile).filter_by(family_id=self.family_a_id).one()
            self.assertEqual(saved.car_name, "Existing car")
            self.assertEqual(saved.current_mileage, 50000)
            self.assertEqual(saved.last_oil_mileage, 48000)
            self.assertEqual(saved.planned_fuel_price, 70.0)
            self.assertEqual(saved.fuel_budget_month, 12000.0)
            self.assertEqual(db.query(models.CarLog).filter_by(family_id=self.family_a_id).count(), 0)


    def test_car_reserve_deposit_is_shared_budget_expense_and_idempotent(self):
        with self.TestSessionLocal() as db:
            family = db.query(models.Family).filter_by(id=self.family_a_id).one()
            family.current_period = "10.12.2026 – 09.01.2027"
            db.add(models.Transaction(
                family_id=self.family_a_id, user_id=self.user_a_id,
                author_name="User A", type="income", category="Salary",
                amount=5000, is_personal=False,
                period_label=family.current_period, is_archived=False,
            ))
            car = models.CarProfile(
                family_id=self.family_a_id, car_name="Reserve test car",
                current_mileage=10000, maintenance_fund=250,
            )
            db.add(car)
            db.commit()
            car_id = car.id

        payload = {
            "action_type": "deposit", "title": "Monthly car reserve",
            "amount": "1200", "new_mileage": "10000", "car_id": str(car_id),
            "operation_key": "car-reserve-shared-budget-once",
        }
        first = self.client.post("/car/maintenance", data=payload, follow_redirects=False)
        retry = self.client.post("/car/maintenance", data=payload, follow_redirects=False)
        self.assertEqual(first.status_code, 303)
        self.assertEqual(retry.status_code, 303)

        with self.TestSessionLocal() as db:
            car = db.query(models.CarProfile).filter_by(id=car_id).one()
            self.assertEqual(car.maintenance_fund, 1450)
            auto_expenses = db.query(models.Transaction).filter_by(
                family_id=self.family_a_id, type="expense", category="Авто",
                is_personal=False,
            ).all()
            self.assertEqual(len(auto_expenses), 1)
            self.assertEqual(auto_expenses[0].amount, 1200)
            self.assertEqual(auto_expenses[0].period_label, "10.12.2026 – 09.01.2027")
            deposits = db.query(models.CarLog).filter_by(
                family_id=self.family_a_id, car_id=car_id, log_type="deposit",
            ).all()
            self.assertEqual(len(deposits), 1)
            self.assertEqual(deposits[0].amount, 1200)
            # Later spending is booked only against the vehicle reserve.
            self.assertEqual(db.query(models.Transaction).filter_by(
                family_id=self.family_a_id, type="expense", category="Авто",
            ).count(), 1)

    def test_car_reserve_deposit_cannot_exceed_shared_free_budget(self):
        with self.TestSessionLocal() as db:
            family = db.query(models.Family).filter_by(id=self.family_a_id).one()
            family.current_period = "10.12.2026 – 09.01.2027"
            db.add(models.Transaction(
                family_id=self.family_a_id, user_id=self.user_a_id,
                author_name="User A", type="income", category="Salary",
                amount=100, is_personal=False,
                period_label=family.current_period, is_archived=False,
            ))
            db.add(models.CarProfile(
                family_id=self.family_a_id, current_mileage=10000,
                maintenance_fund=50,
            ))
            db.commit()

        response = self.client.post("/car/maintenance", data={
            "action_type": "deposit", "title": "ТО", "amount": "150",
            "new_mileage": "10000", "operation_key": "car-deposit-overdraft",
        }, follow_redirects=False)
        self.assertEqual(response.status_code, 303)
        self.assertIn("fund_error=insufficient_budget", response.headers.get("location", ""))
        with self.TestSessionLocal() as db:
            car = db.query(models.CarProfile).filter_by(family_id=self.family_a_id).one()
            self.assertEqual(car.maintenance_fund, 50)
            self.assertEqual(db.query(models.Transaction).filter_by(
                family_id=self.family_a_id, category="Авто",
            ).count(), 0)
            self.assertEqual(db.query(models.CarLog).filter_by(
                family_id=self.family_a_id, log_type="deposit",
            ).count(), 0)
            self.assertEqual(db.query(models.BudgetOperation).filter_by(
                family_id=self.family_a_id, operation_key="car-deposit-overdraft-deposit",
            ).count(), 0)


    def test_car_mileage_cannot_move_backwards_or_create_a_log(self):
        with self.TestSessionLocal() as db:
            car = models.CarProfile(
                family_id=self.family_a_id, current_mileage=50000,
                last_mileage_check=datetime(2026, 12, 1),
            )
            db.add(car)
            db.commit()

        response = self.client.post(
            "/car/mileage", data={"new_mileage": "49999"},
            follow_redirects=False,
        )
        self.assertEqual(response.status_code, 303)
        self.assertIn("mileage_error=lower_than_current", response.headers.get("location", ""))
        error_page = self.client.get(response.headers["location"])
        self.assertIn("Новый пробег не может быть меньше", error_page.text)
        with self.TestSessionLocal() as db:
            saved = db.query(models.CarProfile).filter_by(family_id=self.family_a_id).one()
            self.assertEqual(saved.current_mileage, 50000)
            self.assertEqual(saved.last_mileage_check, datetime(2026, 12, 1))
            self.assertEqual(db.query(models.CarLog).filter_by(log_type="mileage").count(), 0)


    def test_car_maintenance_rejects_unknown_action_without_writing(self):
        with self.TestSessionLocal() as db:
            db.add(models.CarProfile(
                family_id=self.family_a_id, current_mileage=10000,
                maintenance_fund=500.0,
            ))
            db.commit()

        response = self.client.post(
            "/car/maintenance",
            data={"action_type": "unexpected", "title": "Bad action",
                  "amount": "100", "new_mileage": "11000"},
            follow_redirects=False,
        )
        self.assertEqual(response.status_code, 303)
        with self.TestSessionLocal() as db:
            car = db.query(models.CarProfile).filter_by(family_id=self.family_a_id).one()
            self.assertEqual(car.current_mileage, 10000)
            self.assertEqual(car.maintenance_fund, 500.0)
            self.assertEqual(db.query(models.CarLog).count(), 0)
            self.assertEqual(db.query(models.Transaction).count(), 0)

    def test_car_fuel_rejects_negative_amount(self):
        with self.TestSessionLocal() as db:
            db.add(models.CarProfile(
                family_id=self.family_a_id, current_mileage=10000,
                fuel_spent_month=200.0, maintenance_fund=500.0,
            ))
            db.commit()

        response = self.client.post(
            "/car/fuel",
            data={"price_per_liter": "60", "amount": "-100", "new_mileage": "11000"},
            follow_redirects=False,
        )
        self.assertEqual(response.status_code, 303)
        with self.TestSessionLocal() as db:
            car = db.query(models.CarProfile).filter_by(family_id=self.family_a_id).one()
            self.assertEqual(car.fuel_spent_month, 200.0)
            self.assertEqual(car.current_mileage, 10000)
            self.assertEqual(db.query(models.CarLog).count(), 0)

    def test_separate_maintenance_spending_requests_cannot_use_same_reserve(self):
        with self.TestSessionLocal() as db:
            db.add(models.CarProfile(
                family_id=self.family_a_id, current_mileage=10000,
                maintenance_fund=500.0,
            ))
            db.commit()

        first = self.client.post(
            "/car/maintenance",
            data={
                "action_type": "parts", "title": "First repair",
                "amount": "400", "new_mileage": "10000",
                "operation_key": "maintenance-first-member",
            },
            follow_redirects=False,
        )
        second = self.client.post(
            "/car/maintenance",
            data={
                "action_type": "parts", "title": "Second repair",
                "amount": "400", "new_mileage": "10000",
                "operation_key": "maintenance-second-member",
            },
            follow_redirects=False,
        )
        self.assertEqual(first.status_code, 303)
        self.assertEqual(second.status_code, 303)
        with self.TestSessionLocal() as db:
            car = db.query(models.CarProfile).filter_by(family_id=self.family_a_id).one()
            logs = db.query(models.CarLog).filter_by(
                family_id=self.family_a_id, log_type="parts"
            ).all()
            self.assertEqual(car.maintenance_fund, 100)
            self.assertEqual(len(logs), 1)
            self.assertEqual(logs[0].amount, 400)

    def test_car_fuel_remainder_transfer_claims_month_balance_once(self):
        with self.TestSessionLocal() as db:
            db.add(models.CarProfile(
                family_id=self.family_a_id, current_mileage=10000,
                fuel_budget_month=1000, fuel_spent_month=600,
                maintenance_fund=200,
            ))
            db.commit()

        first = self.client.post("/car/transfer_remainder", follow_redirects=False)
        second = self.client.post("/car/transfer_remainder", follow_redirects=False)
        self.assertEqual(first.status_code, 303)
        self.assertEqual(second.status_code, 303)
        with self.TestSessionLocal() as db:
            car = db.query(models.CarProfile).filter_by(family_id=self.family_a_id).one()
            logs = db.query(models.CarLog).filter_by(
                family_id=self.family_a_id, log_type="transfer"
            ).all()
            self.assertEqual(car.maintenance_fund, 600)
            self.assertEqual(car.fuel_spent_month, 1000)
            self.assertEqual(len(logs), 1)
            self.assertEqual(logs[0].amount, 400)

    def test_car_maintenance_rejects_spending_above_reserve(self):
        with self.TestSessionLocal() as db:
            db.add(models.CarProfile(
                family_id=self.family_a_id, current_mileage=10000,
                maintenance_fund=500.0,
            ))
            db.commit()

        for action_type in ("parts", "oil_change"):
            response = self.client.post(
                "/car/maintenance",
                data={
                    "action_type": action_type, "title": "Over reserve",
                    "amount": "600", "new_mileage": "11000",
                    "operation_key": f"car-overdraw-{action_type}",
                },
                follow_redirects=False,
            )
            self.assertEqual(response.status_code, 303)

        with self.TestSessionLocal() as db:
            car = db.query(models.CarProfile).filter_by(family_id=self.family_a_id).one()
            self.assertEqual(car.maintenance_fund, 500.0)
            self.assertEqual(car.current_mileage, 10000)
            self.assertEqual(db.query(models.CarLog).count(), 0)

    def test_car_service_plan_is_saved_and_scoped_to_selected_family_vehicle(self):
        with self.TestSessionLocal() as db:
            first = models.CarProfile(family_id=self.family_a_id, car_name="First", current_mileage=12000)
            second = models.CarProfile(family_id=self.family_a_id, car_name="Second", current_mileage=34000)
            db.add_all([first, second])
            db.commit()
            first_id, second_id = first.id, second.id

        response = self.client.post(
            "/car/service-plan",
            data={
                "car_id": str(second_id),
                "next_service_title": "  Замена   фильтров  ",
                "next_service_mileage": "36000",
                "next_service_date": "2027-03-15",
                "next_service_items": "Масло 5 л, масляный фильтр",
            },
            follow_redirects=False,
        )
        self.assertEqual(response.status_code, 303)
        self.assertIn(f"car_id={second_id}", response.headers.get("location", ""))
        with self.TestSessionLocal() as db:
            first = db.query(models.CarProfile).filter_by(id=first_id).one()
            second = db.query(models.CarProfile).filter_by(id=second_id).one()
            self.assertEqual(first.next_service_title, "")
            self.assertIsNone(first.next_service_mileage)
            self.assertEqual(second.next_service_title, "Замена фильтров")
            self.assertEqual(second.next_service_mileage, 36000)
            self.assertEqual(second.next_service_date, "2027-03-15")
            self.assertEqual(second.next_service_items, "Масло 5 л, масляный фильтр")

        page = self.client.get(f"/?tab=auto&car_id={second_id}")
        self.assertEqual(page.status_code, 200)
        self.assertIn("Замена фильтров", page.text)
        self.assertIn("2027-03-15", page.text)
        self.assertIn("Масло 5 л, масляный фильтр", page.text)

    def test_import_service_plan_supplies_adds_only_missing_items_for_selected_vehicle(self):
        with self.TestSessionLocal() as db:
            car = models.CarProfile(
                family_id=self.family_a_id, car_name="Plan import car",
                next_service_items="Масло 5 л, масляный фильтр; Воздушный фильтр\\nСалонный фильтр",
            )
            other = models.CarProfile(
                family_id=self.family_a_id, car_name="Other plan import car",
                next_service_items="Чужой плановый фильтр",
            )
            db.add_all([car, other])
            db.commit()
            car_id, other_id = car.id, other.id
            db.add(models.CarSupplyItem(
                family_id=self.family_a_id, car_id=car_id, name="Масло 5 л",
            ))
            db.commit()

        first = self.client.post(
            "/car/supplies/import-plan", data={"car_id": str(car_id)},
            follow_redirects=False,
        )
        self.assertEqual(first.status_code, 303)
        self.assertIn("supply_imported=3", first.headers.get("location", ""))
        second = self.client.post(
            "/car/supplies/import-plan", data={"car_id": str(car_id)},
            follow_redirects=False,
        )
        self.assertEqual(second.status_code, 303)
        self.assertIn("supply_imported=0", second.headers.get("location", ""))
        with self.TestSessionLocal() as db:
            items = db.query(models.CarSupplyItem).filter_by(
                family_id=self.family_a_id, car_id=car_id,
                is_archived=False,
            ).all()
            other_items = db.query(models.CarSupplyItem).filter_by(
                family_id=self.family_a_id, car_id=other_id,
            ).all()
            names = {item.name for item in items}
            self.assertEqual(names, {
                "Масло 5 л", "масляный фильтр",
                "Воздушный фильтр", "Салонный фильтр",
            })
            self.assertEqual(len(items), 4)
            self.assertEqual(len(other_items), 0)
            self.assertTrue(all(not item.is_bought for item in items))

    def test_car_documents_are_vehicle_scoped_and_renewal_is_recorded(self):
        today = realtime.now_msk().date()
        expiry = (today + timedelta(days=10)).isoformat()
        renewed_expiry = (today + timedelta(days=365)).isoformat()
        with self.TestSessionLocal() as db:
            car = models.CarProfile(family_id=self.family_a_id, car_name="Document car", current_mileage=34000)
            other = models.CarProfile(family_id=self.family_a_id, car_name="Other document car")
            foreign = models.CarProfile(family_id=self.family_b_id, car_name="Foreign document car")
            db.add_all([car, other, foreign])
            db.commit()
            car_id, other_id, foreign_id = car.id, other.id, foreign.id
            document = models.CarDocument(
                family_id=self.family_a_id, car_id=car_id, title="ОСАГО",
                expires_on=expiry, remind_days=30,
            )
            other_doc = models.CarDocument(
                family_id=self.family_a_id, car_id=other_id, title="Чужое КАСКО",
                expires_on=expiry, remind_days=30,
            )
            foreign_doc = models.CarDocument(
                family_id=self.family_b_id, car_id=foreign_id, title="Чужой техосмотр",
                expires_on=expiry, remind_days=30,
            )
            db.add_all([document, other_doc, foreign_doc])
            db.commit()
            document_id, other_doc_id, foreign_doc_id = document.id, other_doc.id, foreign_doc.id

        page = self.client.get(f"/?tab=auto&car_id={car_id}")
        self.assertEqual(page.status_code, 200)
        self.assertIn("ОСАГО", page.text)
        self.assertNotIn("Чужое КАСКО", page.text)
        self.assertNotIn("Чужой техосмотр", page.text)
        self.assertIn("Через 10 дн.", page.text)

        renewed = self.client.post(
            f"/car/documents/{document_id}/renew",
            data={"car_id": str(car_id), "expires_on": renewed_expiry},
            follow_redirects=False,
        )
        self.assertEqual(renewed.status_code, 303)
        foreign_attempt = self.client.post(
            f"/car/documents/{foreign_doc_id}/renew",
            data={"car_id": str(car_id), "expires_on": renewed_expiry},
            follow_redirects=False,
        )
        self.assertEqual(foreign_attempt.status_code, 303)
        with self.TestSessionLocal() as db:
            saved = db.query(models.CarDocument).filter_by(id=document_id).one()
            other_saved = db.query(models.CarDocument).filter_by(id=other_doc_id).one()
            foreign_saved = db.query(models.CarDocument).filter_by(id=foreign_doc_id).one()
            logs = db.query(models.CarLog).filter_by(
                family_id=self.family_a_id, car_id=car_id, log_type="document_renewal",
            ).all()
            self.assertEqual(saved.expires_on, renewed_expiry)
            self.assertEqual(other_saved.expires_on, expiry)
            self.assertEqual(foreign_saved.expires_on, expiry)
            self.assertEqual(len(logs), 1)
            self.assertIn(expiry, logs[0].title)

    def test_car_document_add_rejects_invalid_date_and_reminder_interval(self):
        with self.TestSessionLocal() as db:
            car = models.CarProfile(family_id=self.family_a_id, car_name="Document validation car")
            db.add(car)
            db.commit()
            car_id = car.id

        bad_date = self.client.post("/car/documents/add", data={
            "car_id": str(car_id), "title": "ОСАГО", "expires_on": "2026-99-99", "remind_days": "30",
        }, follow_redirects=False)
        bad_interval = self.client.post("/car/documents/add", data={
            "car_id": str(car_id), "title": "ОСАГО", "expires_on": "2027-12-31", "remind_days": "999",
        }, follow_redirects=False)
        self.assertIn("document_error=invalid_document", bad_date.headers.get("location", ""))
        self.assertIn("document_error=invalid_document", bad_interval.headers.get("location", ""))
        with self.TestSessionLocal() as db:
            self.assertEqual(db.query(models.CarDocument).filter_by(car_id=car_id).count(), 0)

    def test_seasonal_maintenance_reminders_are_vehicle_scoped_and_repeat_after_completion(self):
        with self.TestSessionLocal() as db:
            car = models.CarProfile(
                family_id=self.family_a_id, car_name="Seasonal car",
                current_mileage=54000, maintenance_fund=1800,
            )
            other = models.CarProfile(family_id=self.family_a_id, car_name="Other seasonal car")
            foreign = models.CarProfile(family_id=self.family_b_id, car_name="Foreign seasonal car")
            db.add_all([car, other, foreign])
            db.commit()
            car_id, other_id, foreign_id = car.id, other.id, foreign.id
            task = models.CarSeasonalTask(
                family_id=self.family_a_id, car_id=car_id, title="Проверить аккумулятор",
                category="Аккумулятор", due_date="2026-12-01", repeat_months=12,
            )
            other_task = models.CarSeasonalTask(
                family_id=self.family_a_id, car_id=other_id, title="Чужие шины",
                category="Шины", due_date="2026-12-20", repeat_months=6,
            )
            foreign_task = models.CarSeasonalTask(
                family_id=self.family_b_id, car_id=foreign_id, title="Чужой техосмотр",
                category="Техосмотр", due_date="2026-12-20", repeat_months=12,
            )
            db.add_all([task, other_task, foreign_task])
            db.commit()
            task_id, other_task_id, foreign_task_id = task.id, other_task.id, foreign_task.id

        page = self.client.get(f"/?tab=auto&car_id={car_id}")
        self.assertEqual(page.status_code, 200)
        self.assertIn("Проверить аккумулятор", page.text)
        self.assertIn("Срок наступил или просрочен", page.text)
        self.assertNotIn("Чужие шины", page.text)
        self.assertNotIn("Чужой техосмотр", page.text)

        response = self.client.post(
            f"/car/seasonal/{task_id}/complete",
            data={"car_id": str(car_id), "cost": "450", "operation_key": "seasonal-complete-once"},
            follow_redirects=False,
        )
        self.assertEqual(response.status_code, 303)
        repeated = self.client.post(
            f"/car/seasonal/{task_id}/complete",
            data={"car_id": str(car_id), "cost": "450", "operation_key": "seasonal-complete-once"},
            follow_redirects=False,
        )
        self.assertEqual(repeated.status_code, 303)
        foreign_attempt = self.client.post(
            f"/car/seasonal/{foreign_task_id}/complete",
            data={"car_id": str(car_id), "cost": "0", "operation_key": "seasonal-foreign-attempt"},
            follow_redirects=False,
        )
        self.assertEqual(foreign_attempt.status_code, 303)

        with self.TestSessionLocal() as db:
            car = db.query(models.CarProfile).filter_by(id=car_id).one()
            task = db.query(models.CarSeasonalTask).filter_by(id=task_id).one()
            other_task = db.query(models.CarSeasonalTask).filter_by(id=other_task_id).one()
            foreign_task = db.query(models.CarSeasonalTask).filter_by(id=foreign_task_id).one()
            logs = db.query(models.CarLog).filter_by(
                family_id=self.family_a_id, car_id=car_id, log_type="service_complete",
            ).all()
            self.assertEqual(car.maintenance_fund, 1350)
            self.assertEqual(task.completed_count, 1)
            self.assertIsNotNone(task.last_completed_at)
            expected_due = main_module._add_months_to_date(realtime.now_msk().date(), 12).isoformat()
            self.assertEqual(task.due_date, expected_due)
            self.assertTrue(task.is_active)
            self.assertEqual(len(logs), 1)
            self.assertEqual(logs[0].amount, 450)
            self.assertEqual(logs[0].mileage_at, 54000)
            self.assertEqual(other_task.completed_count, 0)
            self.assertEqual(foreign_task.completed_count, 0)

    def test_seasonal_templates_add_expected_tasks_and_are_idempotent_per_vehicle(self):
        with self.TestSessionLocal() as db:
            car = models.CarProfile(family_id=self.family_a_id, car_name="Template car")
            other = models.CarProfile(family_id=self.family_a_id, car_name="Other template car")
            foreign = models.CarProfile(family_id=self.family_b_id, car_name="Foreign template car")
            db.add_all([car, other, foreign])
            db.commit()
            car_id, other_id, foreign_id = car.id, other.id, foreign.id
            existing = models.CarSeasonalTask(
                family_id=self.family_a_id, car_id=car_id,
                title="Проверить аккумулятор перед зимой", category="Аккумулятор",
                due_date="2027-10-01", repeat_months=12,
            )
            db.add(existing)
            db.commit()

        winter = self.client.post("/car/seasonal/apply-template", data={
            "car_id": str(car_id), "template_key": "winter",
        }, follow_redirects=False)
        self.assertEqual(winter.status_code, 303)
        self.assertIn("seasonal_added=2", winter.headers["location"])
        self.assertIn("seasonal_skipped=1", winter.headers["location"])

        repeated = self.client.post("/car/seasonal/apply-template", data={
            "car_id": str(car_id), "template_key": "winter",
        }, follow_redirects=False)
        self.assertEqual(repeated.status_code, 303)
        self.assertIn("seasonal_added=0", repeated.headers["location"])
        self.assertIn("seasonal_skipped=3", repeated.headers["location"])

        summer = self.client.post("/car/seasonal/apply-template", data={
            "car_id": str(car_id), "template_key": "summer",
        }, follow_redirects=False)
        self.assertEqual(summer.status_code, 303)
        self.assertIn("seasonal_added=3", summer.headers["location"])

        foreign_attempt = self.client.post("/car/seasonal/apply-template", data={
            "car_id": str(foreign_id), "template_key": "winter",
        }, follow_redirects=False)
        self.assertEqual(foreign_attempt.status_code, 303)
        invalid_template = self.client.post("/car/seasonal/apply-template", data={
            "car_id": str(car_id), "template_key": "unknown",
        }, follow_redirects=False)
        self.assertIn("seasonal_error=invalid_template", invalid_template.headers["location"])

        with self.TestSessionLocal() as db:
            car_tasks = db.query(models.CarSeasonalTask).filter_by(
                family_id=self.family_a_id, car_id=car_id, is_active=True,
            ).all()
            other_tasks = db.query(models.CarSeasonalTask).filter_by(
                family_id=self.family_a_id, car_id=other_id,
            ).all()
            foreign_tasks = db.query(models.CarSeasonalTask).filter_by(
                family_id=self.family_b_id, car_id=foreign_id,
            ).all()
            self.assertEqual(len(car_tasks), 6)
            winter_tasks = [task for task in car_tasks if "зим" in task.title.casefold() or "омывающую" in task.title.casefold()]
            summer_tasks = [task for task in car_tasks if task.title in {
                "Переобуть автомобиль на летние шины", "Проверить кондиционер",
                "Проверить охлаждающую жидкость",
            }]
            self.assertEqual(len(winter_tasks), 3)
            self.assertEqual(len(summer_tasks), 3)
            today = realtime.now_msk().date()
            winter_due = main_module._next_seasonal_template_date(today, 10).isoformat()
            summer_due = main_module._next_seasonal_template_date(today, 4).isoformat()
            self.assertTrue(all(task.due_date == winter_due for task in winter_tasks))
            self.assertTrue(all(task.due_date == summer_due for task in summer_tasks))
            self.assertTrue(all(task.repeat_months == 12 for task in car_tasks))
            self.assertEqual(len(other_tasks), 0)
            self.assertEqual(len(foreign_tasks), 0)

    def test_seasonal_one_off_reminder_is_archived_when_completed(self):
        with self.TestSessionLocal() as db:
            car = models.CarProfile(
                family_id=self.family_a_id, car_name="One-off seasonal car",
                maintenance_fund=0,
            )
            db.add(car)
            db.commit()
            car_id = car.id
            task = models.CarSeasonalTask(
                family_id=self.family_a_id, car_id=car_id, title="Пройти техосмотр",
                category="Техосмотр", due_date="2026-12-17", repeat_months=0,
            )
            db.add(task)
            db.commit()
            task_id = task.id

        response = self.client.post(
            f"/car/seasonal/{task_id}/complete",
            data={"car_id": str(car_id), "cost": "0", "operation_key": "seasonal-one-off"},
            follow_redirects=False,
        )
        self.assertEqual(response.status_code, 303)
        with self.TestSessionLocal() as db:
            task = db.query(models.CarSeasonalTask).filter_by(id=task_id).one()
            self.assertFalse(task.is_active)
            self.assertEqual(task.completed_count, 1)
            self.assertIsNotNone(task.last_completed_at)
            self.assertEqual(db.query(models.CarLog).filter_by(
                car_id=car_id, log_type="service_complete",
            ).count(), 1)

    def test_car_supply_items_are_vehicle_scoped_and_purchase_state_can_be_toggled(self):
        with self.TestSessionLocal() as db:
            car = models.CarProfile(family_id=self.family_a_id, car_name="Supply car")
            other = models.CarProfile(family_id=self.family_a_id, car_name="Other supply car")
            foreign = models.CarProfile(family_id=self.family_b_id, car_name="Foreign supply car")
            db.add_all([car, other, foreign])
            db.commit()
            car_id, other_id, foreign_id = car.id, other.id, foreign.id
            foreign_item = models.CarSupplyItem(
                family_id=self.family_b_id, car_id=foreign_id, name="Чужой фильтр"
            )
            db.add(foreign_item)
            db.commit()
            foreign_item_id = foreign_item.id

        added = self.client.post("/car/supplies/add", data={
            "car_id": str(car_id), "name": "  Масляный   фильтр ", "quantity": "1 шт.",
        }, follow_redirects=False)
        self.assertEqual(added.status_code, 303)
        with self.TestSessionLocal() as db:
            item = db.query(models.CarSupplyItem).filter_by(
                family_id=self.family_a_id, car_id=car_id
            ).one()
            item_id = item.id
            self.assertEqual(item.name, "Масляный фильтр")
            self.assertEqual(item.quantity, "1 шт.")

        toggled = self.client.post(
            f"/car/supplies/{item_id}/toggle", data={"car_id": str(car_id)},
            follow_redirects=False,
        )
        self.assertEqual(toggled.status_code, 303)
        blocked = self.client.post(
            f"/car/supplies/{foreign_item_id}/toggle", data={"car_id": str(car_id)},
            follow_redirects=False,
        )
        self.assertEqual(blocked.status_code, 303)
        page = self.client.get(f"/?tab=auto&car_id={car_id}")
        self.assertIn("Масляный фильтр", page.text)
        with self.TestSessionLocal() as db:
            bought = db.query(models.CarSupplyItem).filter_by(id=item_id).one()
            foreign_row = db.query(models.CarSupplyItem).filter_by(id=foreign_item_id).one()
            self.assertTrue(bought.is_bought)
            self.assertIsNotNone(bought.bought_at)
            self.assertFalse(bought.is_archived)
            self.assertFalse(foreign_row.is_bought)
            self.assertEqual(db.query(models.CarSupplyItem).filter_by(
                family_id=self.family_a_id, car_id=other_id
            ).count(), 0)

    def test_service_completion_archives_purchased_supplies_and_preserves_unpurchased_items(self):
        with self.TestSessionLocal() as db:
            car = models.CarProfile(
                family_id=self.family_a_id, car_name="Service supply car",
                current_mileage=42000, maintenance_fund=0,
            )
            other = models.CarProfile(family_id=self.family_a_id, car_name="Other service supply car")
            db.add_all([car, other])
            db.commit()
            car_id, other_id = car.id, other.id
            bought = models.CarSupplyItem(
                family_id=self.family_a_id, car_id=car_id, name="Масло 5 л",
                is_bought=True, bought_at=realtime.now_msk(),
            )
            pending = models.CarSupplyItem(
                family_id=self.family_a_id, car_id=car_id, name="Воздушный фильтр",
            )
            other_bought = models.CarSupplyItem(
                family_id=self.family_a_id, car_id=other_id, name="Фильтр другого авто",
                is_bought=True, bought_at=realtime.now_msk(),
            )
            db.add_all([bought, pending, other_bought])
            db.commit()
            bought_id, pending_id, other_bought_id = bought.id, pending.id, other_bought.id

        response = self.client.post("/car/service-complete", data={
            "car_id": str(car_id), "service_title": "Плановое ТО",
            "service_cost": "0", "service_mileage": "42000",
            "operation_key": "service-supply-archive-once",
        }, follow_redirects=False)
        self.assertEqual(response.status_code, 303)
        with self.TestSessionLocal() as db:
            bought = db.query(models.CarSupplyItem).filter_by(id=bought_id).one()
            pending = db.query(models.CarSupplyItem).filter_by(id=pending_id).one()
            other_bought = db.query(models.CarSupplyItem).filter_by(id=other_bought_id).one()
            self.assertTrue(bought.is_archived)
            self.assertTrue(bought.is_bought)
            self.assertFalse(pending.is_archived)
            self.assertFalse(pending.is_bought)
            self.assertFalse(other_bought.is_archived)
        page = self.client.get(f"/?tab=auto&car_id={car_id}")
        self.assertIn("Воздушный фильтр", page.text)
        self.assertIn("Куплено ранее", page.text)

    def test_service_completion_preserves_selected_date_and_rejects_future_date(self):
        with self.TestSessionLocal() as db:
            car = models.CarProfile(
                family_id=self.family_a_id, car_name="Dated service car",
                current_mileage=30000, maintenance_fund=0,
            )
            db.add(car)
            db.commit()
            car_id = car.id

        today = realtime.now_msk().date()
        service_day = today - timedelta(days=4)
        base_payload = {
            "car_id": str(car_id),
            "service_title": "Замена тормозной жидкости",
            "service_mileage": "30000",
            "service_cost": "0",
        }
        saved = self.client.post(
            "/car/service-complete",
            data={**base_payload, "service_date": service_day.isoformat()},
            follow_redirects=False,
        )
        self.assertEqual(saved.status_code, 303)
        with self.TestSessionLocal() as db:
            record = db.query(models.CarLog).filter_by(
                car_id=car_id, log_type="service_complete"
            ).one()
            self.assertEqual(record.created_at.date(), service_day)

        future = self.client.post(
            "/car/service-complete",
            data={**base_payload, "service_date": (today + timedelta(days=1)).isoformat()},
            follow_redirects=False,
        )
        self.assertEqual(future.status_code, 303)
        self.assertIn("invalid_completion", future.headers.get("location", ""))
        with self.TestSessionLocal() as db:
            self.assertEqual(
                db.query(models.CarLog).filter_by(
                    car_id=car_id, log_type="service_complete"
                ).count(),
                1,
            )

    def test_service_completion_records_history_debits_only_selected_car_fund_and_sets_next_interval(self):
        with self.TestSessionLocal() as db:
            car = models.CarProfile(
                family_id=self.family_a_id, car_name="Service history car",
                current_mileage=50000, maintenance_fund=25000,
                next_service_title="Большое ТО", next_service_mileage=50000,
                next_service_items="Масло и фильтры",
            )
            other = models.CarProfile(
                family_id=self.family_a_id, car_name="Other car",
                current_mileage=12000, maintenance_fund=9000,
            )
            db.add_all([car, other])
            db.commit()
            car_id, other_id = car.id, other.id
            budget_expenses_before = db.query(models.Transaction).filter_by(
                family_id=self.family_a_id, type="expense", is_personal=False
            ).count()

        response = self.client.post(
            "/car/service-complete",
            data={
                "car_id": str(car_id), "service_title": "Замена масла и фильтров",
                "service_cost": "8500", "service_mileage": "50120",
                "service_notes": "Проверили подвеску",
                "next_service_title": "Следующая замена масла",
                "next_interval_km": "10000", "next_service_items": "Масло 5 л",
                "operation_key": "service-test-once",
            },
            follow_redirects=False,
        )
        self.assertEqual(response.status_code, 303)
        with self.TestSessionLocal() as db:
            car = db.query(models.CarProfile).filter_by(id=car_id).one()
            other = db.query(models.CarProfile).filter_by(id=other_id).one()
            record = db.query(models.CarLog).filter_by(
                car_id=car_id, log_type="service_complete"
            ).one()
            self.assertEqual(car.current_mileage, 50120)
            self.assertEqual(car.maintenance_fund, 16500)
            self.assertEqual(car.next_service_title, "Следующая замена масла")
            self.assertEqual(car.next_service_mileage, 60120)
            self.assertEqual(car.next_service_items, "Масло 5 л")
            self.assertEqual(record.amount, 8500)
            self.assertEqual(record.mileage_at, 50120)
            self.assertIn("Проверили подвеску", record.title)
            self.assertEqual(other.maintenance_fund, 9000)
            self.assertEqual(
                db.query(models.Transaction).filter_by(
                    family_id=self.family_a_id, type="expense", is_personal=False
                ).count(),
                budget_expenses_before,
            )

        page = self.client.get(f"/?tab=auto&car_id={car_id}")
        self.assertIn("Обслуживание и ремонт (1)", page.text)
        self.assertIn("Следующая замена масла", page.text)
        self.assertIn("60120", page.text)


    def test_maintenance_history_includes_service_parts_and_oil_but_excludes_fuel_deposits_and_other_cars(self):
        now = realtime.now_msk()
        with self.TestSessionLocal() as db:
            car = models.CarProfile(family_id=self.family_a_id, car_name="Maintenance history")
            other = models.CarProfile(family_id=self.family_a_id, car_name="Other maintenance history")
            foreign = models.CarProfile(family_id=self.family_b_id, car_name="Foreign maintenance history")
            db.add_all([car, other, foreign])
            db.commit()
            car_id, other_id, foreign_id = car.id, other.id, foreign.id
            db.add_all([
                models.CarLog(family_id=self.family_a_id, car_id=car_id, log_type="service_complete",
                    title="Полное ТО", amount=4200, mileage_at=30000, created_at=now),
                models.CarLog(family_id=self.family_a_id, car_id=car_id, log_type="parts",
                    title="Замена тормозных колодок", amount=1800, mileage_at=30100, created_at=now + timedelta(seconds=1)),
                models.CarLog(family_id=self.family_a_id, car_id=car_id, log_type="oil_change",
                    title="Замена масла 5W-30", amount=2600, mileage_at=30500, created_at=now + timedelta(seconds=2)),
                models.CarLog(family_id=self.family_a_id, car_id=car_id, log_type="fuel",
                    title="Заправка", amount=3000, mileage_at=30600, created_at=now + timedelta(seconds=3)),
                models.CarLog(family_id=self.family_a_id, car_id=car_id, log_type="deposit",
                    title="Пополнение фонда", amount=10000, mileage_at=30600, created_at=now + timedelta(seconds=4)),
                models.CarLog(family_id=self.family_a_id, car_id=other_id, log_type="parts",
                    title="Другой автомобиль", amount=9000, mileage_at=1000, created_at=now),
                models.CarLog(family_id=self.family_b_id, car_id=foreign_id, log_type="service_complete",
                    title="Чужая семья", amount=50000, mileage_at=1000, created_at=now),
            ])
            db.commit()

        page = self.client.get(f"/?tab=auto&car_id={car_id}")
        self.assertEqual(page.status_code, 200)
        history_start = page.text.index("Обслуживание и ремонт (3)")
        history_end = page.text.index("</details>", history_start)
        history_html = page.text[history_start:history_end]
        self.assertIn("Полное ТО", history_html)
        self.assertIn("Замена тормозных колодок", history_html)
        self.assertIn("Замена масла 5W-30", history_html)
        self.assertNotIn("Заправка", history_html)
        self.assertNotIn("Пополнение фонда", history_html)
        self.assertNotIn("Другой автомобиль", history_html)
        self.assertNotIn("Чужая семья", history_html)

        journal_start = page.text.index("Журнал автомобиля")
        journal_end = page.text.index("</details>", journal_start)
        journal_html = page.text[journal_start:journal_end]
        self.assertIn("Заправка", journal_html)
        self.assertIn("Пополнение фонда", journal_html)
        self.assertNotIn("Полное ТО", journal_html)
        self.assertNotIn("Замена тормозных колодок", journal_html)
        self.assertNotIn("Замена масла 5W-30", journal_html)

    def test_car_service_date_reminder_and_per_vehicle_cost_summary(self):
        today = realtime.now_msk().date()
        with self.TestSessionLocal() as db:
            car = models.CarProfile(
                family_id=self.family_a_id, car_name="Cost summary car",
                current_mileage=15000, next_service_title="Большое ТО",
                next_service_date=(today + timedelta(days=10)).isoformat(),
            )
            other = models.CarProfile(family_id=self.family_a_id, car_name="Other vehicle")
            db.add_all([car, other])
            db.commit()
            car_id, other_id = car.id, other.id
            db.add_all([
                models.CarLog(family_id=self.family_a_id, car_id=car_id, log_type="service_complete",
                    title="ТО", amount=1200, mileage_at=15000, created_at=realtime.now_msk()),
                models.CarLog(family_id=self.family_a_id, car_id=car_id, log_type="parts",
                    title="Запчасти", amount=2500, mileage_at=15000, created_at=realtime.now_msk()),
                models.CarLog(family_id=self.family_a_id, car_id=car_id, log_type="oil_change",
                    title="Масло", amount=800, mileage_at=15000, created_at=realtime.now_msk()),
                models.CarLog(family_id=self.family_a_id, car_id=car_id, log_type="deposit",
                    title="Пополнение фонда", amount=7000, mileage_at=15000, created_at=realtime.now_msk()),
                models.CarLog(family_id=self.family_a_id, car_id=car_id, log_type="parts",
                    title="Старые запчасти", amount=9000, mileage_at=10000,
                    created_at=datetime(today.year - 1, 6, 1)),
                models.CarLog(family_id=self.family_a_id, car_id=other_id, log_type="parts",
                    title="Чужая машина", amount=50000, mileage_at=1000, created_at=realtime.now_msk()),
            ])
            db.commit()

        page = self.client.get(f"/?tab=auto&car_id={car_id}")
        self.assertEqual(page.status_code, 200)
        self.assertIn("ТО через 10 дн.", page.text)
        self.assertIn("13 500", page.text)
        self.assertIn("4 500", page.text)
        self.assertNotIn("50 000", page.text)

        with self.TestSessionLocal() as db:
            car = db.query(models.CarProfile).filter_by(id=car_id).one()
            car.next_service_date = (today - timedelta(days=1)).isoformat()
            db.commit()
        overdue_page = self.client.get(f"/?tab=auto&car_id={car_id}")
        self.assertIn("Срок ТО наступил или прошёл", overdue_page.text)

    def test_vehicle_operating_cost_uses_logged_mileage_range_and_excludes_fund_transfers(self):
        with self.TestSessionLocal() as db:
            car = models.CarProfile(family_id=self.family_a_id, car_name="Analytics car")
            other = models.CarProfile(family_id=self.family_a_id, car_name="Other analytics car")
            db.add_all([car, other])
            db.commit()
            car_id, other_id = car.id, other.id
            db.add_all([
                models.CarLog(family_id=self.family_a_id, car_id=car_id, log_type="mileage",
                    title="Start mileage", mileage_at=10000),
                models.CarLog(family_id=self.family_a_id, car_id=car_id, log_type="fuel",
                    title="Fuel", amount=3000, liters=40, mileage_at=12000),
                models.CarLog(family_id=self.family_a_id, car_id=car_id, log_type="parts",
                    title="Parts", amount=1000, mileage_at=14000),
                models.CarLog(family_id=self.family_a_id, car_id=car_id, log_type="mileage",
                    title="End mileage", mileage_at=15000),
                models.CarLog(family_id=self.family_a_id, car_id=car_id, log_type="transfer",
                    title="Fund transfer", amount=9000, mileage_at=15000),
                models.CarLog(family_id=self.family_a_id, car_id=other_id, log_type="fuel",
                    title="Other car fuel", amount=50000, mileage_at=15000),
            ])
            db.commit()

        response = self.client.get(f"/?tab=auto&car_id={car_id}")
        self.assertEqual(response.status_code, 200)
        self.assertIn("Стоимость эксплуатации", response.text)
        self.assertIn("5 000 км", response.text)
        self.assertIn("0.80 ₽", response.text)
        self.assertIn("800 ₽", response.text)
        self.assertIn("3 000 ₽", response.text)
        self.assertIn("1 000 ₽", response.text)
        self.assertNotIn("50 000 ₽", response.text)
        analytics_start = response.text.index("Стоимость эксплуатации")
        analytics_end = response.text.index("Расходы на обслуживание", analytics_start)
        self.assertNotIn("9 000 ₽", response.text[analytics_start:analytics_end])

    def test_vehicle_operating_cost_is_not_estimated_without_two_mileage_points(self):
        with self.TestSessionLocal() as db:
            car = models.CarProfile(family_id=self.family_a_id, car_name="No baseline car")
            db.add(car)
            db.commit()
            car_id = car.id
            db.add(models.CarLog(
                family_id=self.family_a_id, car_id=car_id, log_type="fuel",
                title="Fuel without mileage baseline", amount=2500, mileage_at=12000,
            ))
            db.commit()

        response = self.client.get(f"/?tab=auto&car_id={car_id}")
        self.assertEqual(response.status_code, 200)
        self.assertIn("Для расчёта внесите пробег хотя бы в двух разных точках", response.text)
        self.assertNotIn("На 1 000 км", response.text)

    def test_vehicle_operating_comparison_is_family_scoped_and_calculated_per_car(self):
        with self.TestSessionLocal() as db:
            first = models.CarProfile(family_id=self.family_a_id, car_name="Family car A")
            second = models.CarProfile(family_id=self.family_a_id, car_name="Family car B")
            foreign = models.CarProfile(family_id=self.family_b_id, car_name="Foreign car")
            db.add_all([first, second, foreign])
            db.commit()
            first_id, second_id = first.id, second.id
            db.add_all([
                models.CarLog(family_id=self.family_a_id, car_id=first_id, log_type="mileage",
                    title="A start", mileage_at=10000),
                models.CarLog(family_id=self.family_a_id, car_id=first_id, log_type="fuel",
                    title="A fuel", amount=2000, mileage_at=11000),
                models.CarLog(family_id=self.family_a_id, car_id=first_id, log_type="mileage",
                    title="A end", mileage_at=12000),
                models.CarLog(family_id=self.family_a_id, car_id=second_id, log_type="mileage",
                    title="B start", mileage_at=20000),
                models.CarLog(family_id=self.family_a_id, car_id=second_id, log_type="parts",
                    title="B repair", amount=6000, mileage_at=22000),
                models.CarLog(family_id=self.family_a_id, car_id=second_id, log_type="mileage",
                    title="B end", mileage_at=24000),
                models.CarLog(family_id=self.family_b_id, car_id=foreign.id, log_type="fuel",
                    title="Foreign fuel", amount=99000, mileage_at=10000),
            ])
            db.commit()

        response = self.client.get(f"/?tab=auto&car_id={first_id}")
        self.assertEqual(response.status_code, 200)
        self.assertIn("Сравнение автомобилей семьи", response.text)
        self.assertIn("Family car A", response.text)
        self.assertIn("Family car B", response.text)
        self.assertNotIn("Foreign car", response.text)
        self.assertNotIn("99 000", response.text)
        self.assertIn("2 000 км", response.text)
        self.assertIn("4 000 км", response.text)

    def test_service_cost_month_chart_uses_selected_car_and_includes_zero_months(self):
        today = realtime.now_msk().date()
        with self.TestSessionLocal() as db:
            car = models.CarProfile(family_id=self.family_a_id, car_name="Chart car")
            other = models.CarProfile(family_id=self.family_a_id, car_name="Other chart car")
            db.add_all([car, other])
            db.commit()
            car_id, other_id = car.id, other.id
            def month_start(offset):
                index = today.year * 12 + today.month - 1 - offset
                return datetime(index // 12, index % 12 + 1, 5, 12, 0)
            db.add_all([
                models.CarLog(family_id=self.family_a_id, car_id=car_id, log_type="parts",
                    title="Recent parts", amount=1200, mileage_at=100, created_at=month_start(0)),
                models.CarLog(family_id=self.family_a_id, car_id=car_id, log_type="service_complete",
                    title="Earlier service", amount=800, mileage_at=100, created_at=month_start(2)),
                models.CarLog(family_id=self.family_a_id, car_id=car_id, log_type="deposit",
                    title="Fund deposit", amount=9000, mileage_at=100, created_at=month_start(0)),
                models.CarLog(family_id=self.family_a_id, car_id=other_id, log_type="parts",
                    title="Other car cost", amount=50000, mileage_at=100, created_at=month_start(0)),
            ])
            db.commit()
        response = self.client.get(f"/?tab=auto&car_id={car_id}")
        self.assertEqual(response.status_code, 200)
        self.assertIn("Последние 6 месяцев", response.text)
        self.assertIn("1 200", response.text)
        self.assertIn("800", response.text)
        self.assertNotIn("50 000", response.text)

    def test_service_completion_is_idempotent_and_clears_old_plan_when_no_next_interval(self):
        with self.TestSessionLocal() as db:
            car = models.CarProfile(
                family_id=self.family_a_id, current_mileage=20000,
                maintenance_fund=5000, next_service_title="Old plan",
                next_service_mileage=21000, next_service_items="Old parts",
            )
            db.add(car)
            db.commit()
            car_id = car.id

        payload = {
            "car_id": str(car_id), "service_title": "Диагностика",
            "service_cost": "1500", "service_mileage": "20000",
            "operation_key": "service-completion-idempotent",
        }
        first = self.client.post("/car/service-complete", data=payload, follow_redirects=False)
        duplicate = self.client.post("/car/service-complete", data=payload, follow_redirects=False)
        self.assertEqual(first.status_code, 303)
        self.assertEqual(duplicate.status_code, 303)
        with self.TestSessionLocal() as db:
            car = db.query(models.CarProfile).filter_by(id=car_id).one()
            self.assertEqual(car.maintenance_fund, 3500)
            self.assertEqual(car.next_service_title, "")
            self.assertIsNone(car.next_service_mileage)
            self.assertEqual(db.query(models.CarLog).filter_by(
                car_id=car_id, log_type="service_complete"
            ).count(), 1)

    def test_service_completion_rejects_foreign_vehicle_bad_mileage_and_insufficient_fund(self):
        with self.TestSessionLocal() as db:
            foreign = models.CarProfile(
                family_id=self.family_b_id, current_mileage=1000, maintenance_fund=10000
            )
            local = models.CarProfile(
                family_id=self.family_a_id, current_mileage=10000, maintenance_fund=1000
            )
            db.add_all([foreign, local])
            db.commit()
            foreign_id, local_id = foreign.id, local.id

        foreign_response = self.client.post(
            "/car/service-complete",
            data={"car_id": str(foreign_id), "service_title": "ТО", "service_mileage": "1000"},
            follow_redirects=False,
        )
        lower_response = self.client.post(
            "/car/service-complete",
            data={"car_id": str(local_id), "service_title": "ТО",
                  "service_mileage": "9999", "service_cost": "0"},
            follow_redirects=False,
        )
        insufficient = self.client.post(
            "/car/service-complete",
            data={"car_id": str(local_id), "service_title": "ТО",
                  "service_mileage": "10000", "service_cost": "1001"},
            follow_redirects=False,
        )
        self.assertIn("invalid_vehicle", foreign_response.headers.get("location", ""))
        self.assertIn("invalid_completion", lower_response.headers.get("location", ""))
        self.assertIn("insufficient_auto_fund", insufficient.headers.get("location", ""))
        with self.TestSessionLocal() as db:
            local = db.query(models.CarProfile).filter_by(id=local_id).one()
            self.assertEqual(local.current_mileage, 10000)
            self.assertEqual(local.maintenance_fund, 1000)
            self.assertEqual(db.query(models.CarLog).filter_by(
                car_id=local_id, log_type="service_complete"
            ).count(), 0)

    def test_weekly_mileage_update_records_odometer_history_and_refreshes_due_date(self):
        with self.TestSessionLocal() as db:
            car = models.CarProfile(
                family_id=self.family_a_id, car_name="Weekly car", current_mileage=12000,
                last_mileage_check=realtime.now_msk() - timedelta(days=8),
            )
            db.add(car)
            db.commit()
            car_id = car.id

        page = self.client.get(f"/?tab=auto&car_id={car_id}")
        self.assertEqual(page.status_code, 200)
        self.assertIn("Пора обновить", page.text)
        response = self.client.post(
            "/car/mileage", data={"car_id": str(car_id), "new_mileage": "12125"},
            follow_redirects=False,
        )
        self.assertEqual(response.status_code, 303)
        self.assertIn(f"car_id={car_id}", response.headers.get("location", ""))
        with self.TestSessionLocal() as db:
            car = db.query(models.CarProfile).filter_by(id=car_id).one()
            log = db.query(models.CarLog).filter_by(car_id=car_id, log_type="mileage").one()
            self.assertEqual(car.current_mileage, 12125)
            self.assertEqual(log.mileage_at, 12125)
            self.assertIn("Еженедельный пробег", log.title)
            self.assertLess((realtime.now_msk() - car.last_mileage_check).total_seconds(), 60)

    def test_service_purchase_alert_appears_at_1000_km_and_disappears_above_threshold(self):
        with self.TestSessionLocal() as db:
            car = models.CarProfile(
                family_id=self.family_a_id, car_name="Service alert car",
                current_mileage=9000, next_service_title="Большое ТО",
                next_service_mileage=10000, next_service_items="Масло и фильтры",
            )
            db.add(car)
            db.commit()
            car_id = car.id

        page_at_threshold = self.client.get(f"/?tab=auto&car_id={car_id}")
        self.assertEqual(page_at_threshold.status_code, 200)
        self.assertIn("Пора подготовить всё для ТО", page_at_threshold.text)
        self.assertIn("Осталось 1000 км", page_at_threshold.text)
        self.assertIn("Масло и фильтры", page_at_threshold.text)

        with self.TestSessionLocal() as db:
            car = db.query(models.CarProfile).filter_by(id=car_id).one()
            car.current_mileage = 8999
            db.commit()
        page_above_threshold = self.client.get(f"/?tab=auto&car_id={car_id}")
        self.assertNotIn("Пора подготовить всё для ТО", page_above_threshold.text)

    def test_weekly_mileage_rejects_decrease_and_unreasonable_values(self):
        with self.TestSessionLocal() as db:
            car = models.CarProfile(family_id=self.family_a_id, current_mileage=12000)
            db.add(car)
            db.commit()
            car_id = car.id

        lower = self.client.post("/car/mileage", data={"car_id": str(car_id), "new_mileage": "11999"}, follow_redirects=False)
        too_high = self.client.post("/car/mileage", data={"car_id": str(car_id), "new_mileage": "10000001"}, follow_redirects=False)
        self.assertIn("mileage_error=lower_than_current", lower.headers.get("location", ""))
        self.assertIn("mileage_error=invalid_value", too_high.headers.get("location", ""))
        with self.TestSessionLocal() as db:
            car = db.query(models.CarProfile).filter_by(id=car_id).one()
            self.assertEqual(car.current_mileage, 12000)
            self.assertEqual(db.query(models.CarLog).filter_by(car_id=car_id, log_type="mileage").count(), 0)

    def test_car_service_plan_rejects_invalid_date_and_foreign_vehicle(self):
        with self.TestSessionLocal() as db:
            car = models.CarProfile(family_id=self.family_a_id, car_name="Owned car")
            foreign = models.CarProfile(family_id=self.family_b_id, car_name="Foreign car")
            db.add_all([car, foreign])
            db.commit()
            car_id, foreign_id = car.id, foreign.id

        invalid = self.client.post(
            "/car/service-plan",
            data={"car_id": str(car_id), "next_service_title": "ТО", "next_service_date": "not-a-date"},
            follow_redirects=False,
        )
        self.assertIn("service_error=invalid_plan", invalid.headers.get("location", ""))
        missing_title = self.client.post(
            "/car/service-plan",
            data={"car_id": str(car_id), "next_service_title": "", "next_service_mileage": "50000"},
            follow_redirects=False,
        )
        self.assertIn("service_error=invalid_plan", missing_title.headers.get("location", ""))
        foreign_response = self.client.post(
            "/car/service-plan",
            data={"car_id": str(foreign_id), "next_service_title": "ТО", "next_service_mileage": "50000"},
            follow_redirects=False,
        )
        self.assertIn("service_error=invalid_vehicle", foreign_response.headers.get("location", ""))
        with self.TestSessionLocal() as db:
            car = db.query(models.CarProfile).filter_by(id=car_id).one()
            self.assertEqual(car.next_service_title, "")

    def test_family_can_add_a_second_car_without_overwriting_the_first(self):
        with self.TestSessionLocal() as db:
            first = models.CarProfile(
                family_id=self.family_a_id, car_name="First car", current_mileage=12000
            )
            db.add(first)
            db.commit()
            first_id = first.id

        response = self.client.post(
            "/car/add",
            data={"car_name": "Second car", "current_mileage": "34000"},
            follow_redirects=False,
        )
        self.assertEqual(response.status_code, 303)
        self.assertIn("car_id=", response.headers.get("location", ""))
        with self.TestSessionLocal() as db:
            cars = db.query(models.CarProfile).filter_by(
                family_id=self.family_a_id
            ).order_by(models.CarProfile.id).all()
            self.assertEqual(len(cars), 2)
            self.assertEqual(cars[0].id, first_id)
            self.assertEqual(cars[0].car_name, "First car")
            self.assertEqual(cars[0].current_mileage, 12000)
            self.assertEqual(cars[1].car_name, "Second car")
            self.assertEqual(cars[1].current_mileage, 34000)

    def test_selected_car_mileage_and_history_are_isolated(self):
        with self.TestSessionLocal() as db:
            first = models.CarProfile(
                family_id=self.family_a_id, car_name="First car", current_mileage=12000
            )
            second = models.CarProfile(
                family_id=self.family_a_id, car_name="Second car", current_mileage=34000
            )
            db.add_all([first, second])
            db.commit()
            first_id, second_id = first.id, second.id

        response = self.client.post(
            "/car/mileage",
            data={"car_id": str(second_id), "new_mileage": "34500"},
            follow_redirects=False,
        )
        self.assertEqual(response.status_code, 303)
        self.assertIn(f"car_id={second_id}", response.headers.get("location", ""))
        with self.TestSessionLocal() as db:
            first = db.query(models.CarProfile).filter_by(id=first_id).one()
            second = db.query(models.CarProfile).filter_by(id=second_id).one()
            self.assertEqual(first.current_mileage, 12000)
            self.assertEqual(second.current_mileage, 34500)
            logs = db.query(models.CarLog).filter_by(family_id=self.family_a_id).all()
            self.assertEqual(len(logs), 1)
            self.assertEqual(logs[0].car_id, second_id)
            self.assertEqual(logs[0].mileage_at, 34500)

    def test_fuel_and_repair_are_charged_to_the_selected_car_only(self):
        with self.TestSessionLocal() as db:
            first = models.CarProfile(
                family_id=self.family_a_id, car_name="First car",
                current_mileage=10000, maintenance_fund=300,
            )
            second = models.CarProfile(
                family_id=self.family_a_id, car_name="Second car",
                current_mileage=20000, maintenance_fund=700,
            )
            db.add_all([first, second])
            db.commit()
            first_id, second_id = first.id, second.id

        fuel_response = self.client.post(
            "/car/fuel",
            data={
                "car_id": str(second_id), "price_per_liter": "60",
                "amount": "120", "new_mileage": "20100",
                "operation_key": "fuel-second-car-only",
            },
            follow_redirects=False,
        )
        self.assertEqual(fuel_response.status_code, 303)

        repair_response = self.client.post(
            "/car/maintenance",
            data={
                "car_id": str(second_id), "action_type": "parts",
                "title": "Brake pads", "amount": "200",
                "new_mileage": "20100",
                "operation_key": "repair-second-car-only",
            },
            follow_redirects=False,
        )
        self.assertEqual(repair_response.status_code, 303)

        with self.TestSessionLocal() as db:
            first = db.query(models.CarProfile).filter_by(id=first_id).one()
            second = db.query(models.CarProfile).filter_by(id=second_id).one()
            self.assertEqual(first.maintenance_fund, 300)
            self.assertEqual(first.fuel_spent_month, 0)
            self.assertEqual(first.current_mileage, 10000)
            self.assertEqual(second.maintenance_fund, 380)
            self.assertEqual(second.fuel_spent_month, 120)
            self.assertEqual(second.current_mileage, 20100)
            logs = db.query(models.CarLog).filter_by(family_id=self.family_a_id).all()
            self.assertEqual(len(logs), 2)
            self.assertEqual({log.car_id for log in logs}, {second_id})

    def test_budget_close_fingerprint_tracks_every_family_vehicle(self):
        with self.TestSessionLocal() as db:
            family = db.query(models.Family).filter_by(id=self.family_a_id).one()
            db.add_all([
                models.CarProfile(
                    family_id=self.family_a_id, car_name="First car",
                    maintenance_fund=150, fuel_spent_month=20,
                ),
                models.CarProfile(
                    family_id=self.family_a_id, car_name="Second car",
                    maintenance_fund=350, fuel_spent_month=80,
                ),
            ])
            db.commit()
            state = main_module._budget_close_state(db, family)
            self.assertEqual(len(state["cars"]), 2)
            self.assertEqual(
                sum(item["maintenance_fund"] for item in state["cars"]),
                500,
            )
            self.assertEqual(
                sum(item["fuel_spent_month"] for item in state["cars"]),
                100,
            )

    def test_car_id_from_another_family_cannot_be_modified(self):
        with self.TestSessionLocal() as db:
            foreign = models.CarProfile(
                family_id=self.family_b_id, car_name="Foreign car", current_mileage=9000
            )
            db.add(foreign)
            db.commit()
            foreign_id = foreign.id

        response = self.client.post(
            "/car/mileage",
            data={"car_id": str(foreign_id), "new_mileage": "9500"},
            follow_redirects=False,
        )
        self.assertEqual(response.status_code, 303)
        with self.TestSessionLocal() as db:
            foreign = db.query(models.CarProfile).filter_by(id=foreign_id).one()
            self.assertEqual(foreign.current_mileage, 9000)
            self.assertEqual(db.query(models.CarLog).count(), 0)

    def test_storage_item_can_be_added_with_validated_fields(self):
        response = self.client.post(
            "/storage/add",
            data={"title": "  Winter box  ", "category": "Сезонное", "location": "  Attic shelf  "},
            follow_redirects=False,
        )
        self.assertEqual(response.status_code, 303)
        with self.TestSessionLocal() as db:
            item = db.query(models.StorageItem).filter_by(family_id=self.family_a_id).one()
            self.assertEqual((item.title, item.category, item.location), ("Winter box", "Сезонное", "Attic shelf"))

    def test_storage_item_rejects_invalid_category_and_overlong_fields(self):
        for data in (
            {"title": "Box", "category": "Injected", "location": "Attic"},
            {"title": "x" * 201, "category": "Прочее", "location": "Attic"},
            {"title": "Box", "category": "Прочее", "location": "x" * 301},
            {"title": "   ", "category": "Прочее", "location": "Attic"},
        ):
            with self.subTest(data=data):
                self.client.post("/storage/add", data=data, follow_redirects=False)
        with self.TestSessionLocal() as db:
            self.assertEqual(db.query(models.StorageItem).filter_by(family_id=self.family_a_id).count(), 0)

    def test_storage_item_can_be_deleted_but_not_across_families(self):
        with self.TestSessionLocal() as db:
            own = models.StorageItem(family_id=self.family_a_id, title="Own", category="Прочее", location="Shelf")
            foreign = models.StorageItem(family_id=self.family_b_id, title="Foreign", category="Прочее", location="Shelf")
            db.add_all([own, foreign]); db.commit()
            own_id, foreign_id = own.id, foreign.id
        self.client.post(f"/storage/delete/{foreign_id}", follow_redirects=False)
        self.client.post(f"/storage/delete/{own_id}", follow_redirects=False)
        with self.TestSessionLocal() as db:
            self.assertIsNone(db.query(models.StorageItem).filter_by(id=own_id).first())
            self.assertIsNotNone(db.query(models.StorageItem).filter_by(id=foreign_id).first())

    def test_storage_item_can_be_edited_and_stays_in_family(self):
        with self.TestSessionLocal() as db:
            item = models.StorageItem(family_id=self.family_a_id, title="Winter clothes", category="Сезонное", location="Top shelf")
            db.add(item); db.commit(); item_id = item.id
        response = self.client.post(f"/storage/edit/{item_id}", data={"title": " Children's winter clothes ", "category": "Детское на вырост", "location": " Blue box, closet "}, follow_redirects=False)
        self.assertEqual(response.status_code, 303)
        with self.TestSessionLocal() as db:
            item = db.query(models.StorageItem).filter_by(id=item_id).one()
            self.assertEqual((item.title, item.category, item.location), ("Children's winter clothes", "Детское на вырост", "Blue box, closet"))

    def test_storage_edit_cannot_change_another_family_item(self):
        with self.TestSessionLocal() as db:
            item = models.StorageItem(family_id=self.family_b_id, title="Foreign item", category="Прочее", location="Foreign place")
            db.add(item); db.commit(); item_id = item.id
        response = self.client.post(f"/storage/edit/{item_id}", data={"title": "Hijacked", "category": "Прочее", "location": "Changed"}, follow_redirects=False)
        self.assertEqual(response.status_code, 303)
        with self.TestSessionLocal() as db:
            item = db.query(models.StorageItem).filter_by(id=item_id).one()
            self.assertEqual((item.title, item.location), ("Foreign item", "Foreign place"))

    def test_storage_edit_rejects_unknown_category_and_blank_fields(self):
        with self.TestSessionLocal() as db:
            item = models.StorageItem(family_id=self.family_a_id, title="Box", category="Прочее", location="Closet")
            db.add(item); db.commit(); item_id = item.id
        response = self.client.post(f"/storage/edit/{item_id}", data={"title": "Changed", "category": "Injected", "location": "New place"}, follow_redirects=False)
        self.assertEqual(response.status_code, 303)
        with self.TestSessionLocal() as db:
            item = db.query(models.StorageItem).filter_by(id=item_id).one()
            self.assertEqual((item.title, item.category, item.location), ("Box", "Прочее", "Closet"))

    def test_storage_routes_are_blocked_when_module_is_disabled(self):
        with self.TestSessionLocal() as db:
            actor = db.query(models.User).filter_by(id=self.user_a_id).one()
            actor.show_storage = False
            item = models.StorageItem(
                family_id=self.family_a_id, title="Protected box",
                category="Прочее", location="Closet",
            )
            db.add(item)
            db.commit()
            item_id = item.id

        self.client.post("/storage/add", data={
            "title": "Unauthorized", "category": "Прочее", "location": "Attic",
        }, follow_redirects=False)
        self.client.post(f"/storage/edit/{item_id}", data={
            "title": "Changed", "category": "Прочее", "location": "New place",
        }, follow_redirects=False)
        self.client.post(f"/storage/delete/{item_id}", follow_redirects=False)

        with self.TestSessionLocal() as db:
            items = db.query(models.StorageItem).filter_by(family_id=self.family_a_id).all()
            self.assertEqual(len(items), 1)
            self.assertEqual((items[0].title, items[0].location), ("Protected box", "Closet"))

    def test_piggy_adjustment_cannot_cross_personal_and_shared_budget_modes(self):
        with self.TestSessionLocal() as db:
            private_bank = models.PiggyBank(
                family_id=self.family_a_id, owner_id=self.user_a_id,
                name="Private reserve", current_amount=100, is_shared=False,
            )
            shared_bank = models.PiggyBank(
                family_id=self.family_a_id, owner_id=self.user_a_id,
                name="Family reserve", current_amount=200, is_shared=True,
            )
            db.add_all([private_bank, shared_bank])
            db.commit()
            private_id, shared_id = private_bank.id, shared_bank.id
            db.add(models.Transaction(
                family_id=self.family_a_id, user_id=self.user_a_id,
                author_name="User A", type="income", category="Salary",
                amount=1000, is_personal=False,
                period_label="10.12.2026 – 09.01.2027",
            ))
            db.add(models.Transaction(
                family_id=self.family_a_id, user_id=self.user_a_id,
                author_name="User A", type="income", category="Personal income",
                amount=500, is_personal=True,
                period_label="10.12.2026 – 09.01.2027",
            ))
            db.commit()

        wrong_private = self.client.post(
            f"/piggy/adjust/{private_id}",
            data={"action": "sub", "amount": "25", "b_mode": "shared", "operation_key": "wrong-private-scope"},
            follow_redirects=False,
        )
        wrong_shared = self.client.post(
            f"/piggy/adjust/{shared_id}",
            data={"action": "sub", "amount": "25", "b_mode": "personal", "operation_key": "wrong-shared-scope"},
            follow_redirects=False,
        )
        self.assertIn("b_mode=shared", wrong_private.headers["location"])
        self.assertIn("b_mode=personal", wrong_shared.headers["location"])

        with self.TestSessionLocal() as db:
            self.assertEqual(db.query(models.PiggyBank).filter_by(id=private_id).one().current_amount, 100)
            self.assertEqual(db.query(models.PiggyBank).filter_by(id=shared_id).one().current_amount, 200)
            self.assertEqual(db.query(models.PiggyBankOperation).count(), 0)
            self.assertEqual(db.query(models.Transaction).filter_by(family_id=self.family_a_id).count(), 2)

        personal_page = self.client.get("/?tab=budget&b_mode=personal")
        shared_page = self.client.get("/?tab=budget&b_mode=shared")
        self.assertIn(f"openEditPiggy({private_id})", personal_page.text)
        self.assertNotIn(f"openEditPiggy({shared_id})", personal_page.text)
        self.assertIn(f"openEditPiggy({shared_id})", shared_page.text)
        self.assertNotIn(f"openEditPiggy({private_id})", shared_page.text)

        valid_private = self.client.post(
            f"/piggy/adjust/{private_id}",
            data={"action": "sub", "amount": "25", "b_mode": "personal", "operation_key": "valid-private-scope"},
            follow_redirects=False,
        )
        self.assertIn("b_mode=personal", valid_private.headers["location"])
        with self.TestSessionLocal() as db:
            self.assertEqual(db.query(models.PiggyBank).filter_by(id=private_id).one().current_amount, 75)
            self.assertEqual(db.query(models.Transaction).filter_by(family_id=self.family_a_id).count(), 2)

    def test_shared_fund_remainder_cannot_be_transferred_into_private_bank(self):
        with self.TestSessionLocal() as db:
            family = db.query(models.Family).filter_by(id=self.family_a_id).one()
            family.food_fund_budget = 500
            family.food_fund_spent = 100
            private_bank = models.PiggyBank(
                family_id=self.family_a_id, owner_id=self.user_a_id,
                name="Private goal", current_amount=20, is_shared=False, is_main=True,
            )
            db.add(private_bank)
            db.commit()
            bank_id = private_bank.id

        response = self.client.post(
            "/shopping/fund/transfer_rem",
            data={"fund_type": "food", "target_bank_id": str(bank_id), "operation_key": "private-fund-target"},
            follow_redirects=False,
        )
        self.assertEqual(response.status_code, 303)
        with self.TestSessionLocal() as db:
            family = db.query(models.Family).filter_by(id=self.family_a_id).one()
            bank = db.query(models.PiggyBank).filter_by(id=bank_id).one()
            self.assertEqual(family.food_fund_budget, 500)
            self.assertEqual(family.food_fund_spent, 100)
            self.assertEqual(bank.current_amount, 20)
            self.assertEqual(db.query(models.PiggyBankOperation).count(), 0)

    def test_period_close_rejects_private_bank_as_shared_fund_destination(self):
        with self.TestSessionLocal() as db:
            family = db.query(models.Family).filter_by(id=self.family_a_id).one()
            family.current_period = "10.12.2026 – 09.01.2027"
            family.food_fund_budget = 500
            family.food_fund_spent = 100
            private_bank = models.PiggyBank(
                family_id=self.family_a_id, owner_id=self.user_a_id,
                name="Private goal", current_amount=20, is_shared=False,
            )
            db.add(private_bank)
            db.commit()
            bank_id = private_bank.id

        response = self.client.post(
            "/budget/close_month_distribute",
            data={"target_food": f"bank_{bank_id}"},
            follow_redirects=False,
        )
        self.assertEqual(response.status_code, 303)
        self.assertIn("close_error=invalid_target", response.headers.get("location", ""))
        with self.TestSessionLocal() as db:
            family = db.query(models.Family).filter_by(id=self.family_a_id).one()
            bank = db.query(models.PiggyBank).filter_by(id=bank_id).one()
            self.assertEqual(family.current_period, "10.12.2026 – 09.01.2027")
            self.assertEqual(family.food_fund_budget, 500)
            self.assertEqual(family.food_fund_spent, 100)
            self.assertEqual(bank.current_amount, 20)
            self.assertEqual(db.query(models.PeriodCloseSnapshot).filter_by(is_active=True).count(), 0)

    def test_piggy_withdrawal_rejects_amount_above_current_balance(self):
        with self.TestSessionLocal() as db:
            bank = models.PiggyBank(
                family_id=self.family_a_id, owner_id=self.user_a_id,
                name="Emergency", current_amount=100, is_shared=True,
            )
            db.add(bank)
            db.commit()
            bank_id = bank.id

        response = self.client.post(
            f"/piggy/adjust/{bank_id}",
            data={"action": "sub", "amount": "150",
                  "operation_key": "piggy-overdraw-test"},
            follow_redirects=False,
        )
        self.assertEqual(response.status_code, 303)
        with self.TestSessionLocal() as db:
            bank = db.query(models.PiggyBank).filter_by(id=bank_id).one()
            self.assertEqual(bank.current_amount, 100)

    def test_car_fuel_duplicate_submission_is_recorded_once(self):
        with self.TestSessionLocal() as db:
            db.add(models.CarProfile(
                family_id=self.family_a_id, current_mileage=10000,
                fuel_spent_month=0, maintenance_fund=1000,
            ))
            db.commit()

        payload = {
            "price_per_liter": "60", "amount": "600", "new_mileage": "10100",
            "operation_key": "fuel-fill-up-once",
        }
        first = self.client.post("/car/fuel", data=payload, follow_redirects=False)
        second = self.client.post("/car/fuel", data=payload, follow_redirects=False)
        self.assertEqual(first.status_code, 303)
        self.assertEqual(second.status_code, 303)
        with self.TestSessionLocal() as db:
            car = db.query(models.CarProfile).filter_by(family_id=self.family_a_id).one()
            logs = db.query(models.CarLog).filter_by(
                family_id=self.family_a_id, log_type="fuel"
            ).all()
            self.assertEqual(car.fuel_spent_month, 600)
            self.assertEqual(car.maintenance_fund, 400)
            self.assertEqual(len(logs), 1)
            self.assertEqual(logs[0].amount, 600)

    def test_car_fuel_rechecks_shared_reserve_for_separate_requests(self):
        with self.TestSessionLocal() as db:
            car = models.CarProfile(
                family_id=self.family_a_id, maintenance_fund=500,
                fuel_spent_month=0, current_mileage=9900,
            )
            db.add(car)
            db.commit()

        first = self.client.post(
            "/car/fuel",
            data={
                "price_per_liter": "60",
                "amount": "350",
                "new_mileage": "10000",
                "operation_key": "fuel-reserve-first-driver",
            },
            follow_redirects=False,
        )
        second = self.client.post(
            "/car/fuel",
            data={
                "price_per_liter": "60",
                "amount": "350",
                "new_mileage": "10000",
                "operation_key": "fuel-reserve-second-driver",
            },
            follow_redirects=False,
        )
        self.assertEqual(first.status_code, 303)
        self.assertEqual(second.status_code, 303)
        self.assertIn("insufficient_auto_fund", second.headers.get("location", ""))
        with self.TestSessionLocal() as db:
            car = db.query(models.CarProfile).filter_by(family_id=self.family_a_id).one()
            logs = db.query(models.CarLog).filter_by(
                family_id=self.family_a_id, log_type="fuel"
            ).all()
            self.assertEqual(car.maintenance_fund, 150)
            self.assertEqual(car.fuel_spent_month, 350)
            self.assertEqual(len(logs), 1)
            self.assertEqual(logs[0].amount, 350)

    def test_car_fuel_rejects_amount_above_auto_reserve(self):
        with self.TestSessionLocal() as db:
            db.add(models.CarProfile(
                family_id=self.family_a_id, current_mileage=10000,
                fuel_spent_month=0, maintenance_fund=500,
            ))
            db.commit()

        response = self.client.post(
            "/car/fuel",
            data={
                "price_per_liter": "60", "amount": "600",
                "new_mileage": "10100", "operation_key": "fuel-overdraft",
            },
            follow_redirects=False,
        )
        self.assertEqual(response.status_code, 303)
        with self.TestSessionLocal() as db:
            car = db.query(models.CarProfile).filter_by(family_id=self.family_a_id).one()
            self.assertEqual(car.maintenance_fund, 500)
            self.assertEqual(car.fuel_spent_month, 0)
            self.assertEqual(car.current_mileage, 10000)
            self.assertEqual(db.query(models.CarLog).filter_by(log_type="fuel").count(), 0)

    def test_shopping_fund_and_receipt_paths_do_not_double_charge_shared_budget(self):
        with self.TestSessionLocal() as db:
            family = db.query(models.Family).filter_by(id=self.family_a_id).one()
            family.current_period = "10.12.2026 – 09.01.2027"
            db.add(models.Transaction(
                family_id=self.family_a_id, user_id=self.user_a_id,
                author_name="User A", type="income", category="Salary",
                amount=1000, is_personal=False,
                period_label=family.current_period, is_archived=False,
            ))
            db.commit()

        # Food fund is deducted from the shared budget when topped up.
        self.client.post("/shopping/fund/topup", data={
            "fund_type": "food", "amount": "300", "deduct_budget": "on",
            "operation_key": "combined-food-topup",
        }, follow_redirects=False)
        # Household fund top-up is external to the shared ledger when deduct_budget is omitted;
        # receipt closure spends that earmarked fund and records the receipt in purchase history.
        self.client.post("/shopping/fund/topup", data={
            "fund_type": "household", "amount": "200",
            "operation_key": "combined-household-topup",
        }, follow_redirects=False)

        with self.TestSessionLocal() as db:
            food_item = models.ShoppingItem(
                family_id=self.family_a_id, name="Milk", is_bought=False,
            )
            household_item = models.ShoppingItem(
                family_id=self.family_a_id, name="Diapers", is_bought=False,
            )
            db.add_all([food_item, household_item])
            db.commit()
            food_id, household_id = food_item.id, household_item.id

        self.client.post(
            f"/shopping/toggle/{food_id}", data={"actual_spent": "0"},
            follow_redirects=False,
        )
        self.client.post(
            f"/shopping/toggle/{household_id}", data={"actual_spent": "80"},
            follow_redirects=False,
        )
        self.client.post("/shopping/close_receipt", data={
            "fund_type": "food", "receipt_total": "100",
            "selected_item_ids": str(food_id),
            "operation_key": "combined-food-receipt",
        }, follow_redirects=False)
        self.client.post("/shopping/close_receipt", data={
            "fund_type": "household", "receipt_total": "80",
            "selected_item_ids": str(household_id),
            "operation_key": "combined-household-receipt",
        }, follow_redirects=False)

        with self.TestSessionLocal() as db:
            family = db.query(models.Family).filter_by(id=self.family_a_id).one()
            expenses = db.query(models.Transaction).filter_by(
                family_id=self.family_a_id, type="expense", is_personal=False,
            ).all()
            self.assertEqual(family.food_fund_budget, 300)
            self.assertEqual(family.food_fund_spent, 100)
            self.assertEqual(family.household_fund_budget, 200)
            self.assertEqual(family.household_fund_spent, 80)
            self.assertEqual(
                sorted((tx.comment, tx.amount) for tx in expenses),
                [("Пополнение фонда: Продукты", 300)],
            )
            self.assertEqual(sum(tx.amount for tx in expenses), 300)
            self.assertEqual(db.query(models.PurchaseReceipt).filter_by(
                family_id=self.family_a_id,
            ).count(), 2)

    def test_receipt_rejects_total_above_available_food_fund(self):
        with self.TestSessionLocal() as db:
            family = db.query(models.Family).filter_by(id=self.family_a_id).one()
            family.food_fund_budget = 500
            family.food_fund_spent = 100
            bought = models.ShoppingItem(
                family_id=self.family_a_id, name="Milk",
                is_base_basket=False, is_bought=True, actual_price=600,
            )
            db.add(bought)
            db.commit()
            bought_id = bought.id

        response = self.client.post(
            "/shopping/close_receipt",
            data={
                "fund_type": "food", "receipt_total": "600",
                "selected_item_ids": str(bought_id),
                "operation_key": "receipt-overdraft",
            },
            follow_redirects=False,
        )
        self.assertEqual(response.status_code, 303)
        self.assertIn("fund_error=insufficient_receipt_fund", response.headers.get("location", ""))
        with self.TestSessionLocal() as db:
            family = db.query(models.Family).filter_by(id=self.family_a_id).one()
            self.assertEqual(family.food_fund_budget, 500)
            self.assertEqual(family.food_fund_spent, 100)
            self.assertIsNotNone(db.query(models.ShoppingItem).filter_by(id=bought_id).one_or_none())
            self.assertEqual(db.query(models.PurchaseReceipt).filter_by(family_id=self.family_a_id).count(), 0)

    def test_separate_receipts_cannot_spend_the_same_fund_remainder(self):
        with self.TestSessionLocal() as db:
            family = db.query(models.Family).filter_by(id=self.family_a_id).one()
            family.food_fund_budget = 500
            family.food_fund_spent = 0
            first_item = models.ShoppingItem(
                family_id=self.family_a_id, name="First receipt item",
                is_base_basket=False, is_bought=True, actual_price=350,
            )
            second_item = models.ShoppingItem(
                family_id=self.family_a_id, name="Second receipt item",
                is_base_basket=False, is_bought=True, actual_price=350,
            )
            db.add_all([first_item, second_item])
            db.commit()
            first_id, second_id = first_item.id, second_item.id

        first = self.client.post(
            "/shopping/close_receipt",
            data={
                "fund_type": "food", "receipt_total": "350",
                "selected_item_ids": str(first_id),
                "operation_key": "receipt-fund-first-request",
            },
            follow_redirects=False,
        )
        second = self.client.post(
            "/shopping/close_receipt",
            data={
                "fund_type": "food", "receipt_total": "350",
                "selected_item_ids": str(second_id),
                "operation_key": "receipt-fund-second-request",
            },
            follow_redirects=False,
        )
        self.assertEqual(first.status_code, 303)
        self.assertEqual(second.status_code, 303)
        self.assertIn("fund_error=insufficient_receipt_fund", second.headers.get("location", ""))
        with self.TestSessionLocal() as db:
            family = db.query(models.Family).filter_by(id=self.family_a_id).one()
            self.assertEqual(family.food_fund_spent, 350)
            self.assertEqual(db.query(models.PurchaseReceipt).filter_by(
                family_id=self.family_a_id
            ).count(), 1)
            self.assertIsNone(db.query(models.ShoppingItem).filter_by(id=first_id).one_or_none())
            self.assertIsNotNone(db.query(models.ShoppingItem).filter_by(id=second_id).one_or_none())

    def test_receipt_close_ignores_duplicate_key_even_with_different_items(self):
        with self.TestSessionLocal() as db:
            family = db.query(models.Family).filter_by(id=self.family_a_id).one()
            family.food_fund_budget = 500
            family.food_fund_spent = 0
            first_item = models.ShoppingItem(
                family_id=self.family_a_id, name="First item",
                is_base_basket=False, is_bought=True, actual_price=100,
            )
            second_item = models.ShoppingItem(
                family_id=self.family_a_id, name="Second item",
                is_base_basket=False, is_bought=True, actual_price=100,
            )
            db.add_all([first_item, second_item])
            db.commit()
            first_id, second_id = first_item.id, second_item.id

        first = self.client.post(
            "/shopping/close_receipt",
            data={
                "fund_type": "food", "receipt_total": "100",
                "selected_item_ids": str(first_id),
                "operation_key": "test-receipt-close-once",
            },
            follow_redirects=False,
        )
        repeated = self.client.post(
            "/shopping/close_receipt",
            data={
                "fund_type": "food", "receipt_total": "100",
                "selected_item_ids": str(second_id),
                "operation_key": "test-receipt-close-once",
            },
            follow_redirects=False,
        )
        self.assertEqual(first.status_code, 303)
        self.assertEqual(repeated.status_code, 303)
        with self.TestSessionLocal() as db:
            family = db.query(models.Family).filter_by(id=self.family_a_id).one()
            self.assertEqual(family.food_fund_spent, 100)
            self.assertEqual(db.query(models.PurchaseReceipt).filter_by(
                family_id=self.family_a_id
            ).count(), 1)
            self.assertIsNone(db.query(models.ShoppingItem).filter_by(id=first_id).one_or_none())
            self.assertIsNotNone(db.query(models.ShoppingItem).filter_by(id=second_id).one_or_none())

    def test_health_ai_applies_fgds_recommendation_from_age_45(self):
        from datetime import date
        from types import SimpleNamespace

        age_44 = SimpleNamespace(
            id=101, display_name="Age 44", birth_date="1981-12-17", gender="M",
        )
        age_45 = SimpleNamespace(
            id=102, display_name="Age 45", birth_date="1981-12-16", gender="M",
        )
        recommendations = main_module.health_ai.get_recommended_checkups(
            [age_44, age_45], set(), date(2026, 12, 16),
        )
        fgds_members = {
            item["member_id"] for item in recommendations
            if item["code"].endswith("_404n_fgds")
        }
        self.assertNotIn(age_44.id, fgds_members)
        self.assertIn(age_45.id, fgds_members)


    def test_checkup_completion_is_idempotent_per_family_member_and_code(self):
        payload = {"member_id": str(self.user_b_id), "checkup_code": "2026_404n_ther"}
        first = self.client.post("/health/checkup/done", data=payload, follow_redirects=False)
        repeated = self.client.post("/health/checkup/done", data=payload, follow_redirects=False)
        self.assertEqual(first.status_code, 303)
        self.assertEqual(repeated.status_code, 303)
        with self.TestSessionLocal() as db:
            records = db.query(models.CheckupHistory).filter_by(
                family_id=self.family_a_id, member_id=self.user_b_id,
                checkup_code="2026_404n_ther",
            ).all()
            self.assertEqual(len(records), 1)


    def test_new_health_records_are_private_to_creator_and_named_patient(self):
        with self.TestSessionLocal() as db:
            treatment = models.ActiveTreatmentCourse(
                family_id=self.family_a_id, created_by_user_id=self.user_a_id,
                patient_user_id=self.user_b_id, patient_name="User B", medicine_name="Private medicine",
                dosage="1 tablet", interval_hours=8, next_dose_at=datetime.now() + timedelta(hours=8),
            )
            visit = models.DoctorAppointment(
                family_id=self.family_a_id, created_by_user_id=self.user_a_id,
                patient_user_id=self.user_b_id, patient_name="User B", specialty="Private specialty",
                visit_at=(datetime.now() + timedelta(days=1)).strftime("%Y-%m-%dT%H:%M"),
                notes="Private notes",
            )
            db.add_all([treatment, visit])
            db.commit()
            treatment_id, visit_id = treatment.id, visit.id

        response_a = self.client.get("/?tab=health")
        self.assertIn("Private medicine", response_a.text)
        self.assertIn("Private notes", response_a.text)

        self.client.cookies.set("user_id", make_session_cookie(self.user_b_id))
        response_b = self.client.get("/?tab=health")
        self.assertIn("Private medicine", response_b.text)
        self.assertIn("Private notes", response_b.text)

        self.client.cookies.set("user_id", make_session_cookie(self.user_foreign_id))
        response_foreign = self.client.get("/?tab=health")
        self.assertNotIn("Private medicine", response_foreign.text)
        self.assertNotIn("Private notes", response_foreign.text)

        self.client.cookies.set("user_id", make_session_cookie(self.user_b_id))
        self.client.post(f"/health/treatment/stop/{treatment_id}", follow_redirects=False)
        self.client.post(f"/health/visit/delete/{visit_id}", follow_redirects=False)
        with self.TestSessionLocal() as db:
            self.assertTrue(db.query(models.ActiveTreatmentCourse).filter_by(id=treatment_id).one().is_active)
            self.assertIsNotNone(db.query(models.DoctorAppointment).filter_by(id=visit_id).one_or_none())

    def test_health_patient_cannot_mutate_creator_owned_treatment_or_visit(self):
        past_visit = "2026-12-15T10:00"
        with self.TestSessionLocal() as db:
            treatment = models.ActiveTreatmentCourse(
                family_id=self.family_a_id, created_by_user_id=self.user_a_id,
                patient_user_id=self.user_b_id, patient_name="User B",
                medicine_name="Private medicine", dosage="1 tablet",
                interval_hours=8, next_dose_at=datetime(2026, 12, 16, 12, 0),
                last_temp="36.6", is_active=True,
            )
            visit = models.DoctorAppointment(
                family_id=self.family_a_id, created_by_user_id=self.user_a_id,
                patient_user_id=self.user_b_id, patient_name="User B",
                specialty="Therapist", visit_at=past_visit,
                notes="Original notes", doctor_recommendations="Original plan",
                is_completed=False,
            )
            db.add_all([treatment, visit])
            db.commit()
            treatment_id, visit_id = treatment.id, visit.id

        self.client.cookies.set("user_id", make_session_cookie(self.user_b_id))
        responses = [
            self.client.post(f"/health/treatment/dose/{treatment_id}",
                             data={"temp": "39.0"}, follow_redirects=False),
            self.client.post(f"/health/treatment/stop/{treatment_id}",
                             follow_redirects=False),
            self.client.post(f"/health/visit/edit/{visit_id}", data={
                "patient_name": "User B", "specialty": "Changed",
                "visit_at": "2026-12-20T11:00", "clinic_place": "Changed",
                "notes": "Changed notes",
            }, follow_redirects=False),
            self.client.post(f"/health/visit/complete/{visit_id}",
                             data={"doctor_recommendations": "Changed plan"},
                             follow_redirects=False),
            self.client.post(f"/health/visit/delete/{visit_id}",
                             follow_redirects=False),
        ]
        self.assertTrue(all(response.status_code == 303 for response in responses))

        with self.TestSessionLocal() as db:
            treatment = db.query(models.ActiveTreatmentCourse).filter_by(id=treatment_id).one()
            self.assertTrue(treatment.is_active)
            self.assertEqual(treatment.next_dose_at, datetime(2026, 12, 16, 12, 0))
            self.assertEqual(treatment.last_temp, "36.6")
            visit = db.query(models.DoctorAppointment).filter_by(id=visit_id).one()
            self.assertFalse(visit.is_completed)
            self.assertEqual(visit.visit_at, past_visit)
            self.assertEqual(visit.specialty, "Therapist")
            self.assertEqual(visit.notes, "Original notes")
            self.assertEqual(visit.doctor_recommendations, "Original plan")


    def test_today_treatment_confirmation_is_only_shown_to_course_creator(self):
        with self.TestSessionLocal() as db:
            treatment = models.ActiveTreatmentCourse(
                family_id=self.family_a_id, created_by_user_id=self.user_a_id,
                patient_user_id=self.user_b_id, patient_name="User B",
                medicine_name="Patient-only medicine", dosage="1 tablet",
                interval_hours=8, next_dose_at=datetime.now() + timedelta(hours=8),
            )
            db.add(treatment)
            db.commit()
            treatment_id = treatment.id

        creator_page = self.client.get("/?tab=today")
        self.assertIn(f'action="/health/treatment/dose/{treatment_id}"', creator_page.text)

        self.client.cookies.set("user_id", make_session_cookie(self.user_b_id))
        patient_page = self.client.get("/?tab=today")
        self.assertIn("Patient-only medicine", patient_page.text)
        self.assertNotIn(f'action="/health/treatment/dose/{treatment_id}"', patient_page.text)


    def test_health_patient_does_not_see_creator_only_visit_completion_action(self):
        past_visit = (datetime.now() - timedelta(days=1)).strftime("%Y-%m-%dT%H:%M")
        with self.TestSessionLocal() as db:
            visit = models.DoctorAppointment(
                family_id=self.family_a_id, created_by_user_id=self.user_a_id,
                patient_user_id=self.user_b_id, patient_name="User B",
                specialty="Patient visit", visit_at=past_visit, is_completed=False,
            )
            db.add(visit)
            db.commit()
            visit_id = visit.id

        creator_page = self.client.get("/?tab=health")
        self.assertIn(f"openCompleteVisitModal({visit_id}", creator_page.text)

        self.client.cookies.set("user_id", make_session_cookie(self.user_b_id))
        patient_page = self.client.get("/?tab=health")
        self.assertIn("Patient visit", patient_page.text)
        self.assertNotIn(f"openCompleteVisitModal({visit_id}", patient_page.text)
        self.assertIn("Ожидает отметки автора записи", patient_page.text)


    def test_medicine_cabinet_distinguishes_expired_and_upcoming_expiry_at_month_end(self):
        with self.TestSessionLocal() as db:
            db.add_all([
                models.MedicineCabinetItem(
                    family_id=self.family_a_id, name="Expired test medicine",
                    category="Прочее", expiry_date="2025-12",
                ),
                models.MedicineCabinetItem(
                    family_id=self.family_a_id, name="Next month test medicine",
                    category="Прочее", expiry_date="2026-02",
                ),
                models.MedicineCabinetItem(
                    family_id=self.family_a_id, name="Two months test medicine",
                    category="Прочее", expiry_date="2026-03",
                ),
            ])
            db.commit()

        with patch.object(main_module.realtime, "now_msk", return_value=datetime(2026, 1, 31, 12, 0)):
            response = self.client.get("/?tab=health")
        self.assertEqual(response.status_code, 200)
        expired_row = response.text.split("Expired test medicine", 1)[1][:300]
        next_month_row = response.text.split("Next month test medicine", 1)[1][:300]
        two_months_row = response.text.split("Two months test medicine", 1)[1][:300]
        self.assertIn("⛔ Просрочено", expired_row)
        self.assertNotIn("Скоро истекает", expired_row)
        self.assertIn("⚠️ Скоро истекает", next_month_row)
        self.assertNotIn("⛔ Просрочено", next_month_row)
        self.assertNotIn("Скоро истекает", two_months_row)
        self.assertNotIn("Просрочено", two_months_row)


    def test_medicine_to_shopping_requires_shopping_module_access(self):
        with self.TestSessionLocal() as db:
            medicine = models.MedicineCabinetItem(
                family_id=self.family_a_id, name="Medicine for shopping",
                category="Прочее",
            )
            user = db.query(models.User).filter_by(id=self.user_a_id).one()
            user.show_shopping = False
            db.add(medicine)
            db.commit()
            medicine_id = medicine.id

        health_page = self.client.get("/?tab=health")
        self.assertNotIn(f"/health/med/to_shop/{medicine_id}", health_page.text)
        response = self.client.post(
            f"/health/med/to_shop/{medicine_id}", follow_redirects=False,
        )
        self.assertEqual(response.status_code, 303)
        self.assertIn("module_access_disabled", response.headers.get("location", ""))
        with self.TestSessionLocal() as db:
            self.assertEqual(
                db.query(models.ShoppingItem).filter_by(
                    family_id=self.family_a_id, name="Medicine for shopping",
                ).count(),
                0,
            )


    def test_new_health_records_store_the_authenticated_author(self):
        treatment_response = self.client.post(
            "/health/treatment/add",
            data={"patient_name": "User A", "medicine_name": "Test medicine",
                  "dosage": "1 tablet", "interval_hours": "8"},
            follow_redirects=False,
        )
        visit_response = self.client.post(
            "/health/visit/add",
            data={"patient_name": "User A", "specialty": "Therapist",
                  "visit_at": (datetime.now() + timedelta(days=1)).strftime("%Y-%m-%dT%H:%M")},
            follow_redirects=False,
        )
        self.assertEqual(treatment_response.status_code, 303)
        self.assertEqual(visit_response.status_code, 303)
        with self.TestSessionLocal() as db:
            treatment = db.query(models.ActiveTreatmentCourse).one()
            visit = db.query(models.DoctorAppointment).one()
            self.assertEqual(treatment.created_by_user_id, self.user_a_id)
            self.assertEqual(visit.created_by_user_id, self.user_a_id)
            self.assertEqual(treatment.patient_user_id, self.user_a_id)
            self.assertEqual(visit.patient_user_id, self.user_a_id)

    def test_duplicate_display_names_do_not_grant_health_record_access(self):
        with self.TestSessionLocal() as db:
            duplicate = models.User(
                username="user-b-duplicate", display_name="User B",
                hashed_password="unused", family_id=self.family_a_id,
                show_chat=True, show_health=True,
            )
            db.add(duplicate)
            db.commit()
            duplicate_id = duplicate.id

        for path, data in (
            ("/health/treatment/add", {"patient_name": "User B", "medicine_name": "Ambiguous medicine", "dosage": "1", "interval_hours": "8"}),
            ("/health/visit/add", {"patient_name": "User B", "specialty": "Ambiguous visit", "visit_at": (datetime.now() + timedelta(days=1)).strftime("%Y-%m-%dT%H:%M")}),
        ):
            self.client.cookies.set("user_id", make_session_cookie(self.user_a_id))
            self.client.post(path, data=data, follow_redirects=False)

        self.client.cookies.set("user_id", make_session_cookie(duplicate_id))
        response = self.client.get("/?tab=health")
        self.assertNotIn("Ambiguous medicine", response.text)
        self.assertNotIn("Ambiguous visit", response.text)
        with self.TestSessionLocal() as db:
            treatment = db.query(models.ActiveTreatmentCourse).filter_by(medicine_name="Ambiguous medicine").one()
            visit = db.query(models.DoctorAppointment).filter_by(specialty="Ambiguous visit").one()
            self.assertIsNone(treatment.patient_user_id)
            self.assertIsNone(visit.patient_user_id)

    def test_legacy_health_records_remain_family_shared(self):
        with self.TestSessionLocal() as db:
            db.add(models.ActiveTreatmentCourse(
                family_id=self.family_a_id, patient_name="Legacy patient",
                medicine_name="Legacy medicine", dosage="1", interval_hours=6,
                next_dose_at=datetime.now() + timedelta(hours=6),
            ))
            db.commit()
        self.client.cookies.set("user_id", make_session_cookie(self.user_b_id))
        response = self.client.get("/?tab=health")
        self.assertIn("Legacy medicine", response.text)

    def test_health_pushes_target_author_and_named_patient_without_sensitive_payload(self):
        fixed_now = datetime(2026, 12, 15, 10, 30, 0)
        with self.TestSessionLocal() as db:
            db.add(models.ActiveTreatmentCourse(
                family_id=self.family_a_id, created_by_user_id=self.user_a_id,
                patient_user_id=self.user_b_id, patient_name="User B", medicine_name="Confidential medicine",
                dosage="Confidential dosage", interval_hours=8,
                next_dose_at=fixed_now,
            ))
            db.add(models.DoctorAppointment(
                family_id=self.family_a_id, created_by_user_id=self.user_a_id,
                patient_user_id=self.user_b_id, patient_name="User B", specialty="Confidential specialty",
                visit_at=fixed_now.strftime("%Y-%m-%dT%H:%M"),
            ))
            db.commit()

        queued = []
        def capture_queue(db, event_key, user_ids, title, body, url, family_id, category="general"):
            queued.append({
                "event_key": event_key, "user_ids": list(user_ids),
                "title": title, "body": body, "family_id": family_id, "category": category,
            })

        with patch.object(main_module.realtime, "now_msk", return_value=fixed_now), patch.object(
            main_module, "_queue_scheduled_push", side_effect=capture_queue
        ):
            main_module._run_scheduled_push_tick()

        health_pushes = [item for item in queued if item["category"] == "health"]
        self.assertEqual(len(health_pushes), 2)
        for item in health_pushes:
            self.assertEqual(set(item["user_ids"]), {self.user_a_id, self.user_b_id})
            self.assertEqual(item["family_id"], self.family_a_id)
            self.assertNotIn("Confidential", item["title"])
            self.assertNotIn("Confidential", item["body"])
            self.assertNotIn("User B", item["title"])
            self.assertNotIn("User B", item["body"])

    def test_medication_course_builds_meal_aware_schedule_and_requires_confirmation(self):
        from datetime import timedelta
        import json
        start = (main_module.realtime.now_msk().date() + timedelta(days=1)).strftime("%Y-%m-%d")
        response = self.client.post(
            "/health/treatment/add",
            data={
                "patient_name": "User A", "medicine_name": "Test medicine",
                "dosage": "5 ml", "interval_hours": "6", "duration_days": "2",
                "doses_per_day": "3", "meal_relation": "after",
                "breakfast_time": "08:00", "lunch_time": "13:00",
                "dinner_time": "19:00", "start_date": start,
                "reminder_interval_minutes": "15",
            },
            follow_redirects=False,
        )
        self.assertEqual(response.status_code, 303)
        with self.TestSessionLocal() as db:
            course = db.query(models.ActiveTreatmentCourse).filter_by(
                family_id=self.family_a_id, medicine_name="Test medicine"
            ).one()
            schedule = json.loads(course.schedule_json)
            self.assertEqual(len(schedule), 6)
            self.assertTrue(schedule[0].endswith("08:30:00"))
            self.assertTrue(schedule[1].endswith("13:30:00"))
            self.assertTrue(schedule[2].endswith("19:30:00"))
            self.assertEqual(course.reminder_interval_minutes, 15)
            course_id = course.id

        missing_confirmation = self.client.post(
            f"/health/treatment/dose/{course_id}", data={}, follow_redirects=False
        )
        self.assertIn("confirm_required", missing_confirmation.headers.get("location", ""))
        with self.TestSessionLocal() as db:
            course = db.query(models.ActiveTreatmentCourse).filter_by(id=course_id).one()
            self.assertEqual(course.next_dose_index, 0)
            self.assertEqual(json.loads(course.logs_json or "[]"), [])

        early_confirmation = self.client.post(
            f"/health/treatment/dose/{course_id}",
            data={"confirm_dose": "yes"}, follow_redirects=False,
        )
        self.assertIn("dose_not_due", early_confirmation.headers.get("location", ""))
        with self.TestSessionLocal() as db:
            course = db.query(models.ActiveTreatmentCourse).filter_by(id=course_id).one()
            self.assertEqual(course.next_dose_index, 0)
            course.next_dose_at = main_module.realtime.now_msk() - timedelta(minutes=1)
            db.commit()

        confirmed = self.client.post(
            f"/health/treatment/dose/{course_id}",
            data={"confirm_dose": "yes"}, follow_redirects=False,
        )
        self.assertEqual(confirmed.status_code, 303)
        with self.TestSessionLocal() as db:
            course = db.query(models.ActiveTreatmentCourse).filter_by(id=course_id).one()
            self.assertEqual(course.next_dose_index, 1)
            self.assertIsNone(course.pending_dose_at)
            self.assertEqual(json.loads(course.logs_json)[0]["status"], "confirmed")

        duplicate = self.client.post(
            f"/health/treatment/dose/{course_id}",
            data={"confirm_dose": "yes"}, follow_redirects=False,
        )
        self.assertIn("dose_not_due", duplicate.headers.get("location", ""))
        with self.TestSessionLocal() as db:
            course = db.query(models.ActiveTreatmentCourse).filter_by(id=course_id).one()
            self.assertEqual(course.next_dose_index, 1)
            self.assertEqual(len(json.loads(course.logs_json)), 1)

    def test_medication_reminders_repeat_until_dose_is_confirmed(self):
        import json
        from datetime import timedelta
        from unittest.mock import patch

        now = main_module.realtime.now_msk().replace(second=0, microsecond=0)
        with self.TestSessionLocal() as db:
            course = models.ActiveTreatmentCourse(
                family_id=self.family_a_id, created_by_user_id=self.user_a_id,
                patient_user_id=self.user_a_id, patient_name="User A",
                medicine_name="Reminder medicine", dosage="1 tablet",
                interval_hours=24, next_dose_at=now - timedelta(minutes=1),
                schedule_json=json.dumps([(now - timedelta(minutes=1)).strftime("%Y-%m-%dT%H:%M:%S")]),
                next_dose_index=0, reminder_interval_minutes=15,
                pending_dose_at=None, reminder_count=0, is_active=True,
            )
            db.add(course)
            db.commit()
            course_id = course.id

        with patch.object(main_module.realtime, "now_msk", return_value=now), patch.object(
            main_module, "_dispatch_scheduled_pushes", return_value=None
        ):
            main_module._run_scheduled_push_tick()

        with self.TestSessionLocal() as db:
            course = db.query(models.ActiveTreatmentCourse).filter_by(id=course_id).one()
            self.assertEqual(course.reminder_count, 1)
            self.assertEqual(course.pending_dose_at, now + timedelta(minutes=15))
            keys = [row.event_key for row in db.query(models.ScheduledPushDelivery).all()]
            self.assertTrue(any("dose_0_initial" in key for key in keys))

        repeat_at = now + timedelta(minutes=15)
        with patch.object(main_module.realtime, "now_msk", return_value=repeat_at), patch.object(
            main_module, "_dispatch_scheduled_pushes", return_value=None
        ):
            main_module._run_scheduled_push_tick()

        with self.TestSessionLocal() as db:
            course = db.query(models.ActiveTreatmentCourse).filter_by(id=course_id).one()
            self.assertEqual(course.reminder_count, 2)
            self.assertEqual(course.pending_dose_at, repeat_at + timedelta(minutes=15))
            keys = [row.event_key for row in db.query(models.ScheduledPushDelivery).all()]
            self.assertTrue(any("dose_0_repeat_1" in key for key in keys))

    def test_treatment_rejects_non_positive_interval(self):
        response = self.client.post(
            "/health/treatment/add",
            data={"patient_name": "User A", "medicine_name": "Medicine",
                  "dosage": "1 tablet", "interval_hours": "0"},
            follow_redirects=False,
        )
        self.assertEqual(response.status_code, 303)
        with self.TestSessionLocal() as db:
            self.assertEqual(db.query(models.ActiveTreatmentCourse).count(), 0)





    def test_receipt_does_not_delete_unpurchased_selected_items(self):
        with self.TestSessionLocal() as db:
            family = db.query(models.Family).filter_by(id=self.family_a_id).one()
            family.food_fund_budget = 200
            family.food_fund_spent = 0
            bought = models.ShoppingItem(
                family_id=self.family_a_id, name="Bought item",
                is_base_basket=False, is_bought=True, actual_price=100,
            )
            not_bought = models.ShoppingItem(
                family_id=self.family_a_id, name="Not bought item",
                is_base_basket=False, is_bought=False,
            )
            db.add_all([bought, not_bought])
            db.commit()
            bought_id, not_bought_id = bought.id, not_bought.id

        response = self.client.post(
            "/shopping/close_receipt",
            data={"fund_type": "food", "receipt_total": "100",
                  "selected_item_ids": f"{bought_id},{not_bought_id}"},
            follow_redirects=False,
        )
        self.assertEqual(response.status_code, 303)
        with self.TestSessionLocal() as db:
            remaining = db.query(models.ShoppingItem).filter_by(
                id=not_bought_id, family_id=self.family_a_id
            ).one_or_none()
            self.assertIsNotNone(remaining)
            self.assertIsNone(db.query(models.ShoppingItem).filter_by(id=bought_id).one_or_none())
            receipt = db.query(models.PurchaseReceipt).filter_by(family_id=self.family_a_id).one()
            self.assertEqual(receipt.total_amount, 100)

    def test_duplicate_income_and_expense_forms_create_only_one_transaction(self):
        with self.TestSessionLocal() as db:
            family = db.query(models.Family).filter_by(id=self.family_a_id).one()
            family.current_period = "10.12.2026 – 09.01.2027"
            db.commit()

        income_payload = {
            "t_type": "income",
            "category": "Зарплата",
            "amount": "50000",
            "comment": "Основная зарплата",
            "is_salary_contribution": "on",
            "operation_key": "test-income-submit-once",
        }
        first_income = self.client.post(
            "/transaction/add", data=income_payload, follow_redirects=False
        )
        repeated_income = self.client.post(
            "/transaction/add", data=income_payload, follow_redirects=False
        )
        self.assertEqual(first_income.status_code, 303)
        self.assertEqual(repeated_income.status_code, 303)

        expense_payload = {
            "t_type": "expense",
            "category": "Продукты",
            "amount": "2500",
            "comment": "Покупки",
            "operation_key": "test-expense-submit-once",
        }
        first_expense = self.client.post(
            "/transaction/add", data=expense_payload, follow_redirects=False
        )
        repeated_expense = self.client.post(
            "/transaction/add", data=expense_payload, follow_redirects=False
        )
        self.assertEqual(first_expense.status_code, 303)
        self.assertEqual(repeated_expense.status_code, 303)

        with self.TestSessionLocal() as db:
            transactions = db.query(models.Transaction).filter_by(
                family_id=self.family_a_id
            ).all()
            self.assertEqual(len(transactions), 2)
            income = [tx for tx in transactions if tx.type == "income"]
            expense = [tx for tx in transactions if tx.type == "expense"]
            self.assertEqual(len(income), 1)
            self.assertEqual(len(expense), 1)
            self.assertEqual(income[0].amount, 50000)
            self.assertTrue(income[0].is_salary_contribution)
            self.assertEqual(expense[0].amount, 2500)

    def test_transaction_rejects_non_finite_amount(self):
        response = self.client.post(
            "/transaction/add",
            data={"t_type": "expense", "category": "Food",
                  "amount": "nan", "comment": "invalid"},
            follow_redirects=False,
        )
        self.assertEqual(response.status_code, 303)
        with self.TestSessionLocal() as db:
            self.assertEqual(
                db.query(models.Transaction).filter_by(family_id=self.family_a_id).count(),
                0,
            )

    def test_transaction_rejects_unknown_type(self):
        response = self.client.post(
            "/transaction/add",
            data={"t_type": "transfer", "category": "Food",
                  "amount": "100", "comment": "invalid"},
            follow_redirects=False,
        )
        self.assertEqual(response.status_code, 303)
        with self.TestSessionLocal() as db:
            self.assertEqual(
                db.query(models.Transaction).filter_by(family_id=self.family_a_id).count(),
                0,
            )




    def test_transaction_edit_rejects_overlong_category_and_comment(self):
        with self.TestSessionLocal() as db:
            tx = models.Transaction(
                family_id=self.family_a_id, user_id=self.user_a_id,
                author_name="User A", type="expense", category="Продукты",
                amount=1200, comment="Покупки", is_personal=False,
            )
            db.add(tx)
            db.commit()
            tx_id = tx.id

        response = self.client.post(
            f"/transaction/edit/{tx_id}",
            data={"category": "X" * 121, "amount": "1500",
                  "comment": "Слишком длинная категория",
                  "operation_key": "reject-long-transaction-edit"},
            follow_redirects=False,
        )
        self.assertEqual(response.status_code, 303)
        with self.TestSessionLocal() as db:
            tx = db.query(models.Transaction).filter_by(id=tx_id).one()
            self.assertEqual(tx.category, "Продукты")
            self.assertEqual(tx.amount, 1200)
    def test_transaction_edit_corrects_amount_without_changing_history_metadata(self):
        original_created = datetime(2026, 12, 1, 10, 30)
        with self.TestSessionLocal() as db:
            tx = models.Transaction(
                family_id=self.family_a_id, user_id=self.user_a_id,
                author_name="User A", type="income", category="Salary",
                amount=50000, comment="December salary",
                is_personal=False, is_salary_contribution=True,
                period_label="10.11.2026 – 09.12.2026",
                is_archived=True, created_at=original_created,
            )
            db.add(tx)
            db.commit()
            tx_id = tx.id

        response = self.client.post(
            f"/transaction/edit/{tx_id}",
            data={
                "category": "Зарплата",
                "amount": "52000",
                "comment": "Исправленная сумма",
                "operation_key": "test-edit-archived-transaction",
                "b_mode": "shared",
                "edit_period": "10.11.2026 – 09.12.2026",
            },
            follow_redirects=False,
        )
        self.assertEqual(response.status_code, 303)
        self.assertIn("edit_period=", response.headers["location"])
        with self.TestSessionLocal() as db:
            tx = db.query(models.Transaction).filter_by(id=tx_id).one()
            self.assertEqual(tx.amount, 52000)
            self.assertEqual(tx.category, "Зарплата")
            self.assertEqual(tx.comment, "Исправленная сумма")
            self.assertEqual(tx.type, "income")
            self.assertTrue(tx.is_salary_contribution)
            self.assertTrue(tx.is_archived)
            self.assertEqual(tx.period_label, "10.11.2026 – 09.12.2026")
            self.assertEqual(tx.author_name, "User A")
            self.assertEqual(tx.created_at, original_created)

    def test_another_member_cannot_edit_private_transaction(self):
        with self.TestSessionLocal() as db:
            tx = models.Transaction(
                family_id=self.family_a_id, user_id=self.user_a_id,
                author_name="User A", type="expense", category="Private",
                amount=250, is_personal=True, period_label="current",
            )
            db.add(tx)
            db.commit()
            tx_id = tx.id

        self.client.cookies.set("user_id", make_session_cookie(self.user_b_id))
        response = self.client.post(
            f"/transaction/edit/{tx_id}",
            data={
                "category": "Changed", "amount": "999",
                "comment": "Not allowed", "operation_key": "private-edit-attempt",
            },
            follow_redirects=False,
        )
        self.assertEqual(response.status_code, 303)
        with self.TestSessionLocal() as db:
            tx = db.query(models.Transaction).filter_by(id=tx_id).one()
            self.assertEqual(tx.category, "Private")
            self.assertEqual(tx.amount, 250)

    def test_transaction_edit_rejects_another_family_transaction(self):
        with self.TestSessionLocal() as db:
            tx = models.Transaction(
                family_id=self.family_b_id, user_id=self.user_foreign_id,
                author_name="Foreign User", type="expense", category="Other",
                amount=700, is_personal=False, period_label="current",
            )
            db.add(tx)
            db.commit()
            tx_id = tx.id

        response = self.client.post(
            f"/transaction/edit/{tx_id}",
            data={
                "category": "Hijack", "amount": "1",
                "operation_key": "foreign-edit-attempt",
            },
            follow_redirects=False,
        )
        self.assertEqual(response.status_code, 303)
        with self.TestSessionLocal() as db:
            tx = db.query(models.Transaction).filter_by(id=tx_id).one()
            self.assertEqual(tx.category, "Other")
            self.assertEqual(tx.amount, 700)

    def test_transaction_delete_keeps_valid_mode_and_encodes_archive_period(self):
        with self.TestSessionLocal() as db:
            tx = models.Transaction(
                family_id=self.family_a_id, user_id=self.user_a_id,
                author_name="User A", type="expense", category="Food",
                amount=300, is_personal=False, period_label="01.12.2026 – 31.12.2026",
            )
            db.add(tx)
            db.commit()
            tx_id = tx.id

        response = self.client.post(
            f"/transaction/delete/{tx_id}",
            data={"b_mode": "//example.com", "edit_period": "01.12.2026 – 31.12.2026"},
            follow_redirects=False,
        )
        self.assertEqual(response.status_code, 303)
        self.assertTrue(response.headers["location"].startswith("/?tab=budget&b_mode=shared&edit_period="))
        with self.TestSessionLocal() as db:
            self.assertIsNone(db.query(models.Transaction).filter_by(id=tx_id).one_or_none())
    def test_owner_can_delete_own_personal_transaction(self):
        with self.TestSessionLocal() as db:
            transaction = models.Transaction(
                family_id=self.family_a_id, user_id=self.user_a_id,
                author_name="User A", type="expense", category="Personal",
                amount=250, is_personal=True, period_label="test",
            )
            db.add(transaction)
            db.commit()
            transaction_id = transaction.id

        response = self.client.post(
            f"/transaction/delete/{transaction_id}",
            data={"b_mode": "personal"},
            follow_redirects=False,
        )
        self.assertEqual(response.status_code, 303)
        with self.TestSessionLocal() as db:
            self.assertIsNone(
                db.query(models.Transaction).filter_by(id=transaction_id).one_or_none()
            )
    def test_personal_transaction_cannot_be_deleted_by_another_family_member(self):
        with self.TestSessionLocal() as db:
            transaction = models.Transaction(
                family_id=self.family_a_id, user_id=self.user_a_id,
                author_name="User A", type="expense", category="Personal",
                amount=250, is_personal=True, period_label="test",
            )
            db.add(transaction)
            db.commit()
            transaction_id = transaction.id

        self.client.cookies.set("user_id", make_session_cookie(self.user_b_id))
        response = self.client.post(
            f"/transaction/delete/{transaction_id}",
            data={"b_mode": "shared"},
            follow_redirects=False,
        )
        self.assertEqual(response.status_code, 303)
        with self.TestSessionLocal() as db:
            transaction = db.query(models.Transaction).filter_by(id=transaction_id).one_or_none()
            self.assertIsNotNone(transaction)
            self.assertEqual(transaction.amount, 250)

    def test_shared_budget_cannot_be_distributed_into_private_savings_bank(self):
        with self.TestSessionLocal() as db:
            family = db.query(models.Family).filter_by(id=self.family_a_id).one()
            family.current_period = "10.12.2026 – 09.01.2027"
            db.add(models.Transaction(
                family_id=self.family_a_id, user_id=self.user_a_id,
                author_name="User A", type="income", category="Salary",
                amount=1000, is_personal=False, period_label=family.current_period,
                is_archived=False,
            ))
            bank = models.PiggyBank(
                family_id=self.family_a_id, owner_id=self.user_a_id,
                name="Private reserve", current_amount=100, is_shared=False,
            )
            db.add(bank)
            db.commit()
            bank_id = bank.id

        response = self.client.post("/piggy/distribute_custom", data={
            "b_mode": "shared", f"amt_{bank_id}": "200",
            "operation_key": "shared-to-private-scope",
        }, follow_redirects=False)
        self.assertEqual(response.status_code, 303)
        self.assertIn("err=bank_scope_mismatch", response.headers.get("location", ""))
        with self.TestSessionLocal() as db:
            bank = db.query(models.PiggyBank).filter_by(id=bank_id).one()
            self.assertEqual(bank.current_amount, 100)
            self.assertEqual(db.query(models.PiggyBankOperation).filter_by(bank_id=bank_id).count(), 0)
            self.assertEqual(db.query(models.Transaction).filter_by(
                family_id=self.family_a_id, category="Накопления"
            ).count(), 0)

    def test_personal_budget_cannot_be_distributed_into_shared_savings_bank(self):
        with self.TestSessionLocal() as db:
            family = db.query(models.Family).filter_by(id=self.family_a_id).one()
            family.current_period = "10.12.2026 – 09.01.2027"
            db.add(models.Transaction(
                family_id=self.family_a_id, user_id=self.user_a_id,
                author_name="User A", type="income", category="Personal income",
                amount=1000, is_personal=True, period_label=family.current_period,
                is_archived=False,
            ))
            bank = models.PiggyBank(
                family_id=self.family_a_id, owner_id=self.user_a_id,
                name="Shared reserve", current_amount=100, is_shared=True,
            )
            db.add(bank)
            db.commit()
            bank_id = bank.id

        response = self.client.post("/piggy/distribute_custom", data={
            "b_mode": "personal", f"amt_{bank_id}": "200",
            "operation_key": "personal-to-shared-scope",
        }, follow_redirects=False)
        self.assertEqual(response.status_code, 303)
        self.assertIn("err=bank_scope_mismatch", response.headers.get("location", ""))
        with self.TestSessionLocal() as db:
            bank = db.query(models.PiggyBank).filter_by(id=bank_id).one()
            self.assertEqual(bank.current_amount, 100)
            self.assertEqual(db.query(models.PiggyBankOperation).filter_by(bank_id=bank_id).count(), 0)
            self.assertEqual(db.query(models.Transaction).filter_by(
                family_id=self.family_a_id, category="Накопления"
            ).count(), 0)

    def test_savings_visibility_cannot_change_after_balance_or_history_exists(self):
        with self.TestSessionLocal() as db:
            bank = models.PiggyBank(
                family_id=self.family_a_id, owner_id=self.user_a_id,
                name="Private savings", current_amount=100, is_shared=False,
            )
            db.add(bank)
            db.flush()
            db.add(models.PiggyBankOperation(
                family_id=self.family_a_id, bank_id=bank.id, user_id=self.user_a_id,
                operation_type="deposit", amount=100, balance_after=100,
                comment="Private deposit",
            ))
            db.commit()
            bank_id = bank.id

        response = self.client.post(f"/piggy/toggle_share/{bank_id}", follow_redirects=False)
        self.assertEqual(response.status_code, 303)
        self.assertIn("piggy_error=scope_locked", response.headers.get("location", ""))
        with self.TestSessionLocal() as db:
            bank = db.query(models.PiggyBank).filter_by(id=bank_id).one()
            self.assertFalse(bank.is_shared)
            self.assertEqual(bank.current_amount, 100)
            self.assertEqual(db.query(models.PiggyBankOperation).filter_by(bank_id=bank_id).count(), 1)

    def test_empty_savings_bank_without_history_can_change_visibility(self):
        with self.TestSessionLocal() as db:
            bank = models.PiggyBank(
                family_id=self.family_a_id, owner_id=self.user_a_id,
                name="Empty savings", current_amount=0, is_shared=False,
            )
            db.add(bank)
            db.commit()
            bank_id = bank.id

        response = self.client.post(f"/piggy/toggle_share/{bank_id}", follow_redirects=False)
        self.assertEqual(response.status_code, 303)
        with self.TestSessionLocal() as db:
            bank = db.query(models.PiggyBank).filter_by(id=bank_id).one()
            self.assertTrue(bank.is_shared)

    def test_private_savings_bank_cannot_be_modified_by_another_family_member(self):
        with self.TestSessionLocal() as db:
            bank = models.PiggyBank(
                family_id=self.family_a_id, owner_id=self.user_a_id,
                name="Private savings", current_amount=100,
                target_amount=1000, is_shared=False,
            )
            db.add(bank)
            db.commit()
            bank_id = bank.id

        self.client.cookies.set("user_id", make_session_cookie(self.user_b_id))
        self.client.post(
            f"/piggy/adjust/{bank_id}",
            data={"action": "add", "amount": "200"},
            follow_redirects=False,
        )
        self.client.post(
            f"/piggy/edit/{bank_id}",
            data={"name": "Changed", "target_amount": "2000", "months_to_goal": "2"},
            follow_redirects=False,
        )
        self.client.post(
            "/piggy/distribute_custom",
            data={f"amt_{bank_id}": "500"},
            follow_redirects=False,
        )
        self.client.post(f"/piggy/delete/{bank_id}", follow_redirects=False)

        with self.TestSessionLocal() as db:
            bank = db.query(models.PiggyBank).filter_by(id=bank_id).one_or_none()
            self.assertIsNotNone(bank)
            self.assertEqual(bank.name, "Private savings")
            self.assertEqual(bank.current_amount, 100)
            self.assertEqual(bank.target_amount, 1000)

    def test_private_mandatory_payment_cannot_be_paid_by_another_family_member(self):
        with self.TestSessionLocal() as db:
            payment = models.MandatoryPayment(
                family_id=self.family_a_id, owner_id=self.user_a_id,
                title="Personal bill", default_amount=500,
                is_shared=False, is_paid_this_month=False,
            )
            db.add(payment)
            db.commit()
            payment_id = payment.id

        self.client.cookies.set("user_id", make_session_cookie(self.user_b_id))
        response = self.client.post(
            f"/mandatory/pay/{payment_id}",
            data={"actual_amount": "500"},
            follow_redirects=False,
        )
        self.assertEqual(response.status_code, 303)
        with self.TestSessionLocal() as db:
            payment = db.query(models.MandatoryPayment).filter_by(id=payment_id).one()
            self.assertFalse(payment.is_paid_this_month)
            self.assertEqual(
                db.query(models.Transaction).filter_by(family_id=self.family_a_id).count(),
                0,
            )

    def test_private_mandatory_payment_cannot_be_edited_or_deleted_by_another_member(self):
        with self.TestSessionLocal() as db:
            payment = models.MandatoryPayment(
                family_id=self.family_a_id, owner_id=self.user_a_id,
                title="Private rent", default_amount=700,
                is_shared=False, is_paid_this_month=False,
            )
            db.add(payment)
            db.commit()
            payment_id = payment.id

        self.client.cookies.set("user_id", make_session_cookie(self.user_b_id))
        edit_response = self.client.post(
            f"/mandatory/edit/{payment_id}",
            data={"title": "Changed by another member", "default_amount": "1", "b_mode": "personal"},
            follow_redirects=False,
        )
        self.assertEqual(edit_response.status_code, 303)
        self.assertIn("b_mode=personal", edit_response.headers["location"])

        delete_response = self.client.post(
            f"/mandatory/delete/{payment_id}",
            data={"b_mode": "personal"},
            follow_redirects=False,
        )
        self.assertEqual(delete_response.status_code, 303)
        self.assertIn("b_mode=personal", delete_response.headers["location"])

        with self.TestSessionLocal() as db:
            payment = db.query(models.MandatoryPayment).filter_by(id=payment_id).one()
            self.assertEqual(payment.title, "Private rent")
            self.assertEqual(payment.default_amount, 700)
            self.assertFalse(payment.is_paid_this_month)

    def test_private_mandatory_payment_cannot_be_managed_by_another_member(self):
        with self.TestSessionLocal() as db:
            payment = models.MandatoryPayment(
                family_id=self.family_a_id, owner_id=self.user_b_id,
                title="User B private bill", default_amount=700,
                is_shared=False, is_paid_this_month=False,
            )
            db.add(payment)
            db.commit()
            payment_id = payment.id

        # User A must not pay, edit, or delete another member's private record.
        pay = self.client.post(
            f"/mandatory/pay/{payment_id}",
            data={"actual_amount": "700", "b_mode": "personal"},
            follow_redirects=False,
        )
        edit = self.client.post(
            f"/mandatory/edit/{payment_id}",
            data={"title": "Hijacked bill", "default_amount": "1", "b_mode": "personal"},
            follow_redirects=False,
        )
        delete = self.client.post(
            f"/mandatory/delete/{payment_id}",
            data={"b_mode": "personal"},
            follow_redirects=False,
        )
        for response in (pay, edit, delete):
            self.assertEqual(response.status_code, 303)

        with self.TestSessionLocal() as db:
            saved = db.query(models.MandatoryPayment).filter_by(id=payment_id).one()
            self.assertEqual(saved.owner_id, self.user_b_id)
            self.assertEqual(saved.title, "User B private bill")
            self.assertEqual(saved.default_amount, 700)
            self.assertFalse(saved.is_paid_this_month)
            self.assertEqual(db.query(models.Transaction).filter_by(
                family_id=self.family_a_id, category="Обязательный платеж",
            ).count(), 0)

    def test_private_mandatory_payment_is_recorded_as_personal_expense(self):
        with self.TestSessionLocal() as db:
            payment = models.MandatoryPayment(
                family_id=self.family_a_id,
                owner_id=self.user_a_id,
                title="Personal subscription",
                default_amount=450.0,
                remember_amount=True,
                is_paid_this_month=False,
                is_shared=False,
            )
            db.add(payment)
            db.commit()
            payment_id = payment.id

        response = self.client.post(
            f"/mandatory/pay/{payment_id}",
            data={"actual_amount": "475", "b_mode": "personal"},
            follow_redirects=False,
        )
        self.assertEqual(response.status_code, 303)
        with self.TestSessionLocal() as db:
            transaction = db.query(models.Transaction).filter_by(
                family_id=self.family_a_id,
                category="Обязательный платеж",
                comment="Personal subscription",
            ).one()
            self.assertTrue(transaction.is_personal)
            self.assertEqual(transaction.user_id, self.user_a_id)
            self.assertEqual(transaction.amount, 475.0)

    def test_mandatory_payment_cannot_be_paid_from_the_wrong_budget_mode(self):
        with self.TestSessionLocal() as db:
            private_payment = models.MandatoryPayment(
                family_id=self.family_a_id, owner_id=self.user_a_id,
                title="Private utility", default_amount=300,
                is_paid_this_month=False, is_shared=False,
            )
            shared_payment = models.MandatoryPayment(
                family_id=self.family_a_id, owner_id=self.user_a_id,
                title="Shared utility", default_amount=600,
                is_paid_this_month=False, is_shared=True,
            )
            db.add_all([private_payment, shared_payment])
            db.commit()
            private_id, shared_id = private_payment.id, shared_payment.id

        private_from_shared = self.client.post(
            f"/mandatory/pay/{private_id}",
            data={"actual_amount": "300", "b_mode": "shared"},
            follow_redirects=False,
        )
        shared_from_personal = self.client.post(
            f"/mandatory/pay/{shared_id}",
            data={"actual_amount": "600", "b_mode": "personal"},
            follow_redirects=False,
        )
        self.assertIn("b_mode=personal", private_from_shared.headers["location"])
        self.assertIn("b_mode=shared", shared_from_personal.headers["location"])

        with self.TestSessionLocal() as db:
            self.assertEqual(
                db.query(models.Transaction).filter_by(
                    family_id=self.family_a_id,
                    category="Обязательный платеж",
                ).count(),
                0,
            )
            self.assertFalse(db.query(models.MandatoryPayment).filter_by(id=private_id).one().is_paid_this_month)
            self.assertFalse(db.query(models.MandatoryPayment).filter_by(id=shared_id).one().is_paid_this_month)

    def test_mandatory_payment_list_matches_selected_budget_mode(self):
        with self.TestSessionLocal() as db:
            db.add_all([
                models.MandatoryPayment(
                    family_id=self.family_a_id, owner_id=self.user_a_id,
                    title="Private loan payment", default_amount=500,
                    is_shared=False,
                ),
                models.MandatoryPayment(
                    family_id=self.family_a_id, owner_id=self.user_a_id,
                    title="Shared internet payment", default_amount=900,
                    is_shared=True,
                ),
            ])
            db.commit()

        shared_response = self.client.get("/?tab=budget&b_mode=shared")
        self.assertEqual(shared_response.status_code, 200)
        self.assertIn("Shared internet payment", shared_response.text)
        self.assertNotIn("Private loan payment", shared_response.text)

        personal_response = self.client.get("/?tab=budget&b_mode=personal")
        self.assertEqual(personal_response.status_code, 200)
        self.assertIn("Private loan payment", personal_response.text)
        self.assertNotIn("Shared internet payment", personal_response.text)

    def test_shared_mandatory_payment_is_recorded_as_shared_expense(self):
        with self.TestSessionLocal() as db:
            payment = models.MandatoryPayment(
                family_id=self.family_a_id,
                owner_id=self.user_a_id,
                title="Family internet",
                default_amount=900.0,
                remember_amount=False,
                is_paid_this_month=False,
                is_shared=True,
            )
            db.add(payment)
            db.commit()
            payment_id = payment.id

        response = self.client.post(
            f"/mandatory/pay/{payment_id}",
            data={"actual_amount": "950"},
            follow_redirects=False,
        )
        self.assertEqual(response.status_code, 303)
        with self.TestSessionLocal() as db:
            transaction = db.query(models.Transaction).filter_by(
                family_id=self.family_a_id,
                category="Обязательный платеж",
                comment="Family internet",
            ).one()
            self.assertFalse(transaction.is_personal)
            self.assertEqual(transaction.user_id, self.user_a_id)
            self.assertEqual(transaction.amount, 950.0)

    def test_mandatory_payment_cannot_be_charged_twice_in_one_month(self):
        with self.TestSessionLocal() as db:
            payment = models.MandatoryPayment(
                family_id=self.family_a_id, owner_id=self.user_a_id,
                title="Internet", default_amount=1000,
                is_paid_this_month=True, remember_amount=True,
            )
            db.add(payment)
            db.commit()
            payment_id = payment.id

        response = self.client.post(
            f"/mandatory/pay/{payment_id}",
            data={"actual_amount": "1200"},
            follow_redirects=False,
        )
        self.assertEqual(response.status_code, 303)
        with self.TestSessionLocal() as db:
            self.assertEqual(
                db.query(models.Transaction).filter_by(
                    family_id=self.family_a_id,
                    category="Обязательный платеж",
                    comment="Internet",
                ).count(),
                0,
            )
            payment = db.query(models.MandatoryPayment).filter_by(id=payment_id).one()
            self.assertEqual(payment.default_amount, 1000)

    def test_direct_chat_cannot_be_created_with_user_from_another_family(self):
        response = self.client.post(
            "/chat/room/create",
            data={"chat_type": "direct", "target_user_id": str(self.user_foreign_id)},
            follow_redirects=False,
        )
        self.assertEqual(response.status_code, 303)
        with self.TestSessionLocal() as db:
            self.assertEqual(
                db.query(models.ChatRoom).filter(
                    models.ChatRoom.family_id == self.family_a_id,
                    models.ChatRoom.chat_type == "direct",
                ).count(),
                0,
            )

    def test_direct_chat_can_be_created_with_user_from_same_family(self):
        response = self.client.post(
            "/chat/room/create",
            data={"chat_type": "direct", "target_user_id": str(self.user_b_id)},
            follow_redirects=False,
        )
        self.assertEqual(response.status_code, 303)
        with self.TestSessionLocal() as db:
            room = db.query(models.ChatRoom).filter(
                models.ChatRoom.family_id == self.family_a_id,
                models.ChatRoom.chat_type == "direct",
            ).one()
            self.assertEqual(
                set(room.member_ids.split(",")),
                {str(self.user_a_id), str(self.user_b_id)},
            )

    def test_mealplan_clear_and_dated_delete_are_scoped_to_current_family(self):
        with self.TestSessionLocal() as db:
            weekly = models.WeeklyMealPlan(
                family_id=self.family_a_id, day_index=2,
                meal_type="dinner", custom_title="Pasta",
            )
            own_dated = models.DatedMealPlan(
                family_id=self.family_a_id, plan_date="2099-01-02",
                meal_type="dinner", custom_title="Own plan",
            )
            foreign_dated = models.DatedMealPlan(
                family_id=self.family_b_id, plan_date="2099-01-03",
                meal_type="dinner", custom_title="Foreign plan",
            )
            db.add_all([weekly, own_dated, foreign_dated])
            db.commit()
            own_id, foreign_id = own_dated.id, foreign_dated.id

        cleared = self.client.post(
            "/mealplan/clear",
            data={"day_index": "2", "meal_type": "dinner"},
            follow_redirects=False,
        )
        self.assertEqual(cleared.status_code, 303)
        removed = self.client.post(f"/mealplan/date/delete/{own_id}", follow_redirects=False)
        self.assertEqual(removed.status_code, 303)
        self.client.post(f"/mealplan/date/delete/{foreign_id}", follow_redirects=False)

        with self.TestSessionLocal() as db:
            self.assertEqual(
                db.query(models.WeeklyMealPlan).filter_by(
                    family_id=self.family_a_id, day_index=2, meal_type="dinner"
                ).count(), 0,
            )
            self.assertEqual(db.query(models.DatedMealPlan).filter_by(id=own_id).count(), 0)
            self.assertEqual(db.query(models.DatedMealPlan).filter_by(id=foreign_id).count(), 1)

    def test_dated_mealplan_edit_updates_owned_plan(self):
        current_week_start = realtime.now_msk().date() - timedelta(days=realtime.now_msk().date().weekday())
        old_date = (current_week_start + timedelta(days=1)).strftime("%Y-%m-%d")
        new_date = (current_week_start + timedelta(days=3)).strftime("%Y-%m-%d")
        with self.TestSessionLocal() as db:
            plan = models.DatedMealPlan(
                family_id=self.family_a_id, plan_date=old_date,
                meal_type="dinner", custom_title="Old dinner",
            )
            db.add(plan)
            db.commit()
            plan_id = plan.id

        response = self.client.post(
            "/mealplan/date/set",
            data={
                "plan_id": str(plan_id), "plan_date": new_date,
                "meal_type": "lunch", "recipe_id": "0",
                "custom_title": "Updated lunch",
            },
            follow_redirects=False,
        )
        self.assertEqual(response.status_code, 303)
        with self.TestSessionLocal() as db:
            updated = db.query(models.DatedMealPlan).filter_by(id=plan_id).one()
            self.assertEqual(updated.plan_date, new_date)
            self.assertEqual(updated.meal_type, "lunch")
            self.assertEqual(updated.custom_title, "Updated lunch")

    def test_weekly_meal_can_be_moved_to_a_specific_date(self):
        target_date = (
            realtime.now_msk().date()
            - timedelta(days=realtime.now_msk().date().weekday())
            + timedelta(days=5)
        ).strftime("%Y-%m-%d")
        with self.TestSessionLocal() as db:
            recipe = models.Recipe(
                family_id=self.family_a_id, owner_id=self.user_a_id,
                category="Dinner", title="Moveable dinner",
                ingredients="Rice, Chicken", instructions="", is_shared=True,
            )
            db.add(recipe)
            db.flush()
            source = models.WeeklyMealPlan(
                family_id=self.family_a_id, day_index=2,
                meal_type="dinner", recipe_id=recipe.id,
            )
            db.add(source)
            db.commit()
            source_id, recipe_id = source.id, recipe.id

        response = self.client.post(
            "/mealplan/move_to_date",
            data={"source_day": "2", "source_meal": "dinner", "target_date": target_date},
            follow_redirects=False,
        )
        self.assertEqual(response.status_code, 303)
        self.assertIn("meal_week=", response.headers.get("location", ""))
        with self.TestSessionLocal() as db:
            self.assertEqual(db.query(models.WeeklyMealPlan).filter_by(id=source_id).count(), 0)
            moved = db.query(models.DatedMealPlan).filter_by(
                family_id=self.family_a_id, plan_date=target_date, meal_type="dinner"
            ).one()
            self.assertEqual(moved.recipe_id, recipe_id)

    def test_weekly_meal_move_to_occupied_date_keeps_both_records_unchanged(self):
        current_week_start = realtime.now_msk().date() - timedelta(days=realtime.now_msk().date().weekday())
        target_date = (current_week_start + timedelta(days=5)).strftime("%Y-%m-%d")
        with self.TestSessionLocal() as db:
            source = models.WeeklyMealPlan(
                family_id=self.family_a_id, day_index=1,
                meal_type="lunch", custom_title="Source lunch",
            )
            occupied = models.DatedMealPlan(
                family_id=self.family_a_id, plan_date=target_date,
                meal_type="lunch", custom_title="Existing lunch",
            )
            db.add_all([source, occupied])
            db.commit()
            source_id, occupied_id = source.id, occupied.id

        self.client.post(
            "/mealplan/move_to_date",
            data={"source_day": "1", "source_meal": "lunch", "target_date": target_date},
            follow_redirects=False,
        )
        with self.TestSessionLocal() as db:
            self.assertEqual(db.query(models.WeeklyMealPlan).filter_by(id=source_id).one().custom_title, "Source lunch")
            self.assertEqual(db.query(models.DatedMealPlan).filter_by(id=occupied_id).one().custom_title, "Existing lunch")
            self.assertEqual(db.query(models.DatedMealPlan).filter_by(
                family_id=self.family_a_id, plan_date=target_date, meal_type="lunch"
            ).count(), 1)

    def test_dated_mealplan_rejects_dates_outside_visible_horizon(self):
        current_week_start = realtime.now_msk().date() - timedelta(days=realtime.now_msk().date().weekday())
        invalid_dates = [
            (current_week_start - timedelta(days=1)).strftime("%Y-%m-%d"),
            (current_week_start + timedelta(days=371)).strftime("%Y-%m-%d"),
        ]
        for invalid_date in invalid_dates:
            response = self.client.post(
                "/mealplan/date/set",
                data={
                    "plan_date": invalid_date, "meal_type": "dinner",
                    "recipe_id": "0", "custom_title": "Out of range",
                },
                follow_redirects=False,
            )
            self.assertEqual(response.status_code, 303)
        with self.TestSessionLocal() as db:
            self.assertEqual(
                db.query(models.DatedMealPlan).filter_by(family_id=self.family_a_id).count(),
                0,
            )

    def test_dated_mealplan_edit_rejects_foreign_plan_and_occupied_slot(self):
        current_week_start = realtime.now_msk().date() - timedelta(days=realtime.now_msk().date().weekday())
        own_date = (current_week_start + timedelta(days=1)).strftime("%Y-%m-%d")
        occupied_date = (current_week_start + timedelta(days=2)).strftime("%Y-%m-%d")
        foreign_date = (current_week_start + timedelta(days=3)).strftime("%Y-%m-%d")
        with self.TestSessionLocal() as db:
            own = models.DatedMealPlan(
                family_id=self.family_a_id, plan_date=own_date,
                meal_type="dinner", custom_title="Own",
            )
            occupied = models.DatedMealPlan(
                family_id=self.family_a_id, plan_date=occupied_date,
                meal_type="lunch", custom_title="Occupied",
            )
            foreign = models.DatedMealPlan(
                family_id=self.family_b_id, plan_date=foreign_date,
                meal_type="dinner", custom_title="Foreign",
            )
            db.add_all([own, occupied, foreign])
            db.commit()
            own_id, foreign_id = own.id, foreign.id

        self.client.post(
            "/mealplan/date/set",
            data={
                "plan_id": str(own_id), "plan_date": occupied_date,
                "meal_type": "lunch", "recipe_id": "0", "custom_title": "Overwrite",
            },
            follow_redirects=False,
        )
        self.client.post(
            "/mealplan/date/set",
            data={
                "plan_id": str(foreign_id),
                "plan_date": (current_week_start + timedelta(days=4)).strftime("%Y-%m-%d"),
                "meal_type": "dinner", "recipe_id": "0", "custom_title": "Hijack",
            },
            follow_redirects=False,
        )
        with self.TestSessionLocal() as db:
            self.assertEqual(db.query(models.DatedMealPlan).filter_by(id=own_id).one().custom_title, "Own")
            self.assertEqual(db.query(models.DatedMealPlan).filter_by(id=foreign_id).one().custom_title, "Foreign")
            self.assertEqual(db.query(models.DatedMealPlan).filter_by(
                family_id=self.family_a_id, plan_date=occupied_date, meal_type="lunch"
            ).one().custom_title, "Occupied")

    def test_weekly_mealplan_move_preserves_source_when_target_is_occupied(self):
        with self.TestSessionLocal() as db:
            source = models.WeeklyMealPlan(
                family_id=self.family_a_id, day_index=0,
                meal_type="dinner", custom_title="Pasta",
            )
            target = models.WeeklyMealPlan(
                family_id=self.family_a_id, day_index=1,
                meal_type="dinner", custom_title="Soup",
            )
            db.add_all([source, target])
            db.commit()
            source_id, target_id = source.id, target.id

        response = self.client.post(
            "/mealplan/move",
            data={
                "source_day": "0", "source_meal": "dinner",
                "target_day": "1", "target_meal": "dinner",
            },
            follow_redirects=False,
        )
        self.assertEqual(response.status_code, 303)
        with self.TestSessionLocal() as db:
            self.assertEqual(db.query(models.WeeklyMealPlan).filter_by(id=source_id).one().custom_title, "Pasta")
            self.assertEqual(db.query(models.WeeklyMealPlan).filter_by(id=target_id).one().custom_title, "Soup")

    def test_weekly_mealplan_move_transfers_recipe_to_empty_slot(self):
        with self.TestSessionLocal() as db:
            source = models.WeeklyMealPlan(
                family_id=self.family_a_id, day_index=0,
                meal_type="lunch", custom_title="Овощной суп",
            )
            db.add(source)
            db.commit()

        response = self.client.post(
            "/mealplan/move",
            data={
                "source_day": "0", "source_meal": "lunch",
                "target_day": "3", "target_meal": "dinner",
            },
            follow_redirects=False,
        )
        self.assertEqual(response.status_code, 303)
        with self.TestSessionLocal() as db:
            self.assertEqual(
                db.query(models.WeeklyMealPlan).filter_by(
                    family_id=self.family_a_id, day_index=0, meal_type="lunch"
                ).count(), 0,
            )
            moved = db.query(models.WeeklyMealPlan).filter_by(
                family_id=self.family_a_id, day_index=3, meal_type="dinner"
            ).one()
            self.assertEqual(moved.custom_title, "Овощной суп")

    def test_weekly_mealplan_move_does_not_access_another_family(self):
        with self.TestSessionLocal() as db:
            foreign = models.WeeklyMealPlan(
                family_id=self.family_b_id, day_index=0,
                meal_type="dinner", custom_title="Чужое блюдо",
            )
            db.add(foreign)
            db.commit()
            foreign_id = foreign.id

        self.client.post(
            "/mealplan/move",
            data={
                "source_day": "0", "source_meal": "dinner",
                "target_day": "2", "target_meal": "lunch",
            },
            follow_redirects=False,
        )
        with self.TestSessionLocal() as db:
            self.assertEqual(db.query(models.WeeklyMealPlan).filter_by(id=foreign_id).one().custom_title, "Чужое блюдо")
            self.assertEqual(db.query(models.WeeklyMealPlan).filter_by(
                family_id=self.family_a_id, day_index=2, meal_type="lunch"
            ).count(), 0)

    def test_weekly_mealplan_rejects_recipe_from_another_family(self):
        with self.TestSessionLocal() as db:
            recipe = models.Recipe(
                family_id=self.family_b_id, owner_id=self.user_foreign_id,
                category="Dinner", title="Foreign recipe",
                ingredients="Ingredient", instructions="", is_shared=True,
            )
            db.add(recipe)
            db.commit()
            recipe_id = recipe.id

        response = self.client.post(
            "/mealplan/set",
            data={"day_index": "0", "meal_type": "dinner",
                  "recipe_id": str(recipe_id), "custom_title": ""},
            follow_redirects=False,
        )
        self.assertEqual(response.status_code, 303)
        with self.TestSessionLocal() as db:
            self.assertEqual(
                db.query(models.WeeklyMealPlan).filter_by(family_id=self.family_a_id).count(),
                0,
            )

    def test_recipe_ingredients_add_to_cart_without_duplicates(self):
        with self.TestSessionLocal() as db:
            db.add(models.ShoppingItem(
                family_id=self.family_a_id, name="Молоко",
                store_name="Пятёрочка", is_bought=False,
            ))
            db.add(models.ShoppingItem(
                family_id=self.family_a_id, name="Хлеб",
                store_name="Любой", is_bought=True,
            ))
            db.commit()

        response = self.client.post(
            "/recipe/to_cart_selected",
            data={"selected_items": ["  молоко  ", "Сыр", " сыр ", "Яйца", "Яйца", ""]},
            follow_redirects=False,
        )
        self.assertEqual(response.status_code, 303)
        with self.TestSessionLocal() as db:
            active = db.query(models.ShoppingItem).filter_by(
                family_id=self.family_a_id, is_bought=False,
            ).all()
            active_names = [item.name for item in active]
            self.assertEqual(active_names.count("Молоко"), 1)
            self.assertEqual(active_names.count("Сыр"), 1)
            self.assertEqual(active_names.count("Яйца"), 1)
            self.assertEqual(len(active_names), 3)
            bought_bread = db.query(models.ShoppingItem).filter_by(
                family_id=self.family_a_id, name="Хлеб", is_bought=True,
            ).count()
            self.assertEqual(bought_bread, 1)

    def test_recipe_cart_sums_mass_volume_and_piece_quantities(self):
        with self.TestSessionLocal() as db:
            db.add(models.ShoppingItem(
                family_id=self.family_a_id, name="Молоко",
                weight="100 г", store_name="Пятёрочка", is_bought=False,
            ))
            db.commit()

        response = self.client.post(
            "/recipe/to_cart_selected",
            data={"selected_items": [
                "200 г Молоко", "0,3 кг молоко",
                "150 мл Сливки", "0,25 л сливки",
                "2 шт. Яйца", "3 шт яйца",
            ]},
            follow_redirects=False,
        )
        self.assertEqual(response.status_code, 303)
        with self.TestSessionLocal() as db:
            milk = db.query(models.ShoppingItem).filter_by(
                family_id=self.family_a_id, name="Молоко", is_bought=False,
            ).one()
            cream = db.query(models.ShoppingItem).filter_by(
                family_id=self.family_a_id, name="Сливки", is_bought=False,
            ).one()
            eggs = db.query(models.ShoppingItem).filter_by(
                family_id=self.family_a_id, name="Яйца", is_bought=False,
            ).one()
            self.assertEqual(milk.weight, "600 г")
            self.assertEqual(cream.weight, "400 мл")
            self.assertEqual(eggs.weight, "5 шт.")

    def test_recipe_cart_does_not_guess_package_size_for_price_without_weight(self):
        with self.TestSessionLocal() as db:
            db.add(models.ShoppingItem(
                family_id=self.family_a_id, name="Молоко", weight="",
                last_price=50, actual_price=50, store_name="Любой", is_bought=False,
            ))
            db.commit()

        self.client.post(
            "/recipe/to_cart_selected",
            data={"selected_items": ["200 г молоко"]},
            follow_redirects=False,
        )
        with self.TestSessionLocal() as db:
            item = db.query(models.ShoppingItem).filter_by(
                family_id=self.family_a_id, name="Молоко", is_bought=False,
            ).one()
            self.assertEqual(item.weight, "200 г")
            self.assertEqual(item.price_weight, "?")

    def test_recipe_cart_preserves_saved_price_package_size_when_quantity_is_merged(self):
        with self.TestSessionLocal() as db:
            db.add(models.ShoppingItem(
                family_id=self.family_a_id, name="Молоко", weight="100 г",
                last_price=20, actual_price=20, store_name="Любой", is_bought=False,
            ))
            db.commit()

        self.client.post(
            "/recipe/to_cart_selected",
            data={"selected_items": ["200 г молоко"]},
            follow_redirects=False,
        )
        with self.TestSessionLocal() as db:
            item = db.query(models.ShoppingItem).filter_by(
                family_id=self.family_a_id, name="Молоко", is_bought=False,
            ).one()
            self.assertEqual(item.weight, "300 г")
            self.assertEqual(item.price_weight, "100 г")
            self.assertEqual(item.last_price, 20)

    def test_recipe_cart_normalizes_legacy_quantity_in_product_name(self):
        with self.TestSessionLocal() as db:
            db.add(models.ShoppingItem(
                family_id=self.family_a_id, name="100 г Молоко",
                weight="", store_name="Любой", is_bought=False,
            ))
            db.commit()

        self.client.post(
            "/recipe/to_cart_selected",
            data={"selected_items": ["250 г молоко"]},
            follow_redirects=False,
        )
        with self.TestSessionLocal() as db:
            item = db.query(models.ShoppingItem).filter_by(
                family_id=self.family_a_id, is_bought=False,
            ).one()
            self.assertEqual(item.name, "Молоко")
            self.assertEqual(item.weight, "350 г")

    def test_recipe_cart_keeps_incompatible_units_separate(self):
        response = self.client.post(
            "/recipe/to_cart_selected",
            data={"selected_items": ["500 г Молоко", "1 л молоко"]},
            follow_redirects=False,
        )
        self.assertEqual(response.status_code, 303)
        with self.TestSessionLocal() as db:
            items = db.query(models.ShoppingItem).filter_by(
                family_id=self.family_a_id, is_bought=False,
            ).order_by(models.ShoppingItem.id).all()
            self.assertEqual(len(items), 2)
            self.assertEqual({item.weight for item in items}, {"500 г", "1 л"})

    def test_weekly_mealplan_accepts_recipe_from_same_family(self):
        with self.TestSessionLocal() as db:
            recipe = models.Recipe(
                family_id=self.family_a_id, owner_id=self.user_a_id,
                category="Dinner", title="Family recipe",
                ingredients="Ingredient", instructions="", is_shared=True,
            )
            db.add(recipe)
            db.commit()
            recipe_id = recipe.id

        response = self.client.post(
            "/mealplan/set",
            data={"day_index": "0", "meal_type": "dinner",
                  "recipe_id": str(recipe_id), "custom_title": ""},
            follow_redirects=False,
        )
        self.assertEqual(response.status_code, 303)
        with self.TestSessionLocal() as db:
            row = db.query(models.WeeklyMealPlan).filter_by(family_id=self.family_a_id).one()
            self.assertEqual(row.recipe_id, recipe_id)

    def test_shopping_list_cannot_be_forwarded_to_user_from_another_family(self):
        with self.TestSessionLocal() as db:
            room = models.ChatRoom(
                family_id=self.family_a_id, title="Family chat",
                chat_type="group", member_ids="",
            )
            db.add(room)
            db.flush()
            message = models.ChatMessage(
                room_id=room.id, family_id=self.family_a_id,
                sender_id=self.user_a_id, sender_name="User A",
                text="Shopping list",
            )
            db.add(message)
            db.commit()
            message_id = message.id

        response = self.client.post(
            f"/chat/forward_list/{message_id}",
            data={"target_user_id": self.user_foreign_id},
            follow_redirects=False,
        )
        self.assertEqual(response.status_code, 303)
        with self.TestSessionLocal() as db:
            self.assertEqual(
                db.query(models.ChatRoom).filter(
                    models.ChatRoom.family_id == self.family_a_id,
                    models.ChatRoom.chat_type == "assistant",
                    models.ChatRoom.owner_id == self.user_foreign_id,
                ).count(),
                0,
            )
            self.assertEqual(db.query(models.ChatMessage).count(), 1)


    def test_shopping_rejects_non_finite_prices(self):
        response = self.client.post(
            "/shopping/add",
            data={"name": "Milk", "max_price": "nan"},
            follow_redirects=False,
        )
        self.assertEqual(response.status_code, 303)
        with self.TestSessionLocal() as db:
            self.assertEqual(
                db.query(models.ShoppingItem).filter_by(family_id=self.family_a_id).count(),
                0,
            )

    def test_repeated_shopping_purchase_confirmation_records_price_without_premature_expense(self):
        with self.TestSessionLocal() as db:
            family = db.query(models.Family).filter_by(id=self.family_a_id).one()
            family.current_period = "10.12.2026 – 09.01.2027"
            item = models.ShoppingItem(family_id=self.family_a_id, name="Milk", is_bought=False)
            db.add(item); db.commit(); item_id = item.id
        payload = {"actual_spent": "123.45"}
        first = self.client.post(f"/shopping/toggle/{item_id}", data=payload, follow_redirects=False)
        second = self.client.post(f"/shopping/toggle/{item_id}", data=payload, follow_redirects=False)
        self.assertEqual(first.status_code, 303)
        self.assertEqual(second.status_code, 303)
        with self.TestSessionLocal() as db:
            item = db.query(models.ShoppingItem).filter_by(id=item_id).one()
            expenses = db.query(models.Transaction).filter_by(family_id=self.family_a_id, comment="Покупка: Milk").all()
            self.assertTrue(item.is_bought)
            self.assertEqual(item.actual_price, 123.45)
            self.assertEqual(item.last_price, 123.45)
            self.assertEqual(len(expenses), 0)

    def test_shopping_toggle_rejects_non_finite_actual_spend(self):
        with self.TestSessionLocal() as db:
            item = models.ShoppingItem(
                family_id=self.family_a_id, name="Milk", is_bought=False,
            )
            db.add(item)
            db.commit()
            item_id = item.id

        response = self.client.post(
            f"/shopping/toggle/{item_id}",
            data={"actual_spent": "inf"},
            follow_redirects=False,
        )
        self.assertEqual(response.status_code, 303)
        with self.TestSessionLocal() as db:
            item = db.query(models.ShoppingItem).filter_by(id=item_id).one()
            self.assertFalse(item.is_bought)
            self.assertEqual(
                db.query(models.Transaction).filter_by(family_id=self.family_a_id).count(),
                0,
            )

    def test_recipe_add_rejects_invalid_category_blank_fields_and_oversized_content(self):
        invalid_payloads = [
            {"category": "Unknown", "title": "Dish", "ingredients": "Rice"},
            {"category": "Супы", "title": "   ", "ingredients": "Rice"},
            {"category": "Супы", "title": "Dish", "ingredients": " "},
            {"category": "Супы", "title": "D" * 121, "ingredients": "Rice"},
            {"category": "Супы", "title": "Dish", "ingredients": "R" * 5001},
        ]
        for payload in invalid_payloads:
            response = self.client.post("/recipe/add", data=payload, follow_redirects=False)
            self.assertEqual(response.status_code, 303)
        with self.TestSessionLocal() as db:
            self.assertEqual(db.query(models.Recipe).filter_by(family_id=self.family_a_id).count(), 0)

    def test_recipe_edit_rejects_invalid_fields_without_overwriting_saved_recipe(self):
        with self.TestSessionLocal() as db:
            recipe = models.Recipe(
                family_id=self.family_a_id, owner_id=self.user_a_id,
                category="Супы", title="Original soup",
                ingredients="Water, Salt", instructions="Boil", is_shared=True,
            )
            db.add(recipe); db.commit(); recipe_id = recipe.id
        response = self.client.post(
            f"/recipe/edit/{recipe_id}",
            data={"category": "Unknown", "title": "", "ingredients": "Changed",
                  "instructions": "Changed"},
            follow_redirects=False,
        )
        self.assertEqual(response.status_code, 303)
        with self.TestSessionLocal() as db:
            recipe = db.query(models.Recipe).filter_by(id=recipe_id).one()
            self.assertEqual(recipe.title, "Original soup")
            self.assertEqual(recipe.ingredients, "Water, Salt")
            self.assertEqual(recipe.instructions, "Boil")

    def test_recipe_ingredient_parser_supports_semicolons_and_deduplicates(self):
        with self.TestSessionLocal() as db:
            db.query(models.User).filter_by(id=self.user_a_id).update({"show_recipes": True})
            recipe = models.Recipe(
                family_id=self.family_a_id, owner_id=self.user_a_id,
                category="Вторые блюда", title="Semicolon recipe",
                ingredients="Рис; Вода\n Соль, рис ", instructions="", is_shared=True,
            )
            db.add(recipe)
            db.flush()
            db.add(models.WeeklyMealPlan(
                family_id=self.family_a_id, day_index=1,
                meal_type="dinner", recipe_id=recipe.id,
            ))
            db.commit()
        response = self.client.get("/?tab=shopping")
        self.assertEqual(response.status_code, 200)
        for ingredient in ("Рис", "Вода", "Соль"):
            self.assertEqual(response.text.count(f'value="{ingredient}"'), 1)

    def test_private_recipe_cannot_be_edited_or_deleted_by_another_member(self):
        with self.TestSessionLocal() as db:
            recipe = models.Recipe(
                family_id=self.family_a_id, owner_id=self.user_a_id,
                category="Dinner", title="Private recipe",
                ingredients="Rice", instructions="Cook", is_shared=False,
            )
            db.add(recipe)
            db.commit()
            recipe_id = recipe.id

        self.client.cookies.set("user_id", make_session_cookie(self.user_b_id))
        self.client.post(
            f"/recipe/edit/{recipe_id}",
            data={"category": "Changed", "title": "Changed",
                  "ingredients": "Changed", "instructions": "Changed"},
            follow_redirects=False,
        )
        self.client.post(f"/recipe/delete/{recipe_id}", follow_redirects=False)

        with self.TestSessionLocal() as db:
            recipe = db.query(models.Recipe).filter_by(id=recipe_id).one()
            self.assertEqual(recipe.title, "Private recipe")
            self.assertEqual(recipe.ingredients, "Rice")

    def test_mealplan_rejects_private_recipe_owned_by_another_member(self):
        with self.TestSessionLocal() as db:
            recipe = models.Recipe(
                family_id=self.family_a_id, owner_id=self.user_a_id,
                category="Dinner", title="Private recipe",
                ingredients="Rice", instructions="", is_shared=False,
            )
            db.add(recipe)
            db.commit()
            recipe_id = recipe.id

        self.client.cookies.set("user_id", make_session_cookie(self.user_b_id))
        self.client.post(
            "/mealplan/set",
            data={"day_index": "0", "meal_type": "dinner",
                  "recipe_id": str(recipe_id), "custom_title": ""},
            follow_redirects=False,
        )
        self.client.post(
            "/mealplan/date/set",
            data={"plan_date": "2026-12-14", "meal_type": "dinner",
                  "recipe_id": str(recipe_id), "custom_title": ""},
            follow_redirects=False,
        )
        with self.TestSessionLocal() as db:
            self.assertEqual(
                db.query(models.WeeklyMealPlan).filter_by(family_id=self.family_a_id).count(),
                0,
            )
            self.assertEqual(
                db.query(models.DatedMealPlan).filter_by(family_id=self.family_a_id).count(),
                0,
            )

    def test_shopping_page_shows_cost_estimate_from_saved_purchase_price(self):
        today = main_module.realtime.now_msk().date()
        with self.TestSessionLocal() as db:
            db.query(models.User).filter_by(id=self.user_a_id).update({"show_recipes": True})
            recipe = models.Recipe(
                family_id=self.family_a_id, owner_id=self.user_a_id,
                category="Вторые блюда", title="Milk recipe",
                ingredients="500 мл Молоко", instructions="", is_shared=True,
            )
            db.add(recipe)
            db.flush()
            db.add_all([
                models.WeeklyMealPlan(
                    family_id=self.family_a_id, day_index=today.weekday(),
                    meal_type="breakfast", recipe_id=recipe.id,
                ),
                models.ShoppingItem(
                    family_id=self.family_a_id, name="Молоко", weight="1 л",
                    last_price=120, actual_price=120, is_bought=True,
                    bought_at=datetime(2026, 1, 1),
                ),
            ])
            db.commit()

        response = self.client.get("/?tab=shopping")
        self.assertEqual(response.status_code, 200)
        self.assertIn("Предварительная стоимость ингредиентов", response.text)
        self.assertIn("С ценой: 1 из 1", response.text)
        self.assertIn("60", response.text)

    def test_meal_calendar_marks_weekly_and_dated_meals_and_prefills_date(self):
        today = main_module.realtime.now_msk().date()
        with self.TestSessionLocal() as db:
            db.query(models.User).filter_by(id=self.user_a_id).update({"show_recipes": True})
            recipe = models.Recipe(
                family_id=self.family_a_id, owner_id=self.user_a_id,
                category="Вторые блюда", title="Calendar dinner",
                ingredients="200 г Рис", instructions="", is_shared=True,
            )
            db.add(recipe)
            db.flush()
            db.add_all([
                models.WeeklyMealPlan(
                    family_id=self.family_a_id, day_index=today.weekday(),
                    meal_type="dinner", recipe_id=recipe.id,
                ),
                models.DatedMealPlan(
                    family_id=self.family_a_id, plan_date=today.strftime("%Y-%m-%d"),
                    meal_type="lunch", recipe_id=recipe.id,
                ),
            ])
            db.commit()

        response = self.client.get("/?tab=shopping")
        self.assertEqual(response.status_code, 200)
        self.assertIn("Календарь меню", response.text)
        self.assertIn(
            f'aria-label="{today.strftime("%d.%m.%Y")}: 2 приёмов пищи"',
            response.text,
        )
        self.assertIn(
            f"openDatedMealModal('{today.strftime('%Y-%m-%d')}')",
            response.text,
        )

    def test_mealplan_cart_includes_current_week_dated_recipes_and_deduplicates_ingredients(self):
        current_week_start = realtime.now_msk().date() - timedelta(days=realtime.now_msk().date().weekday())
        dated_day = current_week_start.strftime("%Y-%m-%d")
        with self.TestSessionLocal() as db:
            weekly_recipe = models.Recipe(
                family_id=self.family_a_id, owner_id=self.user_a_id,
                category="Dinner", title="Weekly dinner",
                ingredients="Молоко, Яйца", instructions="", is_shared=True,
            )
            dated_recipe = models.Recipe(
                family_id=self.family_a_id, owner_id=self.user_a_id,
                category="Dinner", title="Dated dinner",
                ingredients="Яйца, яйца \n Масло, Сыр", instructions="", is_shared=True,
            )
            db.add_all([weekly_recipe, dated_recipe])
            db.flush()
            db.add(models.WeeklyMealPlan(
                family_id=self.family_a_id, day_index=0,
                meal_type="dinner", recipe_id=weekly_recipe.id,
            ))
            db.add(models.DatedMealPlan(
                family_id=self.family_a_id, plan_date=dated_day,
                meal_type="dinner", recipe_id=dated_recipe.id,
            ))
            db.commit()

        response = self.client.get("/?tab=shopping")
        self.assertEqual(response.status_code, 200)
        for ingredient in ("Яйца", "Масло", "Сыр"):
            self.assertIn(f'value="{ingredient}"', response.text)
        self.assertNotIn('value="Молоко"', response.text)
        self.assertEqual(response.text.count('value="Яйца"'), 1)
        self.assertNotIn('value="яйца"', response.text)
        self.assertIn("Сегодня", response.text)
        for day_name in ("Понедельник", "Вторник", "Среда", "Четверг", "Пятница", "Суббота", "Воскресенье"):
            self.assertIn(day_name, response.text)

    def test_mealplan_cart_marks_existing_active_ingredients_and_does_not_preselect_them(self):
        with self.TestSessionLocal() as db:
            recipe = models.Recipe(
                family_id=self.family_a_id, owner_id=self.user_a_id,
                category="Dinner", title="Cart status dinner",
                ingredients="Молоко, Яйца", instructions="", is_shared=True,
            )
            db.add(recipe)
            db.flush()
            db.add(models.WeeklyMealPlan(
                family_id=self.family_a_id, day_index=0,
                meal_type="dinner", recipe_id=recipe.id,
            ))
            db.add(models.ShoppingItem(
                family_id=self.family_a_id, name="  молоко  ",
                store_name="Любой", is_bought=False,
            ))
            db.commit()

        response = self.client.get("/?tab=shopping")
        self.assertEqual(response.status_code, 200)
        self.assertIn("Уже есть в списке покупок", response.text)
        self.assertIn("Сводка меню и покупок", response.text)
        self.assertIn("Блюд в меню недели", response.text)
        self.assertIn(">1 <span style=\"font-size:12px;font-weight:500;color:var(--muted);\">из 21</span>", response.text)
        self.assertIn("Уже в корзине", response.text)
        self.assertIn("Ингредиентов в меню", response.text)
        self.assertIn("На отдельные даты", response.text)
        self.assertIn("Осталось добавить", response.text)
        self.assertRegex(response.text, r'<input[^>]*value="Молоко"[^>]*disabled')
        self.assertNotRegex(response.text, r'<input[^>]*value="Молоко"[^>]*checked')
        self.assertRegex(response.text, r'<input[^>]*value="Яйца"[^>]*checked')

    def test_deleting_recipe_preserves_weekly_and_dated_meal_titles(self):
        with self.TestSessionLocal() as db:
            recipe = models.Recipe(
                family_id=self.family_a_id, owner_id=self.user_a_id,
                category="Dinner", title="Baked fish",
                ingredients="Fish", instructions="Bake", is_shared=True,
            )
            db.add(recipe)
            db.flush()
            db.add_all([
                models.WeeklyMealPlan(
                    family_id=self.family_a_id, day_index=0,
                    meal_type="dinner", recipe_id=recipe.id,
                ),
                models.DatedMealPlan(
                    family_id=self.family_a_id, plan_date="2026-12-14",
                    meal_type="dinner", recipe_id=recipe.id,
                ),
            ])
            recipe_id = recipe.id
            db.commit()

        response = self.client.post(f"/recipe/delete/{recipe_id}", follow_redirects=False)
        self.assertEqual(response.status_code, 303)
        with self.TestSessionLocal() as db:
            self.assertIsNone(db.query(models.Recipe).filter_by(id=recipe_id).one_or_none())
            weekly = db.query(models.WeeklyMealPlan).filter_by(family_id=self.family_a_id).one()
            dated = db.query(models.DatedMealPlan).filter_by(family_id=self.family_a_id).one()
            self.assertIsNone(weekly.recipe_id)
            self.assertIsNone(dated.recipe_id)
            self.assertEqual(weekly.custom_title, "Baked fish")
            self.assertEqual(dated.custom_title, "Baked fish")


    def test_shopping_fund_transfer_rejects_unknown_fund_type(self):
        with self.TestSessionLocal() as db:
            family = db.query(models.Family).filter_by(id=self.family_a_id).one()
            family.food_fund_budget = 500
            bank = models.PiggyBank(
                family_id=self.family_a_id, owner_id=self.user_a_id,
                name="Savings", current_amount=100, is_shared=True,
            )
            db.add(bank)
            db.commit()
            bank_id = bank.id

        response = self.client.post(
            "/shopping/fund/transfer_rem",
            data={"fund_type": "unexpected", "target_bank_id": str(bank_id)},
            follow_redirects=False,
        )
        self.assertEqual(response.status_code, 303)
        with self.TestSessionLocal() as db:
            family = db.query(models.Family).filter_by(id=self.family_a_id).one()
            bank = db.query(models.PiggyBank).filter_by(id=bank_id).one()
            self.assertEqual(family.food_fund_budget, 500)
            self.assertEqual(bank.current_amount, 100)

    def test_shopping_fund_remainder_transfer_moves_only_unspent_amount_once(self):
        with self.TestSessionLocal() as db:
            family = db.query(models.Family).filter_by(id=self.family_a_id).one()
            family.food_fund_budget = 500
            family.food_fund_spent = 125
            family.current_period = "10.12.2026 – 09.01.2027"
            db.add(models.Transaction(
                family_id=self.family_a_id, user_id=self.user_a_id,
                author_name="User A", type="income", category="Salary",
                amount=1000, is_personal=False, period_label=family.current_period,
                is_archived=False,
            ))
            db.add(models.Transaction(
                family_id=self.family_a_id, user_id=self.user_a_id,
                author_name="User A", type="expense", category="Продукты",
                comment="Пополнение фонда: Продукты", amount=500,
                is_personal=False, period_label=family.current_period,
                is_archived=False,
            ))
            bank = models.PiggyBank(
                family_id=self.family_a_id, owner_id=self.user_a_id,
                name="Savings", current_amount=20, is_shared=True,
            )
            db.add(bank)
            db.commit()
            bank_id = bank.id

        payload = {
            "fund_type": "food",
            "target_bank_id": str(bank_id),
            "operation_key": "test-food-fund-remainder-once",
        }
        first = self.client.post(
            "/shopping/fund/transfer_rem", data=payload, follow_redirects=False
        )
        second = self.client.post(
            "/shopping/fund/transfer_rem", data=payload, follow_redirects=False
        )
        self.assertEqual(first.status_code, 303)
        self.assertEqual(second.status_code, 303)

        with self.TestSessionLocal() as db:
            family = db.query(models.Family).filter_by(id=self.family_a_id).one()
            bank = db.query(models.PiggyBank).filter_by(id=bank_id).one()
            self.assertEqual(family.food_fund_budget, 500)
            self.assertEqual(family.food_fund_spent, 500)
            self.assertEqual(bank.current_amount, 395)
            movements = db.query(models.PiggyBankOperation).filter_by(
                family_id=self.family_a_id, bank_id=bank_id
            ).all()
            self.assertEqual(len(movements), 1)
            self.assertEqual(movements[0].operation_type, "deposit")
            self.assertEqual(movements[0].amount, 375)
            self.assertEqual(movements[0].balance_after, 395)
            # The original fund top-up already reduced free budget; moving its
            # unspent remainder to savings must not create another expense.
            txs = db.query(models.Transaction).filter_by(
                family_id=self.family_a_id, is_archived=False, is_personal=False
            ).all()
            free_balance = sum(tx.amount for tx in txs if tx.type == "income") - sum(
                tx.amount for tx in txs if tx.type == "expense"
            )
            self.assertEqual(free_balance, 500)
            self.assertEqual(len(txs), 2)

    def test_send_shopping_list_without_session_redirects_instead_of_crashing(self):
        self.client.cookies.clear()
        response = self.client.post("/shopping/send_to", follow_redirects=False)
        self.assertEqual(response.status_code, 303)


    def test_private_calendar_reminder_cannot_be_edited_deleted_or_completed_by_member(self):
        with self.TestSessionLocal() as db:
            reminder = models.CalendarReminder(
                family_id=self.family_a_id, owner_id=self.user_a_id,
                title="Private reminder", remind_at="2026-12-14T09:00",
                repeat_interval="once", is_shared=False,
            )
            db.add(reminder)
            db.commit()
            reminder_id = reminder.id

        self.client.cookies.set("user_id", make_session_cookie(self.user_b_id))
        self.client.post(
            f"/cal/edit/{reminder_id}",
            data={"title": "Changed", "remind_at": "2026-12-15T09:00",
                  "repeat_interval": "once"},
            follow_redirects=False,
        )
        self.client.post(f"/cal/done/{reminder_id}", follow_redirects=False)
        self.client.post(f"/cal/delete/{reminder_id}", follow_redirects=False)
        with self.TestSessionLocal() as db:
            reminder = db.query(models.CalendarReminder).filter_by(id=reminder_id).one()
            self.assertEqual(reminder.title, "Private reminder")
            self.assertEqual(reminder.remind_at, "2026-12-14T09:00")

    def test_calendar_reminders_cannot_be_managed_when_tasks_module_is_disabled(self):
        with self.TestSessionLocal() as db:
            user = db.query(models.User).filter_by(id=self.user_a_id).one()
            user.show_tasks = False
            reminder = models.CalendarReminder(
                family_id=self.family_a_id, owner_id=self.user_a_id,
                title="Existing reminder", remind_at="2026-12-20T09:00",
                repeat_interval="once", is_shared=True,
            )
            db.add(reminder)
            db.commit()
            reminder_id = reminder.id

        requests = [
            self.client.post("/cal/add", data={
                "title": "Should not be created", "remind_at": "2026-12-21T09:00",
                "repeat_interval": "once",
            }, follow_redirects=False),
            self.client.post(f"/cal/edit/{reminder_id}", data={
                "title": "Changed", "remind_at": "2026-12-22T09:00",
                "repeat_interval": "once",
            }, follow_redirects=False),
            self.client.post(f"/cal/done/{reminder_id}", follow_redirects=False),
            self.client.post(f"/cal/delete/{reminder_id}", follow_redirects=False),
        ]
        for response in requests:
            self.assertEqual(response.status_code, 303)
            self.assertIn("module_access_disabled", response.headers["location"])

        with self.TestSessionLocal() as db:
            reminders = db.query(models.CalendarReminder).filter_by(family_id=self.family_a_id).all()
            self.assertEqual(len(reminders), 1)
            self.assertEqual(reminders[0].title, "Existing reminder")
            self.assertEqual(reminders[0].remind_at, "2026-12-20T09:00")

    def test_task_management_is_blocked_when_module_is_disabled_but_today_completion_remains_available(self):
        with self.TestSessionLocal() as db:
            user = db.query(models.User).filter_by(id=self.user_a_id).one()
            user.show_tasks = False
            task_list = models.TaskList(
                family_id=self.family_a_id, owner_id=self.user_a_id,
                title="Shared list", is_shared=True,
            )
            db.add(task_list)
            db.flush()
            item = models.TaskItem(
                list_id=task_list.id, family_id=self.family_a_id,
                owner_id=self.user_a_id, title="Shared task", is_shared=True,
                is_done=False,
            )
            db.add(item)
            db.commit()
            list_id, item_id = task_list.id, item.id

        management_requests = [
            self.client.post(f"/tasklist/edit/{list_id}", data={
                "title": "Changed list",
            }, follow_redirects=False),
            self.client.post(f"/taskitem/add/{list_id}", data={
                "title": "Injected task",
            }, follow_redirects=False),
            self.client.post(f"/taskitem/edit/{item_id}", data={
                "title": "Changed task",
            }, follow_redirects=False),
            self.client.post(f"/taskitem/delete/{item_id}", follow_redirects=False),
            self.client.post("/tasks/complete_batch", data={
                "list_id": str(list_id), "done_ids": "",
                "undone_action": "delete",
            }, follow_redirects=False),
        ]
        for response in management_requests:
            self.assertEqual(response.status_code, 303)
            self.assertIn("module_access_disabled", response.headers["location"])

        with self.TestSessionLocal() as db:
            saved_list = db.query(models.TaskList).filter_by(id=list_id).one()
            saved_item = db.query(models.TaskItem).filter_by(id=item_id).one()
            self.assertEqual(saved_list.title, "Shared list")
            self.assertEqual(saved_item.title, "Shared task")
            self.assertEqual(
                db.query(models.TaskItem).filter_by(
                    family_id=self.family_a_id, list_id=list_id,
                ).count(),
                1,
            )
            self.assertFalse(saved_item.is_done)

        # The Today dashboard must still allow a visible shared task to be completed.
        today_response = self.client.post(
            f"/taskitem/toggle/{item_id}",
            data={"return_tab": "today"},
            follow_redirects=False,
        )
        self.assertEqual(today_response.status_code, 303)
        self.assertEqual(today_response.headers.get("location"), "/?tab=today")
        with self.TestSessionLocal() as db:
            self.assertTrue(db.query(models.TaskItem).filter_by(id=item_id).one().is_done)

    def test_smart_task_creation_filters_allowed_members_to_current_family(self):
        single = self.client.post("/task/create_smart", data={
            "mode": "single", "title": "Private errand",
            "is_shared": "", "allowed_ids": [str(self.user_b_id), str(self.user_foreign_id)],
        }, follow_redirects=False)
        self.assertEqual(single.status_code, 303)
        with self.TestSessionLocal() as db:
            item = db.query(models.TaskItem).filter_by(
                family_id=self.family_a_id, title="Private errand",
            ).one()
            self.assertFalse(item.is_shared)
            self.assertEqual(item.allowed_users or "", str(self.user_b_id))

        # The Today quick-add flow creates the same task but returns to the dashboard.
        from_today = self.client.post("/task/create_smart", data={
            "mode": "single", "title": "Quick task from Today",
            "return_tab": "today", "is_shared": "on",
        }, follow_redirects=False)
        self.assertEqual(from_today.status_code, 303)
        self.assertEqual(from_today.headers.get("location"), "/?tab=today")
        with self.TestSessionLocal() as db:
            self.assertIsNotNone(db.query(models.TaskItem).filter_by(
                family_id=self.family_a_id, title="Quick task from Today",
            ).one())

        # Untrusted return targets are normalized to the tasks section.
        invalid_return = self.client.post("/task/create_smart", data={
            "mode": "single", "title": "Safe fallback task",
            "return_tab": "https://example.invalid", "is_shared": "on",
        }, follow_redirects=False)
        self.assertEqual(invalid_return.status_code, 303)
        self.assertEqual(invalid_return.headers.get("location"), "/?tab=tasks")

        listed = self.client.post("/task/create_smart", data={
            "mode": "list", "title": "Private checklist",
            "tasks_text": "First step\nSecond step",
            "is_shared": "", "allowed_ids": [str(self.user_b_id), str(self.user_foreign_id)],
        }, follow_redirects=False)
        self.assertEqual(listed.status_code, 303)
        with self.TestSessionLocal() as db:
            task_list = db.query(models.TaskList).filter_by(
                family_id=self.family_a_id, title="Private checklist",
            ).one()
            children = db.query(models.TaskItem).filter_by(
                family_id=self.family_a_id, list_id=task_list.id,
            ).all()
            self.assertEqual(len(children), 2)
            self.assertFalse(task_list.is_shared)
            self.assertEqual(task_list.allowed_users or "", str(self.user_b_id))
            self.assertTrue(all(not child.is_shared for child in children))
            self.assertTrue(all((child.allowed_users or "") == str(self.user_b_id) for child in children))

    def test_task_item_can_be_deleted_without_affecting_other_family_records(self):
        with self.TestSessionLocal() as db:
            own = models.TaskItem(
                family_id=self.family_a_id, owner_id=self.user_a_id,
                title="Remove this task", is_shared=True,
            )
            foreign = models.TaskItem(
                family_id=self.family_b_id, owner_id=self.user_b_id,
                title="Keep foreign task", is_shared=True,
            )
            db.add_all([own, foreign])
            db.commit()
            own_id, foreign_id = own.id, foreign.id
            db.add(models.OfflineTaskOperation(
                action_id="a1234567-1234-4234-8234-123456789abc",
                user_id=self.user_a_id, family_id=self.family_a_id,
                task_item_id=own_id, desired_is_done=True,
                applied_at=datetime.now(),
            ))
            db.commit()

        response = self.client.post(
            f"/taskitem/delete/{own_id}", follow_redirects=False,
        )
        self.assertEqual(response.status_code, 303)
        self.assertEqual(response.headers.get("location"), "/?tab=tasks")
        with self.TestSessionLocal() as db:
            self.assertIsNone(db.query(models.TaskItem).filter_by(id=own_id).first())
            self.assertEqual(
                db.query(models.OfflineTaskOperation).filter_by(task_item_id=own_id).count(),
                0,
            )
            self.assertIsNotNone(db.query(models.TaskItem).filter_by(id=foreign_id).first())

    def test_calendar_rejects_invalid_date_and_repeat_interval(self):
        response = self.client.post(
            "/cal/add",
            data={"title": "Bad reminder", "remind_at": "not-a-date",
                  "repeat_interval": "run-everything"},
            follow_redirects=False,
        )
        self.assertEqual(response.status_code, 303)
        with self.TestSessionLocal() as db:
            self.assertEqual(
                db.query(models.CalendarReminder).filter_by(family_id=self.family_a_id).count(),
                0,
            )

    def test_private_birthday_cannot_be_deleted_by_another_member(self):
        with self.TestSessionLocal() as db:
            birthday = models.Birthday(
                family_id=self.family_a_id, owner_id=self.user_a_id,
                person_name="Private person", birth_date="1990-01-01",
                is_shared=False,
            )
            db.add(birthday)
            db.commit()
            birthday_id = birthday.id

        self.client.cookies.set("user_id", make_session_cookie(self.user_b_id))
        self.client.post(f"/bday/delete/{birthday_id}", follow_redirects=False)
        with self.TestSessionLocal() as db:
            birthday = db.query(models.Birthday).filter_by(id=birthday_id).one_or_none()
            self.assertIsNotNone(birthday)


    def test_private_task_list_items_cannot_be_edited_or_completed_by_other_member(self):
        with self.TestSessionLocal() as db:
            task_list = models.TaskList(
                family_id=self.family_a_id, owner_id=self.user_a_id,
                title="Private list", is_shared=False,
            )
            db.add(task_list)
            db.flush()
            item = models.TaskItem(
                list_id=task_list.id, family_id=self.family_a_id,
                owner_id=self.user_a_id, title="Private task",
                is_shared=True,
            )
            db.add(item)
            db.commit()
            item_id = item.id

        self.client.cookies.set("user_id", make_session_cookie(self.user_b_id))
        self.client.post(
            f"/taskitem/edit/{item_id}",
            data={"title": "Changed", "time_slot": ""},
            follow_redirects=False,
        )
        self.client.post(f"/taskitem/toggle/{item_id}", follow_redirects=False)
        self.client.post(f"/taskitem/delete/{item_id}", follow_redirects=False)
        with self.TestSessionLocal() as db:
            item = db.query(models.TaskItem).filter_by(id=item_id).one_or_none()
            self.assertIsNotNone(item)
            self.assertEqual(item.title, "Private task")
            self.assertFalse(item.is_done)

    def test_offline_shopping_snapshot_is_private_family_scoped_and_contains_price_history(self):
        with self.TestSessionLocal() as db:
            db.add_all([
                models.Store(family_id=self.family_a_id, name="Пятёрочка"),
                models.Store(family_id=self.family_b_id, name="Чужой магазин"),
                models.ShoppingItem(
                    family_id=self.family_a_id, name="Молоко", store_name="Пятёрочка",
                    weight="1 л", max_price=120, actual_price=99, last_price=99,
                    price_weight="1 л", product_url="https://example.com/milk",
                    is_bought=False, is_base_basket=False,
                ),
                models.ShoppingItem(family_id=self.family_b_id, name="Чужой товар", store_name="Чужой магазин"),
            ])
            db.commit()
        response = self.client.get("/api/offline/shopping")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.headers.get("cache-control"), "no-store, private")
        payload = response.json()
        self.assertEqual(payload["user_id"], self.user_a_id)
        self.assertEqual(payload["family_id"], self.family_a_id)
        self.assertEqual([store["name"] for store in payload["stores"]], ["Пятёрочка"])
        self.assertEqual([item["name"] for item in payload["items"]], ["Молоко"])
        self.assertEqual(payload["items"][0]["last_price"], 99)
        self.assertEqual(payload["items"][0]["price_weight"], "1 л")
        self.assertEqual(payload["items"][0]["product_url"], "https://example.com/milk")

    def test_offline_shopping_snapshot_respects_disabled_module(self):
        with self.TestSessionLocal() as db:
            user = db.query(models.User).filter_by(id=self.user_a_id).one()
            user.show_shopping = False
            db.commit()
        response = self.client.get("/api/offline/shopping")
        self.assertEqual(response.status_code, 403)
        self.assertEqual(response.json()["error"], "shopping_forbidden")

    def test_offline_task_snapshot_is_private_and_not_cacheable(self):
        with self.TestSessionLocal() as db:
            public = models.TaskItem(
                family_id=self.family_a_id, owner_id=self.user_a_id,
                title="Shared task", is_shared=True, is_archived=False,
            )
            private = models.TaskItem(
                family_id=self.family_a_id, owner_id=self.user_b_id,
                title="Private task", is_shared=False, is_archived=False,
            )
            db.add_all([public, private])
            db.commit()
        response = self.client.get("/api/offline/tasks")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.headers.get("cache-control"), "no-store, private")
        titles = [item["title"] for item in response.json()["tasks"]]
        self.assertIn("Shared task", titles)
        self.assertNotIn("Private task", titles)

    def test_offline_tasks_allow_shared_assignments_when_module_is_disabled(self):
        import uuid
        with self.TestSessionLocal() as db:
            shared = models.TaskItem(
                family_id=self.family_a_id, owner_id=self.user_a_id,
                title="Shared dashboard task", is_shared=True, is_done=False,
            )
            private = models.TaskItem(
                family_id=self.family_a_id, owner_id=self.user_b_id,
                title="Private hidden task", is_shared=False, is_done=False,
            )
            user = db.query(models.User).filter_by(id=self.user_a_id).one()
            user.show_tasks = False
            db.add_all([shared, private])
            db.commit()
            shared_id, private_id = shared.id, private.id

        snapshot = self.client.get("/api/offline/tasks")
        self.assertEqual(snapshot.status_code, 200)
        titles = [item["title"] for item in snapshot.json()["tasks"]]
        self.assertIn("Shared dashboard task", titles)
        self.assertNotIn("Private hidden task", titles)
        self.assertEqual(snapshot.json()["calendar_reminders"], [])

        mutation = self.client.post("/api/offline/task-state", json={
            "action_id": str(uuid.uuid4()), "task_item_id": shared_id, "is_done": True,
            "expected_user_id": self.user_a_id, "expected_family_id": self.family_a_id,
        })
        self.assertEqual(mutation.status_code, 200)
        denied = self.client.post("/api/offline/task-state", json={
            "action_id": str(uuid.uuid4()), "task_item_id": private_id, "is_done": True,
            "expected_user_id": self.user_a_id, "expected_family_id": self.family_a_id,
        })
        self.assertEqual(denied.status_code, 404)
        with self.TestSessionLocal() as db:
            self.assertTrue(db.query(models.TaskItem).filter_by(id=shared_id).one().is_done)
            self.assertFalse(db.query(models.TaskItem).filter_by(id=private_id).one().is_done)
            self.assertEqual(db.query(models.OfflineTaskOperation).count(), 1)

    def test_offline_snapshot_includes_safe_task_schedule_metadata(self):
        with self.TestSessionLocal() as db:
            task_list = models.TaskList(
                family_id=self.family_a_id, owner_id=self.user_a_id,
                title="Общие дела", is_shared=True,
            )
            db.add(task_list)
            db.flush()
            item = models.TaskItem(
                family_id=self.family_a_id, owner_id=self.user_a_id,
                list_id=task_list.id, title="Проверить список", time_slot="09:30",
                due_date="2026-12-20", is_shared=True, is_done=False,
            )
            db.add(item)
            db.commit()
            item_id = item.id
        response = self.client.get("/api/offline/tasks")
        self.assertEqual(response.status_code, 200)
        saved = next(item for item in response.json()["tasks"] if item["id"] == item_id)
        self.assertEqual(saved["list_title"], "Общие дела")
        self.assertEqual(saved["time_slot"], "09:30")
        self.assertEqual(saved["due_date"], "2026-12-20")

    def test_offline_snapshot_includes_only_visible_calendar_reminders(self):
        with self.TestSessionLocal() as db:
            shared = models.CalendarReminder(
                family_id=self.family_a_id, owner_id=self.user_b_id,
                title="Общее напоминание", remind_at="2026-12-20T09:00",
                repeat_interval="weekly", is_shared=True,
            )
            private = models.CalendarReminder(
                family_id=self.family_a_id, owner_id=self.user_b_id,
                title="Чужое личное напоминание", remind_at="2026-12-21T09:00",
                repeat_interval="once", is_shared=False,
            )
            db.add_all([shared, private])
            db.commit()
        response = self.client.get("/api/offline/tasks")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.headers.get("cache-control"), "no-store, private")
        titles = [item["title"] for item in response.json()["calendar_reminders"]]
        self.assertEqual(titles, ["Общее напоминание"])

    def test_offline_task_state_is_idempotent_and_authorized(self):
        import uuid
        with self.TestSessionLocal() as db:
            item = models.TaskItem(
                family_id=self.family_a_id, owner_id=self.user_a_id,
                title="Offline task", is_shared=True, is_done=False,
            )
            private = models.TaskItem(
                family_id=self.family_a_id, owner_id=self.user_b_id,
                title="Private offline task", is_shared=False, is_done=False,
            )
            db.add_all([item, private])
            db.commit()
            item_id, private_id = item.id, private.id
        action_id = str(uuid.uuid4())
        payload = {"action_id": action_id, "task_item_id": item_id, "is_done": True, "expected_user_id": self.user_a_id, "expected_family_id": self.family_a_id}
        first = self.client.post("/api/offline/task-state", json=payload)
        second = self.client.post("/api/offline/task-state", json=payload)
        self.assertEqual(first.status_code, 200)
        self.assertEqual(first.json()["status"], "applied")
        self.assertEqual(second.status_code, 200)
        self.assertEqual(second.json()["status"], "already_applied")
        with self.TestSessionLocal() as db:
            self.assertTrue(db.query(models.TaskItem).filter_by(id=item_id).one().is_done)
            self.assertEqual(db.query(models.OfflineTaskOperation).filter_by(action_id=action_id).count(), 1)
        denied = self.client.post("/api/offline/task-state", json={
            "action_id": str(uuid.uuid4()), "task_item_id": private_id, "is_done": True, "expected_user_id": self.user_a_id, "expected_family_id": self.family_a_id,
        })
        self.assertEqual(denied.status_code, 404)

    def test_offline_task_state_requires_authentication_and_valid_payload(self):
        self.client.cookies.clear()
        denied = self.client.get("/api/offline/tasks")
        self.assertEqual(denied.status_code, 401)
        self.assertEqual(denied.headers.get("cache-control"), "no-store, private")
        self.client.cookies.set("user_id", make_session_cookie(self.user_a_id))
        invalid = self.client.post("/api/offline/task-state", json={
            "action_id": "not-a-uuid", "task_item_id": 1, "is_done": True, "expected_user_id": self.user_a_id, "expected_family_id": self.family_a_id,
        })
        self.assertEqual(invalid.status_code, 400)

    def test_task_toggle_can_return_to_home_dashboard(self):
        with self.TestSessionLocal() as db:
            item = models.TaskItem(
                family_id=self.family_a_id, owner_id=self.user_a_id,
                title="Home checklist task", is_shared=True, is_done=False,
                due_date="",
            )
            db.add(item)
            db.commit()
            item_id = item.id

        response = self.client.post(
            f"/taskitem/toggle/{item_id}",
            data={"return_tab": "today"},
            follow_redirects=False,
        )
        self.assertEqual(response.status_code, 303)
        self.assertEqual(response.headers.get("location"), "/?tab=today", self.family_a_id)
        with self.TestSessionLocal() as db:
            item = db.query(models.TaskItem).filter_by(id=item_id).one()
            self.assertTrue(item.is_done)


    def test_today_can_complete_shared_task_when_tasks_module_is_disabled(self):
        with self.TestSessionLocal() as db:
            user = db.query(models.User).filter_by(id=self.user_a_id).one()
            user.show_tasks = False
            shared = models.TaskItem(
                family_id=self.family_a_id, owner_id=self.user_b_id,
                title="Assigned family task", is_shared=True, is_done=False,
            )
            private = models.TaskItem(
                family_id=self.family_a_id, owner_id=self.user_b_id,
                title="Private family task", is_shared=False, is_done=False,
            )
            db.add_all([shared, private])
            db.commit()
            shared_id, private_id = shared.id, private.id

        allowed = self.client.post(
            f"/taskitem/toggle/{shared_id}",
            data={"return_tab": "today"},
            follow_redirects=False,
        )
        self.assertEqual(allowed.status_code, 303)
        self.assertEqual(allowed.headers.get("location"), "/?tab=today")

        denied = self.client.post(
            f"/taskitem/toggle/{private_id}",
            data={"return_tab": "today"},
            follow_redirects=False,
        )
        self.assertEqual(denied.status_code, 303)
        with self.TestSessionLocal() as db:
            self.assertTrue(db.query(models.TaskItem).filter_by(id=shared_id).one().is_done)
            self.assertFalse(db.query(models.TaskItem).filter_by(id=private_id).one().is_done)

    def test_task_batch_completion_archives_selected_and_moves_or_deletes_remaining(self):
        with self.TestSessionLocal() as db:
            task_list = models.TaskList(
                family_id=self.family_a_id, owner_id=self.user_a_id,
                title="Weekly household tasks", is_shared=True,
            )
            db.add(task_list)
            db.flush()
            completed = models.TaskItem(
                list_id=task_list.id, family_id=self.family_a_id,
                owner_id=self.user_a_id, title="Completed item", is_shared=True,
            )
            remaining = models.TaskItem(
                list_id=task_list.id, family_id=self.family_a_id,
                owner_id=self.user_a_id, title="Move this item", is_shared=True,
            )
            db.add_all([completed, remaining])
            db.flush()
            db.add(models.OfflineTaskOperation(
                action_id="b1234567-1234-4234-8234-123456789abc",
                user_id=self.user_a_id, family_id=self.family_a_id,
                task_item_id=remaining.id, desired_is_done=False,
                applied_at=datetime.now(),
            ))
            db.commit()
            list_id, completed_id, remaining_id = task_list.id, completed.id, remaining.id

        response = self.client.post("/tasks/complete_batch", data={
            "list_id": str(list_id), "done_ids": str(completed_id),
            "undone_action": "move_one", "common_date": "2027-01-15",
        }, follow_redirects=False)
        self.assertEqual(response.status_code, 303)
        with self.TestSessionLocal() as db:
            completed = db.query(models.TaskItem).filter_by(id=completed_id).one()
            remaining = db.query(models.TaskItem).filter_by(id=remaining_id).one()
            task_list = db.query(models.TaskList).filter_by(id=list_id).one()
            self.assertTrue(completed.is_done)
            self.assertTrue(completed.is_archived)
            self.assertEqual(remaining.due_date, "2027-01-15")
            self.assertFalse(remaining.is_archived)
            self.assertFalse(task_list.is_archived)

        response = self.client.post("/tasks/complete_batch", data={
            "list_id": str(list_id), "done_ids": "",
            "undone_action": "delete", "common_date": "",
        }, follow_redirects=False)
        self.assertEqual(response.status_code, 303)
        with self.TestSessionLocal() as db:
            self.assertIsNone(db.query(models.TaskItem).filter_by(id=remaining_id).first())
            self.assertEqual(
                db.query(models.OfflineTaskOperation).filter_by(task_item_id=remaining_id).count(),
                0,
            )
            self.assertTrue(db.query(models.TaskList).filter_by(id=list_id).one().is_archived)

    def test_month_end_calendar_reminder_advances_without_losing_anchor_day(self):
        with self.TestSessionLocal() as db:
            reminder = models.CalendarReminder(
                family_id=self.family_a_id, owner_id=self.user_a_id,
                title="Month-end reminder", remind_at="2027-01-31T09:30",
                repeat_interval="monthly", repeat_anchor_day=31, is_shared=True,
            )
            db.add(reminder)
            db.commit()
            reminder_id = reminder.id

        first = self.client.post(f"/cal/done/{reminder_id}", follow_redirects=False)
        self.assertEqual(first.status_code, 303)
        with self.TestSessionLocal() as db:
            reminder = db.query(models.CalendarReminder).filter_by(id=reminder_id).one()
            self.assertEqual(reminder.remind_at, "2027-02-28T09:30")
            self.assertEqual(reminder.repeat_anchor_day, 31)

        second = self.client.post(f"/cal/done/{reminder_id}", follow_redirects=False)
        self.assertEqual(second.status_code, 303)
        with self.TestSessionLocal() as db:
            reminder = db.query(models.CalendarReminder).filter_by(id=reminder_id).one()
            self.assertEqual(reminder.remind_at, "2027-03-31T09:30")
            self.assertEqual(reminder.repeat_anchor_day, 31)

    def test_splitting_private_task_list_keeps_child_tasks_private(self):
        with self.TestSessionLocal() as db:
            task_list = models.TaskList(
                family_id=self.family_a_id, owner_id=self.user_a_id,
                title="Private list", is_shared=False,
            )
            db.add(task_list)
            db.flush()
            item = models.TaskItem(
                list_id=task_list.id, family_id=self.family_a_id,
                owner_id=self.user_a_id, title="Private task",
                is_shared=False,
            )
            db.add(item)
            db.commit()
            list_id, item_id = task_list.id, item.id

        response = self.client.post(
            "/tasks/complete_batch",
            data={"list_id": str(list_id), "done_ids": "",
                  "undone_action": "move_one", "common_date": "2026-12-15",
                  "split_list": "1"},
            follow_redirects=False,
        )
        self.assertEqual(response.status_code, 303)
        with self.TestSessionLocal() as db:
            item = db.query(models.TaskItem).filter_by(id=item_id).one()
            self.assertIsNone(item.list_id)
            self.assertFalse(item.is_shared)

    def test_birthday_rejects_invalid_date(self):
        response = self.client.post(
            "/bday/add",
            data={"person_name": "Test person", "birth_date": "not-a-date"},
            follow_redirects=False,
        )
        self.assertEqual(response.status_code, 303)
        with self.TestSessionLocal() as db:
            self.assertEqual(
                db.query(models.Birthday).filter_by(family_id=self.family_a_id).count(),
                0,
            )


    def test_private_assistant_message_cannot_be_imported_or_forwarded_by_another_member(self):
        with self.TestSessionLocal() as db:
            room = models.ChatRoom(
                family_id=self.family_a_id, owner_id=self.user_a_id,
                title="Private assistant", chat_type="assistant",
            )
            db.add(room)
            db.flush()
            message = models.ChatMessage(
                room_id=room.id, family_id=self.family_a_id,
                sender_id=self.user_a_id, sender_name="Assistant",
                text="🛒 Список покупок:\\n\\n• Secret product",
            )
            db.add(message)
            db.commit()
            message_id = message.id

        self.client.cookies.set("user_id", make_session_cookie(self.user_b_id))
        self.client.post(f"/shopping/import_from_chat/{message_id}", follow_redirects=False)
        self.client.post(
            f"/chat/forward_list/{message_id}",
            data={"target_user_id": str(self.user_a_id)},
            follow_redirects=False,
        )
        with self.TestSessionLocal() as db:
            self.assertEqual(
                db.query(models.ShoppingItem).filter_by(family_id=self.family_a_id).count(),
                0,
            )
            self.assertEqual(
                db.query(models.ChatRoom).filter(
                    models.ChatRoom.family_id == self.family_a_id,
                    models.ChatRoom.chat_type == "assistant",
                    models.ChatRoom.owner_id == self.user_a_id,
                ).count(),
                1,
            )
            self.assertEqual(db.query(models.ChatMessage).count(), 1)


    def test_chat_send_rejects_oversized_text(self):
        with self.TestSessionLocal() as db:
            room = models.ChatRoom(
                family_id=self.family_a_id, title="Family room",
                chat_type="group", member_ids="",
            )
            db.add(room)
            db.commit()
            room_id = room.id

        response = self.client.post(
            "/api/chat/send",
            data={"room_id": room_id, "text": "x" * 10001},
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json().get("status"), "error")
        with self.TestSessionLocal() as db:
            self.assertEqual(db.query(models.ChatMessage).count(), 0)

    def test_voice_send_rejects_negative_duration_without_saving_file(self):
        with tempfile.TemporaryDirectory() as upload_dir:
            original_upload_dir = main_module.VOICE_UPLOAD_DIR
            main_module.VOICE_UPLOAD_DIR = upload_dir
            try:
                with self.TestSessionLocal() as db:
                    room = models.ChatRoom(
                        family_id=self.family_a_id, title="Family room",
                        chat_type="group", member_ids="",
                    )
                    db.add(room)
                    db.commit()
                    room_id = room.id

                response = self.client.post(
                    "/api/chat/voice",
                    data={"room_id": str(room_id), "duration": "-1", "waveform": "[]"},
                    files={"audio": ("voice.webm", b"private-audio", "audio/webm")},
                )
                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.json().get("status"), "error")
                self.assertEqual(list(Path(upload_dir).iterdir()), [])
                with self.TestSessionLocal() as db:
                    self.assertEqual(db.query(models.ChatMessage).count(), 0)
            finally:
                main_module.VOICE_UPLOAD_DIR = original_upload_dir


    def test_shopping_rejects_javascript_product_url(self):
        response = self.client.post(
            "/shopping/add",
            data={"name": "Unsafe link", "max_price": "10",
                  "product_url": "javascript:alert(1)"},
            follow_redirects=False,
        )
        self.assertEqual(response.status_code, 303)
        with self.TestSessionLocal() as db:
            item = db.query(models.ShoppingItem).filter_by(
                family_id=self.family_a_id, name="Unsafe link"
            ).one()
            self.assertEqual(item.product_url, "")

    def test_shopping_keeps_https_product_url(self):
        response = self.client.post(
            "/shopping/add",
            data={"name": "Safe link", "max_price": "10",
                  "product_url": "https://example.com/item"},
            follow_redirects=False,
        )
        self.assertEqual(response.status_code, 303)
        with self.TestSessionLocal() as db:
            item = db.query(models.ShoppingItem).filter_by(
                family_id=self.family_a_id, name="Safe link"
            ).one()
            self.assertEqual(item.product_url, "https://example.com/item")


    def test_scheduled_push_queue_is_persistent_idempotent_and_retries_failed_delivery(self):
        from datetime import datetime

        class FailedPush:
            def send_push_to_users(self, user_ids, title, body, url, db, **kwargs):
                return set()

        original_push = main_module.push_service
        original_now = main_module.realtime.now_msk
        fixed_now = datetime(2026, 12, 15, 12, 0)
        try:
            main_module.push_service = FailedPush()
            # Fix the clock before queue creation so the item is due at dispatch time.
            main_module.realtime.now_msk = lambda: fixed_now
            with self.TestSessionLocal() as db:
                main_module._queue_scheduled_push(db, "test-event-unique", [self.user_a_id], "Reminder", "Body", "/?tab=today", self.family_a_id)
                main_module._queue_scheduled_push(db, "test-event-unique", [self.user_a_id], "Reminder", "Body", "/?tab=today", self.family_a_id)
                rows = db.query(models.ScheduledPushDelivery).filter_by(event_key=f"f{self.family_a_id}_test-event-unique").all()
                self.assertEqual(len(rows), 1)
                self.assertEqual(rows[0].status, "pending")
                main_module._dispatch_scheduled_pushes(db)
                row = db.query(models.ScheduledPushDelivery).filter_by(event_key=f"f{self.family_a_id}_test-event-unique").one()
                self.assertEqual(row.status, "pending")
                self.assertEqual(row.attempts, 1)
                self.assertGreater(row.next_attempt_at, fixed_now)
        finally:
            main_module.push_service = original_push
            main_module.realtime.now_msk = original_now

    def test_scheduled_push_queue_recovers_expired_worker_lease(self):
        from datetime import datetime, timedelta

        class SuccessfulPush:
            def __init__(self):
                self.calls = 0
            def send_push_to_users(self, user_ids, title, body, url, db, **kwargs):
                self.calls += 1
                return set(user_ids)

        original_push = main_module.push_service
        original_now = main_module.realtime.now_msk
        recorder = SuccessfulPush()
        fixed_now = datetime(2026, 12, 15, 12, 0)
        try:
            main_module.push_service = recorder
            main_module.realtime.now_msk = lambda: fixed_now
            with self.TestSessionLocal() as db:
                db.add(models.ScheduledPushDelivery(
                    event_key="f%d_expired-lease-event" % self.family_a_id, user_id=self.user_a_id, family_id=self.family_a_id,
                    title="Reminder", body="Body", url="/",
                    status="sending", attempts=0,
                    next_attempt_at=fixed_now - timedelta(seconds=1),
                ))
                db.commit()
                main_module._dispatch_scheduled_pushes(db)
                row = db.query(models.ScheduledPushDelivery).filter_by(event_key="f%d_expired-lease-event" % self.family_a_id).one()
                self.assertEqual(row.status, "sent")
                self.assertEqual(recorder.calls, 1)
        finally:
            main_module.push_service = original_push
            main_module.realtime.now_msk = original_now

    def test_scheduled_push_queue_marks_successful_delivery_once(self):
        from datetime import datetime

        class SuccessfulPush:
            def send_push_to_users(self, user_ids, title, body, url, db, **kwargs):
                return set(user_ids)

        original_push = main_module.push_service
        original_now = main_module.realtime.now_msk
        try:
            main_module.push_service = SuccessfulPush()
            main_module.realtime.now_msk = lambda: datetime(2026, 12, 15, 12, 0)
            with self.TestSessionLocal() as db:
                main_module._queue_scheduled_push(db, "test-success-event", [self.user_a_id], "Reminder", "Body", "/", self.family_a_id)
                main_module._dispatch_scheduled_pushes(db)
                row = db.query(models.ScheduledPushDelivery).filter_by(event_key=f"f{self.family_a_id}_test-success-event").one()
                self.assertEqual(row.status, "sent")
                self.assertIsNotNone(row.sent_at)
                self.assertEqual(row.attempts, 0)
        finally:
            main_module.push_service = original_push
            main_module.realtime.now_msk = original_now
    def test_health_push_targets_only_members_with_health_module_enabled(self):
        from datetime import datetime

        class PushRecorder:
            def __init__(self):
                self.targets = []

            def send_push_to_users(self, user_ids, title, body, url, db, **kwargs):
                self.targets.append((list(user_ids), title, body, url))

        with self.TestSessionLocal() as db:
            member = db.query(models.User).filter_by(id=self.user_b_id).one()
            member.show_health = False
            db.add(models.ActiveTreatmentCourse(
                family_id=self.family_a_id, patient_name="Family member",
                medicine_name="Medicine", dosage="1 tablet",
                interval_hours=8, next_dose_at=datetime(2026, 12, 13, 12, 0),
                is_active=True,
            ))
            db.commit()

        original_push = main_module.push_service
        original_now = main_module.realtime.now_msk
        recorder = PushRecorder()
        try:
            main_module.push_service = recorder
            main_module.realtime.now_msk = lambda: datetime(2026, 12, 13, 12, 0)
            main_module._run_scheduled_push_tick()
        finally:
            main_module.push_service = original_push
            main_module.realtime.now_msk = original_now

        self.assertEqual(len(recorder.targets), 1)
        self.assertEqual(recorder.targets[0][0], [self.user_a_id])


    def test_home_dashboard_counts_single_and_list_tasks_completed_today(self):
        now = main_module.realtime.now_msk()
        with self.TestSessionLocal() as db:
            db.add_all([
                models.TaskItem(
                    family_id=self.family_a_id, owner_id=self.user_a_id,
                    title="Completed single task", is_shared=True,
                    is_done=True, completed_at=now, due_date="",
                ),
                models.TaskItem(
                    family_id=self.family_a_id, owner_id=self.user_a_id,
                    title="Open single task", is_shared=True,
                    is_done=False, due_date="",
                ),
            ])
            task_list = models.TaskList(
                family_id=self.family_a_id, owner_id=self.user_a_id,
                title="Family list", is_shared=True, is_archived=False,
            )
            db.add(task_list)
            db.flush()
            db.add_all([
                models.TaskItem(
                    list_id=task_list.id, family_id=self.family_a_id,
                    owner_id=self.user_a_id, title="Completed list task",
                    is_shared=True, is_done=True, completed_at=now,
                    is_archived=False, due_date="",
                ),
                models.TaskItem(
                    list_id=task_list.id, family_id=self.family_a_id,
                    owner_id=self.user_a_id, title="Open list task",
                    is_shared=True, is_done=False, is_archived=False,
                    due_date="",
                ),
            ])
            db.commit()

        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertIn("2 из 4", response.text)
        self.assertIn("Open single task", response.text)
        self.assertIn("Open list task", response.text)
        today_html = response.text.split('<div id="today"', 1)[1].split('<div id="shopping"', 1)[0]
        self.assertIn("Completed single task", today_html)
        self.assertIn("Completed list task", today_html)

    def test_today_shows_all_tasks_in_collapsible_compact_list(self):
        now = main_module.realtime.now_msk()
        with self.TestSessionLocal() as db:
            db.add_all([
                models.TaskItem(
                    family_id=self.family_a_id, owner_id=self.user_a_id,
                    title=f"Dashboard task {index}", is_shared=True,
                    is_done=False, due_date="",
                )
                for index in range(1, 9)
            ])
            db.commit()

        response = self.client.get("/?tab=today")
        self.assertEqual(response.status_code, 200)
        today_html = response.text.split('<div id="today"', 1)[1].split('<div id="shopping"', 1)[0]
        self.assertIn('aria-label="8 активных задач">8</span>', today_html)
        self.assertIn('<details class="today-fold"', today_html)
        for index in range(1, 9):
            self.assertIn(f"Dashboard task {index}", today_html)
        self.assertNotIn("displayed_today_tasks", today_html)
        self.assertIn('class="secondary today-check"', today_html)

    def test_home_does_not_expose_private_recipe_through_meal_plans(self):
        with self.TestSessionLocal() as db:
            recipe = models.Recipe(
                family_id=self.family_a_id, owner_id=self.user_a_id,
                category="Dinner", title="Secret private dish",
                ingredients="Secret ingredient", instructions="Secret steps",
                is_shared=False,
            )
            db.add(recipe)
            db.flush()
            db.add_all([
                models.WeeklyMealPlan(
                    family_id=self.family_a_id, day_index=0,
                    meal_type="dinner", recipe_id=recipe.id,
                ),
                models.DatedMealPlan(
                    family_id=self.family_a_id, plan_date="2026-12-14",
                    meal_type="dinner", recipe_id=recipe.id,
                ),
            ])
            db.commit()

        self.client.cookies.set("user_id", make_session_cookie(self.user_b_id))
        response = self.client.get("/?tab=shopping")
        self.assertEqual(response.status_code, 200)
        self.assertNotIn("Secret private dish", response.text)
        self.assertNotIn("Secret ingredient", response.text)

    def test_home_does_not_expose_archived_tasks_from_private_list(self):
        with self.TestSessionLocal() as db:
            task_list = models.TaskList(
                family_id=self.family_a_id, owner_id=self.user_a_id,
                title="Secret list", is_shared=False, is_archived=True,
            )
            db.add(task_list)
            db.flush()
            db.add(models.TaskItem(
                list_id=task_list.id, family_id=self.family_a_id,
                owner_id=self.user_a_id, title="Secret archived task",
                is_shared=True, is_done=True, is_archived=True,
            ))
            db.commit()

        self.client.cookies.set("user_id", make_session_cookie(self.user_b_id))
        response = self.client.get("/?tab=tasks")
        self.assertEqual(response.status_code, 200)
        self.assertNotIn("Secret archived task", response.text)


    def test_notification_settings_ignore_invalid_mute_time(self):
        response = self.client.post(
            "/profile/notifications",
            data={"mute_time": "25:90", "push_enabled": "on"},
            follow_redirects=False,
        )
        self.assertEqual(response.status_code, 303)
        with self.TestSessionLocal() as db:
            user = db.query(models.User).filter_by(id=self.user_a_id).one()
            self.assertIsNone(user.mute_until)
            self.assertTrue(user.push_enabled)


    def test_deleting_private_recipe_does_not_publish_its_title_in_meal_plan(self):
        with self.TestSessionLocal() as db:
            recipe = models.Recipe(
                family_id=self.family_a_id, owner_id=self.user_a_id,
                category="Dinner", title="Confidential recipe",
                ingredients="Private ingredient", instructions="",
                is_shared=False,
            )
            db.add(recipe)
            db.flush()
            db.add(models.WeeklyMealPlan(
                family_id=self.family_a_id, day_index=1,
                meal_type="dinner", recipe_id=recipe.id,
            ))
            recipe_id = recipe.id
            db.commit()

        self.client.post(f"/recipe/delete/{recipe_id}", follow_redirects=False)
        with self.TestSessionLocal() as db:
            plan = db.query(models.WeeklyMealPlan).filter_by(family_id=self.family_a_id).one()
            self.assertIsNone(plan.recipe_id)
            self.assertEqual(plan.custom_title, "")


    def test_private_assistant_edit_and_delete_events_are_owner_only(self):
        class BroadcastRecorder:
            def __init__(self):
                self.user_calls = []
                self.family_calls = []

            async def broadcast_to_users(self, family_id, user_ids, payload):
                self.user_calls.append((family_id, set(user_ids), payload))

            async def broadcast_to_family(self, family_id, payload):
                self.family_calls.append((family_id, payload))

        with self.TestSessionLocal() as db:
            room = models.ChatRoom(
                family_id=self.family_a_id, owner_id=self.user_a_id,
                title="Private assistant", chat_type="assistant",
            )
            db.add(room)
            db.flush()
            message = models.ChatMessage(
                room_id=room.id, family_id=self.family_a_id,
                sender_id=self.user_a_id, sender_name="User",
                text="Private message",
            )
            db.add(message)
            db.commit()
            message_id = message.id

        recorder = BroadcastRecorder()
        original_manager = main_module.realtime.manager
        main_module.realtime.manager = recorder
        try:
            self.client.post(
                f"/api/chat/edit/{message_id}",
                data={"text": "Edited private message"},
            )
            self.client.post(
                f"/api/chat/delete/{message_id}",
                data={"scope": "all"},
            )
        finally:
            main_module.realtime.manager = original_manager

        self.assertEqual(len(recorder.family_calls), 0)
        self.assertEqual(len(recorder.user_calls), 2)
        self.assertTrue(all(call[1] == {self.user_a_id} for call in recorder.user_calls))

    def test_shopping_completion_only_deletes_owners_assistant_batch_message(self):
        with self.TestSessionLocal() as db:
            room_a = models.ChatRoom(
                family_id=self.family_a_id, owner_id=self.user_a_id,
                title="Assistant A", chat_type="assistant",
            )
            room_b = models.ChatRoom(
                family_id=self.family_a_id, owner_id=self.user_b_id,
                title="Assistant B", chat_type="assistant",
            )
            db.add_all([room_a, room_b])
            db.flush()
            item = models.ShoppingItem(
                family_id=self.family_a_id, name="Milk",
                is_bought=False, batch_id="same-batch",
            )
            msg_a = models.ChatMessage(
                room_id=room_a.id, family_id=self.family_a_id,
                sender_id=self.user_a_id, sender_name="Assistant",
                text="List A", shopping_batch_id="same-batch",
            )
            msg_b = models.ChatMessage(
                room_id=room_b.id, family_id=self.family_a_id,
                sender_id=self.user_b_id, sender_name="Assistant",
                text="List B", shopping_batch_id="same-batch",
            )
            db.add_all([item, msg_a, msg_b])
            db.commit()
            item_id, msg_a_id, msg_b_id = item.id, msg_a.id, msg_b.id

        response = self.client.post(
            f"/shopping/toggle/{item_id}",
            data={"actual_spent": "0"},
            follow_redirects=False,
        )
        self.assertEqual(response.status_code, 303)
        with self.TestSessionLocal() as db:
            purchased_item = db.query(models.ShoppingItem).filter_by(id=item_id).one()
            self.assertTrue(purchased_item.is_bought, "shopping item was not toggled")
            msg_a = db.query(models.ChatMessage).filter_by(id=msg_a_id).one()
            msg_b = db.query(models.ChatMessage).filter_by(id=msg_b_id).one()
            self.assertIsNotNone(msg_a.deleted_at)
            self.assertIsNone(msg_b.deleted_at)


    def test_quick_status_reaches_only_members_who_allow_statuses(self):
        class RealtimeRecorder:
            def __init__(self):
                self.calls = []

            async def broadcast_to_users(self, family_id, user_ids, payload):
                self.calls.append((family_id, set(user_ids), payload))

        class PushRecorder:
            def __init__(self):
                self.calls = []

            def send_push_to_users(self, user_ids, title, body, url, db, **kwargs):
                self.calls.append(list(user_ids))

        with self.TestSessionLocal() as db:
            member = db.query(models.User).filter_by(id=self.user_b_id).one()
            member.show_statuses = False
            db.commit()

        original_manager = main_module.realtime.manager
        original_push = main_module.push_service
        realtime_recorder = RealtimeRecorder()
        push_recorder = PushRecorder()
        main_module.realtime.manager = realtime_recorder
        main_module.push_service = push_recorder
        try:
            self.client.post("/status/send", data={"status_text": "At work"})
        finally:
            main_module.realtime.manager = original_manager
            main_module.push_service = original_push

        self.assertEqual(len(realtime_recorder.calls), 1)
        self.assertEqual(realtime_recorder.calls[0][1], {self.user_a_id})
        self.assertEqual(push_recorder.calls, [])


    def test_chat_events_exclude_family_members_without_chat_module(self):
        class BroadcastRecorder:
            def __init__(self):
                self.user_calls = []
                self.family_calls = []

            async def broadcast_to_users(self, family_id, user_ids, payload):
                self.user_calls.append((family_id, set(user_ids), payload))

            async def broadcast_to_family(self, family_id, payload):
                self.family_calls.append((family_id, payload))

        class PushRecorder:
            def __init__(self):
                self.calls = []

            def send_push_to_users(self, user_ids, title, body, url, db, **kwargs):
                self.calls.append(list(user_ids))

        with self.TestSessionLocal() as db:
            member = db.query(models.User).filter_by(id=self.user_b_id).one()
            member.show_chat = False
            room = models.ChatRoom(
                family_id=self.family_a_id, title="Family room",
                chat_type="group", member_ids="",
            )
            db.add(room)
            db.commit()
            room_id = room.id

        original_manager = main_module.realtime.manager
        original_push = main_module.push_service
        broadcast = BroadcastRecorder()
        push = PushRecorder()
        try:
            main_module.realtime.manager = broadcast
            main_module.push_service = push
            response = self.client.post(
                "/api/chat/send",
                data={"room_id": room_id, "text": "Visible only to chat-enabled members"},
            )
        finally:
            main_module.realtime.manager = original_manager
            main_module.push_service = original_push

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json().get("status"), "ok")
        self.assertEqual(broadcast.family_calls, [])
        self.assertEqual(broadcast.user_calls[0][1], {self.user_a_id})
        self.assertEqual(push.calls, [])


    def test_home_does_not_expose_active_child_task_from_private_list(self):
        with self.TestSessionLocal() as db:
            task_list = models.TaskList(
                family_id=self.family_a_id, owner_id=self.user_a_id,
                title="Secret active list", is_shared=False,
            )
            db.add(task_list)
            db.flush()
            db.add(models.TaskItem(
                list_id=task_list.id, family_id=self.family_a_id,
                owner_id=self.user_a_id, title="Secret active child",
                is_shared=True, is_done=False, is_archived=False,
            ))
            db.commit()

        self.client.cookies.set("user_id", make_session_cookie(self.user_b_id))
        response = self.client.get("/?tab=tasks")
        self.assertEqual(response.status_code, 200)
        self.assertNotIn("Secret active child", response.text)


    def test_push_subscription_rejects_local_and_insecure_endpoints(self):
        for endpoint in ("http://push.example.com/sub", "https://127.0.0.1/push", "https://metadata.google.internal/latest"):
            response = self.client.post(
                "/api/push/subscribe",
                json={
                    "endpoint": endpoint,
                    "keys": {"p256dh": "A" * 87, "auth": "B" * 22},
                },
            )
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.json().get("status"), "error")
        with self.TestSessionLocal() as db:
            self.assertEqual(db.query(models.PushSubscription).count(), 0)

    def test_push_subscription_accepts_https_public_endpoint(self):
        response = self.client.post(
            "/api/push/subscribe",
            json={
                "endpoint": "https://fcm.googleapis.com/subscription/123",
                "keys": {"p256dh": "A" * 87, "auth": "B" * 22},
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json().get("status"), "ok")
        with self.TestSessionLocal() as db:
            subscription = db.query(models.PushSubscription).one()
            self.assertEqual(subscription.user_id, self.user_a_id)
            self.assertEqual(subscription.endpoint, "https://fcm.googleapis.com/subscription/123")
            user = db.query(models.User).filter_by(id=self.user_a_id).one()
            self.assertTrue(user.push_enabled)

    def test_push_setup_reenables_server_delivery_after_explicit_device_opt_in(self):
        with self.TestSessionLocal() as db:
            user = db.query(models.User).filter_by(id=self.user_a_id).one()
            user.push_enabled = False
            db.commit()

        response = self.client.post(
            "/api/push/subscribe",
            json={
                "endpoint": "https://fcm.googleapis.com/subscription/opt-in",
                "keys": {"p256dh": "C" * 87, "auth": "D" * 22},
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json().get("status"), "ok")
        with self.TestSessionLocal() as db:
            user = db.query(models.User).filter_by(id=self.user_a_id).one()
            self.assertTrue(user.push_enabled)

    def test_push_subscription_rejects_arbitrary_public_hosts_to_prevent_ssrf(self):
        response = self.client.post(
            "/api/push/subscribe",
            json={
                "endpoint": "https://attacker.example/subscription/123",
                "keys": {"p256dh": "A" * 87, "auth": "B" * 22},
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json().get("status"), "error")
        with self.TestSessionLocal() as db:
            self.assertEqual(db.query(models.PushSubscription).count(), 0)

    def test_push_subscription_accepts_supported_browser_provider_hosts(self):
        for host in (
            "fcm.googleapis.com",
            "updates.push.services.mozilla.com",
            "web.push.apple.com",
            "wns2-example.notify.windows.com",
        ):
            with self.subTest(host=host):
                response = self.client.post(
                    "/api/push/subscribe",
                    json={
                        "endpoint": f"https://{host}/subscription/test",
                        "keys": {"p256dh": "A" * 87, "auth": "B" * 22},
                    },
                )
                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.json().get("status"), "ok")
        with self.TestSessionLocal() as db:
            self.assertEqual(db.query(models.PushSubscription).count(), 4)

    def test_push_delivery_removes_legacy_untrusted_endpoint_without_network_call(self):
        with self.TestSessionLocal() as db:
            legacy = models.PushSubscription(
                user_id=self.user_a_id,
                endpoint="https://attacker.example/legacy-subscription",
                p256dh="A" * 87,
                auth="B" * 22,
            )
            db.add(legacy)
            db.commit()
            delivered = push_service._deliver_to_subscriptions(
                [legacy], "Test", "Body", "/", db
            )
            self.assertEqual(delivered, set())
            self.assertEqual(db.query(models.PushSubscription).count(), 0)

    def test_push_subscription_rejects_non_object_json(self):
        response = self.client.post("/api/push/subscribe", json=["not", "an", "object"])
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json().get("status"), "error")
        with self.TestSessionLocal() as db:
            self.assertEqual(db.query(models.PushSubscription).count(), 0)


    def test_push_test_endpoint_requires_authentication(self):
        self.client.cookies.clear()
        response = self.client.post("/api/push/test")
        self.assertEqual(response.status_code, 401)

    def test_push_test_endpoint_requires_registered_device(self):
        response = self.client.post("/api/push/test")
        self.assertEqual(response.status_code, 409)
        self.assertIn("подключите", response.json()["message"].lower())

    def test_push_test_endpoint_requires_push_to_be_enabled(self):
        with self.TestSessionLocal() as db:
            user = db.query(models.User).filter_by(id=self.user_a_id).one()
            user.push_enabled = False
            db.add(models.PushSubscription(
                user_id=self.user_a_id,
                endpoint="https://fcm.googleapis.com/subscription/test-disabled",
                p256dh="A" * 87, auth="B" * 22,
            ))
            db.commit()
        response = self.client.post("/api/push/test")
        self.assertEqual(response.status_code, 409)
        self.assertIn("включите", response.json()["message"].lower())

    def test_push_test_endpoint_respects_active_quiet_hours(self):
        with self.TestSessionLocal() as db:
            user = db.query(models.User).filter_by(id=self.user_a_id).one()
            user.mute_until = main_module.realtime.now_msk() + timedelta(hours=1)
            db.add(models.PushSubscription(
                user_id=self.user_a_id,
                endpoint="https://fcm.googleapis.com/subscription/test-muted",
                p256dh="A" * 87, auth="B" * 22,
            ))
            db.commit()
        response = self.client.post("/api/push/test")
        self.assertEqual(response.status_code, 409)
        self.assertIn("тишины", response.json()["message"].lower())

    def test_push_test_endpoint_sends_only_to_current_users_devices(self):
        with self.TestSessionLocal() as db:
            db.add(models.PushSubscription(
                user_id=self.user_a_id,
                endpoint="https://fcm.googleapis.com/subscription/test-current",
                p256dh="A" * 87, auth="B" * 22,
            ))
            db.add(models.PushSubscription(
                user_id=self.user_b_id,
                endpoint="https://fcm.googleapis.com/subscription/test-other",
                p256dh="C" * 87, auth="D" * 22,
            ))
            db.commit()
        with patch.object(push_service, "send_push_to_users", return_value={self.user_a_id}) as send:
            response = self.client.post("/api/push/test")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "ok")
        args = send.call_args.args
        self.assertEqual(args[0], [self.user_a_id])
        self.assertEqual(args[3], "/?tab=settings")
        self.assertEqual(send.call_args.kwargs["category"], "general")
        self.assertTrue(send.call_args.kwargs["tag"].startswith(f"push_test_{self.user_a_id}_"))

    def test_push_test_endpoint_reports_server_delivery_failure(self):
        with self.TestSessionLocal() as db:
            db.add(models.PushSubscription(
                user_id=self.user_a_id,
                endpoint="https://fcm.googleapis.com/subscription/test-failed",
                p256dh="A" * 87, auth="B" * 22,
            ))
            db.commit()
        with patch.object(push_service, "send_push_to_users", return_value=set()):
            response = self.client.post("/api/push/test")
        self.assertEqual(response.status_code, 502)
        self.assertEqual(response.json()["status"], "error")

    def test_treatment_dose_can_return_to_home_dashboard(self):
        with self.TestSessionLocal() as db:
            course = models.ActiveTreatmentCourse(
                family_id=self.family_a_id, patient_name="Patient",
                medicine_name="Medicine", dosage="1 tablet",
                interval_hours=8, next_dose_at=main_module.realtime.now_msk(),
                is_active=True,
            )
            db.add(course)
            db.commit()
            course_id = course.id

        response = self.client.post(
            f"/health/treatment/dose/{course_id}",
            data={"return_tab": "today"},
            follow_redirects=False,
        )
        self.assertEqual(response.status_code, 303)
        self.assertEqual(response.headers.get("location"), "/?tab=today", self.family_a_id)
        with self.TestSessionLocal() as db:
            course = db.query(models.ActiveTreatmentCourse).filter_by(id=course_id).one()
            self.assertGreater(course.next_dose_at, main_module.realtime.now_msk())


    def test_stopping_treatment_clears_due_time_and_pending_reminder(self):
        now = main_module.realtime.now_msk()
        with self.TestSessionLocal() as db:
            course = models.ActiveTreatmentCourse(
                family_id=self.family_a_id, created_by_user_id=self.user_a_id,
                patient_name="Patient", medicine_name="Stop medicine", dosage="1 tablet",
                interval_hours=8, next_dose_at=now - timedelta(minutes=5),
                pending_dose_at=now + timedelta(minutes=10), reminder_count=2,
                is_active=True,
            )
            db.add(course)
            db.commit()
            course_id = course.id

        response = self.client.post(f"/health/treatment/stop/{course_id}", follow_redirects=False)
        self.assertEqual(response.status_code, 303)
        with self.TestSessionLocal() as db:
            course = db.query(models.ActiveTreatmentCourse).filter_by(id=course_id).one()
            self.assertFalse(course.is_active)
            self.assertIsNone(course.next_dose_at)
            self.assertIsNone(course.pending_dose_at)
            self.assertEqual(course.reminder_count, 2)

    def test_stopped_treatment_course_is_excluded_from_reminder_scheduler(self):
        now = main_module.realtime.now_msk().replace(second=0, microsecond=0)
        with self.TestSessionLocal() as db:
            course = models.ActiveTreatmentCourse(
                family_id=self.family_a_id, created_by_user_id=self.user_a_id,
                patient_name="Patient", medicine_name="Stopped medicine", dosage="1",
                interval_hours=8, next_dose_at=now - timedelta(minutes=1),
                pending_dose_at=None, is_active=False,
            )
            db.add(course)
            db.commit()

        queued = []
        def capture_queue(db, event_key, user_ids, title, body, url, family_id, category="general"):
            queued.append({"event_key": event_key, "category": category})

        with patch.object(main_module.realtime, "now_msk", return_value=now), patch.object(
            main_module, "_queue_scheduled_push", side_effect=capture_queue
        ), patch.object(main_module, "_dispatch_scheduled_pushes", return_value=None):
            main_module._run_scheduled_push_tick()

        self.assertFalse(any(item["category"] == "health" and item["event_key"].startswith("med_") for item in queued))

    def test_final_treatment_dose_completes_course_and_clears_reminders(self):
        import json
        now = main_module.realtime.now_msk()
        scheduled = (now - timedelta(minutes=1)).strftime("%Y-%m-%dT%H:%M:%S")
        with self.TestSessionLocal() as db:
            course = models.ActiveTreatmentCourse(
                family_id=self.family_a_id, created_by_user_id=self.user_a_id,
                patient_name="Patient", medicine_name="Final dose medicine", dosage="1",
                interval_hours=24, next_dose_at=now - timedelta(minutes=1),
                schedule_json=json.dumps([scheduled]), next_dose_index=0,
                pending_dose_at=now + timedelta(minutes=5), reminder_count=1,
                is_active=True,
            )
            db.add(course)
            db.commit()
            course_id = course.id

        response = self.client.post(
            f"/health/treatment/dose/{course_id}",
            data={"confirm_dose": "yes"},
            follow_redirects=False,
        )
        self.assertEqual(response.status_code, 303)
        with self.TestSessionLocal() as db:
            course = db.query(models.ActiveTreatmentCourse).filter_by(id=course_id).one()
            self.assertFalse(course.is_active)
            self.assertEqual(course.next_dose_index, 1)
            self.assertIsNone(course.next_dose_at)
            self.assertIsNone(course.pending_dose_at)
            self.assertEqual(json.loads(course.logs_json)[0]["status"], "confirmed")

    def test_medication_course_rejects_non_increasing_meal_times(self):
        response = self.client.post(
            "/health/treatment/add",
            data={
                "patient_name": "User A", "medicine_name": "Bad schedule medicine",
                "dosage": "1 tablet", "duration_days": "2", "doses_per_day": "3",
                "meal_relation": "with", "breakfast_time": "13:00",
                "lunch_time": "08:00", "dinner_time": "19:00",
                "start_date": (main_module.realtime.now_msk().date() + timedelta(days=1)).strftime("%Y-%m-%d"),
            },
            follow_redirects=False,
        )
        self.assertEqual(response.status_code, 303)
        self.assertIn("invalid_treatment_schedule", response.headers.get("location", ""))
        with self.TestSessionLocal() as db:
            self.assertEqual(db.query(models.ActiveTreatmentCourse).filter_by(
                family_id=self.family_a_id, medicine_name="Bad schedule medicine"
            ).count(), 0)

    def test_stopped_treatment_course_cannot_record_another_dose(self):
        from datetime import datetime

        previous_next_dose = datetime(2026, 12, 14, 8, 0)
        with self.TestSessionLocal() as db:
            course = models.ActiveTreatmentCourse(
                family_id=self.family_a_id, patient_name="Patient",
                medicine_name="Medicine", dosage="1 tablet",
                interval_hours=8, next_dose_at=previous_next_dose,
                is_active=False,
            )
            db.add(course)
            db.commit()
            course_id = course.id

        response = self.client.post(
            f"/health/treatment/dose/{course_id}",
            data={"temp": "36.6"},
            follow_redirects=False,
        )
        self.assertEqual(response.status_code, 303)
        with self.TestSessionLocal() as db:
            course = db.query(models.ActiveTreatmentCourse).filter_by(id=course_id).one()
            self.assertEqual(course.next_dose_at, previous_next_dose)
            self.assertEqual(course.last_temp, "")


    def test_doctor_visit_edit_updates_explicit_patient_identity(self):
        with self.TestSessionLocal() as db:
            visit = models.DoctorAppointment(
                family_id=self.family_a_id, created_by_user_id=self.user_a_id,
                patient_user_id=self.user_a_id, patient_name="User A",
                specialty="Therapist", visit_at="2026-12-20T10:00",
            )
            db.add(visit)
            db.commit()
            visit_id = visit.id

        response = self.client.post(
            f"/health/visit/edit/{visit_id}",
            data={"patient_name": "User B", "specialty": "Therapist",
                  "visit_at": "2026-12-20T11:00", "clinic_place": "Clinic",
                  "notes": "Updated patient"},
            follow_redirects=False,
        )
        self.assertEqual(response.status_code, 303)
        with self.TestSessionLocal() as db:
            visit = db.query(models.DoctorAppointment).filter_by(id=visit_id).one()
            self.assertEqual(visit.patient_name, "User B")
            self.assertEqual(visit.patient_user_id, self.user_b_id)

        self.client.cookies.set("user_id", make_session_cookie(self.user_b_id))
        patient_view = self.client.get("/?tab=health")
        self.assertIn("Updated patient", patient_view.text)

    def test_doctor_visit_edit_rejects_invalid_date(self):
        with self.TestSessionLocal() as db:
            visit = models.DoctorAppointment(
                family_id=self.family_a_id, patient_name="Patient",
                specialty="Therapist", visit_at="2026-12-20T10:00",
                clinic_place="Clinic", notes="Original",
            )
            db.add(visit)
            db.commit()
            visit_id = visit.id

        response = self.client.post(
            f"/health/visit/edit/{visit_id}",
            data={"patient_name": "Changed", "specialty": "Changed",
                  "visit_at": "not-a-date", "clinic_place": "Changed",
                  "notes": "Changed"},
            follow_redirects=False,
        )
        self.assertEqual(response.status_code, 303)
        with self.TestSessionLocal() as db:
            visit = db.query(models.DoctorAppointment).filter_by(id=visit_id).one()
            self.assertEqual(visit.patient_name, "Patient")
            self.assertEqual(visit.visit_at, "2026-12-20T10:00")
            self.assertEqual(visit.notes, "Original")


    def test_registration_rejects_invalid_username_before_creating_user(self):
        response = self.client.post(
            "/register",
            data={"username": "bad user!", "display_name": "New User",
                  "password": "StrongPass1!"},
            follow_redirects=False,
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("bad user!", response.text)
        self.assertIn("New User", response.text)
        with self.TestSessionLocal() as db:
            self.assertIsNone(db.query(models.User).filter_by(username="bad user!").one_or_none())

    def test_profile_rejects_invalid_birth_date_without_changing_profile(self):
        response = self.client.post(
            "/profile/update",
            data={"display_name": "Changed Name", "birth_date": "not-a-date",
                  "gender": "M", "theme": "light"},
            follow_redirects=False,
        )
        self.assertEqual(response.status_code, 303)
        with self.TestSessionLocal() as db:
            user = db.query(models.User).filter_by(id=self.user_a_id).one()
            self.assertEqual(user.display_name, "User A")
            self.assertEqual(user.birth_date, "")

    def test_profile_falls_back_to_supported_theme(self):
        response = self.client.post(
            "/profile/update",
            data={"display_name": "User A", "birth_date": "",
                  "gender": "M", "theme": "unexpected-theme"},
            follow_redirects=False,
        )
        self.assertEqual(response.status_code, 303)
        with self.TestSessionLocal() as db:
            user = db.query(models.User).filter_by(id=self.user_a_id).one()
            self.assertEqual(user.theme, "light")


    def test_deleting_private_recipe_does_not_publish_title_in_dated_plan(self):
        with self.TestSessionLocal() as db:
            recipe = models.Recipe(
                family_id=self.family_a_id, owner_id=self.user_a_id,
                category="Dinner", title="Secret dated dish",
                ingredients="Private ingredient", instructions="",
                is_shared=False,
            )
            db.add(recipe)
            db.flush()
            db.add(models.DatedMealPlan(
                family_id=self.family_a_id, plan_date="2026-12-15",
                meal_type="dinner", recipe_id=recipe.id,
            ))
            recipe_id = recipe.id
            db.commit()

        response = self.client.post(f"/recipe/delete/{recipe_id}", follow_redirects=False)
        self.assertEqual(response.status_code, 303)
        with self.TestSessionLocal() as db:
            plan = db.query(models.DatedMealPlan).filter_by(family_id=self.family_a_id).one()
            self.assertIsNone(plan.recipe_id)
            self.assertEqual(plan.custom_title, "")


    def test_chat_disabled_user_cannot_send_message(self):
        with self.TestSessionLocal() as db:
            user = db.query(models.User).filter_by(id=self.user_a_id).one()
            user.show_chat = False
            room = models.ChatRoom(
                family_id=self.family_a_id, title="Family room",
                chat_type="group", member_ids="",
            )
            db.add(room)
            db.commit()
            room_id = room.id

        response = self.client.post(
            "/api/chat/send",
            data={"room_id": room_id, "text": "Should not be stored"},
        )
        self.assertIn(response.status_code, (200, 303))
        with self.TestSessionLocal() as db:
            self.assertEqual(db.query(models.ChatMessage).count(), 0)

    def test_chat_delete_events_respect_chat_module_visibility(self):
        class BroadcastRecorder:
            def __init__(self):
                self.user_calls = []
                self.family_calls = []

            async def broadcast_to_users(self, family_id, user_ids, payload):
                self.user_calls.append((family_id, set(user_ids), payload))

            async def broadcast_to_family(self, family_id, payload):
                self.family_calls.append((family_id, payload))

        with self.TestSessionLocal() as db:
            member = db.query(models.User).filter_by(id=self.user_b_id).one()
            member.show_chat = False
            room = models.ChatRoom(
                family_id=self.family_a_id, title="Family room",
                chat_type="group", member_ids="",
            )
            db.add(room)
            db.flush()
            msg = models.ChatMessage(
                room_id=room.id, family_id=self.family_a_id,
                sender_id=self.user_a_id, sender_name="User A",
                text="Delete me", status="delivered",
            )
            db.add(msg)
            db.commit()
            msg_id = msg.id

        original_manager = main_module.realtime.manager
        broadcast = BroadcastRecorder()
        try:
            main_module.realtime.manager = broadcast
            response = self.client.post(
                f"/api/chat/delete/{msg_id}",
                data={"scope": "all"},
            )
        finally:
            main_module.realtime.manager = original_manager

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json().get("status"), "ok")
        self.assertEqual(broadcast.family_calls, [])
        self.assertEqual(broadcast.user_calls[0][1], {self.user_a_id})


    def test_english_import_respects_module_visibility_and_level_allowlist(self):
        with self.TestSessionLocal() as db:
            user = db.query(models.User).filter_by(id=self.user_a_id).one()
            user.show_english = False
            db.commit()
        response = self.client.post(
            "/english/import",
            data={"level": "C2", "block_num": "1", "words_text": "intrude - вмешиваться"},
            follow_redirects=False,
        )
        self.assertEqual(response.status_code, 303)
        with self.TestSessionLocal() as db:
            self.assertEqual(db.query(models.EnglishWord).count(), 0)
            user = db.query(models.User).filter_by(id=self.user_a_id).one()
            user.show_english = True
            db.commit()
        response = self.client.post(
            "/english/import",
            data={"level": "ROOT", "block_num": "1", "words_text": "intrude - вмешиваться"},
            follow_redirects=False,
        )
        self.assertEqual(response.status_code, 303)
        with self.TestSessionLocal() as db:
            self.assertEqual(db.query(models.EnglishWord).count(), 0)



    def test_push_subscription_is_reassigned_when_browser_account_changes(self):
        endpoint = "https://fcm.googleapis.com/subscription/account-switch"
        with self.TestSessionLocal() as db:
            db.add(models.PushSubscription(
                user_id=self.user_a_id, endpoint=endpoint,
                p256dh="old_public_key_123456", auth="old_auth_key_123456",
            ))
            db.commit()

        self.client.cookies.set("user_id", make_session_cookie(self.user_b_id))
        response = self.client.post("/api/push/subscribe", json={
            "endpoint": endpoint,
            "keys": {
                "p256dh": "new_public_key_123456",
                "auth": "new_auth_key_123456",
            },
        })
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json().get("status"), "ok")
        with self.TestSessionLocal() as db:
            subscriptions = db.query(models.PushSubscription).filter_by(
                endpoint=endpoint
            ).all()
            self.assertEqual(len(subscriptions), 1)
            self.assertEqual(subscriptions[0].user_id, self.user_b_id)
            self.assertEqual(subscriptions[0].p256dh, "new_public_key_123456")
            self.assertEqual(subscriptions[0].auth, "new_auth_key_123456")

    def test_deleting_mandatory_template_keeps_expense_history_detached(self):
        with self.TestSessionLocal() as db:
            payment = models.MandatoryPayment(
                family_id=self.family_a_id, owner_id=self.user_a_id,
                title="Internet", default_amount=500, is_paid_this_month=True,
            )
            db.add(payment)
            db.flush()
            payment_id = payment.id
            transaction = models.Transaction(
                family_id=self.family_a_id, user_id=self.user_a_id,
                author_name="User A", type="expense", category="Обязательный платеж",
                comment="Internet", amount=500, mandatory_payment_id=payment_id,
                is_personal=False, period_label="10.12.2026 – 09.01.2027",
            )
            db.add(transaction)
            db.commit()
            transaction_id = transaction.id

        response = self.client.post(f"/mandatory/delete/{payment_id}", follow_redirects=False)
        self.assertEqual(response.status_code, 303)
        with self.TestSessionLocal() as db:
            self.assertIsNone(db.query(models.MandatoryPayment).filter_by(id=payment_id).one_or_none())
            transaction = db.query(models.Transaction).filter_by(id=transaction_id).one()
            self.assertEqual(transaction.amount, 500)
            self.assertIsNone(transaction.mandatory_payment_id)

    def test_deleting_mandatory_expense_reopens_only_its_linked_payment(self):
        period = "10.12.2026 – 09.01.2027"
        with self.TestSessionLocal() as db:
            family = db.query(models.Family).filter_by(id=self.family_a_id).one()
            family.current_period = period
            first = models.MandatoryPayment(
                family_id=self.family_a_id, owner_id=self.user_a_id,
                title="Internet", default_amount=500, is_paid_this_month=False,
            )
            second = models.MandatoryPayment(
                family_id=self.family_a_id, owner_id=self.user_a_id,
                title="Internet", default_amount=700, is_paid_this_month=True,
            )
            db.add_all([first, second])
            db.commit()
            first_id, second_id = first.id, second.id

        response = self.client.post(
            f"/mandatory/pay/{first_id}", data={"actual_amount": "525"}, follow_redirects=False
        )
        self.assertEqual(response.status_code, 303)
        with self.TestSessionLocal() as db:
            transaction = db.query(models.Transaction).filter_by(
                family_id=self.family_a_id, mandatory_payment_id=first_id
            ).one()
            transaction_id = transaction.id
            self.assertTrue(db.query(models.MandatoryPayment).filter_by(id=first_id).one().is_paid_this_month)

        response = self.client.post(
            f"/transaction/delete/{transaction_id}", data={"b_mode": "shared"}, follow_redirects=False
        )
        self.assertEqual(response.status_code, 303)
        with self.TestSessionLocal() as db:
            self.assertFalse(db.query(models.MandatoryPayment).filter_by(id=first_id).one().is_paid_this_month)
            self.assertTrue(db.query(models.MandatoryPayment).filter_by(id=second_id).one().is_paid_this_month)
            self.assertIsNone(db.query(models.Transaction).filter_by(id=transaction_id).one_or_none())

    def test_mandatory_actions_preserve_budget_mode_and_creation_opens_matching_scope(self):
        response = self.client.post(
            "/mandatory/add",
            data={"title": "Personal phone", "amount": "500", "b_mode": "personal"},
            follow_redirects=False,
        )
        self.assertEqual(response.status_code, 303)
        self.assertIn("b_mode=personal", response.headers["location"])
        with self.TestSessionLocal() as db:
            private_payment = db.query(models.MandatoryPayment).filter_by(
                family_id=self.family_a_id, title="Personal phone"
            ).one()
            self.assertFalse(private_payment.is_shared)
            private_id = private_payment.id

        response = self.client.post(
            f"/mandatory/pay/{private_id}",
            data={"actual_amount": "525", "b_mode": "personal"},
            follow_redirects=False,
        )
        self.assertEqual(response.status_code, 303)
        self.assertIn("b_mode=personal", response.headers["location"])

        response = self.client.post(
            f"/mandatory/edit/{private_id}",
            data={"title": "Personal phone updated", "default_amount": "550", "b_mode": "personal"},
            follow_redirects=False,
        )
        self.assertEqual(response.status_code, 303)
        self.assertIn("b_mode=personal", response.headers["location"])

        response = self.client.post(
            f"/mandatory/delete/{private_id}",
            data={"b_mode": "personal"},
            follow_redirects=False,
        )
        self.assertEqual(response.status_code, 303)
        self.assertIn("b_mode=personal", response.headers["location"])

        response = self.client.post(
            "/mandatory/add",
            data={"title": "Family internet", "amount": "900", "is_shared": "on", "b_mode": "personal"},
            follow_redirects=False,
        )
        self.assertEqual(response.status_code, 303)
        self.assertIn("b_mode=shared", response.headers["location"])
        with self.TestSessionLocal() as db:
            shared_payment = db.query(models.MandatoryPayment).filter_by(
                family_id=self.family_a_id, title="Family internet"
            ).one()
            self.assertTrue(shared_payment.is_shared)

    def test_mandatory_payment_duplicate_submit_creates_one_transaction(self):
        with self.TestSessionLocal() as db:
            payment = models.MandatoryPayment(
                family_id=self.family_a_id, owner_id=self.user_a_id,
                title="Mobile", default_amount=500,
                is_paid_this_month=False, remember_amount=True,
            )
            db.add(payment)
            db.commit()
            payment_id = payment.id

        for amount in ("500", "500"):
            response = self.client.post(
                f"/mandatory/pay/{payment_id}",
                data={"actual_amount": amount},
                follow_redirects=False,
            )
            self.assertEqual(response.status_code, 303)

        with self.TestSessionLocal() as db:
            payment = db.query(models.MandatoryPayment).filter_by(
                id=payment_id
            ).one()
            self.assertTrue(payment.is_paid_this_month)
            self.assertEqual(payment.default_amount, 500)
            self.assertEqual(db.query(models.Transaction).filter_by(
                family_id=self.family_a_id,
                category="Обязательный платеж",
                comment="Mobile",
            ).count(), 1)



    def test_shopping_fund_topup_ignores_duplicate_submission_key(self):
        with self.TestSessionLocal() as db:
            family = db.query(models.Family).filter_by(id=self.family_a_id).one()
            family.food_fund_budget = 0
            family.food_fund_spent = 0
            family.current_period = "10.12.2026 – 09.01.2027"
            db.add(models.Transaction(
                family_id=self.family_a_id, user_id=self.user_a_id,
                author_name="User A", type="income", category="Salary",
                amount=1000, is_personal=False,
                period_label=family.current_period, is_archived=False,
            ))
            db.commit()

        payload = {
            "fund_type": "food",
            "amount": "100",
            "deduct_budget": "on",
            "operation_key": "test-food-topup-once",
        }
        first = self.client.post(
            "/shopping/fund/topup", data=payload, follow_redirects=False
        )
        second = self.client.post(
            "/shopping/fund/topup", data=payload, follow_redirects=False
        )
        self.assertEqual(first.status_code, 303)
        self.assertEqual(second.status_code, 303)
        with self.TestSessionLocal() as db:
            family = db.query(models.Family).filter_by(id=self.family_a_id).one()
            txs = db.query(models.Transaction).filter_by(
                family_id=self.family_a_id, comment="Пополнение фонда: Продукты"
            ).all()
            self.assertEqual(family.food_fund_budget, 100)
            self.assertEqual(len(txs), 1)
            self.assertEqual(txs[0].amount, 100)

    def test_shopping_fund_remainder_transfer_claims_remainder_once_for_different_keys(self):
        with self.TestSessionLocal() as db:
            family = db.query(models.Family).filter_by(id=self.family_a_id).one()
            family.food_fund_budget = 500
            family.food_fund_spent = 100
            bank = models.PiggyBank(
                family_id=self.family_a_id, name="Shared savings",
                current_amount=50, is_shared=True, is_main=True,
            )
            db.add(bank)
            db.commit()
            bank_id = bank.id

        first = self.client.post(
            "/shopping/fund/transfer_rem",
            data={
                "fund_type": "food", "target_bank_id": str(bank_id),
                "operation_key": "remainder-transfer-first-request",
            },
            follow_redirects=False,
        )
        second = self.client.post(
            "/shopping/fund/transfer_rem",
            data={
                "fund_type": "food", "target_bank_id": str(bank_id),
                "operation_key": "remainder-transfer-second-request",
            },
            follow_redirects=False,
        )
        self.assertEqual(first.status_code, 303)
        self.assertEqual(second.status_code, 303)
        with self.TestSessionLocal() as db:
            family = db.query(models.Family).filter_by(id=self.family_a_id).one()
            bank = db.query(models.PiggyBank).filter_by(id=bank_id).one()
            self.assertEqual(family.food_fund_spent, 500)
            self.assertEqual(bank.current_amount, 450)
            self.assertEqual(db.query(models.PiggyBankOperation).filter_by(
                bank_id=bank_id, operation_type="deposit"
            ).count(), 1)

    def test_shopping_fund_remainder_transfer_ignores_duplicate_submission(self):
        with self.TestSessionLocal() as db:
            family = db.query(models.Family).filter_by(id=self.family_a_id).one()
            family.food_fund_budget = 300
            family.food_fund_spent = 100
            bank = models.PiggyBank(
                family_id=self.family_a_id,
                owner_id=self.user_a_id,
                name="Family reserve",
                current_amount=50,
                is_shared=True,
            )
            db.add(bank)
            db.commit()
            bank_id = bank.id

        payload = {
            "fund_type": "food",
            "target_bank_id": str(bank_id),
            "operation_key": "test-food-remainder-once",
        }
        first = self.client.post(
            "/shopping/fund/transfer_rem", data=payload, follow_redirects=False
        )
        repeated = self.client.post(
            "/shopping/fund/transfer_rem", data=payload, follow_redirects=False
        )
        self.assertEqual(first.status_code, 303)
        self.assertEqual(repeated.status_code, 303)
        with self.TestSessionLocal() as db:
            family = db.query(models.Family).filter_by(id=self.family_a_id).one()
            bank = db.query(models.PiggyBank).filter_by(id=bank_id).one()
            movements = db.query(models.PiggyBankOperation).filter_by(
                family_id=self.family_a_id, bank_id=bank_id
            ).all()
            self.assertEqual(bank.current_amount, 250)
            self.assertEqual(family.food_fund_budget, 300)
            self.assertEqual(family.food_fund_spent, 300)
            self.assertEqual(len(movements), 1)
            self.assertEqual(movements[0].operation_type, "deposit")
            self.assertEqual(movements[0].amount, 200)
            self.assertEqual(movements[0].balance_after, 250)

    def test_household_fund_topup_uses_household_expense_category(self):
        with self.TestSessionLocal() as db:
            family = db.query(models.Family).filter_by(id=self.family_a_id).one()
            family.current_period = "10.12.2026 – 09.01.2027"
            db.add(models.Transaction(
                family_id=self.family_a_id, user_id=self.user_a_id,
                author_name="User A", type="income", category="Salary",
                amount=1000, is_personal=False,
                period_label=family.current_period, is_archived=False,
            ))
            db.commit()

        response = self.client.post(
            "/shopping/fund/topup",
            data={
                "fund_type": "household", "amount": "200",
                "deduct_budget": "on",
                "operation_key": "test-household-topup-category",
            },
            follow_redirects=False,
        )
        self.assertEqual(response.status_code, 303)
        with self.TestSessionLocal() as db:
            family = db.query(models.Family).filter_by(id=self.family_a_id).one()
            tx = db.query(models.Transaction).filter_by(
                family_id=self.family_a_id,
                comment="Пополнение фонда: Быт / Дети",
            ).one()
            self.assertEqual(family.household_fund_budget, 200)
            self.assertEqual(tx.category, "Быт / Дети")
            self.assertEqual(tx.type, "expense")
            self.assertEqual(tx.amount, 200)

    def test_shopping_fund_topup_rejects_amount_above_shared_free_budget(self):
        with self.TestSessionLocal() as db:
            family = db.query(models.Family).filter_by(id=self.family_a_id).one()
            family.food_fund_budget = 0
            family.food_fund_spent = 0
            family.current_period = "10.12.2026 – 09.01.2027"
            db.add(models.Transaction(
                family_id=self.family_a_id, user_id=self.user_a_id,
                author_name="User A", type="income", category="Salary",
                amount=100, is_personal=False,
                period_label=family.current_period, is_archived=False,
            ))
            db.commit()

        response = self.client.post(
            "/shopping/fund/topup",
            data={"fund_type": "food", "amount": "150", "deduct_budget": "on",
                  "operation_key": "shopping-topup-overdraft"},
            follow_redirects=False,
        )
        self.assertEqual(response.status_code, 303)
        self.assertIn("fund_error=insufficient_budget", response.headers.get("location", ""))
        with self.TestSessionLocal() as db:
            family = db.query(models.Family).filter_by(id=self.family_a_id).one()
            self.assertEqual(family.food_fund_budget, 0)
            txs = db.query(models.Transaction).filter_by(
                family_id=self.family_a_id, comment="Пополнение фонда: Продукты"
            ).count()
            self.assertEqual(txs, 0)

    def test_car_maintenance_deposit_ignores_duplicate_submission_key(self):
        with self.TestSessionLocal() as db:
            family = db.query(models.Family).filter_by(id=self.family_a_id).one()
            family.current_period = "10.12.2026 – 09.01.2027"
            db.add(models.Transaction(
                family_id=self.family_a_id, user_id=self.user_a_id,
                author_name="User A", type="income", category="Salary",
                amount=500, is_personal=False,
                period_label=family.current_period, is_archived=False,
            ))
            car = models.CarProfile(
                family_id=self.family_a_id,
                maintenance_fund=0,
                current_mileage=500,
            )
            db.add(car)
            db.commit()
            car_id = car.id

        payload = {
            "action_type": "deposit",
            "title": "ТО",
            "amount": "100",
            "new_mileage": "500",
            "operation_key": "test-car-deposit-once",
        }
        first = self.client.post(
            "/car/maintenance", data=payload, follow_redirects=False
        )
        second = self.client.post(
            "/car/maintenance", data=payload, follow_redirects=False
        )
        self.assertEqual(first.status_code, 303)
        self.assertEqual(second.status_code, 303)
        with self.TestSessionLocal() as db:
            car = db.query(models.CarProfile).filter_by(id=car_id).one()
            txs = db.query(models.Transaction).filter_by(
                family_id=self.family_a_id, category="Авто", comment="Пополнение общего фонда Авто: ТО"
            ).all()
            logs = db.query(models.CarLog).filter_by(
                family_id=self.family_a_id, log_type="deposit"
            ).all()
            self.assertEqual(car.maintenance_fund, 100)
            self.assertEqual(len(txs), 1)
            self.assertEqual(txs[0].amount, 100)
            self.assertEqual(len(logs), 1)

    def test_piggy_bank_with_balance_cannot_be_deleted(self):
        with self.TestSessionLocal() as db:
            bank = models.PiggyBank(
                family_id=self.family_a_id, owner_id=self.user_a_id,
                name="Emergency reserve", current_amount=1250,
                is_shared=True,
            )
            db.add(bank)
            db.commit()
            bank_id = bank.id

        response = self.client.post(
            f"/piggy/delete/{bank_id}", follow_redirects=False
        )
        self.assertEqual(response.status_code, 303)
        self.assertIn("piggy_error=nonzero_balance", response.headers.get("location", ""))
        with self.TestSessionLocal() as db:
            bank = db.query(models.PiggyBank).filter_by(id=bank_id).one()
            self.assertEqual(bank.current_amount, 1250)

    def test_empty_piggy_bank_can_be_deleted(self):
        with self.TestSessionLocal() as db:
            bank = models.PiggyBank(
                family_id=self.family_a_id, owner_id=self.user_a_id,
                name="Empty goal", current_amount=0,
                is_shared=True,
            )
            db.add(bank)
            db.commit()
            bank_id = bank.id

        response = self.client.post(
            f"/piggy/delete/{bank_id}", follow_redirects=False
        )
        self.assertEqual(response.status_code, 303)
        with self.TestSessionLocal() as db:
            self.assertIsNone(
                db.query(models.PiggyBank).filter_by(id=bank_id).one_or_none()
            )

    def test_savings_ledger_survives_deletion_of_empty_bank(self):
        with self.TestSessionLocal() as db:
            bank = models.PiggyBank(
                family_id=self.family_a_id, owner_id=self.user_a_id,
                name="Archived goal", current_amount=0, is_shared=True,
            )
            db.add(bank)
            db.flush()
            bank_id = bank.id
            db.add(models.PiggyBankOperation(
                family_id=self.family_a_id, bank_id=bank_id,
                bank_name="Archived goal", user_id=self.user_a_id,
                author_name="User A", operation_type="withdrawal",
                amount=50, balance_after=0,
                comment="Ручное снятие",
            ))
            db.commit()

        response = self.client.post(
            f"/piggy/delete/{bank_id}", follow_redirects=False
        )
        self.assertIn("piggy_error=has_history", response.headers.get("location", ""))
        with self.TestSessionLocal() as db:
            bank = db.query(models.PiggyBank).filter_by(id=bank_id).one()
            self.assertEqual(bank.current_amount, 0)
            movement = db.query(models.PiggyBankOperation).filter_by(
                family_id=self.family_a_id, bank_id=bank_id
            ).one()
            self.assertEqual(movement.bank_name, "Archived goal")
            self.assertEqual(movement.balance_after, 0)

    def test_manual_piggy_adjustment_ignores_duplicate_submission_key(self):
        with self.TestSessionLocal() as db:
            bank = models.PiggyBank(
                family_id=self.family_a_id, owner_id=self.user_a_id,
                name="Emergency", current_amount=100, is_shared=True,
            )
            db.add(bank)
            db.commit()
            bank_id = bank.id

        payload = {
            "action": "add",
            "amount": "25",
            "operation_key": "test-manual-piggy-adjust",
        }
        first = self.client.post(
            f"/piggy/adjust/{bank_id}", data=payload, follow_redirects=False
        )
        second = self.client.post(
            f"/piggy/adjust/{bank_id}", data=payload, follow_redirects=False
        )
        self.assertEqual(first.status_code, 303)
        self.assertEqual(second.status_code, 303)
        with self.TestSessionLocal() as db:
            bank = db.query(models.PiggyBank).filter_by(id=bank_id).one()
            self.assertEqual(bank.current_amount, 125)
            movements = db.query(models.PiggyBankOperation).filter_by(
                family_id=self.family_a_id, bank_id=bank_id
            ).all()
            self.assertEqual(len(movements), 1)
            self.assertEqual(movements[0].operation_type, "deposit")
            self.assertEqual(movements[0].amount, 25)
            self.assertEqual(movements[0].balance_after, 125)
            self.assertEqual(movements[0].comment, "Ручное пополнение")

    def test_separate_manual_withdrawals_cannot_spend_same_piggy_balance(self):
        with self.TestSessionLocal() as db:
            bank = models.PiggyBank(
                family_id=self.family_a_id, owner_id=self.user_a_id,
                name="Emergency", current_amount=100, is_shared=True,
            )
            db.add(bank)
            db.commit()
            bank_id = bank.id

        first = self.client.post(
            f"/piggy/adjust/{bank_id}",
            data={
                "action": "sub", "amount": "80",
                "operation_key": "withdrawal-first-member",
                "b_mode": "shared",
            },
            follow_redirects=False,
        )
        second = self.client.post(
            f"/piggy/adjust/{bank_id}",
            data={
                "action": "sub", "amount": "80",
                "operation_key": "withdrawal-second-member",
                "b_mode": "shared",
            },
            follow_redirects=False,
        )
        self.assertEqual(first.status_code, 303)
        self.assertEqual(second.status_code, 303)
        with self.TestSessionLocal() as db:
            bank = db.query(models.PiggyBank).filter_by(id=bank_id).one()
            self.assertEqual(bank.current_amount, 20)
            movements = db.query(models.PiggyBankOperation).filter_by(
                family_id=self.family_a_id, bank_id=bank_id,
                operation_type="withdrawal",
            ).all()
            self.assertEqual(len(movements), 1)
            self.assertEqual(movements[0].amount, 80)
            self.assertEqual(movements[0].balance_after, 20)

    def test_piggy_distribution_reduces_free_balance_and_is_idempotent(self):
        with self.TestSessionLocal() as db:
            family = db.query(models.Family).filter_by(id=self.family_a_id).one()
            family.current_period = "10.12.2026 – 09.01.2027"
            db.add(models.Transaction(
                family_id=self.family_a_id, user_id=self.user_a_id,
                author_name="User A", type="income", category="Salary",
                amount=1000, is_personal=False,
                period_label=family.current_period, is_archived=False,
            ))
            bank = models.PiggyBank(
                family_id=self.family_a_id, owner_id=self.user_a_id,
                name="Emergency", current_amount=0, is_shared=True,
            )
            db.add(bank)
            db.commit()
            bank_id = bank.id

        payload = {
            "b_mode": "shared",
            "operation_key": "test-piggy-distribution-once",
            f"amt_{bank_id}": "300",
        }
        first = self.client.post(
            "/piggy/distribute_custom", data=payload, follow_redirects=False
        )
        second = self.client.post(
            "/piggy/distribute_custom", data=payload, follow_redirects=False
        )
        self.assertEqual(first.status_code, 303)
        self.assertEqual(second.status_code, 303)

        with self.TestSessionLocal() as db:
            bank = db.query(models.PiggyBank).filter_by(id=bank_id).one()
            txs = db.query(models.Transaction).filter_by(
                family_id=self.family_a_id, category="Накопления"
            ).all()
            active_txs = db.query(models.Transaction).filter_by(
                family_id=self.family_a_id, is_archived=False, is_personal=False
            ).all()
            free_balance = sum(t.amount for t in active_txs if t.type == "income") - sum(
                t.amount for t in active_txs if t.type == "expense"
            )
            self.assertEqual(bank.current_amount, 300)
            self.assertEqual(len(txs), 1)
            self.assertEqual(txs[0].amount, 300)
            self.assertEqual(txs[0].type, "expense")
            self.assertEqual(free_balance, 700)
            movements = db.query(models.PiggyBankOperation).filter_by(
                family_id=self.family_a_id, bank_id=bank_id
            ).all()
            self.assertEqual(len(movements), 1)
            self.assertEqual(movements[0].operation_type, "deposit")
            self.assertEqual(movements[0].amount, 300)
            self.assertEqual(movements[0].balance_after, 300)
            self.assertIn("свободного остатка", movements[0].comment)

    def test_piggy_distribution_rechecks_free_balance_for_different_keys(self):
        with self.TestSessionLocal() as db:
            family = db.query(models.Family).filter_by(id=self.family_a_id).one()
            family.current_period = "10.12.2026 – 09.01.2027"
            db.add(models.Transaction(
                family_id=self.family_a_id, user_id=self.user_a_id,
                author_name="User A", type="income", category="Salary",
                amount=1000, is_personal=False,
                period_label=family.current_period, is_archived=False,
            ))
            bank = models.PiggyBank(
                family_id=self.family_a_id, owner_id=self.user_a_id,
                name="Shared reserve", current_amount=0, is_shared=True,
            )
            db.add(bank)
            db.commit()
            bank_id = bank.id

        first = self.client.post(
            "/piggy/distribute_custom",
            data={
                "b_mode": "shared",
                "operation_key": "allocation-first-member",
                f"amt_{bank_id}": "700",
            },
            follow_redirects=False,
        )
        second = self.client.post(
            "/piggy/distribute_custom",
            data={
                "b_mode": "shared",
                "operation_key": "allocation-second-member",
                f"amt_{bank_id}": "700",
            },
            follow_redirects=False,
        )
        self.assertEqual(first.status_code, 303)
        self.assertEqual(second.status_code, 303)
        with self.TestSessionLocal() as db:
            bank = db.query(models.PiggyBank).filter_by(id=bank_id).one()
            allocations = db.query(models.Transaction).filter_by(
                family_id=self.family_a_id, category="Накопления",
                is_personal=False,
            ).all()
            active = db.query(models.Transaction).filter_by(
                family_id=self.family_a_id, is_archived=False,
                is_personal=False,
            ).all()
            free_balance = sum(t.amount for t in active if t.type == "income") - sum(
                t.amount for t in active if t.type == "expense"
            )
            self.assertEqual(bank.current_amount, 700)
            self.assertEqual(len(allocations), 1)
            self.assertEqual(allocations[0].amount, 700)
            self.assertEqual(free_balance, 300)

    def test_piggy_distribution_rejects_amount_above_free_balance(self):
        with self.TestSessionLocal() as db:
            family = db.query(models.Family).filter_by(id=self.family_a_id).one()
            family.current_period = "10.12.2026 – 09.01.2027"
            db.add(models.Transaction(
                family_id=self.family_a_id, user_id=self.user_a_id,
                author_name="User A", type="income", category="Salary",
                amount=1000, is_personal=False,
                period_label=family.current_period, is_archived=False,
            ))
            bank_a = models.PiggyBank(
                family_id=self.family_a_id, owner_id=self.user_a_id,
                name="A", current_amount=10, is_shared=True,
            )
            bank_b = models.PiggyBank(
                family_id=self.family_a_id, owner_id=self.user_a_id,
                name="B", current_amount=20, is_shared=True,
            )
            db.add_all([bank_a, bank_b])
            db.commit()
            bank_a_id, bank_b_id = bank_a.id, bank_b.id

        response = self.client.post(
            "/piggy/distribute_custom",
            data={
                "b_mode": "shared",
                "operation_key": "test-piggy-overdraw",
                f"amt_{bank_a_id}": "700",
                f"amt_{bank_b_id}": "400",
            },
            follow_redirects=False,
        )
        self.assertEqual(response.status_code, 303)
        with self.TestSessionLocal() as db:
            bank_a = db.query(models.PiggyBank).filter_by(id=bank_a_id).one()
            bank_b = db.query(models.PiggyBank).filter_by(id=bank_b_id).one()
            self.assertEqual(bank_a.current_amount, 10)
            self.assertEqual(bank_b.current_amount, 20)
            self.assertEqual(db.query(models.Transaction).filter_by(
                family_id=self.family_a_id, category="Накопления"
            ).count(), 0)

    def test_reopening_period_refuses_to_overwrite_financial_activity_after_close(self):
        with self.TestSessionLocal() as db:
            family = db.query(models.Family).filter_by(id=self.family_a_id).one()
            family.current_period = "10.12.2026 – 09.01.2027"
            family.food_fund_budget = 1000
            family.food_fund_spent = 200
            bank = models.PiggyBank(
                family_id=self.family_a_id, owner_id=self.user_a_id,
                name="Savings", current_amount=50, is_shared=True,
            )
            payment = models.MandatoryPayment(
                family_id=self.family_a_id, owner_id=self.user_a_id,
                title="Internet", default_amount=40, is_paid_this_month=False,
            )
            db.add_all([bank, payment])
            db.commit()
            bank_id, payment_id = bank.id, payment.id

        response = self.client.post(
            "/budget/close_month_distribute",
            data={"target_food": f"bank_{bank_id}"},
            follow_redirects=False,
        )
        self.assertEqual(response.status_code, 303)

        # These are legitimate operations in the newly opened period.
        self.client.post(
            f"/piggy/adjust/{bank_id}",
            data={"action": "add", "amount": "25"},
            follow_redirects=False,
        )
        self.client.post(
            f"/mandatory/pay/{payment_id}",
            data={"actual_amount": "40"},
            follow_redirects=False,
        )

        response = self.client.post("/budget/reopen_period", follow_redirects=False)
        self.assertEqual(response.status_code, 303)
        self.assertIn("err=", response.headers.get("location", ""))

        with self.TestSessionLocal() as db:
            family = db.query(models.Family).filter_by(id=self.family_a_id).one()
            bank = db.query(models.PiggyBank).filter_by(id=bank_id).one()
            payment = db.query(models.MandatoryPayment).filter_by(id=payment_id).one()
            txs = db.query(models.Transaction).filter_by(
                family_id=self.family_a_id
            ).all()
            active_close = db.query(models.PeriodCloseSnapshot).filter_by(
                family_id=self.family_a_id, is_active=True
            ).one()
            self.assertEqual(family.current_period, "10.01.2027 – 09.02.2027")
            self.assertEqual(bank.current_amount, 875)
            self.assertTrue(payment.is_paid_this_month)
            self.assertEqual(len(txs), 1)
            self.assertEqual(txs[0].amount, 40)
            self.assertFalse(txs[0].is_archived)
            self.assertTrue(active_close.is_active)

    def test_income_confirmation_uses_period_after_family_budget_lock(self):
        old_period = "10.12.2026 – 09.01.2027"
        new_period = "10.01.2027 – 09.02.2027"
        with self.TestSessionLocal() as db:
            family = db.query(models.Family).filter_by(id=self.family_a_id).one()
            family.current_period = old_period
            user = db.query(models.User).filter_by(id=self.user_a_id).one()
            user.salary_day = 10
            db.commit()

        def rollover_before_confirmation(db, family_id):
            family = db.query(models.Family).filter_by(id=family_id).one()
            family.current_period = new_period
            db.flush()
            return True

        with patch.object(
            main_module, "_lock_family_budget",
            side_effect=rollover_before_confirmation,
        ):
            response = self.client.post(
                "/budget/income/confirm",
                data={"confirmation": "no_income"},
                follow_redirects=False,
            )
        self.assertEqual(response.status_code, 303)

        with self.TestSessionLocal() as db:
            records = db.query(models.BudgetIncomeConfirmation).filter_by(
                family_id=self.family_a_id, user_id=self.user_a_id,
            ).all()
            self.assertEqual(len(records), 1)
            self.assertEqual(records[0].period_label, new_period)
            self.assertEqual(records[0].status, "no_income")

    def test_reopening_period_refuses_after_new_income_confirmation(self):
        previous_period = "10.12.2026 – 09.01.2027"
        with self.TestSessionLocal() as db:
            family = db.query(models.Family).filter_by(id=self.family_a_id).one()
            family.current_period = previous_period
            user = db.query(models.User).filter_by(id=self.user_a_id).one()
            user.salary_day = 10
            db.add(models.BudgetIncomeConfirmation(
                family_id=self.family_a_id, user_id=self.user_a_id,
                period_label=previous_period, status="no_income",
                confirmed_at=datetime(2026, 12, 10, 12, 0),
            ))
            db.commit()

        closed = self.client.post(
            "/budget/close_month_distribute",
            data={"target_food": "keep_next"},
            follow_redirects=False,
        )
        self.assertEqual(closed.status_code, 303)

        # A confirmation entered for the new period is not a ledger transaction,
        # but it must still prevent reopening the previous period over it.
        confirmed = self.client.post(
            "/budget/income/confirm",
            data={"confirmation": "no_income"},
            follow_redirects=False,
        )
        self.assertEqual(confirmed.status_code, 303)

        reopened = self.client.post("/budget/reopen_period", follow_redirects=False)
        self.assertEqual(reopened.status_code, 303)
        self.assertIn("err=", reopened.headers.get("location", ""))

        with self.TestSessionLocal() as db:
            family = db.query(models.Family).filter_by(id=self.family_a_id).one()
            close = db.query(models.PeriodCloseSnapshot).filter_by(
                family_id=self.family_a_id, is_active=True,
            ).one()
            confirmations = db.query(models.BudgetIncomeConfirmation).filter_by(
                family_id=self.family_a_id, user_id=self.user_a_id,
            ).order_by(models.BudgetIncomeConfirmation.period_label).all()
            self.assertEqual(family.current_period, "10.01.2027 – 09.02.2027")
            self.assertTrue(close.is_active)
            self.assertEqual(
                [(item.period_label, item.status) for item in confirmations],
                [("10.01.2027 – 09.02.2027", "no_income"), (previous_period, "no_income")],
            )

    def test_reopening_period_preserves_new_shared_income_and_expenses(self):
        with self.TestSessionLocal() as db:
            family = db.query(models.Family).filter_by(id=self.family_a_id).one()
            family.current_period = "10.12.2026 – 09.01.2027"
            db.commit()

        closed = self.client.post(
            "/budget/close_month_distribute",
            data={"target_food": "keep_next"},
            follow_redirects=False,
        )
        self.assertEqual(closed.status_code, 303)

        income = self.client.post(
            "/transaction/add",
            data={
                "t_type": "income", "category": "Аванс нового периода",
                "amount": "25000", "operation_key": "new-period-advance",
            },
            follow_redirects=False,
        )
        expense = self.client.post(
            "/transaction/add",
            data={
                "t_type": "expense", "category": "Покупки нового периода",
                "amount": "4300", "operation_key": "new-period-shopping",
            },
            follow_redirects=False,
        )
        self.assertEqual(income.status_code, 303)
        self.assertEqual(expense.status_code, 303)

        reopened = self.client.post(
            "/budget/reopen_period", follow_redirects=False
        )
        self.assertEqual(reopened.status_code, 303)
        self.assertIn("err=", reopened.headers.get("location", ""))

        with self.TestSessionLocal() as db:
            family = db.query(models.Family).filter_by(id=self.family_a_id).one()
            txs = db.query(models.Transaction).filter_by(
                family_id=self.family_a_id, is_personal=False,
            ).order_by(models.Transaction.id).all()
            active_close = db.query(models.PeriodCloseSnapshot).filter_by(
                family_id=self.family_a_id, is_active=True,
            ).one()
            self.assertEqual(family.current_period, "10.01.2027 – 09.02.2027")
            self.assertEqual(len(txs), 2)
            self.assertEqual(sum(tx.amount for tx in txs if tx.type == "income"), 25000)
            self.assertEqual(sum(tx.amount for tx in txs if tx.type == "expense"), 4300)
            self.assertTrue(all(not tx.is_archived for tx in txs))
            self.assertTrue(active_close.is_active)

    def test_manual_period_close_waits_for_income_confirmation_or_no_income(self):
        period = "10.12.2026 – 09.01.2027"
        with self.TestSessionLocal() as db:
            family = db.query(models.Family).filter_by(id=self.family_a_id).one()
            family.current_period = period
            family.food_fund_budget = 500
            family.food_fund_spent = 100
            user = db.query(models.User).filter_by(id=self.user_a_id).one()
            user.salary_day = 10
            db.commit()

        payload = {"target_food": "keep_next"}
        blocked = self.client.post("/budget/close_month_distribute", data=payload, follow_redirects=False)
        self.assertEqual(blocked.status_code, 303)
        self.assertIn("close_error=income_pending", blocked.headers.get("location", ""))
        with self.TestSessionLocal() as db:
            family = db.query(models.Family).filter_by(id=self.family_a_id).one()
            self.assertEqual(family.current_period, period)
            self.assertEqual(family.food_fund_budget, 500)
            self.assertEqual(db.query(models.PeriodCloseSnapshot).filter_by(family_id=self.family_a_id).count(), 0)

        confirmed = self.client.post(
            "/budget/income/confirm", data={"confirmation": "no_income"}, follow_redirects=False
        )
        self.assertEqual(confirmed.status_code, 303)
        closed = self.client.post("/budget/close_month_distribute", data=payload, follow_redirects=False)
        self.assertEqual(closed.status_code, 303)
        with self.TestSessionLocal() as db:
            family = db.query(models.Family).filter_by(id=self.family_a_id).one()
            self.assertEqual(family.current_period, "10.01.2027 – 09.02.2027")
            self.assertEqual(family.food_fund_budget, 400)

    def test_repeated_period_close_does_not_distribute_funds_twice(self):
        with self.TestSessionLocal() as db:
            family = db.query(models.Family).filter_by(id=self.family_a_id).one()
            family.current_period = "10.12.2026 – 09.01.2027"
            family.food_fund_budget = 1000
            family.food_fund_spent = 200
            bank = models.PiggyBank(
                family_id=self.family_a_id, owner_id=self.user_a_id,
                name="Savings", current_amount=50, is_shared=True,
            )
            db.add(bank)
            db.commit()
            bank_id = bank.id

        payload = {"target_food": f"bank_{bank_id}"}
        first = self.client.post(
            "/budget/close_month_distribute", data=payload, follow_redirects=False
        )
        # A stale/repeated form may submit a different destination choice; the
        # already-closed period must remain unchanged.
        second = self.client.post(
            "/budget/close_month_distribute",
            data={"target_food": "keep_next", "target_household": "keep_next", "target_auto": "keep_next"},
            follow_redirects=False,
        )
        self.assertEqual(first.status_code, 303)
        self.assertEqual(second.status_code, 303)

        with self.TestSessionLocal() as db:
            bank = db.query(models.PiggyBank).filter_by(id=bank_id).one()
            active_closes = db.query(models.PeriodCloseSnapshot).filter_by(
                family_id=self.family_a_id, is_active=True
            ).count()
            self.assertEqual(bank.current_amount, 850)
            self.assertEqual(active_closes, 1)
            movements = db.query(models.PiggyBankOperation).filter_by(
                family_id=self.family_a_id, bank_id=bank_id
            ).all()
            self.assertEqual(len(movements), 1)
            self.assertEqual(movements[0].amount, 800)
            self.assertEqual(movements[0].balance_after, 850)
            self.assertIn("закрытии периода", movements[0].comment)

    def test_close_period_keep_category_carries_only_unspent_fund_balance(self):
        with self.TestSessionLocal() as db:
            family = db.query(models.Family).filter_by(id=self.family_a_id).one()
            family.current_period = "10.12.2026 – 09.01.2027"
            family.food_fund_budget = 1000
            family.food_fund_spent = 250
            family.household_fund_budget = 600
            family.household_fund_spent = 100
            car = models.CarProfile(
                family_id=self.family_a_id,
                maintenance_fund=300,
                fuel_spent_month=75,
            )
            db.add(car)
            db.commit()
            car_id = car.id

        response = self.client.post(
            "/budget/close_month_distribute",
            data={
                "target_food": "keep_category",
                "target_household": "keep_category",
                "target_auto": "keep_category",
            },
            follow_redirects=False,
        )
        self.assertEqual(response.status_code, 303)

        with self.TestSessionLocal() as db:
            family = db.query(models.Family).filter_by(id=self.family_a_id).one()
            car = db.query(models.CarProfile).filter_by(id=car_id).one()
            self.assertEqual(family.food_fund_budget, 750)
            self.assertEqual(family.food_fund_spent, 0)
            self.assertEqual(family.household_fund_budget, 500)
            self.assertEqual(family.household_fund_spent, 0)
            # The car maintenance reserve is cumulative, while monthly fuel
            # spending resets at the period boundary.
            self.assertEqual(car.maintenance_fund, 300)
            self.assertEqual(car.fuel_spent_month, 0)

    def test_period_close_resets_fully_spent_and_overspent_funds(self):
        with self.TestSessionLocal() as db:
            family = db.query(models.Family).filter_by(id=self.family_a_id).one()
            family.current_period = "10.12.2026 – 09.01.2027"
            family.food_fund_budget = 500
            family.food_fund_spent = 650
            family.household_fund_budget = 200
            family.household_fund_spent = 200
            db.commit()

        response = self.client.post(
            "/budget/close_month_distribute",
            data={
                "target_food": "keep_next",
                "target_household": "keep_category",
                "target_auto": "keep_next",
            },
            follow_redirects=False,
        )
        self.assertEqual(response.status_code, 303)
        with self.TestSessionLocal() as db:
            family = db.query(models.Family).filter_by(id=self.family_a_id).one()
            self.assertEqual(family.current_period, "10.01.2027 – 09.02.2027")
            self.assertEqual(family.food_fund_budget, 0)
            self.assertEqual(family.food_fund_spent, 0)
            self.assertEqual(family.household_fund_budget, 0)
            self.assertEqual(family.household_fund_spent, 0)

    def test_close_period_rejects_unknown_savings_destination_without_mutation(self):
        with self.TestSessionLocal() as db:
            family = db.query(models.Family).filter_by(id=self.family_a_id).one()
            family.current_period = "10.12.2026 – 09.01.2027"
            family.food_fund_budget = 1000
            family.food_fund_spent = 250
            db.commit()

        response = self.client.post(
            "/budget/close_month_distribute",
            data={"target_food": "bank_999999"},
            follow_redirects=False,
        )
        self.assertEqual(response.status_code, 303)
        self.assertIn("close_error=invalid_target", response.headers.get("location", ""))

        with self.TestSessionLocal() as db:
            family = db.query(models.Family).filter_by(id=self.family_a_id).one()
            self.assertEqual(family.current_period, "10.12.2026 – 09.01.2027")
            self.assertEqual(family.food_fund_budget, 1000)
            self.assertEqual(family.food_fund_spent, 250)
            self.assertEqual(
                db.query(models.PeriodCloseSnapshot).filter_by(
                    family_id=self.family_a_id, is_active=True
                ).count(),
                0,
            )

    def test_period_close_cannot_transfer_the_same_fund_twice(self):
        with self.TestSessionLocal() as db:
            family = db.query(models.Family).filter_by(id=self.family_a_id).one()
            family.current_period = "10.12.2026 – 09.01.2027"
            family.food_fund_budget = 1000
            family.food_fund_spent = 200
            bank = models.PiggyBank(
                family_id=self.family_a_id, owner_id=self.user_a_id,
                name="Savings", current_amount=50, is_shared=True,
            )
            db.add(bank)
            db.commit()
            bank_id = bank.id

        first = self.client.post(
            "/budget/close_month_distribute",
            data={"target_food": f"bank_{bank_id}"},
            follow_redirects=False,
        )
        self.assertEqual(first.status_code, 303)
        second = self.client.post(
            "/budget/close_month_distribute",
            data={"target_food": f"bank_{bank_id}"},
            follow_redirects=False,
        )
        self.assertEqual(second.status_code, 303)
        with self.TestSessionLocal() as db:
            family = db.query(models.Family).filter_by(id=self.family_a_id).one()
            bank = db.query(models.PiggyBank).filter_by(id=bank_id).one()
            self.assertEqual(family.current_period, "10.01.2027 – 09.02.2027")
            self.assertEqual(bank.current_amount, 850)
            self.assertEqual(
                db.query(models.PeriodCloseSnapshot).filter_by(
                    family_id=self.family_a_id, is_active=True
                ).count(),
                1,
            )
    def test_shared_period_close_leaves_personal_transactions_banks_and_payments_untouched(self):
        with self.TestSessionLocal() as db:
            family = db.query(models.Family).filter_by(id=self.family_a_id).one()
            family.current_period = "10.12.2026 – 09.01.2027"
            shared_bank = models.PiggyBank(
                family_id=self.family_a_id, owner_id=self.user_a_id,
                name="Family savings", current_amount=300, is_shared=True,
            )
            private_bank = models.PiggyBank(
                family_id=self.family_a_id, owner_id=self.user_a_id,
                name="Personal savings", current_amount=125, is_shared=False,
            )
            shared_payment = models.MandatoryPayment(
                family_id=self.family_a_id, owner_id=self.user_a_id,
                title="Family internet", default_amount=50,
                is_shared=True, is_paid_this_month=True,
            )
            private_payment = models.MandatoryPayment(
                family_id=self.family_a_id, owner_id=self.user_a_id,
                title="Personal subscription", default_amount=20,
                is_shared=False, is_paid_this_month=True,
            )
            unpaid_private_payment = models.MandatoryPayment(
                family_id=self.family_a_id, owner_id=self.user_a_id,
                title="Personal mobile", default_amount=35,
                is_shared=False, is_paid_this_month=False,
            )
            shared_tx = models.Transaction(
                family_id=self.family_a_id, user_id=self.user_a_id,
                type="expense", category="Family", amount=75,
                is_personal=False, period_label="", is_archived=False,
            )
            private_tx = models.Transaction(
                family_id=self.family_a_id, user_id=self.user_a_id,
                type="expense", category="Personal", amount=25,
                is_personal=True, period_label="", is_archived=False,
            )
            db.add_all([
                shared_bank, private_bank, shared_payment, private_payment,
                unpaid_private_payment, shared_tx, private_tx,
            ])
            db.commit()
            ids = {
                "shared_bank": shared_bank.id, "private_bank": private_bank.id,
                "shared_payment": shared_payment.id, "private_payment": private_payment.id,
                "unpaid_private_payment": unpaid_private_payment.id,
                "shared_tx": shared_tx.id, "private_tx": private_tx.id,
            }

        closed = self.client.post(
            "/budget/close_month_distribute",
            data={"target_food": "keep_next", "target_household": "keep_next", "target_auto": "keep_next"},
            follow_redirects=False,
        )
        self.assertEqual(closed.status_code, 303)
        with self.TestSessionLocal() as db:
            shared_tx = db.query(models.Transaction).filter_by(id=ids["shared_tx"]).one()
            private_tx = db.query(models.Transaction).filter_by(id=ids["private_tx"]).one()
            shared_payment = db.query(models.MandatoryPayment).filter_by(id=ids["shared_payment"]).one()
            private_payment = db.query(models.MandatoryPayment).filter_by(id=ids["private_payment"]).one()
            private_bank = db.query(models.PiggyBank).filter_by(id=ids["private_bank"]).one()
            self.assertTrue(shared_tx.is_archived)
            self.assertFalse(private_tx.is_archived)
            self.assertEqual(private_tx.period_label, "")
            self.assertFalse(shared_payment.is_paid_this_month)
            self.assertTrue(private_payment.is_paid_this_month)
            self.assertEqual(private_bank.current_amount, 125)

            # Personal activity after the shared close must not block a safe undo.
            deleted_personal_tx = models.Transaction(
                family_id=self.family_a_id, user_id=self.user_a_id,
                type="expense", category="Personal test", amount=15,
                is_personal=True, period_label="", is_archived=False,
            )
            db.add(deleted_personal_tx)
            db.commit()
            deleted_personal_tx_id = deleted_personal_tx.id

        personal_bank_deposit = self.client.post(
            f"/piggy/adjust/{ids['private_bank']}",
            data={
                "action": "add", "amount": "15",
                "operation_key": "personal-deposit-after-close",
                "b_mode": "personal",
            },
            follow_redirects=False,
        )
        self.assertEqual(personal_bank_deposit.status_code, 303)

        edited = self.client.post(
            f"/transaction/edit/{ids['private_tx']}",
            data={
                "category": "Personal updated", "amount": "30",
                "comment": "Edited after shared close",
                "operation_key": "edit-personal-after-close",
                "b_mode": "personal",
            },
            follow_redirects=False,
        )
        self.assertEqual(edited.status_code, 303)

        deleted = self.client.post(
            f"/transaction/delete/{deleted_personal_tx_id}",
            data={"b_mode": "personal"}, follow_redirects=False,
        )
        self.assertEqual(deleted.status_code, 303)

        personal_payment_paid = self.client.post(
            f"/mandatory/pay/{ids['unpaid_private_payment']}",
            data={"actual_amount": "38", "b_mode": "personal"},
            follow_redirects=False,
        )
        self.assertEqual(personal_payment_paid.status_code, 303)

        reopened = self.client.post("/budget/reopen_period", follow_redirects=False)
        self.assertEqual(reopened.status_code, 303)
        self.assertIn("period_reopened=1", reopened.headers.get("location", ""))
        with self.TestSessionLocal() as db:
            shared_tx = db.query(models.Transaction).filter_by(id=ids["shared_tx"]).one()
            private_tx = db.query(models.Transaction).filter_by(id=ids["private_tx"]).one()
            shared_payment = db.query(models.MandatoryPayment).filter_by(id=ids["shared_payment"]).one()
            private_payment = db.query(models.MandatoryPayment).filter_by(id=ids["private_payment"]).one()
            unpaid_private_payment = db.query(models.MandatoryPayment).filter_by(
                id=ids["unpaid_private_payment"]
            ).one()
            private_bank = db.query(models.PiggyBank).filter_by(id=ids["private_bank"]).one()
            self.assertFalse(shared_tx.is_archived)
            self.assertTrue(private_tx.is_archived is False)
            self.assertEqual(private_tx.amount, 30)
            self.assertTrue(shared_payment.is_paid_this_month)
            self.assertTrue(private_payment.is_paid_this_month)
            self.assertTrue(unpaid_private_payment.is_paid_this_month)
            personal_payment_tx = db.query(models.Transaction).filter_by(
                family_id=self.family_a_id,
                category="Обязательный платеж",
                comment="Personal mobile",
                is_personal=True,
            ).one()
            self.assertEqual(personal_payment_tx.amount, 38)
            self.assertEqual(private_bank.current_amount, 140)
            personal_bank_operations = db.query(models.PiggyBankOperation).filter_by(
                family_id=self.family_a_id, bank_id=ids["private_bank"]
            ).all()
            self.assertEqual(len(personal_bank_operations), 1)
            self.assertEqual(personal_bank_operations[0].operation_type, "deposit")
            self.assertEqual(personal_bank_operations[0].amount, 15)
            self.assertEqual(personal_bank_operations[0].balance_after, 140)

    def test_period_close_can_transfer_auto_reserve_to_shared_bank_and_restore_it(self):
        with self.TestSessionLocal() as db:
            family = db.query(models.Family).filter_by(id=self.family_a_id).one()
            family.current_period = "10.12.2026 – 09.01.2027"
            car = models.CarProfile(
                family_id=self.family_a_id,
                maintenance_fund=725,
                fuel_spent_month=180,
            )
            bank = models.PiggyBank(
                family_id=self.family_a_id,
                owner_id=self.user_a_id,
                name="Family reserve",
                current_amount=125,
                is_shared=True,
            )
            db.add_all([car, bank])
            db.commit()
            car_id, bank_id = car.id, bank.id

        closed = self.client.post(
            "/budget/close_month_distribute",
            data={
                "target_food": "keep_next",
                "target_household": "keep_next",
                "target_auto": f"bank_{bank_id}",
                "operation_key": "close-auto-reserve-transfer",
            },
            follow_redirects=False,
        )
        self.assertEqual(closed.status_code, 303)
        with self.TestSessionLocal() as db:
            car = db.query(models.CarProfile).filter_by(id=car_id).one()
            bank = db.query(models.PiggyBank).filter_by(id=bank_id).one()
            movements = db.query(models.PiggyBankOperation).filter_by(
                family_id=self.family_a_id, bank_id=bank_id
            ).all()
            self.assertEqual(car.maintenance_fund, 0)
            self.assertEqual(car.fuel_spent_month, 0)
            self.assertEqual(bank.current_amount, 850)
            self.assertEqual(len(movements), 1)
            self.assertEqual(movements[0].operation_type, "deposit")
            self.assertEqual(movements[0].amount, 725)
            self.assertEqual(movements[0].balance_after, 850)

        reopened = self.client.post("/budget/reopen_period", follow_redirects=False)
        self.assertEqual(reopened.status_code, 303)
        self.assertIn("period_reopened=1", reopened.headers.get("location", ""))
        with self.TestSessionLocal() as db:
            car = db.query(models.CarProfile).filter_by(id=car_id).one()
            bank = db.query(models.PiggyBank).filter_by(id=bank_id).one()
            movements = db.query(models.PiggyBankOperation).filter_by(
                family_id=self.family_a_id, bank_id=bank_id
            ).order_by(models.PiggyBankOperation.id).all()
            self.assertEqual(car.maintenance_fund, 725)
            self.assertEqual(car.fuel_spent_month, 180)
            self.assertEqual(bank.current_amount, 125)
            self.assertEqual(len(movements), 2)
            self.assertEqual(movements[1].operation_type, "withdrawal")
            self.assertEqual(movements[1].amount, 725)
            self.assertEqual(movements[1].balance_after, 125)
            self.assertEqual(
                movements[1].comment,
                "Отмена переноса при отмене закрытия периода",
            )

        # A second undo request has no active snapshot to restore and must not
        # append another compensating movement to the savings history.
        repeated_reopen = self.client.post(
            "/budget/reopen_period", follow_redirects=False
        )
        self.assertEqual(repeated_reopen.status_code, 303)
        self.assertNotIn(
            "period_reopened=1", repeated_reopen.headers.get("location", "")
        )
        with self.TestSessionLocal() as db:
            bank = db.query(models.PiggyBank).filter_by(id=bank_id).one()
            movements = db.query(models.PiggyBankOperation).filter_by(
                family_id=self.family_a_id, bank_id=bank_id
            ).all()
            self.assertEqual(bank.current_amount, 125)
            self.assertEqual(len(movements), 2)

    def test_budget_period_close_can_be_reopened_and_restores_state(self):
        with self.TestSessionLocal() as db:
            family = db.query(models.Family).filter_by(id=self.family_a_id).one()
            family.current_period = "10.12.2026 – 09.01.2027"
            family.food_fund_budget = 1000
            family.food_fund_spent = 200
            family.household_fund_budget = 500
            family.household_fund_spent = 100
            car = models.CarProfile(family_id=self.family_a_id, maintenance_fund=300, fuel_spent_month=120)
            bank = models.PiggyBank(
                family_id=self.family_a_id, owner_id=self.user_a_id,
                name="Savings", current_amount=50, is_shared=True,
            )
            payment = models.MandatoryPayment(
                family_id=self.family_a_id, owner_id=self.user_a_id,
                title="Internet", default_amount=700, is_paid_this_month=True,
            )
            unpaid_payment = models.MandatoryPayment(
                family_id=self.family_a_id, owner_id=self.user_a_id,
                title="Mobile", default_amount=300, is_paid_this_month=False,
            )
            transaction = models.Transaction(
                family_id=self.family_a_id, user_id=self.user_a_id,
                type="expense", category="Food", amount=200,
                period_label="", is_archived=False,
            )
            previously_archived_transaction = models.Transaction(
                family_id=self.family_a_id, user_id=self.user_a_id,
                type="income", category="Old income", amount=450,
                period_label="10.11.2026 – 09.12.2026", is_archived=True,
            )
            db.add_all([
                car, bank, payment, unpaid_payment,
                transaction, previously_archived_transaction,
            ])
            db.commit()
            car_id, bank_id, payment_id = car.id, bank.id, payment.id
            unpaid_payment_id = unpaid_payment.id
            transaction_id = transaction.id
            archived_transaction_id = previously_archived_transaction.id

        response = self.client.post("/budget/close_month_distribute", data={
            "target_food": f"bank_{bank_id}",
            "target_household": "keep_next",
            "target_auto": "keep_next",
        }, follow_redirects=False)
        self.assertEqual(response.status_code, 303)

        with self.TestSessionLocal() as db:
            family = db.query(models.Family).filter_by(id=self.family_a_id).one()
            car = db.query(models.CarProfile).filter_by(id=car_id).one()
            bank = db.query(models.PiggyBank).filter_by(id=bank_id).one()
            payment = db.query(models.MandatoryPayment).filter_by(id=payment_id).one()
            unpaid_payment = db.query(models.MandatoryPayment).filter_by(id=unpaid_payment_id).one()
            transaction = db.query(models.Transaction).filter_by(id=transaction_id).one()
            archived_transaction = db.query(models.Transaction).filter_by(id=archived_transaction_id).one()
            self.assertEqual(family.current_period, "10.01.2027 – 09.02.2027")
            self.assertEqual(bank.current_amount, 850)
            self.assertEqual(family.food_fund_budget, 0)
            self.assertEqual(family.household_fund_budget, 400)
            self.assertFalse(payment.is_paid_this_month)
            self.assertFalse(unpaid_payment.is_paid_this_month)
            self.assertEqual(car.fuel_spent_month, 0)
            self.assertTrue(transaction.is_archived)
            self.assertEqual(transaction.period_label, "10.12.2026 – 09.01.2027")
            self.assertTrue(archived_transaction.is_archived)
            self.assertEqual(archived_transaction.period_label, "10.11.2026 – 09.12.2026")

        response = self.client.post("/budget/reopen_period", follow_redirects=False)
        self.assertEqual(response.status_code, 303)
        with self.TestSessionLocal() as db:
            family = db.query(models.Family).filter_by(id=self.family_a_id).one()
            car = db.query(models.CarProfile).filter_by(id=car_id).one()
            bank = db.query(models.PiggyBank).filter_by(id=bank_id).one()
            payment = db.query(models.MandatoryPayment).filter_by(id=payment_id).one()
            unpaid_payment = db.query(models.MandatoryPayment).filter_by(id=unpaid_payment_id).one()
            transaction = db.query(models.Transaction).filter_by(id=transaction_id).one()
            archived_transaction = db.query(models.Transaction).filter_by(id=archived_transaction_id).one()
            self.assertEqual(family.current_period, "10.12.2026 – 09.01.2027")
            self.assertEqual(family.food_fund_budget, 1000)
            self.assertEqual(family.food_fund_spent, 200)
            self.assertEqual(family.household_fund_budget, 500)
            self.assertEqual(family.household_fund_spent, 100)
            self.assertEqual(bank.current_amount, 50)
            self.assertTrue(payment.is_paid_this_month)
            self.assertFalse(unpaid_payment.is_paid_this_month)
            self.assertEqual(car.maintenance_fund, 300)
            self.assertEqual(car.fuel_spent_month, 120)
            self.assertFalse(transaction.is_archived)
            self.assertEqual(transaction.period_label, "")
            self.assertTrue(archived_transaction.is_archived)
            self.assertEqual(archived_transaction.period_label, "10.11.2026 – 09.12.2026")
            self.assertFalse(db.query(models.PeriodCloseSnapshot).filter_by(
                family_id=self.family_a_id, is_active=True
            ).first())
            movements = db.query(models.PiggyBankOperation).filter_by(
                family_id=self.family_a_id, bank_id=bank_id
            ).order_by(models.PiggyBankOperation.id).all()
            self.assertEqual(len(movements), 2)
            self.assertEqual(movements[0].operation_type, "deposit")
            self.assertEqual(movements[0].amount, 800)
            self.assertEqual(movements[1].operation_type, "withdrawal")
            self.assertEqual(movements[1].amount, 800)
            self.assertEqual(movements[1].balance_after, 50)
            self.assertIn("Отмена переноса", movements[1].comment)


    def test_budget_period_automatically_rolls_over_on_the_10th(self):
        with self.TestSessionLocal() as db:
            family = db.query(models.Family).filter_by(id=self.family_a_id).one()
            family.current_period = "10.11.2026 – 09.12.2026"
            family.food_fund_budget = 1000
            family.food_fund_spent = 250
            family.household_fund_budget = 600
            family.household_fund_spent = 100
            payment = models.MandatoryPayment(
                family_id=self.family_a_id, owner_id=self.user_a_id,
                title="Internet", default_amount=700, is_paid_this_month=True,
            )
            car = models.CarProfile(family_id=self.family_a_id, fuel_spent_month=320)
            personal_payment = models.MandatoryPayment(
                family_id=self.family_a_id, owner_id=self.user_a_id,
                title="Personal subscription", default_amount=20,
                is_shared=False, is_paid_this_month=True,
            )
            transaction = models.Transaction(
                family_id=self.family_a_id, user_id=self.user_a_id,
                type="expense", category="Food", amount=250,
                is_personal=False, period_label="", is_archived=False,
            )
            personal_transaction = models.Transaction(
                family_id=self.family_a_id, user_id=self.user_a_id,
                type="expense", category="Personal", amount=25,
                is_personal=True, period_label="", is_archived=False,
            )
            db.add_all([payment, personal_payment, car, transaction, personal_transaction])
            db.commit()
            payment_id, personal_payment_id = payment.id, personal_payment.id
            car_id, transaction_id = car.id, transaction.id
            personal_transaction_id = personal_transaction.id

        original_period_fn = main_module.get_current_period_label
        main_module.get_current_period_label = lambda: "10.12.2026 – 09.01.2027"
        try:
            response = self.client.get("/?tab=budget")
        finally:
            main_module.get_current_period_label = original_period_fn
        self.assertEqual(response.status_code, 200)

        with self.TestSessionLocal() as db:
            family = db.query(models.Family).filter_by(id=self.family_a_id).one()
            payment = db.query(models.MandatoryPayment).filter_by(id=payment_id).one()
            personal_payment = db.query(models.MandatoryPayment).filter_by(id=personal_payment_id).one()
            car = db.query(models.CarProfile).filter_by(id=car_id).one()
            transaction = db.query(models.Transaction).filter_by(id=transaction_id).one()
            personal_transaction = db.query(models.Transaction).filter_by(id=personal_transaction_id).one()
            self.assertEqual(family.current_period, "10.12.2026 – 09.01.2027")
            self.assertEqual(family.food_fund_budget, 750)
            self.assertEqual(family.food_fund_spent, 0)
            self.assertEqual(family.household_fund_budget, 500)
            self.assertEqual(family.household_fund_spent, 0)
            self.assertFalse(payment.is_paid_this_month)
            self.assertTrue(personal_payment.is_paid_this_month)
            self.assertEqual(car.fuel_spent_month, 0)
            self.assertTrue(transaction.is_archived)
            self.assertEqual(transaction.period_label, "10.11.2026 – 09.12.2026")
            self.assertFalse(personal_transaction.is_archived)
            self.assertEqual(personal_transaction.period_label, "")


    def test_automatic_rollover_rechecks_period_after_shared_ledger_lock(self):
        with self.TestSessionLocal() as db:
            family = db.query(models.Family).filter_by(id=self.family_a_id).one()
            family.current_period = "10.11.2026 – 09.12.2026"
            transaction = models.Transaction(
                family_id=self.family_a_id, user_id=self.user_a_id,
                type="expense", category="Food", amount=250,
                is_personal=False, period_label=family.current_period,
                is_archived=False,
            )
            db.add(transaction)
            db.commit()
            transaction_id = transaction.id

        lock_calls = []
        def another_request_completed_rollover(db, family_id):
            lock_calls.append(family_id)
            family = db.query(models.Family).filter_by(id=family_id).one()
            family.current_period = "10.12.2026 – 09.01.2027"
            # Simulate the other request's committed transaction, not merely a
            # pending flush in this request's own session.
            db.commit()
            return True

        with (
            patch.object(main_module, "_lock_family_budget", side_effect=another_request_completed_rollover),
            patch.object(main_module.realtime, "now_msk", return_value=datetime(2026, 12, 10, 12, 0)),
        ):
            response = self.client.get("/?tab=budget")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(lock_calls, [self.family_a_id], "Expired periods must acquire the shared-ledger lock")
        with self.TestSessionLocal() as db:
            family = db.query(models.Family).filter_by(id=self.family_a_id).one()
            transaction = db.query(models.Transaction).filter_by(id=transaction_id).one()
            self.assertEqual(family.current_period, "10.12.2026 – 09.01.2027")
            self.assertFalse(transaction.is_archived)

    def test_manual_close_undo_window_ends_when_next_period_starts(self):
        with self.TestSessionLocal() as db:
            family = db.query(models.Family).filter_by(id=self.family_a_id).one()
            family.current_period = "10.12.2026 – 09.01.2027"
            snapshot = models.PeriodCloseSnapshot(
                family_id=self.family_a_id,
                previous_period="10.12.2026 – 09.01.2027",
                next_period="10.01.2027 – 09.02.2027",
                snapshot_json="{}",
                is_active=True,
            )
            db.add(snapshot)
            db.commit()
            snapshot_id = snapshot.id

        original_now_fn = main_module.realtime.now_msk
        main_module.realtime.now_msk = lambda: datetime(2027, 1, 10, 12, 0)
        try:
            response = self.client.get("/?tab=budget")
        finally:
            main_module.realtime.now_msk = original_now_fn
        self.assertEqual(response.status_code, 200)
        with self.TestSessionLocal() as db:
            snapshot = db.query(models.PeriodCloseSnapshot).filter_by(id=snapshot_id).one()
            self.assertFalse(snapshot.is_active)




    def test_profile_update_serializes_payday_changes_with_budget_period_lock(self):
        with patch.object(main_module, "_lock_family_budget", wraps=main_module._lock_family_budget) as lock:
            response = self.client.post(
                "/profile/update",
                data={
                    "display_name": "User A", "birth_date": "", "gender": "M",
                    "theme": "light", "salary_day": "12",
                },
                follow_redirects=False,
            )
        self.assertEqual(response.status_code, 303)
        lock.assert_called_once_with(unittest.mock.ANY, self.family_a_id)

    def test_profile_salary_day_updates_shared_cycle_and_extends_current_period(self):
        with self.TestSessionLocal() as db:
            family = db.query(models.Family).filter_by(id=self.family_a_id).one()
            family.current_period = "10.12.2026 – 09.01.2027"
            db.commit()

        response = self.client.post(
            "/profile/update",
            data={
                "display_name": "User A",
                "birth_date": "",
                "gender": "M",
                "theme": "light",
                "show_statuses": "on",
                "salary_day": "10",
            },
            follow_redirects=False,
        )
        self.assertEqual(response.status_code, 303)
        with self.TestSessionLocal() as db:
            user = db.query(models.User).filter_by(id=self.user_a_id).one()
            family = db.query(models.Family).filter_by(id=self.family_a_id).one()
            self.assertEqual(user.salary_day, 10)
            self.assertEqual(family.budget_close_day, 10)
            self.assertEqual(family.current_period, "10.12.2026 – 10.01.2027")

    def test_shared_budget_waits_for_all_income_confirmations_before_auto_close(self):
        period = "11.11.2026 – 10.12.2026"
        with self.TestSessionLocal() as db:
            family = db.query(models.Family).filter_by(id=self.family_a_id).one()
            family.current_period = period
            family.budget_close_day = 10
            user_a = db.query(models.User).filter_by(id=self.user_a_id).one()
            user_b = db.query(models.User).filter_by(id=self.user_b_id).one()
            user_a.salary_day = 5
            user_b.salary_day = 10
            db.add(models.Transaction(
                family_id=self.family_a_id, user_id=self.user_a_id, author_name=user_a.display_name,
                type="income", category="Зарплата", amount=50000, period_label=period,
                is_salary_contribution=True, is_archived=False,
            ))
            db.commit()

        original_now_fn = main_module.realtime.now_msk
        main_module.realtime.now_msk = lambda: datetime(2026, 12, 12, 12, 0)
        try:
            response = self.client.get("/?tab=budget")
            self.assertEqual(response.status_code, 200)
            with self.TestSessionLocal() as db:
                family = db.query(models.Family).filter_by(id=self.family_a_id).one()
                self.assertEqual(family.current_period, period)

            self.client.cookies.set("user_id", make_session_cookie(self.user_b_id))
            response = self.client.post(
                "/transaction/add",
                data={"t_type": "income", "category": "Дивиденды", "amount": "60000", "is_salary_contribution": "on"},
                follow_redirects=False,
            )
            self.assertEqual(response.status_code, 303)
            response = self.client.get("/?tab=budget")
            self.assertEqual(response.status_code, 200)
            with self.TestSessionLocal() as db:
                family = db.query(models.Family).filter_by(id=self.family_a_id).one()
                self.assertEqual(family.current_period, period)

            self.client.cookies.set("user_id", make_session_cookie(self.user_a_id))
            self.client.post("/budget/income/confirm", data={"confirmation": "complete"}, follow_redirects=False)
            self.client.cookies.set("user_id", make_session_cookie(self.user_b_id))
            self.client.post("/budget/income/confirm", data={"confirmation": "complete"}, follow_redirects=False)
            response = self.client.get("/?tab=budget")
            self.assertEqual(response.status_code, 200)
        finally:
            main_module.realtime.now_msk = original_now_fn

        with self.TestSessionLocal() as db:
            family = db.query(models.Family).filter_by(id=self.family_a_id).one()
            self.assertEqual(family.current_period, "11.12.2026 – 10.01.2027")
            transactions = db.query(models.Transaction).filter_by(family_id=self.family_a_id).all()
            self.assertEqual(len(transactions), 2)
            self.assertTrue(all(tx.is_archived for tx in transactions))



    def test_auto_close_allows_one_income_recipient_and_one_member_with_no_income_setting(self):
        period = "11.11.2026 – 10.12.2026"
        with self.TestSessionLocal() as db:
            family = db.query(models.Family).filter_by(id=self.family_a_id).one()
            family.current_period = period
            family.budget_close_day = 10
            user_a = db.query(models.User).filter_by(id=self.user_a_id).one()
            user_b = db.query(models.User).filter_by(id=self.user_b_id).one()
            user_a.salary_day = 10
            user_b.salary_day = None
            db.commit()

        # Only the member who may contribute needs to confirm; the other member
        # is deliberately excluded from income tracking.
        response = self.client.post(
            "/budget/income/confirm", data={"confirmation": "no_income"}, follow_redirects=False
        )
        self.assertEqual(response.status_code, 303)

        original_now_fn = main_module.realtime.now_msk
        main_module.realtime.now_msk = lambda: datetime(2026, 12, 11, 12, 0)
        try:
            response = self.client.get("/?tab=budget")
            self.assertEqual(response.status_code, 200)
        finally:
            main_module.realtime.now_msk = original_now_fn

        with self.TestSessionLocal() as db:
            family = db.query(models.Family).filter_by(id=self.family_a_id).one()
            self.assertEqual(family.current_period, "11.12.2026 – 10.01.2027")
            status = main_module.get_salary_cycle_status(db, self.family_a_id, family.current_period)
            self.assertEqual([member.id for member in status["configured"]], [self.user_a_id])
            self.assertEqual([member.id for member in status["missing"]], [self.user_a_id])

    def test_period_end_supports_day_31_and_short_months(self):
        self.assertEqual(
            main_module.get_next_period_label("01.01.2027 – 31.01.2027", 31),
            "01.02.2027 – 28.02.2027",
        )
        self.assertEqual(
            main_module.get_next_period_label("11.01.2027 – 10.02.2027", 5),
            "11.02.2027 – 05.03.2027",
        )

    def test_registration_password_error_preserves_non_secret_fields(self):
        response = self.client.post(
            "/register",
            data={
                "display_name": "Анна",
                "username": "anna_25",
                "password": "weak",
                "confirm_password": "weak",
                "invite_code": "ABC123",
            },
            follow_redirects=False,
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("Анна", response.text)
        self.assertIn("anna_25", response.text)
        self.assertIn("ABC123", response.text)
        self.assertNotIn('value="weak"', response.text)

    def test_registration_rejects_mismatched_password_confirmation(self):
        response = self.client.post(
            "/register",
            data={
                "display_name": "Анна",
                "username": "anna_26",
                "password": "StrongPass1!",
                "confirm_password": "DifferentPass1!",
            },
            follow_redirects=False,
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("Пароли не совпадают", response.text)
        with self.TestSessionLocal() as db:
            self.assertIsNone(db.query(models.User).filter_by(username="anna_26").one_or_none())


    def test_english_progress_requires_authentication(self):
        self.client.cookies.clear()
        response = self.client.get("/api/english/progress")
        self.assertEqual(response.status_code, 401)

        response = self.client.put(
            "/api/english/progress",
            json={"revision": 0, "progress": {"familyCenterEnglishA0_v1": {"done": True}}},
        )
        self.assertEqual(response.status_code, 401)

    def test_english_progress_is_saved_and_revision_conflicts_are_rejected(self):
        payload = {"familyCenterEnglishA0_v1": {"completed": [1, 2, 3]}, "familyCenterEnglishGames_v1": {"played": 3, "bestWords": 8}, "familyCenterEnglishFoundationsA0_v1": {"0": {"done": True, "score": 5}}}
        first = self.client.get("/api/english/progress")
        self.assertEqual(first.status_code, 200)
        self.assertEqual(first.json()["revision"], 0)
        self.assertEqual(first.json()["user_id"], self.user_a_id)
        self.assertEqual(first.json()["family_id"], self.family_a_id)
        self.assertEqual(first.json()["progress"], {})

        saved = self.client.put(
            "/api/english/progress",
            json={"revision": 0, "progress": payload, "expected_user_id": self.user_a_id, "expected_family_id": self.family_a_id},
        )
        self.assertEqual(saved.status_code, 200)
        self.assertEqual(saved.json()["revision"], 1)

        conflict = self.client.put(
            "/api/english/progress",
            json={"revision": 0, "progress": {"familyCenterEnglishA0_v1": {"completed": []}}, "expected_user_id": self.user_a_id, "expected_family_id": self.family_a_id},
        )
        self.assertEqual(conflict.status_code, 409)
        self.assertEqual(conflict.json()["revision"], 1)
        self.assertEqual(conflict.json()["progress"], payload)

        current = self.client.get("/api/english/progress")
        self.assertEqual(current.json()["progress"], payload)

    def test_english_progress_is_private_to_each_account(self):
        payload_a = {"familyCenterEnglishA0_v1": {"completed": [1]}}
        self.client.put("/api/english/progress", json={
            "revision": 0, "progress": payload_a,
            "expected_user_id": self.user_a_id, "expected_family_id": self.family_a_id,
        })

        self.client.cookies.set("user_id", make_session_cookie(self.user_b_id))
        other = self.client.get("/api/english/progress")
        self.assertEqual(other.status_code, 200)
        self.assertEqual(other.json()["revision"], 0)
        self.assertEqual(other.json()["progress"], {})

        payload_b = {"familyCenterEnglishA0_v1": {"completed": [2]}}
        saved_b = self.client.put("/api/english/progress", json={"revision": 0, "progress": payload_b, "expected_user_id": self.user_b_id, "expected_family_id": self.family_a_id})
        self.assertEqual(saved_b.status_code, 200)
        self.assertEqual(saved_b.json()["user_id"], self.user_b_id)

        self.client.cookies.clear()
        self.client.cookies.set("user_id", make_session_cookie(self.user_a_id))
        own = self.client.get("/api/english/progress")
        self.assertEqual(own.status_code, 200)
        self.assertEqual(own.json()["user_id"], self.user_a_id)
        self.assertEqual(own.json()["progress"], payload_a)

    def test_english_progress_rejects_stale_tab_identity(self):
        self.client.cookies.set("user_id", make_session_cookie(self.user_b_id))
        current = self.client.get("/api/english/progress")
        self.assertEqual(current.status_code, 200)
        self.assertEqual(current.json()["user_id"], self.user_b_id)
        self.assertEqual(current.json()["family_id"], self.family_a_id)

        stale_write = self.client.put("/api/english/progress", json={
            "revision": 0, "progress": {"familyCenterEnglishA0_v1": {"completed": [99]}},
            "expected_user_id": self.user_a_id, "expected_family_id": self.family_a_id,
        })
        self.assertEqual(stale_write.status_code, 409)
        self.assertEqual(stale_write.json()["error"], "identity_mismatch")
        with self.TestSessionLocal() as db:
            self.assertIsNone(db.query(models.EnglishCourseSnapshot).filter_by(
                user_id=self.user_b_id,
            ).first())


    def test_english_progress_rejects_unknown_keys_and_oversized_payloads(self):
        unknown = self.client.put(
            "/api/english/progress",
            json={"revision": 0, "progress": {"unapproved_key": {"value": 1}}, "expected_user_id": self.user_a_id, "expected_family_id": self.family_a_id},
        )
        self.assertEqual(unknown.status_code, 400)

        oversized = self.client.put(
            "/api/english/progress",
            content=b"x" * (512 * 1024 + 1),
            headers={"content-type": "application/json"},
        )
        self.assertEqual(oversized.status_code, 413)

    def test_english_progress_respects_account_module_permission(self):
        with self.TestSessionLocal() as db:
            actor = db.query(models.User).filter_by(id=self.user_a_id).one()
            actor.show_english = False
            db.commit()
        response = self.client.get("/api/english/progress")
        self.assertEqual(response.status_code, 403)
        denied_write = self.client.put("/api/english/progress", json={
            "revision": 0, "progress": {},
            "expected_user_id": self.user_a_id, "expected_family_id": self.family_a_id,
        })
        self.assertEqual(denied_write.status_code, 403)
        self.assertEqual(denied_write.json()["error"], "english_access_disabled")


    def test_english_progress_get_handles_corrupt_and_non_object_snapshots(self):
        with self.TestSessionLocal() as db:
            db.add(models.EnglishCourseSnapshot(
                user_id=self.user_a_id, payload_json="not-json", revision=3,
                updated_at=None,
            ))
            db.commit()

        corrupt = self.client.get("/api/english/progress")
        self.assertEqual(corrupt.status_code, 200)
        self.assertEqual(corrupt.json()["progress"], {})
        self.assertEqual(corrupt.json()["revision"], 3)

        with self.TestSessionLocal() as db:
            row = db.query(models.EnglishCourseSnapshot).filter_by(user_id=self.user_a_id).one()
            row.payload_json = "[]"
            db.commit()
        non_object = self.client.get("/api/english/progress")
        self.assertEqual(non_object.status_code, 200)
        self.assertEqual(non_object.json()["progress"], {})

    def test_english_progress_put_rejects_invalid_json_shapes_and_revisions(self):
        headers = {"content-type": "application/json"}
        malformed = self.client.put("/api/english/progress", content=b"{", headers=headers)
        self.assertEqual(malformed.status_code, 400)
        self.assertEqual(malformed.json()["error"], "invalid_json")

        invalid_utf8 = self.client.put("/api/english/progress", content=b"\xff", headers=headers)
        self.assertEqual(invalid_utf8.status_code, 400)
        self.assertEqual(invalid_utf8.json()["error"], "invalid_json")

        body_not_object = self.client.put("/api/english/progress", content=b"[]", headers=headers)
        self.assertEqual(body_not_object.status_code, 400)
        self.assertEqual(body_not_object.json()["error"], "invalid_payload")

        progress_not_object = self.client.put(
            "/api/english/progress",
            json={"revision": 0, "progress": [], "expected_user_id": self.user_a_id, "expected_family_id": self.family_a_id},
        )
        self.assertEqual(progress_not_object.status_code, 400)
        self.assertEqual(progress_not_object.json()["error"], "invalid_payload")

        invalid_revision = self.client.put(
            "/api/english/progress",
            json={"revision": "not-a-number", "progress": {}, "expected_user_id": self.user_a_id, "expected_family_id": self.family_a_id},
        )
        self.assertEqual(invalid_revision.status_code, 400)
        self.assertEqual(invalid_revision.json()["error"], "invalid_revision")

    def test_english_progress_put_rejects_encoded_oversize_and_serialization_failure(self):
        import json

        large_progress = {"familyCenterEnglishA0_v1": "x" * (501 * 1024)}
        raw = json.dumps({
            "revision": 0, "progress": large_progress,
            "expected_user_id": self.user_a_id, "expected_family_id": self.family_a_id,
        }).encode("utf-8")
        self.assertLess(len(raw), 512 * 1024)
        oversized = self.client.put(
            "/api/english/progress", content=raw,
            headers={"content-type": "application/json"},
        )
        self.assertEqual(oversized.status_code, 413)
        self.assertEqual(oversized.json()["error"], "payload_too_large")

        payload = {"familyCenterEnglishA0_v1": {"done": True}}
        original_dumps = main_module.json.dumps

        def fail_only_for_progress(value, *args, **kwargs):
            if value == payload:
                raise TypeError("test serialization failure")
            return original_dumps(value, *args, **kwargs)

        request_body = json.dumps({
            "revision": 0, "progress": payload,
            "expected_user_id": self.user_a_id, "expected_family_id": self.family_a_id,
        }).encode("utf-8")
        with patch.object(main_module.json, "dumps", side_effect=fail_only_for_progress):
            failed = self.client.put(
                "/api/english/progress", content=request_body,
                headers={"content-type": "application/json"},
            )
        self.assertEqual(failed.status_code, 400)
        self.assertEqual(failed.json()["error"], "invalid_progress_data")

    def test_english_progress_put_updates_snapshot_and_handles_corrupt_conflict_data(self):
        payload = {"familyCenterEnglishA0_v1": {"completed": [1]}}
        first = self.client.put("/api/english/progress", json={
            "revision": 0, "progress": payload,
            "expected_user_id": self.user_a_id, "expected_family_id": self.family_a_id,
        })
        self.assertEqual(first.status_code, 200)
        updated_payload = {"familyCenterEnglishA0_v1": {"completed": [1, 2]}}
        updated = self.client.put("/api/english/progress", json={
            "revision": 1, "progress": updated_payload,
            "expected_user_id": self.user_a_id, "expected_family_id": self.family_a_id,
        })
        self.assertEqual(updated.status_code, 200)
        self.assertEqual(updated.json()["revision"], 2)
        self.assertEqual(self.client.get("/api/english/progress").json()["progress"], updated_payload)

        with self.TestSessionLocal() as db:
            row = db.query(models.EnglishCourseSnapshot).filter_by(user_id=self.user_a_id).one()
            row.payload_json = "broken-json"
            db.commit()
        conflict = self.client.put("/api/english/progress", json={
            "revision": 0, "progress": payload,
            "expected_user_id": self.user_a_id, "expected_family_id": self.family_a_id,
        })
        self.assertEqual(conflict.status_code, 409)
        self.assertEqual(conflict.json()["error"], "revision_conflict")
        self.assertEqual(conflict.json()["progress"], {})

        self.client.cookies.set("user_id", make_session_cookie(self.user_b_id))
        missing_row_conflict = self.client.put("/api/english/progress", json={
            "revision": 1, "progress": payload,
            "expected_user_id": self.user_b_id, "expected_family_id": self.family_a_id,
        })
        self.assertEqual(missing_row_conflict.status_code, 409)
        self.assertEqual(missing_row_conflict.json()["revision"], 0)

    def test_english_answer_updates_mastery_and_ignores_disabled_or_anonymous_users(self):
        with self.TestSessionLocal() as db:
            word = models.EnglishWord(level="A0", block_num=1, word="cat", translation="кот")
            db.add(word)
            db.commit()
            word_id = word.id

        for _ in range(4):
            response = self.client.post("/english/answer", data={
                "word_id": word_id, "is_correct": 1, "mode": "quiz",
            })
            self.assertEqual(response.status_code, 200)
        with self.TestSessionLocal() as db:
            progress = db.query(models.UserEnglishProgress).filter_by(
                user_id=self.user_a_id, word_id=word_id,
            ).one()
            self.assertEqual(progress.correct_count, 4)
            self.assertTrue(progress.is_mastered)

        for _ in range(2):
            self.client.post("/english/answer", data={
                "word_id": word_id, "is_correct": 0, "mode": "quiz",
            })
        with self.TestSessionLocal() as db:
            progress = db.query(models.UserEnglishProgress).filter_by(
                user_id=self.user_a_id, word_id=word_id,
            ).one()
            self.assertEqual(progress.error_count, 2)
            self.assertFalse(progress.is_mastered)

        self.client.post("/english/answer", data={
            "word_id": word_id, "is_correct": 1, "mode": "mistakes",
        })
        with self.TestSessionLocal() as db:
            progress = db.query(models.UserEnglishProgress).filter_by(
                user_id=self.user_a_id, word_id=word_id,
            ).one()
            self.assertEqual(progress.error_count, 1)
            self.assertEqual(progress.correct_count, 3)

        self.client.post("/english/answer", data={
            "word_id": word_id, "is_correct": 0, "mode": "card_master",
        })
        with self.TestSessionLocal() as db:
            progress = db.query(models.UserEnglishProgress).filter_by(
                user_id=self.user_a_id, word_id=word_id,
            ).one()
            self.assertTrue(progress.is_mastered)
            self.assertGreaterEqual(progress.correct_count, 3)
            current_count = progress.correct_count

            actor = db.query(models.User).filter_by(id=self.user_a_id).one()
            actor.show_english = False
            db.commit()
        self.client.post("/english/answer", data={
            "word_id": word_id, "is_correct": 1, "mode": "quiz",
        })
        with self.TestSessionLocal() as db:
            progress = db.query(models.UserEnglishProgress).filter_by(
                user_id=self.user_a_id, word_id=word_id,
            ).one()
            self.assertEqual(progress.correct_count, current_count)

        self.client.cookies.clear()
        self.client.post("/english/answer", data={
            "word_id": word_id, "is_correct": 1, "mode": "quiz",
        })
        with self.TestSessionLocal() as db:
            progress = db.query(models.UserEnglishProgress).filter_by(
                user_id=self.user_a_id, word_id=word_id,
            ).one()
            self.assertEqual(progress.correct_count, current_count)

    def test_english_unlock_next_validates_level_block_permission_and_existing_level(self):
        with self.TestSessionLocal() as db:
            level = models.UserEnglishLevel(user_id=self.user_a_id, unlocked_level="A0", unlocked_block=1)
            db.add(level)
            db.commit()
            level_id = level.id

        valid = self.client.post(
            "/english/unlock_next",
            data={"next_level": "B2", "next_block": 4},
            follow_redirects=False,
        )
        self.assertEqual(valid.status_code, 303)
        with self.TestSessionLocal() as db:
            level = db.query(models.UserEnglishLevel).filter_by(id=level_id).one()
            self.assertEqual((level.unlocked_level, level.unlocked_block), ("B2", 4))

        for data in (
            {"next_level": "Z9", "next_block": 5},
            {"next_level": "C1", "next_block": 101},
            {"next_level": "A1", "next_block": 0},
        ):
            self.client.post("/english/unlock_next", data=data, follow_redirects=False)
        with self.TestSessionLocal() as db:
            level = db.query(models.UserEnglishLevel).filter_by(id=level_id).one()
            self.assertEqual((level.unlocked_level, level.unlocked_block), ("B2", 4))

        with self.TestSessionLocal() as db:
            actor = db.query(models.User).filter_by(id=self.user_a_id).one()
            actor.show_english = False
            db.commit()
        self.client.post(
            "/english/unlock_next", data={"next_level": "C2", "next_block": 2},
            follow_redirects=False,
        )
        self.client.cookies.clear()
        self.client.post(
            "/english/unlock_next", data={"next_level": "C2", "next_block": 2},
            follow_redirects=False,
        )
        with self.TestSessionLocal() as db:
            level = db.query(models.UserEnglishLevel).filter_by(id=level_id).one()
            self.assertEqual((level.unlocked_level, level.unlocked_block), ("B2", 4))

        self.client.cookies.set("user_id", make_session_cookie(self.user_b_id))
        self.client.post(
            "/english/unlock_next", data={"next_level": "A1", "next_block": 2},
            follow_redirects=False,
        )
        with self.TestSessionLocal() as db:
            self.assertIsNone(db.query(models.UserEnglishLevel).filter_by(user_id=self.user_b_id).first())

    def test_english_import_route_validates_text_and_file_limits(self):
        text_import = self.client.post("/english/import", data={
            "level": "A1", "block_num": 2, "words_text": "apple - яблоко",
        }, follow_redirects=False)
        self.assertEqual(text_import.status_code, 303)
        with self.TestSessionLocal() as db:
            self.assertIsNotNone(db.query(models.EnglishWord).filter_by(word="apple").first())

        file_import = self.client.post(
            "/english/import",
            data={"level": "A1", "block_num": 2},
            files={"words_file": ("words.txt", "pear - груша".encode("utf-8"), "text/plain")},
            follow_redirects=False,
        )
        self.assertEqual(file_import.status_code, 303)
        with self.TestSessionLocal() as db:
            self.assertIsNotNone(db.query(models.EnglishWord).filter_by(word="pear").first())

        before = None
        with self.TestSessionLocal() as db:
            before = db.query(models.EnglishWord).count()
        invalid_level = self.client.post("/english/import", data={
            "level": "Z9", "block_num": 1, "words_text": "bad - не импортировать",
        }, follow_redirects=False)
        invalid_block = self.client.post("/english/import", data={
            "level": "A1", "block_num": 0, "words_text": "bad - не импортировать",
        }, follow_redirects=False)
        oversized_text = self.client.post("/english/import", data={
            "level": "A1", "block_num": 1, "words_text": "x" * 100001,
        }, follow_redirects=False)
        self.assertEqual(invalid_level.status_code, 303)
        self.assertEqual(invalid_block.status_code, 303)
        self.assertEqual(oversized_text.status_code, 303)

        oversized_file = self.client.post(
            "/english/import",
            data={"level": "A1", "block_num": 1},
            files={"words_file": ("large.txt", b"x" * (1024 * 1024 + 1), "text/plain")},
            follow_redirects=False,
        )
        self.assertEqual(oversized_file.status_code, 303)

        combined_too_large = self.client.post(
            "/english/import",
            data={"level": "A1", "block_num": 1},
            files={"words_file": ("large.txt", b"x" * 100001, "text/plain")},
            follow_redirects=False,
        )
        self.assertEqual(combined_too_large.status_code, 303)

        invalid_utf8_file = self.client.post(
            "/english/import",
            data={"level": "A1", "block_num": 1},
            files={"words_file": ("invalid.txt", b"\xff", "text/plain")},
            follow_redirects=False,
        )
        self.assertEqual(invalid_utf8_file.status_code, 303)
        with self.TestSessionLocal() as db:
            self.assertEqual(db.query(models.EnglishWord).count(), before)

    def test_visible_personal_piggy_bank_cannot_be_managed_or_funded_by_another_member(self):
        with self.TestSessionLocal() as db:
            bank = models.PiggyBank(
                family_id=self.family_a_id, owner_id=self.user_b_id,
                name="User B private goal", current_amount=0,
                target_amount=500, is_shared=False,
                allowed_users=str(self.user_a_id),
            )
            income = models.Transaction(
                family_id=self.family_a_id, user_id=self.user_a_id,
                author_name="User A", type="income", category="Personal income",
                amount=100, is_personal=True, is_archived=False,
                period_label="current",
            )
            db.add_all([bank, income])
            db.commit()
            bank_id = bank.id

        # User A can see this explicitly shared-with-them personal bank, but
        # must not edit/delete it or route A's personal money into B's bank.
        edit = self.client.post(
            f"/piggy/edit/{bank_id}",
            data={"name": "Hijacked goal", "target_amount": "900", "months_to_goal": "2"},
            follow_redirects=False,
        )
        self.assertEqual(edit.status_code, 303)
        delete = self.client.post(f"/piggy/delete/{bank_id}", follow_redirects=False)
        self.assertEqual(delete.status_code, 303)
        distribute = self.client.post(
            "/piggy/distribute_custom",
            data={
                "b_mode": "personal",
                f"amt_{bank_id}": "75",
                "operation_key": "personal-bank-cross-owner-allocation",
            },
            follow_redirects=False,
        )
        self.assertEqual(distribute.status_code, 303)
        self.assertIn("bank_scope_mismatch", distribute.headers.get("location", ""))

        # Being allowed to view another member's private bank must not grant
        # permission to change its balance.
        adjust = self.client.post(
            f"/piggy/adjust/{bank_id}",
            data={"action": "add", "amount": "50", "b_mode": "personal",
                  "operation_key": "personal-bank-cross-owner-adjust"},
            follow_redirects=False,
        )
        self.assertEqual(adjust.status_code, 303)

        page = self.client.get("/?tab=budget&b_mode=personal")
        self.assertIn("User B private goal", page.text)
        self.assertIn("Только просмотр", page.text)
        self.assertNotIn(f"/piggy/adjust/{bank_id}", page.text)
        self.assertNotIn(f"openEditPiggy({bank_id})", page.text)
        self.assertNotIn(f"/piggy/delete/{bank_id}", page.text)

        with self.TestSessionLocal() as db:
            saved = db.query(models.PiggyBank).filter_by(id=bank_id).one()
            self.assertEqual(saved.owner_id, self.user_b_id)
            self.assertEqual(saved.name, "User B private goal")
            self.assertEqual(saved.target_amount, 500)
            self.assertEqual(saved.current_amount, 0)
            self.assertEqual(
                db.query(models.PiggyBankOperation).filter_by(bank_id=bank_id).count(),
                0,
            )
            saved_income = db.query(models.Transaction).filter_by(
                family_id=self.family_a_id, user_id=self.user_a_id, is_personal=True,
            ).one()
            self.assertEqual(saved_income.amount, 100)
            self.assertEqual(
                db.query(models.Transaction).filter_by(
                    family_id=self.family_a_id, category="Накопления",
                ).count(),
                0,
            )

    def test_budget_analytics_uses_only_visible_family_savings_and_transactions(self):
        with self.TestSessionLocal() as db:
            shared = models.PiggyBank(
                family_id=self.family_a_id, owner_id=self.user_a_id,
                name="Family goal", current_amount=120, target_amount=300,
                is_shared=True,
            )
            hidden_personal = models.PiggyBank(
                family_id=self.family_a_id, owner_id=self.user_b_id,
                name="Private goal B", current_amount=98765, target_amount=100000,
                is_shared=False,
            )
            foreign = models.PiggyBank(
                family_id=self.family_b_id, owner_id=self.user_foreign_id,
                name="Foreign goal", current_amount=54321, target_amount=60000,
                is_shared=True,
            )
            db.add_all([shared, hidden_personal, foreign])
            db.flush()
            db.add_all([
                models.PiggyBankOperation(
                    family_id=self.family_a_id, bank_id=shared.id,
                    bank_name=shared.name, operation_type="deposit",
                    amount=50, balance_after=120, author_name="User A",
                    created_at=main_module.realtime.now_msk(),
                ),
                models.PiggyBankOperation(
                    family_id=self.family_a_id, bank_id=hidden_personal.id,
                    bank_name=hidden_personal.name, operation_type="deposit",
                    amount=98765, balance_after=98765, author_name="User B",
                    created_at=main_module.realtime.now_msk(),
                ),
                models.PiggyBankOperation(
                    family_id=self.family_b_id, bank_id=foreign.id,
                    bank_name=foreign.name, operation_type="deposit",
                    amount=54321, balance_after=54321, author_name="Foreign",
                    created_at=main_module.realtime.now_msk(),
                ),
                models.Transaction(
                    family_id=self.family_a_id, user_id=self.user_a_id,
                    type="income", category="Salary", amount=1000,
                    is_personal=False, is_archived=False,
                    period_label="",
                ),
            ])
            db.commit()

        response = self.client.get("/?tab=budget")
        self.assertEqual(response.status_code, 200)
        self.assertIn("Финансовая аналитика", response.text)
        self.assertIn("Всего в доступных копилках", response.text)
        self.assertIn("Family goal", response.text)
        self.assertNotIn("Private goal B", response.text)
        self.assertNotIn("Foreign goal", response.text)
        self.assertNotIn("98765", response.text)
        self.assertNotIn("54321", response.text)


    def test_budget_template_mutations_share_period_close_lock(self):
        with self.TestSessionLocal() as db:
            piggy_edit = models.PiggyBank(
                family_id=self.family_a_id, owner_id=self.user_a_id,
                name="Edit goal", current_amount=0, is_shared=True,
            )
            piggy_delete = models.PiggyBank(
                family_id=self.family_a_id, owner_id=self.user_a_id,
                name="Delete goal", current_amount=0, is_shared=True,
            )
            piggy_toggle = models.PiggyBank(
                family_id=self.family_a_id, owner_id=self.user_a_id,
                name="Toggle goal", current_amount=0, is_shared=True,
            )
            mandatory_edit = models.MandatoryPayment(
                family_id=self.family_a_id, owner_id=self.user_a_id,
                title="Edit bill", default_amount=10, is_shared=True,
            )
            mandatory_delete = models.MandatoryPayment(
                family_id=self.family_a_id, owner_id=self.user_a_id,
                title="Delete bill", default_amount=10, is_shared=True,
            )
            db.add_all([piggy_edit, piggy_delete, piggy_toggle, mandatory_edit, mandatory_delete])
            db.commit()
            piggy_edit_id = piggy_edit.id
            piggy_delete_id = piggy_delete.id
            piggy_toggle_id = piggy_toggle.id
            mandatory_edit_id = mandatory_edit.id
            mandatory_delete_id = mandatory_delete.id

        with patch.object(main_module, "_lock_family_budget", wraps=main_module._lock_family_budget) as lock_spy:
            self.client.post("/piggy/add", data={"name": "New goal", "target_amount": "100"})
            self.client.post(f"/piggy/edit/{piggy_edit_id}", data={"name": "Edited goal", "target_amount": "100", "months_to_goal": "3"})
            self.client.post(f"/piggy/delete/{piggy_delete_id}")
            self.client.post(f"/piggy/toggle_share/{piggy_toggle_id}")
            self.client.post("/mandatory/add", data={"title": "New bill", "amount": "10", "is_shared": "on"})
            self.client.post(f"/mandatory/edit/{mandatory_edit_id}", data={"title": "Edited bill", "default_amount": "12", "b_mode": "shared"})
            self.client.post(f"/mandatory/delete/{mandatory_delete_id}", data={"b_mode": "shared"})

        self.assertEqual(lock_spy.call_count, 7)

    def test_reopening_period_refuses_to_erase_new_budget_templates(self):
        with self.TestSessionLocal() as db:
            family = db.query(models.Family).filter_by(id=self.family_a_id).one()
            family.current_period = "10.12.2026 – 09.01.2027"
            db.commit()

        closed = self.client.post(
            "/budget/close_month_distribute",
            data={"target_food": "keep_next"},
            follow_redirects=False,
        )
        self.assertEqual(closed.status_code, 303)

        with self.TestSessionLocal() as db:
            new_bank = models.PiggyBank(
                family_id=self.family_a_id, owner_id=self.user_a_id,
                name="New savings after close", current_amount=0, is_shared=True,
            )
            new_payment = models.MandatoryPayment(
                family_id=self.family_a_id, owner_id=self.user_a_id,
                title="New bill after close", default_amount=25, is_shared=True,
            )
            db.add_all([new_bank, new_payment])
            db.commit()
            new_bank_id, new_payment_id = new_bank.id, new_payment.id

        reopened = self.client.post("/budget/reopen_period", follow_redirects=False)
        self.assertIn("err=", reopened.headers.get("location", ""))
        with self.TestSessionLocal() as db:
            self.assertIsNotNone(db.query(models.PiggyBank).filter_by(id=new_bank_id).one_or_none())
            self.assertIsNotNone(db.query(models.MandatoryPayment).filter_by(id=new_payment_id).one_or_none())
            self.assertTrue(db.query(models.PeriodCloseSnapshot).filter_by(
                family_id=self.family_a_id, is_active=True
            ).one().is_active)

    def test_reopening_period_refuses_after_empty_shared_bank_was_deleted(self):
        with self.TestSessionLocal() as db:
            family = db.query(models.Family).filter_by(id=self.family_a_id).one()
            family.current_period = "10.12.2026 – 09.01.2027"
            bank = models.PiggyBank(
                family_id=self.family_a_id, owner_id=self.user_a_id,
                name="Empty savings", current_amount=0, is_shared=True,
            )
            db.add(bank)
            db.commit()
            bank_id = bank.id

        closed = self.client.post(
            "/budget/close_month_distribute",
            data={"target_food": "keep_next"},
            follow_redirects=False,
        )
        self.assertEqual(closed.status_code, 303)

        deleted = self.client.post(f"/piggy/delete/{bank_id}", follow_redirects=False)
        self.assertEqual(deleted.status_code, 303)
        with self.TestSessionLocal() as db:
            self.assertIsNone(db.query(models.PiggyBank).filter_by(id=bank_id).one_or_none())

        reopened = self.client.post("/budget/reopen_period", follow_redirects=False)
        self.assertIn("err=", reopened.headers.get("location", ""))
        with self.TestSessionLocal() as db:
            family = db.query(models.Family).filter_by(id=self.family_a_id).one()
            self.assertEqual(family.current_period, "10.01.2027 – 09.02.2027")
            self.assertTrue(db.query(models.PeriodCloseSnapshot).filter_by(
                family_id=self.family_a_id, is_active=True
            ).one().is_active)


    def test_reopening_period_preserves_nonfinancial_template_edits(self):
        with self.TestSessionLocal() as db:
            family = db.query(models.Family).filter_by(id=self.family_a_id).one()
            family.current_period = "10.12.2026 – 09.01.2027"
            bank = models.PiggyBank(
                family_id=self.family_a_id, owner_id=self.user_a_id,
                name="Old savings name", sub_tag="Old tag",
                target_amount=500, months_to_goal=3,
                current_amount=0, is_shared=True,
            )
            payment = models.MandatoryPayment(
                family_id=self.family_a_id, owner_id=self.user_a_id,
                title="Old payment title", default_amount=700,
                is_shared=True,
            )
            db.add_all([bank, payment])
            db.commit()
            bank_id, payment_id = bank.id, payment.id

        closed = self.client.post(
            "/budget/close_month_distribute",
            data={"target_food": "keep_next"},
            follow_redirects=False,
        )
        self.assertEqual(closed.status_code, 303)

        bank_edit = self.client.post(f"/piggy/edit/{bank_id}", data={
            "name": "Renamed savings",
            "sub_tag": "Updated tag",
            "target_amount": "900",
            "months_to_goal": "6",
        }, follow_redirects=False)
        self.assertEqual(bank_edit.status_code, 303)
        payment_edit = self.client.post(f"/mandatory/edit/{payment_id}", data={
            "title": "Updated payment title",
            "default_amount": "700",
            "b_mode": "shared",
        }, follow_redirects=False)
        self.assertEqual(payment_edit.status_code, 303)

        reopened = self.client.post("/budget/reopen_period", follow_redirects=False)
        self.assertIn("period_reopened=1", reopened.headers.get("location", ""))

        with self.TestSessionLocal() as db:
            bank = db.query(models.PiggyBank).filter_by(id=bank_id).one()
            payment = db.query(models.MandatoryPayment).filter_by(id=payment_id).one()
            self.assertEqual(bank.name, "Renamed savings")
            self.assertEqual(bank.sub_tag, "Updated tag")
            self.assertEqual(bank.target_amount, 900)
            self.assertEqual(bank.months_to_goal, 6)
            self.assertEqual(payment.title, "Updated payment title")
            self.assertEqual(payment.default_amount, 700)


    def test_reopening_period_refuses_after_mandatory_amount_changed(self):
        with self.TestSessionLocal() as db:
            family = db.query(models.Family).filter_by(id=self.family_a_id).one()
            family.current_period = "10.12.2026 – 09.01.2027"
            payment = models.MandatoryPayment(
                family_id=self.family_a_id, owner_id=self.user_a_id,
                title="Internet", default_amount=700, is_shared=True,
            )
            db.add(payment)
            db.commit()
            payment_id = payment.id

        closed = self.client.post(
            "/budget/close_month_distribute",
            data={"target_food": "keep_next"},
            follow_redirects=False,
        )
        self.assertEqual(closed.status_code, 303)

        edited = self.client.post(f"/mandatory/edit/{payment_id}", data={
            "title": "Internet",
            "default_amount": "850",
            "b_mode": "shared",
        }, follow_redirects=False)
        self.assertEqual(edited.status_code, 303)

        reopened = self.client.post("/budget/reopen_period", follow_redirects=False)
        self.assertIn("err=", reopened.headers.get("location", ""))
        with self.TestSessionLocal() as db:
            family = db.query(models.Family).filter_by(id=self.family_a_id).one()
            payment = db.query(models.MandatoryPayment).filter_by(id=payment_id).one()
            self.assertEqual(family.current_period, "10.01.2027 – 09.02.2027")
            self.assertEqual(payment.default_amount, 850)
            self.assertTrue(db.query(models.PeriodCloseSnapshot).filter_by(
                family_id=self.family_a_id, is_active=True
            ).one().is_active)


    def test_reopening_period_refuses_after_shared_mandatory_payment_was_deleted(self):
        with self.TestSessionLocal() as db:
            family = db.query(models.Family).filter_by(id=self.family_a_id).one()
            family.current_period = "10.12.2026 – 09.01.2027"
            payment = models.MandatoryPayment(
                family_id=self.family_a_id, owner_id=self.user_a_id,
                title="Internet", default_amount=700, is_shared=True,
            )
            db.add(payment)
            db.commit()
            payment_id = payment.id

        closed = self.client.post(
            "/budget/close_month_distribute",
            data={"target_food": "keep_next"},
            follow_redirects=False,
        )
        self.assertEqual(closed.status_code, 303)

        deleted = self.client.post(
            f"/mandatory/delete/{payment_id}",
            data={"b_mode": "shared"},
            follow_redirects=False,
        )
        self.assertEqual(deleted.status_code, 303)
        with self.TestSessionLocal() as db:
            self.assertIsNone(db.query(models.MandatoryPayment).filter_by(
                id=payment_id
            ).one_or_none())

        reopened = self.client.post("/budget/reopen_period", follow_redirects=False)
        self.assertIn("err=", reopened.headers.get("location", ""))
        with self.TestSessionLocal() as db:
            family = db.query(models.Family).filter_by(id=self.family_a_id).one()
            self.assertEqual(family.current_period, "10.01.2027 – 09.02.2027")
            self.assertTrue(db.query(models.PeriodCloseSnapshot).filter_by(
                family_id=self.family_a_id, is_active=True
            ).one().is_active)


    def test_reopening_period_refuses_after_shared_bank_becomes_personal(self):
        with self.TestSessionLocal() as db:
            family = db.query(models.Family).filter_by(id=self.family_a_id).one()
            family.current_period = "10.12.2026 – 09.01.2027"
            bank = models.PiggyBank(
                family_id=self.family_a_id, owner_id=self.user_a_id,
                name="Empty shared goal", current_amount=0, is_shared=True,
            )
            db.add(bank)
            db.commit()
            bank_id = bank.id

        closed = self.client.post(
            "/budget/close_month_distribute",
            data={"target_food": "keep_next"},
            follow_redirects=False,
        )
        self.assertEqual(closed.status_code, 303)

        changed = self.client.post(f"/piggy/toggle_share/{bank_id}", follow_redirects=False)
        self.assertEqual(changed.status_code, 303)
        with self.TestSessionLocal() as db:
            bank = db.query(models.PiggyBank).filter_by(id=bank_id).one()
            self.assertFalse(bank.is_shared)

        reopened = self.client.post("/budget/reopen_period", follow_redirects=False)
        self.assertIn("err=", reopened.headers.get("location", ""))
        with self.TestSessionLocal() as db:
            family = db.query(models.Family).filter_by(id=self.family_a_id).one()
            bank = db.query(models.PiggyBank).filter_by(id=bank_id).one()
            self.assertEqual(family.current_period, "10.01.2027 – 09.02.2027")
            self.assertFalse(bank.is_shared)
            self.assertTrue(db.query(models.PeriodCloseSnapshot).filter_by(
                family_id=self.family_a_id, is_active=True
            ).one().is_active)


    def test_reopening_period_preserves_new_personal_records_created_after_close(self):
        with self.TestSessionLocal() as db:
            family = db.query(models.Family).filter_by(id=self.family_a_id).one()
            family.current_period = "10.12.2026 – 09.01.2027"
            db.commit()

        closed = self.client.post(
            "/budget/close_month_distribute",
            data={"target_food": "keep_next", "target_household": "keep_next", "target_auto": "keep_next"},
            follow_redirects=False,
        )
        self.assertEqual(closed.status_code, 303)

        with self.TestSessionLocal() as db:
            personal_bank = models.PiggyBank(
                family_id=self.family_a_id, owner_id=self.user_a_id,
                name="New personal savings", current_amount=275, is_shared=False,
            )
            personal_payment = models.MandatoryPayment(
                family_id=self.family_a_id, owner_id=self.user_a_id,
                title="New personal subscription", default_amount=35,
                is_shared=False, is_paid_this_month=True,
            )
            personal_tx = models.Transaction(
                family_id=self.family_a_id, user_id=self.user_a_id,
                type="expense", category="Personal purchase", amount=45,
                is_personal=True, period_label="10.01.2027 – 09.02.2027",
                is_archived=False,
            )
            db.add_all([personal_bank, personal_payment, personal_tx])
            db.commit()
            bank_id, payment_id, tx_id = personal_bank.id, personal_payment.id, personal_tx.id

        reopened = self.client.post("/budget/reopen_period", follow_redirects=False)
        self.assertEqual(reopened.status_code, 303)
        self.assertIn("period_reopened=1", reopened.headers.get("location", ""))

        with self.TestSessionLocal() as db:
            family = db.query(models.Family).filter_by(id=self.family_a_id).one()
            personal_bank = db.query(models.PiggyBank).filter_by(id=bank_id).one()
            personal_payment = db.query(models.MandatoryPayment).filter_by(id=payment_id).one()
            personal_tx = db.query(models.Transaction).filter_by(id=tx_id).one()
            self.assertEqual(family.current_period, "10.12.2026 – 09.01.2027")
            self.assertEqual(personal_bank.current_amount, 275)
            self.assertFalse(personal_bank.is_shared)
            self.assertTrue(personal_payment.is_paid_this_month)
            self.assertTrue(personal_tx.is_personal)
            self.assertEqual(personal_tx.amount, 45)
            self.assertEqual(personal_tx.period_label, "10.01.2027 – 09.02.2027")
            self.assertFalse(personal_tx.is_archived)

    def test_reopening_period_refuses_after_archived_shared_transaction_was_deleted(self):
        with self.TestSessionLocal() as db:
            family = db.query(models.Family).filter_by(id=self.family_a_id).one()
            family.current_period = "10.12.2026 – 09.01.2027"
            transaction = models.Transaction(
                family_id=self.family_a_id, user_id=self.user_a_id,
                type="expense", category="Family purchase", amount=125,
                is_personal=False, period_label=family.current_period, is_archived=False,
            )
            db.add(transaction)
            db.commit()
            transaction_id = transaction.id

        closed = self.client.post(
            "/budget/close_month_distribute",
            data={"target_food": "keep_next", "target_household": "keep_next", "target_auto": "keep_next"},
            follow_redirects=False,
        )
        self.assertEqual(closed.status_code, 303)
        with self.TestSessionLocal() as db:
            transaction = db.query(models.Transaction).filter_by(id=transaction_id).one()
            self.assertTrue(transaction.is_archived)

        deleted = self.client.post(
            f"/transaction/delete/{transaction_id}",
            data={"b_mode": "shared"},
            follow_redirects=False,
        )
        self.assertEqual(deleted.status_code, 303)
        with self.TestSessionLocal() as db:
            self.assertIsNone(db.query(models.Transaction).filter_by(id=transaction_id).first())

        reopened = self.client.post("/budget/reopen_period", follow_redirects=False)
        self.assertEqual(reopened.status_code, 303)
        self.assertIn("err=", reopened.headers.get("location", ""))
        with self.TestSessionLocal() as db:
            family = db.query(models.Family).filter_by(id=self.family_a_id).one()
            self.assertEqual(family.current_period, "10.01.2027 – 09.02.2027")
            self.assertTrue(db.query(models.PeriodCloseSnapshot).filter_by(
                family_id=self.family_a_id, is_active=True
            ).one().is_active)


    def test_reopening_period_refuses_after_private_bank_becomes_shared(self):
        with self.TestSessionLocal() as db:
            family = db.query(models.Family).filter_by(id=self.family_a_id).one()
            family.current_period = "10.12.2026 – 09.01.2027"
            bank = models.PiggyBank(
                family_id=self.family_a_id, owner_id=self.user_a_id,
                name="Private empty goal", current_amount=0, is_shared=False,
            )
            db.add(bank)
            db.commit()
            bank_id = bank.id

        closed = self.client.post(
            "/budget/close_month_distribute",
            data={"target_food": "keep_next", "target_household": "keep_next", "target_auto": "keep_next"},
            follow_redirects=False,
        )
        self.assertEqual(closed.status_code, 303)

        changed = self.client.post(f"/piggy/toggle_share/{bank_id}", follow_redirects=False)
        self.assertEqual(changed.status_code, 303)
        with self.TestSessionLocal() as db:
            bank = db.query(models.PiggyBank).filter_by(id=bank_id).one()
            self.assertTrue(bank.is_shared)

        reopened = self.client.post("/budget/reopen_period", follow_redirects=False)
        self.assertEqual(reopened.status_code, 303)
        self.assertIn("err=", reopened.headers.get("location", ""))
        with self.TestSessionLocal() as db:
            family = db.query(models.Family).filter_by(id=self.family_a_id).one()
            bank = db.query(models.PiggyBank).filter_by(id=bank_id).one()
            self.assertEqual(family.current_period, "10.01.2027 – 09.02.2027")
            self.assertTrue(bank.is_shared)
            self.assertTrue(db.query(models.PeriodCloseSnapshot).filter_by(
                family_id=self.family_a_id, is_active=True
            ).one().is_active)


    def test_reopening_period_refuses_after_archived_shared_transaction_was_edited(self):
        with self.TestSessionLocal() as db:
            family = db.query(models.Family).filter_by(id=self.family_a_id).one()
            family.current_period = "10.12.2026 – 09.01.2027"
            transaction = models.Transaction(
                family_id=self.family_a_id, user_id=self.user_a_id,
                type="expense", category="Original expense", amount=120,
                comment="Before close", is_personal=False,
                period_label="10.12.2026 – 09.01.2027", is_archived=False,
            )
            db.add(transaction)
            db.commit()
            tx_id = transaction.id

        closed = self.client.post(
            "/budget/close_month_distribute",
            data={"target_food": "keep_next", "target_household": "keep_next", "target_auto": "keep_next"},
            follow_redirects=False,
        )
        self.assertEqual(closed.status_code, 303)
        with self.TestSessionLocal() as db:
            transaction = db.query(models.Transaction).filter_by(id=tx_id).one()
            self.assertTrue(transaction.is_archived)

        edited = self.client.post(
            f"/transaction/edit/{tx_id}",
            data={"category": "Corrected expense", "amount": "175", "comment": "Corrected after close"},
            follow_redirects=False,
        )
        self.assertEqual(edited.status_code, 303)

        reopened = self.client.post("/budget/reopen_period", follow_redirects=False)
        self.assertEqual(reopened.status_code, 303)
        self.assertIn("err=", reopened.headers.get("location", ""))
        with self.TestSessionLocal() as db:
            family = db.query(models.Family).filter_by(id=self.family_a_id).one()
            transaction = db.query(models.Transaction).filter_by(id=tx_id).one()
            self.assertEqual(family.current_period, "10.01.2027 – 09.02.2027")
            self.assertEqual(transaction.category, "Corrected expense")
            self.assertEqual(transaction.amount, 175)
            self.assertEqual(transaction.comment, "Corrected after close")
            self.assertTrue(transaction.is_archived)
            self.assertTrue(db.query(models.PeriodCloseSnapshot).filter_by(
                family_id=self.family_a_id, is_active=True
            ).one().is_active)

    def test_offline_budget_snapshot_is_private_and_scoped(self):
        with self.TestSessionLocal() as db:
            family = db.query(models.Family).filter_by(id=self.family_a_id).one()
            family.current_period = "10.12.2026 – 09.01.2027"
            db.add_all([
                models.Category(family_id=self.family_a_id, t_type="income", name="Зарплата"),
                models.Category(family_id=self.family_a_id, t_type="expense", name="Продукты"),
            ])
            db.add_all([
                models.Transaction(
                    family_id=self.family_a_id, user_id=self.user_b_id, author_name="User B",
                    type="income", category="Зарплата", amount=50000, is_personal=False,
                    period_label=family.current_period,
                ),
                models.Transaction(
                    family_id=self.family_a_id, user_id=self.user_b_id, author_name="User B",
                    type="expense", category="Продукты", amount=1000, is_personal=True,
                    period_label=family.current_period,
                ),
                models.Transaction(
                    family_id=self.family_a_id, user_id=self.user_a_id, author_name="User A",
                    type="expense", category="Личные покупки", amount=300, is_personal=True,
                    period_label=family.current_period,
                ),
                models.Transaction(
                    family_id=self.family_b_id, user_id=self.user_foreign_id, author_name="Foreign",
                    type="income", category="Зарплата", amount=999999, is_personal=False,
                    period_label=family.current_period,
                ),
            ])
            db.commit()
        response = self.client.get("/api/offline/budget")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.headers.get("cache-control"), "no-store, private")
        payload = response.json()
        self.assertEqual(payload["totals"], {"income": 50000.0, "expense": 0, "balance": 50000.0})
        self.assertEqual(len(payload["transactions"]), 1)
        self.assertEqual(payload["transactions"][0]["category"], "Зарплата")
        self.assertEqual(payload["budget_mode"], "shared")
        personal_response = self.client.get("/api/offline/budget?b_mode=personal")
        self.assertEqual(personal_response.status_code, 200)
        personal_payload = personal_response.json()
        self.assertEqual(personal_payload["budget_mode"], "personal")
        self.assertEqual(len(personal_payload["transactions"]), 1)
        self.assertEqual(personal_payload["transactions"][0]["category"], "Личные покупки")
        self.assertEqual(personal_payload["totals"], {"income": 0, "expense": 300.0, "balance": -300.0})

    def test_offline_budget_transaction_is_idempotent_and_supports_zero_income_households(self):
        import uuid
        with self.TestSessionLocal() as db:
            family = db.query(models.Family).filter_by(id=self.family_a_id).one()
            family.current_period = "Current"
            db.add(models.Category(family_id=self.family_a_id, t_type="income", name="Премия"))
            db.commit()
        operation_key = str(uuid.uuid4())
        payload = {
            "expected_user_id": self.user_a_id, "expected_family_id": self.family_a_id,
            "expected_period_label": "Current",
            "operation_key": operation_key, "type": "income", "category": "Премия",
            "amount": 12500.50, "comment": "Разовая выплата", "is_personal": False,
        }
        first = self.client.post("/api/offline/budget/transaction", json=payload)
        second = self.client.post("/api/offline/budget/transaction", json=payload)
        self.assertEqual(first.status_code, 200)
        self.assertEqual(first.json()["status"], "applied")
        self.assertEqual(second.status_code, 200)
        self.assertEqual(second.json()["status"], "already_applied")
        with self.TestSessionLocal() as db:
            self.assertEqual(db.query(models.Transaction).filter_by(
                family_id=self.family_a_id, category="Премия",
            ).count(), 1)
            self.assertEqual(db.query(models.BudgetOperation).filter_by(
                family_id=self.family_a_id, operation_key=operation_key,
            ).count(), 1)

    def test_offline_budget_transaction_rechecks_period_after_shared_ledger_lock(self):
        import uuid
        with self.TestSessionLocal() as db:
            family = db.query(models.Family).filter_by(id=self.family_a_id).one()
            family.current_period = "Current"
            db.add(models.Category(family_id=self.family_a_id, t_type="expense", name="Покупки"))
            db.commit()

        operation_key = str(uuid.uuid4())
        payload = {
            "expected_user_id": self.user_a_id, "expected_family_id": self.family_a_id,
            "expected_period_label": "Current",
            "operation_key": operation_key, "type": "expense", "category": "Покупки",
            "amount": 250, "comment": "Офлайн-покупка", "is_personal": False,
        }

        def close_period_while_request_waits_for_lock(db, family_id):
            family = db.query(models.Family).filter_by(id=family_id).one()
            family.current_period = "Next"
            db.flush()
            return True

        with patch.object(
            main_module, "_lock_family_budget",
            side_effect=close_period_while_request_waits_for_lock,
        ):
            response = self.client.post("/api/offline/budget/transaction", json=payload)

        self.assertEqual(response.status_code, 409)
        self.assertEqual(response.json()["error"], "budget_period_changed")
        self.assertEqual(response.json()["current_period_label"], "Next")
        with self.TestSessionLocal() as db:
            self.assertEqual(db.query(models.Transaction).filter_by(
                family_id=self.family_a_id, category="Покупки",
            ).count(), 0)
            self.assertEqual(db.query(models.BudgetOperation).filter_by(
                family_id=self.family_a_id, operation_key=operation_key,
            ).count(), 0)

    def test_offline_budget_requires_permission_and_valid_category(self):
        import uuid
        with self.TestSessionLocal() as db:
            user = db.query(models.User).filter_by(id=self.user_a_id).one()
            user.show_budget = False
            db.commit()
        denied = self.client.get("/api/offline/budget")
        self.assertEqual(denied.status_code, 403)
        denied_write = self.client.post("/api/offline/budget/transaction", json={
            "expected_user_id": self.user_a_id, "expected_family_id": self.family_a_id,
            "operation_key": str(uuid.uuid4()), "type": "expense", "category": "Nope",
            "amount": 10, "is_personal": False,
        })
        self.assertEqual(denied_write.status_code, 403)


    def test_offline_budget_rejects_amounts_below_one_kopeck(self):
        import uuid
        with self.TestSessionLocal() as db:
            db.add(models.Category(family_id=self.family_a_id, t_type="expense", name="Покупки"))
            db.commit()
        for amount in (0, 0.001, -1, True):
            with self.subTest(amount=amount):
                response = self.client.post("/api/offline/budget/transaction", json={
                    "expected_user_id": self.user_a_id, "expected_family_id": self.family_a_id,
                    "operation_key": str(uuid.uuid4()), "type": "expense",
                    "category": "Покупки", "amount": amount, "is_personal": False,
                })
                self.assertEqual(response.status_code, 400)
        with self.TestSessionLocal() as db:
            self.assertEqual(db.query(models.Transaction).filter_by(
                family_id=self.family_a_id, category="Покупки",
            ).count(), 0)
            self.assertEqual(db.query(models.BudgetOperation).filter_by(
                family_id=self.family_a_id, operation_type="offline_transaction_add",
            ).count(), 0)

    def test_offline_personal_income_does_not_invalidate_shared_income_confirmation(self):
        import uuid
        with self.TestSessionLocal() as db:
            user = db.query(models.User).filter_by(id=self.user_a_id).one()
            family = db.query(models.Family).filter_by(id=self.family_a_id).one()
            period_label = family.current_period or "10.12.2026 – 09.01.2027"
            family.current_period = period_label
            db.add(models.Category(family_id=self.family_a_id, t_type="income", name="Личный доход"))
            db.add(models.BudgetIncomeConfirmation(
                family_id=self.family_a_id, user_id=user.id,
                period_label=period_label, status="complete",
            ))
            db.commit()
        response = self.client.post("/api/offline/budget/transaction", json={
            "expected_user_id": self.user_a_id, "expected_family_id": self.family_a_id,
            "expected_period_label": period_label,
            "operation_key": str(uuid.uuid4()), "type": "income",
            "category": "Личный доход", "amount": 100.25,
            "comment": "Личное поступление", "is_personal": True,
        })
        self.assertEqual(response.status_code, 200)
        with self.TestSessionLocal() as db:
            confirmation = db.query(models.BudgetIncomeConfirmation).filter_by(
                family_id=self.family_a_id, user_id=self.user_a_id,
                period_label=period_label,
            ).one()
            transaction = db.query(models.Transaction).filter_by(
                family_id=self.family_a_id, category="Личный доход",
            ).one()
            self.assertEqual(confirmation.status, "complete")
            self.assertTrue(transaction.is_personal)
            self.assertFalse(transaction.is_salary_contribution)
            self.assertEqual(transaction.amount, 100.25)


    def test_offline_task_receipt_cannot_be_replayed_by_another_family_member(self):
        import uuid
        with self.TestSessionLocal() as db:
            item = models.TaskItem(
                family_id=self.family_a_id, owner_id=self.user_a_id,
                title="Shared offline task", is_shared=True, is_done=False,
            )
            db.add(item)
            db.commit()
            item_id = item.id
        action_id = str(uuid.uuid4())
        payload = {"action_id": action_id, "task_item_id": item_id, "is_done": True, "expected_user_id": self.user_a_id, "expected_family_id": self.family_a_id}
        applied = self.client.post("/api/offline/task-state", json=payload)
        self.assertEqual(applied.status_code, 200)
        self.client.cookies.set("user_id", make_session_cookie(self.user_b_id))
        replay = self.client.post("/api/offline/task-state", json=payload)
        self.assertEqual(replay.status_code, 409)
        self.assertEqual(replay.json()["error"], "identity_mismatch")
        with self.TestSessionLocal() as db:
            self.assertEqual(db.query(models.OfflineTaskOperation).filter_by(action_id=action_id).count(), 1)
            self.assertTrue(db.query(models.TaskItem).filter_by(id=item_id).one().is_done)

    def test_offline_budget_receipt_cannot_be_replayed_by_another_family_member(self):
        import uuid
        with self.TestSessionLocal() as db:
            family = db.query(models.Family).filter_by(id=self.family_a_id).one()
            family.current_period = "Current"
            db.add(models.Category(family_id=self.family_a_id, t_type="income", name="Премия"))
            db.commit()
        operation_key = str(uuid.uuid4())
        payload = {
            "expected_user_id": self.user_a_id, "expected_family_id": self.family_a_id,
            "expected_period_label": "Current",
            "operation_key": operation_key, "type": "income", "category": "Премия",
            "amount": 500, "comment": "Одна выплата", "is_personal": False,
        }
        applied = self.client.post("/api/offline/budget/transaction", json=payload)
        self.assertEqual(applied.status_code, 200)
        self.client.cookies.set("user_id", make_session_cookie(self.user_b_id))
        replay = self.client.post("/api/offline/budget/transaction", json=payload)
        self.assertEqual(replay.status_code, 409)
        self.assertEqual(replay.json()["error"], "identity_mismatch")
        with self.TestSessionLocal() as db:
            self.assertEqual(db.query(models.BudgetOperation).filter_by(
                family_id=self.family_a_id, operation_key=operation_key,
            ).count(), 1)
            self.assertEqual(db.query(models.Transaction).filter_by(
                family_id=self.family_a_id, category="Премия",
            ).count(), 1)

    def test_offline_writes_reject_a_stale_account_identity_before_creating_records(self):
        import uuid
        with self.TestSessionLocal() as db:
            task = models.TaskItem(
                family_id=self.family_a_id, owner_id=self.user_a_id,
                title="Stale identity task", is_shared=True, is_done=False,
            )
            db.add(task)
            db.add(models.Category(family_id=self.family_a_id, t_type="income", name="Разовая премия"))
            db.commit()
            task_id = task.id
        self.client.cookies.set("user_id", make_session_cookie(self.user_b_id))
        task_response = self.client.post("/api/offline/task-state", json={
            "action_id": str(uuid.uuid4()), "task_item_id": task_id, "is_done": True,
            "expected_user_id": self.user_a_id, "expected_family_id": self.family_a_id,
        })
        budget_response = self.client.post("/api/offline/budget/transaction", json={
            "operation_key": str(uuid.uuid4()), "type": "income", "category": "Разовая премия",
            "amount": 750, "is_personal": False,
            "expected_user_id": self.user_a_id, "expected_family_id": self.family_a_id,
        })
        self.assertEqual(task_response.status_code, 409)
        self.assertEqual(task_response.json()["error"], "identity_mismatch")
        self.assertEqual(budget_response.status_code, 409)
        self.assertEqual(budget_response.json()["error"], "identity_mismatch")
        with self.TestSessionLocal() as db:
            self.assertFalse(db.query(models.TaskItem).filter_by(id=task_id).one().is_done)
            self.assertEqual(db.query(models.Transaction).filter_by(
                family_id=self.family_a_id, category="Разовая премия",
            ).count(), 0)
            self.assertEqual(db.query(models.OfflineTaskOperation).filter_by(
                task_item_id=task_id,
            ).count(), 0)

    def test_push_subscription_moves_between_families_on_account_switch(self):
        endpoint = "https://fcm.googleapis.com/subscription/family-switch"
        with self.TestSessionLocal() as db:
            db.add(models.PushSubscription(
                user_id=self.user_a_id, endpoint=endpoint,
                p256dh="old_public_key_123456", auth="old_auth_key_123456",
            ))
            db.commit()
        self.client.cookies.set("user_id", make_session_cookie(self.user_foreign_id))
        response = self.client.post("/api/push/subscribe", json={
            "endpoint": endpoint,
            "keys": {"p256dh": "new_public_key_123456", "auth": "new_auth_key_123456"},
        })
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json().get("status"), "ok")
        with self.TestSessionLocal() as db:
            subscription = db.query(models.PushSubscription).filter_by(endpoint=endpoint).one()
            self.assertEqual(subscription.user_id, self.user_foreign_id)
            self.assertEqual(
                db.query(models.PushSubscription).join(models.User).filter(
                    models.User.family_id == self.family_a_id,
                    models.PushSubscription.endpoint == endpoint,
                ).count(), 0,
            )



    def test_push_unsubscribe_removes_only_current_users_device(self):
        endpoint = "https://fcm.googleapis.com/subscription/device-remove"
        other_endpoint = "https://fcm.googleapis.com/subscription/other-device"
        with self.TestSessionLocal() as db:
            db.add_all([
                models.PushSubscription(
                    user_id=self.user_a_id, endpoint=endpoint,
                    p256dh="public_key_for_device_123", auth="auth_key_for_device_123",
                ),
                models.PushSubscription(
                    user_id=self.user_b_id, endpoint=other_endpoint,
                    p256dh="public_key_for_other_123", auth="auth_key_for_other_123",
                ),
            ])
            db.commit()
        response = self.client.post("/api/push/unsubscribe", json={"endpoint": endpoint})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "ok", "removed": 1})
        with self.TestSessionLocal() as db:
            self.assertEqual(db.query(models.PushSubscription).filter_by(endpoint=endpoint).count(), 0)
            self.assertEqual(db.query(models.PushSubscription).filter_by(endpoint=other_endpoint).count(), 1)
            self.assertTrue(db.query(models.User).filter_by(id=self.user_a_id).one().push_enabled)

    def test_push_unsubscribe_cannot_remove_another_users_subscription(self):
        endpoint = "https://fcm.googleapis.com/subscription/private-device"
        with self.TestSessionLocal() as db:
            db.add(models.PushSubscription(
                user_id=self.user_b_id, endpoint=endpoint,
                p256dh="public_key_for_private_123", auth="auth_key_private_123",
            ))
            db.commit()
        response = self.client.post("/api/push/unsubscribe", json={"endpoint": endpoint})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "ok", "removed": 0})
        with self.TestSessionLocal() as db:
            self.assertEqual(db.query(models.PushSubscription).filter_by(
                user_id=self.user_b_id, endpoint=endpoint,
            ).count(), 1)

    def test_push_device_list_is_private_and_does_not_expose_subscription_secrets(self):
        with self.TestSessionLocal() as db:
            db.add_all([
                models.PushSubscription(
                    user_id=self.user_a_id, endpoint="https://fcm.googleapis.com/private/device-a",
                    p256dh="secret_public_key_a", auth="secret_auth_a",
                    user_agent="Mozilla/5.0 (iPhone; CPU iPhone OS 18_0) AppleWebKit/605.1.15 Version/18.0 Mobile Safari/604.1",
                ),
                models.PushSubscription(
                    user_id=self.user_b_id, endpoint="https://fcm.googleapis.com/private/device-b",
                    p256dh="secret_public_key_b", auth="secret_auth_b",
                ),
            ])
            db.commit()
        response = self.client.get("/api/push/devices")
        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(len(payload["devices"]), 1)
        self.assertEqual(payload["devices"][0]["label"], "Apple · iPhone/iPad")
        serialized = response.text
        self.assertNotIn("private/device-a", serialized)
        self.assertNotIn("secret_public_key_a", serialized)
        self.assertNotIn("secret_auth_a", serialized)
        self.assertNotIn("device-b", serialized)

    def test_push_device_removal_is_scoped_to_current_user_and_single_device(self):
        with self.TestSessionLocal() as db:
            own = models.PushSubscription(
                user_id=self.user_a_id, endpoint="https://fcm.googleapis.com/device/own",
                p256dh="public_key_for_own_device", auth="auth_key_for_own_device",
            )
            other = models.PushSubscription(
                user_id=self.user_a_id, endpoint="https://fcm.googleapis.com/device/other",
                p256dh="public_key_for_other_device", auth="auth_key_for_other_device",
            )
            foreign = models.PushSubscription(
                user_id=self.user_b_id, endpoint="https://fcm.googleapis.com/device/foreign",
                p256dh="public_key_for_foreign_device", auth="auth_key_for_foreign_device",
            )
            db.add_all([own, other, foreign])
            db.commit()
            own_id, foreign_id = own.id, foreign.id
        response = self.client.post(f"/api/push/devices/{own_id}/remove")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "ok", "removed": 1})
        foreign_attempt = self.client.post(f"/api/push/devices/{foreign_id}/remove")
        self.assertEqual(foreign_attempt.json(), {"status": "ok", "removed": 0})
        with self.TestSessionLocal() as db:
            self.assertEqual(db.query(models.PushSubscription).filter_by(user_id=self.user_a_id).count(), 1)
            self.assertEqual(db.query(models.PushSubscription).filter_by(id=foreign_id).count(), 1)
            self.assertTrue(db.query(models.User).filter_by(id=self.user_a_id).one().push_enabled)

    def test_push_device_list_requires_authentication(self):
        self.client.cookies.clear()
        response = self.client.get("/api/push/devices")
        self.assertEqual(response.status_code, 401)

    def test_push_unsubscribe_rejects_untrusted_endpoint(self):
        response = self.client.post("/api/push/unsubscribe", json={
            "endpoint": "https://attacker.example/collect",
        })
        self.assertEqual(response.status_code, 400)



    def test_notification_category_preferences_are_saved_per_user(self):
        response = self.client.post("/profile/notifications", data={
            "push_enabled": "on", "notify_tasks": "on", "notify_health": "on",
        }, follow_redirects=False)
        self.assertEqual(response.status_code, 303)
        with self.TestSessionLocal() as db:
            pref_a = db.query(models.UserNotificationPreference).filter_by(user_id=self.user_a_id).one()
            self.assertTrue(pref_a.tasks_enabled)
            self.assertTrue(pref_a.health_enabled)
            self.assertFalse(pref_a.birthdays_enabled)
            self.assertFalse(pref_a.chat_enabled)
            pref_b = models.UserNotificationPreference(user_id=self.user_b_id)
            db.add(pref_b)
            db.commit()
            self.assertTrue(pref_b.tasks_enabled)
            self.assertTrue(pref_b.health_enabled)
            self.assertTrue(pref_b.birthdays_enabled)
            self.assertTrue(pref_b.chat_enabled)

    def test_push_category_cache_preserves_defaults_without_database_queries(self):
        class DisabledPreference:
            tasks_enabled = False
            health_enabled = True
            birthdays_enabled = True
            chat_enabled = True

        cache = {123: DisabledPreference()}
        self.assertFalse(main_module._push_category_enabled(None, 123, "tasks", cache))
        self.assertTrue(main_module._push_category_enabled(None, 123, "health", cache))
        # Users without a preference row retain the historical all-enabled behavior.
        self.assertTrue(main_module._push_category_enabled(None, 456, "tasks", cache))
        self.assertTrue(main_module._push_category_enabled(None, 123, "unknown", cache))
        scalar_cache = {789: {"tasks_enabled": False, "health_enabled": True}}
        self.assertFalse(main_module._push_category_enabled(None, 789, "tasks", scalar_cache))
        self.assertTrue(main_module._push_category_enabled(None, 789, "health", scalar_cache))

    def test_scheduled_push_category_is_persisted_and_disabled_items_are_skipped(self):
        now_dt = main_module.realtime.now_msk()
        with self.TestSessionLocal() as db:
            db.add(models.UserNotificationPreference(user_id=self.user_a_id, tasks_enabled=False))
            delivery = models.ScheduledPushDelivery(
                event_key="f%d_disabled_tasks_category" % self.family_a_id, user_id=self.user_a_id, family_id=self.family_a_id,
                title="Tasks", body="Disabled category", url="/?tab=tasks",
                category="tasks", status="pending",
                next_attempt_at=now_dt - timedelta(minutes=1),
            )
            db.add(delivery)
            db.commit()
            delivery_id = delivery.id
            with patch.object(main_module.push_service, "send_push_to_users") as send:
                main_module._dispatch_scheduled_pushes(db, limit=1)
            saved = db.query(models.ScheduledPushDelivery).filter_by(id=delivery_id).one()
            self.assertEqual(saved.status, "skipped")
            send.assert_not_called()

    def test_scheduled_push_is_deferred_until_quiet_hours_end(self):
        now_dt = main_module.realtime.now_msk()
        with self.TestSessionLocal() as db:
            user = db.query(models.User).filter_by(id=self.user_a_id).one()
            user.mute_until = now_dt + timedelta(hours=2)
            delivery = models.ScheduledPushDelivery(
                event_key="f%d_quiet_hours_defer" % self.family_a_id, user_id=self.user_a_id, family_id=self.family_a_id,
                title="Reminder", body="After quiet hours", url="/",
                category="health", status="pending",
                next_attempt_at=now_dt - timedelta(minutes=1),
            )
            db.add(delivery)
            db.commit()
            delivery_id = delivery.id
            with patch.object(main_module.push_service, "send_push_to_users") as send:
                main_module._dispatch_scheduled_pushes(db, limit=1)
            saved = db.query(models.ScheduledPushDelivery).filter_by(id=delivery_id).one()
            self.assertEqual(saved.status, "pending")
            self.assertGreaterEqual(saved.next_attempt_at, user.mute_until)
            send.assert_not_called()


    def test_scheduled_push_enqueue_is_idempotent_per_recipient(self):
        event_key = "test_event_2026-12-15T12:00"
        with self.TestSessionLocal() as db:
            main_module._queue_scheduled_push(
                db, event_key, [self.user_a_id, self.user_b_id],
                "Reminder", "Scheduled test", "/?tab=tasks", self.family_a_id,
            )
            main_module._queue_scheduled_push(
                db, event_key, [self.user_a_id, self.user_b_id],
                "Reminder", "Scheduled test", "/?tab=tasks", self.family_a_id,
            )
            rows = db.query(models.ScheduledPushDelivery).filter_by(event_key=f"f{self.family_a_id}_{event_key}").all()
            self.assertEqual(len(rows), 2)
            self.assertEqual({row.user_id for row in rows}, {self.user_a_id, self.user_b_id})
            self.assertTrue(all(row.status == "pending" for row in rows))

    def test_scheduled_push_retries_expired_claim_and_marks_successful_delivery(self):
        now_dt = main_module.realtime.now_msk()
        with self.TestSessionLocal() as db:
            delivery = models.ScheduledPushDelivery(
                event_key="f%d_expired-lease-test" % self.family_a_id, user_id=self.user_a_id, family_id=self.family_a_id,
                title="Reminder", body="Retry", url="/?tab=tasks",
                status="sending", attempts=0,
                next_attempt_at=now_dt - timedelta(minutes=10),
            )
            db.add(delivery)
            db.commit()
            delivery_id = delivery.id

            with patch.object(main_module.push_service, "send_push_to_users", return_value=set()):
                main_module._dispatch_scheduled_pushes(db, limit=1)
            retry = db.query(models.ScheduledPushDelivery).filter_by(id=delivery_id).one()
            self.assertEqual(retry.status, "pending")
            self.assertEqual(retry.attempts, 1)
            self.assertGreater(retry.next_attempt_at, now_dt)

            retry.next_attempt_at = main_module.realtime.now_msk() - timedelta(minutes=1)
            db.commit()
            with patch.object(
                main_module.push_service, "send_push_to_users",
                return_value={self.user_a_id},
            ):
                main_module._dispatch_scheduled_pushes(db, limit=1)
            sent = db.query(models.ScheduledPushDelivery).filter_by(id=delivery_id).one()
            self.assertEqual(sent.status, "sent")
            self.assertEqual(sent.attempts, 1)
            self.assertIsNotNone(sent.sent_at)


    def test_scheduled_push_from_previous_family_is_skipped_after_membership_switch(self):
        class PushRecorder:
            def __init__(self):
                self.calls = 0
            def send_push_to_users(self, user_ids, title, body, url, db, **kwargs):
                self.calls += 1
                return set(user_ids)

        original_push = main_module.push_service
        original_now = main_module.realtime.now_msk
        from datetime import datetime
        recorder = PushRecorder()
        try:
            main_module.push_service = recorder
            main_module.realtime.now_msk = lambda: datetime(2026, 12, 15, 12, 0)
            with self.TestSessionLocal() as db:
                db.add(models.ScheduledPushDelivery(
                    event_key="f%d_stale-family-reminder" % self.family_a_id,
                    user_id=self.user_a_id, family_id=self.family_a_id,
                    title="Old family", body="Must not be delivered", url="/",
                    status="pending", next_attempt_at=datetime(2026, 12, 15, 11, 59),
                ))
                user = db.query(models.User).filter_by(id=self.user_a_id).one()
                user.family_id = self.family_b_id
                db.commit()

                main_module._dispatch_scheduled_pushes(db)
                stale = db.query(models.ScheduledPushDelivery).filter_by(
                    event_key="f%d_stale-family-reminder" % self.family_a_id,
                ).one()
                self.assertEqual(stale.status, "skipped")
                self.assertEqual(recorder.calls, 0)
        finally:
            main_module.push_service = original_push
            main_module.realtime.now_msk = original_now

    def test_scheduled_push_queue_rejects_recipients_outside_source_family(self):
        with self.TestSessionLocal() as db:
            main_module._queue_scheduled_push(
                db, "wrong-family-target", [self.user_foreign_id],
                "Reminder", "Must not enqueue", "/", self.family_a_id,
            )
            self.assertEqual(
                db.query(models.ScheduledPushDelivery).filter(
                    models.ScheduledPushDelivery.user_id == self.user_foreign_id,
                ).count(),
                0,
            )

    def test_joining_another_family_resets_old_family_role_and_module_grants(self):
        module_flags = (
            "show_budget", "show_shopping", "show_tasks", "show_auto",
            "show_english", "show_chat", "show_health", "show_recipes",
            "show_bdays", "show_storage", "show_statuses",
        )
        with self.TestSessionLocal() as db:
            family_a = db.query(models.Family).filter_by(id=self.family_a_id).one()
            family_b = db.query(models.Family).filter_by(id=self.family_b_id).one()
            family_a.invite_code = "FAMILY-A"
            family_b.invite_code = "FAMILY-B"
            old_category = models.Category(
                family_id=self.family_a_id, t_type="expense", name="Old family private category",
            )
            db.add(old_category)
            user = db.query(models.User).filter_by(id=self.user_a_id).one()
            user.is_admin = True
            user.role = "relative"
            user.theme = "graphite"
            user.salary_day = 15
            user.weather_city = "Mytishchi"
            for flag in module_flags:
                setattr(user, flag, False)
            db.commit()
            old_category_id = old_category.id

        with patch.object(
            main_module.realtime.manager, "disconnect_user", new_callable=AsyncMock,
        ) as disconnect_user:
            response = self.client.post(
                "/profile/join_family", data={"invite_code": "family-b"},
                follow_redirects=False,
            )
            disconnect_user.assert_awaited_once_with(self.user_a_id)
        self.assertEqual(response.status_code, 303)

        with self.TestSessionLocal() as db:
            user = db.query(models.User).filter_by(id=self.user_a_id).one()
            self.assertEqual(user.family_id, self.family_b_id)
            self.assertFalse(user.is_admin)
            self.assertEqual(user.role, "close_circle")
            self.assertTrue(all(getattr(user, flag) for flag in module_flags))
            # Personal profile preferences are not family-scoped.
            self.assertEqual(user.theme, "graphite")
            self.assertEqual(user.salary_day, 15)
            self.assertEqual(user.weather_city, "Mytishchi")
            old_category = db.query(models.Category).filter_by(id=old_category_id).one()
            self.assertEqual(old_category.family_id, self.family_a_id)
            self.assertEqual(old_category.name, "Old family private category")

        # A stale object ID from the previous family cannot be used after switching.
        self.client.post(
            f"/category/edit/{old_category_id}", data={"name": "Cross-family overwrite"},
            follow_redirects=False,
        )
        with self.TestSessionLocal() as db:
            old_category = db.query(models.Category).filter_by(id=old_category_id).one()
            self.assertEqual(old_category.name, "Old family private category")

    def test_rejoining_current_family_does_not_demote_administrator_or_reset_access(self):
        with self.TestSessionLocal() as db:
            family = db.query(models.Family).filter_by(id=self.family_a_id).one()
            family.invite_code = "FAMILY-A"
            user = db.query(models.User).filter_by(id=self.user_a_id).one()
            user.is_admin = True
            user.role = "relative"
            user.show_budget = False
            db.commit()

        response = self.client.post(
            "/profile/join_family", data={"invite_code": "family-a"},
            follow_redirects=False,
        )
        self.assertEqual(response.status_code, 303)
        with self.TestSessionLocal() as db:
            user = db.query(models.User).filter_by(id=self.user_a_id).one()
            self.assertEqual(user.family_id, self.family_a_id)
            self.assertTrue(user.is_admin)
            self.assertEqual(user.role, "relative")
            self.assertFalse(user.show_budget)

    def test_invalid_family_invite_does_not_change_membership_or_permissions(self):
        with self.TestSessionLocal() as db:
            user = db.query(models.User).filter_by(id=self.user_a_id).one()
            user.is_admin = True
            user.role = "relative"
            user.show_budget = False
            db.commit()

        response = self.client.post(
            "/profile/join_family", data={"invite_code": "NOT-A-REAL-FAMILY"},
            follow_redirects=False,
        )
        self.assertEqual(response.status_code, 303)
        self.assertIn("err=", response.headers.get("location", ""))
        with self.TestSessionLocal() as db:
            user = db.query(models.User).filter_by(id=self.user_a_id).one()
            self.assertEqual(user.family_id, self.family_a_id)
            self.assertTrue(user.is_admin)
            self.assertEqual(user.role, "relative")
            self.assertFalse(user.show_budget)


    def test_task_list_and_shopping_item_are_saved_without_partial_records(self):
        with self.TestSessionLocal() as db:
            user = db.query(models.User).filter_by(id=self.user_a_id).one()
            user.show_tasks = True
            user.show_shopping = True
            db.commit()

        task_response = self.client.post(
            "/task/create_smart",
            data={
                "mode": "list",
                "title": "Подготовка к поездке",
                "tasks_text": "Проверить документы\nСобрать вещи",
                "is_shared": "on",
            },
            follow_redirects=False,
        )
        self.assertEqual(task_response.status_code, 303)
        self.assertEqual(task_response.headers["location"], "/?tab=tasks")

        with self.TestSessionLocal() as db:
            task_list = db.query(models.TaskList).filter_by(
                family_id=self.family_a_id,
                title="Подготовка к поездке",
            ).one()
            items = db.query(models.TaskItem).filter_by(
                list_id=task_list.id,
                family_id=self.family_a_id,
            ).order_by(models.TaskItem.id).all()
            self.assertEqual([item.title for item in items], [
                "Проверить документы", "Собрать вещи"
            ])

        shopping_response = self.client.post(
            "/shopping/add",
            data={"name": "Молоко", "store_name": "Любой", "weight": "1 л"},
            follow_redirects=False,
        )
        self.assertEqual(shopping_response.status_code, 303)
        self.assertEqual(shopping_response.headers["location"], "/?tab=shopping&store=%D0%9B%D1%8E%D0%B1%D0%BE%D0%B9")
        with self.TestSessionLocal() as db:
            item = db.query(models.ShoppingItem).filter_by(
                family_id=self.family_a_id, name="Молоко"
            ).one()
            self.assertEqual(item.weight, "1 л")





    def test_shopping_restore_returns_archived_item_without_repeating_purchase(self):
        with self.TestSessionLocal() as db:
            item = models.ShoppingItem(
                family_id=self.family_a_id, name="Milk", store_name="Market",
                is_bought=True, bought_at=datetime.now(), actual_price=80,
            )
            db.add(item)
            db.commit()
            item_id = item.id

        response = self.client.post(f"/shopping/restore/{item_id}", follow_redirects=False)
        self.assertEqual(response.status_code, 303)
        with self.TestSessionLocal() as db:
            item = db.query(models.ShoppingItem).filter_by(id=item_id).one()
            self.assertFalse(item.is_bought)
            self.assertIsNone(item.bought_at)
            self.assertEqual(item.actual_price, 0)
            self.assertEqual(item.last_price, 0)

    def test_shopping_bulk_delete_removes_selected_pending_items_but_not_foreign_or_base(self):
        with self.TestSessionLocal() as db:
            pending = models.ShoppingItem(family_id=self.family_a_id, name="Pending")
            bought = models.ShoppingItem(family_id=self.family_a_id, name="Bought", is_bought=True)
            base = models.ShoppingItem(family_id=self.family_a_id, name="Base", is_base_basket=True)
            foreign = models.ShoppingItem(family_id=self.family_b_id, name="Foreign")
            db.add_all([pending, bought, base, foreign])
            db.commit()
            ids = [pending.id, bought.id, base.id, foreign.id]

        response = self.client.post(
            "/shopping/delete_batch",
            data={"selected_item_ids": ",".join(map(str, ids))},
            follow_redirects=False,
        )
        self.assertEqual(response.status_code, 303)
        with self.TestSessionLocal() as db:
            remaining = {item.name for item in db.query(models.ShoppingItem).all()}
            self.assertEqual(remaining, {"Base", "Foreign"})

    def test_loading_base_basket_is_idempotent_and_preserves_quantity(self):
        with self.TestSessionLocal() as db:
            db.add(models.ShoppingItem(
                family_id=self.family_a_id, name="Rice", store_name="Market",
                weight="2 кг", max_price=150, product_url="https://shop.example/rice",
                is_base_basket=True,
            ))
            db.commit()

        first = self.client.post("/shopping/load_base", follow_redirects=False)
        second = self.client.post("/shopping/load_base", follow_redirects=False)
        self.assertEqual(first.status_code, 303)
        self.assertEqual(second.status_code, 303)
        with self.TestSessionLocal() as db:
            active = db.query(models.ShoppingItem).filter_by(
                family_id=self.family_a_id, name="Rice", is_base_basket=False,
            ).all()
            self.assertEqual(len(active), 1)
            self.assertEqual(active[0].weight, "2 кг")
            self.assertEqual(active[0].max_price, 150)
            self.assertEqual(active[0].product_url, "https://shop.example/rice")

    def test_shopping_store_names_are_family_valid_and_store_delete_cleans_items(self):
        with self.TestSessionLocal() as db:
            own_store = models.Store(family_id=self.family_a_id, name="Own Market")
            foreign_store = models.Store(family_id=self.family_b_id, name="Foreign Market")
            db.add_all([own_store, foreign_store])
            db.commit()
            own_id, foreign_name = own_store.id, foreign_store.name

        added = self.client.post(
            "/shopping/add",
            data={"name": "Apples", "store_name": foreign_name},
            follow_redirects=False,
        )
        self.assertEqual(added.status_code, 303)
        with self.TestSessionLocal() as db:
            item = db.query(models.ShoppingItem).filter_by(
                family_id=self.family_a_id, name="Apples",
            ).one()
            self.assertEqual(item.store_name, "Любой")

        with self.TestSessionLocal() as db:
            db.add(models.ShoppingItem(
                family_id=self.family_a_id, name="Bread", store_name="Own Market",
            ))
            db.commit()
        deleted = self.client.post(f"/store/delete/{own_id}", follow_redirects=False)
        self.assertEqual(deleted.status_code, 303)
        with self.TestSessionLocal() as db:
            bread = db.query(models.ShoppingItem).filter_by(
                family_id=self.family_a_id, name="Bread",
            ).one()
            self.assertEqual(bread.store_name, "Любой")

    def test_duplicate_store_names_are_not_created(self):
        first = self.client.post(
            "/store/add", data={"name": "  Магазин   Север  "}, follow_redirects=False,
        )
        second = self.client.post(
            "/store/add", data={"name": "магазин север"}, follow_redirects=False,
        )
        self.assertEqual(first.status_code, 303)
        self.assertEqual(second.status_code, 303)
        with self.TestSessionLocal() as db:
            self.assertEqual(
                db.query(models.Store).filter_by(family_id=self.family_a_id).count(),
                1,
            )

    def test_store_rename_updates_family_items_and_rejects_foreign_or_duplicate(self):
        with self.TestSessionLocal() as db:
            store = models.Store(family_id=self.family_a_id, name="Old Shop")
            foreign = models.Store(family_id=self.family_b_id, name="Foreign Shop")
            duplicate = models.Store(family_id=self.family_a_id, name="Existing Shop")
            db.add_all([store, foreign, duplicate])
            db.flush()
            store_id, foreign_id, duplicate_id = store.id, foreign.id, duplicate.id
            db.add_all([
                models.ShoppingItem(family_id=self.family_a_id, name="Milk", store_name="Old Shop"),
                models.ShoppingItem(family_id=self.family_a_id, name="Bread", store_name="Old Shop", is_base_basket=True),
                models.ShoppingItem(family_id=self.family_b_id, name="Other", store_name="Old Shop"),
            ])
            db.commit()

        renamed = self.client.post(
            f"/store/update/{store_id}", data={"name": "  New   Shop  "},
            follow_redirects=False,
        )
        self.assertEqual(renamed.status_code, 303)
        self.client.post(
            f"/store/update/{foreign_id}", data={"name": "Hijacked"},
            follow_redirects=False,
        )
        self.client.post(
            f"/store/update/{duplicate_id}", data={"name": "new shop"},
            follow_redirects=False,
        )
        with self.TestSessionLocal() as db:
            store = db.query(models.Store).filter_by(id=store_id).one()
            self.assertEqual(store.name, "New Shop")
            duplicate = db.query(models.Store).filter_by(id=duplicate_id).one()
            self.assertEqual(duplicate.name, "Existing Shop")
            foreign = db.query(models.Store).filter_by(id=foreign_id).one()
            self.assertEqual(foreign.name, "Foreign Shop")
            own_items = db.query(models.ShoppingItem).filter_by(family_id=self.family_a_id).all()
            self.assertEqual({item.store_name for item in own_items}, {"New Shop"})
            foreign_item = db.query(models.ShoppingItem).filter_by(family_id=self.family_b_id).one()
            self.assertEqual(foreign_item.store_name, "Old Shop")


    def test_receipt_close_archives_only_selected_bought_items_from_own_family(self):
        with self.TestSessionLocal() as db:
            family = db.query(models.Family).filter_by(id=self.family_a_id).one()
            family.food_fund_budget = 500
            family.food_fund_spent = 40
            bought = models.ShoppingItem(
                family_id=self.family_a_id, name="Молоко", store_name="Магазин A",
                weight="1 л", is_bought=True, actual_price=125,
            )
            pending = models.ShoppingItem(
                family_id=self.family_a_id, name="Хлеб", is_bought=False,
            )
            foreign = models.ShoppingItem(
                family_id=self.family_b_id, name="Чужой товар", is_bought=True,
                actual_price=90,
            )
            base = models.ShoppingItem(
                family_id=self.family_a_id, name="Базовый товар",
                is_base_basket=True, is_bought=True,
            )
            db.add_all([bought, pending, foreign, base])
            db.commit()
            bought_id, pending_id, foreign_id, base_id = (
                bought.id, pending.id, foreign.id, base.id
            )

        response = self.client.post(
            "/shopping/close_receipt",
            data={
                "fund_type": "food", "receipt_total": "125",
                "selected_item_ids": ",".join(map(str, [
                    bought_id, pending_id, foreign_id, base_id
                ])),
                "operation_key": "receipt-family-isolation",
            },
            follow_redirects=False,
        )
        self.assertEqual(response.status_code, 303)
        with self.TestSessionLocal() as db:
            family = db.query(models.Family).filter_by(id=self.family_a_id).one()
            self.assertEqual(family.food_fund_spent, 165)
            receipt = db.query(models.PurchaseReceipt).filter_by(
                family_id=self.family_a_id
            ).one()
            self.assertEqual(receipt.total_amount, 125)
            self.assertEqual(receipt.fund_type, "food")
            payload = __import__("json").loads(receipt.items_json)
            self.assertEqual(payload, [{
                "name": "Молоко (1 л)", "store": "Магазин A", "price": 125.0
            }])
            remaining = {
                item.id: item.name for item in db.query(models.ShoppingItem).all()
            }
            self.assertEqual(set(remaining), {pending_id, foreign_id, base_id})

    def test_receipt_close_with_insufficient_fund_keeps_items_and_balance_unchanged(self):
        with self.TestSessionLocal() as db:
            family = db.query(models.Family).filter_by(id=self.family_a_id).one()
            family.food_fund_budget = 50
            family.food_fund_spent = 10
            item = models.ShoppingItem(
                family_id=self.family_a_id, name="Крупа",
                is_bought=True, actual_price=80,
            )
            db.add(item)
            db.commit()
            item_id = item.id

        response = self.client.post(
            "/shopping/close_receipt",
            data={
                "fund_type": "food", "receipt_total": "80",
                "selected_item_ids": str(item_id),
                "operation_key": "receipt-insufficient-fund",
            },
            follow_redirects=False,
        )
        self.assertEqual(response.status_code, 303)
        self.assertIn("fund_error=insufficient_receipt_fund", response.headers["location"])
        with self.TestSessionLocal() as db:
            family = db.query(models.Family).filter_by(id=self.family_a_id).one()
            self.assertEqual(family.food_fund_spent, 10)
            self.assertEqual(
                db.query(models.PurchaseReceipt).filter_by(
                    family_id=self.family_a_id
                ).count(),
                0,
            )
            item = db.query(models.ShoppingItem).filter_by(id=item_id).one()
            self.assertTrue(item.is_bought)

    def test_receipt_close_replay_does_not_duplicate_receipt_or_fund_spend(self):
        with self.TestSessionLocal() as db:
            family = db.query(models.Family).filter_by(id=self.family_a_id).one()
            family.household_fund_budget = 300
            item = models.ShoppingItem(
                family_id=self.family_a_id, name="Салфетки",
                is_bought=True, actual_price=45,
            )
            db.add(item)
            db.commit()
            item_id = item.id

        payload = {
            "fund_type": "household", "receipt_total": "45",
            "selected_item_ids": str(item_id),
            "operation_key": "receipt-replay-check",
        }
        first = self.client.post(
            "/shopping/close_receipt", data=payload, follow_redirects=False
        )
        second = self.client.post(
            "/shopping/close_receipt", data=payload, follow_redirects=False
        )
        self.assertEqual(first.status_code, 303)
        self.assertEqual(second.status_code, 303)
        with self.TestSessionLocal() as db:
            family = db.query(models.Family).filter_by(id=self.family_a_id).one()
            self.assertEqual(family.household_fund_spent, 45)
            self.assertEqual(
                db.query(models.PurchaseReceipt).filter_by(
                    family_id=self.family_a_id, fund_type="household"
                ).count(),
                1,
            )
            self.assertIsNone(
                db.query(models.ShoppingItem).filter_by(id=item_id).first()
            )


    def test_purchase_history_is_family_scoped_and_hides_archived_receipts(self):
        with self.TestSessionLocal() as db:
            db.add_all([
                models.PurchaseReceipt(
                    family_id=self.family_a_id, user_name="User A",
                    fund_type="food", total_amount=210,
                    items_json=__import__("json").dumps([{
                        "name": "FAMILY_A_HISTORY_MARKER", "store": "Market A", "price": 210
                    }], ensure_ascii=False),
                    created_at=datetime.now(), is_archived=False,
                ),
                models.PurchaseReceipt(
                    family_id=self.family_b_id, user_name="User B",
                    fund_type="food", total_amount=320,
                    items_json=__import__("json").dumps([{
                        "name": "FAMILY_B_PRIVATE_HISTORY_MARKER", "store": "Market B", "price": 320
                    }], ensure_ascii=False),
                    created_at=datetime.now(), is_archived=False,
                ),
                models.PurchaseReceipt(
                    family_id=self.family_a_id, user_name="User A",
                    fund_type="household", total_amount=75,
                    items_json=__import__("json").dumps([{
                        "name": "ARCHIVED_HISTORY_MARKER", "store": "Market A", "price": 75
                    }], ensure_ascii=False),
                    created_at=datetime.now(), is_archived=True,
                ),
            ])
            db.commit()

        response = self.client.get("/?tab=shopping")
        self.assertEqual(response.status_code, 200)
        self.assertIn("FAMILY_A_HISTORY_MARKER", response.text)
        self.assertNotIn("FAMILY_B_PRIVATE_HISTORY_MARKER", response.text)
        self.assertNotIn("ARCHIVED_HISTORY_MARKER", response.text)


    def test_purchase_history_renders_receipt_items_grouped_by_store_with_prices(self):
        with self.TestSessionLocal() as db:
            db.add(models.PurchaseReceipt(
                family_id=self.family_a_id,
                user_name="User A",
                fund_type="food",
                total_amount=347.50,
                items_json=__import__("json").dumps([
                    {"name": "Молоко (1 л)", "store": "Магазин Север", "price": 89.50},
                    {"name": "Хлеб", "store": "Магазин Север", "price": 58.00},
                    {"name": "Рыба", "store": "Гипермаркет", "price": 200.00},
                ], ensure_ascii=False),
                created_at=datetime.now(),
                is_archived=False,
            ))
            db.commit()

        response = self.client.get("/?tab=shopping")
        self.assertEqual(response.status_code, 200)
        for expected in (
            "Магазин Север", "Гипермаркет", "Молоко (1 л)",
            "Хлеб", "Рыба", "347.50", "89.50", "58", "200",
        ):
            self.assertIn(expected, response.text)

    def test_purchase_history_tolerates_invalid_legacy_receipt_json(self):
        with self.TestSessionLocal() as db:
            db.add(models.PurchaseReceipt(
                family_id=self.family_a_id,
                user_name="User A",
                fund_type="food",
                total_amount=25,
                items_json="{invalid-json",
                created_at=datetime.now(),
                is_archived=False,
            ))
            db.commit()

        response = self.client.get("/?tab=shopping")
        self.assertEqual(response.status_code, 200)
        self.assertIn("История покупок", response.text)



    def test_shopping_catalog_deduplicates_names_within_family_and_keeps_family_scope(self):
        for name in ("Овсяное молоко", "  овсяное   молоко  "):
            response = self.client.post(
                "/shopping/add",
                data={"name": name, "store_name": "Любой"},
                follow_redirects=False,
            )
            self.assertEqual(response.status_code, 303)

        with self.TestSessionLocal() as db:
            family_items = db.query(models.ShoppingItem).filter(
                models.ShoppingItem.family_id == self.family_a_id,
            ).all()
            matching_items = [
                item for item in family_items
                if "овсяное" in " ".join((item.name or "").split()).casefold()
            ]
            self.assertEqual(len(matching_items), 2)

            family_catalog = db.query(models.ProductCatalog).filter(
                models.ProductCatalog.family_id == self.family_a_id,
            ).all()
            matching_catalog = [
                item for item in family_catalog
                if "овсяное" in " ".join((item.name or "").split()).casefold()
            ]
            self.assertEqual(len(matching_catalog), 1)
            db.add(models.ProductCatalog(
                family_id=self.family_b_id,
                name="Овсяное молоко",
            ))
            db.commit()
            all_catalog = db.query(models.ProductCatalog).all()
            normalized_catalog = [
                " ".join((item.name or "").split()).casefold()
                for item in all_catalog
                if "овсяное" in " ".join((item.name or "").split()).casefold()
            ]
            self.assertEqual(len(normalized_catalog), 2)
            # Same normalized name is allowed once per family, never globally merged.
            self.assertEqual(len(set(normalized_catalog)), 1)


    def test_purchase_saves_last_price_and_restore_keeps_price_history(self):
        with self.TestSessionLocal() as db:
            item = models.ShoppingItem(
                family_id=self.family_a_id,
                name="Оливковое масло",
                weight="500 мл",
                max_price=700,
                is_base_basket=False,
                is_bought=False,
                actual_price=0,
                last_price=0,
            )
            db.add(item)
            db.commit()
            item_id = item.id

        bought = self.client.post(
            f"/shopping/toggle/{item_id}",
            data={"actual_spent": "629.90"},
            follow_redirects=False,
        )
        self.assertEqual(bought.status_code, 303)
        with self.TestSessionLocal() as db:
            item = db.query(models.ShoppingItem).filter_by(id=item_id).one()
            self.assertTrue(item.is_bought)
            self.assertEqual(item.actual_price, 629.90)
            self.assertEqual(item.last_price, 629.90)
            self.assertEqual(item.price_weight, "500 мл")

        restored = self.client.post(
            f"/shopping/restore/{item_id}",
            follow_redirects=False,
        )
        self.assertEqual(restored.status_code, 303)
        with self.TestSessionLocal() as db:
            item = db.query(models.ShoppingItem).filter_by(id=item_id).one()
            self.assertFalse(item.is_bought)
            self.assertEqual(item.actual_price, 0)
            self.assertEqual(item.last_price, 629.90)
            self.assertEqual(item.price_weight, "500 мл")

    def test_base_basket_deduplicates_names_and_stores_with_unicode_whitespace(self):
        with self.TestSessionLocal() as db:
            db.add_all([
                models.ShoppingItem(
                    family_id=self.family_a_id, name="  Овсяное   молоко ",
                    store_name=" Магазин   Север ", is_base_basket=True,
                ),
                models.ShoppingItem(
                    family_id=self.family_a_id, name="овсяное молоко",
                    store_name="магазин север", is_base_basket=False,
                ),
            ])
            db.commit()

        response = self.client.post("/shopping/load_base", follow_redirects=False)
        self.assertEqual(response.status_code, 303)
        with self.TestSessionLocal() as db:
            active = db.query(models.ShoppingItem).filter_by(
                family_id=self.family_a_id, is_base_basket=False,
            ).all()
            self.assertEqual(len(active), 1)

    def test_product_url_rejects_non_web_credentials_and_invalid_ports(self):
        invalid_urls = [
            "javascript:alert(1)",
            "data:text/html,hello",
            "https://user:secret@shop.example/item",
            "https://shop.example:99999/item",
            "https://shop.example/item with spaces",
        ]
        for index, url in enumerate(invalid_urls):
            response = self.client.post(
                "/shopping/add",
                data={"name": f"URL validation {index}", "product_url": url},
                follow_redirects=False,
            )
            self.assertEqual(response.status_code, 303)

        with self.TestSessionLocal() as db:
            items = db.query(models.ShoppingItem).filter(
                models.ShoppingItem.family_id == self.family_a_id,
                models.ShoppingItem.name.like("URL validation %"),
            ).all()
            self.assertEqual(len(items), len(invalid_urls))
            self.assertTrue(all(not item.product_url for item in items))

    def test_editing_actual_purchase_price_updates_last_price_and_unit(self):
        with self.TestSessionLocal() as db:
            item = models.ShoppingItem(
                family_id=self.family_a_id, name="Кофе",
                weight="250 г", actual_price=0, last_price=390,
                price_weight="200 г",
            )
            db.add(item)
            db.commit()
            item_id = item.id

        response = self.client.post(
            f"/shopping/update/{item_id}",
            data={
                "name": "Кофе",
                "weight": "300 г",
                "max_price": "500",
                "actual_price": "450.50",
                "store_name": "Любой",
            },
            follow_redirects=False,
        )
        self.assertEqual(response.status_code, 303)
        with self.TestSessionLocal() as db:
            item = db.query(models.ShoppingItem).filter_by(id=item_id).one()
            self.assertEqual(item.actual_price, 450.50)
            self.assertEqual(item.last_price, 450.50)
            self.assertEqual(item.price_weight, "300 г")

    def test_shopping_rename_preserves_last_price_basis_and_updates_catalog(self):
        with self.TestSessionLocal() as db:
            item = models.ShoppingItem(
                family_id=self.family_a_id, name="Старое молоко",
                weight="2 л", max_price=130, actual_price=0,
                last_price=120, price_weight="1 л",
                product_url="https://shop.example/old",
            )
            db.add(item)
            db.commit()
            item_id = item.id

        response = self.client.post(
            f"/shopping/update/{item_id}",
            data={
                "name": "  Новое   молоко ",
                "store_name": "Любой",
                "weight": "3 л",
                "max_price": "150",
                "actual_price": "0",
                "product_url": "https://shop.example/new",
            },
            follow_redirects=False,
        )
        self.assertEqual(response.status_code, 303)
        with self.TestSessionLocal() as db:
            item = db.query(models.ShoppingItem).filter_by(id=item_id).one()
            self.assertEqual(item.name, "Новое молоко")
            self.assertEqual(item.weight, "3 л")
            self.assertEqual(item.max_price, 150)
            self.assertEqual(item.actual_price, 0)
            self.assertEqual(item.last_price, 120)
            self.assertEqual(item.price_weight, "1 л")
            self.assertEqual(item.product_url, "https://shop.example/new")
            catalog_names = {
                " ".join((entry.name or "").split()).casefold()
                for entry in db.query(models.ProductCatalog).filter_by(
                    family_id=self.family_a_id,
                ).all()
            }
            self.assertIn("новое молоко", catalog_names)

    def test_shopping_add_rejects_negative_price_limit_without_creating_catalog_entry(self):
        response = self.client.post(
            "/shopping/add",
            data={
                "name": "INVALID_PRICE_LIMIT_MARKER",
                "store_name": "Любой",
                "weight": "1 шт.",
                "max_price": "-1",
            },
            follow_redirects=False,
        )
        self.assertEqual(response.status_code, 303)
        with self.TestSessionLocal() as db:
            self.assertEqual(
                db.query(models.ShoppingItem).filter_by(
                    family_id=self.family_a_id,
                    name="INVALID_PRICE_LIMIT_MARKER",
                ).count(),
                0,
            )
            self.assertEqual(
                db.query(models.ProductCatalog).filter_by(
                    family_id=self.family_a_id,
                    name="INVALID_PRICE_LIMIT_MARKER",
                ).count(),
                0,
            )

    def test_legacy_signed_session_cookie_remains_valid_as_version_one(self):
        import hashlib
        import hmac
        raw_user_id = str(self.user_a_id)
        signature = hmac.new(
            main_module._session_secret(),
            raw_user_id.encode("ascii"),
            hashlib.sha256,
        ).hexdigest()
        legacy_cookie = raw_user_id + "." + signature
        self.assertEqual(
            main_module.read_session_claims(legacy_cookie),
            (self.user_a_id, 1),
        )

    def test_logout_revokes_all_existing_sessions_for_the_account(self):
        old_cookie = make_session_cookie(self.user_a_id, 1)
        second_device = TestClient(app)
        second_device.cookies.set("user_id", old_cookie)

        response = self.client.post("/logout", follow_redirects=False)
        self.assertEqual(response.status_code, 303)
        with self.TestSessionLocal() as db:
            user = db.query(models.User).filter(models.User.id == self.user_a_id).first()
            self.assertEqual(user.session_version, 2)

        # A cookie copied to another device is no longer accepted after logout.
        from starlette.requests import Request
        request = Request({
            "type": "http",
            "method": "GET",
            "path": "/",
            "headers": [(b"cookie", f"user_id={old_cookie}".encode("ascii"))],
            "query_string": b"",
            "server": ("testserver", 80),
            "client": ("testclient", 50000),
            "scheme": "http",
        })
        with self.TestSessionLocal() as db:
            self.assertIsNone(main_module.get_current_user(request, db))

    def test_password_change_revokes_old_sessions_and_keeps_current_device_signed_in(self):
        old_cookie = make_session_cookie(self.user_a_id, 1)
        other_device = TestClient(app)
        other_device.cookies.set("user_id", old_cookie)

        response = self.client.post(
            "/profile/update",
            data={
                "display_name": "User A",
                "birth_date": "",
                "gender": "M",
                "new_password": "NewStrong1!",
                "theme": "light",
                "salary_day": "",
                "weather_city": "",
            },
            follow_redirects=False,
        )
        self.assertEqual(response.status_code, 303)
        with self.TestSessionLocal() as db:
            user = db.query(models.User).filter(models.User.id == self.user_a_id).first()
            self.assertEqual(user.session_version, 2)
        refreshed_cookie = response.headers.get("set-cookie", "")
        self.assertIn("user_id=", refreshed_cookie)
        self.assertIn(make_session_cookie(self.user_a_id, 2), refreshed_cookie)
        self.assertNotEqual(old_cookie, make_session_cookie(self.user_a_id, 2))

        from starlette.requests import Request
        stale_request = Request({
            "type": "http",
            "method": "GET",
            "path": "/",
            "headers": [(b"cookie", f"user_id={old_cookie}".encode("ascii"))],
            "query_string": b"",
            "server": ("testserver", 80),
            "client": ("testclient", 50001),
            "scheme": "http",
        })
        with self.TestSessionLocal() as db:
            self.assertIsNone(main_module.get_current_user(stale_request, db))



    def test_period_close_transfers_all_vehicle_funds_once_and_reopen_restores_each_car(self):
        with self.TestSessionLocal() as db:
            family = db.query(models.Family).filter_by(id=self.family_a_id).one()
            family.current_period = "10.12.2026 – 09.01.2027"
            first_car = models.CarProfile(
                family_id=self.family_a_id, car_name="Family car A",
                current_mileage=42000, maintenance_fund=850,
                fuel_spent_month=320,
            )
            second_car = models.CarProfile(
                family_id=self.family_a_id, car_name="Family car B",
                current_mileage=78000, maintenance_fund=1250,
                fuel_spent_month=470,
            )
            bank = models.PiggyBank(
                family_id=self.family_a_id, owner_id=self.user_a_id,
                name="Family reserve", current_amount=300, is_shared=True,
            )
            db.add_all([first_car, second_car, bank])
            db.commit()
            first_id, second_id, bank_id = first_car.id, second_car.id, bank.id

        closed = self.client.post(
            "/budget/close_month_distribute",
            data={
                "target_food": "keep_next",
                "target_household": "keep_next",
                "target_auto": f"bank_{bank_id}",
                "operation_key": "multi-car-maintenance-transfer-once",
            },
            follow_redirects=False,
        )
        self.assertEqual(closed.status_code, 303)
        self.assertIn("period_closed=1", closed.headers.get("location", ""))

        with self.TestSessionLocal() as db:
            family = db.query(models.Family).filter_by(id=self.family_a_id).one()
            first_car = db.query(models.CarProfile).filter_by(id=first_id).one()
            second_car = db.query(models.CarProfile).filter_by(id=second_id).one()
            bank = db.query(models.PiggyBank).filter_by(id=bank_id).one()
            movements = db.query(models.PiggyBankOperation).filter_by(
                family_id=self.family_a_id, bank_id=bank_id
            ).all()
            self.assertEqual(family.current_period, "10.01.2027 – 09.02.2027")
            self.assertEqual(first_car.maintenance_fund, 0)
            self.assertEqual(second_car.maintenance_fund, 0)
            self.assertEqual(first_car.fuel_spent_month, 0)
            self.assertEqual(second_car.fuel_spent_month, 0)
            self.assertEqual(bank.current_amount, 2400)
            self.assertEqual(len(movements), 1)
            self.assertEqual(movements[0].amount, 2100)
            self.assertEqual(movements[0].balance_after, 2400)

        reopened = self.client.post("/budget/reopen_period", follow_redirects=False)
        self.assertEqual(reopened.status_code, 303)
        self.assertIn("period_reopened=1", reopened.headers.get("location", ""))

        with self.TestSessionLocal() as db:
            family = db.query(models.Family).filter_by(id=self.family_a_id).one()
            first_car = db.query(models.CarProfile).filter_by(id=first_id).one()
            second_car = db.query(models.CarProfile).filter_by(id=second_id).one()
            bank = db.query(models.PiggyBank).filter_by(id=bank_id).one()
            self.assertEqual(family.current_period, "10.12.2026 – 09.01.2027")
            self.assertEqual(first_car.maintenance_fund, 850)
            self.assertEqual(second_car.maintenance_fund, 1250)
            self.assertEqual(first_car.fuel_spent_month, 320)
            self.assertEqual(second_car.fuel_spent_month, 470)
            self.assertEqual(bank.current_amount, 300)


    def test_weekly_mileage_reminder_clears_after_update_and_is_vehicle_scoped(self):
        now = realtime.now_msk()
        with self.TestSessionLocal() as db:
            due_car = models.CarProfile(
                family_id=self.family_a_id, car_name="Weekly mileage due",
                current_mileage=50000, last_mileage_check=now - timedelta(days=7),
            )
            recent_car = models.CarProfile(
                family_id=self.family_a_id, car_name="Weekly mileage recent",
                current_mileage=20000, last_mileage_check=now - timedelta(days=6),
            )
            db.add_all([due_car, recent_car])
            db.commit()
            due_car_id, recent_car_id = due_car.id, recent_car.id

        due_page = self.client.get(f"/?tab=auto&car_id={due_car_id}")
        self.assertEqual(due_page.status_code, 200)
        self.assertIn("Пора обновить", due_page.text)

        saved = self.client.post(
            "/car/mileage",
            data={"car_id": str(due_car_id), "new_mileage": "50250"},
            follow_redirects=False,
        )
        self.assertEqual(saved.status_code, 303)
        self.assertIn(f"car_id={due_car_id}", saved.headers.get("location", ""))

        with self.TestSessionLocal() as db:
            due_car = db.query(models.CarProfile).filter_by(id=due_car_id).one()
            recent_car = db.query(models.CarProfile).filter_by(id=recent_car_id).one()
            self.assertEqual(due_car.current_mileage, 50250)
            self.assertGreaterEqual(due_car.last_mileage_check, now)
            self.assertEqual(recent_car.current_mileage, 20000)
            self.assertEqual(recent_car.last_mileage_check, now - timedelta(days=6))
            mileage_log = db.query(models.CarLog).filter_by(
                family_id=self.family_a_id, car_id=due_car_id, log_type="mileage",
            ).one()
            self.assertEqual(mileage_log.mileage_at, 50250)

        refreshed_page = self.client.get(f"/?tab=auto&car_id={due_car_id}")
        self.assertIn("Актуален", refreshed_page.text)
        self.assertNotIn("Пора обновить", refreshed_page.text)
        other_page = self.client.get(f"/?tab=auto&car_id={recent_car_id}")
        self.assertIn("Актуален", other_page.text)
        self.assertNotIn("Пора обновить", other_page.text)

    def test_service_purchase_reminder_appears_at_1000_km_and_hides_above_threshold(self):
        with self.TestSessionLocal() as db:
            car = models.CarProfile(
                family_id=self.family_a_id, car_name="Parts reminder car",
                current_mileage=50000, next_service_title="Плановое ТО",
                next_service_mileage=51000,
                next_service_items="Масло 5 л, масляный фильтр, воздушный фильтр",
            )
            db.add(car)
            db.commit()
            car_id = car.id

        reminder_page = self.client.get(f"/?tab=auto&car_id={car_id}")
        self.assertIn("Пора подготовить всё для ТО", reminder_page.text)
        self.assertIn("Осталось 1000 км", reminder_page.text)
        self.assertIn("Масло 5 л, масляный фильтр, воздушный фильтр", reminder_page.text)

        with self.TestSessionLocal() as db:
            car = db.query(models.CarProfile).filter_by(id=car_id).one()
            car.next_service_mileage = 51001
            db.commit()

        not_yet_page = self.client.get(f"/?tab=auto&car_id={car_id}")
        self.assertNotIn("Пора подготовить всё для ТО", not_yet_page.text)


class FrontendContractTests(unittest.TestCase):
    def test_chat_template_handlers_are_defined(self):
        templates_dir = Path("templates")
        index_html = (templates_dir / "index.html").read_text(encoding="utf-8") + "\n" + (templates_dir / "partials" / "index_script_core.html").read_text(encoding="utf-8") + "\n" + (templates_dir / "partials" / "index_script_english_health.html").read_text(encoding="utf-8")
        chat_html = (templates_dir / "tab_chat.html").read_text(encoding="utf-8")
        for handler in ("onChatActionBtnClick", "cancelOneTapVoice", "finishOneTapVoice"):
            self.assertRegex(
                index_html,
                rf"(?:async\s+)?function\s+{handler}\s*\(",
                msg=f"Chat handler {handler} must be implemented in index.html",
            )
            self.assertIn(handler, chat_html)

    def test_chat_action_handler_is_async(self):
        index_html = (Path("templates") / "index.html").read_text(encoding="utf-8") + "\n" + (Path("templates") / "partials" / "index_script_core.html").read_text(encoding="utf-8") + "\n" + (Path("templates") / "partials" / "index_script_english_health.html").read_text(encoding="utf-8")
        self.assertIn(
            "async function onChatActionBtnClick",
            index_html,
            msg="onChatActionBtnClick uses await and must be async",
        )

    def test_inline_event_handlers_resolve_to_declared_functions(self):
        templates_dir = Path("templates")
        index_html = (templates_dir / "index.html").read_text(encoding="utf-8") + "\n" + (templates_dir / "partials" / "index_script_core.html").read_text(encoding="utf-8") + "\n" + (templates_dir / "partials" / "index_script_english_health.html").read_text(encoding="utf-8")
        ui_js = (Path("static") / "family-center-ui.js").read_text(encoding="utf-8")
        index_html += "\n" + ui_js + "\n" + (templates_dir / "tab_today.html").read_text(encoding="utf-8")
        declared = set(re.findall(r"(?:async\s+)?function\s+([A-Za-z_$][\w$]*)\s*\(", index_html))
        if "window.showTab = activateTab" in ui_js:
            declared.add("showTab")
        declared.update(re.findall(
            r"\b(?:const|let|var)\s+([A-Za-z_$][\w$]*)\s*=\s*(?:async\s*)?(?:\([^)]*\)|[A-Za-z_$][\w$]*)\s*=>",
            index_html,
        ))
        declared.update(re.findall(r"window\.([A-Za-z_$][\w$]*)\s*=\s*function\s*\(", index_html))
        ignored = {
            "if", "return", "confirm", "alert", "preventDefault", "stopPropagation",
            "closest", "querySelector", "getElementById", "setTimeout", "clearTimeout",
            "trim", "reload", "focus", "blur", "play", "pause", "append", "remove", "assign",
        }
        missing = set()
        for template_path in templates_dir.glob("*.html"):
            html = template_path.read_text(encoding="utf-8")
            for attribute in re.findall(
                r"\bon(?:click|change|input|submit|keydown|keyup|touchstart|touchmove|touchend|contextmenu|ended|error)=['\"]([^'\"]*)['\"]",
                html,
            ):
                for name in re.findall(r"\b([A-Za-z_$][\w$]*)\s*\(", attribute):
                    if name not in declared and name not in ignored:
                        missing.add((template_path.name, name))
        self.assertEqual(sorted(missing), [])

    def test_css_custom_properties_are_defined_or_have_fallbacks(self):
        templates_dir = Path("templates")
        all_html = "\n".join(
            path.read_text(encoding="utf-8") for path in templates_dir.glob("*.html")
        )
        index_html = (templates_dir / "index.html").read_text(encoding="utf-8") + "\n" + (templates_dir / "partials" / "index_script_core.html").read_text(encoding="utf-8") + "\n" + (templates_dir / "partials" / "index_script_english_health.html").read_text(encoding="utf-8")
        css_source = (Path("static") / "family-center-inline.css").read_text(encoding="utf-8")
        defined = set(re.findall(r"--([\w-]+)\s*:", css_source))
        missing = []
        for match in re.finditer(r"var\(--([\w-]+)(\s*,[^)]*)?\)", all_html):
            name, fallback = match.groups()
            if name not in defined and not fallback:
                missing.append(name)
        self.assertEqual(sorted(set(missing)), [])


    def test_logout_is_post_only_and_clears_session_cookie(self):
        client = TestClient(app)
        get_response = client.get("/logout", follow_redirects=False)
        self.assertEqual(get_response.status_code, 405)
        post_response = client.post("/logout", follow_redirects=False)
        self.assertEqual(post_response.status_code, 303)
        cookie_header = post_response.headers.get("set-cookie", "")
        self.assertIn("user_id=", cookie_header)
        self.assertIn("Max-Age=0", cookie_header)
