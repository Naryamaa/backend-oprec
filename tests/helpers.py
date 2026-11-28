from fastapi.testclient import TestClient


def create_category(
    client: TestClient,
    headers: dict,
    name: str = "Makan",
    category_type: str = "expense",
) -> dict:
    response = client.post(
        "/api/v1/categories",
        json={"name": name, "type": category_type},
        headers=headers,
    )
    assert response.status_code == 201, response.text
    return response.json()


def create_transaction(
    client: TestClient,
    headers: dict,
    category_id: int,
    amount: int = 25000,
    transaction_date: str = "2026-11-10",
    description: str | None = None,
) -> dict:
    response = client.post(
        "/api/v1/transactions",
        json={
            "amount": amount,
            "description": description,
            "transaction_date": transaction_date,
            "category_id": category_id,
        },
        headers=headers,
    )
    assert response.status_code == 201, response.text
    return response.json()
