import secrets
from datetime import datetime, timedelta, timezone

from tests.helpers import API, TEST_PASSWORD, bearer, cv_payload, register_user


async def test_register_sets_cookie_without_returning_token(client):
    response = await client.post(
        f"{API}/auth/register",
        json={"username": "cookie_user", "password": TEST_PASSWORD},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["user"]["username"] == "cookie_user"
    assert body["user"]["role"] == "user"
    assert "token" not in body
    assert client.cookies.get("axiom_token")


async def test_register_returns_bearer_token_when_requested(client):
    body = await register_user(client, username="token_user")

    assert body["token"]
    assert body["user"]["has_password"] is True


async def test_register_is_case_insensitive_on_username(client):
    await register_user(client, username="dup_user")

    response = await client.post(
        f"{API}/auth/register",
        json={"username": "DUP_USER", "password": TEST_PASSWORD},
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Username already taken"


async def test_login_returns_token_and_accepts_email(client):
    await register_user(
        client, username="email_user", email="login@example.com", password=TEST_PASSWORD
    )
    client.cookies.clear()

    response = await client.post(
        f"{API}/auth/login",
        json={"username": "login@example.com", "password": TEST_PASSWORD},
        headers={"X-Return-Token": "true"},
    )

    assert response.status_code == 200
    assert response.json()["user"]["username"] == "email_user"
    assert response.json()["token"]


async def test_login_rejects_bad_password_and_records_event(client, db):
    await register_user(client, username="bad_login", password=TEST_PASSWORD)
    client.cookies.clear()

    response = await client.post(
        f"{API}/auth/login",
        json={"username": "bad_login", "password": secrets.token_urlsafe(12)},
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid credentials"
    assert await db.security_events.count_documents({"type": "failed_login"}) == 1


async def test_me_requires_auth(client):
    response = await client.get(f"{API}/auth/me")

    assert response.status_code == 401


async def test_me_accepts_bearer_token(client):
    body = await register_user(client, username="bearer_user")
    client.cookies.clear()

    response = await client.get(f"{API}/auth/me", headers=bearer(body["token"]))

    assert response.status_code == 200
    assert response.json()["username"] == "bearer_user"


async def test_me_accepts_cookie_session(client):
    await register_user(client, username="cookie_session")

    response = await client.get(f"{API}/auth/me")

    assert response.status_code == 200
    assert response.json()["username"] == "cookie_session"


async def test_logout_revokes_bearer_token(client):
    body = await register_user(client, username="logout_user")
    token = body["token"]
    client.cookies.clear()

    assert (await client.get(f"{API}/auth/me", headers=bearer(token))).status_code == 200
    assert (await client.post(f"{API}/auth/logout", headers=bearer(token))).status_code == 200

    response = await client.get(f"{API}/auth/me", headers=bearer(token))
    assert response.status_code == 401
    assert response.json()["detail"] == "Token revoked"


async def test_delete_account_removes_user_and_cvs(client, db):
    body = await register_user(client, username="delete_me")
    token = body["token"]
    client.cookies.clear()

    created = await client.post(
        f"{API}/cv",
        json={"title": "To delete", "data": cv_payload()},
        headers=bearer(token),
    )
    assert created.status_code == 200

    response = await client.delete(f"{API}/auth/delete-account", headers=bearer(token))

    assert response.status_code == 200
    assert await db.users.count_documents({}) == 0
    assert await db.cvs.count_documents({}) == 0


async def test_register_with_cv_imports_guest_data(client):
    response = await client.post(
        f"{API}/auth/register-with-cv",
        json={
            "username": "guest_importer",
            "password": TEST_PASSWORD,
            "cv_title": "Guest CV",
            "cv_data": cv_payload(),
        },
        headers={"X-Return-Token": "true"},
    )

    assert response.status_code == 200
    token = response.json()["token"]

    listing = await client.get(f"{API}/cv", headers=bearer(token))
    assert listing.status_code == 200
    assert listing.json()["total"] == 1
    assert listing.json()["cvs"][0]["title"] == "Guest CV"


async def test_oauth_callback_generates_username_when_email_has_no_usable_prefix(
    client, db, monkeypatch
):
    """Regression: the fallback used ``secrets.token_hex`` without importing it.

    An email whose local part sanitises to an empty string and a provider
    response without ``sub`` forces that branch.
    """
    now = datetime.now(timezone.utc)  # noqa: UP017
    await db.oauth_states.insert_one(
        {
            "state": "state-1",
            "provider": "google",
            "created_at": now,
            "expires_at": now + timedelta(minutes=5),
        }
    )

    async def fake_exchange_code(provider, code, redirect_uri):
        return {"access_token": "test-access-token"}

    async def fake_get_user_info(provider, access_token):
        return {"email": "....@example.com", "name": "No Usable Prefix"}

    monkeypatch.setattr("app.routers.auth.exchange_code", fake_exchange_code)
    monkeypatch.setattr("app.routers.auth.get_user_info", fake_get_user_info)

    response = await client.get(
        f"{API}/auth/oauth/google/callback",
        params={"code": "auth-code", "state": "state-1"},
    )

    assert response.status_code in (302, 307)
    assert "token=" in response.headers["location"]

    user = await db.users.find_one({"email": "....@example.com"})
    assert user is not None
    assert user["oauth_provider"] == "google"
    assert user["username"].startswith("user")
    assert len(user["username"]) == 12  # "user" + 8 hex characters
