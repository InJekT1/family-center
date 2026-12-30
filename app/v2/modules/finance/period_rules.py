"""Finance-cycle boundaries and configuration accessors."""
from calendar import monthrange
from datetime import date, timedelta
from sqlalchemy.orm import Session
from .models import FinanceCycleSettings


def month_day(year: int, month: int, day: int) -> date:
    return date(year, month, min(int(day), monthrange(year, month)[1]))


def period_bounds(today: date, close_day: int) -> tuple[date, date]:
    """Inclusive shifted expense-cycle window that contains today."""
    close_day = int(close_day)
    if not 1 <= close_day <= 28:
        raise ValueError("День закрытия должен быть в диапазоне 1–28")
    close_this_month = month_day(today.year, today.month, close_day)
    if today <= close_this_month:
        end = close_this_month
        prev_year, prev_month = (today.year - 1, 12) if today.month == 1 else (today.year, today.month - 1)
        start = month_day(prev_year, prev_month, close_day) + timedelta(days=1)
    else:
        next_year, next_month = (today.year + 1, 1) if today.month == 12 else (today.year, today.month + 1)
        end = month_day(next_year, next_month, close_day)
        start = close_this_month + timedelta(days=1)
    return start, end


def configured_cycle_settings(db: Session, family_id: int | None = None, owner_id: int | None = None) -> tuple[int, str]:
    query = db.query(FinanceCycleSettings)
    if family_id is not None:
        item = query.filter(FinanceCycleSettings.family_id == family_id).first()
    else:
        item = query.filter(FinanceCycleSettings.family_id.is_(None),
                            FinanceCycleSettings.workspace_owner_id == owner_id).first()
    if item is not None:
        return int(item.close_day), item.cycle_mode
    return 10, "salary_overlap"


def configured_close_day(db: Session, family_id: int) -> int:
    return configured_cycle_settings(db, family_id=family_id)[0]


def income_calendar_bounds(period_start: date) -> tuple[date, date]:
    return date(period_start.year, period_start.month, 1), date(
        period_start.year, period_start.month, monthrange(period_start.year, period_start.month)[1]
    )


def transaction_bounds(period_start: date, period_end: date, entry_type: str, cycle_mode: str) -> tuple[date, date]:
    if entry_type == "income" and cycle_mode == "salary_overlap":
        return income_calendar_bounds(period_start)
    return period_start, period_end
