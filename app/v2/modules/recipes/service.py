from sqlalchemy import and_, or_, select
from sqlalchemy.orm import Session

from ...modules.identity.models import User
from .models import Recipe
from .schemas import RecipeCreate, RecipeUpdate, RecipeShoppingRequest
from ...modules.shopping.models import ShoppingItem
from ...modules.shopping.service import shopping_scope_clause, _ensure_store


def _visible_to_user(recipe: Recipe, user: User) -> bool:
    if recipe.family_id is None:
        return recipe.owner_id == user.id
    return user.family_id == recipe.family_id and (recipe.is_shared or recipe.owner_id == user.id)


def list_recipes(db: Session, user: User, search: str = "", category: str = "") -> list[Recipe]:
    personal_scope = and_(Recipe.family_id.is_(None), Recipe.owner_id == user.id)
    scope = or_(Recipe.family_id == user.family_id, personal_scope) if user.family_id is not None else personal_scope
    statement = select(Recipe).where(scope)
    statement = statement.where(
        (Recipe.is_shared.is_(True)) | (Recipe.owner_id == user.id)
    ).order_by(Recipe.category.asc(), Recipe.title.asc())
    rows = list(db.scalars(statement).all())
    term, category_key = search.strip().casefold(), category.strip().casefold()
    return [recipe for recipe in rows
            if (not term or term in recipe.title.casefold()
                or term in recipe.ingredients.casefold()
                or term in recipe.instructions.casefold())
            and (not category_key or category_key in recipe.category.casefold())]


def get_recipe(db: Session, user: User, recipe_id: int) -> Recipe | None:
    personal_scope = and_(Recipe.family_id.is_(None), Recipe.owner_id == user.id)
    scope = or_(Recipe.family_id == user.family_id, personal_scope) if user.family_id is not None else personal_scope
    recipe = db.scalar(select(Recipe).where(Recipe.id == recipe_id, scope))
    return recipe if recipe and _visible_to_user(recipe, user) else None


def create_recipe(db: Session, user: User, payload: RecipeCreate) -> Recipe:
    recipe = Recipe(
        family_id=user.family_id, owner_id=user.id,
        category=payload.category or "Другое", title=payload.title,
        ingredients=payload.ingredients, instructions=payload.instructions,
        is_shared=payload.is_shared if user.family_id is not None else False,
    )
    db.add(recipe)
    db.commit()
    db.refresh(recipe)
    return recipe


def duplicate_recipe(db: Session, user: User, recipe_id: int) -> Recipe | None:
    source = get_recipe(db, user, recipe_id)
    if source is None:
        return None
    duplicate = Recipe(
        family_id=user.family_id, owner_id=user.id, category=source.category,
        title=("Копия: " + source.title)[:200], ingredients=source.ingredients,
        instructions=source.instructions, is_shared=False,
    )
    db.add(duplicate)
    db.commit()
    db.refresh(duplicate)
    return duplicate


def update_recipe(
    db: Session, user: User, recipe_id: int, payload: RecipeUpdate
) -> Recipe | None:
    recipe = get_recipe(db, user, recipe_id)
    if recipe is None or recipe.owner_id != user.id:
        return None
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(recipe, field, value)
    db.commit()
    db.refresh(recipe)
    return recipe


def delete_recipe(db: Session, user: User, recipe_id: int) -> bool:
    recipe = get_recipe(db, user, recipe_id)
    if recipe is None or recipe.owner_id != user.id:
        return False
    db.delete(recipe)
    db.commit()
    return True


def serialize_recipe(recipe: Recipe) -> dict:
    return {
        "id": recipe.id, "owner_id": recipe.owner_id, "category": recipe.category, "title": recipe.title,
        "ingredients": recipe.ingredients, "instructions": recipe.instructions,
        "is_shared": recipe.is_shared, "created_at": recipe.created_at.isoformat(),
        "updated_at": recipe.updated_at.isoformat(),
    }



def _ingredient_parts(raw: str) -> list[str]:
    parts = []
    seen = set()
    for line in raw.replace("\\n", "\n").replace("\r", "\n").split("\n"):
        for chunk in line.replace(";", ",").split(","):
            value = " ".join(chunk.strip().split())
            key = value.casefold()
            if value and key not in seen:
                seen.add(key)
                parts.append(value)
    return parts


def add_recipe_ingredients_to_shopping(
    db: Session, user: User, recipe_id: int, payload: RecipeShoppingRequest
) -> dict | None:
    recipe = get_recipe(db, user, recipe_id)
    if recipe is None:
        return None

    available = _ingredient_parts(recipe.ingredients)
    if payload.selected_ingredients is None:
        selected = available
    else:
        available_by_key = {item.casefold(): item for item in available}
        requested = {item.casefold() for item in payload.selected_ingredients}
        if not requested.issubset(available_by_key):
            raise ValueError("Выбранный ингредиент отсутствует в рецепте")
        selected = [item for item in available if item.casefold() in requested]

    existing = db.scalars(select(ShoppingItem).where(
        shopping_scope_clause(ShoppingItem, user),
        ShoppingItem.is_purchased.is_(False),
    )).all()
    existing_keys = {" ".join(item.title.split()).casefold() for item in existing}
    created = []
    skipped = []
    for ingredient in selected:
        key = " ".join(ingredient.split()).casefold()
        if key in existing_keys:
            skipped.append(ingredient)
            continue
        item = ShoppingItem(
            family_id=user.family_id,
            created_by=user.id,
            title=ingredient,
            quantity="",
            store_name=payload.store_name,
            notes=f"Из рецепта: {recipe.title}",
        )
        db.add(item)
        created.append(ingredient)
        existing_keys.add(key)

    _ensure_store(db, user, payload.store_name)
    db.commit()
    return {
        "recipe_id": recipe.id,
        "recipe_title": recipe.title,
        "created": created,
        "skipped_duplicates": skipped,
        "created_count": len(created),
        "skipped_count": len(skipped),
    }
