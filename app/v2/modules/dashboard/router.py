from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from ...modules.family.models import WorkspaceAccess
from ...modules.family.service import get_family_overview
from ...modules.finance import service as finance_service
from ...core.workspaces import resolve_workspace_actor
from ...modules.identity.models import User
from ...modules.tasks.service import list_family_tasks, serialize_task
from ...modules.calendar.service import list_family_events, serialize_event
from ...modules.shopping.service import list_items, serialize_item, store_summary
from ...modules.meals.service import list_week, list_dated_slots
from ...modules.recipes.service import list_recipes, serialize_recipe
from ...modules.birthdays.service import list_birthdays
from ...modules.health.module import list_health_records, list_upcoming_reminders
from ...modules.home.module import list_home_items, list_home_reminders


def build_dashboard_router(session_dependency):
    router = APIRouter(prefix="/api/v2/dashboard", tags=["dashboard"])
    workspace_actor = resolve_workspace_actor(session_dependency)

    @router.get("/snapshot")
    def get_dashboard_snapshot(
        request: Request,
        actor=Depends(workspace_actor),
        db: Session = Depends(session_dependency),
    ):
        user = actor.user
        permissions = actor.permissions
        settings = request.app.state.settings
        try:
            today = datetime.now(ZoneInfo(settings.timezone_name)).date()
        except Exception:
            today = datetime.now(ZoneInfo("UTC")).date()

        tasks = list_family_tasks(db, user, include_completed=True) if permissions.get("can_tasks") else []
        events = list_family_events(
            db, user,
            from_at=datetime.combine(today, time.min),
            to_at=datetime.combine(today + timedelta(days=30), time.max),
        ) if permissions.get("can_tasks") else []
        open_tasks = [task for task in tasks if not task.is_completed]
        completed_tasks = [task for task in tasks if task.is_completed]
        shopping_items = [
            item for item in list_items(db, user, include_purchased=True)
            if item.receipt_id is None
        ] if permissions.get("can_shopping") else []
        shopping_active_count = sum(1 for item in shopping_items if not item.is_purchased)
        weekly_meals = list_week(db, user) if permissions.get("can_shopping") else []
        # Meal plans can be scheduled up to a year ahead (the recipe date picker uses the same horizon).
        dated_meals = list_dated_slots(db, user, today, today + timedelta(days=366)) if permissions.get("can_shopping") else []
        recipes = list_recipes(db, user) if permissions.get("can_recipes") else []
        finance_summary = None
        shopping_funds = None
        vehicle_funds = None
        if permissions.get("can_finance"):
            # Snapshot is read-only: fund initialization and budget reconciliation
            # belong to explicit finance mutations/setup, never a dashboard GET.
            finance_accounts = finance_service.list_accounts(db, user)
            visible_accounts = [
                account for account in finance_accounts
                if (user.family_id is None or account.is_shared)
            ]
            account_by_name = {account.name: account for account in visible_accounts}
            shopping_funds = {
                "items": [
                    {"id": account_by_name[name].id, "name": name,
                     "balance": round(float(account_by_name[name].balance), 2)}
                    for name in ("Продукты", "Дом и быт")
                    if name in account_by_name
                ],
            }
            # ensure_shopping_funds creates all account rows, but its returned
            # items intentionally contain shopping funds only. Read vehicle funds
            # from the complete visible account list instead of that partial summary.
            vehicle_funds = {
                "items": [
                    {"id": account_by_name[name].id, "name": name,
                     "balance": round(float(account_by_name[name].balance), 2)}
                    for name in ("Бензин", "ТО и ремонт")
                    if name in account_by_name
                ],
                "general_budget_balance": round(float(account_by_name["Общий бюджет"].balance), 2)
                    if "Общий бюджет" in account_by_name else None,
            }
            if user.family_id is not None:
                current_period = finance_service.get_or_create_current_period(
                    db, user.family_id, today=today,
                    timezone_name=settings.timezone_name,
                )
                _, cycle_mode = finance_service.configured_cycle_settings(
                    db, family_id=user.family_id, owner_id=finance_service.workspace_owner_id(user)
                )
                income_period = (
                    finance_service.get_or_create_transaction_period(
                        db, user, "income", current_period.start_date, settings.timezone_name
                    ) if cycle_mode == "salary_overlap" else current_period
                )
                expense_rows = [
                    item for item in finance_service.list_transactions(db, user, current_period.id)
                    if item.entry_type == "expense"
                ]
                income_rows = [
                    item for item in finance_service.list_transactions(db, user, income_period.id)
                    if item.entry_type == "income"
                ]
                finance_transactions = income_rows + expense_rows
                shared_transactions = [item for item in finance_transactions if not item.is_personal]
                personal_transactions = [
                    item for item in finance_transactions
                    if item.is_personal and item.user_id == user.id
                ]
                finance_summary = {
                    "period": finance_service.serialize_period(current_period),
                    "income": round(sum(item.amount for item in shared_transactions if item.entry_type == "income"), 2),
                    "expense": round(sum(item.amount for item in shared_transactions if item.entry_type == "expense"), 2),
                    "balance": round(sum(item.amount if item.entry_type == "income" else -item.amount for item in shared_transactions), 2),
                    "personal_income": round(sum(item.amount for item in personal_transactions if item.entry_type == "income"), 2),
                    "personal_expense": round(sum(item.amount for item in personal_transactions if item.entry_type == "expense"), 2),
                }
            else:
                finance_transactions = finance_service.list_transactions(db, user)
                income = round(sum(item.amount for item in finance_transactions if item.entry_type == "income"), 2)
                expense = round(sum(item.amount for item in finance_transactions if item.entry_type == "expense"), 2)
                finance_summary = {
                    "period": None, "income": 0, "expense": 0,
                    "balance": round(income - expense, 2),
                    "personal_income": round(sum(item.amount for item in finance_transactions
                                                 if item.entry_type == "income" and item.is_personal), 2),
                    "personal_expense": round(sum(item.amount for item in finance_transactions
                                                  if item.entry_type == "expense" and item.is_personal), 2),
                }
        family = get_family_overview(db, user) if permissions.get("can_home") and user.family_id is not None else None
        # Family members and explicitly invited workspace guests form one
        # visible workspace roster. Count unique IDs so an invited family
        # member is not counted twice and author labels also appear for a
        # one-person family that has invited an external guest.
        workspace_member_ids = set(
            db.scalars(select(User.id).where(User.family_id == user.family_id)).all()
        ) if user.family_id is not None else {actor.context.owner_id}
        invited_member_ids = db.scalars(select(WorkspaceAccess.member_id).where(
            WorkspaceAccess.owner_id == actor.context.owner_id,
            WorkspaceAccess.is_active.is_(True),
        )).all()
        workspace_member_ids.update(invited_member_ids)
        workspace_member_count = max(1, len(workspace_member_ids))
        serialized_events = [serialize_event(event) for event in events]
        serialized_tasks = [serialize_task(task, db) for task in open_tasks[:8]]
        birthday_items = list_birthdays(db, user, today) if permissions.get("can_home") else []
        health_items = list_health_records(db, user) if permissions.get("can_health") else []
        health_reminders = list_upcoming_reminders(db, user, today) if permissions.get("can_health") else []
        home_items = list_home_items(db, user) if permissions.get("can_home") else []
        home_reminders = list_home_reminders(db, user, today) if permissions.get("can_home") else []
        priorities = []
        local_now = datetime.now(ZoneInfo(settings.timezone_name)).replace(tzinfo=None)
        for task in open_tasks:
            if task.due_at is not None and task.due_at.date() <= today:
                overdue = task.due_at < local_now
                priorities.append({
                    "kind": "task", "title": task.title,
                    "detail": "Просрочено" if overdue else "Задача",
                    "starts_at": task.due_at.isoformat(),
                })
        for event in events:
            if event.starts_at.date() == today:
                priorities.append({
                    "kind": "event", "title": event.title, "detail": "Событие",
                    "starts_at": event.starts_at.isoformat(),
                })
        for meal in dated_meals:
            if meal["plan_date"] == today.isoformat():
                meal_label = {"breakfast": "Завтрак", "lunch": "Обед", "dinner": "Ужин", "holiday": "Праздничный стол"}.get(meal["meal_type"], "Приём пищи")
                priorities.append({
                    "kind": "meal", "title": meal["recipe_title"] or meal["custom_title"] or "Блюдо",
                    "detail": "Меню · " + meal_label, "starts_at": today.isoformat() + "T12:00:00",
                })
        for birthday in birthday_items:
            if birthday["days_until"] == 0:
                priorities.append({
                    "kind": "birthday", "title": birthday["person_name"],
                    "detail": "День рождения", "starts_at": "",
                })
        priorities.sort(key=lambda item: (not bool(item["starts_at"]), item["starts_at"], item["title"].casefold()))
        return {
            "date": today.isoformat(),
            "current_user_id": user.id,
            "priority_items": priorities,
            "calendar_events": serialized_events,
            "tasks": {
                "open": len(open_tasks),
                "completed": len(completed_tasks),
                "items": serialized_tasks,
            },
            "finance": finance_summary,
            "shopping_funds": shopping_funds,
            "vehicle_funds": vehicle_funds,
            "shopping": {
                "active_count": shopping_active_count,
                "items": [serialize_item(item) for item in shopping_items],
                "stores": store_summary(db, user) if permissions.get("can_shopping") else [],
            },
            "meals": {
                "week": weekly_meals,
                "today": [item for item in weekly_meals if item["day_index"] == today.weekday()],
                "dated": dated_meals,
                "recipes": [serialize_recipe(recipe) for recipe in recipes[:100]],
            },
            "birthdays": {"items": birthday_items[:8]},
            "health": {"items": health_items[:20]},
            "health_reminders": health_reminders[:8],
            "home": {"items": home_items[:30]},
            "home_reminders": home_reminders[:8],
            "family": family,
            "workspace_member_count": workspace_member_count,
            "empty_state": not bool(
                open_tasks or events or shopping_items or weekly_meals or dated_meals
                or recipes or birthday_items or health_items or health_reminders
                or home_items or home_reminders
            ),
        }

    return router
