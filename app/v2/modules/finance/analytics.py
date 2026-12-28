from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo
from sqlalchemy import and_, or_
from sqlalchemy.orm import Session
from ..identity.models import User
from ...core.workspaces import workspace_owner_id
from .models import FinanceMandatoryPayment, FinanceMandatoryPaymentRun, FinanceTransaction
from .period_rules import month_day as _month_day
from .common import get_or_create_current_period, get_or_create_user_period, list_transactions, serialize_period, _mandatory_scope
from .account_service import list_mandatory, list_mandatory_runs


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
    shared = [
        item for item in transactions
        if item.family_id == user.family_id and not item.is_personal
    ]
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
    rows = [
        row for row in list_transactions(db, user)
        if datetime.combine(first_month, datetime.min.time()) <= row.occurred_at
        < datetime.combine(after_last, datetime.min.time())
    ]
    # Trend is the family shared budget view; personal workspace rows and
    # personal-classified family rows remain in the separate breakdown.
    visible = [
        row for row in rows
        if row.family_id == user.family_id and not row.is_personal
    ]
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
        or_(
            FinanceMandatoryPaymentRun.family_id == FinanceMandatoryPayment.family_id,
            and_(
                FinanceMandatoryPaymentRun.family_id.is_(None),
                FinanceMandatoryPayment.family_id.is_(None),
            ),
        ),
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
    today = datetime.now(ZoneInfo(timezone_name)).date()
    if payment.family_id is not None:
        period = get_or_create_current_period(db, payment.family_id, today, timezone_name)
    else:
        payment_owner = db.get(User, payment.workspace_owner_id or workspace_owner_id(user))
        if payment_owner is None:
            raise ValueError("Не найден владелец личного финансового пространства")
        period = get_or_create_user_period(db, payment_owner, today, timezone_name)
    if period.status != "open":
        raise ValueError("Финансовый период закрыт")
    run_owner_id = payment.workspace_owner_id or (
        workspace_owner_id(user) if payment.family_id is None else None
    )
    run_family_scope = (
        FinanceMandatoryPaymentRun.family_id.is_(None)
        if payment.family_id is None
        else FinanceMandatoryPaymentRun.family_id == payment.family_id
    )
    existing = db.query(FinanceMandatoryPaymentRun).filter(
        run_family_scope,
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

