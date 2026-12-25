"""Flask application factory."""
import logging
import secrets

import mysql.connector
from flask import Flask, abort, render_template, request, session
from flask.json.provider import DefaultJSONProvider
from werkzeug.exceptions import HTTPException

from config import Config

from . import db
from .utils.errors import AppError
from .utils.formatting import register_template_helpers


class JSONProvider(DefaultJSONProvider):
    """Serialise dates as ISO strings. Decimals become strings (no rounding loss)."""

    @staticmethod
    def default(value):
        if hasattr(value, "isoformat"):
            return value.isoformat()
        return DefaultJSONProvider.default(value)


def create_app(test_config=None):
    app = Flask(__name__)
    app.config.from_object(Config)
    if test_config:
        app.config.update(test_config)
    app.json = JSONProvider(app)

    app.teardown_appcontext(db.close_connection)
    register_template_helpers(app)
    _register_csrf(app)
    _register_blueprints(app)
    _register_error_handlers(app)
    return app


def _register_blueprints(app):
    from .routes import api, budgets, categories, dashboard, reports, transactions

    for module in (dashboard, transactions, categories, budgets, reports, api):
        app.register_blueprint(module.bp)


def _register_csrf(app):
    def csrf_token():
        if "csrf_token" not in session:
            session["csrf_token"] = secrets.token_urlsafe(32)
        return session["csrf_token"]

    app.jinja_env.globals["csrf_token"] = csrf_token

    @app.before_request
    def check_csrf():
        if request.method not in {"POST", "PUT", "PATCH", "DELETE"}:
            return
        if request.blueprint == "api":
            # A cross-site page cannot send JSON without a CORS preflight.
            if request.method != "DELETE" and not request.is_json:
                abort(415, description="Send the request body as application/json.")
            return
        if app.config["CSRF_ENABLED"]:
            sent = request.form.get("csrf_token", "")
            expected = session.get("csrf_token", "")
            if not expected or not secrets.compare_digest(sent.encode(), expected.encode()):
                abort(400, description="Your form expired. Go back, reload the page and try again.")


def _register_error_handlers(app):
    def respond(status, title, message, errors=None):
        if request.path.startswith("/api/"):
            body = {"error": message}
            if errors:
                body["fields"] = errors
            return body, status
        return render_template("errors/error.html", status=status, title=title, message=message), status

    @app.errorhandler(AppError)
    def app_error(exc):
        return respond(exc.status, exc.title, exc.message, getattr(exc, "errors", None))

    @app.errorhandler(HTTPException)
    def http_error(exc):
        return respond(exc.code, exc.name, exc.description)

    @app.errorhandler(mysql.connector.Error)
    def database_error(exc):
        logging.getLogger(__name__).error("Database error: %s", exc)
        return respond(
            503,
            "Database unavailable",
            "The database request failed. Check that MySQL is running, your .env settings "
            "are correct and you have run scripts/init_db.py.",
        )

    @app.errorhandler(500)
    def server_error(_exc):
        return respond(500, "Something went wrong", "An unexpected error occurred.")
