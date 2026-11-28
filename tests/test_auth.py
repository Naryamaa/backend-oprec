REGISTER_URL = "/api/v1/auth/register"
LOGIN_URL = "/api/v1/auth/login"
ME_URL = "/api/v1/users/me"

USER = {"email": "affan@example.com", "name": "Affan", "password": "password123"}


def test_register_returns_user_without_password(client):
    response = client.post(REGISTER_URL, json={**USER, "email": "Affan@Example.com"})
    assert response.status_code == 201
    body = response.json()
    assert body["email"] == "affan@example.com"
    assert "password" not in body
    assert "hashed_password" not in body


def test_register_duplicate_email_is_case_insensitive(client):
    client.post(REGISTER_URL, json=USER)
    response = client.post(REGISTER_URL, json={**USER, "email": "AFFAN@example.com"})
    assert response.status_code == 409


def test_register_short_password_hides_input(client):
    response = client.post(REGISTER_URL, json={**USER, "password": "short"})
    assert response.status_code == 422
    error = response.json()["detail"][0]
    assert error["loc"] == ["body", "password"]
    assert "input" not in error


def test_login_returns_bearer_token(client):
    client.post(REGISTER_URL, json=USER)
    response = client.post(
        LOGIN_URL,
        data={"username": USER["email"], "password": USER["password"]},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["token_type"] == "bearer"
    assert body["access_token"]


def test_login_wrong_password_returns_401(client):
    client.post(REGISTER_URL, json=USER)
    response = client.post(
        LOGIN_URL,
        data={"username": USER["email"], "password": "wrong-password"},
    )
    assert response.status_code == 401
    assert response.json()["detail"] == "Incorrect email or password"


def test_me_requires_token(client):
    response = client.get(ME_URL)
    assert response.status_code == 401


def test_me_rejects_tampered_token(client, auth_headers):
    tampered = {"Authorization": auth_headers["Authorization"] + "x"}
    response = client.get(ME_URL, headers=tampered)
    assert response.status_code == 401


def test_me_returns_current_user(client, auth_headers):
    response = client.get(ME_URL, headers=auth_headers)
    assert response.status_code == 200
    assert response.json()["email"] == "affan@example.com"


def test_timestamps_include_utc_timezone(client, auth_headers):
    response = client.get(ME_URL, headers=auth_headers)
    assert response.json()["created_at"].endswith("Z")


def test_login_with_unknown_email_still_checks_a_password(client, monkeypatch):
    """Unknown emails must take as long as wrong passwords (no timing leak)."""
    import app.routers.auth as auth_router

    calls = []
    real_verify = auth_router.verify_password

    def counting_verify(plain_password, hashed_password):
        calls.append(hashed_password)
        return real_verify(plain_password, hashed_password)

    monkeypatch.setattr(auth_router, "verify_password", counting_verify)

    response = client.post(
        LOGIN_URL,
        data={"username": "nobody@example.com", "password": "password123"},
    )

    assert response.status_code == 401
    assert calls == [auth_router.DUMMY_PASSWORD_HASH]
