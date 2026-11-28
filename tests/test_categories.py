from tests.helpers import create_category, create_transaction

URL = "/api/v1/categories"


def test_create_and_list_categories_sorted_by_name(client, auth_headers):
    create_category(client, auth_headers, "Makan", "expense")
    create_category(client, auth_headers, "Gaji", "income")

    response = client.get(URL, headers=auth_headers)

    assert response.status_code == 200
    names = [category["name"] for category in response.json()]
    assert names == ["Gaji", "Makan"]


def test_duplicate_category_name_is_case_insensitive(client, auth_headers):
    create_category(client, auth_headers, "Makan")
    response = client.post(
        URL,
        json={"name": "makan", "type": "expense"},
        headers=auth_headers,
    )
    assert response.status_code == 409


def test_filter_categories_by_type(client, auth_headers):
    create_category(client, auth_headers, "Makan", "expense")
    create_category(client, auth_headers, "Gaji", "income")

    response = client.get(URL, params={"type": "income"}, headers=auth_headers)

    names = [category["name"] for category in response.json()]
    assert names == ["Gaji"]


def test_same_category_name_allowed_for_different_users(
    client, auth_headers, other_auth_headers
):
    create_category(client, auth_headers, "Makan")
    create_category(client, other_auth_headers, "Makan")


def test_users_cannot_see_or_change_other_users_categories(
    client, auth_headers, other_auth_headers
):
    category = create_category(client, auth_headers, "Makan")
    category_url = f"{URL}/{category['id']}"

    assert client.get(URL, headers=other_auth_headers).json() == []
    assert (
        client.patch(
            category_url, json={"name": "Hacked"}, headers=other_auth_headers
        ).status_code
        == 404
    )
    assert client.delete(category_url, headers=other_auth_headers).status_code == 404


def test_cannot_delete_category_in_use(client, auth_headers):
    category = create_category(client, auth_headers, "Makan")
    create_transaction(client, auth_headers, category["id"])

    response = client.delete(f"{URL}/{category['id']}", headers=auth_headers)

    assert response.status_code == 409


def test_delete_unused_category(client, auth_headers):
    category = create_category(client, auth_headers, "Makan")

    response = client.delete(f"{URL}/{category['id']}", headers=auth_headers)

    assert response.status_code == 204
    assert client.get(URL, headers=auth_headers).json() == []


def test_huge_category_id_returns_422(client, auth_headers):
    huge_url = f"{URL}/2147483648"
    assert (
        client.patch(huge_url, json={"name": "x"}, headers=auth_headers).status_code
        == 422
    )
    assert client.delete(huge_url, headers=auth_headers).status_code == 422
