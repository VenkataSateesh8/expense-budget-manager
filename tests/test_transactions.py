from datetime import date, timedelta

import pytest

KINDS = [("income", "income", "Salary"), ("expenses", "expense", "Food")]


def form(category_id, **overrides):
    data = {"amount": "1500.50", "category_id": str(category_id), "txn_date": date.today().isoformat(),
            "description": "First entry", "payment_method": "UPI"}
    data.update(overrides)
    return data


def items(client, **params):
    return client.get("/api/transactions", query_string=params).get_json()["items"]


@pytest.mark.parametrize("url,txn_type,category", KINDS)
def test_add_edit_delete_through_pages(client, cat, url, txn_type, category):
    response = client.post(f"/{url}/new", data=form(cat(category)), follow_redirects=True)
    assert response.status_code == 200 and b"added" in response.data
    (row,) = items(client)
    assert (row["type"], row["amount"]) == (txn_type, "1500.50")

    edit_url = f"/{url}/{row['id']}/edit"
    assert b"First entry" in client.get(edit_url).data
    response = client.post(edit_url, data=form(cat(category), amount="99.99", description="Changed"),
                           follow_redirects=True)
    assert b"updated" in response.data
    (row,) = items(client)
    assert (row["amount"], row["description"]) == ("99.99", "Changed")

    assert b"deleted" in client.post(f"/{url}/{row['id']}/delete", follow_redirects=True).data
    assert items(client) == []


@pytest.mark.parametrize("field,value", [
    ("amount", ""), ("amount", "0"), ("amount", "-5"), ("amount", "abc"), ("amount", "1.005"),
    ("amount", "NaN"), ("amount", "1e5"), ("amount", "10000000000"),
    ("category_id", ""), ("category_id", "999999"),
    ("txn_date", "2024-02-30"), ("txn_date", "1999-12-31"),
    ("txn_date", (date.today() + timedelta(days=1)).isoformat()),
    ("payment_method", "Barter"), ("description", "x" * 256),
])
def test_invalid_input_is_rejected(client, cat, field, value):
    data = {**form(cat("Food")), field: value}
    assert client.post("/expenses/new", data=data).status_code == 400
    response = client.post("/api/transactions", json={**data, "type": "expense"})
    assert response.status_code == 400 and field in response.get_json()["fields"]
    assert items(client) == []


def test_category_type_must_match(client, cat):
    response = client.post("/api/transactions", json={**form(cat("Salary")), "type": "expense"})
    assert response.status_code == 400


def test_api_update_and_delete(client, add, cat):
    row = add("expense", "10")
    url = f"/api/transactions/{row['id']}"
    response = client.put(url, json=form(cat("Rent"), amount=250))
    assert response.get_json()["category_name"] == "Rent"
    assert client.delete(url).status_code == 204
    assert client.get(url).status_code == 404
    assert client.delete(url).status_code == 404


def test_ledger_cannot_touch_other_type(client, add):
    row = add("expense", "10")
    assert client.get(f"/income/{row['id']}/edit").status_code == 404
    client.post(f"/income/{row['id']}/delete")
    assert len(items(client)) == 1


def test_filters_search_and_sort(client, add, cat):
    today = date.today()
    add("income", "5000", description="Monthly salary", when=today - timedelta(days=40))
    add("expense", "300", "Food", description="Dinner 100% veg", when=today - timedelta(days=2))
    add("expense", "900", "Rent", description="House_rent", when=today)

    assert len(items(client, type="expense")) == 2
    assert [r["amount"] for r in items(client, category_id=cat("Rent"))] == ["900.00"]
    assert len(items(client, date_from=(today - timedelta(days=5)).isoformat())) == 2
    assert len(items(client, date_to=(today - timedelta(days=30)).isoformat())) == 1
    assert len(items(client, q="SALARY")) == 1
    # LIKE wildcards are treated as plain characters.
    assert len(items(client, q="%")) == 1
    assert len(items(client, q="_")) == 1
    assert [r["amount"] for r in items(client, sort="amount", order="asc")] == [
        "300.00", "900.00", "5000.00"]
    assert [r["amount"] for r in items(client)] == ["900.00", "300.00", "5000.00"]
    assert items(client, q="'; DROP TABLE transactions; --") == []
    assert len(items(client)) == 3


def test_bad_filters(client):
    assert client.get("/api/transactions?sort=id;--").status_code == 400
    assert client.get("/api/transactions?date_from=2025-05-02&date_to=2025-05-01").status_code == 400
    # Pages warn and ignore the bad value instead of failing.
    assert client.get("/transactions?sort=bogus&date_from=nope&page=-1&_method=x").status_code == 200


def test_pagination(client, add):
    for number in range(1, 24):
        add("expense", str(number))
    data = client.get("/api/transactions?page=3").get_json()
    assert (data["total"], data["pages"], len(data["items"])) == (23, 3, 3)
    assert data["expense"] == "276.00"  # totals cover every match, not just this page
    assert client.get("/api/transactions?page=99").get_json()["page"] == 3
    assert b"Page 2 of 3" in client.get("/transactions?page=2&sort=amount").data


def test_csv_export(client, add):
    add("expense", "12.5", description="=HYPERLINK(1)")
    add("income", "100", description="café, ₹ \"quoted\"")
    response = client.get("/transactions/export.csv?type=expense")
    assert response.mimetype == "text/csv"
    text = response.data.decode("utf-8-sig")
    assert text.splitlines()[0] == "ID,Date,Type,Category,Amount,Payment Method,Description"
    assert "12.50" in text and "'=HYPERLINK(1)" in text and "café" not in text
    assert "café" in client.get("/transactions/export.csv").data.decode("utf-8-sig")


def test_user_text_is_escaped(client, add):
    add("expense", "1", description="<script>alert(1)</script>")
    page = client.get("/transactions").data
    assert b"<script>alert(1)</script>" not in page and b"&lt;script&gt;" in page
