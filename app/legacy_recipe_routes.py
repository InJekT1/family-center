"""Legacy recipe management and shopping-cart routes."""


def register_legacy_recipe_routes(
    app, database, models, Request, Session, Depends, Form, RedirectResponse,
    get_current_user, can_user_see,
):
    """Register recipe endpoints while preserving family and visibility checks."""
    @app.post("/recipe/add")
    def add_recipe(request: Request, category: str = Form(...), title: str = Form(...), ingredients: str = Form(...), instructions: str = Form(""), is_shared: str = Form(None), db: Session = Depends(database.get_db)):
        user = get_current_user(request, db)
        if user and category.strip() and title.strip() and ingredients.strip():
            db.add(models.Recipe(family_id=user.family_id, owner_id=user.id, category=category.strip(), title=title.strip(), ingredients=ingredients.strip(), instructions=instructions.strip(), is_shared=(is_shared == "on")))
            db.commit()
        return RedirectResponse(url="/?tab=shopping", status_code=303)

    @app.post("/recipe/edit/{recipe_id}")
    def edit_recipe(recipe_id: int, request: Request, category: str = Form(...), title: str = Form(...), ingredients: str = Form(...), instructions: str = Form(""), db: Session = Depends(database.get_db)):
        user = get_current_user(request, db)
        if not user:
            return RedirectResponse(url="/", status_code=303)
        rec = db.query(models.Recipe).filter(models.Recipe.id == recipe_id, models.Recipe.family_id == user.family_id).first()
        if rec and can_user_see(rec, user.id) and category.strip() and title.strip() and ingredients.strip():
            rec.category = category.strip()
            rec.title = title.strip()
            rec.ingredients = ingredients.strip()
            rec.instructions = instructions.strip()
            db.commit()
        return RedirectResponse(url="/?tab=shopping", status_code=303)

    @app.post("/recipe/to_cart_selected")
    def recipe_to_cart_selected(request: Request, selected_items: list[str] = Form([]), db: Session = Depends(database.get_db)):
        user = get_current_user(request, db)
        if user and selected_items:
            for prod in selected_items[:100]:
                clean_product = prod.strip()[:200]
                if clean_product:
                    db.add(models.ShoppingItem(family_id=user.family_id, name=clean_product, store_name="Любой", is_base_basket=False))
            db.commit()
        return RedirectResponse(url="/?tab=shopping", status_code=303)

    return {
        "add_recipe": add_recipe,
        "edit_recipe": edit_recipe,
        "recipe_to_cart_selected": recipe_to_cart_selected,
    }
