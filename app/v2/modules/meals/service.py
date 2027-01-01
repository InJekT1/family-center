from datetime import date, datetime, timedelta

from sqlalchemy import and_, or_, select
from sqlalchemy.orm import Session

from ...modules.identity.models import User
from ...core.workspaces import personal_workspace_scope, workspace_owner_id
from ..recipes.service import _ingredient_parts, get_recipe
from ..shopping.models import ShoppingItem
from ..shopping.intelligence import aggregate_ingredients
from ..shopping.service import shopping_scope_clause
from .models import DatedMealPlan, WeeklyMealPlan
from .schemas import DATED_MEAL_TYPES, MEAL_TYPES, MealSlotUpdate



def _meal_scope_clause(model, user: User):
    personal = personal_workspace_scope(
        model, user, shared_only=bool(getattr(user, "workspace_is_guest", False))
    )
    if user.family_id is not None:
        if getattr(user, "workspace_is_guest", False):
            return or_(
                and_(model.family_id == user.family_id, model.is_shared.is_(True)),
                personal,
            )
        return or_(model.family_id == user.family_id, personal)
    return personal


def _meal_write_scope(model, user: User):
    guest = bool(getattr(user, "workspace_is_guest", False))
    personal = personal_workspace_scope(model, user, shared_only=guest)
    personal_owned = and_(personal, model.user_id == user.id)
    if user.family_id is not None:
        if guest:
            family_owned = and_(
                model.family_id == user.family_id,
                model.user_id == user.id,
                model.is_shared.is_(True),
            )
        else:
            family_owned = model.family_id == user.family_id
        return or_(family_owned, personal_owned)
    return personal_owned


def _new_meal_owner(user: User, is_shared: bool = False) -> dict:
    return {
        "family_id": user.family_id,
        "user_id": user.id,
        "workspace_owner_id": workspace_owner_id(user),
        "is_shared": bool(is_shared or getattr(user, "workspace_is_guest", False)),
    }


def list_week(db: Session, user: User) -> list[dict]:
    rows = db.scalars(select(WeeklyMealPlan).where(
        _meal_scope_clause(WeeklyMealPlan, user)
    ).order_by(WeeklyMealPlan.day_index, WeeklyMealPlan.meal_type)).all()
    return [_serialize_weekly(db, row, user) for row in rows]


def _serialize_weekly(db: Session, row: WeeklyMealPlan, user: User) -> dict:
    recipe = get_recipe(db, user, row.recipe_id) if row.recipe_id else None
    return {
        "id": row.id, "day_index": row.day_index, "meal_type": row.meal_type,
        "recipe_id": recipe.id if recipe else None, "recipe_title": recipe.title if recipe else None,
        "custom_title": row.custom_title, "updated_at": row.updated_at.isoformat(),
        "is_shared": row.is_shared,
    }


def _serialize_dated(db: Session, row: DatedMealPlan, user: User) -> dict:
    from ..recipes.service import get_recipe
    recipe = get_recipe(db, user, row.recipe_id) if row.recipe_id else None
    return {
        "id": row.id, "plan_date": row.plan_date.isoformat(), "meal_type": row.meal_type,
        "recipe_id": recipe.id if recipe else None, "recipe_title": recipe.title if recipe else None,
        "custom_title": row.custom_title, "updated_at": row.updated_at.isoformat(),
    }


def _validated_recipe(db: Session, user: User, recipe_id: int | None):
    if recipe_id is None:
        return None
    recipe = get_recipe(db, user, recipe_id)
    if recipe is None:
        raise ValueError("Рецепт не найден или недоступен")
    return recipe


def set_weekly_slot(
    db: Session, user: User, day_index: int, meal_type: str, payload: MealSlotUpdate
) -> dict:
    if day_index not in range(7) or meal_type not in MEAL_TYPES:
        raise ValueError("Некорректный день или приём пищи")
    recipe = _validated_recipe(db, user, payload.recipe_id)
    row = db.scalar(select(WeeklyMealPlan).where(
        _meal_write_scope(WeeklyMealPlan, user),
        WeeklyMealPlan.day_index == day_index,
        WeeklyMealPlan.meal_type == meal_type,
    ))
    if row is None:
        row = WeeklyMealPlan(
            **_new_meal_owner(user, payload.is_shared), day_index=day_index, meal_type=meal_type
        )
        db.add(row)
    row.recipe_id = recipe.id if recipe else None
    row.custom_title = payload.custom_title.strip()
    row.is_shared = bool(payload.is_shared or getattr(user, "workspace_is_guest", False))
    row.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(row)
    return _serialize_weekly(db, row, user)


def delete_weekly_slot(db: Session, user: User, day_index: int, meal_type: str) -> bool:
    if day_index not in range(7) or meal_type not in MEAL_TYPES:
        return False
    row = db.scalar(select(WeeklyMealPlan).where(
        _meal_write_scope(WeeklyMealPlan, user),
        WeeklyMealPlan.day_index == day_index,
        WeeklyMealPlan.meal_type == meal_type,
    ))
    if row is None:
        return False
    db.delete(row)
    db.commit()
    return True


def list_dated_slots(
    db: Session, user: User, from_date: date, to_date: date
) -> list[dict]:
    rows = db.scalars(select(DatedMealPlan).where(
        _meal_scope_clause(DatedMealPlan, user),
        DatedMealPlan.plan_date >= from_date,
        DatedMealPlan.plan_date <= to_date,
    ).order_by(DatedMealPlan.plan_date, DatedMealPlan.meal_type)).all()
    return [_serialize_dated(db, row, user) for row in rows]


def set_dated_slot(
    db: Session, user: User, plan_date: date, meal_type: str, payload: MealSlotUpdate
) -> dict:
    if meal_type not in DATED_MEAL_TYPES:
        raise ValueError("Некорректный приём пищи")
    recipe = _validated_recipe(db, user, payload.recipe_id)
    row = db.scalar(select(DatedMealPlan).where(
        _meal_write_scope(DatedMealPlan, user),
        DatedMealPlan.plan_date == plan_date,
        DatedMealPlan.meal_type == meal_type,
    ))
    if row is None:
        row = DatedMealPlan(
            **_new_meal_owner(user, payload.is_shared), plan_date=plan_date, meal_type=meal_type
        )
        db.add(row)
    row.recipe_id = recipe.id if recipe else None
    row.custom_title = payload.custom_title.strip()
    row.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(row)
    return _serialize_dated(db, row, user)


def delete_dated_slot(db: Session, user: User, plan_date: date, meal_type: str) -> bool:
    if meal_type not in DATED_MEAL_TYPES:
        return False
    row = db.scalar(select(DatedMealPlan).where(
        _meal_write_scope(DatedMealPlan, user),
        DatedMealPlan.plan_date == plan_date,
        DatedMealPlan.meal_type == meal_type,
    ))
    if row is None:
        return False
    db.delete(row)
    db.commit()
    return True


def weekly_ingredients(db: Session, user: User) -> list[str]:
    ingredients = []
    for slot in list_week(db, user):
        recipe_id = slot["recipe_id"]
        if not recipe_id:
            continue
        recipe = get_recipe(db, user, recipe_id)
        if not recipe:
            continue
        existing = {item.casefold() for item in ingredients}
        for clean in _ingredient_parts(recipe.ingredients):
            if clean.casefold() not in existing:
                ingredients.append(clean)
                existing.add(clean.casefold())
    return aggregate_ingredients(ingredients)


def dated_ingredients(
    db: Session, user: User, from_date: date, to_date: date
) -> list[str]:
    """Collect recipe ingredients for a dated menu range without duplicates."""
    ingredients: list[str] = []
    seen: set[str] = set()
    for slot in list_dated_slots(db, user, from_date, to_date):
        if not slot["recipe_id"]:
            continue
        recipe = get_recipe(db, user, slot["recipe_id"])
        if recipe is None:
            continue
        for ingredient in _ingredient_parts(recipe.ingredients):
            key = ingredient.casefold()
            if key not in seen:
                ingredients.append(ingredient)
                seen.add(key)
    return aggregate_ingredients(ingredients)


def _add_ingredients_to_shopping(
    db: Session, user: User, ingredients: list[str], store_name: str, notes: str
) -> dict:
    existing = db.scalars(select(ShoppingItem).where(
        shopping_scope_clause(ShoppingItem, user),
        ShoppingItem.is_purchased.is_(False),
    )).all()
    existing_keys = {" ".join(item.title.split()).casefold() for item in existing}
    created: list[str] = []
    skipped: list[str] = []
    for ingredient in ingredients:
        title, quantity, hint = ingredient, "", ""
        if " — " in ingredient:
            title, detail = ingredient.split(" — ", 1)
            quantity = detail.split(" (", 1)[0].strip()
            hint = detail.partition("(")[2].rstrip(")") if "(" in detail else ""
        key = " ".join(title.split()).casefold()
        if key in existing_keys:
            skipped.append(ingredient)
            continue
        db.add(ShoppingItem(
            family_id=user.family_id, workspace_owner_id=workspace_owner_id(user),
            created_by=user.id, title=title,
            quantity=quantity, store_name=store_name,
            notes=notes + ("; " + hint if hint else ""),
            is_shared=bool(getattr(user, "workspace_is_guest", False)),
        ))
        created.append(title + ((" — " + quantity) if quantity else ""))
        existing_keys.add(key)
    db.commit()
    return {
        "created": created, "skipped_duplicates": skipped,
        "created_count": len(created), "skipped_count": len(skipped),
    }


def add_weekly_ingredients_to_shopping(
    db: Session, user: User, store_name: str = "", selected_ingredients: list[str] | None = None
) -> dict:
    available = weekly_ingredients(db, user)
    if selected_ingredients is None:
        selected = available
    else:
        available_by_key = {item.casefold(): item for item in available}
        requested = {item.casefold() for item in selected_ingredients}
        if not requested or not requested.issubset(available_by_key):
            raise ValueError("Выбранный ингредиент отсутствует в недельном меню")
        selected = [item for item in available if item.casefold() in requested]
    result = _add_ingredients_to_shopping(
        db, user, selected, store_name, "Из недельного меню"
    )
    return {"source": "weekly_menu", **result}


def add_dated_ingredients_to_shopping(
    db: Session, user: User, from_date: date, to_date: date, store_name: str = "",
    selected_ingredients: list[str] | None = None,
) -> dict:
    available = dated_ingredients(db, user, from_date, to_date)
    if selected_ingredients is None:
        selected = available
    else:
        available_by_key = {item.casefold(): item for item in available}
        requested = {item.casefold() for item in selected_ingredients}
        if not requested or not requested.issubset(available_by_key):
            raise ValueError("Выбранный ингредиент отсутствует в меню за указанный период")
        selected = [item for item in available if item.casefold() in requested]
    result = _add_ingredients_to_shopping(
        db, user, selected, store_name,
        f"Из меню за {from_date.isoformat()} — {to_date.isoformat()}",
    )
    return {"from_date": from_date.isoformat(), "to_date": to_date.isoformat(), **result}



def apply_weekly_template(
    db: Session, user: User, from_date: date, days: int = 7,
    replace_existing: bool = False
) -> dict:
    """Repeat the weekly template over a bounded date range without accidental overwrites."""
    if not 1 <= days <= 31:
        raise ValueError("Количество дней должно быть от 1 до 31")
    template = list_week(db, user)
    source_by_slot = {
        (item["day_index"], item["meal_type"]): item
        for item in template
        if item.get("recipe_id") or item.get("custom_title")
    }
    created, skipped = [], []
    try:
        for offset in range(days):
            plan_date = from_date + timedelta(days=offset)
            template_day = plan_date.weekday()
            for meal_type in sorted(MEAL_TYPES):
                source = source_by_slot.get((template_day, meal_type))
                if source is None:
                    continue
                existing = db.scalar(select(DatedMealPlan).where(
                    _meal_write_scope(DatedMealPlan, user),
                    DatedMealPlan.plan_date == plan_date,
                    DatedMealPlan.meal_type == meal_type,
                ))
                if existing is not None and not replace_existing:
                    skipped.append({"date": plan_date.isoformat(), "meal_type": meal_type})
                    continue
                recipe = _validated_recipe(db, user, source["recipe_id"])
                if existing is None:
                    existing = DatedMealPlan(
                        **_new_meal_owner(user, bool(source.get("is_shared"))), plan_date=plan_date,
                        meal_type=meal_type,
                    )
                    db.add(existing)
                existing.recipe_id = recipe.id if recipe else None
                existing.custom_title = source["custom_title"]
                existing.is_shared = bool(source.get("is_shared") or getattr(user, "workspace_is_guest", False))
                existing.updated_at = datetime.utcnow()
                created.append({"date": plan_date.isoformat(), "meal_type": meal_type})
        db.commit()
    except Exception:
        db.rollback()
        raise
    return {
        "from_date": from_date.isoformat(),
        "to_date": (from_date + timedelta(days=days - 1)).isoformat(),
        "days": days,
        "replace_existing": replace_existing,
        "created": created,
        "skipped": skipped,
        "created_count": len(created),
        "skipped_count": len(skipped),
    }

def next_seven_days(today: date) -> tuple[date, date]:
    return today, today + timedelta(days=6)
