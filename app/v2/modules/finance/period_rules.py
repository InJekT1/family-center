"""Pure and repository-backed rules for salary-aligned finance periods.

Keeping boundary calculation here makes month-end clamping deterministic and
independently testable. The module does not mutate periods or transactions.
"""
from calendar import monthrange
from datetime import date, timedelta

from sqlalchemy.orm import Session

from ..identity.models import User
from .models import FinanceIncomeSchedule


def month_day(year: int, month: int, day: int) -> date:
    """Clamp a configured payday to the last valid day of its month."""
    return date(year, month, min(day, monthrange(year, month)[1]))


def period_bounds(today: date, close_day: int) -> tuple[date, date]:
    """Return inclusive start/end dates for the salary-aligned period containing today."""
    if not 1 <= int(close_day) <= 31:
        raise ValueError("День закрытия должен быть в диапазоне 1–31")
    close_this_month = month_day(today.year, today.month, close_day)
    if today <= close_this_month:
        end = close_this_month
        if today.month == 1:
            prev_year, prev_month = today.year - 1, 12
        else:
            prev_year, prev_month = today.year, today.month - 1
        start = month_day(prev_year, prev_month, close_day) + timedelta(days=1)
    else:
        if today.month == 12:
            next_year, next_month = today.year + 1, 1
        else:
            next_year, next_month = today.year, today.month + 1
        end = month_day(next_year, next_month, close_day)
        start = close_this_month + timedelta(days=1)
    return start, end


def configured_close_day(db: Session, family_id: int) -> int:
    """Choose the latest configured family payday, falling back to day 9."""
    members = db.query(User).filter(User.family_id == family_id).all()
    schedules = db.query(FinanceIncomeSchedule).filter(
        FinanceIncomeSchedule.family_id == family_id
    ).all()
    scheduled_users = {item.user_id for item in schedules}
    days = [item.day_of_month for item in schedules]
    days.extend(
        int(member.salary_day) for member in members
        if member.id not in scheduled_users and member.salary_day is not None
        and 1 <= int(member.salary_day) <= 31
    )
    return max(days) if days else 9
