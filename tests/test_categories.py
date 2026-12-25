def create(client, name="Pets", category_type="expense"):
    return client.post("/api/categories", json={"name": name, "type": category_type})


def test_defaults_exist_and_are_separate(client):
    income = client.get("/api/categories?type=income").get_json()["items"]
    expense = client.get("/api/categories?type=expense").get_json()["items"]
    assert (len(income), len(expense)) == (5, 9)


def test_add_rename_delete(client):
    new_id = create(client, "  Pet   care ").get_json()["id"]
    url = f"/api/categories/{new_id}"
    assert client.put(url, json={"name": "Pets"}).get_json()["name"] == "Pets"
    assert client.delete(url).status_code == 204


def test_duplicates_are_case_insensitive_per_type(client):
    assert create(client).status_code == 201
    assert create(client, "PETS").status_code == 409
    assert create(client, "Pets", "income").status_code == 201


def test_invalid_category(client):
    assert create(client, "   ").status_code == 400
    assert create(client, "x" * 61).status_code == 400
    assert create(client, "Valid", "other").status_code == 400


def test_predefined_are_protected(client, cat):
    url = f"/api/categories/{cat('Food')}"
    assert client.put(url, json={"name": "Meals"}).status_code == 409
    assert client.delete(url).status_code == 409


def test_used_category_is_archived_not_deleted(client, add, cat):
    new_id = create(client).get_json()["id"]
    row = client.post("/api/transactions", json={
        "type": "expense", "amount": "5", "category_id": new_id,
        "txn_date": "2025-01-01", "payment_method": "Cash"}).get_json()
    assert client.delete(f"/api/categories/{new_id}").status_code == 409

    assert client.put(f"/api/categories/{new_id}", json={"is_active": False}).status_code == 200
    body = {"type": "expense", "amount": "6", "category_id": new_id,
            "txn_date": "2025-01-01", "payment_method": "Cash"}
    assert client.post("/api/transactions", json=body).status_code == 400
    # The existing record can still be edited without changing its category.
    assert client.put(f"/api/transactions/{row['id']}", json=body).status_code == 200


def test_category_pages(client):
    page = client.post("/categories", data={"name": "Gifts", "type": "expense"}, follow_redirects=True)
    assert b"Category added" in page.data and b"Gifts" in page.data
    items = client.get("/api/categories").get_json()["items"]
    new_id = next(c["id"] for c in items if c["name"] == "Gifts")
    assert b"renamed" in client.post(f"/categories/{new_id}/rename", data={"name": "Presents"},
                                     follow_redirects=True).data
    assert b"archived" in client.post(f"/categories/{new_id}/status", data={"active": "0"},
                                      follow_redirects=True).data
    assert b"deleted" in client.post(f"/categories/{new_id}/delete", follow_redirects=True).data
