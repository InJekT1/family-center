"""Legacy task-list and task-item endpoints."""
import json
from datetime import datetime


def register_legacy_task_routes(
    app, database, models, Request, Session, Depends, Form, RedirectResponse,
    get_current_user, realtime, can_access_task, can_access_task_item,
):
    @app.post("/task/create_smart")
    def create_smart_task(
        request: Request,
        mode: str = Form("single"),
        title: str = Form(...),
        time_slot: str = Form(""),
        tasks_text: str = Form(""),
        rem1: str = Form(""),
        rem2: str = Form(""),
        is_shared: str = Form(None),
        allowed_ids: list[str] = Form([]),
        db: Session = Depends(database.get_db)
    ):
        user = get_current_user(request, db)
        if user and user.show_tasks and title.strip() and mode in ("single", "list"):
            family_user_ids = {
                str(uid) for (uid,) in db.query(models.User.id).filter(
                    models.User.family_id == user.family_id
                ).all()
            }
            allowed_str = ",".join(uid for uid in allowed_ids if uid in family_user_ids)
            shared_flag = (is_shared == "on")
            if mode == "single":
                db.add(models.TaskItem(
                    list_id=None, family_id=user.family_id, owner_id=user.id,
                    title=title.strip(), time_slot=time_slot.strip(),
                    is_shared=shared_flag, allowed_users=allowed_str
                ))
                db.commit()
            else:
                rems = [r for r in [rem1, rem2] if r and r.strip()]
                tl = models.TaskList(
                    family_id=user.family_id, owner_id=user.id, title=title.strip(),
                    reminders_json=json.dumps(rems), is_shared=shared_flag, allowed_users=allowed_str
                )
                db.add(tl)
                db.commit()
                db.refresh(tl)
                for line in [l.strip() for l in tasks_text.splitlines() if l.strip()]:
                    db.add(models.TaskItem(list_id=tl.id, family_id=user.family_id, owner_id=user.id, title=line))
                db.commit()
        return RedirectResponse(url="/?tab=tasks", status_code=303)
    
    @app.post("/tasklist/edit/{list_id}")
    def edit_task_list(list_id: int, request: Request, title: str = Form(...), rem1: str = Form(""), rem2: str = Form(""), db: Session = Depends(database.get_db)):
        user = get_current_user(request, db)
        if not user:
            return RedirectResponse(url="/", status_code=303)
        tl = db.query(models.TaskList).filter(models.TaskList.id == list_id, models.TaskList.family_id == user.family_id).first()
        if tl and can_access_task(tl, user) and title.strip():
            tl.title = title.strip()
            tl.reminders_json = json.dumps([r for r in [rem1, rem2] if r and r.strip()])
            db.commit()
        return RedirectResponse(url="/?tab=tasks", status_code=303)
    
    @app.post("/taskitem/add/{list_id}")
    def add_task_item(list_id: int, request: Request, title: str = Form(...), time_slot: str = Form(""), db: Session = Depends(database.get_db)):
        user = get_current_user(request, db)
        if user and title.strip():
            task_list = db.query(models.TaskList).filter(
                models.TaskList.id == list_id, models.TaskList.family_id == user.family_id
            ).first()
            if task_list and can_access_task(task_list, user):
                db.add(models.TaskItem(
                    list_id=list_id, family_id=user.family_id, owner_id=user.id,
                    title=title.strip(), time_slot=time_slot.strip(),
                    is_shared=task_list.is_shared, allowed_users=task_list.allowed_users
                ))
                db.commit()
        return RedirectResponse(url="/?tab=tasks", status_code=303)
    
    @app.post("/taskitem/edit/{item_id}")
    def edit_task_item(item_id: int, request: Request, title: str = Form(...), time_slot: str = Form(""), db: Session = Depends(database.get_db)):
        user = get_current_user(request, db)
        if not user:
            return RedirectResponse(url="/", status_code=303)
        item = db.query(models.TaskItem).filter(models.TaskItem.id == item_id, models.TaskItem.family_id == user.family_id).first()
        if item and can_access_task_item(item, user, db) and title.strip():
            item.title = title.strip()
            item.time_slot = time_slot.strip()
            db.commit()
        return RedirectResponse(url="/?tab=tasks", status_code=303)
    
    @app.post("/taskitem/toggle/{item_id}")
    def toggle_task_item(item_id: int, request: Request, db: Session = Depends(database.get_db)):
        user = get_current_user(request, db)
        if not user:
            return RedirectResponse(url="/", status_code=303)
        item = db.query(models.TaskItem).filter(models.TaskItem.id == item_id, models.TaskItem.family_id == user.family_id).first()
        if user and item and can_access_task_item(item, user, db):
            if not item.is_done:
                item.is_done = True
                item.completed_at = realtime.now_msk()
                item.completed_by = user.display_name
            else:
                item.is_done = False
                item.completed_at = None
                item.completed_by = None
            db.commit()
        return RedirectResponse(url="/?tab=tasks", status_code=303)
    
    @app.post("/tasks/complete_batch")
    async def complete_tasks_batch(request: Request, db: Session = Depends(database.get_db)):
        user = get_current_user(request, db)
        if user:
            form = await request.form()
            list_id = int(form.get("list_id", 0) or 0)
            done_ids = {int(x) for x in (form.get("done_ids", "") or "").split(",") if x.strip().isdigit()}
            action = form.get("undone_action", "move_one")
            if action not in ("move_one", "move_each", "delete"):
                return RedirectResponse(url="/?tab=tasks", status_code=303)
            common_date = (form.get("common_date", "") or "").strip()
            if common_date:
                try:
                    datetime.strptime(common_date, "%Y-%m-%d")
                except ValueError:
                    return RedirectResponse(url="/?tab=tasks", status_code=303)
            split_list = (form.get("split_list", "0") == "1")
            now_dt = realtime.now_msk()
    
            if list_id > 0:
                tl = db.query(models.TaskList).filter(models.TaskList.id == list_id, models.TaskList.family_id == user.family_id).first()
                if not tl or not can_access_task(tl, user):
                    return RedirectResponse(url="/?tab=tasks", status_code=303)
                items = db.query(models.TaskItem).filter(models.TaskItem.list_id == list_id, models.TaskItem.family_id == user.family_id).all()
            else:
                tl = None
                items = db.query(models.TaskItem).filter(models.TaskItem.list_id == None, models.TaskItem.family_id == user.family_id, models.TaskItem.is_archived == False).all()
            items = [item for item in items if can_access_task_item(item, user, db)]
    
            undone_left = 0
            for it in items:
                if it.id in done_ids or it.is_done:
                    it.is_done = True
                    it.is_archived = True
                    if not it.completed_at:
                        it.completed_at = now_dt
                    if not it.completed_by:
                        it.completed_by = user.display_name
                elif not it.is_done:
                    if action == "delete":
                        db.delete(it)
                    else:
                        undone_left += 1
                        per_date = (form.get(f"date_{it.id}", "") or "").strip()
                        if per_date:
                            try:
                                datetime.strptime(per_date, "%Y-%m-%d")
                            except ValueError:
                                per_date = ""
                        it.due_date = per_date if (action == "move_each" and per_date) else common_date
                        if tl and split_list:
                            it.is_shared = tl.is_shared
                            it.allowed_users = tl.allowed_users
                            it.list_id = None
    
            if tl and (undone_left == 0 or split_list or action == "delete"):
                tl.is_archived = True
            db.commit()
        return RedirectResponse(url="/?tab=tasks", status_code=303)

    return {
        "create_smart_task": create_smart_task,
        "edit_task_list": edit_task_list,
        "add_task_item": add_task_item,
        "edit_task_item": edit_task_item,
        "toggle_task_item": toggle_task_item,
        "complete_tasks_batch": complete_tasks_batch,
    }
