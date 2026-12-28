import json
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo
from sqlalchemy import and_, update, func, or_
from sqlalchemy.orm import Session
from ..identity.models import User
from ...core.workspaces import personal_workspace_scope, workspace_owner_id
from .models import FinanceCategory, FinancePeriod, FinanceTransaction, FinanceMandatoryPaymentRun, FinanceAccount, FinanceMandatoryPayment, FinanceIncomeSchedule, FinanceAccountEntry, FinanceAccountTransfer, FinanceMandatoryPaymentRun
from .schemas import FinanceTransactionCreate, FinanceTransactionUpdate, FinanceCategoryCreate, FinanceAccountCreate, FinanceMandatoryCreate, FinanceCycleUpdate, FinanceAccountTransferCreate

from .period_rules import month_day as _month_day, period_bounds, configured_close_day
from .account_access import account_visibility_scope as _account_visibility_scope


def get_or_create_current_period(db: Session, family_id: int, today: date | None = None,
                                timezone_name: str = "Europe/Moscow") -> FinancePeriod:
    today = today or datetime.now(ZoneInfo(timezone_name)).date()
    start, end = period_bounds(today, configured_close_day(db, family_id))
    period = db.query(FinancePeriod).filter(
        FinancePeriod.family_id == family_id,
        FinancePeriod.start_date == start,
        FinancePeriod.end_date == end,
    ).first()
    if period is None:
        period = FinancePeriod(family_id=family_id, start_date=start, end_date=end, status="open")
        db.add(period)
        db.flush()
    return period


def get_or_create_user_period(db: Session, user: User, today: date | None = None,
                               timezone_name: str = "Europe/Moscow") -> FinancePeriod:
    """Get the current period inside the selected family or personal workspace."""
    if user.family_id is not None:
        return get_or_create_current_period(db, user.family_id, today=today, timezone_name=timezone_name)
    today = today or datetime.now(ZoneInfo(timezone_name)).date()
    start, end = period_bounds(today, 9)
    owner_id = workspace_owner_id(user)
    period = db.query(FinancePeriod).filter(
        FinancePeriod.family_id.is_(None),
        FinancePeriod.workspace_owner_id == owner_id,
        FinancePeriod.start_date == start,
        FinancePeriod.end_date == end,
    ).first()
    if period is None:
        period = FinancePeriod(
            family_id=None, workspace_owner_id=owner_id,
            start_date=start, end_date=end, status="open",
        )
        db.add(period)
        db.flush()
    return period


def list_transactions(db: Session, user: User, period_id: int | None = None):
    query = db.query(FinanceTransaction).filter(FinanceTransaction.is_archived.is_(False))
    personal_scope = personal_workspace_scope(
        FinanceTransaction, user,
        shared_only=bool(getattr(user, "workspace_is_guest", False)),
    )
    if user.family_id:
        family_scope = FinanceTransaction.family_id == user.family_id
        if getattr(user, "workspace_is_guest", False):
            family_scope = and_(family_scope, FinanceTransaction.is_shared.is_(True))
        query = query.filter(or_(family_scope, personal_scope))
    else:
        query = query.filter(personal_scope)
    if period_id is not None:
        query = query.filter(FinanceTransaction.period_id == period_id)
    return query.order_by(FinanceTransaction.occurred_at.desc(), FinanceTransaction.id.desc()).all()


def create_transaction(db: Session, user: User, payload: FinanceTransactionCreate,
                       timezone_name: str = "Europe/Moscow"):
    if getattr(user, "workspace_is_guest", False) and (payload.is_personal or not payload.is_shared):
        raise ValueError("В общем пространстве гостю доступны только общие финансовые операции")
    local_now = datetime.now(ZoneInfo(timezone_name))
    occurred_on = payload.occurred_on
    if occurred_on is not None and occurred_on > local_now.date():
        raise ValueError("Нельзя добавить фактическую операцию будущей датой")
    period = get_or_create_user_period(
        db, user, today=local_now.date(), timezone_name=timezone_name
    )
    if occurred_on is not None and not period.start_date <= occurred_on <= period.end_date:
        raise ValueError(
            f"Дата операции должна входить в текущий финансовый период "
            f"({period.start_date.isoformat()} — {period.end_date.isoformat()})"
        )
    if period.status != "open":
        raise ValueError("Финансовый период закрыт")
    # Finance timestamps are stored as naive local wall time throughout this
    # module. Keep the default path consistent with explicitly backdated entries.
    occurred_at = datetime.combine(
        occurred_on or local_now.date(), local_now.time().replace(tzinfo=None)
    )
    item = FinanceTransaction(
        family_id=user.family_id, period_id=period.id if period is not None else None, user_id=user.id,
        workspace_owner_id=workspace_owner_id(user), is_shared=payload.is_shared,
        entry_type=payload.entry_type, category=payload.category.strip(),
        amount=round(payload.amount, 2), comment=payload.comment.strip(),
        is_personal=(not bool(getattr(user, "workspace_is_guest", False))) if user.family_id is None else payload.is_personal,
        is_salary_contribution=payload.is_salary_contribution,
        author_name=(user.display_name or user.username or "")[:120],
        occurred_at=occurred_at,
    )
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


def update_transaction(db: Session, user: User, transaction_id: int,
                       payload: FinanceTransactionUpdate, timezone_name: str = "Europe/Moscow"):
    query = db.query(FinanceTransaction).filter(
        FinanceTransaction.id == transaction_id,
        FinanceTransaction.is_archived.is_(False),
    )
    personal_scope = personal_workspace_scope(
        FinanceTransaction, user,
        shared_only=bool(getattr(user, "workspace_is_guest", False)),
    )
    if user.family_id:
        family_scope = FinanceTransaction.family_id == user.family_id
        if getattr(user, "workspace_is_guest", False):
            family_scope = and_(family_scope, FinanceTransaction.is_personal.is_(False))
        query = query.filter(or_(family_scope, personal_scope))
    else:
        query = query.filter(personal_scope)
    item = query.first()
    if item is None:
        return None
    if item.user_id != user.id and (item.is_personal or not _can_manage_shared_finance(user)):
        raise PermissionError("Изменять операцию может её автор или владелец пространства")
    if item.family_id is None:
        period_scope = and_(
            FinancePeriod.family_id.is_(None),
            FinancePeriod.workspace_owner_id == workspace_owner_id(user),
        )
    else:
        period_scope = FinancePeriod.family_id == user.family_id
    period = db.query(FinancePeriod).filter(
        FinancePeriod.id == item.period_id, period_scope,
    ).first()
    if period is None or period.status != "open":
        raise ValueError("Операции закрытого периода нельзя изменять")
    changes = payload.model_dump(exclude_unset=True)
    occurred_on = changes.pop("occurred_on", item.occurred_at.date())
    local_today = datetime.now(ZoneInfo(timezone_name)).date()
    if occurred_on is not None and occurred_on > local_today:
        raise ValueError("Нельзя указать будущую дату операции")
    if occurred_on is not None and period is not None and not period.start_date <= occurred_on <= period.end_date:
        raise ValueError("Дата операции должна оставаться внутри исходного финансового периода")
    combined = {
        "entry_type": changes.get("entry_type", item.entry_type),
        "category": changes.get("category", item.category),
        "amount": changes.get("amount", item.amount),
        "comment": changes.get("comment", item.comment),
        "is_personal": changes.get("is_personal", item.is_personal),
        "is_shared": changes.get("is_shared", item.is_shared),
        "is_salary_contribution": changes.get("is_salary_contribution", item.is_salary_contribution),
    }
    validated = FinanceTransactionCreate.model_validate(combined)
    if getattr(user, "workspace_is_guest", False) and (validated.is_personal or not validated.is_shared):
        raise PermissionError("В общем пространстве гостю доступны только общие финансовые операции")
    if (validated.is_personal or user.family_id is None) and item.user_id != user.id:
        raise PermissionError("Личную операцию может изменять только её автор")
    for field in ("entry_type", "category", "amount", "comment", "is_personal", "is_shared", "is_salary_contribution"):
        value = getattr(validated, field)
        if field == "is_personal" and user.family_id is None:
            value = not bool(getattr(user, "workspace_is_guest", False))
        setattr(item, field, value.strip() if field in {"category", "comment"} else value)
    if occurred_on is not None:
        original_time = item.occurred_at.time()
        item.occurred_at = datetime.combine(occurred_on, original_time)
    db.commit()
    db.refresh(item)
    return item


def create_category(db: Session, user: User, payload: FinanceCategoryCreate):
    item = FinanceCategory(
        family_id=user.family_id,
        workspace_owner_id=workspace_owner_id(user) if user.family_id is None else None,
        entry_type=payload.entry_type, name=payload.name.strip(),
    )
    db.add(item)
    try:
        db.commit()
    except Exception:
        db.rollback()
        raise ValueError("Такая категория уже существует")
    db.refresh(item)
    return item


def list_categories(db: Session, user: User):
    personal_scope = personal_workspace_scope(FinanceCategory, user)
    scope = (
        personal_scope if user.family_id is None
        else or_(FinanceCategory.family_id == user.family_id, personal_scope)
    )
    return db.query(FinanceCategory).filter(
        scope, FinanceCategory.is_active.is_(True)
    ).order_by(FinanceCategory.entry_type, FinanceCategory.name).all()


def create_account(db: Session, user: User, payload: FinanceAccountCreate):
    if getattr(user, "workspace_is_guest", False) and not payload.is_shared:
        raise ValueError("В общем пространстве гостю можно создавать только общие счета")
    item = FinanceAccount(
        family_id=user.family_id, owner_id=user.id,
        workspace_owner_id=workspace_owner_id(user),
        name=payload.name.strip(), target_amount=payload.target_amount,
        is_shared=bool(payload.is_shared),
    )
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


def create_mandatory(db: Session, user: User, payload: FinanceMandatoryCreate):
    if getattr(user, "workspace_is_guest", False) and not payload.is_shared:
        raise ValueError("В общем пространстве гостю можно создавать только общие обязательные платежи")
    item = FinanceMandatoryPayment(
        family_id=user.family_id, workspace_owner_id=workspace_owner_id(user),
        owner_id=user.id, title=payload.title.strip(),
        expected_amount=payload.expected_amount, due_day=payload.due_day,
        category=payload.category.strip(), is_shared=payload.is_shared,
    )
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


def update_cycle(db: Session, user: User, payload: FinanceCycleUpdate):
    if not user.family_id or not user.is_admin:
        raise PermissionError("Настраивать даты поступлений может администратор семьи")
    members = {member.id: member for member in db.query(User).filter(User.family_id == user.family_id).all()}
    if any(item.user_id not in members for item in payload.income_dates):
        raise ValueError("В списке есть участник не из этой семьи")
    db.query(FinanceIncomeSchedule).filter(
        FinanceIncomeSchedule.family_id == user.family_id
    ).delete(synchronize_session=False)
    latest_by_user = {}
    for item in payload.income_dates:
        db.add(FinanceIncomeSchedule(
            family_id=user.family_id, user_id=item.user_id,
            day_of_month=item.day_of_month, title=item.title.strip() or "Поступление",
        ))
        latest_by_user[item.user_id] = max(
            latest_by_user.get(item.user_id, 0), item.day_of_month
        )
    # Keep the legacy single-day field aligned to the last monthly receipt for compatibility.
    for member in members.values():
        member.salary_day = latest_by_user.get(member.id)
    db.commit()
    return cycle_summary(db, user)


def cycle_summary(db: Session, user: User, timezone_name: str = "Europe/Moscow"):
    members = db.query(User).filter(User.family_id == user.family_id).order_by(User.display_name).all()
    schedules = db.query(FinanceIncomeSchedule).filter(
        FinanceIncomeSchedule.family_id == user.family_id
    ).order_by(FinanceIncomeSchedule.day_of_month, FinanceIncomeSchedule.user_id).all()
    by_user = {}
    for item in schedules:
        by_user.setdefault(item.user_id, []).append({
            "id": item.id, "day_of_month": item.day_of_month, "title": item.title,
        })
    for member in members:
        if member.id not in by_user and member.salary_day:
            by_user[member.id] = [{
                "id": None, "day_of_month": member.salary_day, "title": "Основное поступление",
            }]
    return {
        "close_day": configured_close_day(db, user.family_id),
        "contributors": [{
            "user_id": member.id, "display_name": member.display_name,
            "income_dates": by_user.get(member.id, []),
        } for member in members],
        "income_dates": [{
            "user_id": member.id, "display_name": member.display_name, **income
        } for member in members for income in by_user.get(member.id, [])],
        "period": serialize_period(get_or_create_current_period(
            db, user.family_id, timezone_name=timezone_name
        )),
    }



def period_breakdown(db: Session, user: User, period_id: int | None = None) -> dict:
    """Aggregate visible transactions without mixing personal and family budgets."""
    if not user.family_id:
        rows = list_transactions(db, user, period_id)
        result = {"shared": {"income": 0.0, "expense": 0.0, "by_category": {}},
                  "personal": {"income": 0.0, "expense": 0.0, "by_category": {}},
                  "by_member": {}}
        for row in rows:
            scope = "personal" if row.is_personal else "shared"
            result[scope][row.entry_type] = round(result[scope][row.entry_type] + row.amount, 2)
            bucket = result[scope]["by_category"].setdefault(
                row.category, {"income": 0.0, "expense": 0.0}
            )
            bucket[row.entry_type] = round(bucket[row.entry_type] + row.amount, 2)
            member = result["by_member"].setdefault(
                str(row.user_id), {"display_name": row.author_name or "Участник",
                                   "shared_income": 0.0, "shared_expense": 0.0,
                                   "personal_income": 0.0, "personal_expense": 0.0}
            )
            member[f"{scope}_{row.entry_type}"] = round(
                member[f"{scope}_{row.entry_type}"] + row.amount, 2
            )
        for scope in ("shared", "personal"):
            expense_total = result[scope]["expense"]
            for bucket in result[scope]["by_category"].values():
                bucket["expense_share_percent"] = round(
                    bucket["expense"] / expense_total * 100, 1
                ) if expense_total else 0.0
            result[scope]["balance"] = round(
                result[scope]["income"] - result[scope]["expense"], 2
            )
        result["period"] = None
        return result
    query = db.query(FinanceTransaction).filter(
        FinanceTransaction.family_id == user.family_id,
        FinanceTransaction.is_archived.is_(False),
    )
    if period_id is not None:
        query = query.filter(FinanceTransaction.period_id == period_id)
    rows = query.order_by(FinanceTransaction.occurred_at.asc(), FinanceTransaction.id.asc()).all()
    visible = [row for row in rows if not row.is_personal or (
        not getattr(user, "workspace_is_guest", False) and row.user_id == user.id
    )]
    members = {
        member.id: member.display_name
        for member in db.query(User).filter(User.family_id == user.family_id).all()
    }
    result = {"shared": {"income": 0.0, "expense": 0.0, "by_category": {}},
              "personal": {"income": 0.0, "expense": 0.0, "by_category": {}},
              "by_member": {}}
    for row in visible:
        scope = "personal" if row.is_personal else "shared"
        result[scope][row.entry_type] = round(result[scope][row.entry_type] + row.amount, 2)
        bucket = result[scope]["by_category"].setdefault(
            row.category, {"income": 0.0, "expense": 0.0}
        )
        bucket[row.entry_type] = round(bucket[row.entry_type] + row.amount, 2)
        member = result["by_member"].setdefault(
            str(row.user_id), {"display_name": members.get(row.user_id, "Участник"),
                               "shared_income": 0.0, "shared_expense": 0.0,
                               "personal_income": 0.0, "personal_expense": 0.0}
        )
        member[f"{scope}_{row.entry_type}"] = round(
            member[f"{scope}_{row.entry_type}"] + row.amount, 2
        )
    for scope in ("shared", "personal"):
        expense_total = result[scope]["expense"]
        for bucket in result[scope]["by_category"].values():
            bucket["expense_share_percent"] = round(bucket["expense"] / expense_total * 100, 1) if expense_total else 0.0
        result[scope]["balance"] = round(
            result[scope]["income"] - result[scope]["expense"], 2
        )
    period = db.query(FinancePeriod).filter(
        FinancePeriod.id == period_id, FinancePeriod.family_id == user.family_id
    ).first() if period_id is not None else None
    if period is not None:
        previous_end = period.start_date - timedelta(days=1)
        previous_start = previous_end - (period.end_date - period.start_date)
        previous_period = db.query(FinancePeriod).filter(
            FinancePeriod.family_id == user.family_id,
            FinancePeriod.end_date < period.start_date,
        ).order_by(FinancePeriod.end_date.desc()).first()
        if previous_period is not None:
            previous_start, previous_end = previous_period.start_date, previous_period.end_date
            previous_rows = db.query(FinanceTransaction).filter(
                FinanceTransaction.family_id == user.family_id,
                FinanceTransaction.period_id == previous_period.id,
                FinanceTransaction.is_archived.is_(False),
            ).all()
        else:
            previous_rows = db.query(FinanceTransaction).filter(
                FinanceTransaction.family_id == user.family_id,
                FinanceTransaction.is_archived.is_(False),
                FinanceTransaction.occurred_at >= datetime.combine(previous_start, datetime.min.time()),
                FinanceTransaction.occurred_at < datetime.combine(period.start_date, datetime.min.time()),
            ).all()
        previous_visible = [row for row in previous_rows if not row.is_personal or (
            not getattr(user, "workspace_is_guest", False) and row.user_id == user.id
        )]
        previous = {"shared": {"income": 0.0, "expense": 0.0},
                    "personal": {"income": 0.0, "expense": 0.0}}
        for row in previous_visible:
            scope = "personal" if row.is_personal else "shared"
            previous[scope][row.entry_type] = round(previous[scope][row.entry_type] + row.amount, 2)
        result["comparison"] = {
            "previous_start": previous_start.isoformat(), "previous_end": previous_end.isoformat(),
            "shared": previous["shared"], "personal": previous["personal"],
        }
    return result


def serialize_period(period: FinancePeriod):
    return {
        "id": period.id,
        "start_date": period.start_date.isoformat(),
        "end_date": period.end_date.isoformat(),
        "status": period.status,
        "closed_at": period.closed_at.isoformat() if period.closed_at else None,
        "reopened_at": period.reopened_at.isoformat() if period.reopened_at else None,
        "close_snapshot": json.loads(period.close_snapshot_json) if period.close_snapshot_json else None,
    }


def close_period(db: Session, user: User, timezone_name: str = "Europe/Moscow"):
    if not user.family_id or not user.is_admin:
        raise PermissionError("Закрывать и открывать финансовый период может администратор семьи")
    period = get_or_create_current_period(db, user.family_id, timezone_name=timezone_name)
    if period.status == "closed":
        raise ValueError("Период уже закрыт")
    transactions = list_transactions(db, user, period.id)
    shared = [item for item in transactions if not item.is_personal]
    members = {member.id: member.display_name for member in db.query(User).filter(User.family_id == user.family_id).all()}
    category_totals = {}
    income_by_member = {}
    for item in shared:
        bucket = category_totals.setdefault(item.category, {"income": 0.0, "expense": 0.0})
        bucket[item.entry_type] = round(bucket[item.entry_type] + item.amount, 2)
        if item.entry_type == "income":
            income_by_member[item.user_id] = round(income_by_member.get(item.user_id, 0.0) + item.amount, 2)
    income = round(sum(item.amount for item in shared if item.entry_type == "income"), 2)
    expense = round(sum(item.amount for item in shared if item.entry_type == "expense"), 2)
    period.close_snapshot_json = json.dumps({
        "period_id": period.id, "start_date": period.start_date.isoformat(),
        "end_date": period.end_date.isoformat(), "income": income,
        "expense": expense, "balance": round(income - expense, 2),
        "category_totals": category_totals,
        "income_by_member": [
            {"user_id": member_id, "display_name": members.get(member_id, "Участник"), "amount": amount}
            for member_id, amount in sorted(income_by_member.items())
        ],
        "transaction_count": len(shared), "closed_by": user.id,
    }, ensure_ascii=False, separators=(",", ":"))
    period.status = "closed"
    period.closed_by = user.id
    period.closed_at = datetime.utcnow()
    db.commit()
    return period


def reopen_period(db: Session, user: User, timezone_name: str = "Europe/Moscow"):
    if not user.family_id:
        raise ValueError("Пользователь не состоит в семье")
    if not user.is_admin:
        raise PermissionError("Открывать финансовый период может администратор семьи")
    # Reopening is limited to the currently active calendar cycle. Selecting the
    # latest closed row could silently reopen an unrelated historical period.
    period = get_or_create_current_period(
        db, user.family_id, timezone_name=timezone_name
    )
    if period.status != "closed":
        raise LookupError("Текущий финансовый период не закрыт")
    period.status = "open"
    period.reopened_at = datetime.utcnow()
    # Keep closed_at/closed_by as the last-close audit metadata. A later close
    # replaces them; reopening must not erase evidence that the period was closed.
    db.commit()
    return period


def _account_scope(user: User):
    if user.family_id:
        return FinanceAccount.family_id == user.family_id
    return FinanceAccount.family_id.is_(None), FinanceAccount.owner_id == user.id

def _can_manage_shared_finance(user: User) -> bool:
    if getattr(user, "workspace_is_guest", False):
        return False
    return bool(getattr(user, "workspace_is_owner", False) or user.is_admin)


def _shared_or_owned_scope(model, user: User):
    if getattr(user, "workspace_is_guest", False):
        return model.is_shared.is_(True)
    return or_(model.is_shared.is_(True), model.owner_id == user.id)


def list_accounts(db: Session, user: User):
    personal_scope = personal_workspace_scope(
        FinanceAccount, user, shared_only=bool(getattr(user, "workspace_is_guest", False))
    )
    if user.family_id:
        scope = or_(FinanceAccount.family_id == user.family_id, personal_scope)
    else:
        scope = personal_scope
    visibility = _account_visibility_scope(user)
    return db.query(FinanceAccount).filter(
        scope, visibility, FinanceAccount.is_active.is_(True)
    ).order_by(FinanceAccount.id).all()


SHOPPING_FUND_NAMES = ("Продукты", "Дом и быт")


def ensure_shopping_funds(db: Session, user: User, timezone_name: str = "Europe/Moscow"):
    accounts = list_accounts(db, user)
    by_name = {account.name: account for account in accounts if (not user.family_id or account.is_shared)}
    changed = False
    for name in (*SHOPPING_FUND_NAMES, "Общий бюджет"):
        if name not in by_name:
            account = FinanceAccount(
                family_id=user.family_id, owner_id=user.id,
                workspace_owner_id=workspace_owner_id(user), name=name,
                balance=0, target_amount=0,
                is_shared=bool(user.family_id or getattr(user, "workspace_is_guest", False)),
            )
            db.add(account)
            db.flush()
            by_name[name] = account
            changed = True
    if changed:
        db.commit()
        for account in by_name.values():
            db.refresh(account)

    today = datetime.now(ZoneInfo(timezone_name)).date()
    if today.day < 10:
        payout = today.replace(day=10)
    elif today.day < 25:
        payout = today.replace(day=25)
    else:
        year, month = (today.year + 1, 1) if today.month == 12 else (today.year, today.month + 1)
        payout = date(year, month, 10)
    days_left = max(1, (payout - today).days)

    budget_balance = 0.0
    if user.family_id:
        period = get_or_create_current_period(db, user.family_id, today, timezone_name)
        transactions = db.query(FinanceTransaction).filter(
            FinanceTransaction.family_id == user.family_id,
            FinanceTransaction.period_id == period.id,
            FinanceTransaction.is_personal.is_(False),
            FinanceTransaction.is_archived.is_(False),
        ).all()
        budget_balance = sum(
            item.amount if item.entry_type == "income" else -item.amount
            for item in transactions
        )
    fund_total = sum(by_name[name].balance for name in SHOPPING_FUND_NAMES)
    general_balance = round(budget_balance - fund_total, 2) if user.family_id else 0.0
    if round(by_name["Общий бюджет"].balance, 2) != general_balance:
        by_name["Общий бюджет"].balance = general_balance
        db.commit()
        db.refresh(by_name["Общий бюджет"])

    return {
        "days_until_salary": days_left,
        "next_salary_date": payout.isoformat(),
        "general_budget_balance": general_balance,
        "items": [{
            "id": by_name[name].id, "name": name,
            "balance": round(by_name[name].balance, 2),
            "daily_limit": int(by_name[name].balance // days_left),
            "status": "ok" if by_name[name].balance > 0 else "empty",
        } for name in SHOPPING_FUND_NAMES],
    }


def transfer_general_budget_to_fund(
    db: Session, user: User, account_id: int, amount: float,
    timezone_name: str = "Europe/Moscow",
):
    if not isinstance(amount, (int, float)) or not 0 < amount < float("inf"):
        raise ValueError("Сумма должна быть положительной")
    overview = ensure_shopping_funds(db, user, timezone_name)
    destination = next((item for item in list_accounts(db, user)
                        if item.id == account_id and item.name in SHOPPING_FUND_NAMES and (not user.family_id or item.is_shared)), None)
    if destination is None:
        return None
    amount = round(amount, 2)
    if user.family_id is None:
        try:
            personal_after = db.execute(
                update(FinanceAccount).where(
                    FinanceAccount.id == destination.id,
                    FinanceAccount.family_id.is_(None),
                    FinanceAccount.owner_id == user.id,
                    FinanceAccount.is_active.is_(True),
                ).values(balance=func.round(FinanceAccount.balance + amount, 2))
                .returning(FinanceAccount.balance).execution_options(synchronize_session=False)
            ).scalar_one_or_none()
            if personal_after is None:
                return None
            db.add(FinanceAccountEntry(
                family_id=None, workspace_owner_id=workspace_owner_id(user), account_id=destination.id, user_id=user.id,
                action="add", amount=amount, balance_after=personal_after,
                comment="Пополнение личного фонда",
            ))
            db.commit()
            return {"account_id": destination.id, "name": destination.name,
                    "balance": round(personal_after, 2), "general_budget_balance": 0.0}
        except Exception:
            db.rollback()
            raise
    source = next((item for item in list_accounts(db, user)
                   if item.name == "Общий бюджет" and item.is_shared), None)
    if source is None:
        return None
    if source.balance < amount:
        raise ValueError("Недостаточно средств в общем бюджете для пополнения фонда")
    source_scope = FinanceAccount.family_id == user.family_id if user.family_id else FinanceAccount.family_id.is_(None)
    try:
        source_after = db.execute(
            update(FinanceAccount).where(
                FinanceAccount.id == source.id, source_scope,
                FinanceAccount.owner_id == source.owner_id,
                FinanceAccount.balance >= amount,
            ).values(balance=func.round(FinanceAccount.balance - amount, 2))
            .returning(FinanceAccount.balance).execution_options(synchronize_session=False)
        ).scalar_one_or_none()
        if source_after is None:
            raise ValueError("Недостаточно средств в общем бюджете для пополнения фонда")
        destination_after = db.execute(
            update(FinanceAccount).where(
                FinanceAccount.id == destination.id, source_scope,
                FinanceAccount.owner_id == destination.owner_id,
                FinanceAccount.is_active.is_(True),
            ).values(balance=func.round(FinanceAccount.balance + amount, 2))
            .returning(FinanceAccount.balance).execution_options(synchronize_session=False)
        ).scalar_one_or_none()
        if destination_after is None:
            raise ValueError("Не удалось пополнить выбранный фонд")
        db.add(FinanceAccountEntry(
            family_id=user.family_id, workspace_owner_id=workspace_owner_id(user), account_id=source.id, user_id=user.id,
            action="subtract", amount=amount, balance_after=source_after,
            comment="Перевод в фонд " + destination.name,
        ))
        db.flush()
        db.add(FinanceAccountEntry(
            family_id=user.family_id, workspace_owner_id=workspace_owner_id(user), account_id=destination.id, user_id=user.id,
            action="add", amount=amount, balance_after=destination_after,
            comment="Пополнение из общего бюджета",
        ))
        db.commit()
    except Exception:
        db.rollback()
        raise
    return {"account_id": destination.id, "name": destination.name,
            "balance": round(destination_after, 2),
            "general_budget_balance": round(source_after, 2)}


def spend_shopping_fund(db: Session, user: User, account_id: int, amount: float, comment: str = ""):
    if amount <= 0 or amount >= float("inf"):
        raise ValueError("Сумма списания должна быть положительной")
    account = next((item for item in list_accounts(db, user) if item.id == account_id and item.name in SHOPPING_FUND_NAMES), None)
    if account is None:
        return None
    if user.family_id:
        scope = FinanceAccount.family_id == user.family_id
    else:
        scope = FinanceAccount.family_id.is_(None)
    try:
        balance_after = db.execute(
            update(FinanceAccount).where(
                FinanceAccount.id == account_id, scope,
                FinanceAccount.owner_id == account.owner_id,
                FinanceAccount.is_active.is_(True),
                FinanceAccount.balance >= round(amount, 2),
            ).values(balance=func.round(FinanceAccount.balance - round(amount, 2), 2))
            .returning(FinanceAccount.balance).execution_options(synchronize_session=False)
        ).scalar_one_or_none()
        if balance_after is None:
            return None
        db.add(FinanceAccountEntry(
            family_id=user.family_id, workspace_owner_id=workspace_owner_id(user), account_id=account_id, user_id=user.id,
            action="subtract", amount=round(amount, 2), balance_after=balance_after,
            comment=comment[:300],
        ))
        db.flush()
        return round(balance_after, 2)
    except Exception:
        db.rollback()
        raise


def adjust_account(db: Session, user: User, account_id: int, action: str, amount: float, comment: str = ""):
    if action not in {"add", "subtract"}:
        raise ValueError("Недопустимое действие")
    if not isinstance(amount, (int, float)) or not 0 < amount < float("inf"):
        raise ValueError("Сумма должна быть положительным конечным числом")

    personal_scope = personal_workspace_scope(
        FinanceAccount, user, shared_only=bool(getattr(user, "workspace_is_guest", False))
    )
    scope = or_(FinanceAccount.family_id == user.family_id, personal_scope) if user.family_id else personal_scope
    account = db.query(FinanceAccount).filter(
        FinanceAccount.id == account_id, scope,
        FinanceAccount.is_active.is_(True),
        _account_visibility_scope(user),
    ).first()
    if account is None:
        return None

    # Apply the arithmetic in SQL instead of writing a value calculated from a
    # possibly stale ORM snapshot. The conditional subtraction is atomic too:
    # concurrent withdrawals cannot both spend the same remaining balance.
    amount_rounded = round(amount, 2)
    conditions = [
        FinanceAccount.id == account_id,
        scope,
        FinanceAccount.is_active.is_(True),
        _account_visibility_scope(user),
    ]
    if action == "subtract":
        conditions.append(FinanceAccount.balance >= amount_rounded)
        new_balance = func.round(FinanceAccount.balance - amount_rounded, 2)
    else:
        new_balance = func.round(FinanceAccount.balance + amount_rounded, 2)

    result = db.execute(
        update(FinanceAccount)
        .where(*conditions)
        .values(balance=new_balance)
        .returning(FinanceAccount.balance)
        .execution_options(synchronize_session=False)
    )
    balance_after = result.scalar_one_or_none()
    if balance_after is None:
        db.rollback()
        if action == "subtract":
            raise ValueError("Недостаточно средств на счёте")
        return None

    try:
        db.add(FinanceAccountEntry(
            family_id=user.family_id, account_id=account_id, user_id=user.id,
            action=action, amount=amount_rounded, balance_after=balance_after,
            comment=comment.strip(),
        ))
        db.commit()
        db.refresh(account)
        return account
    except Exception:
        # Keep the balance update and its audit row in one transaction. If the
        # ledger insert/commit fails, the account balance must not move alone.
        db.rollback()
        raise


def transfer_between_accounts(db: Session, user: User, payload: FinanceAccountTransferCreate):
    source_id, destination_id = payload.source_account_id, payload.destination_account_id
    personal_scope = personal_workspace_scope(
        FinanceAccount, user,
        shared_only=bool(getattr(user, "workspace_is_guest", False)),
    )
    account_scope = (
        personal_scope if user.family_id is None
        else or_(FinanceAccount.family_id == user.family_id, personal_scope)
    )
    visible_accounts = db.query(FinanceAccount).filter(
        account_scope,
        FinanceAccount.is_active.is_(True),
        FinanceAccount.id.in_([source_id, destination_id]),
        _account_visibility_scope(user),
    ).all()
    accounts = {account.id: account for account in visible_accounts}
    source, destination = accounts.get(source_id), accounts.get(destination_id)
    if source is None or destination is None:
        return None
    amount = round(payload.amount, 2)
    if amount <= 0:
        raise ValueError("Сумма перевода должна быть положительной")

    # Debit, credit, transfer record and both ledger rows must commit or
    # roll back together. Explicit rollback is important when a flush/commit
    # fails: callers may reuse the request-scoped session after handling errors.
    try:
        debited = db.execute(
            update(FinanceAccount)
            .where(
                FinanceAccount.id == source_id,
                account_scope,
                FinanceAccount.is_active.is_(True),
                _account_visibility_scope(user),
                FinanceAccount.balance >= amount,
            )
            .values(balance=func.round(FinanceAccount.balance - amount, 2))
            .returning(FinanceAccount.balance)
            .execution_options(synchronize_session=False)
        ).scalar_one_or_none()
        if debited is None:
            raise ValueError("Недостаточно средств на счёте списания")

        credited = db.execute(
            update(FinanceAccount)
            .where(
                FinanceAccount.id == destination_id,
                account_scope,
                FinanceAccount.is_active.is_(True),
                _account_visibility_scope(user),
            )
            .values(balance=func.round(FinanceAccount.balance + amount, 2))
            .returning(FinanceAccount.balance)
            .execution_options(synchronize_session=False)
        ).scalar_one_or_none()
        if credited is None:
            raise ValueError("Не удалось зачислить средства на счёт назначения")

        transfer = FinanceAccountTransfer(
            family_id=user.family_id, workspace_owner_id=workspace_owner_id(user),
            source_account_id=source_id, destination_account_id=destination_id, user_id=user.id,
            amount=amount, comment=payload.comment.strip(),
        )
        db.add(transfer)
        db.flush()
        db.add_all([
            FinanceAccountEntry(
                family_id=user.family_id, workspace_owner_id=workspace_owner_id(user), account_id=source_id, user_id=user.id,
                action="subtract", amount=amount, balance_after=debited,
                comment=payload.comment.strip(), transfer_id=transfer.id,
            ),
            FinanceAccountEntry(
                family_id=user.family_id, workspace_owner_id=workspace_owner_id(user), account_id=destination_id, user_id=user.id,
                action="add", amount=amount, balance_after=credited,
                comment=payload.comment.strip(), transfer_id=transfer.id,
            ),
        ])
        db.commit()
    except Exception:
        db.rollback()
        raise
    db.refresh(transfer)
    return {
        "id": transfer.id,
        "source_account_id": source_id,
        "destination_account_id": destination_id,
        "amount": amount,
        "source_balance": debited,
        "destination_balance": credited,
        "comment": transfer.comment,
        "created_at": transfer.created_at,
    }


def list_account_entries(db: Session, user: User, account_id: int):
    scope = FinanceAccount.family_id == user.family_id if user.family_id else FinanceAccount.family_id.is_(None)
    account = db.query(FinanceAccount).filter(
        FinanceAccount.id == account_id, scope,
        FinanceAccount.is_active.is_(True),
        _account_visibility_scope(user),
    ).first()
    if account is None:
        return None
    entry_scope = FinanceAccountEntry.family_id == user.family_id
    if user.family_id is not None:
        entry_scope = or_(
            entry_scope,
            and_(
                FinanceAccountEntry.family_id.is_(None),
                FinanceAccountEntry.workspace_owner_id == workspace_owner_id(user),
            ),
        )
    else:
        entry_scope = and_(
            FinanceAccountEntry.family_id.is_(None),
            FinanceAccountEntry.workspace_owner_id == workspace_owner_id(user),
        )
    return db.query(FinanceAccountEntry).filter(
        entry_scope, FinanceAccountEntry.account_id == account_id,
    ).order_by(FinanceAccountEntry.created_at.desc(), FinanceAccountEntry.id.desc()).all()


def _mandatory_scope(user: User):
    personal = personal_workspace_scope(
        FinanceMandatoryPayment, user,
        shared_only=bool(getattr(user, "workspace_is_guest", False)),
    )
    if user.family_id is None:
        return personal
    family_scope = and_(
        FinanceMandatoryPayment.family_id == user.family_id,
        _shared_or_owned_scope(FinanceMandatoryPayment, user),
    )
    return or_(family_scope, personal)


def list_mandatory(db: Session, user: User):
    return db.query(FinanceMandatoryPayment).filter(
        _mandatory_scope(user),
        FinanceMandatoryPayment.is_active.is_(True),
    ).order_by(FinanceMandatoryPayment.id).all()



def mandatory_overview(
    db: Session, user: User, timezone_name: str = "Europe/Moscow"
) -> dict:
    """Summarize due dates and unpaid mandatory payments for the active salary cycle."""
    today = datetime.now(ZoneInfo(timezone_name)).date()
    period = get_or_create_user_period(db, user, today, timezone_name)
    payments = list_mandatory(db, user)
    runs = list_mandatory_runs(db, user, period.id)
    paid_ids = {item.mandatory_payment_id for item in runs}
    items = []
    for payment in payments:
        candidates = []
        year, month = period.start_date.year, period.start_date.month
        while (year, month) <= (period.end_date.year, period.end_date.month):
            from calendar import monthrange
            due = date(year, month, min(payment.due_day, monthrange(year, month)[1]))
            if period.start_date <= due <= period.end_date:
                candidates.append(due)
            if month == 12:
                year, month = year + 1, 1
            else:
                month += 1
        due_date = min(candidates) if candidates else None
        is_paid = payment.id in paid_ids
        status = "paid" if is_paid else (
            "overdue" if due_date is not None and due_date < today else "upcoming"
        )
        items.append({
            "id": payment.id, "title": payment.title,
            "expected_amount": round(payment.expected_amount, 2),
            "due_day": payment.due_day,
            "due_date": due_date.isoformat() if due_date else None,
            "days_until_due": (due_date - today).days if due_date else None,
            "category": payment.category, "is_shared": payment.is_shared,
            "status": status, "paid": is_paid,
        })
    total = round(sum(item["expected_amount"] for item in items), 2)
    paid_total = round(sum(item["expected_amount"] for item in items if item["paid"]), 2)
    return {
        "period": serialize_period(period),
        "items": sorted(items, key=lambda item: (
            item["due_date"] or "9999-12-31", item["title"].casefold()
        )),
        "total": total, "paid_total": paid_total,
        "remaining_total": round(total - paid_total, 2),
        "overdue_count": sum(item["status"] == "overdue" for item in items),
    }

def spending_forecast(db: Session, user: User, timezone_name: str = "Europe/Moscow") -> dict:
    """Calculate a conservative daily spending guide from recorded balance and unpaid bills."""
    if not user.family_id:
        today = datetime.now(ZoneInfo(timezone_name)).date()
        start = today.replace(day=1)
        next_month = (start.replace(day=28) + timedelta(days=4)).replace(day=1)
        end = next_month - timedelta(days=1)
        transactions = [row for row in list_transactions(db, user)
                       if start <= row.occurred_at.date() <= end]
        income = sum(row.amount for row in transactions if row.entry_type == "income")
        expense = sum(row.amount for row in transactions if row.entry_type == "expense")
        balance = round(income - expense, 2)
        elapsed = max(1, (today - start).days + 1)
        remaining = max(0, (end - today).days + 1)
        average = round(expense / elapsed, 2)
        projected = round(balance - average * remaining, 2)
        daily_limit = round(max(0.0, balance) / remaining, 2) if remaining else 0.0
        return {
            "period": {"start_date": start.isoformat(), "end_date": end.isoformat(), "status": "open"},
            "recorded_balance": balance, "mandatory_remaining": 0.0,
            "available_after_mandatory": balance, "days_remaining": remaining,
            "elapsed_days": elapsed, "shared_expense": round(expense, 2),
            "average_daily_expense": average, "projected_period_end_balance": projected,
            "daily_spending_limit": daily_limit, "is_shortfall": balance < 0,
            "projected_is_shortfall": projected < 0,
        }
    today = datetime.now(ZoneInfo(timezone_name)).date()
    period = get_or_create_current_period(db, user.family_id, today, timezone_name)
    transactions = list_transactions(db, user, period.id)
    shared = [item for item in transactions if not item.is_personal]
    balance = round(sum(item.amount if item.entry_type == "income" else -item.amount
                        for item in shared), 2)
    shared_expense = round(sum(item.amount for item in shared if item.entry_type == "expense"), 2)
    bills = mandatory_overview(db, user, timezone_name)
    mandatory_remaining = round(float(bills.get("remaining_total", 0)), 2)
    available = round(balance - mandatory_remaining, 2)
    days_remaining = max(0, (period.end_date - today).days + 1)
    elapsed_days = max(1, (today - period.start_date).days + 1)
    average_daily_expense = round(shared_expense / elapsed_days, 2)
    projected_end_balance = round(available - average_daily_expense * days_remaining, 2)
    daily_limit = round(max(0.0, available) / days_remaining, 2) if days_remaining else 0.0
    return {
        "period": serialize_period(period),
        "recorded_balance": balance,
        "mandatory_remaining": mandatory_remaining,
        "available_after_mandatory": available,
        "days_remaining": days_remaining,
        "elapsed_days": elapsed_days,
        "shared_expense": shared_expense,
        "average_daily_expense": average_daily_expense,
        "projected_period_end_balance": projected_end_balance,
        "daily_spending_limit": daily_limit,
        "is_shortfall": available < 0,
        "projected_is_shortfall": projected_end_balance < 0,
    }



def monthly_trend(db: Session, user: User, months: int = 12,
                  timezone_name: str = "Europe/Moscow") -> dict:
    """Return family-visible monthly income/expense history, excluding other members' private entries."""
    if not user.family_id:
        today = datetime.now(ZoneInfo(timezone_name)).date()
        current_month = today.replace(day=1)
        first_index = current_month.year * 12 + current_month.month - 1 - (months - 1)
        first_year, first_month_zero = divmod(first_index, 12)
        first_month = date(first_year, first_month_zero + 1, 1)
        next_index = current_month.year * 12 + current_month.month
        next_year, next_month_zero = divmod(next_index, 12)
        after_last = date(next_year, next_month_zero + 1, 1)
        buckets = {}
        cursor = first_month
        for _ in range(months):
            key = cursor.strftime("%Y-%m")
            buckets[key] = {"month": key, "income": 0.0, "expense": 0.0, "balance": 0.0}
            index = cursor.year * 12 + cursor.month
            year, month_zero = divmod(index, 12)
            cursor = date(year, month_zero + 1, 1)
        categories = {}
        for row in list_transactions(db, user):
            if not (datetime.combine(first_month, datetime.min.time()) <= row.occurred_at
                    < datetime.combine(after_last, datetime.min.time())):
                continue
            key = row.occurred_at.strftime("%Y-%m")
            bucket = buckets[key]
            amount = round(float(row.amount), 2)
            if row.entry_type == "income":
                bucket["income"] = round(bucket["income"] + amount, 2)
                bucket["balance"] = round(bucket["balance"] + amount, 2)
            else:
                bucket["expense"] = round(bucket["expense"] + amount, 2)
                bucket["balance"] = round(bucket["balance"] - amount, 2)
                categories[row.category] = round(categories.get(row.category, 0.0) + amount, 2)
        return {
            "months": list(buckets.values()),
            "category_expenses": [
                {"category": name, "amount": amount}
                for name, amount in sorted(categories.items(), key=lambda item: (-item[1], item[0].casefold()))
            ],
        }
    today = datetime.now(ZoneInfo(timezone_name)).date()
    current_month = today.replace(day=1)
    first_index = current_month.year * 12 + current_month.month - 1 - (months - 1)
    first_year, first_month_zero = divmod(first_index, 12)
    first_month = date(first_year, first_month_zero + 1, 1)
    next_index = current_month.year * 12 + current_month.month
    next_year, next_month_zero = divmod(next_index, 12)
    after_last = date(next_year, next_month_zero + 1, 1)
    rows = db.query(FinanceTransaction).filter(
        FinanceTransaction.family_id == user.family_id,
        FinanceTransaction.is_archived.is_(False),
        FinanceTransaction.occurred_at >= datetime.combine(first_month, datetime.min.time()),
        FinanceTransaction.occurred_at < datetime.combine(after_last, datetime.min.time()),
    ).order_by(FinanceTransaction.occurred_at.asc(), FinanceTransaction.id.asc()).all()
    visible = [row for row in rows if not row.is_personal or (
        not getattr(user, "workspace_is_guest", False) and row.user_id == user.id
    )]
    buckets = {}
    cursor = first_month
    for _ in range(months):
        key = cursor.strftime("%Y-%m")
        buckets[key] = {"month": key, "income": 0.0, "expense": 0.0, "balance": 0.0}
        index = cursor.year * 12 + cursor.month
        year, month_zero = divmod(index, 12)
        cursor = date(year, month_zero + 1, 1)
    categories = {}
    for row in visible:
        key = row.occurred_at.strftime("%Y-%m")
        bucket = buckets.get(key)
        if bucket is None:
            continue
        amount = round(float(row.amount), 2)
        if row.entry_type == "income":
            bucket["income"] = round(bucket["income"] + amount, 2)
            bucket["balance"] = round(bucket["balance"] + amount, 2)
        else:
            bucket["expense"] = round(bucket["expense"] + amount, 2)
            bucket["balance"] = round(bucket["balance"] - amount, 2)
            categories[row.category] = round(categories.get(row.category, 0.0) + amount, 2)
    return {
        "months": list(buckets.values()),
        "category_expenses": [
            {"category": name, "amount": amount}
            for name, amount in sorted(categories.items(), key=lambda item: (-item[1], item[0].casefold()))
        ],
    }


def list_mandatory_runs(db: Session, user: User, period_id: int | None = None):
    """Return payment runs only for mandatory definitions visible to this member."""
    query = db.query(FinanceMandatoryPaymentRun).join(
        FinanceMandatoryPayment,
        FinanceMandatoryPayment.id == FinanceMandatoryPaymentRun.mandatory_payment_id,
    ).filter(
        _mandatory_scope(user),
        FinanceMandatoryPayment.is_active.is_(True),
        FinanceMandatoryPaymentRun.family_id == FinanceMandatoryPayment.family_id,
        or_(
            FinanceMandatoryPaymentRun.workspace_owner_id == FinanceMandatoryPayment.workspace_owner_id,
            and_(
                FinanceMandatoryPaymentRun.workspace_owner_id.is_(None),
                FinanceMandatoryPayment.workspace_owner_id.is_(None),
            ),
        ),
    )
    if period_id is not None:
        query = query.filter(FinanceMandatoryPaymentRun.period_id == period_id)
    return query.order_by(
        FinanceMandatoryPaymentRun.paid_at.desc(),
        FinanceMandatoryPaymentRun.id.desc(),
    ).all()

def pay_mandatory(db: Session, user: User, payment_id: int, timezone_name: str = "Europe/Moscow"):
    payment = db.query(FinanceMandatoryPayment).filter(
        FinanceMandatoryPayment.id == payment_id,
        _mandatory_scope(user),
        FinanceMandatoryPayment.is_active.is_(True),
    ).with_for_update().first()
    if payment is None:
        return None
import json
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo
from sqlalchemy import and_, update, func, or_
from sqlalchemy.orm import Session
from ..identity.models import User
from ...core.workspaces import personal_workspace_scope, workspace_owner_id
from .models import FinanceCategory, FinancePeriod, FinanceTransaction, FinanceMandatoryPaymentRun, FinanceAccount, FinanceMandatoryPayment, FinanceIncomeSchedule, FinanceAccountEntry, FinanceAccountTransfer, FinanceMandatoryPaymentRun
from .schemas import FinanceTransactionCreate, FinanceTransactionUpdate, FinanceCategoryCreate, FinanceAccountCreate, FinanceMandatoryCreate, FinanceCycleUpdate, FinanceAccountTransferCreate

from .period_rules import month_day as _month_day, period_bounds, configured_close_day
from .account_access import account_visibility_scope as _account_visibility_scope


def get_or_create_current_period(db: Session, family_id: int, today: date | None = None,
                                timezone_name: str = "Europe/Moscow") -> FinancePeriod:
    today = today or datetime.now(ZoneInfo(timezone_name)).date()
    start, end = period_bounds(today, configured_close_day(db, family_id))
    period = db.query(FinancePeriod).filter(
        FinancePeriod.family_id == family_id,
        FinancePeriod.start_date == start,
        FinancePeriod.end_date == end,
    ).first()
    if period is None:
        period = FinancePeriod(family_id=family_id, start_date=start, end_date=end, status="open")
        db.add(period)
        db.flush()
    return period


def get_or_create_user_period(db: Session, user: User, today: date | None = None,
                               timezone_name: str = "Europe/Moscow") -> FinancePeriod:
    """Get the current period inside the selected family or personal workspace."""
    if user.family_id is not None:
        return get_or_create_current_period(db, user.family_id, today=today, timezone_name=timezone_name)
    today = today or datetime.now(ZoneInfo(timezone_name)).date()
    start, end = period_bounds(today, 9)
    owner_id = workspace_owner_id(user)
    period = db.query(FinancePeriod).filter(
        FinancePeriod.family_id.is_(None),
        FinancePeriod.workspace_owner_id == owner_id,
        FinancePeriod.start_date == start,
        FinancePeriod.end_date == end,
    ).first()
    if period is None:
        period = FinancePeriod(
            family_id=None, workspace_owner_id=owner_id,
            start_date=start, end_date=end, status="open",
        )
        db.add(period)
        db.flush()
    return period


def list_transactions(db: Session, user: User, period_id: int | None = None):
    query = db.query(FinanceTransaction).filter(FinanceTransaction.is_archived.is_(False))
    personal_scope = personal_workspace_scope(
        FinanceTransaction, user,
        shared_only=bool(getattr(user, "workspace_is_guest", False)),
    )
    if user.family_id:
        family_scope = FinanceTransaction.family_id == user.family_id
        if getattr(user, "workspace_is_guest", False):
            family_scope = and_(family_scope, FinanceTransaction.is_shared.is_(True))
        query = query.filter(or_(family_scope, personal_scope))
    else:
        query = query.filter(personal_scope)
    if period_id is not None:
        query = query.filter(FinanceTransaction.period_id == period_id)
    return query.order_by(FinanceTransaction.occurred_at.desc(), FinanceTransaction.id.desc()).all()


def create_transaction(db: Session, user: User, payload: FinanceTransactionCreate,
                       timezone_name: str = "Europe/Moscow"):
    if getattr(user, "workspace_is_guest", False) and (payload.is_personal or not payload.is_shared):
        raise ValueError("В общем пространстве гостю доступны только общие финансовые операции")
    local_now = datetime.now(ZoneInfo(timezone_name))
    occurred_on = payload.occurred_on
    if occurred_on is not None and occurred_on > local_now.date():
        raise ValueError("Нельзя добавить фактическую операцию будущей датой")
    period = get_or_create_user_period(
        db, user, today=local_now.date(), timezone_name=timezone_name
    )
    if occurred_on is not None and not period.start_date <= occurred_on <= period.end_date:
        raise ValueError(
            f"Дата операции должна входить в текущий финансовый период "
            f"({period.start_date.isoformat()} — {period.end_date.isoformat()})"
        )
    if period.status != "open":
        raise ValueError("Финансовый период закрыт")
    # Finance timestamps are stored as naive local wall time throughout this
    # module. Keep the default path consistent with explicitly backdated entries.
    occurred_at = datetime.combine(
        occurred_on or local_now.date(), local_now.time().replace(tzinfo=None)
    )
    item = FinanceTransaction(
        family_id=user.family_id, period_id=period.id if period is not None else None, user_id=user.id,
        workspace_owner_id=workspace_owner_id(user), is_shared=payload.is_shared,
        entry_type=payload.entry_type, category=payload.category.strip(),
        amount=round(payload.amount, 2), comment=payload.comment.strip(),
        is_personal=(not bool(getattr(user, "workspace_is_guest", False))) if user.family_id is None else payload.is_personal,
        is_salary_contribution=payload.is_salary_contribution,
        author_name=(user.display_name or user.username or "")[:120],
        occurred_at=occurred_at,
    )
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


def update_transaction(db: Session, user: User, transaction_id: int,
                       payload: FinanceTransactionUpdate, timezone_name: str = "Europe/Moscow"):
    query = db.query(FinanceTransaction).filter(
        FinanceTransaction.id == transaction_id,
        FinanceTransaction.is_archived.is_(False),
    )
    personal_scope = personal_workspace_scope(
        FinanceTransaction, user,
        shared_only=bool(getattr(user, "workspace_is_guest", False)),
    )
    if user.family_id:
        family_scope = FinanceTransaction.family_id == user.family_id
        if getattr(user, "workspace_is_guest", False):
            family_scope = and_(family_scope, FinanceTransaction.is_personal.is_(False))
        query = query.filter(or_(family_scope, personal_scope))
    else:
        query = query.filter(personal_scope)
    item = query.first()
    if item is None:
        return None
    if item.user_id != user.id and (item.is_personal or not _can_manage_shared_finance(user)):
        raise PermissionError("Изменять операцию может её автор или владелец пространства")
    if item.family_id is None:
        period_scope = and_(
            FinancePeriod.family_id.is_(None),
            FinancePeriod.workspace_owner_id == workspace_owner_id(user),
        )
    else:
        period_scope = FinancePeriod.family_id == user.family_id
    period = db.query(FinancePeriod).filter(
        FinancePeriod.id == item.period_id, period_scope,
    ).first()
    if period is None or period.status != "open":
        raise ValueError("Операции закрытого периода нельзя изменять")
    changes = payload.model_dump(exclude_unset=True)
    occurred_on = changes.pop("occurred_on", item.occurred_at.date())
    local_today = datetime.now(ZoneInfo(timezone_name)).date()
    if occurred_on is not None and occurred_on > local_today:
        raise ValueError("Нельзя указать будущую дату операции")
    if occurred_on is not None and period is not None and not period.start_date <= occurred_on <= period.end_date:
        raise ValueError("Дата операции должна оставаться внутри исходного финансового периода")
    combined = {
        "entry_type": changes.get("entry_type", item.entry_type),
        "category": changes.get("category", item.category),
        "amount": changes.get("amount", item.amount),
        "comment": changes.get("comment", item.comment),
        "is_personal": changes.get("is_personal", item.is_personal),
        "is_shared": changes.get("is_shared", item.is_shared),
        "is_salary_contribution": changes.get("is_salary_contribution", item.is_salary_contribution),
    }
    validated = FinanceTransactionCreate.model_validate(combined)
    if getattr(user, "workspace_is_guest", False) and (validated.is_personal or not validated.is_shared):
        raise PermissionError("В общем пространстве гостю доступны только общие финансовые операции")
    if (validated.is_personal or user.family_id is None) and item.user_id != user.id:
        raise PermissionError("Личную операцию может изменять только её автор")
    for field in ("entry_type", "category", "amount", "comment", "is_personal", "is_shared", "is_salary_contribution"):
        value = getattr(validated, field)
        if field == "is_personal" and user.family_id is None:
            value = not bool(getattr(user, "workspace_is_guest", False))
        setattr(item, field, value.strip() if field in {"category", "comment"} else value)
    if occurred_on is not None:
        original_time = item.occurred_at.time()
        item.occurred_at = datetime.combine(occurred_on, original_time)
    db.commit()
    db.refresh(item)
    return item


def create_category(db: Session, user: User, payload: FinanceCategoryCreate):
    item = FinanceCategory(
        family_id=user.family_id,
        workspace_owner_id=workspace_owner_id(user) if user.family_id is None else None,
        entry_type=payload.entry_type, name=payload.name.strip(),
    )
    db.add(item)
    try:
        db.commit()
    except Exception:
        db.rollback()
        raise ValueError("Такая категория уже существует")
    db.refresh(item)
    return item


def list_categories(db: Session, user: User):
    personal_scope = personal_workspace_scope(FinanceCategory, user)
    scope = (
        personal_scope if user.family_id is None
        else or_(FinanceCategory.family_id == user.family_id, personal_scope)
    )
    return db.query(FinanceCategory).filter(
        scope, FinanceCategory.is_active.is_(True)
    ).order_by(FinanceCategory.entry_type, FinanceCategory.name).all()


def create_account(db: Session, user: User, payload: FinanceAccountCreate):
    if getattr(user, "workspace_is_guest", False) and not payload.is_shared:
        raise ValueError("В общем пространстве гостю можно создавать только общие счета")
    item = FinanceAccount(
        family_id=user.family_id, owner_id=user.id,
        workspace_owner_id=workspace_owner_id(user),
        name=payload.name.strip(), target_amount=payload.target_amount,
        is_shared=bool(payload.is_shared),
    )
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


def create_mandatory(db: Session, user: User, payload: FinanceMandatoryCreate):
    if getattr(user, "workspace_is_guest", False) and not payload.is_shared:
        raise ValueError("В общем пространстве гостю можно создавать только общие обязательные платежи")
    item = FinanceMandatoryPayment(
        family_id=user.family_id, workspace_owner_id=workspace_owner_id(user),
        owner_id=user.id, title=payload.title.strip(),
        expected_amount=payload.expected_amount, due_day=payload.due_day,
        category=payload.category.strip(), is_shared=payload.is_shared,
    )
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


def update_cycle(db: Session, user: User, payload: FinanceCycleUpdate):
    if not user.family_id or not user.is_admin:
        raise PermissionError("Настраивать даты поступлений может администратор семьи")
    members = {member.id: member for member in db.query(User).filter(User.family_id == user.family_id).all()}
    if any(item.user_id not in members for item in payload.income_dates):
        raise ValueError("В списке есть участник не из этой семьи")
    db.query(FinanceIncomeSchedule).filter(
        FinanceIncomeSchedule.family_id == user.family_id
    ).delete(synchronize_session=False)
    latest_by_user = {}
    for item in payload.income_dates:
        db.add(FinanceIncomeSchedule(
            family_id=user.family_id, user_id=item.user_id,
            day_of_month=item.day_of_month, title=item.title.strip() or "Поступление",
        ))
        latest_by_user[item.user_id] = max(
            latest_by_user.get(item.user_id, 0), item.day_of_month
        )
    # Keep the legacy single-day field aligned to the last monthly receipt for compatibility.
    for member in members.values():
        member.salary_day = latest_by_user.get(member.id)
    db.commit()
    return cycle_summary(db, user)


def cycle_summary(db: Session, user: User, timezone_name: str = "Europe/Moscow"):
    members = db.query(User).filter(User.family_id == user.family_id).order_by(User.display_name).all()
    schedules = db.query(FinanceIncomeSchedule).filter(
        FinanceIncomeSchedule.family_id == user.family_id
    ).order_by(FinanceIncomeSchedule.day_of_month, FinanceIncomeSchedule.user_id).all()
    by_user = {}
    for item in schedules:
        by_user.setdefault(item.user_id, []).append({
            "id": item.id, "day_of_month": item.day_of_month, "title": item.title,
        })
    for member in members:
        if member.id not in by_user and member.salary_day:
            by_user[member.id] = [{
                "id": None, "day_of_month": member.salary_day, "title": "Основное поступление",
            }]
    return {
        "close_day": configured_close_day(db, user.family_id),
        "contributors": [{
            "user_id": member.id, "display_name": member.display_name,
            "income_dates": by_user.get(member.id, []),
        } for member in members],
        "income_dates": [{
            "user_id": member.id, "display_name": member.display_name, **income
        } for member in members for income in by_user.get(member.id, [])],
        "period": serialize_period(get_or_create_current_period(
            db, user.family_id, timezone_name=timezone_name
        )),
    }



def period_breakdown(db: Session, user: User, period_id: int | None = None) -> dict:
    """Aggregate visible transactions without mixing personal and family budgets."""
    if not user.family_id:
        rows = list_transactions(db, user, period_id)
        result = {"shared": {"income": 0.0, "expense": 0.0, "by_category": {}},
                  "personal": {"income": 0.0, "expense": 0.0, "by_category": {}},
                  "by_member": {}}
        for row in rows:
            scope = "personal" if row.is_personal else "shared"
            result[scope][row.entry_type] = round(result[scope][row.entry_type] + row.amount, 2)
            bucket = result[scope]["by_category"].setdefault(
                row.category, {"income": 0.0, "expense": 0.0}
            )
            bucket[row.entry_type] = round(bucket[row.entry_type] + row.amount, 2)
            member = result["by_member"].setdefault(
                str(row.user_id), {"display_name": row.author_name or "Участник",
                                   "shared_income": 0.0, "shared_expense": 0.0,
                                   "personal_income": 0.0, "personal_expense": 0.0}
            )
            member[f"{scope}_{row.entry_type}"] = round(
                member[f"{scope}_{row.entry_type}"] + row.amount, 2
            )
        for scope in ("shared", "personal"):
            expense_total = result[scope]["expense"]
            for bucket in result[scope]["by_category"].values():
                bucket["expense_share_percent"] = round(
                    bucket["expense"] / expense_total * 100, 1
                ) if expense_total else 0.0
            result[scope]["balance"] = round(
                result[scope]["income"] - result[scope]["expense"], 2
            )
        result["period"] = None
        return result
    query = db.query(FinanceTransaction).filter(
        FinanceTransaction.family_id == user.family_id,
        FinanceTransaction.is_archived.is_(False),
    )
    if period_id is not None:
        query = query.filter(FinanceTransaction.period_id == period_id)
    rows = query.order_by(FinanceTransaction.occurred_at.asc(), FinanceTransaction.id.asc()).all()
    visible = [row for row in rows if not row.is_personal or (
        not getattr(user, "workspace_is_guest", False) and row.user_id == user.id
    )]
    members = {
        member.id: member.display_name
        for member in db.query(User).filter(User.family_id == user.family_id).all()
    }
    result = {"shared": {"income": 0.0, "expense": 0.0, "by_category": {}},
              "personal": {"income": 0.0, "expense": 0.0, "by_category": {}},
              "by_member": {}}
    for row in visible:
        scope = "personal" if row.is_personal else "shared"
        result[scope][row.entry_type] = round(result[scope][row.entry_type] + row.amount, 2)
        bucket = result[scope]["by_category"].setdefault(
            row.category, {"income": 0.0, "expense": 0.0}
        )
        bucket[row.entry_type] = round(bucket[row.entry_type] + row.amount, 2)
        member = result["by_member"].setdefault(
            str(row.user_id), {"display_name": members.get(row.user_id, "Участник"),
                               "shared_income": 0.0, "shared_expense": 0.0,
                               "personal_income": 0.0, "personal_expense": 0.0}
        )
        member[f"{scope}_{row.entry_type}"] = round(
            member[f"{scope}_{row.entry_type}"] + row.amount, 2
        )
    for scope in ("shared", "personal"):
        expense_total = result[scope]["expense"]
        for bucket in result[scope]["by_category"].values():
            bucket["expense_share_percent"] = round(bucket["expense"] / expense_total * 100, 1) if expense_total else 0.0
        result[scope]["balance"] = round(
            result[scope]["income"] - result[scope]["expense"], 2
        )
    period = db.query(FinancePeriod).filter(
        FinancePeriod.id == period_id, FinancePeriod.family_id == user.family_id
    ).first() if period_id is not None else None
    if period is not None:
        previous_end = period.start_date - timedelta(days=1)
        previous_start = previous_end - (period.end_date - period.start_date)
        previous_period = db.query(FinancePeriod).filter(
            FinancePeriod.family_id == user.family_id,
            FinancePeriod.end_date < period.start_date,
        ).order_by(FinancePeriod.end_date.desc()).first()
        if previous_period is not None:
            previous_start, previous_end = previous_period.start_date, previous_period.end_date
            previous_rows = db.query(FinanceTransaction).filter(
                FinanceTransaction.family_id == user.family_id,
                FinanceTransaction.period_id == previous_period.id,
                FinanceTransaction.is_archived.is_(False),
            ).all()
        else:
            previous_rows = db.query(FinanceTransaction).filter(
                FinanceTransaction.family_id == user.family_id,
                FinanceTransaction.is_archived.is_(False),
                FinanceTransaction.occurred_at >= datetime.combine(previous_start, datetime.min.time()),
                FinanceTransaction.occurred_at < datetime.combine(period.start_date, datetime.min.time()),
            ).all()
        previous_visible = [row for row in previous_rows if not row.is_personal or (
            not getattr(user, "workspace_is_guest", False) and row.user_id == user.id
        )]
        previous = {"shared": {"income": 0.0, "expense": 0.0},
                    "personal": {"income": 0.0, "expense": 0.0}}
        for row in previous_visible:
            scope = "personal" if row.is_personal else "shared"
            previous[scope][row.entry_type] = round(previous[scope][row.entry_type] + row.amount, 2)
        result["comparison"] = {
            "previous_start": previous_start.isoformat(), "previous_end": previous_end.isoformat(),
            "shared": previous["shared"], "personal": previous["personal"],
        }
    return result


def serialize_period(period: FinancePeriod):
    return {
        "id": period.id,
        "start_date": period.start_date.isoformat(),
        "end_date": period.end_date.isoformat(),
        "status": period.status,
        "closed_at": period.closed_at.isoformat() if period.closed_at else None,
        "reopened_at": period.reopened_at.isoformat() if period.reopened_at else None,
        "close_snapshot": json.loads(period.close_snapshot_json) if period.close_snapshot_json else None,
    }


def close_period(db: Session, user: User, timezone_name: str = "Europe/Moscow"):
    if not user.family_id or not user.is_admin:
        raise PermissionError("Закрывать и открывать финансовый период может администратор семьи")
    period = get_or_create_current_period(db, user.family_id, timezone_name=timezone_name)
    if period.status == "closed":
        raise ValueError("Период уже закрыт")
    transactions = list_transactions(db, user, period.id)
    shared = [item for item in transactions if not item.is_personal]
    members = {member.id: member.display_name for member in db.query(User).filter(User.family_id == user.family_id).all()}
    category_totals = {}
    income_by_member = {}
    for item in shared:
        bucket = category_totals.setdefault(item.category, {"income": 0.0, "expense": 0.0})
        bucket[item.entry_type] = round(bucket[item.entry_type] + item.amount, 2)
        if item.entry_type == "income":
            income_by_member[item.user_id] = round(income_by_member.get(item.user_id, 0.0) + item.amount, 2)
    income = round(sum(item.amount for item in shared if item.entry_type == "income"), 2)
    expense = round(sum(item.amount for item in shared if item.entry_type == "expense"), 2)
    period.close_snapshot_json = json.dumps({
        "period_id": period.id, "start_date": period.start_date.isoformat(),
        "end_date": period.end_date.isoformat(), "income": income,
        "expense": expense, "balance": round(income - expense, 2),
        "category_totals": category_totals,
        "income_by_member": [
            {"user_id": member_id, "display_name": members.get(member_id, "Участник"), "amount": amount}
            for member_id, amount in sorted(income_by_member.items())
        ],
        "transaction_count": len(shared), "closed_by": user.id,
    }, ensure_ascii=False, separators=(",", ":"))
    period.status = "closed"
    period.closed_by = user.id
    period.closed_at = datetime.utcnow()
    db.commit()
    return period


def reopen_period(db: Session, user: User, timezone_name: str = "Europe/Moscow"):
    if not user.family_id:
        raise ValueError("Пользователь не состоит в семье")
    if not user.is_admin:
        raise PermissionError("Открывать финансовый период может администратор семьи")
    # Reopening is limited to the currently active calendar cycle. Selecting the
    # latest closed row could silently reopen an unrelated historical period.
    period = get_or_create_current_period(
        db, user.family_id, timezone_name=timezone_name
    )
    if period.status != "closed":
        raise LookupError("Текущий финансовый период не закрыт")
    period.status = "open"
    period.reopened_at = datetime.utcnow()
    # Keep closed_at/closed_by as the last-close audit metadata. A later close
    # replaces them; reopening must not erase evidence that the period was closed.
    db.commit()
    return period


def _account_scope(user: User):
    if user.family_id:
        return FinanceAccount.family_id == user.family_id
    return FinanceAccount.family_id.is_(None), FinanceAccount.owner_id == user.id

def _can_manage_shared_finance(user: User) -> bool:
    if getattr(user, "workspace_is_guest", False):
        return False
    return bool(getattr(user, "workspace_is_owner", False) or user.is_admin)


def _shared_or_owned_scope(model, user: User):
    if getattr(user, "workspace_is_guest", False):
        return model.is_shared.is_(True)
    return or_(model.is_shared.is_(True), model.owner_id == user.id)


def list_accounts(db: Session, user: User):
    personal_scope = personal_workspace_scope(
        FinanceAccount, user, shared_only=bool(getattr(user, "workspace_is_guest", False))
    )
    if user.family_id:
        scope = or_(FinanceAccount.family_id == user.family_id, personal_scope)
    else:
        scope = personal_scope
    visibility = _account_visibility_scope(user)
    return db.query(FinanceAccount).filter(
        scope, visibility, FinanceAccount.is_active.is_(True)
    ).order_by(FinanceAccount.id).all()


SHOPPING_FUND_NAMES = ("Продукты", "Дом и быт")


def ensure_shopping_funds(db: Session, user: User, timezone_name: str = "Europe/Moscow"):
    accounts = list_accounts(db, user)
    by_name = {account.name: account for account in accounts if (not user.family_id or account.is_shared)}
    changed = False
    for name in (*SHOPPING_FUND_NAMES, "Общий бюджет"):
        if name not in by_name:
            account = FinanceAccount(
                family_id=user.family_id, owner_id=user.id,
                workspace_owner_id=workspace_owner_id(user), name=name,
                balance=0, target_amount=0,
                is_shared=bool(user.family_id or getattr(user, "workspace_is_guest", False)),
            )
            db.add(account)
            db.flush()
            by_name[name] = account
            changed = True
    if changed:
        db.commit()
        for account in by_name.values():
            db.refresh(account)

    today = datetime.now(ZoneInfo(timezone_name)).date()
    if today.day < 10:
        payout = today.replace(day=10)
    elif today.day < 25:
        payout = today.replace(day=25)
    else:
        year, month = (today.year + 1, 1) if today.month == 12 else (today.year, today.month + 1)
        payout = date(year, month, 10)
    days_left = max(1, (payout - today).days)

    budget_balance = 0.0
    if user.family_id:
        period = get_or_create_current_period(db, user.family_id, today, timezone_name)
        transactions = db.query(FinanceTransaction).filter(
            FinanceTransaction.family_id == user.family_id,
            FinanceTransaction.period_id == period.id,
            FinanceTransaction.is_personal.is_(False),
            FinanceTransaction.is_archived.is_(False),
        ).all()
        budget_balance = sum(
            item.amount if item.entry_type == "income" else -item.amount
            for item in transactions
        )
    fund_total = sum(by_name[name].balance for name in SHOPPING_FUND_NAMES)
    general_balance = round(budget_balance - fund_total, 2) if user.family_id else 0.0
    if round(by_name["Общий бюджет"].balance, 2) != general_balance:
        by_name["Общий бюджет"].balance = general_balance
        db.commit()
        db.refresh(by_name["Общий бюджет"])

    return {
        "days_until_salary": days_left,
        "next_salary_date": payout.isoformat(),
        "general_budget_balance": general_balance,
        "items": [{
            "id": by_name[name].id, "name": name,
            "balance": round(by_name[name].balance, 2),
            "daily_limit": int(by_name[name].balance // days_left),
            "status": "ok" if by_name[name].balance > 0 else "empty",
        } for name in SHOPPING_FUND_NAMES],
    }


def transfer_general_budget_to_fund(
    db: Session, user: User, account_id: int, amount: float,
    timezone_name: str = "Europe/Moscow",
):
    if not isinstance(amount, (int, float)) or not 0 < amount < float("inf"):
        raise ValueError("Сумма должна быть положительной")
    overview = ensure_shopping_funds(db, user, timezone_name)
    destination = next((item for item in list_accounts(db, user)
                        if item.id == account_id and item.name in SHOPPING_FUND_NAMES and (not user.family_id or item.is_shared)), None)
    if destination is None:
        return None
    amount = round(amount, 2)
    if user.family_id is None:
        try:
            personal_after = db.execute(
                update(FinanceAccount).where(
                    FinanceAccount.id == destination.id,
                    FinanceAccount.family_id.is_(None),
                    FinanceAccount.owner_id == user.id,
                    FinanceAccount.is_active.is_(True),
                ).values(balance=func.round(FinanceAccount.balance + amount, 2))
                .returning(FinanceAccount.balance).execution_options(synchronize_session=False)
            ).scalar_one_or_none()
            if personal_after is None:
                return None
            db.add(FinanceAccountEntry(
                family_id=None, workspace_owner_id=workspace_owner_id(user), account_id=destination.id, user_id=user.id,
                action="add", amount=amount, balance_after=personal_after,
                comment="Пополнение личного фонда",
            ))
            db.commit()
            return {"account_id": destination.id, "name": destination.name,
                    "balance": round(personal_after, 2), "general_budget_balance": 0.0}
        except Exception:
            db.rollback()
            raise
    source = next((item for item in list_accounts(db, user)
                   if item.name == "Общий бюджет" and item.is_shared), None)
    if source is None:
        return None
    if source.balance < amount:
        raise ValueError("Недостаточно средств в общем бюджете для пополнения фонда")
    source_scope = FinanceAccount.family_id == user.family_id if user.family_id else FinanceAccount.family_id.is_(None)
    try:
        source_after = db.execute(
            update(FinanceAccount).where(
                FinanceAccount.id == source.id, source_scope,
                FinanceAccount.owner_id == source.owner_id,
                FinanceAccount.balance >= amount,
            ).values(balance=func.round(FinanceAccount.balance - amount, 2))
            .returning(FinanceAccount.balance).execution_options(synchronize_session=False)
        ).scalar_one_or_none()
        if source_after is None:
            raise ValueError("Недостаточно средств в общем бюджете для пополнения фонда")
        destination_after = db.execute(
            update(FinanceAccount).where(
                FinanceAccount.id == destination.id, source_scope,
                FinanceAccount.owner_id == destination.owner_id,
                FinanceAccount.is_active.is_(True),
            ).values(balance=func.round(FinanceAccount.balance + amount, 2))
            .returning(FinanceAccount.balance).execution_options(synchronize_session=False)
        ).scalar_one_or_none()
        if destination_after is None:
            raise ValueError("Не удалось пополнить выбранный фонд")
        db.add(FinanceAccountEntry(
            family_id=user.family_id, workspace_owner_id=workspace_owner_id(user), account_id=source.id, user_id=user.id,
            action="subtract", amount=amount, balance_after=source_after,
            comment="Перевод в фонд " + destination.name,
        ))
        db.flush()
        db.add(FinanceAccountEntry(
            family_id=user.family_id, workspace_owner_id=workspace_owner_id(user), account_id=destination.id, user_id=user.id,
            action="add", amount=amount, balance_after=destination_after,
            comment="Пополнение из общего бюджета",
        ))
        db.commit()
    except Exception:
        db.rollback()
        raise
    return {"account_id": destination.id, "name": destination.name,
            "balance": round(destination_after, 2),
            "general_budget_balance": round(source_after, 2)}


def spend_shopping_fund(db: Session, user: User, account_id: int, amount: float, comment: str = ""):
    if amount <= 0 or amount >= float("inf"):
        raise ValueError("Сумма списания должна быть положительной")
    account = next((item for item in list_accounts(db, user) if item.id == account_id and item.name in SHOPPING_FUND_NAMES), None)
    if account is None:
        return None
    if user.family_id:
        scope = FinanceAccount.family_id == user.family_id
    else:
        scope = FinanceAccount.family_id.is_(None)
    try:
        balance_after = db.execute(
            update(FinanceAccount).where(
                FinanceAccount.id == account_id, scope,
                FinanceAccount.owner_id == account.owner_id,
                FinanceAccount.is_active.is_(True),
                FinanceAccount.balance >= round(amount, 2),
            ).values(balance=func.round(FinanceAccount.balance - round(amount, 2), 2))
            .returning(FinanceAccount.balance).execution_options(synchronize_session=False)
        ).scalar_one_or_none()
        if balance_after is None:
            return None
        db.add(FinanceAccountEntry(
            family_id=user.family_id, workspace_owner_id=workspace_owner_id(user), account_id=account_id, user_id=user.id,
            action="subtract", amount=round(amount, 2), balance_after=balance_after,
            comment=comment[:300],
        ))
        db.flush()
        return round(balance_after, 2)
    except Exception:
        db.rollback()
        raise


def adjust_account(db: Session, user: User, account_id: int, action: str, amount: float, comment: str = ""):
    if action not in {"add", "subtract"}:
        raise ValueError("Недопустимое действие")
    if not isinstance(amount, (int, float)) or not 0 < amount < float("inf"):
        raise ValueError("Сумма должна быть положительным конечным числом")

    personal_scope = personal_workspace_scope(
        FinanceAccount, user, shared_only=bool(getattr(user, "workspace_is_guest", False))
    )
    scope = or_(FinanceAccount.family_id == user.family_id, personal_scope) if user.family_id else personal_scope
    account = db.query(FinanceAccount).filter(
        FinanceAccount.id == account_id, scope,
        FinanceAccount.is_active.is_(True),
        _account_visibility_scope(user),
    ).first()
    if account is None:
        return None

    # Apply the arithmetic in SQL instead of writing a value calculated from a
    # possibly stale ORM snapshot. The conditional subtraction is atomic too:
    # concurrent withdrawals cannot both spend the same remaining balance.
    amount_rounded = round(amount, 2)
    conditions = [
        FinanceAccount.id == account_id,
        scope,
        FinanceAccount.is_active.is_(True),
        _account_visibility_scope(user),
    ]
    if action == "subtract":
        conditions.append(FinanceAccount.balance >= amount_rounded)
        new_balance = func.round(FinanceAccount.balance - amount_rounded, 2)
    else:
        new_balance = func.round(FinanceAccount.balance + amount_rounded, 2)

    result = db.execute(
        update(FinanceAccount)
        .where(*conditions)
        .values(balance=new_balance)
        .returning(FinanceAccount.balance)
        .execution_options(synchronize_session=False)
    )
    balance_after = result.scalar_one_or_none()
    if balance_after is None:
        db.rollback()
        if action == "subtract":
            raise ValueError("Недостаточно средств на счёте")
        return None

    try:
        db.add(FinanceAccountEntry(
            family_id=user.family_id, account_id=account_id, user_id=user.id,
            action=action, amount=amount_rounded, balance_after=balance_after,
            comment=comment.strip(),
        ))
        db.commit()
        db.refresh(account)
        return account
    except Exception:
        # Keep the balance update and its audit row in one transaction. If the
        # ledger insert/commit fails, the account balance must not move alone.
        db.rollback()
        raise


def transfer_between_accounts(db: Session, user: User, payload: FinanceAccountTransferCreate):
    source_id, destination_id = payload.source_account_id, payload.destination_account_id
    personal_scope = personal_workspace_scope(
        FinanceAccount, user,
        shared_only=bool(getattr(user, "workspace_is_guest", False)),
    )
    account_scope = (
        personal_scope if user.family_id is None
        else or_(FinanceAccount.family_id == user.family_id, personal_scope)
    )
    visible_accounts = db.query(FinanceAccount).filter(
        account_scope,
        FinanceAccount.is_active.is_(True),
        FinanceAccount.id.in_([source_id, destination_id]),
        _account_visibility_scope(user),
    ).all()
    accounts = {account.id: account for account in visible_accounts}
    source, destination = accounts.get(source_id), accounts.get(destination_id)
    if source is None or destination is None:
        return None
    amount = round(payload.amount, 2)
    if amount <= 0:
        raise ValueError("Сумма перевода должна быть положительной")

    # Debit, credit, transfer record and both ledger rows must commit or
    # roll back together. Explicit rollback is important when a flush/commit
    # fails: callers may reuse the request-scoped session after handling errors.
    try:
        debited = db.execute(
            update(FinanceAccount)
            .where(
                FinanceAccount.id == source_id,
                account_scope,
                FinanceAccount.is_active.is_(True),
                _account_visibility_scope(user),
                FinanceAccount.balance >= amount,
            )
            .values(balance=func.round(FinanceAccount.balance - amount, 2))
            .returning(FinanceAccount.balance)
            .execution_options(synchronize_session=False)
        ).scalar_one_or_none()
        if debited is None:
            raise ValueError("Недостаточно средств на счёте списания")

        credited = db.execute(
            update(FinanceAccount)
            .where(
                FinanceAccount.id == destination_id,
                account_scope,
                FinanceAccount.is_active.is_(True),
                _account_visibility_scope(user),
            )
            .values(balance=func.round(FinanceAccount.balance + amount, 2))
            .returning(FinanceAccount.balance)
            .execution_options(synchronize_session=False)
        ).scalar_one_or_none()
        if credited is None:
            raise ValueError("Не удалось зачислить средства на счёт назначения")

        transfer = FinanceAccountTransfer(
            family_id=user.family_id, workspace_owner_id=workspace_owner_id(user),
            source_account_id=source_id, destination_account_id=destination_id, user_id=user.id,
            amount=amount, comment=payload.comment.strip(),
        )
        db.add(transfer)
        db.flush()
        db.add_all([
            FinanceAccountEntry(
                family_id=user.family_id, workspace_owner_id=workspace_owner_id(user), account_id=source_id, user_id=user.id,
                action="subtract", amount=amount, balance_after=debited,
                comment=payload.comment.strip(), transfer_id=transfer.id,
            ),
            FinanceAccountEntry(
                family_id=user.family_id, workspace_owner_id=workspace_owner_id(user), account_id=destination_id, user_id=user.id,
                action="add", amount=amount, balance_after=credited,
                comment=payload.comment.strip(), transfer_id=transfer.id,
            ),
        ])
        db.commit()
    except Exception:
        db.rollback()
        raise
    db.refresh(transfer)
    return {
        "id": transfer.id,
        "source_account_id": source_id,
        "destination_account_id": destination_id,
        "amount": amount,
        "source_balance": debited,
        "destination_balance": credited,
        "comment": transfer.comment,
        "created_at": transfer.created_at,
    }


def list_account_entries(db: Session, user: User, account_id: int):
    scope = FinanceAccount.family_id == user.family_id if user.family_id else FinanceAccount.family_id.is_(None)
    account = db.query(FinanceAccount).filter(
        FinanceAccount.id == account_id, scope,
        FinanceAccount.is_active.is_(True),
        _account_visibility_scope(user),
    ).first()
    if account is None:
        return None
    entry_scope = FinanceAccountEntry.family_id == user.family_id
    if user.family_id is not None:
        entry_scope = or_(
            entry_scope,
            and_(
                FinanceAccountEntry.family_id.is_(None),
                FinanceAccountEntry.workspace_owner_id == workspace_owner_id(user),
            ),
        )
    else:
        entry_scope = and_(
            FinanceAccountEntry.family_id.is_(None),
            FinanceAccountEntry.workspace_owner_id == workspace_owner_id(user),
        )
    return db.query(FinanceAccountEntry).filter(
        entry_scope, FinanceAccountEntry.account_id == account_id,
    ).order_by(FinanceAccountEntry.created_at.desc(), FinanceAccountEntry.id.desc()).all()


def _mandatory_scope(user: User):
    personal = personal_workspace_scope(
        FinanceMandatoryPayment, user,
        shared_only=bool(getattr(user, "workspace_is_guest", False)),
    )
    if user.family_id is None:
        return personal
    family_scope = and_(
        FinanceMandatoryPayment.family_id == user.family_id,
        _shared_or_owned_scope(FinanceMandatoryPayment, user),
    )
    return or_(family_scope, personal)


def list_mandatory(db: Session, user: User):
    return db.query(FinanceMandatoryPayment).filter(
        _mandatory_scope(user),
        FinanceMandatoryPayment.is_active.is_(True),
    ).order_by(FinanceMandatoryPayment.id).all()



def mandatory_overview(
    db: Session, user: User, timezone_name: str = "Europe/Moscow"
) -> dict:
    """Summarize due dates and unpaid mandatory payments for the active salary cycle."""
    today = datetime.now(ZoneInfo(timezone_name)).date()
    period = get_or_create_user_period(db, user, today, timezone_name)
    payments = list_mandatory(db, user)
    runs = list_mandatory_runs(db, user, period.id)
    paid_ids = {item.mandatory_payment_id for item in runs}
    items = []
    for payment in payments:
        candidates = []
        year, month = period.start_date.year, period.start_date.month
        while (year, month) <= (period.end_date.year, period.end_date.month):
            from calendar import monthrange
            due = date(year, month, min(payment.due_day, monthrange(year, month)[1]))
            if period.start_date <= due <= period.end_date:
                candidates.append(due)
            if month == 12:
                year, month = year + 1, 1
            else:
                month += 1
        due_date = min(candidates) if candidates else None
        is_paid = payment.id in paid_ids
        status = "paid" if is_paid else (
            "overdue" if due_date is not None and due_date < today else "upcoming"
        )
        items.append({
            "id": payment.id, "title": payment.title,
            "expected_amount": round(payment.expected_amount, 2),
            "due_day": payment.due_day,
            "due_date": due_date.isoformat() if due_date else None,
            "days_until_due": (due_date - today).days if due_date else None,
            "category": payment.category, "is_shared": payment.is_shared,
            "status": status, "paid": is_paid,
        })
    total = round(sum(item["expected_amount"] for item in items), 2)
    paid_total = round(sum(item["expected_amount"] for item in items if item["paid"]), 2)
    return {
        "period": serialize_period(period),
        "items": sorted(items, key=lambda item: (
            item["due_date"] or "9999-12-31", item["title"].casefold()
        )),
        "total": total, "paid_total": paid_total,
        "remaining_total": round(total - paid_total, 2),
        "overdue_count": sum(item["status"] == "overdue" for item in items),
    }

def spending_forecast(db: Session, user: User, timezone_name: str = "Europe/Moscow") -> dict:
    """Calculate a conservative daily spending guide from recorded balance and unpaid bills."""
    if not user.family_id:
        today = datetime.now(ZoneInfo(timezone_name)).date()
        start = today.replace(day=1)
        next_month = (start.replace(day=28) + timedelta(days=4)).replace(day=1)
        end = next_month - timedelta(days=1)
        transactions = [row for row in list_transactions(db, user)
                       if start <= row.occurred_at.date() <= end]
        income = sum(row.amount for row in transactions if row.entry_type == "income")
        expense = sum(row.amount for row in transactions if row.entry_type == "expense")
        balance = round(income - expense, 2)
        elapsed = max(1, (today - start).days + 1)
        remaining = max(0, (end - today).days + 1)
        average = round(expense / elapsed, 2)
        projected = round(balance - average * remaining, 2)
        daily_limit = round(max(0.0, balance) / remaining, 2) if remaining else 0.0
        return {
            "period": {"start_date": start.isoformat(), "end_date": end.isoformat(), "status": "open"},
            "recorded_balance": balance, "mandatory_remaining": 0.0,
            "available_after_mandatory": balance, "days_remaining": remaining,
            "elapsed_days": elapsed, "shared_expense": round(expense, 2),
            "average_daily_expense": average, "projected_period_end_balance": projected,
            "daily_spending_limit": daily_limit, "is_shortfall": balance < 0,
            "projected_is_shortfall": projected < 0,
        }
    today = datetime.now(ZoneInfo(timezone_name)).date()
    period = get_or_create_current_period(db, user.family_id, today, timezone_name)
    transactions = list_transactions(db, user, period.id)
    shared = [item for item in transactions if not item.is_personal]
    balance = round(sum(item.amount if item.entry_type == "income" else -item.amount
                        for item in shared), 2)
    shared_expense = round(sum(item.amount for item in shared if item.entry_type == "expense"), 2)
    bills = mandatory_overview(db, user, timezone_name)
    mandatory_remaining = round(float(bills.get("remaining_total", 0)), 2)
    available = round(balance - mandatory_remaining, 2)
    days_remaining = max(0, (period.end_date - today).days + 1)
    elapsed_days = max(1, (today - period.start_date).days + 1)
    average_daily_expense = round(shared_expense / elapsed_days, 2)
    projected_end_balance = round(available - average_daily_expense * days_remaining, 2)
    daily_limit = round(max(0.0, available) / days_remaining, 2) if days_remaining else 0.0
    return {
        "period": serialize_period(period),
        "recorded_balance": balance,
        "mandatory_remaining": mandatory_remaining,
        "available_after_mandatory": available,
        "days_remaining": days_remaining,
        "elapsed_days": elapsed_days,
        "shared_expense": shared_expense,
        "average_daily_expense": average_daily_expense,
        "projected_period_end_balance": projected_end_balance,
        "daily_spending_limit": daily_limit,
        "is_shortfall": available < 0,
        "projected_is_shortfall": projected_end_balance < 0,
    }



def monthly_trend(db: Session, user: User, months: int = 12,
                  timezone_name: str = "Europe/Moscow") -> dict:
    """Return family-visible monthly income/expense history, excluding other members' private entries."""
    if not user.family_id:
        today = datetime.now(ZoneInfo(timezone_name)).date()
        current_month = today.replace(day=1)
        first_index = current_month.year * 12 + current_month.month - 1 - (months - 1)
        first_year, first_month_zero = divmod(first_index, 12)
        first_month = date(first_year, first_month_zero + 1, 1)
        next_index = current_month.year * 12 + current_month.month
        next_year, next_month_zero = divmod(next_index, 12)
        after_last = date(next_year, next_month_zero + 1, 1)
        buckets = {}
        cursor = first_month
        for _ in range(months):
            key = cursor.strftime("%Y-%m")
            buckets[key] = {"month": key, "income": 0.0, "expense": 0.0, "balance": 0.0}
            index = cursor.year * 12 + cursor.month
            year, month_zero = divmod(index, 12)
            cursor = date(year, month_zero + 1, 1)
        categories = {}
        for row in list_transactions(db, user):
            if not (datetime.combine(first_month, datetime.min.time()) <= row.occurred_at
                    < datetime.combine(after_last, datetime.min.time())):
                continue
            key = row.occurred_at.strftime("%Y-%m")
            bucket = buckets[key]
            amount = round(float(row.amount), 2)
            if row.entry_type == "income":
                bucket["income"] = round(bucket["income"] + amount, 2)
                bucket["balance"] = round(bucket["balance"] + amount, 2)
            else:
                bucket["expense"] = round(bucket["expense"] + amount, 2)
                bucket["balance"] = round(bucket["balance"] - amount, 2)
                categories[row.category] = round(categories.get(row.category, 0.0) + amount, 2)
        return {
            "months": list(buckets.values()),
            "category_expenses": [
                {"category": name, "amount": amount}
                for name, amount in sorted(categories.items(), key=lambda item: (-item[1], item[0].casefold()))
            ],
        }
    today = datetime.now(ZoneInfo(timezone_name)).date()
    current_month = today.replace(day=1)
    first_index = current_month.year * 12 + current_month.month - 1 - (months - 1)
    first_year, first_month_zero = divmod(first_index, 12)
    first_month = date(first_year, first_month_zero + 1, 1)
    next_index = current_month.year * 12 + current_month.month
    next_year, next_month_zero = divmod(next_index, 12)
    after_last = date(next_year, next_month_zero + 1, 1)
    rows = db.query(FinanceTransaction).filter(
        FinanceTransaction.family_id == user.family_id,
        FinanceTransaction.is_archived.is_(False),
        FinanceTransaction.occurred_at >= datetime.combine(first_month, datetime.min.time()),
        FinanceTransaction.occurred_at < datetime.combine(after_last, datetime.min.time()),
    ).order_by(FinanceTransaction.occurred_at.asc(), FinanceTransaction.id.asc()).all()
    visible = [row for row in rows if not row.is_personal or (
        not getattr(user, "workspace_is_guest", False) and row.user_id == user.id
    )]
    buckets = {}
    cursor = first_month
    for _ in range(months):
        key = cursor.strftime("%Y-%m")
        buckets[key] = {"month": key, "income": 0.0, "expense": 0.0, "balance": 0.0}
        index = cursor.year * 12 + cursor.month
        year, month_zero = divmod(index, 12)
        cursor = date(year, month_zero + 1, 1)
    categories = {}
    for row in visible:
        key = row.occurred_at.strftime("%Y-%m")
        bucket = buckets.get(key)
        if bucket is None:
            continue
        amount = round(float(row.amount), 2)
        if row.entry_type == "income":
            bucket["income"] = round(bucket["income"] + amount, 2)
            bucket["balance"] = round(bucket["balance"] + amount, 2)
        else:
            bucket["expense"] = round(bucket["expense"] + amount, 2)
            bucket["balance"] = round(bucket["balance"] - amount, 2)
            categories[row.category] = round(categories.get(row.category, 0.0) + amount, 2)
    return {
        "months": list(buckets.values()),
        "category_expenses": [
            {"category": name, "amount": amount}
            for name, amount in sorted(categories.items(), key=lambda item: (-item[1], item[0].casefold()))
        ],
    }


def list_mandatory_runs(db: Session, user: User, period_id: int | None = None):
    """Return payment runs only for mandatory definitions visible to this member."""
    query = db.query(FinanceMandatoryPaymentRun).join(
        FinanceMandatoryPayment,
        FinanceMandatoryPayment.id == FinanceMandatoryPaymentRun.mandatory_payment_id,
    ).filter(
        _mandatory_scope(user),
        FinanceMandatoryPayment.is_active.is_(True),
        FinanceMandatoryPaymentRun.family_id == FinanceMandatoryPayment.family_id,
        or_(
            FinanceMandatoryPaymentRun.workspace_owner_id == FinanceMandatoryPayment.workspace_owner_id,
            and_(
                FinanceMandatoryPaymentRun.workspace_owner_id.is_(None),
                FinanceMandatoryPayment.workspace_owner_id.is_(None),
            ),
        ),
    )
    if period_id is not None:
        query = query.filter(FinanceMandatoryPaymentRun.period_id == period_id)
    return query.order_by(
        FinanceMandatoryPaymentRun.paid_at.desc(),
        FinanceMandatoryPaymentRun.id.desc(),
    ).all()

def pay_mandatory(db: Session, user: User, payment_id: int, timezone_name: str = "Europe/Moscow"):
    payment = db.query(FinanceMandatoryPayment).filter(
        FinanceMandatoryPayment.id == payment_id,
        _mandatory_scope(user),
        FinanceMandatoryPayment.is_active.is_(True),
    ).with_for_update().first()
    if payment is None:
        return None
    period = get_or_create_user_period(db, user, timezone_name=timezone_name)
    if period.status != "open":
        raise ValueError("Финансовый период закрыт")
    run_owner_id = payment.workspace_owner_id or (
        workspace_owner_id(user) if payment.family_id is None else None
    )
    existing = db.query(FinanceMandatoryPaymentRun).filter(
        FinanceMandatoryPaymentRun.family_id == payment.family_id,
        FinanceMandatoryPaymentRun.workspace_owner_id == run_owner_id,
        FinanceMandatoryPaymentRun.mandatory_payment_id == payment.id,
        FinanceMandatoryPaymentRun.period_id == period.id,
    ).first()
    if existing is not None:
        raise ValueError("Этот обязательный платёж уже отмечен оплаченным в текущем периоде")
    transaction = FinanceTransaction(
        family_id=payment.family_id, period_id=period.id, user_id=user.id,
        workspace_owner_id=run_owner_id, is_shared=payment.is_shared,
        entry_type="expense", category=payment.category,
        amount=round(payment.expected_amount, 2),
        comment=f"Оплата: {payment.title}",
        is_personal=(not bool(getattr(user, "workspace_is_guest", False))) if payment.family_id is None else not payment.is_shared,
        is_salary_contribution=False,
        author_name=(user.display_name or user.username or "")[:120],
    )
    db.add(transaction)
    db.flush()
    run = FinanceMandatoryPaymentRun(
        family_id=payment.family_id, workspace_owner_id=run_owner_id,
        mandatory_payment_id=payment.id,
        period_id=period.id, transaction_id=transaction.id, paid_by=user.id,
    )
    db.add(run)
    try:
        db.commit()
    except Exception:
        db.rollback()
        raise ValueError("Не удалось записать оплату; проверьте, не была ли она уже проведена")
    db.refresh(run)
    return run
