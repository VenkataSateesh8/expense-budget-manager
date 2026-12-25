from decimal import Decimal

from flask import Blueprint, flash, redirect, render_template, request, url_for

from ..services import budget_service, category_service
from ..utils.dates import month_start
from ..utils.errors import AppError, ValidationError
from ..utils.validators import parse_month

bp = Blueprint("budgets", __name__, url_prefix="/budgets")


def _selected_month():
    raw = request.args.get("month", "")
    if raw:
        try:
            return parse_month(raw)
        except ValueError as exc:
            flash(str(exc), "warning")
    return month_start()


def _page(month, values, errors=None, status=200):
    budgets = budget_service.list_for_month(month)
    overall = next((b for b in budgets if b["category_id"] is None), None)
    category_total = sum((b["amount"] for b in budgets if b["category_id"]), Decimal("0"))
    return render_template(
        "budgets.html", month=month, budgets=budgets, values=values, errors=errors or {},
        over_allocated=bool(overall and category_total > overall["amount"]),
        category_total=category_total, overall=overall,
        categories=category_service.list_categories("expense", active_only=True)), status


@bp.get("")
def index():
    month = _selected_month()
    return _page(month, {"month": month.strftime("%Y-%m")})


@bp.post("")
def create():
    try:
        budget_service.create_budget(request.form)
    except ValidationError as exc:
        return _page(month_start(), request.form, exc.errors, 400)
    except AppError as exc:
        return _page(parse_month(request.form.get("month")), request.form,
                     {"form": exc.message}, exc.status)
    flash("Budget created.", "success")
    return redirect(url_for(".index", month=request.form["month"].strip()))


@bp.route("/<int:budget_id>/edit", methods=["GET", "POST"])
def edit(budget_id):
    budget = budget_service.get_budget(budget_id)
    values, errors, status = None, {}, 200
    if request.method == "POST":
        try:
            budget_service.update_budget(budget_id, request.form)
        except ValidationError as exc:
            values, errors, status = request.form, exc.errors, 400
        except AppError as exc:
            values, errors, status = request.form, {"form": exc.message}, exc.status
        else:
            flash("Budget updated.", "success")
            return redirect(url_for(".index", month=request.form["month"].strip()))
    if values is None:
        values = {"month": budget["month"].strftime("%Y-%m"),
                  "category_id": budget["category_id"] or "", "amount": budget["amount"]}
    categories = category_service.list_categories(
        "expense", active_only=True, include_id=budget["category_id"])
    return render_template("budget_form.html", budget=budget, values=values, errors=errors,
                           categories=categories), status


@bp.post("/<int:budget_id>/delete")
def delete(budget_id):
    budget = budget_service.get_budget(budget_id)
    budget_service.delete_budget(budget_id)
    flash("Budget deleted.", "success")
    return redirect(url_for(".index", month=budget["month"].strftime("%Y-%m")))
