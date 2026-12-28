import json
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo
from sqlalchemy import and_, update, func, or_
from sqlalchemy.orm import Session
from ..identity.models import User
from ...core.workspaces import personal_workspace_scope, workspace_owner_id
from .models import FinanceCategory, FinancePeriod, FinanceTransaction, FinanceAccount, FinanceMandatoryPayment, FinanceIncomeSchedule, FinanceAccountEntry, FinanceAccountTransfer, FinanceMandatoryPaymentRun
from .schemas import FinanceTransactionCreate, FinanceTransactionUpdate, FinanceCategoryCreate, FinanceCategoryUpdate, FinanceAccountCreate, FinanceAccountUpdate, FinanceMandatoryCreate, FinanceCycleUpdate, FinanceAccountTransferCreate, FinanceMandatoryUpdate

from .period_rules import month_day as _month_day, period_bounds, configured_close_day
from .constants import SHOPPING_FUND_NAMES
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
    close_day = getattr(user, "salary_day", None)
    if not isinstance(close_day, int) or not 1 <= close_day <= 31:
        close_day = 9
    start, end = period_bounds(today, close_day)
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
        else:
            family_scope = and_(
                family_scope,
                or_(FinanceTransaction.is_shared.is_(True), FinanceTransaction.user_id == user.id),
            )
        query = query.filter(or_(family_scope, personal_scope))
    else:
        query = query.filter(personal_scope)
    if period_id is not None:
        query = query.filter(FinanceTransaction.period_id == period_id)
    return query.order_by(FinanceTransaction.occurred_at.desc(), FinanceTransaction.id.desc()).all()


def list_archived_transactions(db: Session, user: User, limit: int = 100, offset: int = 0):
    query = db.query(FinanceTransaction).filter(FinanceTransaction.is_archived.is_(True))
    personal_scope = personal_workspace_scope(
        FinanceTransaction, user,
        shared_only=bool(getattr(user, "workspace_is_guest", False)),
    )
    if user.family_id is None:
        query = query.filter(personal_scope)
    else:
        family_scope = FinanceTransaction.family_id == user.family_id
        if getattr(user, "workspace_is_guest", False):
            family_scope = and_(family_scope, FinanceTransaction.is_shared.is_(True))
        else:
            family_scope = and_(
                family_scope,
                or_(FinanceTransaction.is_shared.is_(True), FinanceTransaction.user_id == user.id),
            )
        query = query.filter(or_(family_scope, personal_scope))
    return query.order_by(
        FinanceTransaction.occurred_at.desc(), FinanceTransaction.id.desc()
    ).offset(offset).limit(limit).all()


def create_transaction(
    db: Session, user: User, payload: FinanceTransactionCreate,
    timezone_name: str = "Europe/Moscow", *, commit: bool = True,
    use_scope_override: bool = False, scope_family_id: int | None = None,
    scope_workspace_owner_id: int | None = None, scope_is_personal: bool | None = None,
):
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
    target_family_id = scope_family_id if use_scope_override else user.family_id
    target_owner_id = (
        (scope_workspace_owner_id or workspace_owner_id(user))
        if target_family_id is None
        else (None if use_scope_override else workspace_owner_id(user))
    )
    target_is_personal = (
        scope_is_personal if scope_is_personal is not None
        else ((not bool(getattr(user, "workspace_is_guest", False)))
              if target_family_id is None else payload.is_personal)
    )
    item = FinanceTransaction(
        family_id=target_family_id, period_id=period.id if period is not None else None, user_id=user.id,
        workspace_owner_id=target_owner_id, is_shared=payload.is_shared,
        entry_type=payload.entry_type, category=payload.category.strip(),
        amount=round(payload.amount, 2), comment=payload.comment.strip(),
        is_personal=target_is_personal,
        is_salary_contribution=payload.is_salary_contribution,
        author_name=(user.display_name or user.username or "")[:120],
        occurred_at=occurred_at,
    )
    db.add(item)
    if commit:
        db.commit()
    else:
        db.flush()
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
            family_scope = and_(family_scope, FinanceTransaction.is_shared.is_(True))
        else:
            family_scope = and_(
                family_scope,
                or_(FinanceTransaction.is_shared.is_(True), FinanceTransaction.user_id == user.id),
            )
        query = query.filter(or_(family_scope, personal_scope))
    else:
        query = query.filter(personal_scope)
    item = query.first()
    if item is None:
        return None
    if item.user_id != user.id and (item.is_personal or not _can_manage_shared_finance(user)):
        raise PermissionError("Изменять операцию может её автор или владелец пространства")
    if item.family_id is None:
        personal_period_scope = and_(
            FinancePeriod.family_id.is_(None),
            FinancePeriod.workspace_owner_id == workspace_owner_id(user),
        )
        period_scope = (
            personal_period_scope if user.family_id is None
            else or_(personal_period_scope, FinancePeriod.family_id == user.family_id)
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
    if item.user_id != user.id and (
        not item.is_shared or not _can_manage_shared_finance(user)
    ):
        raise PermissionError("Изменять общую операцию может только автор или владелец пространства")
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


def archive_transaction(db: Session, user: User, transaction_id: int):
    """Soft-archive a transaction without destroying its audit trail."""
    query = db.query(FinanceTransaction).filter(
        FinanceTransaction.id == transaction_id,
        FinanceTransaction.is_archived.is_(False),
    )
    personal_scope = personal_workspace_scope(
        FinanceTransaction, user,
        shared_only=bool(getattr(user, "workspace_is_guest", False)),
    )
    if user.family_id is None:
        query = query.filter(personal_scope)
    else:
        family_scope = FinanceTransaction.family_id == user.family_id
        if getattr(user, "workspace_is_guest", False):
            family_scope = and_(family_scope, FinanceTransaction.is_shared.is_(True))
        else:
            family_scope = and_(
                family_scope,
                or_(FinanceTransaction.is_shared.is_(True), FinanceTransaction.user_id == user.id),
            )
        query = query.filter(or_(family_scope, personal_scope))
    item = query.first()
    if item is None:
        return None
    if item.user_id != user.id and (
        not item.is_shared or not _can_manage_shared_finance(user)
    ):
        raise PermissionError("Архивировать общую операцию может только автор или владелец пространства")
    period = db.get(FinancePeriod, item.period_id) if item.period_id is not None else None
    if period is not None and period.status != "open":
        raise ValueError("Операции закрытого периода нельзя архивировать")
    item.is_archived = True
    db.commit()
    db.refresh(item)
    return item


def create_category(db: Session, user: User, payload: FinanceCategoryCreate):
    item = FinanceCategory(
        family_id=user.family_id,
        workspace_owner_id=workspace_owner_id(user) if user.family_id is None else None,
        created_by=user.id, entry_type=payload.entry_type, name=payload.name.strip(),
    )
    db.add(item)
    try:
        db.commit()
    except Exception:
        db.rollback()
        raise ValueError("Такая категория уже существует")
    db.refresh(item)
    return item


def update_category(db: Session, user: User, category_id: int, payload: FinanceCategoryUpdate):
    personal_scope = personal_workspace_scope(FinanceCategory, user)
    scope = personal_scope if user.family_id is None else or_(
        FinanceCategory.family_id == user.family_id, personal_scope
    )
    item = db.query(FinanceCategory).filter(
        FinanceCategory.id == category_id, scope, FinanceCategory.is_active.is_(True)
    ).first()
    if item is None:
        return None
    if item.created_by != user.id and not _can_manage_shared_finance(user):
        raise PermissionError("Изменять категорию может её автор или владелец пространства")
    item.name = payload.name
    try:
        db.commit()
    except Exception:
        db.rollback()
        raise ValueError("Такая категория уже существует")
    db.refresh(item)
    return item


def deactivate_category(db: Session, user: User, category_id: int):
    personal_scope = personal_workspace_scope(FinanceCategory, user)
    scope = personal_scope if user.family_id is None else or_(
        FinanceCategory.family_id == user.family_id, personal_scope
    )
    item = db.query(FinanceCategory).filter(
        FinanceCategory.id == category_id, scope, FinanceCategory.is_active.is_(True)
    ).first()
    if item is None:
        return None
    if item.created_by != user.id and not _can_manage_shared_finance(user):
        raise PermissionError("Отключить категорию может её автор или владелец пространства")
    # Transactions keep their historical category text; only future selection is disabled.
    item.is_active = False
    db.commit()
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


def update_account(db: Session, user: User, account_id: int, payload: FinanceAccountUpdate):
    personal_scope = personal_workspace_scope(
        FinanceAccount, user, shared_only=bool(getattr(user, "workspace_is_guest", False))
    )
    scope = personal_scope if user.family_id is None else or_(
        FinanceAccount.family_id == user.family_id, personal_scope
    )
    item = db.query(FinanceAccount).filter(
        FinanceAccount.id == account_id, scope, FinanceAccount.is_active.is_(True),
        _account_visibility_scope(user),
    ).first()
    if item is None:
        return None
    if item.owner_id != user.id and not (
        item.is_shared and _can_manage_shared_finance(user)
    ):
        raise PermissionError("Изменять счёт может его автор или владелец пространства")
    changes = payload.model_dump(exclude_unset=True)
    if getattr(user, "workspace_is_guest", False) and changes.get("is_shared") is False:
        raise ValueError("В общем пространстве гостю доступны только общие счета")
    for field, value in changes.items():
        setattr(item, field, value.strip() if field == "name" else value)
    db.commit()
    db.refresh(item)
    return item


def deactivate_account(db: Session, user: User, account_id: int):
    personal_scope = personal_workspace_scope(
        FinanceAccount, user, shared_only=bool(getattr(user, "workspace_is_guest", False))
    )
    scope = personal_scope if user.family_id is None else or_(
        FinanceAccount.family_id == user.family_id, personal_scope
    )
    item = db.query(FinanceAccount).filter(
        FinanceAccount.id == account_id, scope, FinanceAccount.is_active.is_(True),
        _account_visibility_scope(user),
    ).first()
    if item is None:
        return None
    if item.owner_id != user.id and not (
        item.is_shared and _can_manage_shared_finance(user)
    ):
        raise PermissionError("Отключить счёт может его автор или владелец пространства")
    if item.name in (*SHOPPING_FUND_NAMES, "Общий бюджет"):
        raise ValueError("Системный счёт нельзя отключить")
    if round(float(item.balance), 2) != 0:
        raise ValueError("Перед отключением счёта переведите остаток на другой счёт")
    item.is_active = False
    db.commit()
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


def update_mandatory(db: Session, user: User, payment_id: int, payload: FinanceMandatoryUpdate):
    item = db.query(FinanceMandatoryPayment).filter(
        FinanceMandatoryPayment.id == payment_id,
        _mandatory_scope(user),
        FinanceMandatoryPayment.is_active.is_(True),
    ).first()
    if item is None:
        return None
    if item.owner_id != user.id and not (
        item.is_shared and _can_manage_shared_finance(user)
    ):
        raise PermissionError("Изменять обязательный платёж может его автор или владелец пространства")
    changes = payload.model_dump(exclude_unset=True)
    if getattr(user, "workspace_is_guest", False) and changes.get("is_shared") is False:
        raise ValueError("В общем пространстве гостю доступны только общие обязательные платежи")
    for field, value in changes.items():
        setattr(item, field, value.strip() if field in {"title", "category"} else value)
    db.commit()
    db.refresh(item)
    return item


def deactivate_mandatory(db: Session, user: User, payment_id: int):
    item = db.query(FinanceMandatoryPayment).filter(
        FinanceMandatoryPayment.id == payment_id,
        _mandatory_scope(user),
        FinanceMandatoryPayment.is_active.is_(True),
    ).first()
    if item is None:
        return None
    if item.owner_id != user.id and not (
        item.is_shared and _can_manage_shared_finance(user)
    ):
        raise PermissionError("Отключить обязательный платёж может его автор или владелец пространства")
    # Keep payment runs and linked transactions as history; only hide the
    # definition from future cycles.
    item.is_active = False
    db.commit()
    return item


def update_cycle(db: Session, user: User, payload: FinanceCycleUpdate):
    if user.family_id is None:
        if getattr(user, "workspace_is_guest", False) or not getattr(user, "workspace_is_owner", False):
            raise PermissionError("Настраивать даты поступлений может владелец личного пространства")
        if any(item.user_id != user.id for item in payload.income_dates):
            raise ValueError("В личном пространстве можно настроить поступления только своего пользователя")
        owner_id = workspace_owner_id(user)
        db.query(FinanceIncomeSchedule).filter(
            FinanceIncomeSchedule.family_id.is_(None),
            FinanceIncomeSchedule.workspace_owner_id == owner_id,
        ).delete(synchronize_session=False)
        latest_day = None
        for item in payload.income_dates:
            db.add(FinanceIncomeSchedule(
                family_id=None, workspace_owner_id=owner_id, user_id=user.id,
                day_of_month=item.day_of_month, title=item.title.strip() or "Поступление",
            ))
            latest_day = max(latest_day or 0, item.day_of_month)
        user.salary_day = latest_day
        db.commit()
        return cycle_summary(db, user)
    if not user.is_admin:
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
    if getattr(user, "workspace_is_guest", False) and user.family_id is not None:
        owner_id = workspace_owner_id(user)
        member = db.get(User, owner_id)
        schedules = db.query(FinanceIncomeSchedule).filter(
            FinanceIncomeSchedule.family_id == user.family_id,
            FinanceIncomeSchedule.user_id == owner_id,
        ).order_by(FinanceIncomeSchedule.day_of_month).all()
        income_dates = [{
            "id": item.id, "user_id": owner_id,
            "display_name": (member.display_name if member else None) or (member.username if member else "Владелец"),
            "day_of_month": item.day_of_month, "title": item.title,
        } for item in schedules]
        if not income_dates and member is not None and member.salary_day:
            income_dates.append({
                "id": None, "user_id": owner_id,
                "display_name": member.display_name or member.username,
                "day_of_month": member.salary_day, "title": "Основное поступление",
            })
        return {
            "close_day": member.salary_day if member and member.salary_day else 9,
            "contributors": [{
                "user_id": owner_id,
                "display_name": (member.display_name if member else None) or (member.username if member else "Владелец"),
                "income_dates": [{"id": item["id"], "day_of_month": item["day_of_month"], "title": item["title"]}
                                 for item in income_dates],
            }],
            "income_dates": income_dates,
            "period": serialize_period(get_or_create_current_period(
                db, user.family_id, timezone_name=timezone_name
            )),
        }
    if user.family_id is None:
        owner_id = workspace_owner_id(user)
        member = db.get(User, owner_id)
        schedules = db.query(FinanceIncomeSchedule).filter(
            FinanceIncomeSchedule.family_id.is_(None),
            FinanceIncomeSchedule.workspace_owner_id == owner_id,
        ).order_by(FinanceIncomeSchedule.day_of_month, FinanceIncomeSchedule.user_id).all()
        income_dates = [{
            "id": item.id, "user_id": owner_id,
            "display_name": (member.display_name if member else None) or (member.username if member else "Владелец"),
            "day_of_month": item.day_of_month, "title": item.title,
        } for item in schedules]
        if not income_dates and member is not None and member.salary_day:
            income_dates.append({
                "id": None, "user_id": owner_id,
                "display_name": member.display_name or member.username,
                "day_of_month": member.salary_day, "title": "Основное поступление",
            })
        return {
            "close_day": 9,
            "contributors": [{
                "user_id": owner_id,
                "display_name": (member.display_name if member else None) or (member.username if member else "Владелец"),
                "income_dates": [{"id": item["id"], "day_of_month": item["day_of_month"], "title": item["title"]}
                                 for item in income_dates],
            }],
            "income_dates": income_dates,
            "period": serialize_period(get_or_create_user_period(db, user, timezone_name=timezone_name)),
        }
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
            scope = "personal" if row.family_id is None or row.is_personal else "shared"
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
    rows = list_transactions(db, user, period_id)
    # The source query already enforces is_shared/private visibility.
    visible = rows
    members = {
        member.id: member.display_name
        for member in db.query(User).filter(User.family_id == user.family_id).all()
    }
    result = {"shared": {"income": 0.0, "expense": 0.0, "by_category": {}},
              "personal": {"income": 0.0, "expense": 0.0, "by_category": {}},
              "by_member": {}}
    for row in visible:
        scope = "personal" if row.family_id is None or row.is_personal else "shared"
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
            previous_rows = list_transactions(db, user, previous_period.id)
        else:
            previous_rows = [
                row for row in list_transactions(db, user)
                if previous_start <= row.occurred_at.date() < period.start_date
            ]
        previous_visible = previous_rows
        previous = {"shared": {"income": 0.0, "expense": 0.0},
                    "personal": {"income": 0.0, "expense": 0.0}}
        for row in previous_visible:
            scope = "personal" if row.family_id is None or row.is_personal else "shared"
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
    if user.family_id is None:
        if getattr(user, "workspace_is_guest", False) or not getattr(user, "workspace_is_owner", False):
            raise PermissionError("Закрывать личный финансовый период может только владелец пространства")
        period = get_or_create_user_period(db, user, timezone_name=timezone_name)
    else:
        if not user.is_admin:
            raise PermissionError("Закрывать финансовый период может администратор семьи")
        period = get_or_create_current_period(db, user.family_id, timezone_name=timezone_name)
    if period.status == "closed":
        raise ValueError("Период уже закрыт")
    transactions = list_transactions(db, user, period.id)
    shared = transactions if user.family_id is None else [
        item for item in transactions
        if item.family_id == user.family_id and not item.is_personal
    ]
    members = (
        {member.id: member.display_name for member in db.query(User).filter(User.family_id == user.family_id).all()}
        if user.family_id is not None else {user.id: user.display_name or user.username}
    )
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
    if user.family_id is None:
        if getattr(user, "workspace_is_guest", False) or not getattr(user, "workspace_is_owner", False):
            raise PermissionError("Открывать личный финансовый период может только владелец пространства")
        period = get_or_create_user_period(db, user, timezone_name=timezone_name)
    else:
        if not user.is_admin:
            raise PermissionError("Открывать финансовый период может администратор семьи")
        # Reopening is limited to the currently active calendar cycle.
        period = get_or_create_current_period(db, user.family_id, timezone_name=timezone_name)
    if period.status != "closed":
        raise LookupError("Текущий финансовый период не закрыт")
    period.status = "open"
    period.reopened_at = datetime.utcnow()
    # Keep closed_at/closed_by as the last-close audit metadata. A later close
    # replaces them; reopening must not erase evidence that the period was closed.
    db.commit()
    return period


def _account_scope(user: User):
    personal = personal_workspace_scope(
        FinanceAccount, user,
        shared_only=bool(getattr(user, "workspace_is_guest", False)),
    )
    return personal if user.family_id is None else or_(FinanceAccount.family_id == user.family_id, personal)

def _can_manage_shared_finance(user: User) -> bool:
    if getattr(user, "workspace_is_guest", False):
        return False
    return bool(getattr(user, "workspace_is_owner", False) or user.is_admin)


def _shared_or_owned_scope(model, user: User):
    if getattr(user, "workspace_is_guest", False):
        return model.is_shared.is_(True)
    return or_(model.is_shared.is_(True), model.owner_id == user.id)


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


# Account, shopping-fund and mandatory-payment operations are separated to keep
# the finance service focused while preserving its public import surface.
def list_accounts(*args, **kwargs):
    from .account_service import list_accounts as implementation
    return implementation(*args, **kwargs)

def ensure_shopping_funds(*args, **kwargs):
    from .account_service import ensure_shopping_funds as implementation
    return implementation(*args, **kwargs)

def transfer_general_budget_to_fund(*args, **kwargs):
    from .account_service import transfer_general_budget_to_fund as implementation
    return implementation(*args, **kwargs)

def spend_shopping_fund(*args, **kwargs):
    from .account_service import spend_shopping_fund as implementation
    return implementation(*args, **kwargs)

def adjust_account(*args, **kwargs):
    from .account_service import adjust_account as implementation
    return implementation(*args, **kwargs)

def transfer_between_accounts(*args, **kwargs):
    from .account_service import transfer_between_accounts as implementation
    return implementation(*args, **kwargs)

def list_account_entries(*args, **kwargs):
    from .account_service import list_account_entries as implementation
    return implementation(*args, **kwargs)

def list_mandatory(*args, **kwargs):
    from .account_service import list_mandatory as implementation
    return implementation(*args, **kwargs)

# Reporting and scheduled-payment operations live in a separate module.
def mandatory_overview(*args, **kwargs):
    from .analytics import mandatory_overview as implementation
    return implementation(*args, **kwargs)

def spending_forecast(*args, **kwargs):
    from .analytics import spending_forecast as implementation
    return implementation(*args, **kwargs)

def monthly_trend(*args, **kwargs):
    from .analytics import monthly_trend as implementation
    return implementation(*args, **kwargs)

def list_mandatory_runs(*args, **kwargs):
    from .analytics import list_mandatory_runs as implementation
    return implementation(*args, **kwargs)

def pay_mandatory(*args, **kwargs):
    from .analytics import pay_mandatory as implementation
    return implementation(*args, **kwargs)
