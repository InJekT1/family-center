"""Pure data assembly helpers for the legacy home/dashboard route.

These functions intentionally accept already-loaded rows and authorization
callbacks. They do not issue database queries or mutate persisted records.
"""
import json
from datetime import date, datetime


def group_shopping_by_store(items):
    grouped = {}
    for item in items:
        grouped.setdefault(item.store_name or "Любой", []).append(item)
    return grouped


def group_visible_recipes(recipes, user_id, can_user_see):
    grouped = {}
    for recipe in recipes:
        if can_user_see(recipe, user_id):
            grouped.setdefault(recipe.category, []).append(recipe)
    return grouped


def serialize_purchase_receipts(receipts):
    result = []
    for receipt in receipts:
        try:
            items = json.loads(receipt.items_json or "[]")
        except (TypeError, ValueError):
            items = []
        grouped = {}
        for item in items:
            if not isinstance(item, dict):
                continue
            grouped.setdefault(item.get("store", "Любой"), []).append(item)
        result.append({
            "created_at": receipt.created_at,
            "total_amount": receipt.total_amount,
            "fund_type": receipt.fund_type,
            "grouped_items": grouped,
        })
    return result


def build_weekly_meal_data(meal_rows, recipes, user_id, can_user_see):
    recipe_map = {
        recipe.id: recipe for recipe in recipes
        if can_user_see(recipe, user_id)
    }
    plan = {}
    ingredients = []
    for meal in meal_rows:
        recipe = recipe_map.get(meal.recipe_id) if meal.recipe_id else None
        if recipe:
            plan[(meal.day_index, meal.meal_type)] = recipe.title
            for part in recipe.ingredients.replace("\\n", ",").replace("\n", ",").split(","):
                clean = part.strip()
                if clean and clean not in ingredients:
                    ingredients.append(clean)
        elif meal.custom_title:
            plan[(meal.day_index, meal.meal_type)] = meal.custom_title
    return plan, ingredients, recipe_map


def build_dated_meal_plans(meal_rows, recipe_map):
    result = []
    for meal in meal_rows:
        recipe = recipe_map.get(meal.recipe_id) if meal.recipe_id else None
        result.append({
            "obj": meal,
            "title": recipe.title if recipe else (meal.custom_title or "Блюдо не указано"),
        })
    return result


def build_birthday_list(birthdays, user_id, can_user_see, today):
    result = []
    for birthday in birthdays:
        if not can_user_see(birthday, user_id):
            continue
        try:
            birth_date = datetime.strptime(birthday.birth_date, "%Y-%m-%d").date()

            def birthday_in_year(year):
                try:
                    return birth_date.replace(year=year)
                except ValueError:
                    return date(year, 2, 28)

            next_birthday = birthday_in_year(today.year)
            if next_birthday < today:
                next_birthday = birthday_in_year(today.year + 1)
            days_left = (next_birthday - today).days
            turning_age = next_birthday.year - birth_date.year
        except (TypeError, ValueError):
            days_left = 999
            turning_age = 0
        result.append({
            "obj": birthday,
            "days_left": days_left,
            "turning_age": turning_age,
        })
    result.sort(key=lambda item: item["days_left"])
    return result
