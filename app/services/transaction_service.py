"""Income and expense records: CRUD, filtering and totals."""
from decimal import Decimal

from .. import db
from ..utils import validators as v
from ..utils.constants import PAYMENT_METHODS, TYPES
from ..utils.errors import NotFoundError, ValidationError
from . import category_service

_SELECT = """
    SELECT t.id, t.category_id, t.type, t.amount, t.txn_date, t.description,
           t.payment_method, t.created_at, t.updated_at, c.name AS category_name
    FROM transactions t
    JOIN categories c ON c.id = t.category_id
"""

SORT_COLUMNS = {"date": "t.txn_date", "amount": "t.amount"}


def _clean(data, txn_type, current_category=None):
    def description():
        value = v.text(data.get("description"))
        if len(value) > 255:
            raise ValueError("Description cannot exceed 255 characters.")
        return value

    def payment_method():
        value = v.text(data.get("payment_method"))
        if value not in PAYMENT_METHODS:
            raise ValueError("Select a valid payment method.")
        return value

    return v.collect({
        "amount": lambda: v.parse_amount(data.get("amount")),
        "category_id": lambda: category_service.resolve_for_record(
            data.get("category_id"), txn_type, current_category),
        "txn_date": lambda: v.parse_transaction_date(data.get("txn_date")),
        "description": description,
        "payment_method": payment_method,
    })


def get_transaction(transaction_id, txn_type=None):
    row = db.query_one(f"{_SELECT} WHERE t.id = %s", (transaction_id,))
    if not row or (txn_type and row["type"] != txn_type):
        raise NotFoundError("Transaction not found.")
    return row


def create_transaction(txn_type, data):
    if txn_type not in TYPES:
        raise ValidationError({"type": "Type must be income or expense."})
    values = _clean(data, txn_type)
    return db.execute(
        "INSERT INTO transactions (category_id, type, amount, txn_date, description, payment_method) "
        "VALUES (%s, %s, %s, %s, %s, %s)",
        (values["category_id"], txn_type, values["amount"], values["txn_date"],
         values["description"], values["payment_method"]),
    )


def update_transaction(transaction_id, data, txn_type=None):
    """The income/expense type of an existing record cannot change."""
    with db.transaction():
        current = db.query_one(
            "SELECT type, category_id FROM transactions WHERE id = %s FOR UPDATE", (transaction_id,))
        if not current or (txn_type and current["type"] != txn_type):
            raise NotFoundError("Transaction not found.")
        values = _clean(data, current["type"], current["category_id"])
        db.execute(
            "UPDATE transactions SET category_id = %s, amount = %s, txn_date = %s, "
            "description = %s, payment_method = %s WHERE id = %s",
            (values["category_id"], values["amount"], values["txn_date"],
             values["description"], values["payment_method"], transaction_id),
        )


def delete_transaction(transaction_id, txn_type=None):
    with db.transaction():
        get_transaction(transaction_id, txn_type)
        db.execute("DELETE FROM transactions WHERE id = %s", (transaction_id,))


def parse_filters(args, fixed_type=None):
    """Turn query-string values into filters. Returns (filters, errors); bad values are dropped."""
    filters = {"type": fixed_type, "category_id": None, "date_from": None, "date_to": None,
               "q": v.text(args.get("q"))[:100], "sort": "date", "order": "desc", "page": 1}
    errors = {}

    if not fixed_type and v.text(args.get("type")):
        if args.get("type") in TYPES:
            filters["type"] = args.get("type")
        else:
            errors["type"] = "Unknown transaction type."

    parsers = {
        "category_id": lambda raw: v.parse_id(raw, "Category"),
        "date_from": lambda raw: v.parse_iso_date(raw, "Start date"),
        "date_to": lambda raw: v.parse_iso_date(raw, "End date"),
        "page": lambda raw: v.parse_id(raw, "Page"),
    }
    for field, parser in parsers.items():
        raw = v.text(args.get(field))
        if raw:
            try:
                filters[field] = parser(raw)
            except ValueError as exc:
                errors[field] = str(exc)

    if filters["date_from"] and filters["date_to"] and filters["date_from"] > filters["date_to"]:
        errors["date_to"] = "End date must be on or after the start date."
        filters["date_from"] = filters["date_to"] = None

    for field, allowed in (("sort", SORT_COLUMNS), ("order", ("asc", "desc"))):
        raw = v.text(args.get(field))
        if raw:
            if raw in allowed:
                filters[field] = raw
            else:
                errors[field] = f"Unknown {field} option."
    return filters, errors


def _where(filters):
    clauses, params = [], []
    for key, clause in (("type", "t.type = %s"), ("category_id", "t.category_id = %s"),
                        ("date_from", "t.txn_date >= %s"), ("date_to", "t.txn_date <= %s")):
        if filters.get(key):
            clauses.append(clause)
            params.append(filters[key])
    if filters.get("q"):
        term = filters["q"].replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        clauses.append("t.description LIKE %s")
        params.append(f"%{term}%")
    return (f" WHERE {' AND '.join(clauses)}" if clauses else ""), params


def _order_by(filters):
    # Both values come from fixed whitelists, never directly from the user.
    column = SORT_COLUMNS.get(filters.get("sort"), "t.txn_date")
    direction = "ASC" if filters.get("order") == "asc" else "DESC"
    return f" ORDER BY {column} {direction}, t.id {direction}"


def search(filters, per_page=10):
    where, params = _where(filters)
    summary = db.query_one(
        "SELECT COUNT(*) AS total, "
        "COALESCE(SUM(CASE WHEN t.type = 'income' THEN t.amount END), 0) AS income, "
        "COALESCE(SUM(CASE WHEN t.type = 'expense' THEN t.amount END), 0) AS expense "
        f"FROM transactions t{where}", tuple(params))
    pages = max(1, -(-summary["total"] // per_page))
    page = min(max(filters.get("page", 1), 1), pages)
    items = db.query_all(
        f"{_SELECT}{where}{_order_by(filters)} LIMIT %s OFFSET %s",
        (*params, per_page, (page - 1) * per_page))
    return {"items": items, "total": summary["total"], "page": page, "pages": pages,
            "per_page": per_page, "income": summary["income"], "expense": summary["expense"]}


def all_matching(filters):
    where, params = _where(filters)
    return db.query_all(f"{_SELECT}{where}{_order_by(filters)}", tuple(params))


def recent(limit=5):
    return db.query_all(f"{_SELECT} ORDER BY t.txn_date DESC, t.id DESC LIMIT %s", (limit,))


def totals(start=None, end=None):
    """Income, expense and balance, optionally within [start, end)."""
    clauses, params = [], []
    if start:
        clauses.append("txn_date >= %s")
        params.append(start)
    if end:
        clauses.append("txn_date < %s")
        params.append(end)
    where = f" WHERE {' AND '.join(clauses)}" if clauses else ""
    row = db.query_one(
        "SELECT COALESCE(SUM(CASE WHEN type = 'income' THEN amount END), 0) AS income, "
        "COALESCE(SUM(CASE WHEN type = 'expense' THEN amount END), 0) AS expense "
        f"FROM transactions{where}", tuple(params))
    income, expense = Decimal(row["income"]), Decimal(row["expense"])
    return {"income": income, "expense": expense, "balance": income - expense}
