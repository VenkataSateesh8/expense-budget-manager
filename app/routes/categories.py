from flask import Blueprint, flash, redirect, render_template, request, url_for

from ..services import category_service
from ..utils.errors import AppError

bp = Blueprint("categories", __name__, url_prefix="/categories")


def _run(action, success):
    """Run a service call, turn the outcome into a flash message and go back to the list."""
    try:
        action()
        flash(success, "success")
    except AppError as exc:
        flash(exc.message, "danger")
    return redirect(url_for(".index"))


@bp.get("")
def index():
    categories = category_service.list_categories()
    groups = [(title, [c for c in categories if c["type"] == key])
              for key, title in (("income", "Income categories"), ("expense", "Expense categories"))]
    return render_template("categories.html", groups=groups)


@bp.post("")
def create():
    return _run(lambda: category_service.create_category(request.form), "Category added.")


@bp.post("/<int:category_id>/rename")
def rename(category_id):
    return _run(lambda: category_service.rename_category(category_id, request.form),
                "Category renamed.")


@bp.post("/<int:category_id>/status")
def status(category_id):
    active = request.form.get("active") == "1"
    return _run(lambda: category_service.set_active(category_id, active),
                "Category restored." if active else "Category archived.")


@bp.post("/<int:category_id>/delete")
def delete(category_id):
    return _run(lambda: category_service.delete_category(category_id), "Category deleted.")
