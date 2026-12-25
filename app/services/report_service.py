"""Aggregations for the dashboard and reports."""
from datetime import date
from decimal import ROUND_HALF_UP, Decimal

from .. import db
from ..utils.dates import add_months, month_bounds, month_start
from . import budget_service, transaction_service


def monthly_series(first_month, count):
    """Income, expense and savings for `count` consecutive months, zero-filled."""
    end = add_months(first_month, count)
    rows = db.query_all(
        "SELECT YEAR(txn_date) AS y, MONTH(txn_date) AS m, type, SUM(amount) AS total "
        "FROM transactions WHERE txn_date >= %s AND txn_date < %s "
        "GROUP BY YEAR(txn_date), MONTH(txn_date), type", (first_month, end))
    found = {(r["y"], r["m"], r["type"]): r["total"] for r in rows}
    series = []
    for offset in range(count):
        month = add_months(first_month, offset)
        income = found.get((month.year, month.month, "income"), Decimal("0.00"))
        expense = found.get((month.year, month.month, "expense"), Decimal("0.00"))
        savings = income - expense
        rate = None
        if income:
            rate = (savings * 100 / income).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)
        series.append({"month": month, "label": f"{month:%b %Y}", "income": income,
                       "expense": expense, "savings": savings, "savings_rate": rate})
    return series


def yearly_summary(year):
    """One row per month of the year, stopping at the current month."""
    today = date.today()
    count = today.month if year == today.year else 12
    months = monthly_series(date(year, 1, 1), count)
    income = sum((m["income"] for m in months), Decimal("0.00"))
    expense = sum((m["expense"] for m in months), Decimal("0.00"))
    return {"year": year, "months": months, "income": income,
            "expense": expense, "savings": income - expense}


def category_breakdown(month):
    start, end = month_bounds(month)
    rows = db.query_all(
        "SELECT c.id AS category_id, c.name, SUM(t.amount) AS total, COUNT(*) AS count "
        "FROM transactions t JOIN categories c ON c.id = t.category_id "
        "WHERE t.type = 'expense' AND t.txn_date >= %s AND t.txn_date < %s "
        "GROUP BY c.id, c.name ORDER BY total DESC, c.name", (start, end))
    grand_total = sum((r["total"] for r in rows), Decimal("0.00"))
    for row in rows:
        row["share"] = (row["total"] * 100 / grand_total).quantize(
            Decimal("0.1"), rounding=ROUND_HALF_UP)
    return {"month": month_start(month), "rows": rows, "total": grand_total}


def dashboard():
    month = month_start()
    start, end = month_bounds(month)
    budgets = budget_service.list_for_month(month)
    return {
        "month": month,
        "totals": transaction_service.totals(),
        "month_totals": transaction_service.totals(start, end),
        "overall_budget": next((b for b in budgets if b["category_id"] is None), None),
        "budgets": budgets,
        "alerts": [b for b in budgets if b["status"] != "ok"],
        "recent": transaction_service.recent(6),
    }


def dashboard_charts(months=6):
    current = month_start()
    return {
        "trend": monthly_series(add_months(current, 1 - months), months),
        "breakdown": category_breakdown(current),
    }
