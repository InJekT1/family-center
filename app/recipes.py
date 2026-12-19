"""Shared parsing, aggregation, and cost estimation for recipe ingredients.

This module is intentionally independent from FastAPI, SQLAlchemy, and application
state so shopping and recipe workflows can reuse the same deterministic helpers.
"""
import math
import re

_RECIPE_UNITS = {
    "г": ("mass", 1.0, "г"), "гр": ("mass", 1.0, "г"),
    "грамм": ("mass", 1.0, "г"), "кг": ("mass", 1000.0, "кг"),
    "мл": ("volume", 1.0, "мл"), "л": ("volume", 1000.0, "л"),
    "шт": ("count", 1.0, "шт."),
}
_RECIPE_AMOUNT_PREFIX = re.compile(
    r"^\s*(\d+(?:[.,]\d+)?)\s*(кг|грамм|гр|г|л|мл|шт\.?)\s+(.+?)\s*$", re.I
)
_RECIPE_AMOUNT_SUFFIX = re.compile(
    r"^\s*(.+?)\s*[-–—:]?\s+(\d+(?:[.,]\d+)?)\s*(кг|грамм|гр|г|л|мл|шт\.?)\s*$", re.I
)


def _parse_recipe_ingredient(value):
    """Split an ingredient into product name and an optional normalized quantity."""
    clean = " ".join((value or "").split()).strip(" ,;")
    match = _RECIPE_AMOUNT_PREFIX.match(clean)
    if match:
        amount_text, unit_text, product = match.groups()
    else:
        match = _RECIPE_AMOUNT_SUFFIX.match(clean)
        if not match:
            return clean, "", None, None
        product, amount_text, unit_text = match.groups()
    unit = _RECIPE_UNITS.get(unit_text.casefold().rstrip("."))
    try:
        amount = float(amount_text.replace(",", "."))
    except ValueError:
        return clean, "", None, None
    if not product.strip() or not unit or not math.isfinite(amount) or amount <= 0:
        return clean, "", None, None
    dimension, factor, display_unit = unit
    base_amount = amount * factor
    quantity = f"{amount:g}".replace(".", ",") + " " + display_unit
    return " ".join(product.split()), quantity, dimension, base_amount


def _parse_shopping_weight(value):
    """Parse a cart weight field such as '250 г' into a comparable base quantity."""
    match = re.match(
        r"^\s*(\d+(?:[.,]\d+)?)\s*(кг|грамм|гр|г|л|мл|шт\.?)\s*$",
        value or "", flags=re.I
    )
    if not match:
        return None, None
    amount_text, unit_text = match.groups()
    unit = _RECIPE_UNITS.get(unit_text.casefold().rstrip("."))
    try:
        amount = float(amount_text.replace(",", "."))
    except ValueError:
        return None, None
    if not unit or not math.isfinite(amount) or amount < 0:
        return None, None
    return unit[0], amount * unit[1]


def _format_shopping_weight(dimension, base_amount):
    if dimension == "mass":
        amount, unit = (base_amount / 1000.0, "кг") if base_amount >= 1000 else (base_amount, "г")
    elif dimension == "volume":
        amount, unit = (base_amount / 1000.0, "л") if base_amount >= 1000 else (base_amount, "мл")
    else:
        amount, unit = base_amount, "шт."
    return f"{amount:g}".replace(".", ",") + " " + unit


def _recipe_ingredient_identity(value):
    """Return a quantity-free, case-insensitive product key."""
    name, _, _, _ = _parse_recipe_ingredient(value)
    return " ".join(name.split()).casefold()


def _aggregate_recipe_ingredients(recipe_ingredients):
    """Deduplicate ingredients and combine quantities using the shared parser."""
    entries = []
    positions = {}
    totals = {}

    for raw_recipe in recipe_ingredients or []:
        for part in re.split(r",(?!\d)|[;\n]+", raw_recipe or ""):
            product, quantity, dimension, base_amount = _parse_recipe_ingredient(part)
            product = " ".join(product.strip(" -–—:").split())
            if not product:
                continue
            if dimension is None or base_amount is None:
                key = product.casefold()
                if key not in positions:
                    positions[key] = len(entries)
                    entries.append(product)
                continue

            key = (dimension, product.casefold())
            if key not in positions:
                positions[key] = len(entries)
                entries.append(None)
                totals[key] = {"amount": 0.0, "product": product}
            totals[key]["amount"] += base_amount

    for key, index in positions.items():
        if isinstance(key, tuple):
            entries[index] = (
                f"{_format_shopping_weight(key[0], totals[key]['amount'])} "
                f"{totals[key]['product']}"
            )
    return entries

def _estimate_recipe_ingredient_costs(ingredients, shopping_history):
    """Estimate recipe costs from the latest known price per package and package size.

    max_price is deliberately ignored: it is a spending limit, not a purchase price.
    """
    latest_prices = {}
    latest_order = {}
    # A single pass avoids sorting the full shopping history on every menu render.
    # Preserve the original ordering rule: newest bought_at, then greatest item id.
    for item in shopping_history or []:
        product_key = _recipe_ingredient_identity(item.name or "")
        price_basis_weight = getattr(item, "price_weight", "") or item.weight or ""
        dimension, package_amount = _parse_shopping_weight(price_basis_weight)
        price = item.last_price if (item.last_price or 0) > 0 else (item.actual_price or 0)
        if not product_key or not dimension or not package_amount or package_amount <= 0:
            continue
        if not math.isfinite(price) or price <= 0:
            continue
        order_key = (str(item.bought_at or ""), int(item.id or 0))
        if order_key < latest_order.get(product_key, ("", -1)):
            continue
        latest_order[product_key] = order_key
        latest_prices[product_key] = {
            "dimension": dimension,
            "package_amount": package_amount,
            "package_weight": price_basis_weight,
            "package_price": float(price),
        }

    details = []
    total = 0.0
    priced_count = 0
    for ingredient in ingredients or []:
        product, quantity, dimension, amount = _parse_recipe_ingredient(ingredient)
        product_key = _recipe_ingredient_identity(product)
        price_data = latest_prices.get(product_key)
        estimated = None
        if (
            price_data and dimension and amount is not None
            and price_data["dimension"] == dimension
        ):
            estimated = round(
                price_data["package_price"] * amount / price_data["package_amount"], 2
            )
            total += estimated
            priced_count += 1
        details.append({
            "name": product or ingredient,
            "quantity": quantity,
            "priced": estimated is not None,
            "estimated_cost": estimated,
            "package_weight": price_data["package_weight"] if price_data else "",
            "package_price": price_data["package_price"] if price_data else None,
        })
    return {
        "items": details,
        "total": round(total, 2),
        "priced_count": priced_count,
        "unpriced_count": max(0, len(details) - priced_count),
        "item_count": len(details),
    }


RECIPE_CATEGORIES = {"Супы", "Салаты", "Вторые блюда", "Выпечка", "Торты"}

def _clean_recipe_fields(category: str, title: str, ingredients: str, instructions: str):
    category = (category or "").strip()
    title = (title or "").strip()
    ingredients = (ingredients or "").strip()
    instructions = (instructions or "").strip()
    if category not in RECIPE_CATEGORIES or not title or not ingredients:
        return None
    if len(title) > 120 or len(ingredients) > 5000 or len(instructions) > 12000:
        return None
    return category, title, ingredients, instructions
