"""Income, Expenses and Transaction History pages."""
from datetime import date

from flask import (Blueprint, Response, current_app, flash, redirect, render_template, request,
                   url_for)

from ..services import budget_service, category_service, transaction_service
from ..utils.constants import MIN_DATE, PAYMENT_METHODS
from ..utils.csv_export import transactions_to_csv
from ..utils.dates import month_start
from ..utils.errors import AppError, ValidationError
from ..utils.formatting import format_money

bp = Blueprint("transactions", __name__)

# URL segment -> (record type, page title)
KINDS = {"income": ("income", "Income"), "expenses": ("expense", "Expenses")}
KIND_RULE = "<any(income, expenses):kind>"
FILTER_KEYS = ("type", "category_id", "date_from", "date_to", "q", "sort", "order")


def _listing(template, fixed_type=None, **context):
    filters, errors = transaction_service.parse_filters(request.args, fixed_type)
    for message in errors.values():
        flash(message, "warning")
    result = transaction_service.search(filters, current_app.config["PAGE_SIZE"])
    # Only known filters are echoed back into links.
    args = {k: str(filters[k]) for k in FILTER_KEYS if filters[k]}
    if fixed_type:
        args.pop("type", None)
    return render_template(
        template, filters=filters, args=args, result=result,
        categories=category_service.list_categories(fixed_type), **context)


@bp.get("/transactions")
def history():
    return _listing("transactions.html")


@bp.get("/transactions/export.csv")
def export_csv():
    filters, errors = transaction_service.parse_filters(request.args)
    if errors:
        raise ValidationError(errors)
    csv_text = transactions_to_csv(transaction_service.all_matching(filters))
    return Response(csv_text, mimetype="text/csv", headers={
        "Content-Disposition": f'attachment; filename="transactions-{date.today():%Y%m%d}.csv"'})


@bp.get(f"/{KIND_RULE}")
def ledger(kind):
    txn_type, title = KINDS[kind]
    totals = transaction_service.totals()
    month_totals = transaction_service.totals(month_start())
    return _listing("ledger.html", txn_type, kind=kind, title=title, txn_type=txn_type,
                    all_time=totals[txn_type], this_month=month_totals[txn_type])


def _form(kind, values, errors=None, record=None, status=200):
    txn_type, title = KINDS[kind]
    categories = category_service.list_categories(
        txn_type, active_only=True, include_id=record["category_id"] if record else None)
    return render_template(
        "transaction_form.html", kind=kind, title=title, txn_type=txn_type, values=values,
        errors=errors or {}, record=record, categories=categories,
        payment_methods=PAYMENT_METHODS, min_date=MIN_DATE), status


def _flash_budget_alerts(txn_type, data):
    if txn_type != "expense":
        return
    month = date.fromisoformat(data["txn_date"].strip()).replace(day=1)

    def money(value):
        return format_money(value, current_app.config["CURRENCY_SYMBOL"],
                            current_app.config["NUMBER_GROUPING"])

    for budget in budget_service.alerts_for(month, int(data["category_id"])):
        level = "danger" if budget["status"] == "exceeded" else "warning"
        flash(budget_service.alert_message(budget, money), level)


@bp.route(f"/{KIND_RULE}/new", methods=["GET", "POST"])
def create(kind):
    txn_type, _ = KINDS[kind]
    if request.method == "GET":
        return _form(kind, {"txn_date": date.today().isoformat()})
    try:
        transaction_service.create_transaction(txn_type, request.form)
    except ValidationError as exc:
        return _form(kind, request.form, exc.errors, status=400)
    flash(f"{txn_type.title()} added.", "success")
    _flash_budget_alerts(txn_type, request.form)
    return redirect(url_for(".ledger", kind=kind))


@bp.route(f"/{KIND_RULE}/<int:transaction_id>/edit", methods=["GET", "POST"])
def edit(kind, transaction_id):
    txn_type, _ = KINDS[kind]
    record = transaction_service.get_transaction(transaction_id, txn_type)
    if request.method == "GET":
        values = {**record, "txn_date": record["txn_date"].isoformat()}
        return _form(kind, values, record=record)
    try:
        transaction_service.update_transaction(transaction_id, request.form, txn_type)
    except ValidationError as exc:
        return _form(kind, request.form, exc.errors, record=record, status=400)
    flash(f"{txn_type.title()} updated.", "success")
    _flash_budget_alerts(txn_type, request.form)
    return redirect(url_for(".ledger", kind=kind))


@bp.post(f"/{KIND_RULE}/<int:transaction_id>/delete")
def delete(kind, transaction_id):
    txn_type, _ = KINDS[kind]
    try:
        transaction_service.delete_transaction(transaction_id, txn_type)
        flash(f"{txn_type.title()} deleted.", "success")
    except AppError as exc:
        flash(exc.message, "danger")
    # Return to the history page if the delete came from there.
    if request.form.get("back") == "history":
        return redirect(url_for(".history"))
    return redirect(url_for(".ledger", kind=kind))
