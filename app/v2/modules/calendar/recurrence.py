from calendar import monthrange
from datetime import datetime


REPEAT_INTERVALS = {"once", "daily", "weekly", "monthly", "3months", "6months", "yearly", "custom"}


def add_months(value: datetime, months: int) -> datetime:
    month_index = value.year * 12 + value.month - 1 + months
    year, month_zero = divmod(month_index, 12)
    month = month_zero + 1
    day = min(value.day, monthrange(year, month)[1])
    return value.replace(year=year, month=month, day=day)


def next_occurrence(starts_at: datetime, interval: str, custom_next_at: datetime | None = None) -> datetime | None:
    if interval == "once":
        return None
    if interval == "daily":
        from datetime import timedelta
        return starts_at + timedelta(days=1)
    if interval == "weekly":
        from datetime import timedelta
        return starts_at + timedelta(days=7)
    if interval == "monthly":
        return add_months(starts_at, 1)
    if interval == "3months":
        return add_months(starts_at, 3)
    if interval == "6months":
        return add_months(starts_at, 6)
    if interval == "yearly":
        return add_months(starts_at, 12)
    if interval == "custom":
        return custom_next_at
    raise ValueError("Неизвестный интервал повторения")
