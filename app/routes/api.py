"""JSON REST API. Money is returned as strings to preserve precision."""
from datetime import date

from flask import Blueprint, current_app, request

from ..services import budget_service, category_service, report_service, transaction_service
from ..utils.constants import MIN_DATE, TYPES
from ..utils.dates import month_start
from ..utils.errors import ValidationError
from ..utils.validators import parse_month

bp = Blueprint("api", __name__, url_prefix="/api")


def _body():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        raise ValidationError({"body": "Request body must be a JSON object."})
    return data


def _month_arg():
    raw = request.args.get("month")
    if not raw:
        return month_start()
    try:
        return parse_month(raw)
    except ValueError as exc:
        raise ValidationError({"month": str(exc)}) from None


# --- Transactions -----------------------------------------------------------

@bp.get("/transactions")
def list_transactions():
    filters, errors = transaction_service.parse_filters(request.args)
    if errors:
        raise ValidationError(errors)
    return transaction_service.search(filters, current_app.config["PAGE_SIZE"])


@bp.post("/transactions")
def create_transaction():
    data = _body()
    new_id = transaction_service.create_transaction(data.get("type"), data)
    return transaction_service.get_transaction(new_id), 201


@bp.get("/transactions/<int:item_id>")
def get_transaction(item_id):
    return transaction_service.get_transaction(item_id)


@bp.put("/transactions/<int:item_id>")
def update_transaction(item_id):
    transaction_service.update_transaction(item_id, _body())
    return transaction_service.get_transaction(item_id)


@bp.delete("/transactions/<int:item_id>")
def delete_transaction(item_id):
    transaction_service.delete_transaction(item_id)
    return "", 204


# --- Categories -------------------------------------------------------------

@bp.get("/categories")
def list_categories():
    category_type = request.args.get("type")
    if category_type and category_type not in TYPES:
        raise ValidationError({"type": "Type must be income or expense."})
    return {"items": category_service.list_categories(category_type)}


@bp.post("/categories")
def create_category():
    new_id = category_service.create_category(_body())
    return category_service.get_category(new_id), 201


@bp.put("/categories/<int:item_id>")
def update_category(item_id):
    """Accepts "name" (custom categories only) and/or "is_active"."""
    data = _body()
    if "name" not in data and "is_active" not in data:
        raise ValidationError({"body": 'Provide "name" and/or "is_active".'})
    if "name" in data:
        category_service.rename_category(item_id, data)
    if "is_active" in data:
        category_service.set_active(item_id, data["is_active"])
    return category_service.get_category(item_id)


@bp.delete("/categories/<int:item_id>")
def delete_category(item_id):
    category_service.delete_category(item_id)
    return "", 204


# --- Budgets ----------------------------------------------------------------

@bp.get("/budgets")
def list_budgets():
    return {"items": budget_service.list_for_month(_month_arg())}


@bp.post("/budgets")
def create_budget():
    new_id = budget_service.create_budget(_body())
    return budget_service.get_budget(new_id), 201


@bp.get("/budgets/<int:item_id>")
def get_budget(item_id):
    return budget_service.get_budget(item_id)


@bp.put("/budgets/<int:item_id>")
def update_budget(item_id):
    budget_service.update_budget(item_id, _body())
    return budget_service.get_budget(item_id)


@bp.delete("/budgets/<int:item_id>")
def delete_budget(item_id):
    budget_service.delete_budget(item_id)
    return "", 204


# --- Dashboard and reports ----------------------------------------------------

@bp.get("/dashboard")
def dashboard():
    return report_service.dashboard()


@bp.get("/dashboard/charts")
def charts():
    return report_service.dashboard_charts()


@bp.get("/reports/yearly")
def yearly():
    today = date.today()
    year = request.args.get("year", today.year, type=int)
    if not MIN_DATE.year <= year <= today.year:
        raise ValidationError({"year": "Year is outside the supported range."})
    return report_service.yearly_summary(year)


@bp.get("/reports/categories")
def category_report():
    return report_service.category_breakdown(_month_arg())
