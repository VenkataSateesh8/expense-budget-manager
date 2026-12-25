"""Budgets and utilisation. "Spent" is always computed from expense transactions."""
from decimal import ROUND_HALF_UP, Decimal

import mysql.connector
from mysql.connector import errorcode

from .. import db
from ..utils import validators as v
from ..utils.constants import BUDGET_WARNING_PERCENT
from ..utils.errors import ConflictError, NotFoundError
from . import category_service

_SELECT = """
    SELECT b.id, b.month, b.category_id, b.amount, b.created_at, b.updated_at,
           c.name AS category_name,
           (SELECT COALESCE(SUM(t.amount), 0) FROM transactions t
             WHERE t.type = 'expense'
               AND t.txn_date >= b.month AND t.txn_date < b.month + INTERVAL 1 MONTH
               AND (b.category_id IS NULL OR t.category_id = b.category_id)) AS spent
    FROM budgets b
    LEFT JOIN categories c ON c.id = b.category_id
"""


def utilisation(amount, spent):
    """Return remaining, percent (1 dp) and status: ok, warning (>=80%) or exceeded (>100%)."""
    amount, spent = Decimal(amount), Decimal(spent)
    percent = (spent * 100 / amount).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)
    if spent > amount:
        status = "exceeded"
    elif spent * 100 >= amount * BUDGET_WARNING_PERCENT:  # exact, not the rounded percent
        status = "warning"
    else:
        status = "ok"
    return {"remaining": amount - spent, "percent": percent, "status": status}


def _decorate(row):
    row["label"] = row["category_name"] or "Overall"
    row.update(utilisation(row["amount"], row["spent"]))
    return row


def list_for_month(month):
    rows = db.query_all(
        f"{_SELECT} WHERE b.month = %s ORDER BY b.category_id IS NOT NULL, c.name", (month,))
    return [_decorate(row) for row in rows]


def get_budget(budget_id):
    row = db.query_one(f"{_SELECT} WHERE b.id = %s", (budget_id,))
    if not row:
        raise NotFoundError("Budget not found.")
    return _decorate(row)


def _clean(data, current_category=None):
    def category():
        raw = v.text(data.get("category_id"))
        if not raw:
            return None  # overall budget
        return category_service.resolve_for_record(raw, "expense", current_category)

    return v.collect({
        "month": lambda: v.parse_month(data.get("month")),
        "category_id": category,
        "amount": lambda: v.parse_amount(data.get("amount")),
    })


def _write(sql, params):
    try:
        return db.execute(sql, params)
    except mysql.connector.IntegrityError as exc:
        if exc.errno == errorcode.ER_DUP_ENTRY:
            raise ConflictError("A budget already exists for that month and category.") from None
        raise


def create_budget(data):
    values = _clean(data)
    return _write("INSERT INTO budgets (month, category_id, amount) VALUES (%s, %s, %s)",
                  (values["month"], values["category_id"], values["amount"]))


def update_budget(budget_id, data):
    current = get_budget(budget_id)
    values = _clean(data, current["category_id"])
    _write("UPDATE budgets SET month = %s, category_id = %s, amount = %s WHERE id = %s",
           (values["month"], values["category_id"], values["amount"], budget_id))


def delete_budget(budget_id):
    with db.transaction():
        get_budget(budget_id)
        db.execute("DELETE FROM budgets WHERE id = %s", (budget_id,))


def alerts_for(month, category_id=None):
    """Budgets in warning/exceeded state. With category_id, only those an expense there affects."""
    return [
        b for b in list_for_month(month)
        if b["status"] != "ok" and (category_id is None or b["category_id"] in (None, category_id))
    ]


def alert_message(budget, symbol_formatter):
    name = f"{budget['label']} budget for {budget['month']:%B %Y}"
    if budget["status"] == "exceeded":
        return f"{name} exceeded by {symbol_formatter(-budget['remaining'])}."
    return f"{name} is {budget['percent']}% used."
