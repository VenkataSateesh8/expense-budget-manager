from datetime import date

from flask import Blueprint, flash, render_template, request

from ..services import budget_service, report_service
from ..utils.constants import MIN_DATE
from ..utils.dates import month_start
from ..utils.validators import parse_month

bp = Blueprint("reports", __name__, url_prefix="/reports")


@bp.get("")
def index():
    today = date.today()
    year = request.args.get("year", today.year, type=int)
    if not MIN_DATE.year <= year <= today.year:
        flash("Year is outside the supported range.", "warning")
        year = today.year

    month = month_start()
    if request.args.get("month"):
        try:
            month = parse_month(request.args["month"])
        except ValueError as exc:
            flash(str(exc), "warning")

    return render_template(
        "reports.html", year=year, years=range(today.year, MIN_DATE.year - 1, -1), month=month,
        summary=report_service.yearly_summary(year),
        breakdown=report_service.category_breakdown(month),
        budgets=budget_service.list_for_month(month))
