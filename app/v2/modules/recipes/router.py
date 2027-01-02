from ...core.workspaces import has_workspace_permission, require_workspace_user
from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.orm import Session

from ..identity.auth import require_csrf
from ..identity.dependencies import build_current_user_dependency
from ..identity.models import User
from . import service
from .schemas import RecipeCreate, RecipeUpdate, RecipeShoppingRequest, RecipeCategoryCreate, RecipeCategoryUpdate


def build_recipes_router(session_dependency):
    router = APIRouter(prefix="/api/v2/recipes", tags=["recipes"])
    current_user = require_workspace_user("recipes", session_dependency)

    @router.get("")
    def get_recipes(
        q: str = Query(default="", max_length=120),
        category: str = Query(default="", max_length=80),
        user: User = Depends(current_user), db: Session = Depends(session_dependency),
    ):
        return {"recipes": [service.serialize_recipe(item)
                            for item in service.list_recipes(db, user, q, category)]}

    @router.get("/categories")
    def get_recipe_categories(user: User = Depends(current_user), db: Session = Depends(session_dependency)):
        return {"categories": service.list_recipe_categories(db, user)}

    @router.post("/categories", status_code=status.HTTP_201_CREATED)
    def post_recipe_category(payload: RecipeCategoryCreate, _csrf=Depends(require_csrf),
                             user: User = Depends(current_user), db: Session = Depends(session_dependency)):
        try:
            item = service.create_recipe_category(db, user, payload.name)
        except ValueError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc
        return {"id": item.id, "name": item.name}

    @router.patch("/categories/{category_name}")
    def patch_recipe_category(category_name: str, payload: RecipeCategoryUpdate, _csrf=Depends(require_csrf),
                              user: User = Depends(current_user), db: Session = Depends(session_dependency)):
        try:
            if not service.rename_recipe_category(db, user, category_name, payload.name):
                raise HTTPException(status_code=404, detail="Категория не найдена")
        except ValueError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc
        return {"categories": service.list_recipe_categories(db, user)}

    @router.delete("/categories/{category_name}", status_code=status.HTTP_204_NO_CONTENT)
    def remove_recipe_category(category_name: str, _csrf=Depends(require_csrf),
                               user: User = Depends(current_user), db: Session = Depends(session_dependency)):
        try:
            if not service.delete_recipe_category(db, user, category_name):
                raise HTTPException(status_code=404, detail="Категория не найдена")
        except ValueError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc
        return Response(status_code=status.HTTP_204_NO_CONTENT)

    @router.post("", status_code=status.HTTP_201_CREATED)
    def post_recipe(payload: RecipeCreate, _csrf=Depends(require_csrf),
                    user: User = Depends(current_user), db: Session = Depends(session_dependency)):
        try:
            item = service.create_recipe(db, user, payload)
        except ValueError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc
        return service.serialize_recipe(item)

    @router.post("/{recipe_id}/add-to-shopping")
    def add_ingredients_to_shopping(
        recipe_id: int,
        payload: RecipeShoppingRequest,
        _csrf=Depends(require_csrf),
        user: User = Depends(current_user),
        db: Session = Depends(session_dependency),
    ):
        if not has_workspace_permission(user, "shopping"):
            raise HTTPException(status_code=403, detail="Для добавления ингредиентов нужны права на покупки")
        try:
            result = service.add_recipe_ingredients_to_shopping(db, user, recipe_id, payload)
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        if result is None:
            raise HTTPException(status_code=404, detail="Рецепт не найден")
        return result

    @router.post("/{recipe_id}/duplicate", status_code=status.HTTP_201_CREATED)
    def post_duplicate_recipe(recipe_id: int, _csrf=Depends(require_csrf),
                              user: User = Depends(current_user), db: Session = Depends(session_dependency)):
        item = service.duplicate_recipe(db, user, recipe_id)
        if item is None:
            raise HTTPException(status_code=404, detail="Рецепт не найден")
        return service.serialize_recipe(item)

    @router.patch("/{recipe_id}")
    def patch_recipe(recipe_id: int, payload: RecipeUpdate, _csrf=Depends(require_csrf),
                     user: User = Depends(current_user), db: Session = Depends(session_dependency)):
        item = service.update_recipe(db, user, recipe_id, payload)
        if item is None:
            raise HTTPException(status_code=404, detail="Рецепт не найден")
        return service.serialize_recipe(item)

    @router.delete("/{recipe_id}", status_code=status.HTTP_204_NO_CONTENT)
    def remove_recipe(recipe_id: int, _csrf=Depends(require_csrf),
                      user: User = Depends(current_user), db: Session = Depends(session_dependency)):
        if not service.delete_recipe(db, user, recipe_id):
            raise HTTPException(status_code=404, detail="Рецепт не найден")
        return Response(status_code=status.HTTP_204_NO_CONTENT)

    return router
