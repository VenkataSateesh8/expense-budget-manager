from datetime import date, timedelta
from decimal import Decimal

import pytest

from app.services.budget_service import utilisation
from app.utils.dates import add_months, month_start

MONTH = month_start()


def create(client, amount="1000", category_id=None, month=MONTH):
    return client.post("/api/budgets", json={
        "month": month.strftime("%Y-%m"), "category_id": category_id, "amount": amount})


@pytest.mark.parametrize("spent,status", [
    ("0", "ok"), ("799.99", "ok"), ("800", "warning"), ("1000", "warning"), ("1000.01", "exceeded")])
def test_status_thresholds(spent, status):
    assert utilisation(Decimal("1000"), Decimal(spent))["status"] == status


def test_spent_comes_from_expenses_of_that_month(client, add, cat):
    overall = create(client).get_json()
    food = create(client, "500", cat("Food")).get_json()
    add("expense", "450", "Food", when=MONTH)
    add("expense", "400", "Rent", when=MONTH)
    add("expense", "999", "Food", when=MONTH - timedelta(days=1))  # previous month
    add("income", "5000", when=MONTH)

    overall = client.get(f"/api/budgets/{overall['id']}").get_json()
    food = client.get(f"/api/budgets/{food['id']}").get_json()
    assert (overall["spent"], overall["remaining"], overall["status"]) == ("850.00", "150.00", "warning")
    assert (food["spent"], food["percent"], food["status"]) == ("450.00", "90.0", "warning")


def test_edit_and_delete_change_calculations(client, add):
    budget_id = create(client, "100").get_json()["id"]
    row = add("expense", "150")
    url = f"/api/budgets/{budget_id}"
    assert client.get(url).get_json()["status"] == "exceeded"
    client.delete(f"/api/transactions/{row['id']}")
    assert client.get(url).get_json()["spent"] == "0.00"
    response = client.put(url, json={"month": MONTH.strftime("%Y-%m"), "amount": "200"})
    assert response.get_json()["amount"] == "200.00"
    assert client.delete(url).status_code == 204
    assert client.get(url).status_code == 404


def test_duplicates_blocked(client, cat):
    assert create(client).status_code == 201
    assert create(client).status_code == 409  # second overall budget
    assert create(client, category_id=cat("Food")).status_code == 201
    assert create(client, category_id=cat("Food")).status_code == 409
    assert create(client, month=add_months(MONTH, 1)).status_code == 201


def test_update_cannot_create_duplicate(client, cat):
    create(client)
    food = create(client, category_id=cat("Food")).get_json()
    response = client.put(f"/api/budgets/{food['id']}",
                          json={"month": MONTH.strftime("%Y-%m"), "amount": "5"})
    assert response.status_code == 409


def test_invalid_budgets(client, cat):
    assert create(client, "0").status_code == 400
    assert create(client, category_id=cat("Salary")).status_code == 400
    assert client.post("/api/budgets", json={"month": "2025-13", "amount": "5"}).status_code == 400


def test_budget_pages_and_alerts(client, cat):
    data = {"month": MONTH.strftime("%Y-%m"), "category_id": "", "amount": "100"}
    assert b"Budget created" in client.post("/budgets", data=data, follow_redirects=True).data
    duplicate = client.post("/budgets", data=data)
    assert duplicate.status_code == 409 and b"already exists" in duplicate.data

    response = client.post("/expenses/new", follow_redirects=True, data={
        "amount": "120", "category_id": cat("Food"), "txn_date": date.today().isoformat(),
        "payment_method": "Cash"})
    assert "exceeded by ₹20.00".encode() in response.data
    assert "exceeded by ₹20.00".encode() in client.get("/").data

    budget_id = client.get("/api/budgets").get_json()["items"][0]["id"]
    assert client.get(f"/budgets/{budget_id}/edit").status_code == 200
    assert b"Budget updated" in client.post(
        f"/budgets/{budget_id}/edit", data={**data, "amount": "500"}, follow_redirects=True).data
    assert b"Budget deleted" in client.post(
        f"/budgets/{budget_id}/delete", follow_redirects=True).data
