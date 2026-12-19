"""Household finance period/cycle calculations."""
from datetime import date, datetime, timedelta

from . import realtime


def _month_day(year: int, month: int, requested_day: int) -> date:
    """Return a date clamped to the last calendar day of the requested month."""
    first_next = date(year + (1 if month == 12 else 0), 1 if month == 12 else month + 1, 1)
    last_day = (first_next - timedelta(days=1)).day
    return date(year, month, min(max(int(requested_day), 1), last_day))


def _period_dates(period_label: str):
    try:
        start_raw, end_raw = [part.strip() for part in period_label.split("–", 1)]
        return (
            datetime.strptime(start_raw, "%d.%m.%Y").date(),
            datetime.strptime(end_raw, "%d.%m.%Y").date(),
        )
    except (ValueError, TypeError):
        return None, None


def get_current_period_label(close_day: int = 9):
    """Default cycle remains 10th–9th; configured close days are supported."""
    today = realtime.now_msk().date()
    close_day = min(max(int(close_day or 9), 1), 31)
    this_close = _month_day(today.year, today.month, close_day)
    if today > this_close:
        start = this_close + timedelta(days=1)
        next_month = 1 if today.month == 12 else today.month + 1
        next_year = today.year + (1 if today.month == 12 else 0)
        end = _month_day(next_year, next_month, close_day)
    else:
        prev_month = 12 if today.month == 1 else today.month - 1
        prev_year = today.year - (1 if today.month == 1 else 0)
        start = _month_day(prev_year, prev_month, close_day) + timedelta(days=1)
        end = this_close
    return f"{start.strftime('%d.%m.%Y')} – {end.strftime('%d.%m.%Y')}"


def get_next_period_label(period_label: str, close_day: int = 9) -> str:
    """Start the next cycle the day after the previous close; end on the next configured payday."""
    try:
        _, end_date = _period_dates(period_label)
        if not end_date:
            return get_current_period_label(close_day)
        start = end_date + timedelta(days=1)
        close_day = min(max(int(close_day or 9), 1), 31)
        if start.day <= close_day:
            end = _month_day(start.year, start.month, close_day)
        else:
            next_month = 1 if start.month == 12 else start.month + 1
            next_year = start.year + (1 if start.month == 12 else 0)
            end = _month_day(next_year, next_month, close_day)
        return f"{start.strftime('%d.%m.%Y')} – {end.strftime('%d.%m.%Y')}"
    except (ValueError, TypeError):
        return get_current_period_label(close_day)
