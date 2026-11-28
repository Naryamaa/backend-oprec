from tests.helpers import create_category, create_transaction

URL = "/api/v1/transactions"


def test_create_transaction_includes_nested_category(client, auth_headers):
    category = create_category(client, auth_headers, "Makan", "expense")

    transaction = create_transaction(client, auth_headers, category["id"], amount=25000)

    assert transaction["amount"] == 25000
    assert transaction["category"] == {
        "id": category["id"],
        "name": "Makan",
        "type": "expense",
    }


def test_create_transaction_rejects_non_positive_amount(client, auth_headers):
    category = create_category(client, auth_headers)
    response = client.post(
        URL,
        json={
            "amount": -5000,
            "transaction_date": "2026-11-10",
            "category_id": category["id"],
        },
        headers=auth_headers,
    )
    assert response.status_code == 422


def test_cannot_use_other_users_category(client, auth_headers, other_auth_headers):
    category = create_category(client, auth_headers)
    response = client.post(
        URL,
        json={
            "amount": 10000,
            "transaction_date": "2026-11-10",
            "category_id": category["id"],
        },
        headers=other_auth_headers,
    )
    assert response.status_code == 400


def test_patch_updates_only_sent_fields(client, auth_headers):
    category = create_category(client, auth_headers)
    transaction = create_transaction(
        client, auth_headers, category["id"], description="Lunch"
    )

    response = client.patch(
        f"{URL}/{transaction['id']}",
        json={"amount": 30000},
        headers=auth_headers,
    )

    assert response.status_code == 200
    body = response.json()
    assert body["amount"] == 30000
    assert body["description"] == "Lunch"


def test_filter_by_type_and_date_range(client, auth_headers):
    food = create_category(client, auth_headers, "Makan", "expense")
    salary = create_category(client, auth_headers, "Gaji", "income")
    create_transaction(client, auth_headers, food["id"], transaction_date="2026-11-05")
    create_transaction(client, auth_headers, food["id"], transaction_date="2026-10-20")
    create_transaction(
        client,
        auth_headers,
        salary["id"],
        amount=5000000,
        transaction_date="2026-11-01",
    )

    response = client.get(
        URL,
        params={
            "type": "expense",
            "start_date": "2026-11-01",
            "end_date": "2026-11-30",
        },
        headers=auth_headers,
    )

    results = response.json()
    assert len(results) == 1
    assert results[0]["transaction_date"] == "2026-11-05"


def test_invalid_date_range_returns_400(client, auth_headers):
    response = client.get(
        URL,
        params={"start_date": "2026-11-30", "end_date": "2026-11-01"},
        headers=auth_headers,
    )
    assert response.status_code == 400


def test_list_is_newest_first_and_paginated(client, auth_headers):
    category = create_category(client, auth_headers)
    for day in ["2026-11-01", "2026-11-02", "2026-11-03"]:
        create_transaction(client, auth_headers, category["id"], transaction_date=day)

    first_page = client.get(URL, params={"limit": 2}, headers=auth_headers).json()
    second_page = client.get(
        URL, params={"limit": 2, "offset": 2}, headers=auth_headers
    ).json()

    assert [t["transaction_date"] for t in first_page] == ["2026-11-03", "2026-11-02"]
    assert [t["transaction_date"] for t in second_page] == ["2026-11-01"]


def test_other_user_cannot_access_transaction(client, auth_headers, other_auth_headers):
    category = create_category(client, auth_headers)
    transaction = create_transaction(client, auth_headers, category["id"])
    transaction_url = f"{URL}/{transaction['id']}"

    assert client.get(transaction_url, headers=other_auth_headers).status_code == 404
    assert (
        client.patch(
            transaction_url, json={"amount": 1}, headers=other_auth_headers
        ).status_code
        == 404
    )
    assert client.delete(transaction_url, headers=other_auth_headers).status_code == 404


def test_delete_transaction(client, auth_headers):
    category = create_category(client, auth_headers)
    transaction = create_transaction(client, auth_headers, category["id"])
    transaction_url = f"{URL}/{transaction['id']}"

    assert client.delete(transaction_url, headers=auth_headers).status_code == 204
    assert client.get(transaction_url, headers=auth_headers).status_code == 404


TOO_LARGE = 2_147_483_648  # one above PostgreSQL's INTEGER maximum


def test_amount_above_database_limit_returns_422(client, auth_headers):
    category = create_category(client, auth_headers)
    response = client.post(
        URL,
        json={
            "amount": TOO_LARGE,
            "transaction_date": "2026-11-10",
            "category_id": category["id"],
        },
        headers=auth_headers,
    )
    assert response.status_code == 422


def test_category_id_above_database_limit_returns_422(client, auth_headers):
    response = client.post(
        URL,
        json={
            "amount": 1000,
            "transaction_date": "2026-11-10",
            "category_id": TOO_LARGE,
        },
        headers=auth_headers,
    )
    assert response.status_code == 422


def test_huge_ids_and_query_values_return_422(client, auth_headers):
    huge_url = f"{URL}/{TOO_LARGE}"
    assert client.get(huge_url, headers=auth_headers).status_code == 422
    assert (
        client.patch(huge_url, json={"amount": 1}, headers=auth_headers).status_code
        == 422
    )
    assert client.delete(huge_url, headers=auth_headers).status_code == 422
    assert (
        client.get(
            URL, params={"category_id": TOO_LARGE}, headers=auth_headers
        ).status_code
        == 422
    )
    assert (
        client.get(URL, params={"offset": TOO_LARGE}, headers=auth_headers).status_code
        == 422
    )
