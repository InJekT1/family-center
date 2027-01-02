from sqlalchemy import and_, or_, select
from sqlalchemy.orm import Session

from ...modules.identity.models import User
from ...core.workspaces import personal_workspace_scope, workspace_owner_id
from .models import Recipe, RecipeCategory
from .schemas import RecipeCreate, RecipeUpdate, RecipeShoppingRequest
from ...modules.shopping.models import ShoppingItem
from ...modules.shopping.service import shopping_scope_clause, _ensure_store
from ...modules.shopping.intelligence import aggregate_ingredients


def _workspace_owner(user: User) -> bool:
    return not bool(getattr(user, "workspace_is_guest", False))


def _can_manage_shared_recipes(user: User) -> bool:
    if getattr(user, "workspace_is_guest", False):
        return False
    return bool(getattr(user, "workspace_is_owner", False) or user.is_admin)


def _workspace_owner_id(user: User) -> int:
    return workspace_owner_id(user)


def _visible_to_user(recipe: Recipe, user: User) -> bool:
    owner_id = _workspace_owner_id(user)
    is_workspace_owner = _workspace_owner(user) and owner_id == user.id
    if recipe.family_id is None:
        return recipe.workspace_owner_id == owner_id and (
            is_workspace_owner or recipe.is_shared
        )
    return user.family_id == recipe.family_id and (
        recipe.is_shared or (is_workspace_owner and recipe.owner_id == user.id)
    )


def list_recipes(db: Session, user: User, search: str = "", category: str = "") -> list[Recipe]:
    owner_id = _workspace_owner_id(user)
    personal_scope = personal_workspace_scope(Recipe, user, shared_only=bool(getattr(user, "workspace_is_guest", False)))
    scope = or_(Recipe.family_id == user.family_id, personal_scope) if user.family_id is not None else personal_scope
    statement = select(Recipe).where(scope)
    if _workspace_owner(user):
        statement = statement.where(or_(Recipe.is_shared.is_(True), Recipe.owner_id == user.id))
    else:
        statement = statement.where(Recipe.is_shared.is_(True))
    statement = statement.order_by(Recipe.category.asc(), Recipe.title.asc())
    rows = list(db.scalars(statement).all())
    term, category_key = search.strip().casefold(), category.strip().casefold()
    return [recipe for recipe in rows
            if (not term or term in recipe.title.casefold()
                or term in recipe.ingredients.casefold()
                or term in recipe.instructions.casefold())
            and (not category_key or category_key in recipe.category.casefold())]


def get_recipe(db: Session, user: User, recipe_id: int) -> Recipe | None:
    owner_id = _workspace_owner_id(user)
    personal_scope = and_(
        Recipe.family_id.is_(None),
        Recipe.workspace_owner_id == owner_id,
    )
    scope = or_(Recipe.family_id == user.family_id, personal_scope) if user.family_id is not None else personal_scope
    recipe = db.scalar(select(Recipe).where(Recipe.id == recipe_id, scope))
    return recipe if recipe and _visible_to_user(recipe, user) else None


def create_recipe(db: Session, user: User, payload: RecipeCreate) -> Recipe:
    if not _workspace_owner(user) and not payload.is_shared:
        raise ValueError("В общем пространстве гостю можно создавать только общие рецепты")
    recipe = Recipe(
        family_id=user.family_id, owner_id=user.id, workspace_owner_id=_workspace_owner_id(user),
        category=payload.category or "Другое", title=payload.title,
        ingredients=payload.ingredients, instructions=payload.instructions,
        is_shared=payload.is_shared,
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
        family_id=user.family_id, owner_id=user.id, workspace_owner_id=_workspace_owner_id(user), category=source.category,
        title=("Копия: " + source.title)[:200], ingredients=source.ingredients,
        instructions=source.instructions, is_shared=not _workspace_owner(user),
    )
    db.add(duplicate)
    db.commit()
    db.refresh(duplicate)
    return duplicate


def update_recipe(
    db: Session, user: User, recipe_id: int, payload: RecipeUpdate
) -> Recipe | None:
    recipe = get_recipe(db, user, recipe_id)
    if recipe is None or (recipe.owner_id != user.id and not _can_manage_shared_recipes(user)):
        return None
    changes = payload.model_dump(exclude_unset=True)
    if not _workspace_owner(user) and changes.get("is_shared") is False:
        return None
    for field, value in changes.items():
        setattr(recipe, field, value)
    db.commit()
    db.refresh(recipe)
    return recipe


def delete_recipe(db: Session, user: User, recipe_id: int) -> bool:
    recipe = get_recipe(db, user, recipe_id)
    if recipe is None or (recipe.owner_id != user.id and not _can_manage_shared_recipes(user)):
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

    selected = aggregate_ingredients(selected)
    existing = db.scalars(select(ShoppingItem).where(
        shopping_scope_clause(ShoppingItem, user),
        ShoppingItem.is_purchased.is_(False),
    )).all()
    existing_keys = {" ".join(item.title.split()).casefold() for item in existing}
    created = []
    skipped = []
    for ingredient in selected:
        title, quantity, hint = ingredient, "", ""
        if " — " in ingredient:
            title, detail = ingredient.split(" — ", 1)
            quantity = detail.split(" (", 1)[0].strip()
            hint = detail.partition("(")[2].rstrip(")") if "(" in detail else ""
        key = " ".join(title.split()).casefold()
        if key in existing_keys:
            skipped.append(ingredient)
            continue
        item = ShoppingItem(
            family_id=recipe.family_id,
            workspace_owner_id=recipe.workspace_owner_id or _workspace_owner_id(user),
            created_by=user.id,
            is_shared=bool(recipe.is_shared or getattr(user, "workspace_is_guest", False)),
            title=title,
            quantity=quantity,
            store_name=payload.store_name,
            notes=f"Из рецепта: {recipe.title}" + ("; " + hint if hint else ""),
        )
        db.add(item)
        created.append(title + ((" — " + quantity) if quantity else ""))
        existing_keys.add(key)

    _ensure_store(
        db, user, payload.store_name, is_shared=bool(recipe.is_shared),
        scope_family_id=recipe.family_id, scope_owner_id=recipe.workspace_owner_id,
    )
    db.commit()
    return {
        "recipe_id": recipe.id,
        "recipe_title": recipe.title,
        "created": created,
        "skipped_duplicates": skipped,
        "created_count": len(created),
        "skipped_count": len(skipped),
    }


DEFAULT_RECIPE_CATEGORIES = (
    "Завтраки", "Салаты", "Супы", "Горячее", "Гарниры",
    "Выпечка и десерты", "Напитки", "Заготовки", "Праздничное меню", "Другое",
)


def _recipe_category_scope(user: User):
    personal = and_(
        RecipeCategory.family_id.is_(None),
        RecipeCategory.workspace_owner_id == _workspace_owner_id(user),
    )
    return personal if user.family_id is None else or_(
        RecipeCategory.family_id == user.family_id, personal
    )


def _recipe_category_recipe_scope(user: User):
    personal = personal_workspace_scope(
        Recipe, user, shared_only=bool(getattr(user, "workspace_is_guest", False))
    )
    if user.family_id is None:
        return personal
    family_scope = and_(
        Recipe.family_id == user.family_id,
        or_(
            Recipe.is_shared.is_(True),
            and_(_workspace_owner(user), Recipe.owner_id == user.id),
        ),
    )
    return or_(family_scope, personal)


def list_recipe_categories(db: Session, user: User) -> list[str]:
    scope = _recipe_category_scope(user)
    saved = list(db.scalars(select(RecipeCategory).where(scope).order_by(RecipeCategory.name)).all())
    if not saved:
        # Seed the editable defaults once for each family or standalone account.
        saved = [RecipeCategory(family_id=user.family_id, owner_id=user.id, workspace_owner_id=_workspace_owner_id(user), name=name)
                 for name in DEFAULT_RECIPE_CATEGORIES]
        db.add_all(saved)
        db.commit()
        saved.sort(key=lambda item: item.name)
    return [item.name for item in saved]


def create_recipe_category(db: Session, user: User, name: str) -> RecipeCategory:
    normalized = " ".join(name.split())
    existing = list_recipe_categories(db, user)
    if normalized.casefold() in {item.casefold() for item in existing}:
        raise ValueError("Такая категория уже существует")
    item = RecipeCategory(family_id=user.family_id, owner_id=user.id, workspace_owner_id=_workspace_owner_id(user), name=normalized)
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


def rename_recipe_category(db: Session, user: User, old_name: str, new_name: str) -> bool:
    normalized = " ".join(new_name.split())
    scope = _recipe_category_scope(user)
    item = db.scalar(select(RecipeCategory).where(scope, RecipeCategory.name == old_name))
    if item is None:
        return False
    if item.owner_id != user.id and not _can_manage_shared_recipes(user):
        return False
    if normalized.casefold() in {name.casefold() for name in list_recipe_categories(db, user) if name.casefold() != old_name.casefold()}:
        raise ValueError("Такая категория уже существует")
    item.name = normalized
    # Keep existing recipes categorized consistently after a rename.
    recipe_scope = _recipe_category_recipe_scope(user)
    db.query(Recipe).filter(recipe_scope, Recipe.category == old_name).update(
        {Recipe.category: normalized}, synchronize_session=False
    )
    db.commit()
    return True


def delete_recipe_category(db: Session, user: User, name: str) -> bool:
    scope = _recipe_category_scope(user)
    categories = list(db.scalars(select(RecipeCategory).where(scope)).all())
    item = next((category for category in categories if category.name == name), None)
    if item is None:
        return False
    if item.owner_id != user.id and not _can_manage_shared_recipes(user):
        return False
    if len(categories) <= 1:
        raise ValueError("Нельзя удалить последнюю категорию")
    # Preserve recipe visibility in category filters after removing a category.
    remaining = [category.name for category in categories if category.id != item.id]
    fallback = "Другое" if "Другое" in remaining else remaining[0]
    recipe_scope = _recipe_category_recipe_scope(user)
    db.query(Recipe).filter(recipe_scope, Recipe.category == name).update(
        {Recipe.category: fallback}, synchronize_session=False
    )
    db.delete(item)
    db.commit()
    return True
