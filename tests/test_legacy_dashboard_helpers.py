import unittest
from datetime import date
from types import SimpleNamespace

from app.legacy_dashboard_helpers import (
    build_birthday_list,
    build_dated_meal_plans,
    build_weekly_meal_data,
    group_shopping_by_store,
    group_visible_recipes,
    serialize_purchase_receipts,
)


def visible(item, user_id):
    return getattr(item, "visible_to", user_id) == user_id


class LegacyDashboardHelpersTests(unittest.TestCase):
    def test_shopping_groups_include_default_store(self):
        items = [
            SimpleNamespace(store_name="Лента", title="Молоко"),
            SimpleNamespace(store_name="", title="Хлеб"),
            SimpleNamespace(store_name="Лента", title="Яйца"),
        ]
        grouped = group_shopping_by_store(items)
        self.assertEqual([x.title for x in grouped["Лента"]], ["Молоко", "Яйца"])
        self.assertEqual([x.title for x in grouped["Любой"]], ["Хлеб"])

    def test_private_recipes_are_filtered_before_grouping(self):
        recipes = [
            SimpleNamespace(category="Завтраки", title="Омлет", visible_to=7),
            SimpleNamespace(category="Завтраки", title="Личный рецепт", visible_to=8),
        ]
        grouped = group_visible_recipes(recipes, 7, visible)
        self.assertEqual([r.title for r in grouped["Завтраки"]], ["Омлет"])

    def test_receipts_group_items_and_ignore_invalid_json(self):
        receipts = [
            SimpleNamespace(
                items_json='[{"store":"Ашан","title":"Рис"},{"title":"Хлеб"}, null]',
                created_at="now", total_amount=100, fund_type="food",
            ),
            SimpleNamespace(
                items_json="{broken", created_at="then",
                total_amount=0, fund_type="other",
            ),
        ]
        result = serialize_purchase_receipts(receipts)
        self.assertEqual(len(result), 2)
        self.assertEqual(len(result[0]["grouped_items"]["Ашан"]), 1)
        self.assertEqual(len(result[0]["grouped_items"]["Любой"]), 1)
        self.assertEqual(result[1]["grouped_items"], {})

    def test_weekly_and_dated_meals_keep_only_visible_recipe(self):
        recipe = SimpleNamespace(
            id=3, title="Сырники", ingredients="Творог, яйцо\\nМука",
            visible_to=7,
        )
        hidden = SimpleNamespace(
            id=4, title="Private", ingredients="Secret", visible_to=8,
        )
        rows = [
            SimpleNamespace(day_index=0, meal_type="breakfast", recipe_id=3, custom_title=""),
            SimpleNamespace(day_index=1, meal_type="lunch", recipe_id=4, custom_title=""),
            SimpleNamespace(day_index=2, meal_type="dinner", recipe_id=None, custom_title="Суп"),
        ]
        plan, ingredients, recipe_map = build_weekly_meal_data(
            rows, [recipe, hidden], 7, visible
        )
        self.assertEqual(plan[(0, "breakfast")], "Сырники")
        self.assertEqual(plan[(1, "lunch")], None) if (1, "lunch") in plan else None
        self.assertEqual(plan[(2, "dinner")], "Суп")
        self.assertEqual(ingredients, ["Творог", "яйцо", "Мука"])
        dated = build_dated_meal_plans(rows, recipe_map)
        self.assertEqual([x["title"] for x in dated], ["Сырники", "Блюдо не указано", "Суп"])

    def test_birthdays_sort_and_handle_february_29(self):
        birthdays = [
            SimpleNamespace(birth_date="1990-12-25", visible_to=7, name="Winter"),
            SimpleNamespace(birth_date="2000-02-29", visible_to=7, name="Leap"),
            SimpleNamespace(birth_date="bad-date", visible_to=7, name="Invalid"),
            SimpleNamespace(birth_date="1990-12-20", visible_to=8, name="Private"),
        ]
        result = build_birthday_list(birthdays, 7, visible, date(2027, 2, 1))
        self.assertEqual([x["obj"].name for x in result], ["Leap", "Winter", "Invalid"])
        self.assertEqual(result[0]["days_left"], 27)
        self.assertEqual(result[0]["turning_age"], 27)
        self.assertEqual(result[-1]["days_left"], 999)


if __name__ == "__main__":
    unittest.main()
