from datetime import date, datetime
from zoneinfo import ZoneInfo
from sqlalchemy import and_, update, func, or_
from sqlalchemy.orm import Session
from ..identity.models import User
from ..family.models import WorkspaceAccess
from ...core.workspaces import personal_workspace_scope, workspace_owner_id
from .models import FinanceAccount, FinanceAccountEntry, FinanceAccountTransfer, FinanceIncomeSchedule, FinanceMandatoryPayment, FinanceTransaction
from .schemas import FinanceAccountTransferCreate
from .constants import SHOPPING_FUND_NAMES, VEHICLE_FUND_NAMES
from .period_rules import month_day as _month_day, configured_cycle_settings
from .common import get_or_create_current_period, get_or_create_user_period, get_or_create_transaction_period, list_transactions, _account_scope, _can_manage_shared_finance, _shared_or_owned_scope, _mandatory_scope
from .account_access import account_visibility_scope as _account_visibility_scope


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



def ensure_shopping_funds(db: Session, user: User, timezone_name: str = "Europe/Moscow"):
    accounts = list_accounts(db, user)
    by_name = {account.name: account for account in accounts if (not user.family_id or account.is_shared)}
    changed = False
    for name in (*SHOPPING_FUND_NAMES, *VEHICLE_FUND_NAMES, "Общий бюджет"):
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
    owner_id = workspace_owner_id(user)
    schedules_query = db.query(FinanceIncomeSchedule).filter(
        FinanceIncomeSchedule.family_id == user.family_id
    ) if user.family_id is not None else db.query(FinanceIncomeSchedule).filter(
        FinanceIncomeSchedule.family_id.is_(None),
        FinanceIncomeSchedule.workspace_owner_id == owner_id,
    )
    configured_days = [int(item.day_of_month) for item in schedules_query.all()
                       if 1 <= int(item.day_of_month) <= 31]
    if not configured_days:
        member = db.get(User, user.id if user.family_id is not None else owner_id)
        salary_day = getattr(member, "salary_day", None) if member is not None else None
        if isinstance(salary_day, int) and 1 <= salary_day <= 31:
            configured_days = [salary_day]
    if configured_days:
        candidates = []
        for offset in (0, 1):
            year = today.year + (1 if offset and today.month == 12 else 0)
            month = 1 if offset and today.month == 12 else today.month + offset
            for day in configured_days:
                candidates.append(_month_day(year, month, day))
        payout = min(item for item in candidates if item >= today)
    else:
        period = get_or_create_current_period(db, user.family_id, today, timezone_name) if user.family_id is not None else get_or_create_user_period(db, user, today, timezone_name)
        payout = period.end_date
    days_left = max(1, (payout - today).days)

    _, cycle_mode = configured_cycle_settings(
        db, family_id=user.family_id, owner_id=owner_id
    )
    if user.family_id:
        period = get_or_create_current_period(db, user.family_id, today, timezone_name)
        income_period = (
            get_or_create_transaction_period(db, user, "income", period.start_date, timezone_name)
            if cycle_mode == "salary_overlap" else period
        )
        # Salary-overlap income is assigned to the calendar month, while
        # expenses remain in the shifted close-day cycle. Read each window
        # independently so income on the current month is available to funds.
        income_rows = [
            item for item in list_transactions(db, user, income_period.id)
            if item.entry_type == "income" and item.family_id == user.family_id and not item.is_personal
        ]
        expense_rows = [
            item for item in list_transactions(db, user, period.id)
            if item.entry_type == "expense" and item.family_id == user.family_id and not item.is_personal
        ]
    else:
        period = get_or_create_user_period(db, user, today, timezone_name)
        income_period = (
            get_or_create_transaction_period(db, user, "income", period.start_date, timezone_name)
            if cycle_mode == "salary_overlap" else period
        )
        personal_workspace_has_members = db.query(WorkspaceAccess.id).filter(
            WorkspaceAccess.owner_id == owner_id,
            WorkspaceAccess.is_active.is_(True),
        ).first() is not None
        income_rows = [
            item for item in list_transactions(db, user, income_period.id)
            if item.entry_type == "income" and (not personal_workspace_has_members or not item.is_personal)
        ]
        expense_rows = [
            item for item in list_transactions(db, user, period.id)
            if item.entry_type == "expense" and (not personal_workspace_has_members or not item.is_personal)
        ]
    budget_balance = sum(item.amount for item in income_rows) - sum(item.amount for item in expense_rows)
    fund_total = sum(by_name[name].balance for name in (*SHOPPING_FUND_NAMES, *VEHICLE_FUND_NAMES))
    general_balance = round(budget_balance - fund_total, 2)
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


def list_shopping_funds_snapshot(db: Session, user: User, timezone_name: str = "Europe/Moscow"):
    """Read existing fund accounts without initializing accounts or reconciling balances."""
    today = datetime.now(ZoneInfo(timezone_name)).date()
    accounts = list_accounts(db, user)
    by_name = {
        account.name: account for account in accounts
        if not user.family_id or account.is_shared
    }
    owner_id = workspace_owner_id(user)
    schedules_query = db.query(FinanceIncomeSchedule).filter(
        FinanceIncomeSchedule.family_id == user.family_id
    ) if user.family_id is not None else db.query(FinanceIncomeSchedule).filter(
        FinanceIncomeSchedule.family_id.is_(None),
        FinanceIncomeSchedule.workspace_owner_id == owner_id,
    )
    configured_days = [
        int(item.day_of_month) for item in schedules_query.all()
        if 1 <= int(item.day_of_month) <= 31
    ]
    if not configured_days:
        member = db.get(User, user.id if user.family_id is not None else owner_id)
        salary_day = getattr(member, "salary_day", None) if member is not None else None
        if isinstance(salary_day, int) and 1 <= salary_day <= 31:
            configured_days = [salary_day]
    candidates = []
    for offset in (0, 1):
        year = today.year + (1 if offset and today.month == 12 else 0)
        month = 1 if offset and today.month == 12 else today.month + offset
        for day in configured_days or [31]:
            candidates.append(_month_day(year, month, day))
    payout = min(item for item in candidates if item >= today)
    days_left = max(1, (payout - today).days)
    shopping_items = []
    for name in SHOPPING_FUND_NAMES:
        account = by_name.get(name)
        if account is not None:
            balance = round(float(account.balance), 2)
            shopping_items.append({
                "id": account.id, "name": name, "balance": balance,
                "daily_limit": int(balance // days_left),
                "status": "ok" if balance > 0 else "empty",
            })
    general = by_name.get("Общий бюджет")
    return {
        "days_until_salary": days_left,
        "next_salary_date": payout.isoformat(),
        "general_budget_balance": round(float(general.balance), 2) if general is not None else None,
        "items": shopping_items,
    }


def transfer_general_budget_to_fund(
    db: Session, user: User, account_id: int, amount: float,
    timezone_name: str = "Europe/Moscow",
):
    if not isinstance(amount, (int, float)) or not 0 < amount < float("inf"):
        raise ValueError("Сумма должна быть положительной")
    overview = ensure_shopping_funds(db, user, timezone_name)
    destination = next((item for item in list_accounts(db, user)
                        if item.id == account_id and item.name in (*SHOPPING_FUND_NAMES, *VEHICLE_FUND_NAMES)
                        and (not user.family_id or item.is_shared)), None)
    if destination is None:
        return None
    amount = round(amount, 2)
    if user.family_id is None and destination.name in SHOPPING_FUND_NAMES:
        # Preserve the established standalone shopping-fund top-up flow.
        try:
            personal_after = db.execute(
                update(FinanceAccount).where(
                    FinanceAccount.id == destination.id,
                    FinanceAccount.family_id.is_(None),
                    FinanceAccount.owner_id == destination.owner_id,
                    FinanceAccount.is_active.is_(True),
                    _account_visibility_scope(user),
                ).values(balance=func.round(FinanceAccount.balance + amount, 2))
                .returning(FinanceAccount.balance).execution_options(synchronize_session=False)
            ).scalar_one_or_none()
            if personal_after is None:
                return None
            db.add(FinanceAccountEntry(
                family_id=None, workspace_owner_id=workspace_owner_id(user),
                account_id=destination.id, user_id=user.id, action="add",
                amount=amount, balance_after=personal_after,
                comment="Пополнение личного фонда",
            ))
            db.commit()
            return {
                "account_id": destination.id, "name": destination.name,
                "balance": round(personal_after, 2),
                "general_budget_balance": round(float(overview["general_budget_balance"]), 2),
            }
        except Exception:
            db.rollback()
            raise
    if amount > round(float(overview["general_budget_balance"]), 2):
        raise ValueError("Недостаточно средств в общем бюджете")
    source = next((item for item in list_accounts(db, user)
                   if item.name == "Общий бюджет" and (not user.family_id or item.is_shared)), None)
    if source is None:
        return None
    transfer = transfer_between_accounts(
        db, user,
        FinanceAccountTransferCreate(
            source_account_id=source.id,
            destination_account_id=destination.id,
            amount=amount,
            comment="Перевод в фонд " + destination.name,
        ),
    )
    if transfer is None:
        return None
    return {
        "account_id": destination.id,
        "name": destination.name,
        "balance": round(transfer["destination_balance"], 2),
        "general_budget_balance": round(transfer["source_balance"], 2),
        "source_account_id": transfer["source_account_id"],
        "destination_account_id": transfer["destination_account_id"],
        "amount": transfer["amount"],
        "transfer_id": transfer["id"],
    }


def spend_shopping_fund(db: Session, user: User, account_id: int, amount: float, comment: str = ""):
    if amount <= 0 or amount >= float("inf"):
        raise ValueError("Сумма списания должна быть положительной")
    account = next((item for item in list_accounts(db, user) if item.id == account_id and item.name in (*SHOPPING_FUND_NAMES, *VEHICLE_FUND_NAMES)), None)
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
            family_id=user.family_id, workspace_owner_id=workspace_owner_id(user),
            account_id=account_id, user_id=user.id,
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
    personal_scope = personal_workspace_scope(
        FinanceAccount, user, shared_only=bool(getattr(user, "workspace_is_guest", False))
    )
    scope = personal_scope if user.family_id is None else or_(FinanceAccount.family_id == user.family_id, personal_scope)
    account = db.query(FinanceAccount).filter(
        FinanceAccount.id == account_id, scope,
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


def list_mandatory(db: Session, user: User):
    return db.query(FinanceMandatoryPayment).filter(
        _mandatory_scope(user),
        FinanceMandatoryPayment.is_active.is_(True),
    ).order_by(FinanceMandatoryPayment.id).all()



