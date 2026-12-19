from calendar import monthrange
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo
from sqlalchemy.orm import Session
from ..identity.models import User
from .models import FinanceCategory, FinancePeriod, FinanceTransaction, FinanceAccount, FinanceMandatoryPayment
from .schemas import FinanceTransactionCreate, FinanceCategoryCreate, FinanceAccountCreate, FinanceMandatoryCreate, FinanceCycleUpdate


def _month_day(year: int, month: int, day: int) -> date:
    return date(year, month, min(day, monthrange(year, month)[1]))


def period_bounds(today: date, close_day: int) -> tuple[date, date]:
    close_this_month = _month_day(today.year, today.month, close_day)
    if today <= close_this_month:
        end = close_this_month
        if today.month == 1:
            prev_year, prev_month = today.year - 1, 12
        else:
            prev_year, prev_month = today.year, today.month - 1
        start = _month_day(prev_year, prev_month, close_day) + timedelta(days=1)
    else:
        if today.month == 12:
            next_year, next_month = today.year + 1, 1
        else:
            next_year, next_month = today.year, today.month + 1
        end = _month_day(next_year, next_month, close_day)
        start = close_this_month + timedelta(days=1)
    return start, end


def configured_close_day(db: Session, family_id: int) -> int:
    days = [int(value) for (value,) in db.query(User.salary_day).filter(
        User.family_id == family_id, User.salary_day.isnot(None)
    ).all() if 1 <= int(value) <= 31]
    return max(days) if days else 9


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


def list_transactions(db: Session, user: User, period_id: int | None = None):
    if not user.family_id:
        return []
    query = db.query(FinanceTransaction).filter(FinanceTransaction.family_id == user.family_id)
    if period_id is not None:
        query = query.filter(FinanceTransaction.period_id == period_id)
    return query.order_by(FinanceTransaction.occurred_at.desc(), FinanceTransaction.id.desc()).all()


def create_transaction(db: Session, user: User, payload: FinanceTransactionCreate,
                       timezone_name: str = "Europe/Moscow"):
    if not user.family_id:
        raise ValueError("Пользователь не состоит в семье")
    period = get_or_create_current_period(db, user.family_id, timezone_name=timezone_name)
    if period.status != "open":
        raise ValueError("Финансовый период закрыт")
    item = FinanceTransaction(
        family_id=user.family_id, period_id=period.id, user_id=user.id,
        entry_type=payload.entry_type, category=payload.category.strip(),
        amount=round(payload.amount, 2), comment=payload.comment.strip(),
        is_personal=payload.is_personal,
        is_salary_contribution=payload.is_salary_contribution,
    )
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


def create_category(db: Session, user: User, payload: FinanceCategoryCreate):
    if not user.family_id:
        raise ValueError("Пользователь не состоит в семье")
    item = FinanceCategory(family_id=user.family_id, entry_type=payload.entry_type, name=payload.name.strip())
    db.add(item)
    try:
        db.commit()
    except Exception:
        db.rollback()
        raise ValueError("Такая категория уже существует")
    db.refresh(item)
    return item


def list_categories(db: Session, family_id: int):
    return db.query(FinanceCategory).filter(
        FinanceCategory.family_id == family_id, FinanceCategory.is_active.is_(True)
    ).order_by(FinanceCategory.entry_type, FinanceCategory.name).all()


def create_account(db: Session, user: User, payload: FinanceAccountCreate):
    if not user.family_id:
        raise ValueError("Пользователь не состоит в семье")
    item = FinanceAccount(family_id=user.family_id, owner_id=user.id, name=payload.name.strip(),
                          target_amount=payload.target_amount, is_shared=payload.is_shared)
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


def create_mandatory(db: Session, user: User, payload: FinanceMandatoryCreate):
    if not user.family_id:
        raise ValueError("Пользователь не состоит в семье")
    item = FinanceMandatoryPayment(family_id=user.family_id, owner_id=user.id, title=payload.title.strip(),
                                   expected_amount=payload.expected_amount, is_shared=payload.is_shared)
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


def update_cycle(db: Session, user: User, payload: FinanceCycleUpdate):
    if not user.family_id or not user.is_admin:
        raise PermissionError("Настраивать даты поступлений может администратор семьи")
    members = {member.id: member for member in db.query(User).filter(User.family_id == user.family_id).all()}
    requested = {item.user_id: item.salary_day for item in payload.paydays}
    if len(requested) != len(payload.paydays) or any(user_id not in members for user_id in requested):
        raise ValueError("В списке есть повторный или чужой участник")
    for user_id, salary_day in requested.items():
        members[user_id].salary_day = salary_day
    db.commit()
    return cycle_summary(db, user)


def cycle_summary(db: Session, user: User, timezone_name: str = "Europe/Moscow"):
    members = db.query(User).filter(User.family_id == user.family_id).order_by(User.display_name).all()
    return {
        "close_day": configured_close_day(db, user.family_id),
        "contributors": [{"user_id": m.id, "display_name": m.display_name, "salary_day": m.salary_day}
                         for m in members],
        "period": serialize_period(get_or_create_current_period(db, user.family_id, timezone_name=timezone_name)),
    }


def serialize_period(period: FinancePeriod):
    return {"id": period.id, "start_date": period.start_date.isoformat(), "end_date": period.end_date.isoformat(),
            "status": period.status, "closed_at": period.closed_at.isoformat() if period.closed_at else None}


def close_period(db: Session, user: User, timezone_name: str = "Europe/Moscow"):
    period = get_or_create_current_period(db, user.family_id, timezone_name=timezone_name)
    if period.status == "closed":
        raise ValueError("Период уже закрыт")
    period.status = "closed"
    period.closed_by = user.id
    period.closed_at = datetime.utcnow()
    db.commit()
    return period


def reopen_period(db: Session, user: User):
    period = db.query(FinancePeriod).filter(
        FinancePeriod.family_id == user.family_id, FinancePeriod.status == "closed"
    ).order_by(FinancePeriod.end_date.desc()).first()
    if period is None:
        raise LookupError("Нет закрытого периода")
    period.status = "open"
    period.reopened_at = datetime.utcnow()
    period.closed_at = None
    period.closed_by = None
    db.commit()
    return period


def list_accounts(db: Session, user: User):
    if not user.family_id:
        return []
    return db.query(FinanceAccount).filter(
        FinanceAccount.family_id == user.family_id,
        FinanceAccount.is_active.is_(True),
        ((FinanceAccount.is_shared.is_(True)) | (FinanceAccount.owner_id == user.id)),
    ).order_by(FinanceAccount.id).all()


def adjust_account(db: Session, user: User, account_id: int, action: str, amount: float):
    if not user.family_id:
        return None
    account = db.query(FinanceAccount).filter(
        FinanceAccount.id == account_id, FinanceAccount.family_id == user.family_id,
        FinanceAccount.is_active.is_(True),
    ).with_for_update().first()
    if account is None or (not account.is_shared and account.owner_id != user.id):
        return None
    if action == "add":
        account.balance = round(account.balance + amount, 2)
    elif action == "subtract":
        if amount > account.balance:
            raise ValueError("Недостаточно средств на счёте")
        account.balance = round(account.balance - amount, 2)
    else:
        raise ValueError("Недопустимое действие")
    db.commit()
    db.refresh(account)
    return account


def list_mandatory(db: Session, user: User):
    if not user.family_id:
        return []
    return db.query(FinanceMandatoryPayment).filter(
        FinanceMandatoryPayment.family_id == user.family_id,
        FinanceMandatoryPayment.is_active.is_(True),
        ((FinanceMandatoryPayment.is_shared.is_(True)) |
         (FinanceMandatoryPayment.owner_id == user.id)),
    ).order_by(FinanceMandatoryPayment.id).all()
