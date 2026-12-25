"""Tests run against a real MySQL database whose name must end in "_test"."""
import os
from datetime import date

import mysql.connector
import pytest

from app import create_app, db
from config import Config

TEST_DB = os.getenv("TEST_DB_NAME", "expense_manager_test")  # .env is loaded by config


@pytest.fixture(scope="session")
def app():
    # Guard: these tests wipe tables, so never point them at a real database.
    assert TEST_DB.endswith("_test"), "TEST_DB_NAME must end with _test"
    application = create_app({"TESTING": True, "DB_NAME": TEST_DB, "CSRF_ENABLED": False,
                              "TRUSTED_HOSTS": ["localhost"], "CURRENCY_SYMBOL": "₹",
                              "NUMBER_GROUPING": "indian", "PAGE_SIZE": 10})
    try:
        db.init_database(application.config, reset=True)
    except mysql.connector.Error as exc:
        pytest.exit(f"Cannot reach MySQL (check DB_* settings in .env): {exc}", returncode=1)
    return application


@pytest.fixture(autouse=True)
def clean_database(app):
    with app.app_context():
        db.execute("DELETE FROM budgets")
        db.execute("DELETE FROM transactions")
        db.execute("DELETE FROM categories WHERE is_default = FALSE")
        db.execute("UPDATE categories SET is_active = TRUE")
    yield


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def cat(client):
    """Look up a category id by name."""
    ids = {c["name"]: c["id"] for c in client.get("/api/categories").get_json()["items"]}
    return ids.__getitem__


@pytest.fixture
def add(client, cat):
    """Create a transaction through the API and return the JSON record."""
    def _add(txn_type, amount, category=None, when=None, description="", method="Cash"):
        response = client.post("/api/transactions", json={
            "type": txn_type, "amount": amount,
            "category_id": cat(category or ("Salary" if txn_type == "income" else "Food")),
            "txn_date": (when or date.today()).isoformat(),
            "description": description, "payment_method": method})
        assert response.status_code == 201, response.get_json()
        return response.get_json()
    return _add
