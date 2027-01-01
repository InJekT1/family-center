import unittest
from datetime import date, timedelta
from pathlib import Path

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.v2.core.config import Settings
from app.v2.core.database import Base, build_engine, build_session_factory
from app.v2.core.passwords import hash_password
from app.v2.main import create_app
from app.v2.modules.family.models import Family
from app.v2.modules.identity.models import User
from tests.v2_asset_helpers import read_v2_template


class V2RecipesMealsApiTests(unittest.TestCase):
    def setUp(self):
        self.engine = build_engine("sqlite://")
        Base.metadata.create_all(self.engine)
        self.factory = build_session_factory(self.engine)
        with Session(self.engine) as db:
            family = Family(name="Семья А", invite_code="recipes-family-a")
            other = Family(name="Семья Б", invite_code="recipes-family-b")
            db.add_all([family, other])
            db.flush()
            self.family_id = family.id
            self.other_family_id = other.id
            db.add_all([
                User(
                    id=1, username="cook", display_name="Повар",
                    hashed_password=hash_password("family password"), family_id=family.id,
                ),
                User(
                    id=2, username="spouse", display_name="Супруг",
                    hashed_password=hash_password("family password"), family_id=family.id,
                ),
                User(
                    id=3, username="outsider", display_name="Другой",
                    hashed_password=hash_password("family password"), family_id=other.id,
                ),
                User(
                    id=4, username="solo-cook", display_name="Личный повар",
                    hashed_password=hash_password("family password"), family_id=None,
                ),
                User(
                    id=5, username="solo-other", display_name="Другой личный повар",
                    hashed_password=hash_password("family password"), family_id=None,
                ),
            ])
            db.commit()
        settings = Settings(
            session_secret="recipes-test-secret-more-than-32-bytes",
            database_url="sqlite://",
            cookie_secure=False,
        )
        self.app = create_app(settings, session_factory=self.factory)
        self.client = TestClient(self.app)
        self.csrf = self.login(self.client, "cook")

    def login(self, client, username):
        csrf = client.get("/api/v2/auth/csrf").json()["csrf_token"]
        response = client.post(
            "/api/v2/auth/login",
            json={"username": username, "password": "family password"},
            headers={"x-csrf-token": csrf},
        )
        self.assertEqual(response.status_code, 200)
        return csrf

    def tearDown(self):
        self.client.close()
        self.engine.dispose()

    def headers(self, csrf=None):
        return {"x-csrf-token": csrf or self.csrf}

    def create_recipe(self, **overrides):
        payload = {
            "category": "Завтраки",
            "title": "Сырники",
            "ingredients": "Творог, яйцо, мука",
            "instructions": "Смешать и обжарить",
            "is_shared": True,
        }
        payload.update(overrides)
        response = self.client.post(
            "/api/v2/recipes", json=payload, headers=self.headers()
        )
        self.assertEqual(response.status_code, 201)
        return response.json()


    def test_standalone_user_can_create_private_recipes_and_add_ingredients_to_personal_list(self):
        solo = TestClient(self.app)
        try:
            csrf = self.login(solo, "solo-cook")
            headers = self.headers(csrf)
            created = solo.post("/api/v2/recipes", json={
                "category": "Завтраки", "title": "Омлет",
                "ingredients": "Молоко, яйца, сыр",
                "instructions": "Смешать и приготовить", "is_shared": False,
            }, headers=headers)
            self.assertEqual(created.status_code, 201, created.text)
            recipe = created.json()
            self.assertIsNone(recipe.get("family_id"))
            self.assertFalse(recipe["is_shared"])

            listed = solo.get("/api/v2/recipes")
            self.assertEqual([item["id"] for item in listed.json()["recipes"]], [recipe["id"]])
            added = solo.post(f"/api/v2/recipes/{recipe['id']}/add-to-shopping",
                json={"store_name": "Магнит"}, headers=headers)
            self.assertEqual(added.status_code, 200, added.text)
            self.assertEqual(added.json()["created_count"], 3)
            items = solo.get("/api/v2/shopping/items?include_purchased=false").json()["items"]
            self.assertEqual({item["title"] for item in items}, {"Молоко", "яйца", "сыр"})
            self.assertIn("Магнит", {
                store["store_name"] for store in solo.get("/api/v2/shopping/items/stores").json()["items"]
            })

            family_user = TestClient(self.app)
            try:
                family_csrf = self.login(family_user, "outsider")
                self.assertEqual(family_user.get("/api/v2/recipes").json()["recipes"], [])
                self.assertEqual(family_user.get("/api/v2/shopping/items").json()["items"], [])
                self.assertEqual(family_user.post(
                    f"/api/v2/recipes/{recipe['id']}/add-to-shopping",
                    json={}, headers={"x-csrf-token": family_csrf},
                ).status_code, 404)
            finally:
                family_user.close()
        finally:
            solo.close()

    def test_standalone_user_can_save_personal_weekly_and_dated_meals(self):
        solo = TestClient(self.app)
        other = TestClient(self.app)
        try:
            csrf = self.login(solo, "solo-cook")
            other_csrf = self.login(other, "solo-other")
            headers = {"x-csrf-token": csrf}
            created = solo.post("/api/v2/recipes", json={
                "category": "Обеды", "title": "Личный суп",
                "ingredients": "Морковь, картофель, вода",
                "instructions": "Сварить", "is_shared": False,
            }, headers=headers)
            self.assertEqual(created.status_code, 201, created.text)
            recipe_id = created.json()["id"]

            saved = solo.put("/api/v2/meals/week/1/lunch", json={
                "recipe_id": recipe_id, "custom_title": "",
            }, headers=headers)
            self.assertEqual(saved.status_code, 200, saved.text)
            self.assertEqual(saved.json()["recipe_title"], "Личный суп")
            week = solo.get("/api/v2/meals/week")
            self.assertEqual(week.status_code, 200)
            self.assertEqual(len(week.json()["items"]), 1)
            self.assertEqual(other.get("/api/v2/meals/week").json()["items"], [])

            dated = solo.put("/api/v2/meals/dated/2026-12-28/dinner", json={
                "recipe_id": recipe_id, "custom_title": "",
            }, headers=headers)
            self.assertEqual(dated.status_code, 200, dated.text)
            self.assertEqual(len(solo.get("/api/v2/meals/dated?from_date=2026-12-28&to_date=2026-12-28").json()["items"]), 1)
            self.assertEqual(other.get("/api/v2/meals/dated?from_date=2026-12-28&to_date=2026-12-28").json()["items"], [])

            exported = solo.post("/api/v2/meals/week/add-to-shopping", json={
                "selected_ingredients": ["Морковь", "картофель"], "store_name": "Личный магазин",
            }, headers=headers)
            self.assertEqual(exported.status_code, 200, exported.text)
            self.assertEqual(exported.json()["created_count"], 2)
            shopping = solo.get("/api/v2/shopping/items").json()["items"]
            self.assertEqual({item["title"] for item in shopping}, {"Морковь", "картофель"})

            with Session(self.engine) as db:
                from app.v2.modules.meals.models import WeeklyMealPlan, DatedMealPlan
                weekly_row = db.query(WeeklyMealPlan).filter_by(user_id=4, family_id=None).one()
                dated_row = db.query(DatedMealPlan).filter_by(user_id=4, family_id=None).one()
                self.assertEqual(weekly_row.recipe_id, recipe_id)
                self.assertEqual(dated_row.recipe_id, recipe_id)
        finally:
            solo.close()
            other.close()


    def test_personal_recipe_remains_available_after_user_joins_family(self):
        solo = TestClient(self.app)
        try:
            csrf = self.login(solo, "solo-cook")
            created = solo.post("/api/v2/recipes", json={
                "category": "Ужины", "title": "Личный суп",
                "ingredients": "Морковь, картофель",
                "instructions": "Сварить", "is_shared": False,
            }, headers=self.headers(csrf))
            self.assertEqual(created.status_code, 201, created.text)
            recipe_id = created.json()["id"]

            with Session(self.engine) as db:
                user = db.query(User).filter(User.username == "solo-cook").one()
                user.family_id = self.family_id
                db.commit()

            visible = solo.get("/api/v2/recipes")
            self.assertEqual(visible.status_code, 200)
            self.assertIn(recipe_id, {item["id"] for item in visible.json()["recipes"]})
            added = solo.post(f"/api/v2/recipes/{recipe_id}/add-to-shopping",
                json={}, headers=self.headers(csrf))
            self.assertEqual(added.status_code, 200, added.text)
            self.assertEqual(added.json()["created_count"], 2)
        finally:
            solo.close()

    def test_recipe_crud_and_private_visibility(self):
        recipe = self.create_recipe()
        recipe_id = recipe["id"]
        self.assertEqual(
            self.client.get("/api/v2/recipes").json()["recipes"][0]["title"],
            "Сырники",
        )
        updated = self.client.patch(
            f"/api/v2/recipes/{recipe_id}",
            json={"title": "Сырники домашние"},
            headers=self.headers(),
        )
        self.assertEqual(updated.status_code, 200)
        self.assertEqual(updated.json()["title"], "Сырники домашние")

        private = self.create_recipe(title="Личный рецепт", is_shared=False)
        spouse = TestClient(self.app)
        try:
            spouse_csrf = self.login(spouse, "spouse")
            spouse_list = spouse.get("/api/v2/recipes").json()["recipes"]
            self.assertNotIn(private["id"], {item["id"] for item in spouse_list})
            hidden = spouse.patch(
                f"/api/v2/recipes/{private['id']}",
                json={"title": "Подмена"},
                headers={"x-csrf-token": spouse_csrf},
            )
            self.assertEqual(hidden.status_code, 404)
        finally:
            spouse.close()

        deleted = self.client.delete(
            f"/api/v2/recipes/{recipe_id}", headers=self.headers()
        )
        self.assertEqual(deleted.status_code, 204)

    def test_recipe_list_uses_compact_open_action_without_inline_controls(self):
        root = Path(__file__).resolve().parents[1]
        script = (root / "static/v2/meal_renderer.js").read_text(encoding="utf-8")
        template = read_v2_template(root)
        self.assertIn('openRecipe.textContent = "Открыть"', script)
        self.assertNotIn("/duplicate", script)
        self.assertNotIn("Копировать", script)
        self.assertNotIn('ingredientSummary.textContent = "Выбрать ингредиенты"', script)
        self.assertNotIn('summary.textContent = "Изменить рецепт"', script)
        dialogs = (root / "templates/v2/partials/today_action_dialogs.html").read_text(encoding="utf-8")
        self.assertIn('id="recipe-detail-shopping"', dialogs)
        self.assertIn('id="recipe-detail-delete"', dialogs)

    def test_shared_recipe_can_be_duplicated_as_private_copy_for_current_user(self):
        source = self.create_recipe(title="Паста", ingredients="Макароны, сыр")
        recipe_id = source["id"]
        copied = self.client.post(f"/api/v2/recipes/{recipe_id}/duplicate", headers=self.headers())
        self.assertEqual(copied.status_code, 201, copied.text)
        self.assertEqual(copied.json()["title"], "Копия: Паста")
        self.assertFalse(copied.json()["is_shared"])
        self.assertEqual(copied.json()["owner_id"], 1)
        self.assertEqual(copied.json()["ingredients"], source["ingredients"])
        spouse = TestClient(self.app)
        try:
            self.login(spouse, "spouse")
            visible = spouse.get("/api/v2/recipes").json()["recipes"]
            self.assertNotIn(copied.json()["id"], {item["id"] for item in visible})
        finally:
            spouse.close()

    def test_recipe_list_searches_title_ingredients_and_category(self):
        self.create_recipe(title="Сырники", category="Завтраки", ingredients="Творог, яйцо")
        self.create_recipe(title="Овощной суп", category="Обеды", ingredients="Морковь, картофель")
        title_match = self.client.get("/api/v2/recipes?q=СЫРНИКИ")
        self.assertEqual([item["title"] for item in title_match.json()["recipes"]], ["Сырники"])
        ingredient_match = self.client.get("/api/v2/recipes?q=КАРТОФЕЛЬ")
        self.assertEqual([item["title"] for item in ingredient_match.json()["recipes"]], ["Овощной суп"])
        category_match = self.client.get("/api/v2/recipes?category=завтраки")
        self.assertEqual([item["title"] for item in category_match.json()["recipes"]], ["Сырники"])

    def test_recipe_patch_rejects_null_and_blank_required_fields(self):
        recipe = self.create_recipe()
        for field in ("category", "title", "ingredients", "instructions", "is_shared"):
            response = self.client.patch(f"/api/v2/recipes/{recipe['id']}", json={field: None}, headers=self.headers())
            self.assertEqual(response.status_code, 422, field)
        for field in ("category", "title", "ingredients"):
            response = self.client.patch(f"/api/v2/recipes/{recipe['id']}", json={field: "   "}, headers=self.headers())
            self.assertEqual(response.status_code, 422, field)
        saved = self.client.get("/api/v2/recipes").json()["recipes"][0]
        self.assertEqual(saved["title"], "Сырники")
        self.assertEqual(saved["ingredients"], "Творог, яйцо, мука")

    def test_recipe_ingredients_add_to_shopping_and_skip_duplicates(self):
        recipe = self.create_recipe(
            ingredients="Творог, яйцо\\nМука; Соль, яйцо"
        )
        self.assertEqual(recipe["owner_id"], 1)
        response = self.client.post(
            f"/api/v2/recipes/{recipe['id']}/add-to-shopping",
            json={"store_name": "Лента"},
            headers=self.headers(),
        )
        self.assertEqual(response.status_code, 200)
        result = response.json()
        self.assertEqual(result["created_count"], 4)
        self.assertEqual(result["skipped_count"], 0)
        snapshot = self.client.get("/api/v2/dashboard/snapshot").json()
        self.assertEqual(snapshot["current_user_id"], 1)

        items = self.client.get("/api/v2/shopping/items?include_purchased=false").json()["items"]
        self.assertEqual({item["title"] for item in items}, {"Творог", "яйцо", "Мука", "Соль"})
        self.assertTrue(all(item["store_name"] == "Лента" for item in items))

        again = self.client.post(
            f"/api/v2/recipes/{recipe['id']}/add-to-shopping",
            json={},
            headers=self.headers(),
        )
        self.assertEqual(again.status_code, 200)
        self.assertEqual(again.json()["created_count"], 0)
        self.assertEqual(again.json()["skipped_count"], 4)

    def test_selected_recipe_ingredients_normalize_internal_whitespace(self):
        recipe = self.create_recipe(title="Паста", ingredients="Томатная паста; Оливковое масло")
        response = self.client.post(
            f"/api/v2/recipes/{recipe['id']}/add-to-shopping",
            json={"selected_ingredients": ["  Томатная   паста  "]},
            headers=self.headers(),
        )
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(response.json()["created"], ["Томатная паста"])
        self.assertEqual(response.json()["created_count"], 1)

    def test_recipe_selected_ingredients_and_access_control(self):
        recipe = self.create_recipe(ingredients="Творог, яйцо, мука")
        selected = self.client.post(
            f"/api/v2/recipes/{recipe['id']}/add-to-shopping",
            json={"selected_ingredients": ["яйцо", "Мука"], "store_name": "Ашан"},
            headers=self.headers(),
        )
        self.assertEqual(selected.status_code, 200)
        self.assertEqual(selected.json()["created"], ["яйцо", "мука"])

        invalid = self.client.post(
            f"/api/v2/recipes/{recipe['id']}/add-to-shopping",
            json={"selected_ingredients": ["Икра"]},
            headers=self.headers(),
        )
        self.assertEqual(invalid.status_code, 422)

        private = self.create_recipe(
            title="Личный рецепт", ingredients="Секретный продукт", is_shared=False
        )
        spouse = TestClient(self.app)
        outsider = TestClient(self.app)
        try:
            spouse_csrf = self.login(spouse, "spouse")
            hidden_private = spouse.post(
                f"/api/v2/recipes/{private['id']}/add-to-shopping",
                json={}, headers={"x-csrf-token": spouse_csrf},
            )
            self.assertEqual(hidden_private.status_code, 404)

            outsider_csrf = self.login(outsider, "outsider")
            hidden_foreign = outsider.post(
                f"/api/v2/recipes/{recipe['id']}/add-to-shopping",
                json={}, headers={"x-csrf-token": outsider_csrf},
            )
            self.assertEqual(hidden_foreign.status_code, 404)
        finally:
            spouse.close()
            outsider.close()

    def test_weekly_and_dated_meals_and_ingredient_summary(self):
        recipe = self.create_recipe()
        weekly = self.client.put(
            "/api/v2/meals/week/0/breakfast",
            json={"recipe_id": recipe["id"]},
            headers=self.headers(),
        )
        self.assertEqual(weekly.status_code, 200)
        self.assertEqual(weekly.json()["recipe_title"], "Сырники")

        week = self.client.get("/api/v2/meals/week").json()
        self.assertEqual(len(week["items"]), 1)
        self.assertEqual(week["ingredients"], ["Творог", "яйцо", "мука"])

        dated = self.client.put(
            "/api/v2/meals/dated/2026-12-24/dinner",
            json={"custom_title": "Запечённая рыба"},
            headers=self.headers(),
        )
        self.assertEqual(dated.status_code, 200)
        found = self.client.get(
            "/api/v2/meals/dated?from_date=2026-12-24&to_date=2026-12-24"
        ).json()["items"]
        self.assertEqual(found[0]["custom_title"], "Запечённая рыба")
        removed = self.client.delete(
            "/api/v2/meals/dated/2026-12-24/dinner", headers=self.headers()
        )
        self.assertEqual(removed.status_code, 204)

    def test_dated_ingredients_aggregate_range_and_deduplicate_case_insensitively(self):
        first = self.create_recipe(title="Завтрак", ingredients="Молоко; Соль, сахар")
        second = self.create_recipe(title="Ужин", ingredients="молоко\\nПерец; САХАР")
        for day, recipe in (
            ("2026-12-24", first), ("2026-12-25", second),
        ):
            response = self.client.put(
                f"/api/v2/meals/dated/{day}/dinner",
                json={"recipe_id": recipe["id"]}, headers=self.headers(),
            )
            self.assertEqual(response.status_code, 200, response.text)
        result = self.client.get(
            "/api/v2/meals/dated/ingredients?from_date=2026-12-24&to_date=2026-12-25"
        )
        self.assertEqual(result.status_code, 200)
        self.assertEqual(result.json()["items"], ["Молоко", "Соль", "сахар", "Перец"])
        invalid = self.client.get(
            "/api/v2/meals/dated/ingredients?from_date=2026-12-25&to_date=2026-12-24"
        )
        self.assertEqual(invalid.status_code, 422)

    def test_recipe_can_be_assigned_to_holiday_table_on_specific_date(self):
        recipe = self.create_recipe(title="Праздничный торт")
        response = self.client.put(
            "/api/v2/meals/dated/2027-01-01/holiday",
            json={"recipe_id": recipe["id"], "custom_title": ""},
            headers=self.headers(),
        )
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(response.json()["meal_type"], "holiday")
        self.assertEqual(response.json()["recipe_title"], "Праздничный торт")
        listed = self.client.get(
            "/api/v2/meals/dated?from_date=2027-01-01&to_date=2027-01-01"
        )
        self.assertEqual(listed.status_code, 200)
        self.assertEqual(listed.json()["items"][0]["meal_type"], "holiday")
        removed = self.client.delete(
            "/api/v2/meals/dated/2027-01-01/holiday", headers=self.headers()
        )
        self.assertEqual(removed.status_code, 204)

    def test_dated_menu_can_add_unique_ingredients_to_shopping(self):
        first = self.create_recipe(title="Завтрак", ingredients="Молоко; Соль, сахар")
        second = self.create_recipe(title="Ужин", ingredients="молоко\\nПерец; САХАР")
        for day, recipe in (("2026-12-24", first), ("2026-12-25", second)):
            response = self.client.put(
                f"/api/v2/meals/dated/{day}/dinner",
                json={"recipe_id": recipe["id"]}, headers=self.headers(),
            )
            self.assertEqual(response.status_code, 200, response.text)
        existing = self.client.post(
            "/api/v2/shopping/items", json={"title": "соль", "store_name": "Старый магазин"},
            headers=self.headers(),
        )
        self.assertEqual(existing.status_code, 201)
        added = self.client.post(
            "/api/v2/meals/dated/add-to-shopping",
            json={"from_date": "2026-12-24", "to_date": "2026-12-25", "store_name": "Лента"},
            headers=self.headers(),
        )
        self.assertEqual(added.status_code, 200)
        self.assertEqual(added.json()["created"], ["Молоко", "сахар", "Перец"])
        self.assertEqual(added.json()["skipped_duplicates"], ["Соль"])
        items = self.client.get("/api/v2/shopping/items?include_purchased=false").json()["items"]
        self.assertEqual(len(items), 4)
        self.assertEqual(
            {item["store_name"] for item in items if item["title"].casefold() != "соль"},
            {"Лента"},
        )
        extra = self.create_recipe(title="Печенье", ingredients="Корица")
        self.client.put(
            "/api/v2/meals/dated/2026-12-26/dinner",
            json={"recipe_id": extra["id"]}, headers=self.headers(),
        )
        partial = self.client.post(
            "/api/v2/meals/dated/add-to-shopping",
            json={"from_date": "2026-12-26", "to_date": "2026-12-26",
                  "store_name": "Ашан", "selected_ingredients": ["Корица"]},
            headers=self.headers(),
        )
        self.assertEqual(partial.status_code, 200, partial.text)
        self.assertEqual(partial.json()["created"], ["Корица"])
        invalid_selection = self.client.post(
            "/api/v2/meals/dated/add-to-shopping",
            json={"from_date": "2026-12-26", "to_date": "2026-12-26",
                  "selected_ingredients": ["Не из меню"]},
            headers=self.headers(),
        )
        self.assertEqual(invalid_selection.status_code, 422)
        invalid = self.client.post(
            "/api/v2/meals/dated/add-to-shopping",
            json={"from_date": "2026-12-26", "to_date": "2026-12-25"},
            headers=self.headers(),
        )
        self.assertEqual(invalid.status_code, 422)

    def test_weekly_menu_can_add_unique_ingredients_to_shopping(self):
        first = self.create_recipe(title="Завтрак", ingredients="Молоко; Соль, сахар")
        second = self.create_recipe(title="Ужин", ingredients="молоко\\nПерец; САХАР")
        for day, recipe in ((0, first), (1, second)):
            response = self.client.put(
                f"/api/v2/meals/week/{day}/dinner",
                json={"recipe_id": recipe["id"]}, headers=self.headers(),
            )
            self.assertEqual(response.status_code, 200, response.text)
        existing = self.client.post(
            "/api/v2/shopping/items", json={"title": "соль", "store_name": "Старый магазин"},
            headers=self.headers(),
        )
        self.assertEqual(existing.status_code, 201)
        added = self.client.post(
            "/api/v2/meals/week/add-to-shopping",
            json={"store_name": "Лента"}, headers=self.headers(),
        )
        self.assertEqual(added.status_code, 200)
        self.assertEqual(added.json()["created"], ["Молоко", "сахар", "Перец"])
        self.assertEqual(added.json()["skipped_duplicates"], ["Соль"])
        items = self.client.get("/api/v2/shopping/items?include_purchased=false").json()["items"]
        self.assertEqual(len(items), 4)
        self.assertEqual(
            {item["store_name"] for item in items if item["title"].casefold() != "соль"},
            {"Лента"},
        )
        repeated = self.client.post(
            "/api/v2/meals/week/add-to-shopping", json={}, headers=self.headers(),
        )
        self.assertEqual(repeated.status_code, 200)
        self.assertEqual(repeated.json()["created_count"], 0)
        self.assertEqual(repeated.json()["skipped_count"], 4)

    def test_weekly_ingredients_support_semicolon_and_case_insensitive_deduplication(self):
        first = self.create_recipe(title="Первое блюдо", ingredients="Молоко; Соль, сахар")
        second = self.create_recipe(title="Второе блюдо", ingredients="молоко\\nПерец; САХАР")
        for day, recipe in ((0, first), (1, second)):
            response = self.client.put(
                f"/api/v2/meals/week/{day}/breakfast",
                json={"recipe_id": recipe["id"]}, headers=self.headers(),
            )
            self.assertEqual(response.status_code, 200, response.text)
        ingredients = self.client.get("/api/v2/meals/week").json()["ingredients"]
        self.assertEqual(ingredients, ["Молоко", "Соль", "сахар", "Перец"])

    def test_menu_to_shopping_purchase_and_history_lifecycle(self):
        recipe = self.create_recipe(title="Семейный ужин", ingredients="Рис; Овощи")
        saved = self.client.put(
            "/api/v2/meals/week/2/dinner",
            json={"recipe_id": recipe["id"]}, headers=self.headers(),
        )
        self.assertEqual(saved.status_code, 200, saved.text)

        added = self.client.post(
            "/api/v2/meals/week/add-to-shopping",
            json={"store_name": "Лента"}, headers=self.headers(),
        )
        self.assertEqual(added.status_code, 200, added.text)
        self.assertEqual(added.json()["created_count"], 2)
        items = self.client.get("/api/v2/shopping/items?include_purchased=false").json()["items"]
        rice = next(item for item in items if item["title"] == "Рис")
        purchased = self.client.patch(
            f"/api/v2/shopping/items/{rice['id']}",
            json={"is_purchased": True}, headers=self.headers(),
        )
        self.assertTrue(purchased.json()["is_purchased"])

        history = self.client.get("/api/v2/shopping/items/history")
        self.assertEqual(history.status_code, 200)
        self.assertEqual(history.json()["total"], 1)
        self.assertEqual(history.json()["items"][0]["title"], "Рис")

        restored = self.client.patch(
            f"/api/v2/shopping/items/{rice['id']}",
            json={"is_purchased": False}, headers=self.headers(),
        )
        self.assertFalse(restored.json()["is_purchased"])
        self.assertEqual(self.client.get("/api/v2/shopping/items/history").json()["total"], 0)

        repurchased = self.client.patch(
            f"/api/v2/shopping/items/{rice['id']}",
            json={"is_purchased": True}, headers=self.headers(),
        )
        self.assertTrue(repurchased.json()["is_purchased"])
        self.assertEqual(self.client.get("/api/v2/shopping/items/history").json()["total"], 1)

        repeated = self.client.post(
            "/api/v2/meals/week/add-to-shopping",
            json={"store_name": "Ашан"}, headers=self.headers(),
        )
        self.assertEqual(repeated.status_code, 200, repeated.text)
        self.assertEqual(repeated.json()["created"], ["Рис"])
        pending = self.client.get("/api/v2/shopping/items?include_purchased=false").json()["items"]
        self.assertEqual({item["title"] for item in pending}, {"Овощи", "Рис"})
        self.assertEqual(self.client.get("/api/v2/shopping/items/history").json()["total"], 1)

    def test_rejects_foreign_recipe_and_invalid_slots(self):
        foreign_recipe = self.client.post(
            "/api/v2/recipes",
            json={
                "category": "Тест", "title": "Чужой рецепт",
                "ingredients": "Ингредиент", "is_shared": True,
            },
            headers=self.headers(),
        ).json()
        with Session(self.engine) as db:
            from app.v2.modules.recipes.models import Recipe
            db.query(Recipe).filter(Recipe.id == foreign_recipe["id"]).update(
                {"family_id": self.other_family_id}
            )
            db.commit()
        response = self.client.put(
            "/api/v2/meals/week/0/breakfast",
            json={"recipe_id": foreign_recipe["id"]},
            headers=self.headers(),
        )
        self.assertEqual(response.status_code, 422)
        invalid_day = self.client.put(
            "/api/v2/meals/week/7/breakfast",
            json={"custom_title": "Завтрак"},
            headers=self.headers(),
        )
        self.assertEqual(invalid_day.status_code, 422)
        invalid_range = self.client.get(
            "/api/v2/meals/dated?from_date=2026-12-01&to_date=2028-01-01"
        )
        self.assertEqual(invalid_range.status_code, 422)


    def test_recipe_cooking_steps_persist_per_user_and_reset_when_instructions_change(self):
        root = Path(__file__).resolve().parents[1]
        script = "\n".join(path.read_text(encoding="utf-8") for path in sorted((root / "static/v2").glob("*.js")))
        self.assertIn('fc-v2-recipe-step-progress:', script)
        self.assertIn('snapshot.current_user_id', script)
        self.assertIn('signature: progressSignature', script)
        self.assertIn('savedProgress.signature === progressSignature', script)
        self.assertIn('window.localStorage.setItem(progressKey', script)
        self.assertIn('card.setAttribute("aria-pressed", String(nextDone))', script)

    def test_weekly_menu_copy_confirmation_uses_created_count(self):
        root = Path(__file__).resolve().parents[1]
        script = "\n".join(path.read_text(encoding="utf-8") for path in sorted((root / "static/v2").glob("*.js")))
        self.assertIn("result.created_count", script)
        self.assertNotIn("result.copied_count", script)

    def test_weekly_menu_copy_rejects_invalid_day_ranges(self):
        for days in (0, 32, -1):
            response = self.client.post(
                "/api/v2/meals/week/copy-to-dated",
                json={"from_date": "2026-12-21", "days": days},
                headers=self.headers(),
            )
            self.assertEqual(response.status_code, 422, str(days))

    def test_weekly_template_applies_to_dates_without_overwriting_existing_meals(self):
        recipe = self.create_recipe(title="Овсянка")
        weekly = self.client.put(
            f"/api/v2/meals/week/0/breakfast",
            json={"recipe_id": recipe["id"]}, headers=self.headers(),
        )
        self.assertEqual(weekly.status_code, 200)
        existing = self.client.put(
            "/api/v2/meals/dated/2026-12-21/breakfast",
            json={"custom_title": "Уже запланировано"}, headers=self.headers(),
        )
        self.assertEqual(existing.status_code, 200)

        applied = self.client.post(
            "/api/v2/meals/week/copy-to-dated",
            json={"from_date": "2026-12-21", "days": 7},
            headers=self.headers(),
        )
        self.assertEqual(applied.status_code, 200, applied.text)
        self.assertEqual(applied.json()["created_count"], 0)
        self.assertEqual(applied.json()["skipped_count"], 1)
        saved = self.client.get(
            "/api/v2/meals/dated?from_date=2026-12-21&to_date=2026-12-21"
        ).json()["items"]
        self.assertEqual(saved[0]["custom_title"], "Уже запланировано")

        replaced = self.client.post(
            "/api/v2/meals/week/copy-to-dated",
            json={"from_date": "2026-12-21", "days": 7, "replace_existing": True},
            headers=self.headers(),
        )
        self.assertEqual(replaced.status_code, 200, replaced.text)
        self.assertEqual(replaced.json()["created_count"], 1)
        saved = self.client.get(
            "/api/v2/meals/dated?from_date=2026-12-21&to_date=2026-12-21"
        ).json()["items"]
        self.assertEqual(saved[0]["recipe_title"], "Овсянка")


    def test_weekly_menu_slot_can_be_cleared_without_affecting_other_days(self):
        recipe = self.create_recipe()
        for day in (0, 1):
            saved = self.client.put(f"/api/v2/meals/week/{day}/breakfast",
                                    json={"recipe_id": recipe["id"]}, headers=self.headers())
            self.assertEqual(saved.status_code, 200)
        removed = self.client.delete("/api/v2/meals/week/0/breakfast", headers=self.headers())
        self.assertEqual(removed.status_code, 204)
        slots = self.client.get("/api/v2/meals/week").json()["items"]
        self.assertEqual([(item["day_index"], item["meal_type"]) for item in slots], [(1, "breakfast")])
        self.assertEqual(self.client.delete("/api/v2/meals/week/0/breakfast", headers=self.headers()).status_code, 404)
        self.assertEqual(self.client.delete("/api/v2/meals/week/7/breakfast", headers=self.headers()).status_code, 422)


    def test_weekly_menu_adds_only_selected_ingredients(self):
        recipe = self.create_recipe(ingredients="Творог, яйцо, мука")
        self.client.put(
            "/api/v2/meals/week/0/breakfast",
            json={"recipe_id": recipe["id"]}, headers=self.headers(),
        )
        selected = self.client.post(
            "/api/v2/meals/week/add-to-shopping",
            json={"store_name": "Ашан", "selected_ingredients": ["яйцо", "Мука"]},
            headers=self.headers(),
        )
        self.assertEqual(selected.status_code, 200, selected.text)
        self.assertEqual(set(selected.json()["created"]), {"яйцо", "мука"})
        active = self.client.get("/api/v2/shopping/items?include_purchased=false").json()["items"]
        self.assertEqual({item["title"] for item in active}, {"яйцо", "мука"})
        invalid = self.client.post(
            "/api/v2/meals/week/add-to-shopping",
            json={"selected_ingredients": ["Икра"]}, headers=self.headers(),
        )
        self.assertEqual(invalid.status_code, 422)



    def test_dashboard_snapshot_includes_meals_scheduled_more_than_30_days_ahead(self):
        recipe = self.create_recipe(title="Праздничный пирог")
        plan_date = date.today() + timedelta(days=60)
        saved = self.client.put(
            f"/api/v2/meals/dated/{plan_date.isoformat()}/holiday",
            json={"recipe_id": recipe["id"], "custom_title": ""},
            headers=self.headers(),
        )
        self.assertEqual(saved.status_code, 200, saved.text)

        snapshot = self.client.get("/api/v2/dashboard/snapshot")
        self.assertEqual(snapshot.status_code, 200, snapshot.text)
        dated = snapshot.json()["meals"]["dated"]
        self.assertIn(
            (plan_date.isoformat(), "Праздничный пирог", "holiday"),
            {(item["plan_date"], item["recipe_title"], item["meal_type"]) for item in dated},
        )
        self.assertFalse(any(item["kind"] == "meal" for item in snapshot.json()["priority_items"]))

    def test_recipe_categories_are_persistent_and_shared_with_family(self):
        listed = self.client.get("/api/v2/recipes/categories")
        self.assertEqual(listed.status_code, 200, listed.text)
        self.assertIn("Завтраки", listed.json()["categories"])

        created = self.client.post(
            "/api/v2/recipes/categories",
            json={"name": "Домашние супы"},
            headers=self.headers(),
        )
        self.assertEqual(created.status_code, 201, created.text)
        duplicate = self.client.post(
            "/api/v2/recipes/categories",
            json={"name": "  Домашние   супы "},
            headers=self.headers(),
        )
        self.assertEqual(duplicate.status_code, 409, duplicate.text)
        duplicate_rename = self.client.patch(
            "/api/v2/recipes/categories/Домашние%20супы",
            json={"name": "Салаты"}, headers=self.headers(),
        )
        self.assertEqual(duplicate_rename.status_code, 409, duplicate_rename.text)
        spouse = TestClient(self.app)
        try:
            self.login(spouse, "spouse")
            self.assertIn("Домашние супы", spouse.get("/api/v2/recipes/categories").json()["categories"])
        finally:
            spouse.close()

        recipe = self.create_recipe(category="Домашние супы", title="Борщ")
        renamed = self.client.patch(
            "/api/v2/recipes/categories/Домашние%20супы",
            json={"name": "Супы семьи"}, headers=self.headers(),
        )
        self.assertEqual(renamed.status_code, 200, renamed.text)
        self.assertIn("Супы семьи", renamed.json()["categories"])
        saved_recipe = self.client.get("/api/v2/recipes").json()["recipes"]
        self.assertEqual(next(item for item in saved_recipe if item["id"] == recipe["id"])["category"], "Супы семьи")

        deleted = self.client.delete("/api/v2/recipes/categories/Супы%20семьи", headers=self.headers())
        self.assertEqual(deleted.status_code, 204)
        self.assertNotIn("Супы семьи", self.client.get("/api/v2/recipes/categories").json()["categories"])
        saved_recipe = self.client.get("/api/v2/recipes").json()["recipes"]
        self.assertEqual(next(item for item in saved_recipe if item["id"] == recipe["id"])["category"], "Другое")

    def test_recipe_categories_reject_deleting_the_last_category(self):
        categories = self.client.get("/api/v2/recipes/categories").json()["categories"]
        for name in categories[1:]:
            response = self.client.delete(
                f"/api/v2/recipes/categories/{name}", headers=self.headers()
            )
            self.assertEqual(response.status_code, 204, response.text)

        remaining = self.client.get("/api/v2/recipes/categories").json()["categories"]
        self.assertEqual(len(remaining), 1)
        rejected = self.client.delete(
            f"/api/v2/recipes/categories/{remaining[0]}", headers=self.headers()
        )
        self.assertEqual(rejected.status_code, 409, rejected.text)
        self.assertEqual(
            self.client.get("/api/v2/recipes/categories").json()["categories"],
            remaining,
        )

    def test_recipe_categories_are_isolated_between_families_and_personal_users(self):
        created = self.client.post(
            "/api/v2/recipes/categories", json={"name": "Только семья А"}, headers=self.headers()
        )
        self.assertEqual(created.status_code, 201)
        outsider = TestClient(self.app)
        solo = TestClient(self.app)
        another_solo = TestClient(self.app)
        try:
            self.login(outsider, "outsider")
            self.assertNotIn("Только семья А", outsider.get("/api/v2/recipes/categories").json()["categories"])
            solo_csrf = self.login(solo, "solo-cook")
            self.assertNotIn("Только семья А", solo.get("/api/v2/recipes/categories").json()["categories"])
            response = solo.post("/api/v2/recipes/categories", json={"name": "Личная"}, headers={"x-csrf-token": solo_csrf})
            self.assertEqual(response.status_code, 201, response.text)
            self.login(another_solo, "solo-other")
            self.assertNotIn("Личная", another_solo.get("/api/v2/recipes/categories").json()["categories"])
        finally:
            outsider.close()
            solo.close()
            another_solo.close()


    def test_new_recipes_are_private_by_default_for_family_and_standalone_users(self):
        family_created = self.client.post("/api/v2/recipes", json={
            "category": "Завтраки", "title": "Личный семейный рецепт",
            "ingredients": "Яйцо, молоко",
        }, headers=self.headers())
        self.assertEqual(family_created.status_code, 201, family_created.text)
        self.assertFalse(family_created.json()["is_shared"])

        spouse = TestClient(self.app)
        solo = TestClient(self.app)
        outsider = TestClient(self.app)
        try:
            spouse_csrf = self.login(spouse, "spouse")
            solo_csrf = self.login(solo, "solo-cook")
            outsider_csrf = self.login(outsider, "outsider")

            self.assertEqual(spouse.get("/api/v2/recipes").json()["recipes"], [])
            self.assertEqual(outsider.get("/api/v2/recipes").json()["recipes"], [])

            personal_created = solo.post("/api/v2/recipes", json={
                "category": "Завтраки", "title": "Омлет без флага",
                "ingredients": "Яйца",
            }, headers={"x-csrf-token": solo_csrf})
            self.assertEqual(personal_created.status_code, 201, personal_created.text)
            self.assertFalse(personal_created.json()["is_shared"])
            self.assertEqual(
                [item["id"] for item in solo.get("/api/v2/recipes").json()["recipes"]],
                [personal_created.json()["id"]],
            )
        finally:
            spouse.close()
            solo.close()
            outsider.close()


if __name__ == "__main__":
    unittest.main()
