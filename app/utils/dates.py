"""Month arithmetic helpers. A "month" is represented by its first day."""
from datetime import date


def month_start(value=None):
    return (value or date.today()).replace(day=1)


def add_months(month, count):
    index = month.year * 12 + month.month - 1 + count
    return date(index // 12, index % 12 + 1, 1)


def month_bounds(month):
    """Half-open range [first day, first day of next month)."""
    start = month_start(month)
    return start, add_months(start, 1)
