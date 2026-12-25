"""Parsing and validation of user input. Each parser raises ValueError with a readable message."""
import re
from datetime import date
from decimal import Decimal, InvalidOperation

from .constants import BUDGET_YEARS_AHEAD, MAX_AMOUNT, MIN_DATE
from .errors import ValidationError


def text(value):
    return "" if value is None else str(value).strip()


def parse_amount(value):
    raw = text(value)
    if not raw:
        raise ValueError("Amount is required.")
    if not re.fullmatch(r"[+-]?(\d+(\.\d*)?|\.\d+)", raw):
        raise ValueError("Amount must be a plain number, such as 1250.50.")
    try:
        amount = Decimal(raw)
    except InvalidOperation:
        raise ValueError("Amount must be a number.") from None
    if amount <= 0:
        raise ValueError("Amount must be greater than zero.")
    if amount > MAX_AMOUNT:
        raise ValueError("Amount is too large.")
    if amount != amount.quantize(Decimal("0.01")):
        raise ValueError("Amount can have at most 2 decimal places.")
    return amount.quantize(Decimal("0.01"))


def parse_iso_date(value, label="Date"):
    raw = text(value)
    if not raw:
        raise ValueError(f"{label} is required.")
    try:
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", raw):
            raise ValueError
        return date.fromisoformat(raw)
    except ValueError:
        raise ValueError(f"{label} must be a valid date (YYYY-MM-DD).") from None


def parse_transaction_date(value):
    parsed = parse_iso_date(value)
    if parsed < MIN_DATE:
        raise ValueError(f"Date cannot be before {MIN_DATE.isoformat()}.")
    if parsed > date.today():
        raise ValueError("Date cannot be in the future.")
    return parsed


def parse_month(value):
    """'YYYY-MM' -> first day of that month."""
    raw = text(value)
    match = re.fullmatch(r"(\d{4})-(\d{2})", raw)
    if not match or not 1 <= int(match[2]) <= 12:
        raise ValueError("Month must be in YYYY-MM format.")
    year = int(match[1])
    if not MIN_DATE.year <= year <= date.today().year + BUDGET_YEARS_AHEAD:
        raise ValueError("Month is outside the supported range.")
    return date(year, int(match[2]), 1)


def parse_id(value, label="Item"):
    raw = text(value)
    if not re.fullmatch(r"[0-9]{1,9}", raw) or int(raw) < 1:
        raise ValueError(f"Select a valid {label.lower()}.")
    return int(raw)


def collect(parsers):
    """Run {field: callable} and gather every error into one ValidationError."""
    values, errors = {}, {}
    for field, parser in parsers.items():
        try:
            values[field] = parser()
        except ValueError as exc:
            errors[field] = str(exc)
    if errors:
        raise ValidationError(errors)
    return values
