from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.orm import Session

from ..identity.auth import require_csrf
from ..identity.dependencies import build_current_user_dependency
from ..identity.models import User
from . import service
from .schemas import RecipeCreate, RecipeUpdate


def build_recipes_router(session_dependency):
    router = APIRouter(prefix="/api/v2/recipes", tags=["recipes"])
    current_user = build_current_user_dependency(session_dependency)

    @router.get("")
    def get_recipes(user: User = Depends(current_user), db: Session = Depends(session_dependency)):
        return {"recipes": [service.serialize_recipe(item) for item in service.list_recipes(db, user)]}

    @router.post("", status_code=status.HTTP_201_CREATED)
    def post_recipe(payload: RecipeCreate, _csrf=Depends(require_csrf),
                    user: User = Depends(current_user), db: Session = Depends(session_dependency)):
        try:
            item = service.create_recipe(db, user, payload)
        except ValueError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc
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
