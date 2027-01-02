"""Shared finance repository helpers for periods, transactions, and workspace scopes."""
import json
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo
from sqlalchemy import and_, or_
from sqlalchemy.orm import Session
from ..identity.models import User
from ...core.workspaces import personal_workspace_scope, workspace_owner_id
from .models import FinancePeriod, FinanceTransaction, FinanceAccount, FinanceMandatoryPayment
from .period_rules import month_day, period_bounds, configured_cycle_settings, transaction_bounds

def get_or_create_current_period(db: Session, family_id: int, today: date | None = None,
                                timezone_name: str = "Europe/Moscow") -> FinancePeriod:
    today = today or datetime.now(ZoneInfo(timezone_name)).date()
    close_day, cycle_mode = configured_cycle_settings(db, family_id=family_id)
    start, end = period_bounds(today, close_day)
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

def get_or_create_transaction_period(db: Session, user: User, entry_type: str, occurred_on: date,
                                     timezone_name: str = "Europe/Moscow",
                                     use_scope_override: bool = False,
                                     scope_family_id: int | None = None,
                                     scope_workspace_owner_id: int | None = None) -> FinancePeriod:
    """Assign a transaction date to its configured period within the selected workspace scope."""
    family_id = scope_family_id if use_scope_override else user.family_id
    owner_id = scope_workspace_owner_id if use_scope_override else workspace_owner_id(user)
    close_day, cycle_mode = configured_cycle_settings(db, family_id=family_id, owner_id=owner_id)
    if entry_type == "income" and cycle_mode == "salary_overlap":
        start = month_day(occurred_on.year, occurred_on.month, close_day) + timedelta(days=1)
        next_year, next_month = (occurred_on.year + 1, 1) if occurred_on.month == 12 else (occurred_on.year, occurred_on.month + 1)
        end = month_day(next_year, next_month, close_day)
    else:
        start, end = period_bounds(occurred_on, close_day)
    query = db.query(FinancePeriod)
    if family_id is not None:
        query = query.filter(FinancePeriod.family_id == family_id)
    else:
        query = query.filter(FinancePeriod.family_id.is_(None), FinancePeriod.workspace_owner_id == owner_id)
    period = query.filter(FinancePeriod.start_date == start, FinancePeriod.end_date == end).first()
    if period is None:
        period = FinancePeriod(
            family_id=family_id, workspace_owner_id=owner_id if family_id is None else None,
            start_date=start, end_date=end, status="open",
        )
        db.add(period)
        db.flush()
    return period


def get_or_create_user_period(db: Session, user: User, today: date | None = None,
                               timezone_name: str = "Europe/Moscow") -> FinancePeriod:
    """Get the current period inside the selected family or personal workspace."""
    if user.family_id is not None:
        return get_or_create_current_period(db, user.family_id, today=today, timezone_name=timezone_name)
    today = today or datetime.now(ZoneInfo(timezone_name)).date()
    close_day, cycle_mode = configured_cycle_settings(db, owner_id=workspace_owner_id(user))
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
        period = db.get(FinancePeriod, period_id)
        if period is None:
            return []
        if period.family_id is not None:
            query = query.filter(FinanceTransaction.family_id == period.family_id)
        else:
            query = query.filter(FinanceTransaction.family_id.is_(None),
                                FinanceTransaction.workspace_owner_id == period.workspace_owner_id)
        _, cycle_mode = configured_cycle_settings(db, family_id=period.family_id, owner_id=period.workspace_owner_id)
        income_start, income_end = transaction_bounds(period.start_date, period.end_date, "income", cycle_mode)
        expense_start, expense_end = transaction_bounds(period.start_date, period.end_date, "expense", cycle_mode)
        income_filter = and_(FinanceTransaction.entry_type == "income", FinanceTransaction.occurred_at >= datetime.combine(income_start, datetime.min.time()), FinanceTransaction.occurred_at < datetime.combine(income_end + timedelta(days=1), datetime.min.time()))
        expense_filter = and_(FinanceTransaction.entry_type == "expense", FinanceTransaction.occurred_at >= datetime.combine(expense_start, datetime.min.time()), FinanceTransaction.occurred_at < datetime.combine(expense_end + timedelta(days=1), datetime.min.time()))
        query = query.filter(or_(income_filter, expense_filter))
    return query.order_by(FinanceTransaction.occurred_at.desc(), FinanceTransaction.id.desc()).all()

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

