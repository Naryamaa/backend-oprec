from datetime import timedelta

from app import login_attempts
from app.config import settings

REGISTER_URL = "/api/v1/auth/register"
LOGIN_URL = "/api/v1/auth/login"
MAX_ATTEMPTS = settings.login_max_attempts


def register(client, email="affan@example.com", password="password123"):
    client.post(
        REGISTER_URL, json={"email": email, "name": "Affan", "password": password}
    )


def login(client, email="affan@example.com", password="password123"):
    return client.post(LOGIN_URL, data={"username": email, "password": password})


def fail_logins(client, times, email="affan@example.com"):
    return [login(client, email, "wrong-password").status_code for _ in range(times)]


def test_email_is_locked_after_too_many_failed_logins(client):
    register(client)
    assert fail_logins(client, MAX_ATTEMPTS) == [401] * MAX_ATTEMPTS

    response = login(client)  # even the correct password is refused now

    assert response.status_code == 429
    retry_after = int(response.headers["Retry-After"])
    assert 1 <= retry_after <= settings.login_lockout_minutes * 60


def test_successful_login_resets_failed_attempts(client):
    register(client)
    fail_logins(client, MAX_ATTEMPTS - 1)
    assert login(client).status_code == 200

    assert fail_logins(client, MAX_ATTEMPTS - 1) == [401] * (MAX_ATTEMPTS - 1)
    assert login(client).status_code == 200


def test_lockout_only_affects_that_email(client):
    register(client, "affan@example.com")
    register(client, "budi@example.com")
    fail_logins(client, MAX_ATTEMPTS, "affan@example.com")

    assert login(client, "affan@example.com").status_code == 429
    assert login(client, "budi@example.com").status_code == 200


def test_unknown_emails_are_limited_too(client):
    fail_logins(client, MAX_ATTEMPTS, "nobody@example.com")

    assert login(client, "nobody@example.com").status_code == 429


def test_lockout_expires(client, monkeypatch):
    register(client)
    fail_logins(client, MAX_ATTEMPTS)
    assert login(client).status_code == 429

    later = login_attempts.utc_now() + timedelta(
        minutes=settings.login_lockout_minutes + 1
    )
    monkeypatch.setattr(login_attempts, "utc_now", lambda: later)

    assert login(client).status_code == 200
