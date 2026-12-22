"""Legacy weekly and dated meal-plan routes."""
from datetime import datetime


def register_legacy_mealplan_routes(
    app, database, models, Request, Session, Depends, Form, RedirectResponse,
    get_current_user, can_user_see,
):
    @app.post("/recipe/delete/{recipe_id}")
    def delete_recipe(recipe_id: int, request: Request, db: Session = Depends(database.get_db)):
        user = get_current_user(request, db)
        if not user:
            return RedirectResponse(url="/", status_code=303)
        rec = db.query(models.Recipe).filter(models.Recipe.id == recipe_id, models.Recipe.family_id == user.family_id).first()
        if rec and can_user_see(rec, user.id):
            # Название приватного рецепта нельзя переносить в семейный план.
            preserved_title = rec.title if rec.is_shared else ""
            for plan in db.query(models.WeeklyMealPlan).filter(
                models.WeeklyMealPlan.family_id == user.family_id,
                models.WeeklyMealPlan.recipe_id == rec.id
            ).all():
                plan.custom_title = preserved_title
                plan.recipe_id = None
            for plan in db.query(models.DatedMealPlan).filter(
                models.DatedMealPlan.family_id == user.family_id,
                models.DatedMealPlan.recipe_id == rec.id
            ).all():
                plan.custom_title = preserved_title
                plan.recipe_id = None
            db.delete(rec)
            db.commit()
        return RedirectResponse(url="/?tab=shopping", status_code=303)

    @app.post("/mealplan/set")
    def set_mealplan_cell(request: Request, day_index: int = Form(...), meal_type: str = Form(...), recipe_id: int = Form(0), custom_title: str = Form(""), db: Session = Depends(database.get_db)):
        user = get_current_user(request, db)
        if not user:
            return RedirectResponse(url="/", status_code=303)
        if day_index not in range(7) or meal_type not in ("breakfast", "lunch", "dinner") or recipe_id < 0:
            return RedirectResponse(url="/?tab=shopping", status_code=303)
        recipe = None
        if recipe_id > 0:
            recipe = db.query(models.Recipe).filter(
                models.Recipe.id == recipe_id,
                models.Recipe.family_id == user.family_id
            ).first()
            if not recipe or not can_user_see(recipe, user.id):
                return RedirectResponse(url="/?tab=shopping", status_code=303)
        row = db.query(models.WeeklyMealPlan).filter(
            models.WeeklyMealPlan.family_id == user.family_id,
            models.WeeklyMealPlan.day_index == day_index,
            models.WeeklyMealPlan.meal_type == meal_type
        ).first()
        if not row:
            row = models.WeeklyMealPlan(family_id=user.family_id, day_index=day_index, meal_type=meal_type)
            db.add(row)
        row.recipe_id = recipe.id if recipe else None
        row.custom_title = custom_title.strip()
        db.commit()
        return RedirectResponse(url="/?tab=shopping", status_code=303)

    @app.post("/mealplan/date/set")
    def set_dated_mealplan(
        request: Request,
        plan_date: str = Form(...),
        meal_type: str = Form("dinner"),
        recipe_id: int = Form(0),
        custom_title: str = Form(""),
        db: Session = Depends(database.get_db)
    ):
        user = get_current_user(request, db)
        if not user:
            return RedirectResponse(url="/", status_code=303)
        try:
            datetime.strptime(plan_date, "%Y-%m-%d")
        except (TypeError, ValueError):
            return RedirectResponse(url="/?tab=shopping", status_code=303)
        if meal_type not in ("breakfast", "lunch", "dinner"):
            return RedirectResponse(url="/?tab=shopping", status_code=303)
        recipe = None
        if recipe_id > 0:
            recipe = db.query(models.Recipe).filter(
                models.Recipe.id == recipe_id,
                models.Recipe.family_id == user.family_id
            ).first()
            if not recipe or not can_user_see(recipe, user.id):
                return RedirectResponse(url="/?tab=shopping", status_code=303)
        if not recipe and not custom_title.strip():
            return RedirectResponse(url="/?tab=shopping", status_code=303)
        row = db.query(models.DatedMealPlan).filter(
            models.DatedMealPlan.family_id == user.family_id,
            models.DatedMealPlan.plan_date == plan_date,
            models.DatedMealPlan.meal_type == meal_type
        ).first()
        if not row:
            row = models.DatedMealPlan(family_id=user.family_id, plan_date=plan_date, meal_type=meal_type)
            db.add(row)
        row.recipe_id = recipe.id if recipe else None
        row.custom_title = custom_title.strip()
        db.commit()
        return RedirectResponse(url="/?tab=shopping", status_code=303)
    return {
        "delete_recipe": delete_recipe,
        "set_mealplan_cell": set_mealplan_cell,
        "set_dated_mealplan": set_dated_mealplan,
    }
