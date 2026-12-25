from datetime import date, timedelta

import pytest

from app import create_app, db
from app.utils.dates import month_start
from app.utils.formatting import format_money


def test_balance_uses_exact_decimals(client, add):
    add("income", "0.10")
    add("income", "0.20")
    add("expense", "0.30")
    totals = client.get("/api/dashboard").get_json()["totals"]
    assert totals == {"income": "0.30", "expense": "0.30", "balance": "0.00"}


def test_balance_can_be_negative(client, add):
    add("income", "100")
    add("expense", "250")
    assert client.get("/api/dashboard").get_json()["totals"]["balance"] == "-150.00"
    assert "-₹150.00".encode() in client.get("/").data


def test_dashboard_charts(client, add):
    add("income", "1000")
    add("expense", "75", "Food")
    add("expense", "25", "Rent")
    add("expense", "500", "Rent", when=month_start() - timedelta(days=1))
    data = client.get("/api/dashboard/charts").get_json()
    assert len(data["trend"]) == 6
    assert data["trend"][-1]["savings"] == "900.00"
    assert data["trend"][-2]["expense"] == "500.00"
    assert [(r["name"], r["share"]) for r in data["breakdown"]["rows"]] == [
        ("Food", "75.0"), ("Rent", "25.0")]


def test_yearly_and_category_reports(client, add):
    add("income", "200", when=date(2025, 1, 15))
    add("expense", "50", when=date(2025, 1, 20))
    report = client.get("/api/reports/yearly?year=2025").get_json()
    assert len(report["months"]) == 12
    assert report["months"][0]["savings_rate"] == "75.0"
    assert report["months"][1]["savings_rate"] is None
    assert report["savings"] == "150.00"
    assert client.get("/api/reports/categories?month=2025-01").get_json()["total"] == "50.00"
    assert client.get("/api/reports/yearly?year=1800").status_code == 400
    assert b"January 2025" in client.get("/reports?year=2025&month=2025-01").data


@pytest.mark.parametrize("url", [
    "/", "/income", "/expenses", "/categories", "/budgets", "/transactions", "/reports",
    "/income/new", "/expenses/new"])
def test_pages_render_empty_and_with_data(client, add, url):
    assert client.get(url).status_code == 200
    add("income", "1")
    add("expense", "1")
    assert client.get(url).status_code == 200


def test_error_handling(client):
    assert client.get("/nope").status_code == 404
    assert client.get("/api/nope").get_json()["error"]
    assert client.post("/api/categories", data="x").status_code == 415
    assert client.post("/api/categories", json=[1]).status_code == 400
    assert client.get("/", headers={"Host": "evil.example"}).status_code == 400


def test_csrf_protects_forms(app, client):
    app.config["CSRF_ENABLED"] = True
    try:
        data = {"name": "Forged", "type": "expense"}
        assert client.post("/categories", data=data).status_code == 400
        client.get("/categories")
        with client.session_transaction() as session:
            data["csrf_token"] = session["csrf_token"]
        assert client.post("/categories", data=data).status_code == 302
    finally:
        app.config["CSRF_ENABLED"] = False


def test_database_outage_shows_friendly_page():
    broken = create_app({"DB_PORT": 1, "TRUSTED_HOSTS": ["localhost"]})
    response = broken.test_client().get("/")
    assert response.status_code == 503 and b"Database unavailable" in response.data


def test_transaction_rolls_back(app):
    with app.app_context():
        with pytest.raises(RuntimeError):
            with db.transaction():
                db.execute("INSERT INTO categories (name, type) VALUES (%s, %s)", ("Temp", "income"))
                raise RuntimeError("boom")
        assert db.query_one("SELECT id FROM categories WHERE name = %s", ("Temp",)) is None


@pytest.mark.parametrize("sql", [
    "INSERT INTO transactions (category_id, type, amount, txn_date, payment_method) "
    "SELECT id, 'expense', 5, '2025-01-01', 'Cash' FROM categories WHERE name = 'Salary'",
    "INSERT INTO transactions (category_id, type, amount, txn_date, payment_method) "
    "SELECT id, type, -5, '2025-01-01', 'Cash' FROM categories WHERE name = 'Food'",
    "INSERT INTO budgets (month, amount) VALUES ('2025-01-15', 5)",
    "INSERT INTO budgets (month, category_id, amount) "
    "SELECT '2025-01-01', id, 5 FROM categories WHERE name = 'Salary'",
])
def test_database_constraints(app, sql):
    import mysql.connector

    with app.app_context(), pytest.raises(mysql.connector.Error):
        db.execute(sql)


def test_money_formatting():
    assert format_money("1234567.5") == "₹12,34,567.50"
    assert format_money("-1234567.5", "$", "international") == "-$1,234,567.50"
