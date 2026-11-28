import pytest

from tests.helpers import create_category, create_transaction

URL = "/api/v1/summary"


def test_monthly_summary_totals_and_percentages(client, auth_headers):
    salary = create_category(client, auth_headers, "Gaji", "income")
    food = create_category(client, auth_headers, "Makan", "expense")
    transport = create_category(client, auth_headers, "Transport", "expense")
    create_transaction(
        client,
        auth_headers,
        salary["id"],
        amount=5_000_000,
        transaction_date="2026-11-01",
    )
    create_transaction(
        client, auth_headers, food["id"], amount=30_000, transaction_date="2026-11-05"
    )
    create_transaction(
        client, auth_headers, food["id"], amount=20_000, transaction_date="2026-11-06"
    )
    create_transaction(
        client,
        auth_headers,
        transport["id"],
        amount=50_000,
        transaction_date="2026-11-07",
    )
    create_transaction(
        client, auth_headers, food["id"], amount=999_000, transaction_date="2026-10-15"
    )

    response = client.get(URL, params={"month": "2026-11"}, headers=auth_headers)

    assert response.status_code == 200
    body = response.json()
    assert body["total_income"] == 5_000_000
    assert body["total_expense"] == 100_000
    assert body["balance"] == 4_900_000
    assert body["transaction_count"] == 4

    by_name = {item["category_name"]: item for item in body["by_category"]}
    assert by_name["Makan"]["total"] == 50_000
    assert by_name["Makan"]["transaction_count"] == 2
    assert by_name["Makan"]["percentage"] == 50.0
    assert by_name["Transport"]["percentage"] == 50.0
    assert by_name["Gaji"]["percentage"] == 100.0


def test_summary_for_empty_month(client, auth_headers):
    response = client.get(URL, params={"month": "2026-01"}, headers=auth_headers)

    assert response.status_code == 200
    body = response.json()
    assert body["total_income"] == 0
    assert body["total_expense"] == 0
    assert body["balance"] == 0
    assert body["by_category"] == []


def test_summary_excludes_other_users(client, auth_headers, other_auth_headers):
    category = create_category(client, other_auth_headers)
    create_transaction(client, other_auth_headers, category["id"])

    body = client.get(URL, params={"month": "2026-11"}, headers=auth_headers).json()

    assert body["total_expense"] == 0


@pytest.mark.parametrize("month", ["2026-13", "2026-1", "November"])
def test_summary_rejects_invalid_month(client, auth_headers, month):
    response = client.get(URL, params={"month": month}, headers=auth_headers)
    assert response.status_code == 422
