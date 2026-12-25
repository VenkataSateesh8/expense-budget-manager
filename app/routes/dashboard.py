from flask import Blueprint, render_template

from ..services import report_service

bp = Blueprint("dashboard", __name__)


@bp.get("/")
def index():
    return render_template("dashboard.html", **report_service.dashboard())
