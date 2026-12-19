from sqlalchemy import select
from sqlalchemy.orm import Session

from ...modules.identity.models import User
from .models import Recipe
from .schemas import RecipeCreate, RecipeUpdate


def _visible_to_user(recipe: Recipe, user: User) -> bool:
    return recipe.family_id == user.family_id and (
        recipe.is_shared or recipe.owner_id == user.id
    )


def list_recipes(db: Session, user: User) -> list[Recipe]:
    statement = select(Recipe).where(Recipe.family_id == user.family_id)
    if user.family_id is None:
        return []
    statement = statement.where(
        (Recipe.is_shared.is_(True)) | (Recipe.owner_id == user.id)
    ).order_by(Recipe.category.asc(), Recipe.title.collate("NOCASE").asc())
    return list(db.scalars(statement).all())


def get_recipe(db: Session, user: User, recipe_id: int) -> Recipe | None:
    if user.family_id is None:
        return None
    recipe = db.scalar(select(Recipe).where(
        Recipe.id == recipe_id, Recipe.family_id == user.family_id
    ))
    return recipe if recipe and _visible_to_user(recipe, user) else None


def create_recipe(db: Session, user: User, payload: RecipeCreate) -> Recipe:
    if user.family_id is None:
        raise ValueError("Пользователь не состоит в семье")
    recipe = Recipe(
        family_id=user.family_id, owner_id=user.id,
        category=payload.category or "Другое", title=payload.title,
        ingredients=payload.ingredients, instructions=payload.instructions,
        is_shared=payload.is_shared,
    )
    db.add(recipe)
    db.commit()
    db.refresh(recipe)
    return recipe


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
        "id": recipe.id, "category": recipe.category, "title": recipe.title,
        "ingredients": recipe.ingredients, "instructions": recipe.instructions,
        "is_shared": recipe.is_shared, "created_at": recipe.created_at.isoformat(),
        "updated_at": recipe.updated_at.isoformat(),
    }
