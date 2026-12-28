"""Shared finance repository helpers for periods, transactions, and workspace scopes."""
import json
from datetime import date, datetime
from zoneinfo import ZoneInfo
from sqlalchemy import and_, or_
from sqlalchemy.orm import Session
from ..identity.models import User
from ...core.workspaces import personal_workspace_scope, workspace_owner_id
from .models import FinancePeriod, FinanceTransaction, FinanceAccount, FinanceMandatoryPayment
from .period_rules import period_bounds, configured_close_day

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

